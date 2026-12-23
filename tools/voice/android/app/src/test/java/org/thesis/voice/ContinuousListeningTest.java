package org.thesis.voice;
import org.junit.*;
import static org.junit.Assert.*;
import org.json.*;

public class ContinuousListeningTest extends DeviceControllerTest {
    @Test public void normalTerminalKeepsListeningButRequiresPostTerminalOffProof()throws Exception{
        for(String terminal:new String[]{"COMPLETED","LIMIT"}){
            setup();start();c.tick(140);
            c.receive(reply(terminal,"VOICE",0,3).put("epoch","2222222222222222").toString(),155);
            assertTrue(c.listening);assertTrue(c.connected);assertFalse(c.audioPreparationReady(156));
            c.recognition("Forward",2,160,180,true,190);assertEquals(1,count("ARM"));
            ready("VOICE",600);assertTrue(c.listening);
            c.recognition("Forward",3,620,650,true,660);assertEquals(2,count("ARM"));
            assertEquals(1,count("START")); // No replay/start until real new ARM ACK.
        }
    }
    @Test public void STOPAckKeepsListeningNoStaleCommandAndFreshAuthorization()throws Exception{
        start();c.recognition("Stop",2,100,130,true,140);
        c.receive(reply("STOPPED","VOICE",0,3).put("epoch","2222222222222222").toString(),160);
        assertTrue(c.listening);assertTrue(c.connected);assertFalse(c.audioPreparationReady(161));
        c.recognition("Forward",3,100,170,true,180);assertEquals(1,count("ARM"));
        ready("VOICE",600);assertTrue(c.audioPreparationReady(602));
        c.recognition("Backward",4,620,650,true,660);assertEquals(2,count("ARM"));
    }
    @Test public void queryInFlightQueuesOnlyOneExplicitModeSelection()throws Exception{
        c.tick(600);JSONObject query=last();c.mode("HAND",610);
        assertEquals(0,count("MODE_REQUEST"));assertFalse(c.listening);
        c.receive(control(query,"VOICE").toString(),620);assertEquals(1,count("MODE_REQUEST"));
        JSONObject mode=last();c.receive(control(mode,"HAND").toString(),640);
        assertEquals("HAND",c.mode);assertEquals(0,count("START"));
    }
    @Test public void modeNeedsReleasedHandAndQueryTimeoutNeverAuthorizesIt()throws Exception{
        c.tick(600);JSONObject query=last();c.mode("VOICE",610);
        c.receive(control(query,"HAND").put("hand_released",false).toString(),620);
        assertEquals(0,count("MODE_REQUEST"));assertTrue(events.stream().anyMatch(x->x.contains("released-Hand proof missing")));
        setup();c.tick(600);c.mode("HAND",610);c.tick(750);assertEquals(0,count("MODE_REQUEST"));
    }
    @Test public void actualCentralFaultWithAdvancedEpochIsFaultNotTransportMismatch()throws Exception{
        start();c.tick(140);c.receive(reply("FAULT","VOICE",0,3).put("reason","CENTRAL_FAULT").put("epoch","2222222222222222").toString(),150);
        assertEquals("FAULT",c.state);assertTrue(c.fault);assertFalse(c.listening);
        ready("VOICE",600);c.startListening(620);assertFalse(c.listening);assertEquals(1,count("START"));
        c.mode("HAND",630);assertEquals(0,count("MODE_REQUEST"));
    }
    @Test public void priorityStopInvalidatesOldQueryRouteWithoutTransportLatch()throws Exception{
        c.startListening(10);c.tick(600);JSONObject old=last();c.stop(610,"red STOP button");
        JSONObject stopped=reply("STOPPED","VOICE",0,2);
        c.receive(control(old,"VOICE").put("status","REJECT").put("reason","BUSY").toString(),620);
        c.receive(stopped.toString(),630);assertEquals("STOPPED",c.state);assertTrue(c.listening);
        ready("VOICE",1200);assertTrue(c.audioPreparationReady(1202));assertEquals(0,count("START"));
    }
}
