"""MODE_WAIT via real PC owner/codec/transport and fake datagrams; no hardware."""
import copy
import json
from pathlib import Path
import unittest
import io
import threading
from queue import Queue
from unittest.mock import patch

from voice_control.core import Intent
from voice_control.interactive import Interactive
from voice_control.operator_console import message,Console
from voice_control.udp_transport import UDPClient
from test_interactive import Clock,FakeWorkers

R=Path(__file__).resolve().parents[3]
FIXTURE=json.loads((R/'docs/testing/evidence/M10_VOICE_TERMINAL_FIX/mode_wait_software_20261221_01/retained_fixture.json').read_text())


class Backend:
    def __init__(self,clock):
        self.clock=clock;self.mode='HAND';self.stationary=True;self.sent=[];self.sockets=[]
        self.arm_hook=None;self.start_hook=None;self.start_timeout=False;self.arm_timeout=False;self.arm_bad=False
        self.arm_response=None
    def socket(self):
        s=Socket(self);self.sockets.append(s);return s


class Socket:
    def __init__(self,backend):self.b=backend;self.incoming=[];self.closed=False
    def connect(self,peer):assert peer==('192.168.4.1',8765)
    def settimeout(self,n):pass
    def setblocking(self,n):pass
    def send(self,data):
        q=json.loads(data);self.b.sent.append(q);kind=q['type']
        r=dict(v=2,kind='B_LITE_DEVICE',bridge='RECEIVED',session=q['session'],request=q['request'],source='VOICE',status='ACK',authority='STOPPED',reason='OK',mode=self.b.mode,state='IDLE',active=0,token='',epoch='1'*16,elapsed=0,report=int(self.b.clock()*1000))
        if kind=='ARM':
            if self.b.mode=='HAND':r.update(status='REJECT',authority='REJECTED',reason='WRONG_MODE',epoch='0'*16,report=0)
            elif not self.b.stationary:r.update(status='REJECT',authority='REJECTED',reason='CENTRAL_NOT_STATIONARY')
            else:r.update(authority='AUTHORIZED',token='b'*32)
            if self.b.arm_response is not None:r=copy.deepcopy(self.b.arm_response);r['session']=q['session']
            if self.b.arm_bad:r.update(token='b'*32) # inconsistent authority cannot be MODE_WAIT
            if self.b.arm_hook:self.b.arm_hook()
            if self.b.arm_timeout:return len(data)
        elif kind=='START':
            r.update(authority='ACCEPTED',active=q['request'],state='ACTIVE',token='b'*32)
            if self.b.start_hook:self.b.start_hook()
            if self.b.start_timeout:return len(data)
        elif kind=='KEEP':r.update(authority='CONTINUING',reason='CENTRAL_STATUS',active=q['active'],state='ACTIVE',token=q['token'])
        if kind!='CLOSE':self.incoming.append(json.dumps(r).encode())
        return len(data)
    def recv(self,n):
        if self.incoming:self.b.clock.advance(.01);return self.incoming.pop(0)
        self.b.clock.advance(.15);raise TimeoutError('timed out')
    def close(self):self.closed=True


class Tests(unittest.TestCase):
    def setUp(self):
        self.clock=Clock();self.workers=FakeWorkers();self.backend=Backend(self.clock);self.reports=[];self.clients=[];self.sequence=0
        self.now_patch=patch('voice_control.udp_transport.time.monotonic',self.clock);self.now_patch.start();self.addCleanup(self.now_patch.stop)
        def factory():
            c=UDPClient('192.168.4.1',8765,.15,'B_LITE_DEVICE');c.socket=self.backend.socket();self.clients.append(c);return c
        self.app=Interactive(self.workers,factory,self.reports.append,self.clock)
    def speech(self,text='forward'):
        self.sequence+=1;start=self.clock()+.01;self.clock.advance(.3)
        self.app.recognition(dict(sequence=self.sequence,text=text,started=start,ended=self.clock()-.01,complete=True,asr_s=.1))
    def confirm(self):
        self.clock.advance(.01);self.app.key('/confirm '+str(self.app.session.pending_id),self.clock())
    def kinds(self):return [q['type'] for q in self.backend.sent]
    def mismatch(self):
        self.speech();self.confirm();self.assertTrue(self.app.mode_wait);self.assertFalse(self.app.blocked)
    def test_retained_confirm11_enters_wait_and_closes_locally_no_STOP_CLOSE(self):
        self.backend.arm_response=FIXTURE['hand_arm_refusal']['response']
        self.mismatch();c=self.clients[-1]
        self.assertEqual(self.kinds(),['ARM']);self.assertTrue(self.backend.sockets[-1].closed)
        self.assertIsNone(self.app.client);self.assertIsNone(self.app.session.pending)
        self.assertFalse(c.token);self.assertFalse(c.active);self.assertFalse(c.pending);self.assertIsNone(c.device.epoch);self.assertIsNone(c.device.arm_received)
        self.assertTrue(self.workers.signals.enabled.is_set())
        self.assertTrue(any(e['event']=='MODE_WAIT' for e in self.reports))
        self.assertIn('MODE_WAIT',message(next(e for e in self.reports if e['event']=='CONFIRM_RESULT')))
    def test_no_poll_or_restart_and_repeated_explicit_HAND_refusal(self):
        self.mismatch();old_id=self.app.session.pending_id;old_start=self.clock()-.1
        for _ in range(50):self.clock.advance(.01);self.app.poll()
        self.assertEqual(self.kinds(),['ARM'])
        self.app.key('/confirm '+str(old_id),self.clock());self.assertEqual(self.kinds(),['ARM'])
        self.app.recognition(dict(sequence=99,text='backward',started=old_start,ended=self.clock()-.01));self.assertIsNone(self.app.session.pending)
        self.sequence=99;self.speech('backward');self.assertEqual(self.kinds(),['ARM'])
        self.confirm();self.assertEqual(self.kinds(),['ARM','ARM']);self.assertTrue(self.app.mode_wait)
        self.assertNotEqual(self.clients[0].session,self.clients[1].session)
    def test_switch_then_new_speech_manual_confirm_checks_central_before_START(self):
        self.mismatch();self.backend.mode='VOICE'
        for _ in range(5):self.clock.advance(.01);self.app.poll()
        self.assertEqual(self.kinds(),['ARM']);self.assertTrue(self.app.mode_wait)
        self.speech('backward');self.assertEqual(self.kinds(),['ARM'])
        self.confirm();self.assertEqual(self.kinds(),['ARM','ARM','START'])
        self.assertFalse(self.app.mode_wait);self.assertFalse(self.app.blocked);self.assertEqual(self.app.client.state,'ACTIVE')
        self.assertEqual(self.backend.sent[-1]['command']['intent'],'BACKWARD')
        self.assertNotEqual(self.backend.sent[0]['session'],self.backend.sent[1]['session'])
        ready=next(e for e in self.reports if e['event']=='MODE_READY');self.assertEqual(ready['response']['authority'],'AUTHORIZED');self.assertEqual(ready['response']['mode'],'VOICE')
    def test_stationary_refusal_after_wait_blocks_and_no_START(self):
        self.mismatch();self.backend.mode='VOICE';self.backend.stationary=False
        self.speech();self.confirm();self.assertNotIn('START',self.kinds());self.assertTrue(self.app.blocked);self.assertFalse(self.app.mode_wait)
    def test_STOP_and_worker_failure_during_ARM_still_prevent_START(self):
        for fail in ('STOP','worker'):
            with self.subTest(fail=fail):
                self.setUp();self.mismatch();self.backend.mode='VOICE'
                self.backend.arm_hook=self.workers.signals.stop if fail=='STOP' else lambda:setattr(self.workers,'good',False)
                self.speech();self.confirm();self.assertNotIn('START',self.kinds());self.assertTrue(self.app.blocked)
                self.assertIn('STOP',self.kinds())
    def test_START_timeout_after_wait_is_genuine_BLOCKED_never_mode_wait(self):
        self.mismatch();self.backend.mode='VOICE';self.backend.start_timeout=True
        self.speech();self.confirm();self.assertEqual(self.kinds().count('START'),1)
        end=next(e for e in reversed(self.reports) if e['event']=='TRANSPORT_END')
        self.assertEqual(end['reason'],'START not confirmed; no replay')
        result=next(e for e in reversed(self.reports) if e['event']=='CONFIRM_RESULT')
        self.assertIsNone(result.get('unconfirmed_operation'))
        self.assertTrue(self.app.blocked);self.assertFalse(self.app.mode_wait)
        self.speech();self.confirm();self.assertEqual(self.kinds().count('START'),1)
    def test_ARM_timeout_is_labeled_before_START_and_remains_BLOCKED(self):
        p=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_normal_PNLyMW/voice_events.jsonl'
        retained=next(e for e in map(json.loads,p.read_text().splitlines())
                      if e['event']=='TRANSPORT_END' and e['state']=='UNCERTAIN')
        self.assertEqual([t['type'] for t in retained['request_trace']],['ARM'])
        self.assertIsNone(retained['request_trace'][0]['receive_monotonic_s'])
        self.backend.mode='VOICE';self.backend.arm_timeout=True
        self.speech();self.confirm()
        self.assertTrue(self.app.blocked);self.assertFalse(self.app.mode_wait)
        self.assertNotIn('START',self.kinds());self.assertIn('STOP',self.kinds())
        result=next(e for e in reversed(self.reports) if e['event']=='CONFIRM_RESULT')
        end=next(e for e in reversed(self.reports) if e['event']=='TRANSPORT_END')
        self.assertEqual(result['unconfirmed_operation'],'ARM')
        self.assertIn('ARM not confirmed; no START sent',message(result))
        self.assertEqual(end['reason'],'ARM not confirmed; START not sent; no replay')
        self.speech();self.confirm();self.assertEqual(self.kinds().count('ARM'),1)
    def test_STOP_or_bad_health_with_HAND_rejection_not_a_recoverable_mode_wait(self):
        for fail in ('STOP','worker','timeout','token'):
            with self.subTest(fail=fail):
                self.setUp()
                if fail=='STOP':self.backend.arm_hook=self.workers.signals.stop
                elif fail=='worker':self.backend.arm_hook=lambda:setattr(self.workers,'good',False)
                elif fail=='timeout':self.backend.arm_timeout=True
                else:self.backend.arm_bad=True
                self.speech();self.confirm();self.assertTrue(self.app.blocked);self.assertFalse(self.app.mode_wait);self.assertNotIn('START',self.kinds())
    def test_existing_BLOCKED_or_failed_never_auto_cleared(self):
        for state in ('blocked','failed'):
            with self.subTest(state=state):
                self.setUp();self.speech();setattr(self.app,state,True);self.confirm()
                self.assertTrue(getattr(self.app,state));self.assertFalse(self.app.mode_wait);self.assertFalse(self.backend.sent)
    def test_real_prior_feedback_silence_remains_BLOCKED_even_after_mode_change_and_STOP(self):
        self.backend.mode='VOICE';self.speech();self.confirm()
        e=FIXTURE['active_uncertain']
        d=self.app.client.device;d.last_now=e['feedback_clock']['last_check_monotonic_s'];d.health_received=e['feedback_clock']['last_accepted_monotonic_s']
        self.clock.now=d.last_now;d.arm_received=self.clock();d.arm_sent=self.clock();self.backend.sockets[-1].recv=lambda n:(_ for _ in ()).throw(BlockingIOError())
        self.app.poll();self.assertTrue(self.app.blocked);self.assertFalse(self.app.mode_wait)
        self.backend.mode='HAND';self.clock.advance(1);self.app.poll();self.assertTrue(self.app.blocked)
        self.app.stop('explicit operator stop');self.assertTrue(self.app.blocked)
        self.backend.mode='VOICE';self.clock.advance(1);self.app.poll();self.speech();self.confirm()
        self.assertTrue(self.app.blocked);self.assertEqual(self.kinds().count('START'),1)
    def test_post_HAND_final_retained_feedback_gaps_still_trip_unchanged_guard(self):
        for name in ('voice_normal_9V9oMf','voice_normal_KhQm4F'):
            with self.subTest(name=name):
                self.setUp();self.backend.mode='VOICE';self.speech();self.confirm()
                p=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5'/name/'voice_events.jsonl'
                e=next(v for v in map(json.loads,p.read_text().splitlines())
                       if v['event']=='TRANSPORT_END' and 'central feedback silence' in v['reason'])
                clock=e['feedback_clock'];device=self.app.client.device
                self.clock.now=clock['last_check_monotonic_s']
                device.last_now=self.clock();device.health_received=clock['last_accepted_monotonic_s']
                device.arm_received=device.arm_sent=self.clock()
                self.backend.sockets[-1].recv=lambda n:(_ for _ in ()).throw(BlockingIOError())
                self.app.poll()
                self.assertTrue(self.app.blocked);self.assertFalse(self.app.mode_wait)
                self.assertTrue(any(v.get('event')=='UNCERTAIN' and 'central feedback silence' in v['reason'] for v in self.reports))
                starts=self.kinds().count('START');self.speech();self.confirm()
                self.assertEqual(self.kinds().count('START'),starts)
    def test_explicit_STOP_in_mode_wait_is_allowed_but_no_background_STOP(self):
        self.mismatch();self.app.stop('explicit operator STOP')
        self.assertEqual(self.kinds(),['ARM','STOP','CLOSE']);self.assertTrue(self.app.mode_wait)
        self.assertIn('MODE_WAIT',message(next(e for e in self.reports if e['event']=='STOP')))
    def test_rejected_ARM_cleanup_does_not_skip_CLOSE_for_uncertain_or_authorized_context(self):
        self.speech();self.confirm();self.assertTrue(self.clients[0].rejected_hand_arm())
        c=self.clients[0];c.socket=self.backend.socket();c.state='UNCERTAIN';c.close()
        self.assertIn('CLOSE',self.kinds())
    def test_classifier_rejects_uncorrelated_or_authorized_history(self):
        self.mismatch();c=self.clients[0];response=copy.deepcopy(c.last_response);trace=copy.deepcopy(c.request_trace)
        mutations=[lambda:setattr(c,'request',2),lambda:c.request_trace.append({'type':'START','request':2}),lambda:c.last_response.update(session='f'*32),lambda:c.last_response.update(source='HAND'),lambda:c.last_response.update(active=2,state='ACTIVE'),lambda:c.last_response.update(token='a'*32),lambda:c.last_response.update(reason='NO_CONTEXT'),lambda:setattr(c.device,'epoch','1'*16)]
        for mutate in mutations:
            c.request=1;c.last_response=copy.deepcopy(response);c.request_trace=copy.deepcopy(trace);c.device.epoch=None
            mutate()
            with self.subTest(mutation=mutations.index(mutate)):self.assertFalse(c.rejected_hand_arm())
    def test_console_distinguishes_mode_wait_and_never_clears_real_BLOCKED_on_STOP(self):
        with patch('threading.Thread.start'):
            console=Console(self.workers.signals,Queue(),threading.Event(),stdin=io.StringIO(),stdout=io.StringIO())
        self.mismatch()
        e=next(e for e in self.reports if e['event']=='CONFIRM_RESULT');console.publish(e)
        self.assertEqual(console.live,'MODE_WAIT');self.assertNotIn('VOICE READY',message(e))
        e=dict(event='STOP',confirmed=True,blocked=True,mode_wait=True,central_mode='VOICE',central_state='IDLE')
        console.publish(e);self.assertEqual(console.live,'BLOCKED');self.assertIn('BLOCKED remains',message(e))


if __name__=='__main__':unittest.main(verbosity=2)
