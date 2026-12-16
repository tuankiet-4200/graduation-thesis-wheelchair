"""PC-only regressions: synthetic PCM, fake authority, retained JSON, PTY. No mic."""
from array import array
import contextlib
import io
import json
import multiprocessing as mp
import os
from pathlib import Path
import pty
from queue import Queue, Empty
import select
import socket
import subprocess
import sys
import tempfile
import termios
import threading
import time
import unittest
from unittest.mock import patch
from voice_control.interactive import Interactive, Reporter
from voice_control.interactive_audio import Segmenter, Signals, Workers
from voice_control.operator_console import Console, message
import test_interactive as baseline
from test_interactive import Clock, FakeWorkers

EVIDENCE=Path('/home/kietnt/Projects/graduation-thesis-wheelchair/docs/testing/evidence/B_LITE/hardware/m9_2_voice/rf4_integration_once_20261215_01/pc')


class PolicyTests(unittest.TestCase):
    setUp=baseline.InteractiveTests.setUp
    speech=baseline.InteractiveTests.speech
    confirm=baseline.InteractiveTests.confirm
    start=baseline.InteractiveTests.start
    drive=baseline.InteractiveTests.drive
    def test_noise_preserves_original_pending_deadline_and_barrier(self):
        self.speech();pending=self.app.session.pending_id;deadline=self.app.session.deadline;barrier=self.app.barrier
        for text in ('','[BLANK_AUDIO]','(upbeat music)','(people chattering)','[inaudible]'):
            self.speech(text)
            self.assertEqual(self.app.session.pending_id,pending)
            self.assertEqual(self.app.session.deadline,deadline);self.assertEqual(self.app.barrier,barrier)
        self.clock.now=deadline+.001;self.app.poll();self.assertIsNone(self.app.session.pending)
    def test_identical_no_extension_conflicting_cancels(self):
        self.speech();deadline=self.app.session.deadline;pending=self.app.session.pending_id
        self.speech();self.assertEqual(self.app.session.deadline,deadline)
        self.assertEqual(self.app.session.pending_id,pending);self.assertFalse(self.calls)
        self.speech('backward');self.assertIsNone(self.app.session.pending);self.assertFalse(self.calls)
    def test_incomplete_clip_cannot_create_movement(self):
        self.clock.advance(1)
        self.app.recognition(dict(sequence=1,started=100.1,ended=100.8,text='forward',complete=False))
        self.assertIsNone(self.app.session.pending);self.assertFalse(self.calls)
    def test_keyboard_and_speech_STOP_pending_and_ACTIVE(self):
        for active in (False,True):
            self.setUp();self.speech()
            if active:self.confirm()
            self.w.signals.stop();self.app.poll()
            self.assertIsNone(self.app.session.pending);self.assertIsNone(self.app.client)
            self.assertEqual(sum(k=='START' for k,t in self.calls),int(active))
    def test_mock_no_socket_or_client_even_confirm_STOP_resume(self):
        self.app=Interactive(self.w,lambda:self.fail('client opened'),self.reports.append,self.clock,offline=True)
        with patch.object(socket,'socket',side_effect=AssertionError('network forbidden')):
            self.speech();self.confirm();self.w.signals.stop();self.app.poll()
            self.app.key('/resume',self.clock());self.speech('backward');self.confirm()
        self.assertFalse(self.calls);self.assertIsNone(self.app.client)
        self.assertTrue(all(e['kind']=='MOCK_ONLY' for e in self.app.mock.events))
        stops=[e for e in self.reports if e['event']=='STOP']
        self.assertTrue(stops[-1]['local_confirmed']);self.assertFalse(stops[-1]['confirmed'])
    def test_failed_log_does_not_block_heartbeat_owner(self):
        self.start();entered=threading.Event();release=threading.Event()
        class SlowFile:
            def write(self,s):entered.set();release.wait(2)
            def flush(self):pass
            def close(self):pass
        report=Reporter(console=object());report.file=SlowFile()
        report({'event':'TRANSCRIPT'});self.assertTrue(entered.wait(1))
        self.drive(.6);self.assertGreaterEqual(sum(k=='KEEP' for k,t in self.calls),11)
        t=time.monotonic()
        for _ in range(40):report({'event':'TRANSCRIPT'})
        self.assertLess(time.monotonic()-t,.1);self.assertTrue(report.failed.is_set())
        self.app.fail('evidence writer failed');n=len(self.calls);self.drive(.2)
        self.assertEqual(len(self.calls),n);release.set();report.close()


class PCMTests(unittest.TestCase):
    silence=bytes(640)
    voiced=array('h',[4000,-4000]*160).tobytes()
    def calibrated(self):
        s=Segmenter();self.t=0
        for _ in range(70):self.t+=.02;self.assertIsNone(s.feed(self.silence,self.t))
        self.assertTrue(s.calibrated);return s
    def feed(self,s,pcm,n):
        clips=[]
        for _ in range(n):
            self.t+=.02;c=s.feed(pcm,self.t)
            if c:clips.append(c)
        return clips
    def test_DC_offset_silence_suppressed_no_ASR_clips(self):
        s=self.calibrated();dc=array('h',[10000]*320).tobytes()
        self.assertFalse(self.feed(s,dc,1500));self.assertEqual(s.sequence,0)
    def test_short_STOP_candidate_80ms_preserved_endpoint200ms(self):
        s=self.calibrated();self.feed(s,self.silence,5)
        start=self.t;self.feed(s,self.voiced,4);last=self.t
        clips=self.feed(s,self.silence,10);self.assertEqual(len(clips),1)
        c=clips[0];self.assertTrue(c['complete']);self.assertGreaterEqual(c['voiced_frames'],3)
        self.assertAlmostEqual(c['ended']-last,.20);self.assertLess(c['started'],start)
    def test_single_impulse_rejected_and_hysteresis(self):
        s=self.calibrated();self.feed(s,self.voiced,1);self.assertFalse(self.feed(s,self.silence,20))
        self.feed(s,self.voiced,2)
        quiet=array('h',[170,-170]*160).tobytes() # > .6 threshold, < onset threshold
        self.assertFalse(self.feed(s,quiet,4));c=self.feed(s,self.silence,10)[0]
        self.assertEqual(c['voiced_frames'],6)
    def test_cap_is_bounded_incomplete_and_flush_keeps_sequence(self):
        s=self.calibrated();clips=self.feed(s,self.voiced,105)
        self.assertEqual(len(clips),1);self.assertFalse(clips[0]['complete'])
        self.assertLessEqual(len(clips[0]['pcm']),640*100)
        s.flush();self.assertEqual(s.sequence,1);self.assertFalse(s.frames);self.assertFalse(s.pre)
    def test_clipped_tail_incomplete_until_silence_then_fresh_utterance(self):
        s=self.calibrated();clips=self.feed(s,self.voiced,110)
        tail=self.feed(s,self.silence,10)
        self.assertFalse(clips[0]['complete']);self.assertFalse(tail[0]['complete'])
        self.feed(s,self.voiced,4);fresh=self.feed(s,self.silence,10)
        self.assertTrue(fresh[0]['complete'])
    def test_noisy_calibration_fails_closed_instead_of_unbounded_threshold(self):
        s=Segmenter()
        from voice_control.audio import AudioError
        with self.assertRaises(AudioError):
            for n in range(50):s.feed(self.silence,n*.02)
            for n in range(20):s.feed(self.voiced,(n+50)*.02)
    def test_nonfinite_parameters_rejected(self):
        for kw in ({'threshold':float('nan')},{'endpoint':float('inf')},{'clip_cap':float('nan')}):
            with self.assertRaises(ValueError):Segmenter(**kw)


class HealthTests(unittest.TestCase):
    def test_first_exception_retained_and_exit_status_visible(self):
        ctx=mp.get_context('spawn');s=Signals(ctx)
        s.fail(RuntimeError('first capture failure'),'capture');s.fail(ValueError('second'),'asr')
        w=object.__new__(Workers);w.signals=s;w.closed=False;w.first_error=None
        from types import SimpleNamespace
        w.processes=[SimpleNamespace(pid=123,exitcode=7,is_alive=lambda:False)]
        deadline=time.monotonic()+1
        while w.diagnostics()['first_exception'] is None and time.monotonic()<deadline:time.sleep(.005)
        d=w.diagnostics();self.assertEqual(d['first_exception']['message'],'first capture failure')
        self.assertEqual(d['first_exception']['component'],'capture');self.assertEqual(d['processes'][0]['exitcode'],7)
        self.assertFalse(w.healthy(time.monotonic()));s.errors.close();s.errors.cancel_join_thread()


class ConsoleTests(unittest.TestCase):
    def test_json_file_complete_human_noise_suppressed_and_exclusive(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'events.jsonl';seen=[]
            class Human:
                def publish(self,e):
                    if message(e):seen.append(message(e))
            r=Reporter(path,Human())
            for e in ({'event':'READY','offline':True},{'event':'TRANSCRIPT','text':'[BLANK_AUDIO]'},
                {'event':'REJECTED_TRANSCRIPT','background':True},
                {'event':'PENDING_CONFIRMATION','text':'forward','command':{'intent':'FORWARD'},'prompt':'/confirm 1'}):r(e)
            r.queue.join();r.close()
            self.assertFalse(r.failed.is_set());self.assertEqual(len(path.read_text().splitlines()),4)
            self.assertEqual(len(seen),2);self.assertIn('NO UDP / NO MOTOR',seen[0]);self.assertIn('/confirm 1',seen[1])
            with self.assertRaises(FileExistsError):Reporter(path)
    def test_PTY_partial_confirmation_survives_noise_redraw_and_terminal_restored(self):
        master,slave=pty.openpty();saved=termios.tcgetattr(slave)
        fin=os.fdopen(os.dup(slave),'r');fout=os.fdopen(os.dup(slave),'w')
        w=FakeWorkers();keys=Queue(1);quit=threading.Event();c=Console(w.signals,keys,quit,fin,fout)
        try:
            time.sleep(.06);os.write(master,b'/con');time.sleep(.06)
            for _ in range(20):c.publish({'event':'TRANSCRIPT','text':'noise'})
            c.publish({'event':'PENDING_CONFIRMATION','text':'forward','command':{'intent':'FORWARD'},'prompt':'/confirm 1'})
            time.sleep(.06);os.write(master,b'firm 1\n');line,_=keys.get(timeout=1)
            self.assertEqual(line,'/confirm 1');self.assertTrue(c.healthy())
            keys.put(('occupied',0));os.write(master,b'/stop\n');time.sleep(.1)
            self.assertEqual(w.signals.stop_serial.value,1)
            output=b''
            while select.select([master],[],[],.01)[0]:output+=os.read(master,4096)
            self.assertNotIn(b'noise',output);self.assertIn(b'/confirm 1',output)
        finally:c.close();fin.close();fout.close()
        self.assertEqual(termios.tcgetattr(slave),saved);os.close(master);os.close(slave)
    def test_offline_UDP_rejected_before_capture(self):
        p=subprocess.run([sys.executable,'-B','-m','voice_control','--interactive-mic','--offline-mic',
            '--udp','192.168.4.1:8765'],capture_output=True,text=True)
        self.assertEqual(p.returncode,2);self.assertIn('rejects --udp',p.stderr)
        self.assertNotIn('Starting microphone',p.stdout)


class MockApplicationTests(unittest.TestCase):
    def test_full_process_synthetic_PCM_mock_confirmation_STOP_no_network(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);model=root/'model.bin';model.touch()
            # No actual arecord/Whisper executable is run. Timed synthetic PCM only.
            capture=root/'arecord'
            capture.write_text('#!'+sys.executable+'\nimport os,time\nfrom array import array\n'
                'for n in range(600):\n'
                ' os.write(1,array("h",[4000,-4000]*160).tobytes() if 90<=n<100 else bytes(640))\n'
                ' time.sleep(.02)\n')
            capture.chmod(0o700)
            whisper=root/'fake-whisper'
            whisper.write_text('#!'+sys.executable+'\nimport sys,pathlib\n'
                'pathlib.Path(sys.argv[sys.argv.index("-of")+1]+".txt").write_text("forward")\n')
            whisper.chmod(0o700)
            (root/'sitecustomize.py').write_text('import socket\ndef forbidden(*a,**kw):raise AssertionError("MOCK network socket forbidden")\nsocket.socket=forbidden\n')
            env=dict(os.environ,PATH=str(root)+os.pathsep+os.environ['PATH'],
                PYTHONPATH=str(root)+os.pathsep+str(Path(__file__).resolve().parents[1]),PYTHONDONTWRITEBYTECODE='1')
            p=subprocess.Popen([sys.executable,'-B','-u','-m','voice_control','--interactive-mic','--offline-mic',
                '--console','json','--event-log',str(root/'events.jsonl'),'--whisper-cli',str(whisper),
                '--model',str(model)],env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
            lines=Queue()
            def read():
                for line in p.stdout:lines.put(json.loads(line))
            reader=threading.Thread(target=read,daemon=True);reader.start()
            def wait(kind):
                deadline=time.monotonic()+8
                while time.monotonic()<deadline:
                    try:e=lines.get(timeout=.1)
                    except Empty:
                        if p.poll() is not None:break
                        continue
                    if e['event']==kind:return e
                self.fail('missing '+kind+'; process='+str(p.poll()))
            try:
                ready=wait('READY');self.assertIn('NO UDP / NO MOTOR',ready['mode'])
                pending=wait('PENDING_CONFIRMATION')
                p.stdin.write(pending['prompt']+'\n');p.stdin.flush()
                confirm=wait('CONFIRM_RESULT');self.assertTrue(confirm['offline']);self.assertIsNone(confirm['response'])
                p.stdin.write('/stop\n');p.stdin.flush();stop=wait('STOP')
                self.assertFalse(stop['confirmed']);self.assertTrue(stop['local_confirmed'])
                p.stdin.write('/quit\n');p.stdin.flush();p.wait(timeout=4);reader.join(1)
                self.assertEqual(p.returncode,0,p.stderr.read())
                rows=[json.loads(line) for line in (root/'events.jsonl').read_text().splitlines()]
                self.assertEqual(sum(e['event']=='TRANSCRIPT' for e in rows),1)
                self.assertIn('WORKER_DIAGNOSTICS',[e['event'] for e in rows])
                self.assertNotIn('FAIL_CLOSED',[e['event'] for e in rows])
                self.assertEqual(rows[-1]['diagnostics']['first_exception'],None)
            finally:
                if p.poll() is None:p.kill()
                p.communicate(timeout=4)


class ReplayTests(unittest.TestCase):
    def test_both_retained_logs_noise_cannot_advance_barrier_or_cancel_pending(self):
        stats={}
        for name in ('mic_idle_CJ2QYQ.log','mic_idle_GIqFGU.log'):
            events=[]
            for line in (EVIDENCE/name).read_text().splitlines():
                try:events.append(json.loads(line))
                except ValueError:pass
            rows=[e for e in events if e.get('event')=='TRANSCRIPT'];clock=Clock()
            clock.now=rows[0]['audio_started_monotonic_s']-.1;w=FakeWorkers();reports=[]
            app=Interactive(w,lambda:self.fail('replay attempted network'),reports.append,clock,offline=True)
            background=0
            from voice_control.interactive import is_background
            for e in rows:
                clock.now=e['at_monotonic_s'];app.poll()
                before=app.barrier;pending=app.session.pending;deadline=app.session.deadline
                app.recognition(dict(sequence=e['sequence'],text=e['text'],asr_s=e['asr_s'],
                    started=e['audio_started_monotonic_s'],ended=e['audio_ended_monotonic_s']))
                if is_background(e['text']):
                    background+=1;self.assertEqual(app.barrier,before)
                    self.assertEqual(app.session.pending,pending);self.assertEqual(app.session.deadline,deadline)
            stale=[e for e in reports if e['event']=='DISCARDED_STALE_AUDIO']
            self.assertTrue(all(e['before_barrier'] or e['age_expired'] for e in stale))
            stats[name]={'transcripts':len(rows),'background':background,'discarded':len(stale),
                'pending':sum(e['event']=='PENDING_CONFIRMATION' for e in reports)}
            self.assertFalse(app.mock.events)
        self.assertEqual(sum(s['transcripts'] for s in stats.values()),39)
        print('REPLAY_SUMMARY '+json.dumps(stats),file=sys.stderr)


if __name__=='__main__':unittest.main()
