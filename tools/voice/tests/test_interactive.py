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
        self.app.key("/listen",self.clock())
    def speech(self,text='forward',started=None,ended=None):
        self.sequence+=1
        if started is None:
            started=self.clock()+.05;self.clock.advance(.4);ended=self.clock()-.02
        self.app.recognition(dict(sequence=self.sequence,started=started,ended=ended,text=text,asr_s=.113))
    def confirm(self):
        self.clock.advance(.01)
        self.app.key('/confirm 999',self.clock())  # Obsolete input cannot cause a second dispatch.
    def start(self):self.speech();self.confirm();self.assertTrue(self.app.client.active)
    def drive(self,seconds):
        for _ in range(round(seconds/.001)):
            self.clock.advance(.001);self.app.poll()
    def test_auto_final_once_and_explicit_listening(self):
        self.app.key('/pause',self.clock());self.calls.clear();self.speech();self.assertFalse(self.calls)
        self.app.key('/listen',self.clock());self.speech();self.assertEqual([k for k,t in self.calls],['ARM','START'])
        self.confirm();self.assertEqual(sum(k=='START' for k,t in self.calls),1)
        self.assertIsNone(self.app.session.pending)
    def test_STOP_during_ARM_prevents_START(self):
        factory=self.app.client_factory
        def inject():
            c=factory();c.open_hook=self.w.signals.stop;return c
        self.app.client_factory=inject;self.speech();self.assertNotIn('START',[k for k,t in self.calls]);self.assertTrue(self.app.blocked)
    def test_STOP_during_START_no_KEEP_or_replay(self):
        factory=self.app.client_factory
        def inject():
            c=factory();c.start_hook=self.w.signals.stop;return c
        self.app.client_factory=inject;self.speech();self.app.poll()
        self.assertEqual(sum(k=='START' for k,t in self.calls),1);self.assertNotIn('KEEP',[k for k,t in self.calls])
    def test_worker_failure_during_ARM(self):
        factory=self.app.client_factory
        def inject():
            c=factory();c.open_hook=lambda:setattr(self.w,'good',False);return c
        self.app.client_factory=inject;self.speech();self.assertNotIn('START',[k for k,t in self.calls])
    def test_KEEP_independent_of_inference_and_failure_no_restart(self):
        self.start();self.drive(.6);keeps=[t for k,t in self.calls if k=='KEEP'];self.assertGreaterEqual(len(keeps),11)
        self.assertTrue(all(.0499<=b-a<=.0511 for a,b in zip(keeps,keeps[1:])))
        self.w.good=False;self.app.poll();n=len(self.calls);self.drive(.2);self.speech();self.assertEqual(len(self.calls),n)
    def test_new_movement_during_ACTIVE_stops_and_discards(self):
        self.start();self.speech('backward');self.assertIsNone(self.app.client);self.assertEqual(sum(k=='START' for k,t in self.calls),1)
        self.speech('backward');self.assertEqual(sum(k=='START' for k,t in self.calls),2)
    def test_stale_duplicate_partial_ambiguous_invalid_audio(self):
        self.speech(started=self.clock()+1,ended=self.clock()+2);self.assertFalse(self.calls)
        self.clock.advance(4);self.speech(started=self.app.barrier+.1,ended=self.clock()-2.1);self.assertFalse(self.calls)
        for text in ('forward and backward','do not move forward','go forward five meters','thank you'):
            self.speech(text);self.assertFalse(self.calls)
        self.clock.advance(.5);self.sequence+=1
        r=dict(sequence=self.sequence,started=self.clock()-.2,ended=self.clock()-.01,text='forward',complete=False)
        self.app.recognition(r);self.assertFalse(self.calls)
        self.start();self.w.signals.stop();self.app.poll();n=len(self.calls)
        r.update(complete=True);self.app.recognition(r);self.assertEqual(len(self.calls),n)
    def test_terminal_revoke_fault_blocks_until_explicit_safe_review(self):
        for terminal in ('REVOKED','FAULT'):
            self.setUp();self.start();self.app.client.terminal=terminal;self.app.poll();self.speech();self.assertEqual(sum(k=='START' for k,t in self.calls),1)
            self.app.key('/listen',self.clock());self.assertTrue(self.app.blocked)
    def test_LIMIT_no_auto_session_renewal(self):
        self.start();self.app.client.terminal='LIMIT';self.app.poll();self.drive(.3)
        self.assertIsNone(self.app.client);self.assertFalse(self.app.blocked);self.assertEqual(sum(k=='START' for k,t in self.calls),1)
        self.speech();self.assertEqual(sum(k=='START' for k,t in self.calls),2)
    def test_pause_exit_and_keyboard_STOP(self):
        self.start();self.app.key('/pause',self.clock());self.speech();self.assertEqual(sum(k=='START' for k,t in self.calls),1)
        self.app.key('/listen',self.clock());self.speech();self.w.signals.stop();self.app.poll();self.assertIsNone(self.app.client)
        self.start();self.app.close();self.assertIsNone(self.app.client)
    def test_uncertain_STOP_blocks_new_speech(self):
        self.start();self.app.client.stop_ok=False;self.w.signals.stop();self.app.poll();self.speech();self.assertTrue(self.app.blocked)
        self.assertEqual(sum(k=='START' for k,t in self.calls),1)
    def test_invalid_audio_while_active_no_new_movement(self):
        self.start();self.speech('forward and backward');self.assertTrue(self.app.client.active);self.assertEqual(sum(k=='START' for k,t in self.calls),1)
    def test_keyboard_priority_and_EOF(self):
        queue=Queue(1);queue.put(('stale input',0));quit_event=threading.Event()
        with patch('sys.stdin',io.StringIO('/stop\n/quit\n')):keyboard_reader(self.w.signals,queue,quit_event)
        self.assertEqual(self.w.signals.stop_serial.value,2);self.assertTrue(quit_event.is_set())
    def test_clock_regression_fails_closed(self):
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
