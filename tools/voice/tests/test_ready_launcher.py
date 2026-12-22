"""Minimal normal-operation wrapper; fake commands/UDP only, no hardware."""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
R=Path(__file__).resolve().parents[3];sys.path[:0]=[str(R/'tools/voice')]
import voice_control.udp_transport as udp
SCRIPT=R/'tools/voice/scripts/run_ready_device_mic.sh'


class Tests(unittest.TestCase):
    def test_actual_STOP_inline_checks_MODE_and_timeout_without_retry(self):
        code=SCRIPT.read_text().split("<<'PY'\n",1)[1].split('\nPY\n',1)[0]
        for case in ('ok','HAND','timeout'):
            with self.subTest(case=case),tempfile.TemporaryDirectory() as tmp:
                class Client:
                    def __init__(self,*a):
                        self.args=a;self.stops=0;self.closed=False;self.request_trace=[{'request':1,'type':'STOP','rtt_ms':28.14}]
                    def stop(self):
                        self.stops+=1
                        if case=='timeout':raise RuntimeError('UNCERTAIN: timed out')
                        return dict(status='ACK',authority='STOPPED',mode='HAND' if case=='HAND' else 'VOICE',state='IDLE',active=0,token='')
                    def close(self):self.closed=True
                c=Client()
                from types import SimpleNamespace
                import voice_control.control as control
                control_fake=SimpleNamespace(query=lambda:dict(mode='VOICE',output_off=True,stationary=True,fault=False,authority=False),close=lambda:None)
                with contextlib.redirect_stdout(io.StringIO()),patch.object(udp,'UDPClient',return_value=c) as ctor,patch.object(sys,'argv',['readiness',tmp]),patch.object(control,'ControlClient',return_value=control_fake):
                    if case=='ok':exec(compile(code,str(SCRIPT),'exec'),{})
                    else:
                        with self.assertRaises(RuntimeError):exec(compile(code,str(SCRIPT),'exec'),{})
                ctor.assert_called_once_with('192.168.4.1',8765,.15,'B_LITE_DEVICE')
                self.assertEqual(c.stops,1);self.assertTrue(c.closed)
                record=json.loads((Path(tmp)/'readiness_stop.json').read_text());self.assertEqual(record['error'] is None,case=='ok')
    def test_exact_shell_wrapper_reuses_normal_mic_and_blocks_admission_failure(self):
        for case in ('ok','stop_timeout','network_fail'):
            with self.subTest(case=case),tempfile.TemporaryDirectory() as tmp:
                t=Path(tmp);bindir=t/'bin';bindir.mkdir();logs=t/'session';logs.mkdir();calls=t/'calls.jsonl'
                fake='''#!PYTHON
import sys,os,json
from pathlib import Path
name=Path(sys.argv[0]).name;args=sys.argv[1:];p=Path(os.environ['MOCK_LOG']);case=os.environ['MOCK_CASE']
with Path(os.environ['MOCK_CALLS']).open('a') as f:f.write(json.dumps([name,*args])+'\\n')
if name=='mktemp':print(p)
elif name=='nmcli':
 if 'DEVICE,TYPE' in args:print('wlo1:wifi')
 elif 'GENERAL.CONNECTION' in args:print('wheelchair-b-lite')
elif name=='voice_python':
 if 'voice_control.network_preflight' in args:
  Path(args[args.index('--log')+1]).write_text(json.dumps({'status':'MOCK_ONLY'}))
  if case=='network_fail':sys.exit(2)
 elif '-' in args:
  sys.stdin.read();(p/'readiness_stop.json').write_text(json.dumps({'scope':'MOCK_ONLY','error':case if case=='stop_timeout' else None}))
  if case=='stop_timeout':sys.exit(2)
 elif 'voice_control' in args:
  Path(args[args.index('--event-log')+1]).write_text(json.dumps({'event':'MOCK_ONLY; no microphone/network/hardware'})+'\\n')
'''.replace('PYTHON',sys.executable,1)
                for name in ('mktemp','nmcli','sudo','ping','voice_python'):
                    path=bindir/name;path.write_text(fake);path.chmod(0o755)
                env={**os.environ,'PATH':str(bindir)+':/usr/bin:/bin','VOICE_PYTHON':str(bindir/'voice_python'),'MOCK_LOG':str(logs),'MOCK_CASE':case,'MOCK_CALLS':str(calls)}
                q=subprocess.run(['bash',str(SCRIPT)],cwd=R,env=env,input='',text=True,capture_output=True,timeout=10)
                invocations=[json.loads(s) for s in calls.read_text().splitlines()]
                app=[v for v in invocations if 'voice_control' in v]
                self.assertEqual(q.returncode,0 if case=='ok' else 2,q.stderr)
                self.assertEqual(len(app),int(case=='ok'))
                self.assertEqual(json.loads((logs/'exit.json').read_text())['actual_exit'],q.returncode)
                self.assertFalse(any('connection' in v and 'up' in v for v in invocations))
                self.assertFalse(any('esptool' in str(v) or 'mode voice' in str(v) or 'STM32_Programmer' in str(v) for v in invocations))
                if app:
                    self.assertIn('--interactive-mic',app[0]);self.assertEqual(app[0][app[0].index('--threads')+1],'4');self.assertEqual(app[0][app[0].index('--asr-timeout')+1],'2')


if __name__=='__main__':unittest.main(verbosity=2)
