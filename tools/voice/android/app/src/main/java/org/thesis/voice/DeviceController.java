package org.thesis.voice;

import org.json.*;
import java.util.*;
import java.security.SecureRandom;

/** One monotonic owner. Audio/UI mailboxes never send UDP or refresh authority. */
public final class DeviceController {
    public interface Wire { void send(String json) throws Exception; }
    public interface Events { void event(String kind, String detail); }
    private final Wire wire; private final Events events; private final VoiceCore grammar;
    public String state="DISCONNECTED", mode="UNKNOWN", centralState="UNKNOWN", transcript="", command="";
    public boolean listening, connected, stationary, outputOff, authority, fault, handReleased;
    public boolean localAudioError; private long localErrorAt;
    private String session=id(), token="", epoch="", ctlSession=id(), observedEpoch="";
    private long request, active, pending, deadline, armSent, armAt, feedbackAt, due, report=-1, serverElapsed, lastNow;
    private long ctlRequest, ctlPending, ctlDeadline, ctlDue, statusAt=-10000, boundary, lastSequence;
    private long ctlSentAt=-10000, freshQuerySentAt=-10000, proofAfter=-10000;
    private String requestedMode="";
    private String operation="", ctlOperation=""; private boolean safetyBlocked; private VoiceCore.Command queued;
    private final LinkedHashSet<Long> recent=new LinkedHashSet<>();
    private static String id(){ byte[] b=new byte[16];new SecureRandom().nextBytes(b);StringBuilder s=new StringBuilder();for(byte x:b)s.append(String.format(Locale.ROOT,"%02x",x&255));return s.toString(); }
    public DeviceController(VoiceCore g,Wire w,Events e){grammar=g;wire=w;events=e;}
    private void event(String k,String d){events.event(k,d);}
    private void boundary(long now){boundary=now;queued=null;}
    private void terminalProof(long now){stationary=outputOff=false;authority=false;proofAfter=now;freshQuerySentAt=-10000;statusAt=now;ctlDue=now;}
    private boolean idleProof(long now){return connected&&now-statusAt<1000&&freshQuerySentAt>proofAfter&&stationary&&outputOff&&!authority&&!fault&&centralState.equals("IDLE");}
    private JSONObject base(String op,boolean control) throws JSONException {
        return new JSONObject().put("v",2).put("type",op).put("source","VOICE").put("session",control?ctlSession:session).put("request",control?++ctlRequest:++request);
    }
    private void send(JSONObject j) throws Exception {if(j.toString().length()>512)throw new Exception("oversized request");wire.send(j.toString());event("TX",j.toString());}
    private void motion(String op,long now,VoiceCore.Command c) throws Exception {
        JSONObject j=base(op,false);
        if(op.equals("START")||op.equals("KEEP"))j.put("token",token).put("elapsed",elapsed(now));
        if(op.equals("START"))j.put("command",new JSONObject(c.json()));
        if(op.equals("KEEP"))j.put("active",active);
        send(j);recent.add(request);while(recent.size()>8)recent.remove(recent.iterator().next());
        if(!op.equals("KEEP")){pending=request;operation=op;deadline=now+150;}
        if(op.equals("ARM"))armSent=now;
        if(op.equals("KEEP"))due=now+50;
    }
    private long elapsed(long now) throws Exception {long e=now-armAt;if(e<0||e>5000)throw new Exception("relative clock expired");return e;}
    public void startListening(long now){
        if(safetyBlocked||fault){event("REJECT","Protected transport/fault failure: VM OFF review required; speech recovery cannot clear this");return;}
        if(localAudioError){event("REJECT","ASR_ERROR: explicit Recover speech with VM OFF required");return;}
        if(!connected||now-statusAt>=1000){event("REJECT","Fresh central status required");return;}
        listening=true;boundary(now);event("LISTENING","New final utterances execute automatically; physical cutoff required");
    }
    public void stopListening(long now){listening=false;boundary(now);if(active!=0||pending!=0||!token.isEmpty())stop(now,"Stop Listening");else event("PAUSED","Authority not acquired; no STOP polling");}
    public void unavailable(long now,String reason){boolean owned=active!=0||pending!=0||!token.isEmpty();listening=false;requestedMode="";boundary(now);if(owned)bestStop(now);clear();connected=false;mode="UNKNOWN";centralState="UNKNOWN";safetyBlocked|=owned;state=safetyBlocked?"BLOCKED":localAudioError?"ASR_ERROR":"DISCONNECTED";event(safetyBlocked?"BLOCKED":"LINK_UNAVAILABLE",reason);}
    public void failure(long now,String reason){safetyBlocked=true;listening=false;requestedMode="";boundary(now);bestStop(now);clear();state="BLOCKED";event("BLOCKED",reason);}
    /** Local audio failure is not evidence of a broken UDP link. */
    public void localAudioFailure(long now,String reason){
        if(localAudioError)return;
        localAudioError=true;localErrorAt=now;listening=false;boundary(now);transcript=command="";
        if(safetyBlocked||fault){event("ASR_ERROR",reason+"; protected transport/fault latch retained");return;}
        if(pending!=0&&!operation.equals("STOP")){
            failure(now,"Local ASR failure with outstanding "+operation+"; authority ambiguous");return;
        }
        if(active!=0||!token.isEmpty())stop(now,"local ASR failure: "+reason);
        else if(pending==0){clear();state="ASR_ERROR";}
        event("ASR_ERROR",reason+"; listening OFF, no replay; explicit recovery after fresh central off proof");
    }
    /** Reject one completed but unusable utterance; never converts a prefix to movement.
     * Owned motion still gets STOP. Ambiguous authorization/transport remains protected.
     * Healthy idle listening needs no worker recovery because no worker failed. */
    public void unrecognizedSpeech(long now,long sequence,String reason){
        if(sequence<=lastSequence)return;lastSequence=sequence;
        boundary(now);transcript=command="";
        if(safetyBlocked||fault||!listening){event("SPEECH_REJECTED",reason+"; protected/paused state retained");return;}
        if(pending!=0&&!operation.equals("STOP")){
            failure(now,"Unusable speech with outstanding "+operation+"; authority ambiguous");return;
        }
        if(active!=0||!token.isEmpty())stop(now,"unrecognized speech: "+reason);
        event("SPEECH_REJECTED",reason+"; discarded, NEW complete speech only; no replay");
    }
    /** Explicit UI request only; caller invalidates generation and drains old jobs first. */
    public boolean recoverLocalAudio(long now,boolean workersDrained){
        if(!localAudioError||safetyBlocked||fault||!workersDrained||listening||active!=0||pending!=0||!token.isEmpty()||
           !connected||statusAt<=localErrorAt||freshQuerySentAt<=localErrorAt||now-statusAt>=1000||!centralState.equals("IDLE")||
           !stationary||!outputOff||authority)return false;
        clear();boundary(now);transcript=command="";localAudioError=false;state="PAUSED";
        event("ASR_RECOVERED","Old audio/tokens discarded; central stationary/output-off/no authority verified; press Start Listening for NEW speech");
        return true;
    }
    public boolean audioPreparationReady(long now){
        return !safetyBlocked&&!localAudioError&&idleProof(now)&&active==0&&pending==0&&requestedMode.isEmpty()&&!(ctlPending!=0&&ctlOperation.equals("MODE_REQUEST"));
    }
    private void clear(){token="";active=pending=0;recent.clear();queued=null;operation="";session=id();request=0;epoch="";report=-1;}
    private void bestStop(long now){try{motion("STOP",now,null);}catch(Exception ignored){} }
    public void stop(long now,String reason){
        boundary(now);requestedMode="";ctlPending=0;ctlOperation="";try{active=0;token="";pending=0;motion("STOP",now,null);state="STOPPING";event("STOP_ORIGIN",reason);}catch(Exception ex){failure(now,"STOP send failed: "+ex);}
    }
    private void sendRequestedMode(long now){
        String target=requestedMode;requestedMode="";
        if(!idleProof(now)||active!=0||pending!=0||!token.isEmpty()){
            event("REJECT","Mode: fresh stationary/output-off and no authority required");return;
        }
        if(target.equals(mode)){state=localAudioError?"ASR_ERROR":"IDLE";event("MODE_VERIFIED",mode+" already selected by central");return;}
        if(!handReleased){
            event("REJECT","Mode: release deadman; actual fresh released-Hand proof missing (Neutral is only required for HAND movement)");return;
        }
        try{JSONObject j=base("MODE_REQUEST",true).put("mode",target);send(j);ctlPending=ctlRequest;ctlOperation="MODE_REQUEST";ctlDeadline=now+150;ctlSentAt=now;state="MODE_PENDING";}
        catch(Exception ex){unavailable(now,ex.toString());}
    }
    public void mode(String target,long now){
        if(!target.equals("HAND")&&!target.equals("VOICE"))return;
        if(safetyBlocked||fault){event("REJECT","Protected transport/central fault: VM OFF review; no mode recovery");return;}
        listening=false;boundary(now);requestedMode="";
        if(active!=0||pending!=0||!token.isEmpty()){
            if(!(pending!=0&&operation.equals("STOP")))stop(now,"mode requested with outstanding authority; stop only");
            event("REJECT","STOP first; select mode again after actual off proof");return;
        }
        if(ctlPending!=0){
            if(ctlOperation.equals("QUERY_STATUS")){requestedMode=target;event("MODE_WAIT_STATUS","One explicit mode request waits for in-flight query, no retry");}
            else event("REJECT","A mode request is already pending; no retry");
            return;
        }
        requestedMode=target;sendRequestedMode(now);
    }
    public void recognition(String text,long sequence,long began,long ended,boolean complete,long now){
        if(sequence<=lastSequence)return;lastSequence=sequence;transcript=text;event("TRANSCRIPT",text);
        if(!listening||ended<began||ended>now||now-ended>2000||!complete)return;
        VoiceCore.Command c;try{c=grammar.parse(text);}catch(Exception ex){event("REJECT","Not one complete English command");return;}
        if(c.intent==VoiceCore.Intent.STOP){stop(now,"spoken STOP");return;}
        if(began<boundary)return; // Restrictive STOP may straddle START; movement never may.
        if(safetyBlocked||fault)return;
        if(active!=0||pending!=0){stop(now,"new movement during ACTIVE; discarded");return;}
        if(!idleProof(now)||ctlPending!=0){event("REJECT","Fresh stationary/output-off proof required");return;}
        // consume once; no retained command after refusal, transition or failure
        boundary(now);queued=c;command=c.intent.name();session=id();request=0;recent.clear();report=-1;
        try{motion("ARM",now,null);state="AUTHORIZING";}catch(Exception ex){failure(now,ex.toString());}
    }
    public void tick(long now){
        if(now<lastNow){failure(now,"clock regressed");return;}lastNow=now;
        if(pending!=0&&now>=deadline){failure(now,"UNCERTAIN: "+operation+" timed out; cut VM");state="UNCERTAIN";return;}
        if(active!=0){
            if(now-feedbackAt>=148){failure(now,"UNCERTAIN: central feedback silence; cut VM");state="UNCERTAIN";return;}
            if(now>=due){try{motion("KEEP",now,null);}catch(Exception ex){failure(now,ex.toString());}}return;
        }
        if(ctlPending!=0&&now>=ctlDeadline){ctlPending=0;requestedMode="";if(listening)unavailable(now,"Central query timed out; listening stopped");else {connected=false;mode="UNKNOWN";centralState="UNKNOWN";boundary(now);event("STATUS_STALE","central query timed out");}}
        if(now-statusAt>=1000){connected=false;mode="UNKNOWN";centralState="UNKNOWN";}
        if(pending==0&&ctlPending==0&&now>=ctlDue){
            try{JSONObject j=base("QUERY_STATUS",true);send(j);ctlPending=ctlRequest;ctlOperation="QUERY_STATUS";ctlDeadline=now+150;ctlSentAt=now;ctlDue=now+500;}catch(Exception ex){unavailable(now,ex.toString());}
        }
    }
    private static void exact(JSONObject j,String fields) throws Exception {
        Set<String> expected=new HashSet<>(Arrays.asList(fields.split(" ")));Set<String> got=new HashSet<>();Iterator<String> it=j.keys();while(it.hasNext())got.add(it.next());if(!got.equals(expected))throw new Exception("response fields");
    }
    private static long number(JSONObject j,String k,long max) throws Exception {Object x=j.get(k);if(!(x instanceof Integer||x instanceof Long))throw new Exception("integer "+k);long n=((Number)x).longValue();if(n<0||n>max)throw new Exception("range "+k);return n;}
    private static boolean bool(JSONObject j,String k) throws Exception{Object v=j.get(k);if(!(v instanceof Boolean))throw new Exception("boolean "+k);return (Boolean)v;}
    private static boolean one(String v,String... options){return Arrays.asList(options).contains(v);}
    private boolean feedback(JSONObject j,long now) throws Exception {
        if(!j.getString("epoch").equals(epoch)||!j.getString("token").equals(token))throw new Exception("feedback context changed");
        long e=number(j,"elapsed",5500), r=number(j,"report",0xffffffffL);double age=now-(armSent+e/1.01-2);
        if(age<0)throw new Exception("future feedback");if(age>=300)return false;
        long delta=(r-report)&0xffffffffL;if(report>=0&&(delta==0||delta>=0x80000000L||e<serverElapsed))return false;
        report=r;serverElapsed=e;feedbackAt=now;statusAt=now;connected=true;mode="VOICE";centralState="ACTIVE";stationary=outputOff=false;authority=true;return true;
    }
    public void receive(String raw,long now){
        try{
            if(raw.length()>512||!raw.matches("[\\x20-\\x7e]+"))throw new Exception("packet encoding/length");
            if(raw.indexOf('\\')>=0||raw.indexOf('[')>=0||raw.indexOf(']')>=0)throw new Exception("escaped/nested response");
            java.util.regex.Matcher keys=java.util.regex.Pattern.compile("\"([a-z_]+)\"\\s*:").matcher(raw);
            Set<String> seen=new HashSet<>();while(keys.find())if(!seen.add(keys.group(1)))throw new Exception("duplicate response key");
            JSONObject j=new JSONObject(raw);event("RX",raw);
            if(j.getString("kind").equals("B_LITE_CONTROL")){
                exact(j,"v kind session request type status reason mode state epoch report stationary output_off authority fault hand_released");
                if(number(j,"v",2)!=2||!j.getString("session").equals(ctlSession)||number(j,"request",0xffffffffL)!=ctlPending||ctlPending==0||!j.getString("type").equals(ctlOperation))return;
                ctlPending=0;
                if(!j.getString("status").equals("ACK")){event("CONTROL_REJECT",j.getString("reason"));unavailable(now,"Central control rejected; no retry or motion");return;}
                String m=j.getString("mode"), ep=j.getString("epoch"), st=j.getString("state");
                if(!one(m,"HAND","VOICE","OFF")||!one(st,"IDLE","ACTIVE","FAULT")||!ep.matches("[0-9a-f]{16}")||ep.equals("0000000000000000"))throw new Exception("control context");
                number(j,"report",0xffffffffL);handReleased=bool(j,"hand_released");
                if(!m.equals(mode)||!ep.equals(observedEpoch)){boundary(now);event("MODE_CHANGED",m+"; old speech discarded");}observedEpoch=ep;
                if(ctlOperation.equals("QUERY_STATUS"))freshQuerySentAt=ctlSentAt;
                mode=m;centralState=st;stationary=bool(j,"stationary");outputOff=bool(j,"output_off");authority=bool(j,"authority");fault=bool(j,"fault");connected=true;statusAt=now;
                if(fault){safetyBlocked=true;listening=false;requestedMode="";clear();boundary(now);state="FAULT";}
                else if(!listening&&!safetyBlocked)state=localAudioError?"ASR_ERROR":st;
                event("CENTRAL_STATUS",raw);
                if(!requestedMode.isEmpty()&&!safetyBlocked)sendRequestedMode(now);return;
            }
            exact(j,"v kind bridge session request source status authority reason mode state active token epoch elapsed report");
            if(number(j,"v",2)!=2||!j.getString("kind").equals("B_LITE_DEVICE")||!j.getString("bridge").equals("RECEIVED")||!j.getString("source").equals("VOICE"))throw new Exception("profile");
            if(!j.getString("session").equals(session))return;
            long req=number(j,"request",0xffffffffL);if(!recent.contains(req))return;
            String a=j.getString("authority"), m=j.getString("mode"), st=j.getString("state"), t=j.getString("token"), e=j.getString("epoch");
            long ac=number(j,"active",0xffffffffL);number(j,"elapsed",5500);number(j,"report",0xffffffffL);
            if(!one(m,"HAND","VOICE","OFF")||!one(st,"IDLE","ACTIVE")||!e.matches("[0-9a-f]{16}")||!(t.isEmpty()||t.matches("[0-9a-f]{32}")))throw new Exception("response context");
            if(j.getString("status").equals("REJECT")){
                // Only this conclusive non-actuating refusal is recoverable as MODE_WAIT.
                if(operation.equals("ARM")&&req==pending&&a.equals("REJECTED")&&m.equals("HAND")&&st.equals("IDLE")&&ac==0&&t.isEmpty()&&token.isEmpty()&&active==0&&one(j.getString("reason"),"CENTRAL_REJECTED","WRONG_MODE")){
                    clear();boundary(now);state="MODE_WAIT";mode="HAND";event("MODE_WAIT","New speech after stationary VOICE; no STOP poll");return;
                }throw new Exception("central rejected "+j.getString("reason"));
            }
            if(!j.getString("status").equals("ACK"))throw new Exception("invalid status");
            if(req==pending&&operation.equals("STOP")){
                if(!a.equals("STOPPED")||!st.equals("IDLE")||ac!=0||!t.isEmpty())throw new Exception("STOP not confirmed");
                if(localAudioError)localErrorAt=now;
                clear();boundary(now);state=fault?"FAULT":safetyBlocked?"BLOCKED":localAudioError?"ASR_ERROR":"STOPPED";mode=m;centralState=st;terminalProof(now);event("STOPPED",raw);return;
            }
            if(req==pending&&operation.equals("ARM")){
                if(!a.equals("AUTHORIZED")||!m.equals("VOICE")||!st.equals("IDLE")||ac!=0||t.isEmpty()||e.equals("0000000000000000"))throw new Exception("ARM not authorized");
                pending=0;token=t;epoch=e;armAt=now;VoiceCore.Command c=queued;queued=null;
                if(!listening||c==null)throw new Exception("context retired during ARM");
                motion("START",now,c);state="STARTING";return;
            }
            if(req==pending&&operation.equals("START")){
                if(!a.equals("ACCEPTED")||!m.equals("VOICE")||!st.equals("ACTIVE")||ac!=pending||!feedback(j,now))throw new Exception("START not confirmed");
                active=pending;pending=0;state="ACTIVE";boundary(now);due=now+50;event("ACTIVE",raw);return;
            }
            if(active!=0&&one(a,"COMPLETED","LIMIT","REVOKED","FAULT","STOPPED","CLOSED")){
                if(ac!=0||!t.isEmpty()||!st.equals("IDLE")||e.equals("0000000000000000"))throw new Exception("terminal context");
                // A real central terminal revoke advances its epoch. This correlated
                // off reply retires our token; it can never grant fresh authority.
                clear();boundary(now);state=a;centralState=st;terminalProof(now);
                if(one(a,"REVOKED","FAULT")){listening=false;safetyBlocked=true;fault=a.equals("FAULT");state=fault?"FAULT":"BLOCKED";}event("TERMINAL",raw);return;
            }
            if(active!=0){if(!a.equals("CONTINUING")||ac!=active||!st.equals("ACTIVE")||!m.equals("VOICE"))throw new Exception("inconsistent feedback");feedback(j,now);}
        }catch(Exception ex){failure(now,"Invalid/uncertain transport: "+ex.getMessage());}
    }
}
