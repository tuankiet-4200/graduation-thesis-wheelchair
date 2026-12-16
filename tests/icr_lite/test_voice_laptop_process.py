"""Actual persistent app subprocess + UDP loopback + production C vehicle core.

Only PCM capture and ASR text are scripted test doubles, never a real microphone
or recognition-accuracy result. Workers/owner/codec/socket/lifecycle are real.
"""
import json
import os
from pathlib import Path
from queue import Queue, Empty
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest

ROOT = Path(__file__).resolve().parents[2]
VOICE = Path(os.environ.get('M92_VOICE_ROOT', str(ROOT.parent/'graduation-thesis-voice')))
FIXTURES = Path(os.environ.get('M92_SESSION_FIXTURE_DIR', str(ROOT/'tests/icr_lite/build/voice_laptop')))
EVIDENCE = os.environ.get('M92_PROCESS_EVIDENCE')


class ProcessIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix='voice-app-loopback-')
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name)
        self.streams = {}; self.processes = []; self.logs = {}; self.trace = []
        self.addCleanup(self.cleanup)
        self.make_executable('arecord', '''
from array import array
import os,pathlib,sys,time
root=pathlib.Path(os.environ['VOICE_TEST_CONTROL']);left=0
while True:
    if (root/'trigger').exists():
        (root/'trigger').unlink();left=15
    frame=array('h',[2000,-2000]*160).tobytes() if left else b'\\0'*640
    if left:left-=1
    os.write(sys.stdout.fileno(),frame);time.sleep(.02)
''')
        self.make_executable('whisper-test', '''
import os,pathlib,sys,time
root=pathlib.Path(os.environ['VOICE_TEST_CONTROL'])
if (root/'fail').exists():sys.exit(7)
time.sleep(float((root/'delay').read_text()))
pathlib.Path(sys.argv[sys.argv.index('-of')+1]+'.txt').write_text((root/'text').read_text())
''')
        (self.path/'model.bin').touch()
        (self.path/'delay').write_text('0.01')
        (self.path/'text').write_text('forward')
        self.bridge = self.spawn('bridge', [sys.executable, '-B', str(ROOT/'tools/voice_laptop_bridge.py'),
            '--fixture', str(FIXTURES/'voice_session_1.so'), '--port', '0', '--seconds', '60'])
        ready = self.wait_event('bridge', 'READY')
        env = dict(os.environ, PYTHONPATH=str(VOICE/'tools/voice'), PYTHONDONTWRITEBYTECODE='1',
                   VOICE_TEST_CONTROL=str(self.path), PATH=str(self.path)+os.pathsep+os.environ['PATH'])
        self.app = self.spawn('app', [sys.executable, '-B', '-u', '-m', 'voice_control', '--interactive-mic',
            '--console', 'json', '--event-log', str(self.path/'app_events.jsonl'),
            '--udp', f"127.0.0.1:{ready['endpoint'][1]}", '--device-profile', 'B_LITE_DEVICE',
            '--whisper-cli', str(self.path/'whisper-test'), '--model', str(self.path/'model.bin'),
            '--threads', '2'], env=env)
        self.wait_event('app', 'READY')

    def make_executable(self, name, body):
        path=self.path/name;path.write_text('#!'+sys.executable+'\n'+body);path.chmod(0o700)

    def spawn(self, name, args, env=None):
        p=subprocess.Popen(args, cwd=VOICE, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, text=True, bufsize=1)
        self.processes.append(p);self.streams[name]=Queue();self.logs[name]=[]
        def read():
            for line in p.stdout:
                self.logs[name].append(line)
                try:self.streams[name].put(json.loads(line))
                except ValueError:pass
        thread=threading.Thread(target=read,daemon=True);thread.start()
        return p

    def wait_event(self, name, event, timeout=5, predicate=lambda x: True):
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            try:r=self.streams[name].get(timeout=min(.1,max(.001,deadline-time.monotonic())))
            except Empty:continue
            if r.get('event')==event and predicate(r):return r
        self.fail(f'missing {name} {event}: '+''.join(self.logs[name][-12:]))

    def key(self, line):
        self.app.stdin.write(line+'\n');self.app.stdin.flush()

    def speech(self, text, delay=.01):
        (self.path/'text').write_text(text);(self.path/'delay').write_text(str(delay))
        (self.path/'trigger').touch()

    def start(self, text='forward'):
        # Capture preroll and previous STOP barriers must have cleared.
        time.sleep(.2);self.speech(text)
        pending=self.wait_event('app','PENDING_CONFIRMATION')
        self.key(pending['prompt'])
        result=self.wait_event('app','CONFIRM_RESULT')
        self.assertEqual(result['response']['authority'],'ACCEPTED',result)
        self.wait_event('bridge','STATE',predicate=lambda r:r['authorized']==1)

    def test_real_workers_and_UDP_owner_continue_during_blocking_ASR_then_STOP_and_exit(self):
        self.start()
        time.sleep(.2)  # Do not cross the post-START stale-audio/preroll barrier.
        self.speech('thank you',delay=.35)
        self.wait_event('app','REJECTED_TRANSCRIPT')
        self.key('/stop');self.assertTrue(self.wait_event('app','STOP')['confirmed'])
        end=self.wait_event('app','TRANSPORT_END');self.trace=end['request_trace']
        keep=[r['send_monotonic_s'] for r in self.trace if r['type']=='KEEP']
        self.assertGreaterEqual(len(keep),10)
        intervals=[b-a for a,b in zip(keep,keep[1:])]
        self.assertLess(max(intervals),.12,intervals)
        self.assertEqual(sum(r['type']=='START' for r in self.trace),1)
        self.wait_event('bridge','STATE',predicate=lambda r:r['authorized']==0 and r['starts']==1)
        # A fresh second utterance/confirmation uses the same persistent process.
        self.start('backward')
        self.key('/quit');self.app.wait(timeout=4)
        self.assertEqual(self.app.returncode,0,''.join(self.logs['app']))
        self.wait_event('bridge','STATE',predicate=lambda r:r['authorized']==0 and r['starts']==2)

    def test_actual_ASR_worker_subprocess_failure_stops_ACTIVE_and_exits_fail_closed(self):
        self.start();(self.path/'fail').touch();self.speech('backward')
        self.wait_event('app','FAIL_CLOSED')
        self.app.wait(timeout=4);self.assertEqual(self.app.returncode,2)
        self.wait_event('bridge','STATE',predicate=lambda r:r['authorized']==0 and r['starts']==1)
        self.assertFalse(any(r.get('event')=='CONFIRM_RESULT' and
            r.get('response',{}).get('active',0)>2 for r in self.json_logs('app')))

    def json_logs(self, name):
        result=[]
        for line in self.logs[name]:
            try:result.append(json.loads(line))
            except ValueError:pass
        return result

    def cleanup(self):
        for p in self.processes[::-1]:
            if p.poll() is None:
                p.send_signal(signal.SIGINT)
                try:p.wait(timeout=4)
                except subprocess.TimeoutExpired:p.kill();p.wait()
            if p.stdin:p.stdin.close()
        if EVIDENCE:
            out=Path(EVIDENCE);out.mkdir(parents=True,exist_ok=True)
            for name, lines in self.logs.items():
                (out/(self._testMethodName+'_'+name+'.jsonl')).write_text(''.join(lines))
            events=self.path/'app_events.jsonl'
            if events.exists():
                (out/(self._testMethodName+'_event_log.jsonl')).write_bytes(events.read_bytes())
        for p in self.processes:
            if p.stdout:p.stdout.close()


if __name__=='__main__':
    unittest.main(verbosity=2)
