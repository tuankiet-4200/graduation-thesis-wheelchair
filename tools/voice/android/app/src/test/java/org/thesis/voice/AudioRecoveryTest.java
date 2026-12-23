package org.thesis.voice;
import org.junit.*;
import static org.junit.Assert.*;
import org.json.*;

/** Real owner with fake wire; idle local ASR recovery never clears a transport latch. */
public class AudioRecoveryTest extends DeviceControllerTest {
    @Test public void idleLocalFailureDoesNotSTOPHANDOrLatchTransport()throws Exception{
        ready("HAND",600);int stops=count("STOP");c.localAudioFailure(620,"ASR deadline");
        assertEquals(stops,count("STOP"));assertEquals("ASR_ERROR",c.state);assertTrue(c.connected);assertFalse(c.listening);
        assertFalse(c.recoverLocalAudio(630,true));ready("HAND",1200);
        assertFalse(c.recoverLocalAudio(1202,false));assertTrue(c.recoverLocalAudio(1203,true));
        assertFalse(c.listening);assertEquals("PAUSED",c.state);assertEquals(0,count("ARM"));
        c.mode("VOICE",1210);assertEquals("MODE_REQUEST",last().getString("type"));
    }
    @Test public void oldInflightReadCannotRecoverEvenWhenReceiptAfterFailure()throws Exception{
        c.tick(600);JSONObject q=last();c.localAudioFailure(610,"mic failed");c.receive(control(q,"VOICE").toString(),620);
        assertFalse(c.recoverLocalAudio(621,true));ready("VOICE",1200);assertTrue(c.recoverLocalAudio(1202,true));
    }
    @Test public void activeASRfailureSTOPAckAndNewOffProofRequired()throws Exception{
        start();c.localAudioFailure(100,"ASR deadline");assertEquals("STOP",last().getString("type"));assertEquals(1,count("START"));
        assertFalse(c.recoverLocalAudio(110,true));c.receive(reply("STOPPED","VOICE",0,3).toString(),120);
        assertEquals("ASR_ERROR",c.state);assertFalse(c.recoverLocalAudio(130,true));
        ready("VOICE",600);assertTrue(c.recoverLocalAudio(602,true));assertFalse(c.listening);
        c.recognition("Forward",2,620,630,true,640);assertEquals(1,count("START"));
        c.startListening(650);c.recognition("Forward",3,660,680,true,690);assertEquals(2,count("ARM"));
    }
    @Test public void ambiguousARMandSTARTareNeverLocalRecoverable()throws Exception{
        c.startListening(10);c.recognition("Forward",1,20,50,true,60);c.localAudioFailure(65,"ASR failed during ARM");
        ready("VOICE",600);assertFalse(c.recoverLocalAudio(602,true));assertFalse(c.listening);assertEquals(0,count("START"));
        setup();c.startListening(10);c.recognition("Forward",1,20,50,true,60);c.receive(reply("AUTHORIZED","VOICE",0,1).toString(),70);
        c.localAudioFailure(75,"ASR during START");ready("VOICE",600);assertFalse(c.recoverLocalAudio(602,true));assertEquals(1,count("START"));
    }
    @Test public void failedSTOPAndFeedbackSilenceStayProtected()throws Exception{
        start();c.localAudioFailure(100,"ASR failed");c.tick(250);ready("VOICE",600);assertFalse(c.recoverLocalAudio(602,true));
        setup();start();c.tick(238);c.localAudioFailure(240,"ASR too");ready("VOICE",600);assertFalse(c.recoverLocalAudio(602,true));
    }
    @Test public void recoveryRequiresActualOffStationaryAndNoAuthorityOrFault()throws Exception{
        for(String bad:new String[]{"stationary","output_off","authority","fault"}){
            setup();c.localAudioFailure(10,"ASR failed");c.tick(600);JSONObject r=control(last(),"VOICE").put(bad,bad.equals("authority")||bad.equals("fault"));c.receive(r.toString(),601);
            assertFalse(c.recoverLocalAudio(602,true));
        }
    }
    @Test public void centralFaultLatchesEvenWhenMicFailureLocal()throws Exception{
        c.localAudioFailure(10,"ASR failed");c.tick(600);c.receive(control(last(),"VOICE").put("fault",true).put("state","FAULT").toString(),601);
        ready("VOICE",1200);assertFalse(c.recoverLocalAudio(1202,true));c.mode("HAND",1210);assertNotEquals("MODE_REQUEST",last().getString("type"));
    }
    @Test public void localErrorCanSwitchStationaryModeButCannotStartListeningBeforeRecovery()throws Exception{
        c.localAudioFailure(10,"ASR failed");ready("VOICE",600);c.mode("HAND",610);assertEquals("MODE_REQUEST",last().getString("type"));
        c.receive(control(last(),"HAND").toString(),620);c.startListening(630);assertFalse(c.listening);assertEquals(0,count("ARM"));
    }
    @Test public void strictFreshnessAndWorkerDrainNoReplay()throws Exception{
        c.localAudioFailure(10,"ASR failed");ready("VOICE",600);assertFalse(c.recoverLocalAudio(1601,true));
        ready("VOICE",1800);assertTrue(c.recoverLocalAudio(1802,true));c.startListening(1810);
        c.recognition("Forward",1,100,120,true,1820);assertEquals(0,count("ARM"));
    }
    @Test public void modeButtonWithOwnedMotionStopsAndNeverKeepsWithoutMic()throws Exception{
        start();c.mode("HAND",100);assertEquals("STOP",last().getString("type"));assertFalse(c.listening);
        c.tick(140);assertEquals(0,count("MODE_REQUEST"));assertEquals(0,count("KEEP"));
        c.receive(reply("STOPPED","VOICE",0,3).toString(),145);ready("VOICE",600);
        assertEquals(0,count("MODE_REQUEST")); // A fresh explicit mode tap is required.
    }
    @Test public void deviceProfileUsesMeasuredCorrectBoundedInferenceOnly(){
        AsrProfile p=new AsrProfile();p.measured(2,2100,true);p.measured(4,1200,false);
        try{p.selected();fail();}catch(IllegalStateException expected){}
        p.measured(4,400,true);p.measured(6,300,true);p.measured(2,2000,true);assertEquals(6,p.selected());assertEquals(300,p.measuredMs());
    }
}
