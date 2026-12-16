"""Timeout ownership/activity regressions. Fake authority/PCM/subprocess only."""
from array import array
import io
import json
import multiprocessing as mp
import os
from pathlib import Path
import pty
from queue import Queue,Empty
import select
import subprocess
import sys
import tempfile
import termios
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import test_interactive as base
from voice_control.audio import AudioError, InferenceTimeout, Whisper
from voice_control.interactive import Interactive
from voice_control.interactive_audio import Signals,asr_worker,Segmenter
from voice_control.operator_console import Console

class OwnerRecoveryTests(unittest.TestCase):
    setUp=base.InteractiveTests.setUp
    speech=base.InteractiveTests.speech
    confirm=base.InteractiveTests.confirm
    start=base.InteractiveTests.start
    drive=base.InteractiveTests.drive
    def timeout(self,serial=1,reaped=True,info=True):
        s=self.w.signals
        s.asr_timeout_serial=SimpleNamespace(value=serial)
        if not hasattr(s,'asr_resume_serial'):s.asr_resume_serial=SimpleNamespace(value=0)
        s.timeout_info=Queue(1);s.enabled.clear();s.stop();self.sequence+=1
        payload=dict(serial=serial,stop_serial=s.stop_serial.value,sequence=self.sequence,
                     started=self.clock()-.5,ended=self.clock()-.1,failure={'reaped':reaped,'pid':123,'exitcode':-9})
        if info:s.timeout_info.put(payload)
        return payload
    def test_idle_pending_cancelled_once_without_ARM_START_or_network_STOP(self):
        self.speech();old=self.app.session.pending_id;self.timeout();self.app.poll()
        self.assertFalse(self.calls);self.assertIsNone(self.app.session.pending)
        self.assertEqual(self.app.asr_recoveries,1);self.assertEqual(self.w.signals.asr_resume_serial.value,1)
        self.app.key(f'/confirm {old}',self.clock());self.assertFalse(self.calls)
        self.speech('backward');self.assertFalse(self.calls);self.confirm()
        self.assertEqual([k for k,t in self.calls],['ARM','START'])
    def test_failed_and_queued_audio_discarded_fresh_speech_required(self):
        self.speech();old=self.clock();self.timeout();self.app.poll()
        self.speech('forward',started=old-.1,ended=old)
        self.confirm();self.assertFalse(self.calls)
        self.speech('backward');self.confirm();self.assertEqual(sum(k=='START' for k,t in self.calls),1)
    def test_ACTIVE_timeout_aborts_before_STOP_can_make_it_look_idle(self):
        self.start();self.timeout();self.app.poll()
        self.assertTrue(self.app.failed);self.assertEqual(self.app.asr_recoveries,0)
        self.assertIn('BEST_STOP',[k for k,t in self.calls]);n=len(self.calls);self.drive(.3)
        self.assertEqual(len(self.calls),n);self.assertEqual(self.w.signals.asr_resume_serial.value,0)
    def test_outstanding_ARM_nonactive_is_not_safe_to_recover(self):
        self.app.client=self.app.client_factory();self.app.client.open();self.timeout();self.app.poll()
        self.assertTrue(self.app.failed);self.assertEqual(self.app.asr_recoveries,0)
        self.assertNotIn('START',[k for k,t in self.calls])
    def test_uncertain_blocked_or_paused_never_recover(self):
        for flag in ('blocked','paused'):
            self.setUp();setattr(self.app,flag,True);self.timeout();self.app.poll()
            self.assertTrue(self.app.failed);self.assertEqual(self.w.signals.asr_resume_serial.value,0)
    def test_repeated_timeout_fails_closed_even_idle(self):
        self.timeout();self.app.poll();self.timeout(serial=2);self.app.poll()
        self.assertTrue(self.app.failed);self.assertEqual(self.app.asr_recoveries,1)
        self.assertEqual(self.w.signals.asr_resume_serial.value,1)
    def test_unreaped_subprocess_or_concurrent_STOP_forbids_recovery(self):
        for bad in ('cleanup','STOP'):
            self.setUp();self.timeout(reaped=bad!='cleanup')
            if bad=='STOP':self.w.signals.stop()
            self.app.poll();self.assertTrue(self.app.failed);self.assertEqual(self.app.asr_recoveries,0)
    def test_waiting_for_info_blocks_confirmation_resume_and_new_speech(self):
        self.speech();payload=self.timeout(info=False);self.app.poll()
        self.assertIsNone(self.app.session.pending)
        self.app.key('/confirm 1',self.clock());self.app.key('/resume',self.clock());self.speech()
        self.assertFalse(self.calls);self.assertIsNone(self.app.session.pending)
        self.w.signals.timeout_info.put(payload);self.app.poll();self.assertEqual(self.app.asr_recoveries,1)
    def test_bad_worker_health_is_fatal_not_timeout_recovery(self):
        self.timeout();self.w.good=False;self.app.poll();self.assertTrue(self.app.failed)
        self.assertEqual(self.app.asr_recoveries,0)
    def test_timeout_during_ARM_no_START_or_recovery(self):
        self.speech();factory=self.app.client_factory
        def f():
            c=factory();c.open_hook=self.timeout;return c
        self.app.client_factory=f;self.confirm();self.app.poll()
        self.assertNotIn('START',[k for k,t in self.calls]);self.assertTrue(self.app.failed)
    def test_timeout_during_START_no_KEEP_replay_or_recovery(self):
        self.speech();factory=self.app.client_factory
        def f():
            c=factory();c.start_hook=self.timeout;return c
        self.app.client_factory=f;self.confirm();self.app.poll()
        self.assertEqual(sum(k=='START' for k,t in self.calls),1);self.assertNotIn('KEEP',[k for k,t in self.calls])
        self.assertTrue(self.app.failed);self.assertEqual(self.app.asr_recoveries,0)
    def test_status_based_on_actual_flags_pending_has_priority_and_rate_is_bounded(self):
        self.w.signals.recording=SimpleNamespace(value=1);self.w.signals.asr_sequence=SimpleNamespace(value=7)
        self.app.live_status();self.assertEqual(self.reports[-1]['state'],'RECORDING')
        self.w.signals.recording.value=0;self.clock.advance(.21);self.app.live_status()
        self.assertEqual(self.reports[-1]['state'],'RECOGNIZING')
        self.speech();self.app.live_status();self.assertEqual(self.reports[-1]['state'],'PENDING')
        n=len(self.reports)
        for _ in range(100):self.app.live_status()
        self.assertEqual(len(self.reports),n);self.assertFalse(self.calls)
    def test_incomplete_background_feedback_preserves_pending_and_rejects_motion(self):
        self.speech();pending=self.app.session.pending_id;self.clock.advance(.4);self.sequence+=1
        result=dict(sequence=self.sequence,text='[BLANK_AUDIO]',started=self.clock()-.3,ended=self.clock()-.1,complete=False,end_reason='cap')
        self.app.recognition(result);self.assertEqual(self.app.session.pending_id,pending)
        self.assertTrue(any(e['event']=='INCOMPLETE_UTTERANCE' for e in self.reports));self.assertFalse(self.calls)
    def test_status_never_grants_authority(self):
        self.w.signals.recording=SimpleNamespace(value=1);self.w.signals.asr_sequence=SimpleNamespace(value=20)
        self.drive(.8);self.assertFalse(self.calls);self.assertIsNone(self.app.session.pending)

class TimeoutProcessTests(unittest.TestCase):
    def worker(self,always=False):
        td=tempfile.TemporaryDirectory();self.addCleanup(td.cleanup);root=Path(td.name);model=root/'model';model.touch()
        exe=root/'whisper-fake';marker=root/'called'
        exe.write_text('#!'+sys.executable+'\nimport pathlib,sys,time\n'+
            f'p=pathlib.Path({str(marker)!r})\n'+
            ('time.sleep(.5)\n' if always else 'if not p.exists():\n p.touch();time.sleep(.5)\n')+
            'pathlib.Path(sys.argv[sys.argv.index("-of")+1]+".txt").write_text("forward")\n');exe.chmod(0o700)
        ctx=mp.get_context('spawn');s=Signals(ctx);s.voice_since.value=time.monotonic()-1;clips=ctx.Queue(1);results=ctx.Queue(1)
        p=ctx.Process(target=asr_worker,args=(s,clips,results,str(exe),str(model),1,.15));p.start()
        def clean():
            s.shutdown.set();p.join(2)
            if p.is_alive():p.kill();p.join()
            for q in (s.errors,s.startup,s.timeout_info,clips,results):q.cancel_join_thread();q.close()
        self.addCleanup(clean);return s,clips,results,p
    def clip(self,s,q,seq):
        now=time.monotonic();q.put(dict(sequence=seq,started=now-.4,ended=now-.05,pcm=array('h',[1000,-1000]*4000).tobytes()))
    def test_timeout_is_typed_killed_reaped_and_resumes_only_after_ack(self):
        s,q,r,p=self.worker();self.clip(s,q,1);d=s.timeout_info.get(timeout=2)
        self.assertTrue(d['failure']['reaped']);self.assertIsNotNone(d['failure']['exitcode'])
        with self.assertRaises(ProcessLookupError):os.kill(d['failure']['pid'],0)
        self.assertEqual(s.asr_resume_serial.value,0);self.assertFalse(s.failed.is_set())
        with self.assertRaises(Empty):r.get(timeout=.03)
        s.voice_since.value=time.monotonic();s.enabled.set();s.asr_resume_serial.value=1
        time.sleep(.43);self.clip(s,q,2);value=r.get(timeout=2)
        self.assertEqual(value['sequence'],2);self.assertEqual(value['text'],'forward');self.assertFalse(s.failed.is_set())
    def test_second_timeout_is_fatal_even_after_safe_ack(self):
        s,q,r,p=self.worker(always=True);self.clip(s,q,1);s.timeout_info.get(timeout=2)
        s.voice_since.value=time.monotonic();s.enabled.set();s.asr_resume_serial.value=1
        time.sleep(.43);self.clip(s,q,2);self.assertTrue(s.failed.wait(2))
        e=s.errors.get(timeout=1);self.assertEqual(e['component'],'asr');self.assertEqual(e['inference']['timeout_count'],2)
    def test_absent_owner_ack_fails_within_original_idle_health_budget(self):
        s,q,r,p=self.worker();self.clip(s,q,1);s.timeout_info.get(timeout=2)
        self.assertTrue(s.failed.wait(1));e=s.errors.get(timeout=1)
        self.assertIn('not acknowledged within500ms',e['message'])

class LiveConsoleTests(unittest.TestCase):
    def test_live_TTY_pending_input_and_toast_no_scrolling(self):
        m,fd=pty.openpty();saved=termios.tcgetattr(fd);inp=os.fdopen(os.dup(fd),'r');out=os.fdopen(os.dup(fd),'w')
        w=base.FakeWorkers();keys=Queue(2);c=Console(w.signals,keys,threading.Event(),inp,out)
        try:
            c.publish({'event':'READY','offline':True});time.sleep(.06)
            os.write(m,b'/con');time.sleep(.06)
            c.publish({'event':'PENDING_CONFIRMATION','text':'forward','command':{'intent':'FORWARD'},'prompt':'/confirm 5'})
            for _ in range(30):
                c.publish({'event':'LIVE_STATUS','state':'PENDING','pending_id':5,'recording':True,'asr_sequence':3})
                c.publish({'event':'REJECTED_TRANSCRIPT','background':True})
            time.sleep(.25);os.write(m,b'firm 5\n');self.assertEqual(keys.get(timeout=1)[0],'/confirm 5')
            self.assertIn('/confirm 5',c.pending_prompt);self.assertIsNone(c.toast)
            c.publish({'event':'STOP','offline':True});c.publish({'event':'INCOMPLETE_UTTERANCE'})
            time.sleep(.1);self.assertEqual(c.live,'STOPPED');self.assertIn('Incomplete',c.toast)
            data=b''
            while select.select([m],[],[],.01)[0]:data+=os.read(m,4096)
            self.assertNotIn(b'REJECTED_TRANSCRIPT',data);self.assertLess(data.count(b'\n'),12)
        finally:c.close();inp.close();out.close()
        self.assertEqual(termios.tcgetattr(fd),saved);os.close(m);os.close(fd)
    def test_uncertain_STOP_does_not_display_STOPPED_status(self):
        rd,wr=os.pipe();inp=os.fdopen(rd,'r');out=io.StringIO();w=base.FakeWorkers()
        c=Console(w.signals,Queue(1),threading.Event(),inp,out)
        try:
            c.publish({'event':'STOP','confirmed':False});self.assertEqual(c.live,'BLOCKED')
            c.publish({'event':'CONFIRM_RESULT','offline':False,'response':{'authority':'ACCEPTED','state':'ACTIVE'}})
            self.assertEqual(c.live,'ACTIVE')
            c.publish({'event':'PAUSED'});self.assertEqual(c.live,'PAUSED')
        finally:c.close();os.close(wr);inp.close()

class CleanupTests(unittest.TestCase):
    def test_unreaped_timeout_is_fatal_AudioError_not_recoverable(self):
        import wave
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);model=root/'model';model.touch();wav=root/'input.wav'
            with wave.open(str(wav),'wb') as w:
                w.setparams((1,2,16000,0,'NONE','not compressed'));w.writeframes(array('h',[1000,-1000]*4000).tobytes())
            backend=Whisper(sys.executable,model,1,.1)
            class Stuck:
                pid=123;returncode=None
                def poll(self):return None
                def kill(self):pass
                def wait(self,timeout=None):raise subprocess.TimeoutExpired('fake',timeout)
            with patch('voice_control.audio.subprocess.Popen',return_value=Stuck()),patch('voice_control.audio.time.monotonic',side_effect=[0.,1.]):
                with self.assertRaisesRegex(AudioError,'cleanup did not reap') as caught:backend.transcribe(wav)
                self.assertNotIsInstance(caught.exception,InferenceTimeout)

class PrerollTests(unittest.TestCase):
    def test_quiet_leading_phoneme_energy_retained_with_original_timestamps(self):
        s=Segmenter();silent=bytes(640);weak=array('h',[200,-200]*160).tobytes();strong=array('h',[1200,-1200]*160).tobytes()
        data=[silent]*75+[weak]*5+[strong]*4+[silent]*10;clips=[]
        for n,raw in enumerate(data,1):
            c=s.feed(raw,n*.02)
            if c:clips.append(c)
        self.assertEqual(len(clips),1);self.assertTrue(clips[0]['complete'])
        self.assertIn(weak*5,clips[0]['pcm']);self.assertLessEqual(clips[0]['started'],1.5)
        self.assertEqual(clips[0]['end_reason'],'endpoint')

class RecoveryQuietTests(unittest.TestCase):
    def test_old_tail_discarded_until_quiet_then_fresh_utterance(self):
        s=Segmenter();zero=bytes(640);loud=array('h',[1200,-1200]*160).tobytes()
        for n in range(70):s.feed(zero,n*.02)
        s.flush(wait_for_silence=True)
        for n in range(20):self.assertIsNone(s.feed(loud,1.4+n*.02))
        self.assertTrue(s.wait_quiet)
        for n in range(10):self.assertIsNone(s.feed(zero,1.8+n*.02))
        self.assertFalse(s.wait_quiet);self.assertFalse(s.pre);self.assertEqual(s.sequence,0)
        clips=[]
        for n,raw in enumerate([loud]*4+[zero]*10):
            c=s.feed(raw,2+n*.02)
            if c:clips.append(c)
        self.assertEqual(len(clips),1);self.assertTrue(clips[0]['complete'])
    def test_no_quiet_boundary_fails_with_bounded1s(self):
        from voice_control.audio import AudioError
        s=Segmenter();zero=bytes(640);loud=array('h',[1200,-1200]*160).tobytes()
        for n in range(70):s.feed(zero,n*.02)
        s.flush(wait_for_silence=True)
        with self.assertRaisesRegex(AudioError,'no quiet boundary'):
            for n in range(50):s.feed(loud,1.4+n*.02)
        self.assertEqual(s.sequence,0)
    def test_late_source_boundary_does_not_cancel_recovery_quiet_gate(self):
        s=Segmenter();s.flush(wait_for_silence=True);s.quiet_wait_frames=40
        s.flush(wait_for_silence=s.wait_quiet);self.assertTrue(s.wait_quiet)
        self.assertEqual(s.quiet_wait_frames,40)  # Source boundaries cannot renew1s budget.

class MockRecoveryApplicationTests(unittest.TestCase):
    def test_full_offline_app_recovers_one_timeout_then_requires_fresh_confirmation(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);model=root/'model';model.touch();capture=root/'arecord';exe=root/'whisper-fake';marker=root/'called'
            capture.write_text('#!'+sys.executable+'\nimport os,time\nfrom array import array\n'
                'for n in range(600):\n'
                ' os.write(1,array("h",[4000,-4000]*160).tobytes() if 90<=n<100 or 180<=n<190 else bytes(640))\n'
                ' time.sleep(.02)\n');capture.chmod(0o700)
            exe.write_text('#!'+sys.executable+'\nimport pathlib,sys,time\n'+f'p=pathlib.Path({str(marker)!r})\n'+
                'if not p.exists():\n p.touch();time.sleep(.6)\n'+
                'pathlib.Path(sys.argv[sys.argv.index("-of")+1]+".txt").write_text("forward")\n');exe.chmod(0o700)
            (root/'sitecustomize.py').write_text('import socket\ndef forbidden(*a,**k):raise AssertionError("network forbidden")\nsocket.socket=forbidden\n')
            env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PATH=str(root)+os.pathsep+os.environ['PATH'],PYTHONPATH=str(root)+os.pathsep+str(Path(__file__).resolve().parents[1]))
            p=subprocess.Popen([sys.executable,'-B','-u','-m','voice_control','--interactive-mic','--offline-mic',
                '--console','json','--event-log',str(root/'events.jsonl'),'--whisper-cli',str(exe),
                '--model',str(model),'--asr-timeout','.25'],env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
            events=Queue()
            def reader():
                for line in p.stdout:events.put(json.loads(line))
            t=threading.Thread(target=reader,daemon=True);t.start()
            def wait(kind):
                deadline=time.monotonic()+8
                while time.monotonic()<deadline:
                    try:e=events.get(timeout=.1)
                    except Empty:
                        if p.poll() is not None:break
                        continue
                    if e['event']==kind:return e
                self.fail('missing '+kind+'; exit='+str(p.poll()))
            try:
                wait('READY');wait('ASR_RECOVERED');pending=wait('PENDING_CONFIRMATION')
                self.assertEqual(pending['prompt'],'/confirm 1')
                p.stdin.write(pending['prompt']+'\n');p.stdin.flush()
                self.assertTrue(wait('CONFIRM_RESULT')['offline'])
                p.stdin.write('/quit\n');p.stdin.flush();p.wait(timeout=4);t.join(1)
                self.assertEqual(p.returncode,0,p.stderr.read())
                rows=[json.loads(line) for line in (root/'events.jsonl').read_text().splitlines()]
                self.assertEqual(sum(e['event']=='ASR_TIMEOUT' for e in rows),1)
                self.assertEqual(sum(e['event']=='CONFIRM_RESULT' for e in rows),1)
                self.assertNotIn('FAIL_CLOSED',[e['event'] for e in rows])
            finally:
                if p.poll() is None:p.kill()
                p.communicate(timeout=4)

if __name__=='__main__':unittest.main(verbosity=2)
