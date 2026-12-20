"""PC v2/Bridge + actual STM32 UART/Motion/Monitor/output adapter, virtual time.
Only network and peripheral IO are simulated. Each test gets isolated C statics.
"""
import ctypes
import heapq
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2]
VOICE=Path(os.environ.get("M92_VOICE_ROOT",str(ROOT.parent/"graduation-thesis-voice")))
sys.path.insert(0,str(VOICE/"tools/voice"))
from voice_control.core import Session,Parser
from voice_control.udp_transport import UDPClient,UDPSink,TransportError
from voice_control.pc_protocol import encode_request,decode_response,ProtocolError


class Network:
    def __init__(self, profile=1, tick=2000000, pc_rate=1):
        self.directory=tempfile.TemporaryDirectory(prefix="voice-session-host-")
        path=Path(self.directory.name)/"fixture.so"
        fixtures=Path(os.environ.get('M92_SESSION_FIXTURE_DIR',str(ROOT/'tests/icr_lite/build')))
        shutil.copyfile(fixtures/f"voice_session_{profile}.so",path)
        self.lib=ctypes.CDLL(str(path))
        self.lib.vs_receive.argtypes=(ctypes.c_char_p,ctypes.c_size_t,ctypes.c_char_p,ctypes.c_size_t)
        self.lib.vs_receive.restype=ctypes.c_size_t
        self.lib.vs_poll.argtypes=(ctypes.c_char_p,ctypes.c_size_t)
        self.lib.vs_poll.restype=ctypes.c_size_t
        self.lib.vs_init(ctypes.c_uint32(tick));self.t0=self.lib.vs_time()
        self.real=100.;self.base=100.;self.pc_rate=pc_rate
        self.events=[];self.counter=0;self.inbox=[];self.sent=[];self.responses=[]
        self.blocking=True;self.timeout=.15;self.control_rtt={1:.13074,2:.05649}
        self.up=.005;self.down=.005;self.drop_feedback=False;self.drop_stop=False
        self.delays={};self.mutate=lambda x:x;self.last_generation=None
        self.drop_authorities=set()

    def clock(self):return 100000.+(self.real-self.base)*self.pc_rate
    def ms(self):return (self.t0+round((self.real-self.base)*1000))&0xffffffff
    def later(self,delay,action):
        self.counter+=1;heapq.heappush(self.events,(self.real+delay,self.counter,action))
    def reply(self,raw):
        response=json.loads(raw);self.responses.append((self.real,response))
        if response['authority'] in self.drop_authorities:return
        if self.drop_feedback and response["authority"]=="CONTINUING":return
        delay=self.down
        match=next(((t,r) for t,r in reversed(self.sent) if r['request']==response['request']),None)
        if match and response['authority'] in ('AUTHORIZED','ACCEPTED'):
            delay=max(0,match[0]+self.control_rtt.get(response['request'],.020)-self.real)
        raw=json.dumps(self.mutate(response)).encode()
        self.later(delay,lambda:self.inbox.append(raw))
    def advance(self,seconds):
        end=self.real+max(0,seconds)
        while self.real<end-1e-10:
            step=min(end,self.real+.001,self.events[0][0] if self.events else end)
            self.real=max(self.real,step);self.lib.vs_tick(ctypes.c_uint32(self.ms()))
            buf=ctypes.create_string_buffer(513)
            for _ in range(2):
                n=self.lib.vs_poll(buf,len(buf))
                if not n:break
                self.reply(buf.raw[:n])
            while self.events and self.events[0][0]<=self.real+1e-10:
                _,_,action=heapq.heappop(self.events);action()
        self.real=end
    def inject(self,request,delay=0):
        raw=json.dumps(request).encode()
        def receive():
            out=ctypes.create_string_buffer(513);n=self.lib.vs_receive(raw,len(raw),out,len(out))
            if n:self.reply(out.raw[:n])
        self.later(delay,receive)
    def send(self,raw):
        request=json.loads(raw);self.sent.append((self.real,request))
        if self.drop_stop and request['type'] in ('STOP','CLOSE'):return len(raw)
        if request['type'] in ('START','KEEP'):self.last_generation=self.real
        self.inject(request,self.delays.get(request['request'],self.up));return len(raw)
    def setblocking(self,value):self.blocking=value
    def settimeout(self,value):self.blocking=True;self.timeout=value
    def recv(self,size):
        if self.blocking:
            end=self.real+self.timeout/self.pc_rate
            while not self.inbox and self.real<end-1e-10:
                self.advance(min(.001,end-self.real))
            if not self.inbox:raise TimeoutError('virtual response timeout')
        elif not self.inbox:raise BlockingIOError
        return self.inbox.pop(0)[:size]
    def close(self):pass


class VoiceSessionTests(unittest.TestCase):
    def network(self,**kwargs):
        n=Network(**kwargs);self.addCleanup(n.directory.cleanup)
        c=UDPClient(profile='B_LITE_DEVICE');c.socket=n
        p=patch('voice_control.udp_transport.time.monotonic',n.clock);p.start();self.addCleanup(p.stop)
        return n,c
    def start(self,n,c):
        s=Session(sink=UDPSink(c),clock=n.clock);s.recognize('forward')
        self.assertFalse(n.sent);self.assertTrue(s.confirm(s.pending_id),s.error)
        self.assertFalse(s.confirm(s.pending_id));return s
    def drive(self,n,c,seconds,publish=True):
        end=n.real+seconds
        while n.real<end and c.active:
            n.advance(.001);c.pump_keep(publish)
    def off(self,n,c):
        before=len(n.sent);n.advance(.6)
        self.assertFalse(n.lib.vs_authorized());self.assertFalse(n.lib.vs_output());self.assertEqual(n.lib.vs_ccr(),0)
        self.assertEqual(c.pump_keep(),[])
        with self.assertRaises(TransportError):c.start(Parser().parse('forward'))
        self.assertEqual(len(n.sent),before)
    def test_measured_slow_ARM_and_START_then_eighteen_keep_pulse(self):
        n,c=self.network();s=self.start(n,c)
        while c.active and c.keep_sent<18:n.advance(.001);s.sink.service()
        self.assertEqual(c.keep_sent,18);self.assertEqual(n.lib.vs_starts(),1)
        self.assertTrue(n.lib.vs_output());self.assertEqual(n.lib.vs_fault(),0)
        self.assertEqual(n.lib.vs_soft(),0)
        s.stop();self.assertEqual(c.state,'STOPPED');self.off(n,c)
    def test_ARM_alone_never_moves_and_expires_500ms(self):
        n,c=self.network();c.open();nonce=c.token
        self.assertFalse(n.lib.vs_authorized());n.advance(.501)
        with self.assertRaises(TransportError):c.start(Parser().parse('forward'))
        self.assertFalse(n.lib.vs_authorized());self.assertEqual(n.lib.vs_starts(),0)
        self.assertEqual(c.token,'');self.assertTrue(nonce)
    def test_single_use_nonce_rejects_second_start(self):
        n,c=self.network();self.start(n,c)
        request=dict(n.sent[1][1]);request['request']=c.request+10;n.inject(request)
        n.advance(.02)
        self.assertTrue(any(r['reason']=='ARM_CONSUMED' for _,r in n.responses))
        self.assertEqual(n.lib.vs_starts(),1);c.stop();self.off(n,c)
    def test_lost_KEEP_results_do_not_gate_publisher(self):
        n,c=self.network();self.start(n,c);n.lib.vs_drop_results(1)
        self.drive(n,c,.9)
        self.assertEqual(c.state,'ACTIVE');self.assertEqual(n.lib.vs_fault(),0);self.assertEqual(n.lib.vs_starts(),1)
        n.lib.vs_drop_results(0);c.stop();self.off(n,c)
    def test_downlink_113ms_status_delay_keeps_source_independent(self):
        n,c=self.network();self.start(n,c);n.down=.113045
        self.drive(n,c,.9);self.assertEqual(c.state,'ACTIVE');c.stop();self.off(n,c)
    def test_PC_disconnect_STOP_loss_is_within_460ms_from_last_generation(self):
        n,c=self.network();self.start(n,c);self.drive(n,c,.12)
        generation=n.last_generation;n.lib.vs_drop_stops(1);n.drop_stop=True
        end=generation+.460
        while n.real<end and n.lib.vs_authorized():n.advance(.001)
        self.assertFalse(n.lib.vs_authorized());self.assertLessEqual(n.real-generation,.461)
        self.assertEqual(n.lib.vs_starts(),1);self.assertEqual(n.lib.vs_first_fault(),0)
    def test_feedback_loss_and_STOP_loss_within_conditional_610ms(self):
        n,c=self.network();self.start(n,c);self.drive(n,c,.1)
        last=c.device.health_received;start_real=n.base+(last-100000.)/n.pc_rate
        n.drop_feedback=True;n.drop_stop=True;n.lib.vs_drop_stops(1)
        # Drain packets already in flight; use actual last valid receipt after that.
        try:self.drive(n,c,.25)
        except TransportError:pass
        last=c.device.health_received;start_real=n.base+(last-100000.)/n.pc_rate
        while n.real<start_real+.610 and n.lib.vs_authorized():n.advance(.001)
        self.assertEqual(c.state,'UNCERTAIN');self.assertFalse(n.lib.vs_authorized())
        self.assertLessEqual(n.real-start_real,.611);self.assertEqual(n.lib.vs_starts(),1)
    def test_delayed_heartbeat_does_not_renew_age_at_arrival_or_restart(self):
        n,c=self.network();self.start(n,c);self.drive(n,c,.07)
        old=dict(n.sent[-1][1]);old['request']+=100;n.inject(old,.4)
        n.lib.vs_drop_stops(1);n.advance(.6)
        self.assertFalse(n.lib.vs_authorized());self.assertEqual(n.lib.vs_starts(),1)
    def test_duplicate_and_regressing_timestamps_never_renew_source(self):
        n,c=self.network();self.start(n,c);self.drive(n,c,.1)
        old=dict(n.sent[-1][1]);before=n.lib.vs_source();n.inject(old);n.advance(.002)
        self.assertEqual(n.lib.vs_source(),before)
        old['request']+=10;old['elapsed']=0;n.inject(old);n.advance(.03)
        self.assertFalse(n.lib.vs_authorized());self.assertEqual(n.lib.vs_starts(),1)
    def test_future_or_rollover_elapsed_is_rejected(self):
        for elapsed in (4000,0xffffffff):
            n,c=self.network();self.start(n,c)
            req={'v':2,'type':'KEEP','source':'VOICE','session':c.session,'request':3,'token':c.token,'active':2,'elapsed':elapsed}
            n.inject(req);n.advance(.03);self.assertFalse(n.lib.vs_authorized())
    def test_wrong_nonce_cannot_keep_or_restore_context(self):
        n,c=self.network();self.start(n,c)
        req={'v':2,'type':'KEEP','source':'VOICE','session':c.session,'request':3,'token':'a'*32,'active':2,'elapsed':1}
        n.inject(req);n.advance(.03);self.assertFalse(n.lib.vs_authorized());self.assertEqual(n.lib.vs_starts(),1)
    def test_bridge_reset_cannot_restart_and_UART_guard_stops(self):
        n,c=self.network();self.start(n,c);n.lib.vs_bridge_reset()
        try:self.drive(n,c,.25)
        except TransportError:pass
        self.off(n,c);self.assertEqual(n.lib.vs_starts(),1)
    def test_UART_loss_preserves_original_160ms_guard(self):
        n,c=self.network();self.start(n,c);n.lib.vs_uart(0);cut=n.real
        try:self.drive(n,c,.25)
        except TransportError:pass
        self.assertFalse(n.lib.vs_authorized());self.assertLessEqual(n.real-cut,.251);self.off(n,c)
    def test_blocked_STM32_TX_owner_fails_closed_not_masked_by_publisher(self):
        n,c=self.network();self.start(n,c);n.lib.vs_hold_tx(1)
        try:self.drive(n,c,.3)
        except TransportError:pass
        self.assertFalse(n.lib.vs_authorized());self.assertFalse(n.lib.vs_output())
        n.lib.vs_hold_tx(0);n.advance(.15);self.assertFalse(n.lib.vs_authorized())
    def test_Hand_STOP_retires_cache_and_late_results_cannot_resume(self):
        n,c=self.network();self.start(n,c);n.lib.vs_hand_stop()
        try:self.drive(n,c,.2)
        except TransportError:pass
        self.assertIn(c.state,('REVOKED','UNCERTAIN','REJECTED'));self.off(n,c)
    def test_clock_rate_extremes_and_Bridge_uint32_rollover(self):
        for rate in (.9901,1.01):
            n,c=self.network(pc_rate=rate,tick=0xffffff00);self.start(n,c);self.drive(n,c,.9)
            self.assertEqual(c.state,'ACTIVE');self.assertEqual(n.lib.vs_starts(),1);c.stop();self.off(n,c)
    def test_PC_monotonic_regression_is_uncertain(self):
        n,c=self.network();self.start(n,c);n.pc_rate=-1
        with self.assertRaises(TransportError):c.pump_keep()
        self.assertEqual(c.state,'UNCERTAIN');self.off(n,c)
    def test_reordered_duplicate_feedback_does_not_restore_or_roll_back(self):
        n,c=self.network();self.start(n,c);self.drive(n,c,.15)
        old=next(r for _,r in n.responses if r['authority']=='CONTINUING');report=c.device.report
        n.inbox.extend([json.dumps(old).encode()]*3);c.pump_keep()
        self.assertGreaterEqual(c.device.report,report);c.stop();n.inbox.append(json.dumps(old).encode());self.off(n,c)
    def test_VM_OFF_outputs_remain_inhibited(self):
        n,c=self.network(profile=0);self.start(n,c);self.drive(n,c,.7)
        self.assertTrue(n.lib.vs_authorized());self.assertFalse(n.lib.vs_output());self.assertEqual(n.lib.vs_ccr(),0)
        c.stop();self.off(n,c)
    def test_existing_four_second_limit_terminates_once(self):
        n,c=self.network();self.start(n,c)
        self.drive(n,c,4.2)
        self.assertIn(c.state,('LIMIT','REVOKED','UNCERTAIN'));self.assertEqual(n.lib.vs_starts(),1)
        self.assertFalse(n.lib.vs_authorized());self.assertEqual(n.lib.vs_first_fault(),0)
    def test_v1_device_motion_is_not_silently_admitted(self):
        n,c=self.network();n.inject({'v':1,'type':'OPEN','source':'VOICE','session':c.session,'request':1})
        n.advance(.02);self.assertTrue(any(r['reason']=='VERSION' for _,r in n.responses));self.assertEqual(n.lib.vs_starts(),0)

    def test_source_loss_460_plus_STM32_20ms_service_allowance(self):
        n,c=self.network();self.start(n,c);self.drive(n,c,.12)
        generation=n.last_generation;n.lib.vs_service_period(20);n.lib.vs_drop_stops(1);n.drop_stop=True
        while n.real<generation+.480 and n.lib.vs_authorized():n.advance(.001)
        self.assertFalse(n.lib.vs_authorized());self.assertLessEqual(n.real-generation,.481)
        self.assertEqual(n.lib.vs_starts(),1)

    def test_feedback_loss_610_plus_20ms_service_allowance(self):
        n,c=self.network();self.start(n,c);self.drive(n,c,.12)
        n.lib.vs_service_period(20);n.drop_feedback=True;n.drop_stop=True;n.lib.vs_drop_stops(1)
        try:self.drive(n,c,.25)
        except TransportError:pass
        last=n.base+(c.device.health_received-100000.)/n.pc_rate
        while n.real<last+.630 and n.lib.vs_authorized():n.advance(.001)
        self.assertFalse(n.lib.vs_authorized());self.assertLessEqual(n.real-last,.631)

    def test_Bridge_service_pause_does_not_publish_after_expiry_on_resume(self):
        n,c=self.network();self.start(n,c);n.lib.vs_bridge_online(0);n.advance(.5)
        self.assertFalse(n.lib.vs_authorized());n.lib.vs_bridge_online(1)
        try:self.drive(n,c,.1)
        except TransportError:pass
        n.advance(.1);self.assertFalse(n.lib.vs_authorized());self.assertEqual(n.lib.vs_starts(),1)

    def test_four_directions_share_existing_backend(self):
        for phrase in ('forward','backward','turn left','turn right'):
            n,c=self.network();c.start(Parser().parse(phrase));self.drive(n,c,.15)
            self.assertEqual(n.lib.vs_starts(),1);self.assertEqual(n.lib.vs_fault(),0);c.stop();self.off(n,c)

    def test_status_cannot_substitute_for_lost_actual_ACCEPTED(self):
        n,c=self.network();n.drop_authorities={'ACCEPTED'}
        with self.assertRaises(TransportError):c.start(Parser().parse('forward'))
        self.assertEqual(c.state,'UNCERTAIN');self.assertEqual(c.keep_sent,0)
        self.off(n,c);self.assertEqual(n.lib.vs_starts(),1)

    def test_expired_buffered_feedback_does_not_extend_health(self):
        n,c=self.network();self.start(n,c);n.mutate=lambda r:{**r,'elapsed':0} if r['authority']=='CONTINUING' else r
        with self.assertRaises(TransportError):self.drive(n,c,.25)
        self.assertEqual(c.state,'UNCERTAIN');self.off(n,c)

    def test_STOP_loss_near_central_clock_zero_cannot_turn_query_into_renewal(self):
        n,c=self.network(tick=0xfffffe00);self.start(n,c);n.lib.vs_drop_stops(1)
        generation=n.last_generation;n.advance(.47)
        self.assertFalse(n.lib.vs_authorized());self.assertEqual(n.lib.vs_starts(),1)
        self.assertLessEqual(((n.lib.vs_stop_time()-n.t0)&0xffffffff)/1000-(generation-n.base),.461)

    def test_clock_bound_math_and_silence_margin(self):
        for ratio in (.9901,1.,1.01):
            self.assertLess(.148/ratio,.150)
            for elapsed_real in range(0,5000,7):
                elapsed=int(elapsed_real*ratio)
                lower=elapsed*1000//1010-2
                self.assertLessEqual(lower,elapsed_real)
                # Genuine UART beacon minted before deadline cannot extend it.
                for service in (0,1,20):
                    last_proof=lower+300-1
                    expiry=last_proof+160+service
                    self.assertLessEqual(expiry,elapsed_real+460+service)

    def test_OFF_and_HAND_exclude_Voice_ARM(self):
        for mode in (0,1):
            n,c=self.network();n.lib.vs_mode(mode);n.advance(.05)
            with self.assertRaises(TransportError):c.open()
            self.assertFalse(n.lib.vs_authorized());self.assertEqual(n.lib.vs_starts(),0)

    def test_mode_change_invalidates_active_nonce_and_publisher(self):
        n,c=self.network();self.start(n,c);n.lib.vs_mode(1)
        try:self.drive(n,c,.15)
        except TransportError:pass
        self.assertFalse(n.lib.vs_authorized());self.assertEqual(n.lib.vs_starts(),1);self.off(n,c)

    def test_duplicate_heartbeats_do_not_create_negative_ACK_failure(self):
        n,c=self.network();self.start(n,c)
        for _ in range(500):
            n.advance(.001);before=c.keep_sent;c.pump_keep()
            if c.keep_sent!=before:n.inject(dict(n.sent[-1][1]),.007)
        self.assertEqual(c.state,'ACTIVE');self.assertEqual(n.lib.vs_starts(),1);c.stop();self.off(n,c)

    def test_close_invalidates_unused_ARM_nonce(self):
        n,c=self.network();c.open();self.assertTrue(c.token);c.close()
        self.assertEqual(c.token,'');self.assertIsNone(c.device.arm_received)
        n.advance(.1);self.assertFalse(n.lib.vs_authorized())

    def test_stationary_mode_roundtrips_require_new_confirmed_session_and_reject_old_source(self):
        n,c=self.network()
        for index in range(3):
            s=Session(sink=UDPSink(c),clock=n.clock);before=len(n.sent)
            s.recognize('forward');self.assertEqual(len(n.sent),before)
            self.assertTrue(s.confirm(s.pending_id),s.error)
            self.drive(n,c,.2)
            old=next(dict(r) for _,r in reversed(n.sent) if r['type']=='KEEP')
            old_token,old_epoch=c.token,c.device.epoch
            c.stop();c.close();n.advance(.25)
            n.lib.vs_mode(1);n.advance(.05)
            n.lib.vs_mode(4);n.advance(.05)
            n.inject(old);n.advance(.02)
            self.assertEqual(n.lib.vs_starts(),index+1)
            self.assertFalse(n.lib.vs_authorized());self.assertFalse(n.lib.vs_output())
            fresh=UDPClient(profile='B_LITE_DEVICE');fresh.socket=n;fresh.open()
            self.assertNotEqual(fresh.session,c.session)
            self.assertNotEqual(fresh.token,old_token);self.assertNotEqual(fresh.device.epoch,old_epoch)
            self.assertIsNone(fresh.device.health_received)
            self.assertFalse(n.lib.vs_authorized()) # ARM-only cannot restart.
            # CLOSE is one-way. Admit the next test round only after the same
            # fixture stationary interval; do not assume its cached STATUS has
            # the new epoch after just20ms (<STATUS40ms).
            fresh.close();n.advance(.25)
            c=UDPClient(profile='B_LITE_DEVICE');c.socket=n


if __name__=='__main__':unittest.main(verbosity=2)
