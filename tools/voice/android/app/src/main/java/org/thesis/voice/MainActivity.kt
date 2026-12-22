package org.thesis.voice

import android.Manifest
import android.app.Activity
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
    private val generation = AtomicLong(0)
    private val audioOn = AtomicBoolean(false)
    private val busy = AtomicBoolean(false)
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
        transcript=text("Say: Forward · Go back · Turn left · Turn right · Stop")
        result=text("Connect with VM OFF. STOP software requires communication. Physical cutoff must remain accessible.",15f)
        val shell=LinearLayout(this).apply{orientation=LinearLayout.VERTICAL;setBackgroundColor(Color.rgb(16,24,39))}
        val scroll=ScrollView(this).apply{addView(root)}
        shell.addView(scroll,LinearLayout.LayoutParams(-1,0,1f))
        shell.addView(Button(this).apply{text="STOP";textSize=34f;setTextColor(Color.WHITE);backgroundTintList=android.content.res.ColorStateList.valueOf(Color.rgb(200,30,46));setOnClickListener{
            stopAudio();actor.execute{controller?.stop(clock,"red STOP button")}
        }},LinearLayout.LayoutParams(-1,100.dp))
        text("Listening executes NEW commands automatically. No Confirm. Cut VM on BLOCKED / UNCERTAIN.",12f)
        setContentView(shell);window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        cm=getSystemService(ConnectivityManager::class.java)
        val grammar=VoiceCore(assets.open("grammar.tsv"))
        controller=DeviceController(grammar,{ json ->
            val s=socket?:throw IllegalStateException("No Wi-Fi socket")
            val data=json.toByteArray(Charsets.US_ASCII);s.send(DatagramPacket(data,data.size))
        },{kind,detail->
            if(!evidence.offer(org.json.JSONObject().put("at_ms",clock).put("utc_ms",System.currentTimeMillis()).put("event",kind).put("detail",detail).toString()+"\n"))evidenceFailed.set(true)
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
                if(audioOn.get() && busy.get() && inferenceDeadline.get()!=0L && clock>=inferenceDeadline.get()){stopAudio();controller?.failure(clock,"ASR 2-second worker deadline; cut VM")}
                if(audioOn.get() && clock-captureBeat.get()>500){stopAudio();controller?.failure(clock,"Microphone worker stalled")}
                if(audioOn.get() && controller?.listening==false)stopAudio()
                if(clock-lastRender>=100){lastRender=clock;render()}
            }catch(ex:Exception){controller?.unavailable(clock,"Network/worker: ${ex.message}");stopAudio();socket?.close();socket=null}
        },0,5,TimeUnit.MILLISECONDS)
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
        val conn=c.connected;val m=c.mode;val st=c.centralState;val app=c.state;val t=c.transcript;val on=audioOn.get()
        ui.post{connection.text=if(conn)"Connected · actual central feedback" else "Connecting / STALE · wheelchair-b-lite, no Internet needed";status.text="Mode $m · $st\n$app";listen.text=if(on)"Stop Listening" else "Start Listening";if(t.isNotEmpty())transcript.text=t}
    }
    override fun onStart(){super.onStart();foreground=true;cm.registerNetworkCallback(NetworkRequest.Builder().addTransportType(NetworkCapabilities.TRANSPORT_WIFI).build(),callback)}
    override fun onPause(){stopAudio();actor.execute{controller?.unavailable(clock,"App paused; no automatic restart")};super.onPause()}
    override fun onStop(){
        foreground=false;stopAudio();actor.execute{controller?.unavailable(clock,"App backgrounded; listening stopped, no restart");socket?.close();socket=null;network=null;lock?.let{if(it.isHeld)it.release()};lock=null}
        try{cm.unregisterNetworkCallback(callback)}catch(_:Exception){};super.onStop()
    }
    override fun onDestroy(){actor.execute{evidenceDone.set(true)};actor.shutdown();writer.shutdown();inference.shutdownNow();super.onDestroy()}
    private fun stopAudio(){audioOn.set(false);val g=generation.incrementAndGet();NativeWhisper.setGeneration(g);try{recorder?.stop()}catch(_:Exception){} }
    private fun startAudio(){
        if(!foreground||busy.get()){result.text="WAIT — finishing previous inference";return}
        actor.execute{
            val c=controller?:return@execute;c.startListening(clock);if(!c.listening)return@execute
            if(!audioOn.compareAndSet(false,true))return@execute
            val g=generation.incrementAndGet();NativeWhisper.setGeneration(g);captureBeat.set(clock)
            // Model preparation is outside capture/UDP threads; no authority exists yet.
            inference.execute{
                try{
                    val f=File(filesDir,"ggml-tiny.en.bin")
                    val expected=assets.open("model.sha256").bufferedReader().use{it.readText().trim()}
                    fun hash(file:File):String {val md=java.security.MessageDigest.getInstance("SHA-256");file.inputStream().use{input->val b=ByteArray(65536);while(true){val n=input.read(b);if(n<0)break;md.update(b,0,n)}};return md.digest().joinToString(""){"%02x".format(it.toInt() and 255)}}
                    if(!f.exists()||hash(f)!=expected){val temp=File(filesDir,"model.tmp");assets.open("models/ggml-tiny.en.bin").use{a->temp.outputStream().use{a.copyTo(it)}};check(hash(temp)==expected){"Bundled model SHA256 mismatch"};check(temp.renameTo(f))}
                    NativeWhisper.prepare(f.absolutePath);modelReady=true
                    if(audioOn.get()&&generation.get()==g)Thread({capture(g,f)},"AudioRecord-VAD").start()
                }catch(ex:Exception){actor.execute{stopAudio();c.failure(clock,"Offline model: ${ex.message}")}}
            }
            // Preparation can take seconds; microphone watchdog begins only once capture starts.
            captureBeat.set(clock+30000)
        }
    }
    @Suppress("MissingPermission") private fun capture(g:Long,model:File){
        var r:AudioRecord?=null
        try{
            val min=AudioRecord.getMinBufferSize(16000,AudioFormat.CHANNEL_IN_MONO,AudioFormat.ENCODING_PCM_16BIT)
            r=AudioRecord(MediaRecorder.AudioSource.VOICE_RECOGNITION,16000,AudioFormat.CHANNEL_IN_MONO,AudioFormat.ENCODING_PCM_16BIT,max(min,6400));check(r.state==AudioRecord.STATE_INITIALIZED){"AudioRecord unavailable"};recorder=r;r.startRecording()
            val frame=ShortArray(320);val warm=ArrayList<Double>();val warmDc=ArrayList<Double>();var dcPrior:Double?=null;var count=0;var threshold=.008;var ready=false
            val pre=ArrayDeque<FloatArray>();val clip=ArrayList<Float>();var began=0L;var silence=0;var voiced=0;var speaking=false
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
                    actor.execute{controller?.let{c->if(generation.get()==g){c.startListening(clock);ui.post{result.text="READY — Speak one short English command. Automatic execution."}}}};continue
                }
                check(abs(dc)<=4096&&saturated<16){"DC/saturation guard"}
                pre.addLast(pcm);while(pre.size>5)pre.removeFirst()
                if(!speaking){if(rms<threshold)continue;speaking=true;began=clock-100;voiced=0;silence=0;clip.clear();pre.forEach{a->a.forEach{clip.add(it)}}}
                else pcm.forEach{clip.add(it)}
                if(rms>=threshold){voiced++;silence=0}else silence++
                val cap=clip.size>=32000
                if(silence>=10||cap){
                    val ended=clock;val valid=voiced>=3&&!cap;val data=clip.toFloatArray();speaking=false;pre.clear();clip.clear()
                    if(!valid||busy.getAndSet(true))continue
                    val seq=sequence.incrementAndGet();val started=began;inferenceDeadline.set(clock+2000)
                    inference.execute{
                        try{val text=NativeWhisper.transcribe(model.absolutePath,data,g)
                            actor.execute{if(generation.get()==g&&audioOn.get())controller?.recognition(text,seq,started,ended,true,clock)}
                        }catch(ex:Exception){if(generation.get()==g&&audioOn.get())actor.execute{stopAudio();controller?.failure(clock,"ASR failed/timed out: ${ex.message}")}}
                        finally{inferenceDeadline.set(0);busy.set(false)}
                    }
                }
            }
        }catch(ex:Exception){if(audioOn.get()&&generation.get()==g)actor.execute{stopAudio();controller?.failure(clock,"Microphone: ${ex.message}")}}
        finally{try{r?.stop()}catch(_:Exception){};r?.release();if(recorder===r)recorder=null}
    }
}
