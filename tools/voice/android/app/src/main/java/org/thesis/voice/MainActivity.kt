package org.thesis.voice

import android.Manifest
import android.app.Activity
import android.app.AlertDialog
import android.content.*
import android.content.pm.PackageManager
import android.graphics.Color
import android.media.*
import android.net.*
import android.net.wifi.WifiManager
import android.os.*
import android.provider.Settings
import android.view.*
import android.widget.*
import java.io.File
import java.net.*
import java.util.concurrent.*
import java.util.concurrent.atomic.*
import kotlin.math.*

/** Foreground only. No background service, PC, cloud recognizer or motion UI shortcut. */
class MainActivity : Activity() {
    private val actor = Executors.newSingleThreadScheduledExecutor()
    private val inference = Executors.newSingleThreadExecutor()
    private val generation = AtomicLong(SystemClock.elapsedRealtimeNanos())
    private val audioOn = AtomicBoolean(false)
    private val busy = AtomicBoolean(false)
    private val preparing = AtomicBoolean(false)
    private val startingAudio = AtomicBoolean(false)
    private val captureRunning = AtomicBoolean(false)
    private var selectedThreads=0
    private var profileMs=0L
    private val inferenceDeadline = AtomicLong(0)
    private val captureBeat = AtomicLong(0)
    private val ui = Handler(Looper.getMainLooper())
    private var recorder: AudioRecord? = null
    private var socket: DatagramSocket? = null
    private var network: Network? = null
    private var controller: DeviceController? = null
    @Volatile private var foreground = false
    private var lock: WifiManager.WifiLock? = null
    private var lastRender = 0L
    private var sequence=AtomicLong(0)
    private var modelReady=false
    private lateinit var cm: ConnectivityManager
    private lateinit var connection: TextView
    private lateinit var status: TextView
    private lateinit var transcript: TextView
    private lateinit var result: TextView
    private lateinit var listen: Button
    private lateinit var recover: Button
    private lateinit var log: java.io.BufferedWriter
    private val evidence=ArrayBlockingQueue<String>(128)
    private val evidenceFailed=AtomicBoolean(false)
    private val evidenceDone=AtomicBoolean(false)
    private val writer=Executors.newSingleThreadExecutor()
    private val clock: Long get()=SystemClock.elapsedRealtime()
    
    private val callback=object: ConnectivityManager.NetworkCallback(){
        override fun onAvailable(n:Network){ actor.execute { if(network==null && foreground) connect(n) } }
        override fun onLost(n:Network){actor.execute{if(n==network){controller?.unavailable(clock,"Wi-Fi lost; no automatic restart");stopAudio();socket?.close();socket=null;network=null}}}
    }
    override fun onCreate(savedInstanceState:Bundle?){
        super.onCreate(savedInstanceState)
        val dir=File(getExternalFilesDir(null)?:filesDir,"sessions/${System.currentTimeMillis()}").apply{mkdirs()}
        log=File(dir,"events.jsonl").bufferedWriter()
        writer.execute{try{while(!evidenceDone.get()||evidence.isNotEmpty()){
            val line=evidence.poll(100,TimeUnit.MILLISECONDS);if(line!=null)log.write(line);log.flush()
        }}catch(_:Exception){evidenceFailed.set(true)}finally{try{log.close()}catch(_:Exception){evidenceFailed.set(true)}}}
        val root=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL;setPadding(24,28,24,16);setBackgroundColor(Color.rgb(16,24,39))}
        fun text(value:String,size:Float=17f):TextView=TextView(this).apply{text=value;textSize=size;setTextColor(Color.WHITE);setPadding(8,10,8,10);root.addView(this)}
        text("Wheelchair Control",28f);text("OFFLINE • ENGLISH • RIDERLESS PROTOTYPE",12f)
        connection=text("Disconnected · Connect to wheelchair-b-lite")
        root.addView(Button(this).apply{text="Wi-Fi settings";setOnClickListener{startActivity(Intent(Settings.ACTION_WIFI_SETTINGS))}})
        status=text("Mode UNKNOWN · State UNKNOWN",23f)
        val row=LinearLayout(this)
        for(mode in listOf("HAND","VOICE")){row.addView(Button(this).apply{text=mode;setOnClickListener{stopAudio();actor.execute{controller?.mode(mode,clock)}}},LinearLayout.LayoutParams(0,60.dp,1f))};root.addView(row)
        listen=Button(this).apply{text="Start Listening";setOnClickListener{
            if(audioOn.get()) {stopAudio();actor.execute{controller?.stopListening(clock)}}
            else if(checkSelfPermission(Manifest.permission.RECORD_AUDIO)!=PackageManager.PERMISSION_GRANTED)requestPermissions(arrayOf(Manifest.permission.RECORD_AUDIO),11)
            else startAudio()
        }};root.addView(listen)
        recover=Button(this).apply{text="Recover speech · VM OFF";setOnClickListener{
            AlertDialog.Builder(this@MainActivity).setTitle("Recover local speech only")
                .setMessage("Disconnect motor VM, release Hand and keep wheels stationary. Old speech is discarded. Listening will remain OFF.")
                .setNegativeButton("Cancel",null).setPositiveButton("VM disconnected — Recover"){_,_->
                    stopAudio()
                    actor.execute{
                        val drained=!busy.get()&&!preparing.get()&&!captureRunning.get()
                        if(controller?.recoverLocalAudio(clock,drained)!=true)ui.post{result.text="WAIT / REJECT — wait for old worker exit and fresh central IDLE/output-off/no authority; transport faults stay blocked."}
                        render()
                    }
                }.show()
        }};recover.visibility=View.GONE;root.addView(recover)
        transcript=text("Say: Forward · Go back · Turn left · Turn right · Stop")
        result=text("Connect with VM OFF. STOP software requires communication. Physical cutoff must remain accessible.",15f)
        val shell=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL;setBackgroundColor(Color.rgb(16,24,39))}
        val scroll=ScrollView(this).apply{addView(root)}
        shell.addView(scroll,LinearLayout.LayoutParams(-1,0,1f))
        shell.addView(Button(this).apply{text="STOP";textSize=34f;setTextColor(Color.WHITE);backgroundTintList=android.content.res.ColorStateList.valueOf(Color.rgb(200,30,46));setOnClickListener{
            actor.execute{controller?.stop(clock,"red STOP button")}
        }},LinearLayout.LayoutParams(-1,100.dp))
        text("Listening executes NEW commands automatically. No Confirm. Cut VM on BLOCKED / UNCERTAIN.",12f)
        setContentView(shell);window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        cm=getSystemService(ConnectivityManager::class.java)
        val grammar=VoiceCore(assets.open("grammar.tsv"))
        controller=DeviceController(grammar,{ json ->
            val s=socket?:throw IllegalStateException("No Wi-Fi socket")
            val data=json.toByteArray(Charsets.US_ASCII);s.send(DatagramPacket(data,data.size))
        },{kind,detail->
            record(kind,detail)
            if(kind !in listOf("RX","TX","CENTRAL_STATUS"))ui.post{result.text="$kind — $detail"}
        })
        actor.scheduleWithFixedDelay({
            try{
                if(!foreground)return@scheduleWithFixedDelay
                if(evidenceFailed.get()){stopAudio();controller?.failure(clock,"Evidence writer failed/stalled; no restart");socket?.close();socket=null;foreground=false;render();return@scheduleWithFixedDelay}
                val s=socket
                if(s!=null){repeat(16){
                    try{val b=ByteArray(513);val p=DatagramPacket(b,b.size);s.receive(p);controller?.receive(String(b,0,p.length,Charsets.US_ASCII),clock)}catch(_:SocketTimeoutException){return@repeat}
                };controller?.tick(clock)}
                if(audioOn.get() && busy.get() && inferenceDeadline.get()!=0L && clock>=inferenceDeadline.get()){stopAudio();controller?.localAudioFailure(clock,"ASR2s job deadline; VM OFF before recovery")}
                if(audioOn.get() && clock-captureBeat.get()>500){stopAudio();controller?.localAudioFailure(clock,"Microphone worker stalled")}
                if(audioOn.get() && !startingAudio.get() && controller?.listening==false)stopAudio()
                if(audioOn.get() && controller?.fault==true)stopAudio() // Keep actual central FAULT classification/latch.
                else if(audioOn.get() && controller?.connected==false){stopAudio();controller?.unavailable(clock,"Central unavailable during audio preparation")}
                if(clock-lastRender>=100){lastRender=clock;render()}
            }catch(ex:Exception){controller?.unavailable(clock,"Network/worker: ${ex.message}");stopAudio();socket?.close();socket=null}
        },0,5,TimeUnit.MILLISECONDS)
    }
    private fun record(kind:String,detail:String){
        val row=org.json.JSONObject().put("at_ms",clock).put("utc_ms",System.currentTimeMillis()).put("event",kind).put("detail",detail).toString()
        if(!evidence.offer(row+"\n"))evidenceFailed.set(true)
        if(kind.startsWith("ASR")||kind=="MODEL_READY"||kind=="MIC_READY"||kind=="AUDIO_STARTUP")android.util.Log.i("WheelchairSpeech",row)
    }
    private val Int.dp:Int get()=(this*resources.displayMetrics.density).toInt()
    private fun connect(n:Network){
        try{socket?.close();val s=DatagramSocket(null);s.reuseAddress=false;n.bindSocket(s);s.bind(InetSocketAddress(0));s.connect(InetAddress.getByName("192.168.4.1"),8765);s.soTimeout=1;socket=s;network=n
            val wm=applicationContext.getSystemService(WifiManager::class.java)
            @Suppress("DEPRECATION") val l=wm.createWifiLock(if(Build.VERSION.SDK_INT>=29)WifiManager.WIFI_MODE_FULL_LOW_LATENCY else WifiManager.WIFI_MODE_FULL_HIGH_PERF,"wheelchair-foreground")
            l.setReferenceCounted(false);l.acquire();lock=l
        }catch(ex:Exception){socket?.close();socket=null;network=null;ui.post{result.text="Connection failed: ${ex.message}"}}
    }
    private fun render(){val c=controller?:return
        val conn=c.connected;val m=c.mode;val st=c.centralState;val app=c.state;val hand=if(m=="HAND")if(c.handReleased)" · Hand released proof OK" else " · release deadman proof missing (Neutral only for movement)" else "";val t=c.transcript;val on=audioOn.get()
        ui.post{connection.text=if(conn)"Connected · actual central feedback" else "Connecting / STALE · wheelchair-b-lite, no Internet needed";status.text="Mode $m · $st\n$app$hand";listen.text=if(on)"Stop Listening" else "Start Listening";recover.visibility=if(c.localAudioError)View.VISIBLE else View.GONE;if(t.isNotEmpty())transcript.text=t}
    }
    override fun onStart(){super.onStart();foreground=true;cm.registerNetworkCallback(NetworkRequest.Builder().addTransportType(NetworkCapabilities.TRANSPORT_WIFI).build(),callback)}
    override fun onPause(){stopAudio();actor.execute{controller?.unavailable(clock,"App paused; no automatic restart")};super.onPause()}
    override fun onStop(){
        foreground=false;stopAudio();actor.execute{controller?.unavailable(clock,"App backgrounded; listening stopped, no restart");socket?.close();socket=null;network=null;lock?.let{if(it.isHeld)it.release()};lock=null}
        try{cm.unregisterNetworkCallback(callback)}catch(_:Exception){};super.onStop()
    }
    override fun onDestroy(){actor.execute{evidenceDone.set(true)};actor.shutdown();writer.shutdown();inference.shutdownNow();super.onDestroy()}
    private fun stopAudio(){audioOn.set(false);startingAudio.set(false);val g=generation.incrementAndGet();NativeWhisper.setGeneration(g);try{recorder?.stop()}catch(_:Exception){} }
    private fun startAudio(){
        if(!foreground||busy.get()||preparing.get()||captureRunning.get()){result.text="WAIT — previous audio worker must finish before a NEW session";return}
        actor.execute{
            val c=controller?:return@execute
            if(!c.audioPreparationReady(clock)){ui.post{result.text="REJECT — fresh central stationary/output-off/no authority required; Recover speech if ASR_ERROR"};return@execute}
            if(!audioOn.compareAndSet(false,true))return@execute
            startingAudio.set(true);preparing.set(true)
            val g=generation.incrementAndGet();NativeWhisper.setGeneration(g);captureBeat.set(clock+30000)
            ui.post{result.text="WAIT — loading/warming offline speech locally; no movement authorization"}
            inference.execute{
                try{
                    val loadAt=clock
                    val f=File(filesDir,"ggml-tiny.en.bin")
                    val expected=assets.open("model.sha256").bufferedReader().use{it.readText().trim()}
                    fun hash(file:File):String {val md=java.security.MessageDigest.getInstance("SHA-256");file.inputStream().use{input->val b=ByteArray(65536);while(true){val n=input.read(b);if(n<0)break;md.update(b,0,n)}};return md.digest().joinToString(""){"%02x".format(it.toInt() and 255)}}
                    if(!f.exists()||hash(f)!=expected){val temp=File(filesDir,"model.tmp");assets.open("models/ggml-tiny.en.bin").use{a->temp.outputStream().use{a.copyTo(it)}};check(hash(temp)==expected){"Bundled model SHA256 mismatch"};check(temp.renameTo(f))}
                    NativeWhisper.prepare(f.absolutePath);modelReady=true
                    record("MODEL_READY","load/hash_ms=${clock-loadAt}; device=${Build.MODEL}; hardware=${Build.HARDWARE}; available_processors=${Runtime.getRuntime().availableProcessors()}")
                    if(selectedThreads==0){
                        val raw=assets.open("asr_probe.wav").use{it.readBytes()}
                        val sha=java.security.MessageDigest.getInstance("SHA-256").digest(raw).joinToString(""){"%02x".format(it.toInt() and 255)}
                        check(sha==assets.open("asr_probe.sha256").bufferedReader().use{it.readText().trim()}){"Local probe identity mismatch"}
                        val buf=java.nio.ByteBuffer.wrap(raw).order(java.nio.ByteOrder.LITTLE_ENDIAN)
                        check(String(raw,0,4)=="RIFF"&&String(raw,8,4)=="WAVE"&&String(raw,36,4)=="data"&&buf.getInt(24)==16000&&buf.getShort(22).toInt()==1&&buf.getShort(34).toInt()==16){"Invalid local probe WAV"}
                        val samples=FloatArray((raw.size-44)/2){buf.getShort(44+it*2)/32768f}
                        val profile=AsrProfile();var profileTrial=0
                        // One warm probe and three bounded device measurements, all LOCAL ONLY.
                        // Probe transcripts are NEVER passed to DeviceController.recognition.
                        for(t in intArrayOf(4,2,4,6)){
                            if(!audioOn.get()||generation.get()!=g)break
                            NativeWhisper.setThreads(t);val at=clock;var text="";var error=""
                            try{text=NativeWhisper.transcribe(f.absolutePath,samples,g)}catch(ex:Exception){error=ex.message?:"probe failed"}
                            val ms=clock-at
                            val warm=t==4&&profileTrial==0;profileTrial++
                            val correct=try{VoiceCore(assets.open("grammar.tsv")).parse(text).intent==VoiceCore.Intent.STOP}catch(_:Exception){false}
                            record("ASR_PROFILE","local_only=true; warm=$warm; threads=$t; wall_ms=$ms; correct_stop=$correct; error=$error; native=${NativeWhisper.metrics()}")
                            if(!warm)profile.measured(t,ms,correct)
                        }
                        check(audioOn.get()&&generation.get()==g){"Preparation cancelled"}
                        selectedThreads=profile.selected();profileMs=profile.measuredMs()
                    }
                    NativeWhisper.setThreads(selectedThreads)
                    record("ASR_PROFILE_SELECTED","threads=$selectedThreads; measured_ms=$profileMs; local_only=true; no ARM/START/STOP stimulus")
                    if(audioOn.get()&&generation.get()==g){
                        captureRunning.set(true)
                        Thread({capture(g,f)},"AudioRecord-VAD").start()
                    }
                }catch(ex:Exception){if(generation.get()==g&&audioOn.get())actor.execute{if(generation.get()==g){stopAudio();c.localAudioFailure(clock,"Offline speech preparation: ${ex.message}")}}}
                finally{preparing.set(false)}
            }
        }
    }
    @Suppress("MissingPermission") private fun capture(g:Long,model:File){
        var r:AudioRecord?=null
        try{
            val min=AudioRecord.getMinBufferSize(16000,AudioFormat.CHANNEL_IN_MONO,AudioFormat.ENCODING_PCM_16BIT)
            r=AudioRecord(MediaRecorder.AudioSource.VOICE_RECOGNITION,16000,AudioFormat.CHANNEL_IN_MONO,AudioFormat.ENCODING_PCM_16BIT,max(min,6400));check(r.state==AudioRecord.STATE_INITIALIZED){"AudioRecord unavailable"};recorder=r;r.startRecording()
            val frame=ShortArray(320);val warm=ArrayList<Double>();val warmDc=ArrayList<Double>();var dcPrior:Double?=null;var count=0;var threshold=.008;var ready=false
            val pre=ArrayDeque<FloatArray>();val clip=ArrayList<Float>();var began=0L;var silence=0;var voiced=0;var speaking=false;var waitQuiet=false;var quietFrames=0
            while(audioOn.get()&&generation.get()==g&&foreground){
                val n=r.read(frame,0,320,AudioRecord.READ_BLOCKING);check(n==320){"Microphone read=$n"};captureBeat.set(clock);count++
                val dc=frame.sumOf{it.toDouble()}/320;val saturated=frame.count{abs(it.toInt())>=32760}
                val pcm=FloatArray(320){((frame[it]-dc)/32768).toFloat()};val rms=sqrt(pcm.sumOf{it.toDouble()*it}/320)
                if(!ready){
                    check(count<=120){"Bounded startup calibration expired"}
                    if(saturated>0||abs(dc)>4096||dcPrior?.let{abs(dc-it)>262.144}==true){warm.clear();warmDc.clear();dcPrior=dc;continue}
                    dcPrior=dc
                    if(count<69)continue
                    warm.add(rms);warmDc.add(dc);if(warmDc.max()-warmDc.min()>262.144){warm.clear();warmDc.clear();continue};if(warm.size<20)continue
                    val noise=warm.sorted()[warm.size/2];val required=max(.008,noise*2.5);check(required<=.020){"Noisy input; startup rejected"};threshold=min(.016,required);ready=true
                    record("AUDIO_STARTUP","frames=$count; noise_floor=$noise; threshold=$threshold; thread_profile=$selectedThreads")
                    actor.execute{controller?.let{c->if(generation.get()==g&&audioOn.get()){
                        if(!c.audioPreparationReady(clock)){
                            stopAudio();record("MIC_READY_REJECTED","Central readiness changed during local preparation; no listening/authorization")
                            ui.post{result.text="WAIT — central stationary/output-off readiness changed; no speech session started"}
                        }else c.startListening(clock)
                        startingAudio.set(false)
                        if(c.listening){record("MIC_READY","READY; capture_and_inference_independent=true");ui.post{result.text="READY — Speak one short English command. Automatic execution."}}else stopAudio()
                    }}};continue
                }
                check(abs(dc)<=4096&&saturated<16){"DC/saturation guard"}
                if(waitQuiet){
                    quietFrames=if(rms<threshold)quietFrames+1 else 0
                    if(quietFrames>=10){waitQuiet=false;quietFrames=0;pre.clear()}
                    continue // A clipped tail can never become a new complete command.
                }
                pre.addLast(pcm);while(pre.size>5)pre.removeFirst()
                if(!speaking){if(rms<threshold)continue;speaking=true;began=clock-100;voiced=0;silence=0;clip.clear();pre.forEach{a->a.forEach{clip.add(it)}}}
                else pcm.forEach{clip.add(it)}
                if(rms>=threshold){voiced++;silence=0}else silence++
                val cap=clip.size>=32000
                if(silence>=10||cap){
                    if(cap){waitQuiet=true;quietFrames=0;record("ASR_CLIP_REJECTED","cap2s; discard tail until200ms quiet")}
                    val ended=clock;val valid=voiced>=3&&!cap;val data=clip.toFloatArray();speaking=false;pre.clear();clip.clear()
                    if(!valid||busy.getAndSet(true))continue
                    val seq=sequence.incrementAndGet();val started=began;val queuedAt=clock
                    inferenceDeadline.set(queuedAt+2000)
                    record("ASR_QUEUED","sequence=$seq; samples=${data.size}; clip_ms=${ended-started}; voiced_frames=$voiced; threshold=$threshold; generation=$g")
                    inference.execute{
                        val inferAt=clock
                        try{
                            check(generation.get()==g&&audioOn.get()&&inferAt-ended<2000){"Stale queued audio"}
                            record("ASR_BEGIN","sequence=$seq; queue_ms=${inferAt-queuedAt}; age_ms=${inferAt-ended}; threads=$selectedThreads")
                            val text=NativeWhisper.transcribe(model.absolutePath,data,g)
                            val finished=clock
                            record("ASR_END","sequence=$seq; elapsed_ms=${finished-inferAt}; result_age_ms=${finished-ended}; native=${NativeWhisper.metrics()}")
                            actor.execute{if(generation.get()==g&&audioOn.get())controller?.recognition(text,seq,started,ended,true,clock)}
                        }catch(ex:NativeWhisper.UnrecognizedSpeechException){
                            val finished=clock
                            record("ASR_REJECTED","sequence=$seq; elapsed_ms=${finished-inferAt}; result_age_ms=${finished-ended}; reason=${ex.message}; native=${NativeWhisper.metrics()}")
                            if(generation.get()==g&&audioOn.get())actor.execute{if(generation.get()==g&&audioOn.get()){
                                if(clock-ended>=2000){stopAudio();controller?.localAudioFailure(clock,"Stale rejected ASR job; original2s freshness guard")}
                                else controller?.unrecognizedSpeech(clock,seq,ex.message?:"Unusable speech")
                            }}
                        }catch(ex:Exception){
                            record("ASR_END","sequence=$seq; elapsed_ms=${clock-inferAt}; error=${ex.message}; native=${NativeWhisper.metrics()}")
                            if(generation.get()==g&&audioOn.get())actor.execute{if(generation.get()==g){stopAudio();controller?.localAudioFailure(clock,"ASR failed/timed out: ${ex.message}")}}
                        }finally{inferenceDeadline.set(0);busy.set(false)}
                    }
                }
            }
        }catch(ex:Exception){if(audioOn.get()&&generation.get()==g)actor.execute{stopAudio();controller?.localAudioFailure(clock,"Microphone: ${ex.message}")}}
        finally{try{r?.stop()}catch(_:Exception){};r?.release();if(recorder===r)recorder=null;captureRunning.set(false)}
    }
}
