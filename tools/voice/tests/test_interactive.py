"""Interactive owner safety tests; fake authority/audio only, never boards/mic."""
from array import array
import io
import multiprocessing as mp
from pathlib import Path
from queue import Queue, Empty
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from voice_control.core import Intent
from voice_control.interactive import Interactive, keyboard_reader, Reporter
from voice_control.interactive_audio import Segmenter, Signals, Workers, asr_worker


class Clock:
    def __init__(self):self.now=100.
    def __call__(self):return self.now
    def advance(self,dt):self.now+=dt


class FakeSignals:
    def __init__(self):
        self.stop_serial=SimpleNamespace(value=0)
        self.voice_since=SimpleNamespace(value=0.)
        self.enabled=threading.Event();self.enabled.set()
        self.shutdown=threading.Event()
    def stop(self):self.stop_serial.value+=1
    def fail(self,exc):self.stop()


class FakeWorkers:
    def __init__(self):self.signals=FakeSignals();self.good=True
    def healthy(self,now):return self.good


class Client:
    def __init__(self, clock, calls):
        self.clock,self.calls=clock,calls
        self.state='IDLE';self.active=0;self.token='';self.request_trace=[]
        self.last_response=None;self.trace_dropped=0;self.open_hook=self.start_hook=None
        self.stop_ok=True;self.terminal=None;self.due=0.
    def add(self,kind):self.calls.append((kind,self.clock()));self.request_trace.append({'type':kind})
    def open(self):
        self.add('ARM');self.state='READY'
        if self.open_hook:self.open_hook()
    def start(self,command):
        self.add('START');self.active=2;self.state='ACTIVE';self.token='real-test-token'
        self.last_response={'authority':'ACCEPTED'};self.due=self.clock()+.05
        if self.start_hook:self.start_hook()
        return self.last_response
    def pump_keep(self):
        if self.terminal:
            self.state=self.terminal;self.active=0;self.token=''
            self.last_response={'authority':self.terminal};return [self.last_response]
        if self.clock()+1e-9>=self.due:
            self.add('KEEP');self.due=self.clock()+.05
        return []
    def stop(self):
        self.add('STOP');self.active=0;self.token='';self.state='STOPPED' if self.stop_ok else 'UNCERTAIN'
        self.last_response={'authority':self.state}
        return self.last_response
    def best_effort_stop(self):self.add('BEST_STOP');self.active=0;self.token='';self.state='UNCERTAIN'
    def close(self):self.add('CLOSE');self.active=0;self.token='';self.state='CLOSED'


class InteractiveTests(unittest.TestCase):
    def setUp(self):
        self.clock=Clock();self.w=FakeWorkers();self.calls=[];self.clients=[];self.reports=[]
        def factory():
            c=Client(self.clock,self.calls);self.clients.append(c);return c
        self.app=Interactive(self.w,factory,self.reports.append,self.clock)
        self.sequence=0
    def speech(self,text='forward',started=None,ended=None):
        self.sequence+=1
        if started is None:
            started=self.clock()+.05;self.clock.advance(.4);ended=self.clock()-.02
        self.app.recognition(dict(sequence=self.sequence,started=started,ended=ended,text=text,asr_s=.113))
    def confirm(self):
        self.clock.advance(.01)
        self.app.key(f'/confirm {self.app.session.pending_id}',self.clock())
    def start(self):self.speech();self.confirm();self.assertTrue(self.app.client.active)
    def drive(self,seconds):
        for _ in range(round(seconds/.001)):
            self.clock.advance(.001);self.app.poll()
    def test_speech_never_starts_without_confirmation(self):
        self.speech();self.assertFalse(self.calls);self.assertIsNotNone(self.app.session.pending)
        self.clock.advance(11);self.app.poll();self.confirm();self.assertFalse(self.calls)
    def test_stale_or_pretyped_confirmation_rejected(self):
        old=self.clock();self.speech()
        self.app.key('/confirm 1',old);self.assertFalse(self.calls)
        self.app.key('/confirm 99',self.clock());self.assertFalse(self.calls)
        self.confirm();self.assertEqual([x[0] for x in self.calls],['ARM','START'])
    def test_fresh_unsupported_or_ambiguous_speech_cancels_old_confirmation(self):
        for text in ('forward and backward', 'do not move forward', 'go forward five meters', 'thank you'):
            with self.subTest(text=text):
                self.speech();old_id=self.app.session.pending_id
                self.speech(text)
                self.assertIsNone(self.app.session.pending)
                self.app.key(f'/confirm {old_id}',self.clock())
                self.assertFalse(self.calls)
                self.assertEqual(self.reports[-2]['event'],'REJECTED_TRANSCRIPT')

    def test_stale_invalid_result_cannot_cancel_new_pending_movement(self):
        self.speech();pending=self.app.session.pending_id
        self.speech('forward and backward',started=self.app.barrier-.5,ended=self.app.barrier-.1)
        self.assertEqual(self.app.session.pending_id,pending)
        self.assertIsNotNone(self.app.session.pending)
        self.confirm();self.assertEqual(sum(x[0]=='START' for x in self.calls),1)

    def test_invalid_audio_while_active_cannot_create_or_replay_movement(self):
        self.start();self.speech('forward and backward')
        self.assertTrue(self.app.client.active);self.assertIsNone(self.app.session.pending)
        self.confirm();self.assertEqual(sum(x[0]=='START' for x in self.calls),1)

    def test_transcript_logs_local_latency_components(self):
        self.speech();r=next(r for r in self.reports if r['event']=='TRANSCRIPT')
        self.assertAlmostEqual(r['result_age_s'],.02)
        self.assertAlmostEqual(r['capture_to_owner_s'],.35)

    def test_repeated_intents_no_application_restart_or_automatic_replay(self):
        self.start();self.w.signals.stop();self.app.poll();self.assertIsNone(self.app.client)
        self.assertFalse(self.app.session.pending);self.speech('backward');self.confirm()
        self.assertEqual(sum(x[0]=='START' for x in self.calls),2)
        self.assertIsNot(self.clients[0],self.clients[-1])
    def test_STOP_during_ARM_prevents_START(self):
        self.speech();factory=self.app.client_factory
        def inject():
            c=factory();c.open_hook=self.w.signals.stop;return c
        self.app.client_factory=inject;self.confirm()
        self.assertNotIn('START',[x[0] for x in self.calls]);self.assertFalse(self.app.session.pending)
    def test_STOP_during_START_wait_no_KEEP_or_replay(self):
        self.speech();factory=self.app.client_factory
        def inject():
            c=factory();c.start_hook=self.w.signals.stop;return c
        self.app.client_factory=inject;self.confirm();self.app.poll()
        self.assertEqual(sum(x[0]=='START' for x in self.calls),1)
        self.assertIn('BEST_STOP',[x[0] for x in self.calls]);self.assertNotIn('KEEP',[x[0] for x in self.calls])
    def test_slow_inference_does_not_own_or_block_KEEP(self):
        self.start();self.drive(.6)
        keep=[t for k,t in self.calls if k=='KEEP']
        self.assertGreaterEqual(len(keep),11)
        self.assertTrue(all(.0499<=b-a<=.0511 for a,b in zip(keep,keep[1:])))
    def test_worker_failure_ceases_renewal_and_no_auto_restart(self):
        self.start();self.drive(.05);self.w.good=False;self.app.poll()
        n=len(self.calls);self.drive(.2);self.speech('backward');self.confirm()
        self.assertEqual(len(self.calls),n);self.assertTrue(self.app.failed)
        self.assertIn('BEST_STOP',[x[0] for x in self.calls])
    def test_worker_failure_during_ARM_does_not_START(self):
        self.speech();factory=self.app.client_factory
        def inject():
            c=factory();c.open_hook=lambda:setattr(self.w,'good',False);return c
        self.app.client_factory=inject;self.confirm()
        self.assertNotIn('START',[x[0] for x in self.calls])
    def test_active_new_movement_stops_then_requires_fresh_speech(self):
        self.start();self.speech('backward')
        self.assertIsNone(self.app.client);self.assertIsNone(self.app.session.pending)
        self.assertEqual(sum(x[0]=='START' for x in self.calls),1)
        self.speech('backward');self.confirm();self.assertEqual(sum(x[0]=='START' for x in self.calls),2)
    def test_late_duplicate_reordered_results_cannot_restart(self):
        self.start();old=self.clock();self.w.signals.stop();self.app.poll();self.clock.advance(.5)
        self.speech('forward',started=old-.1,ended=old+.1);self.confirm()
        self.assertIsNone(self.app.session.pending);self.assertEqual(sum(x[0]=='START' for x in self.calls),1)
        self.app.recognition(dict(sequence=1,started=self.clock(),ended=self.clock(),text='backward'))
        self.assertIsNone(self.app.session.pending)
    def test_expired_future_audio_rejected(self):
        self.speech(started=self.clock()+1,ended=self.clock()+2);self.assertIsNone(self.app.session.pending)
        self.clock.advance(4);self.speech(started=self.app.barrier+.1,ended=self.clock()-2.1)
        self.assertIsNone(self.app.session.pending)
    def test_pending_STOP_has_no_confirmation(self):
        self.speech();self.w.signals.stop();self.app.poll()
        self.assertIn('STOP',[x[0] for x in self.calls]);self.assertNotIn('START',[x[0] for x in self.calls])
    def test_normal_LIMIT_no_automatic_session_renewal(self):
        self.start();self.app.client.terminal='LIMIT';self.app.poll();self.drive(.3)
        self.assertIsNone(self.app.client);self.assertFalse(self.app.blocked)
        self.assertEqual(sum(x[0]=='START' for x in self.calls),1)
        self.speech();self.confirm();self.assertEqual(sum(x[0]=='START' for x in self.calls),2)
    def test_revoke_fault_requires_explicit_resume_and_fresh_speech(self):
        for terminal in ('REVOKED','FAULT'):
            self.setUp();self.start();self.app.client.terminal=terminal;self.app.poll()
            self.speech();self.confirm();self.assertEqual(sum(x[0]=='START' for x in self.calls),1)
            self.app.key('/resume',self.clock());self.speech();self.confirm()
            self.assertEqual(sum(x[0]=='START' for x in self.calls),2)
    def test_pause_for_HAND_never_reopens_or_replays(self):
        self.start();self.app.key('/pause',self.clock());self.assertTrue(self.app.paused)
        self.assertFalse(self.w.signals.enabled.is_set());self.speech();self.confirm()
        self.assertEqual(sum(x[0]=='START' for x in self.calls),1)
        self.app.key('/resume',self.clock());self.speech();self.confirm()
        self.assertEqual(sum(x[0]=='START' for x in self.calls),2)
    def test_pending_pause_resume_discards_old_confirmation_and_requires_new_speech(self):
        self.speech();old_time=self.clock();old_id=self.app.session.pending_id
        self.app.key('/pause',self.clock())
        self.assertIsNone(self.app.session.pending);self.assertIsNone(self.app.client)
        self.assertFalse(any(x[0]=='ARM' or x[0]=='START' for x in self.calls))
        self.clock.advance(.5);self.app.key('/resume',self.clock())
        self.app.key('/confirm '+str(old_id),old_time)
        self.assertFalse(any(x[0]=='ARM' or x[0]=='START' for x in self.calls))
        self.speech();self.confirm()
        self.assertEqual(sum(x[0]=='ARM' for x in self.calls),1)
        self.assertEqual(sum(x[0]=='START' for x in self.calls),1)
    def test_keyboard_only_stop_fallback_reenables_listening_after_terminal(self):
        self.app.keyboard_stop_only=True;self.start();self.assertFalse(self.w.signals.enabled.is_set())
        self.w.signals.stop();self.app.poll();self.assertTrue(self.w.signals.enabled.is_set())
    def test_uncertain_STOP_blocks_movement(self):
        self.start();self.app.client.stop_ok=False;self.w.signals.stop();self.app.poll()
        self.assertTrue(self.app.blocked);self.speech();self.confirm()
        self.assertEqual(sum(x[0]=='START' for x in self.calls),1)
    def test_confirmed_STOP_does_not_claim_listening_after_block_or_pause(self):
        from voice_control.operator_console import message
        for state,label in [('blocked','BLOCKED'),('paused','PAUSED'),('failed','BLOCKED')]:
            self.setUp();setattr(self.app,state,True)
            self.assertTrue(self.app.stop('retained blocked/pause context'))
            event=next(e for e in reversed(self.reports) if e['event']=='STOP')
            self.assertTrue(event[state]);self.assertTrue(getattr(self.app,state))
            self.assertIn(label,message(event));self.assertNotIn('Listening',message(event))
        text=message(dict(event='CONFIRM_RESULT',response=dict(reason='WRONG_MODE',request=1)))
        self.assertIn('ARM refused',text);self.assertIn('no START sent',text)
        text=message(dict(event='STOP',confirmed=True,paused=True,central_mode='HAND',central_state='IDLE'))
        self.assertIn('Central HAND / IDLE',text);self.assertIn('PAUSED',text)
    def test_keyboard_priority_bypasses_queue_and_EOF(self):
        queue=Queue(1);queue.put(('old confirm',0));quit_event=threading.Event()
        with patch('sys.stdin',io.StringIO('/stop\n/quit\n')):
            keyboard_reader(self.w.signals,queue,quit_event)
        self.assertEqual(self.w.signals.stop_serial.value,2);self.assertTrue(quit_event.is_set())
    def test_owner_clock_regression_fails_closed(self):
        self.start();self.clock.advance(-1);self.app.poll();self.assertTrue(self.app.failed)


class AudioTests(unittest.TestCase):
    def test_segmenter_silence_bounded_utterance_and_original_start(self):
        s=Segmenter();silence=b'\0'*640;loud=array('h',[1200,-1200]*160).tobytes();now=100.
        for _ in range(70):now+=.02;self.assertIsNone(s.feed(silence,now))
        start=now;clip=None
        for _ in range(10):now+=.02;clip=s.feed(loud,now)
        for _ in range(16):
            now+=.02;value=s.feed(silence,now)
            if value:clip=value
        self.assertIsNotNone(clip);self.assertLess(clip['started'],start)
        self.assertLessEqual(len(clip['pcm']),80000)
        clips=[]
        for _ in range(500):
            now+=.02;clip=s.feed(loud,now)
            if clip:clips.append(clip)
        self.assertGreaterEqual(len(clips),3);self.assertTrue(all(len(c['pcm'])<=80000 for c in clips))
    def test_worker_health_busy_deadline_idle_liveness_and_capture_stall(self):
        ctx=mp.get_context('spawn');s=Signals(ctx)
        w=object.__new__(Workers);w.signals=s;w.processes=[SimpleNamespace(is_alive=lambda:True)]*2
        now=time.monotonic();s.capture_tick.value=now;s.asr_tick.value=now
        s.asr_deadline.value=now+.5
        self.assertTrue(w.healthy(now))
        # Stale diagnostic tick/busy values cannot tear the atomic health deadline.
        s.asr_tick.value=now-1;s.busy_until.value=0
        self.assertTrue(w.healthy(now))
        s.asr_deadline.value=now-.1;self.assertFalse(w.healthy(now))
        s.asr_deadline.value=now+.25;s.capture_tick.value=now-1;self.assertFalse(w.healthy(now))
        s.capture_tick.value=now;s.failed.set();self.assertFalse(w.healthy(now))
        s.errors.close();s.errors.cancel_join_thread()


class ReporterTests(unittest.TestCase):
    def test_backpressure_never_blocks_owner_and_latches_failure(self):
        entered=threading.Event();release=threading.Event()
        def blocked(*args,**kwargs):entered.set();release.wait(1)
        with patch('builtins.print',side_effect=blocked):
            report=Reporter();report(dict(event='first'));self.assertTrue(entered.wait(1))
            started=time.monotonic()
            for _ in range(40):report(dict(event='more'))
            self.assertLess(time.monotonic()-started,.1);self.assertTrue(report.failed.is_set())
            release.set();report.close()
    def test_report_keeps_original_event_timestamp(self):
        output=io.StringIO()
        with patch('sys.stdout',output):
            report=Reporter();report(dict(event='hello'));report.queue.join();report.close()
        import json
        value=json.loads(output.getvalue().strip())
        self.assertEqual(value['event'],'hello');self.assertIn('at_monotonic_s',value);self.assertIn('+00:00',value['at_utc'])


class ASRProcessTests(unittest.TestCase):
    def run_worker(self,body,timeout=1):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);root=Path(temp.name)
        model=root/'model.bin';model.touch();exe=root/'fake-whisper'
        exe.write_text('#!'+sys.executable+'\nimport sys,time,pathlib\n'+body);exe.chmod(0o700)
        ctx=mp.get_context('spawn');s=Signals(ctx);clips=ctx.Queue(1);results=ctx.Queue(1)
        now=time.monotonic();s.voice_since.value=now-2
        clips.put(dict(sequence=1,started=now-.4,ended=now-.1,complete=False,pcm=array('h',[1000,-1000]*4000).tobytes()))
        results.put(dict(old='occupied'))
        process=ctx.Process(target=asr_worker,args=(s,clips,results,str(exe),str(model),1,timeout));process.start()
        def cleanup():
            s.shutdown.set();process.join(2)
            if process.is_alive():process.kill();process.join()
            for q in (clips,results,s.errors):q.cancel_join_thread();q.close()
        self.addCleanup(cleanup)
        return s,process
    def test_delayed_ASR_STOP_priority_even_result_slot_full(self):
        s,p=self.run_worker("time.sleep(.113)\nassert sys.argv[sys.argv.index('-l')+1]=='en'\npathlib.Path(sys.argv[sys.argv.index('-of')+1]+'.txt').write_text('Stop.')\n")
        end=time.monotonic()+2
        while s.stop_serial.value==0 and time.monotonic()<end:time.sleep(.005)
        self.assertEqual(s.stop_serial.value,1);self.assertFalse(s.failed.is_set())
    def test_inference_timeout_is_latched_failure(self):
        s,p=self.run_worker('time.sleep(10)\n',timeout=.1)
        self.assertTrue(s.failed.wait(2))
        end=time.monotonic()+.2
        while s.stop_serial.value==0 and time.monotonic()<end:time.sleep(.001)
        self.assertGreater(s.stop_serial.value,0)
    def test_process_exit_is_failure_not_recognition(self):
        s,p=self.run_worker('sys.exit(7)\n')
        self.assertTrue(s.failed.wait(2))
        error=s.errors.get(timeout=1)
        self.assertEqual(error['component'],'asr');self.assertIn('whisper-cli failed',error['message'])
    def test_empty_no_speech_is_not_worker_failure(self):
        s,p=self.run_worker("pathlib.Path(sys.argv[sys.argv.index('-of')+1]+'.txt').write_text('')\n")
        end=time.monotonic()+1
        while s.asr_tick.value==0 and time.monotonic()<end:time.sleep(.01)
        time.sleep(.1);self.assertTrue(p.is_alive());self.assertFalse(s.failed.is_set())


if __name__=='__main__':unittest.main()
