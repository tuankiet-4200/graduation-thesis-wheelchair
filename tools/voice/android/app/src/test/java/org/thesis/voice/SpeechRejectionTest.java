package org.thesis.voice;
import org.junit.*;
import static org.junit.Assert.*;

public class SpeechRejectionTest extends DeviceControllerTest {
    @Test public void idleUnusableUtteranceDoesNotNeedRecoveryOrAuthorizePrefix(){
        c.startListening(10);c.unrecognizedSpeech(60,1,"Incomplete/repetitive speech");
        assertTrue(c.listening);assertFalse(c.localAudioError);assertEquals(0,count("ARM"));assertEquals(0,count("STOP"));
        c.recognition("Forward",1,20,50,true,70);assertEquals(0,count("ARM")); // consumed rejected job
        c.recognition("Forward",2,80,100,true,110);assertEquals(1,count("ARM"));assertEquals(0,count("START"));
    }
    @Test public void activeRejectedSpeechStillStopsAndNeedsNewOffProofAndSpeech()throws Exception{
        start();c.unrecognizedSpeech(110,2,"Incomplete/repetitive speech");
        assertEquals("STOP",last().getString("type"));assertEquals(1,count("STOP"));assertTrue(c.listening);
        c.receive(reply("STOPPED","VOICE",0,3).put("epoch","2222222222222222").toString(),120);
        assertFalse(c.localAudioError);assertTrue(c.listening);assertEquals(1,count("START"));
        c.recognition("Forward",3,130,150,true,160);assertEquals(1,count("ARM"));
        ready("VOICE",600);c.recognition("Backward",4,620,650,true,660);assertEquals(2,count("ARM"));
        assertEquals(1,count("START")); // only a NEW actual ARM/START ACK can move
    }
    @Test public void ambiguousAuthorizationAndGenuineFeedbackFailureRemainBlocked()throws Exception{
        c.startListening(10);c.recognition("Forward",1,20,50,true,60);c.unrecognizedSpeech(65,2,"budget hit");
        assertEquals("BLOCKED",c.state);assertEquals(0,count("START"));assertFalse(c.listening);
        setup();start();c.tick(238);assertEquals("UNCERTAIN",c.state);
        c.unrecognizedSpeech(240,2,"budget hit");assertEquals("UNCERTAIN",c.state);assertFalse(c.listening);
        assertFalse(c.recoverLocalAudio(250,true));
    }
    @Test public void faultModeAndOrdinaryWorkerTimeoutCannotUseSpeechRejectionToRecover()throws Exception{
        start();c.tick(140);c.receive(reply("FAULT","VOICE",0,3).put("epoch","2222222222222222").put("reason","CENTRAL_FAULT").toString(),150);
        c.unrecognizedSpeech(160,2,"budget hit");assertEquals("FAULT",c.state);assertFalse(c.listening);
        setup();c.startListening(10);c.localAudioFailure(50,"ASR2s job deadline");
        assertTrue(c.localAudioError);assertFalse(c.listening);c.unrecognizedSpeech(60,1,"late rejected job");
        assertTrue(c.localAudioError);assertEquals(0,count("START"));
    }
}
