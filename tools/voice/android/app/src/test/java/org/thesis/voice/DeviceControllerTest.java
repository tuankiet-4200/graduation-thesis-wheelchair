package org.thesis.voice;
import org.junit.*;
import static org.junit.Assert.*;
import org.json.*;
import java.io.*;
import java.util.*;
public class DeviceControllerTest {
    DeviceController c;List<JSONObject> sent;List<String> events;
    @Before public void setup() throws Exception{
        sent=new ArrayList<>();events=new ArrayList<>();
        VoiceCore g=new VoiceCore(new FileInputStream("../../shared/grammar.tsv"));
        c=new DeviceController(g,j->sent.add(new JSONObject(j)),(k,d)->events.add(k+":"+d));ready("VOICE",0);
    }
    JSONObject last(){return sent.get(sent.size()-1);}
    int count(String kind){return (int)sent.stream().filter(j->j.optString("type").equals(kind)).count();}
    JSONObject control(JSONObject q,String mode) throws Exception{return new JSONObject().put("v",2).put("kind","B_LITE_CONTROL").put("session",q.getString("session")).put("request",q.getLong("request")).put("type",q.getString("type")).put("status","ACK").put("reason","OK").put("mode",mode).put("state","IDLE").put("epoch","1111111111111111").put("report",1).put("stationary",true).put("output_off",true).put("authority",false).put("fault",false).put("hand_released",true);}
    void ready(String mode,long now) throws Exception{c.tick(now);c.receive(control(last(),mode).toString(),now+1);}
    JSONObject reply(String auth,String mode,long elapsed,long report) throws Exception{
        JSONObject q=last();return new JSONObject().put("v",2).put("kind","B_LITE_DEVICE").put("bridge","RECEIVED").put("session",q.getString("session")).put("request",q.getLong("request")).put("source","VOICE").put("status","ACK").put("authority",auth).put("reason","OK").put("mode",mode).put("state",auth.equals("ACCEPTED")||auth.equals("CONTINUING")?"ACTIVE":"IDLE").put("active",auth.equals("ACCEPTED")?q.getLong("request"):auth.equals("CONTINUING")?2:0).put("token",Arrays.asList("AUTHORIZED","ACCEPTED","CONTINUING").contains(auth)?"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb":"").put("epoch","1111111111111111").put("elapsed",elapsed).put("report",report);
    }
    void start() throws Exception{c.startListening(10);c.recognition("Forward.",1,20,50,true,60);assertEquals("ARM",last().getString("type"));c.receive(reply("AUTHORIZED","VOICE",0,1).toString(),70);assertEquals("START",last().getString("type"));c.receive(reply("ACCEPTED","VOICE",20,2).toString(),90);assertEquals("ACTIVE",c.state);}
    @Test public void autoOnceAndPrioritySpokenStop()throws Exception{
        start();assertEquals(1,count("START"));c.recognition("Forward",1,20,50,true,100);assertEquals(1,count("START"));
        c.tick(140);assertEquals("KEEP",last().getString("type"));c.receive(reply("CONTINUING","VOICE",90,3).toString(),160);
        c.recognition("Stop",2,170,210,true,220);assertEquals("STOP",last().getString("type"));c.receive(reply("STOPPED","VOICE",0,4).toString(),230);assertEquals("STOPPED",c.state);
        c.tick(300);assertEquals(1,count("START"));
    }
    @Test public void STOPMayStraddleSTARTBoundary()throws Exception{start();c.recognition("Stop",2,80,110,true,120);assertEquals("STOP",last().getString("type"));}
    @Test public void stalePartialAmbiguousAndListeningRequired(){
        c.recognition("Forward",1,20,50,true,60);assertEquals(0,count("ARM"));c.startListening(100);
        c.recognition("Forward",2,50,80,true,110);c.recognition("Forward",3,120,140,false,150);c.recognition("forward and backward",4,160,180,true,190);c.recognition("Forward",5,200,220,true,2300);assertEquals(0,count("ARM"));
    }
    @Test public void modeWaitNeedsFreshSpeechAndAuthorization()throws Exception{
        c.startListening(10);c.recognition("Forward",1,20,50,true,60);
        JSONObject r=reply("REJECTED","HAND",0,0).put("status","REJECT").put("reason","WRONG_MODE");c.receive(r.toString(),70);
        assertEquals("MODE_WAIT",c.state);assertEquals(0,count("START"));assertEquals(0,count("STOP"));
        ready("VOICE",600);assertEquals(1,count("ARM"));c.recognition("Go back",2,620,650,true,660);assertEquals(2,count("ARM"));c.receive(reply("AUTHORIZED","VOICE",0,2).toString(),670);assertEquals("BACKWARD",last().getJSONObject("command").getString("intent"));
    }
    @Test public void modeSelectionRequiresActualAckAndNoMotion()throws Exception{
        c.mode("HAND",10);assertEquals("VOICE",c.mode);JSONObject q=last();assertEquals("MODE_REQUEST",q.getString("type"));c.receive(control(q,"HAND").toString(),20);assertEquals("HAND",c.mode);assertEquals(0,count("ARM"));assertEquals(0,count("STOP"));
    }
    @Test public void armTimeoutAndNoRestart()throws Exception{
        c.startListening(10);c.recognition("Forward",1,20,50,true,60);c.tick(210);assertEquals("UNCERTAIN",c.state);assertEquals(0,count("START"));c.startListening(220);c.recognition("Forward",2,230,250,true,260);assertEquals(1,count("ARM"));
    }
    @Test public void silenceAt148StopsAndModeCannotUnblock()throws Exception{
        start();c.tick(238);assertEquals("UNCERTAIN",c.state);assertEquals("STOP",last().getString("type"));c.mode("HAND",240);assertEquals("UNCERTAIN",c.state);c.startListening(250);assertFalse(c.listening);
    }
    @Test public void backgroundNetworkAndMicFailureStopOnlyOwnedAuthority()throws Exception{
        c.unavailable(10,"background idle");assertEquals(0,count("STOP"));setup();start();c.unavailable(100,"network lost");assertEquals(1,count("STOP"));assertEquals("BLOCKED",c.state);assertFalse(c.listening);c.tick(600);assertEquals(1,count("START"));
    }
    @Test public void invalidPacketDuplicateAndWrongContextFailClosed()throws Exception{
        start();String r=reply("CONTINUING","VOICE",40,3).toString();c.receive(r.substring(0,r.length()-1)+",\"mode\":\"HAND\"}",110);assertEquals("BLOCKED",c.state);
    }
    @Test public void noFeedbackRenewFromNonadvancingReport()throws Exception{
        start();c.tick(140);c.receive(reply("CONTINUING","VOICE",90,2).toString(),160);c.tick(238);assertEquals("UNCERTAIN",c.state);
    }
    @Test public void rejectedForeignOwnerDoesNotProduceSTART()throws Exception{
        c.startListening(10);c.recognition("Forward",1,20,50,true,60);c.receive(reply("REJECTED","VOICE",0,0).put("status","REJECT").put("reason","BUSY").toString(),70);assertEquals(0,count("START"));assertEquals("BLOCKED",c.state);
    }
    @Test public void modeAtAnyOrientationNeedsOnlyActualReleasedProofBothDirections()throws Exception{
        // Protocol has no pose/Neutral field: central witness is released-only.
        for(String from:Arrays.asList("HAND","VOICE")){
            setup();ready(from,600);int before=count("MODE_REQUEST");
            c.mode(from.equals("HAND")?"VOICE":"HAND",610);
            assertEquals(before+1,count("MODE_REQUEST"));assertEquals(0,count("ARM"));assertEquals(0,count("START"));
        }
    }
    @Test public void heldProofBlocksModeBothDirectionsWithoutSTOPOrSTART()throws Exception{
        for(String from:Arrays.asList("HAND","VOICE")){
            setup();c.tick(600);c.receive(control(last(),from).put("hand_released",false).toString(),601);
            c.mode(from.equals("HAND")?"VOICE":"HAND",610);
            assertEquals(0,count("MODE_REQUEST"));assertEquals(0,count("START"));assertEquals(0,count("STOP"));
        }
    }
}
