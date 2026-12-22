"""Installed serial configuration and RX-only qualification/gates, offline only."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import contextlib,io,json,os,subprocess,sys,termios,time,unittest
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'));sys.path.insert(0,str(Path(__file__).parent))
import m10_rf5_serial_rx as rx
from serial_rx_mock import Hardware,HAND,BRIDGE
E=R/'docs/testing/evidence/M10_RF5/serial_rx_20261217_04';O=E/'tests_01';O.mkdir(exist_ok=False)
class RX(unittest.TestCase):
 def prepare(self,name):
  p=O/name
  with contextlib.redirect_stdout(io.StringIO()):rx.prepare(p,mock_only=True)
  return p
 def step(self,p,index,case='normal',expected=0):
  file=p/('terminal_d1_rx.sh' if index==1 else 'terminal_d2_reopen.sh');subprocess.run(['bash','-n',file],check=True)
  env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','M10_SERIAL_RX_MOCK':str(R/'tests/m10_rf5/serial_rx_mock.py'),'M10_RX_CASE':case}
  q=subprocess.run(['bash',str(file)],input='RX ONLY VM OFF\n',text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env,cwd=R,timeout=10)
  (p/f'test_{index}_{case}_{len(list(p.glob("test_*.log")))}.log').write_text(q.stdout);self.assertEqual(q.returncode,expected,q.stdout[-1500:]);return q
 def test_pass_RX_only_closes_all_and_blocks_more_opening(self):
  p=self.prepare('pass');self.step(p,1);v=rx.valid_ready(p,rx.d.sha(p/'pins.json'));self.assertTrue(v['closed']);self.assertEqual(v['tx_bytes'],0)
  before=(p/'mock_trace.jsonl').read_bytes();self.step(p,2,expected=1);self.assertEqual(before,(p/'mock_trace.jsonl').read_bytes())
 def test_corruption_then_one_explicit_reopen(self):
  p=self.prepare('reopen');self.step(p,1,'corrupt',2);self.assertFalse((p/'ready.json').exists());self.assertEqual(rx.d.load(p/'attempt_1/result.json')['status'],'INCOMPLETE')
  self.step(p,2);rx.valid_ready(p,rx.d.sha(p/'pins.json'));trace=[json.loads(l) for l in (p/'mock_trace.jsonl').read_text().splitlines()];self.assertEqual(sum(v['op']=='RX_OPEN' for v in trace),4);self.assertEqual(sum(v['op']=='RX_CLOSE' for v in trace),4)
  before=(p/'mock_trace.jsonl').read_bytes();self.step(p,2,expected=1);self.assertEqual(before,(p/'mock_trace.jsonl').read_bytes())
 def test_silence_is_incomplete_not_bridge_acceptance(self):
  p=self.prepare('silent');self.step(p,1,'silent_bridge',2);self.assertFalse((p/'ready.json').exists());self.assertFalse(rx.d.load(p/'attempt_1/result.json')['assessment']['roles']['bridge']['ready'])
 def test_fault_or_partial_open_failure_closes_and_stops(self):
  for case in ['fault','open_fail']:
   p=self.prepare(case);self.step(p,1,case,1);self.assertTrue((p/'STOP.json').exists());trace=[json.loads(l) for l in (p/'mock_trace.jsonl').read_text().splitlines()];self.assertIn({'op':'RX_CLOSE','role':'hand'},trace)
   before=(p/'mock_trace.jsonl').read_bytes();self.step(p,2,expected=1);self.assertEqual(before,(p/'mock_trace.jsonl').read_bytes())
 def test_missing_first_attempt_no_device_access(self):
  p=self.prepare('missing');self.step(p,2,expected=1);self.assertFalse((p/'mock_trace.jsonl').exists());self.assertFalse((p/'attempt_2.once').exists())
 def test_old_readiness_and_raw_tamper_rejected(self):
  p=self.prepare('tamper');self.step(p,1)
  with patch.object(rx.time,'monotonic',return_value=time.monotonic()+181),self.assertRaises(rx.ReadinessMissing):rx.valid_ready(p,rx.d.sha(p/'pins.json'))
  with (p/'attempt_1/hand.bin').open('ab') as f:f.write(b'changed')
  with self.assertRaisesRegex(RuntimeError,'evidence changed'):rx.valid_ready(p,rx.d.sha(p/'pins.json'))
 def test_actual_termios_and_pyserial_expectations(self):
  cfg=dict(baudrate=115200,bytesize=8,parity='N',stopbits=1,xonxoff=False,rtscts=False,dsrdtr=False)
  port=SimpleNamespace(get_settings=lambda:cfg,fileno=lambda:123,dtr=False,rts=False,exclusive=True)
  attrs=[0,0,termios.CS8,0,termios.B115200,termios.B115200,[]]
  with patch.object(rx.termios,'tcgetattr',return_value=attrs):self.assertTrue(rx.serial_settings(port)['kernel']['CS8'])
  for slot,value in [(4,termios.B9600),(2,termios.CS7),(0,termios.ISTRIP),(2,termios.CS8|termios.PARENB)]:
   bad=list(attrs);bad[slot]=value
   with patch.object(rx.termios,'tcgetattr',return_value=bad),self.assertRaises(RuntimeError):rx.serial_settings(port)
  import serial
  class Fake:
   def open(self):self.opened=True
   def close(self):self.closed=True
  fake=Fake()
  with patch.object(serial,'Serial',return_value=fake) as constructor,patch.object(rx,'serial_settings',return_value={}):
   self.assertIs(rx.open_serial('hand'),fake);self.assertFalse(fake.dtr);self.assertFalse(fake.rts);self.assertEqual(fake.port,rx.d.PORT['hand']);kwargs=constructor.call_args.kwargs;self.assertEqual((kwargs['baudrate'],kwargs['bytesize'],kwargs['parity'],kwargs['stopbits']),(115200,8,'N',1));self.assertTrue(kwargs['exclusive']);self.assertFalse(kwargs['rtscts'])
if __name__=='__main__':
 result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(RX));rx.d.save(E/'rx_tests.json',dict(tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),hardware_execution=False,receiver_sha256=rx.d.sha(R/'tools/m10_rf5_serial_rx.py')));sys.exit(not result.wasSuccessful())
