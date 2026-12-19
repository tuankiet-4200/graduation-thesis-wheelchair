"""One RX observation, virtual30s; no serial/process/network hardware calls."""
from pathlib import Path
from unittest.mock import patch
import contextlib,io,sys,tempfile,unittest
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import m10_serial_observe_once as x
import m10_rf5_operator as o
class Hardware:
 def __init__(self,case='normal'):self.t=0.;self.case=case;self.opened=[];self.closed=[];self.owner_reads=0
 def now(self):return self.t
 def sleep(self,n):self.t+=n
 def preflight(self,role):
  if self.case=='preflight_error':raise RuntimeError('USB missing')
  return dict(resolved='/MOCK_'+role,MOCK_ONLY=True)
 def open(self,role):
  self.opened.append(role);hw=self
  class Port:
   def read(self,n):
    if hw.case=='interrupt' and hw.t>2:raise KeyboardInterrupt()
    return (b'p\x8cp\x00' if hw.case=='corrupt' else b'CONTROL_INPUT state=NEUTRAL reason=OK cal=1 need_neutral=0\n') if role=='hand' else b'Bridge readable log\n'
   def write(self,*_):raise AssertionError('NO serial TX')
   def close(self):
    hw.closed.append(role)
    if hw.case=='close_error' and role=='hand':raise RuntimeError('close failed')
  return Port()
 def settings(self,port):return dict(MOCK_ONLY=True,validation_error='changed baud' if self.case=='changed' and self.t>=10 else None)
 def ownership(self,device):
  self.owner_reads+=1;return dict(MOCK_ONLY=True,device=device,own_PID=123,other_pids=[456] if self.case=='changed' and self.t>=10 else [])
class Tests(unittest.TestCase):
 def run_case(self,case):
  temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);p=Path(temp.name);hw=Hardware(case)
  with patch.object(x,'check',return_value={}),contextlib.redirect_stdout(io.StringIO()):code=x.observe(p,hw,lambda:None)
  return p,hw,code,o.load(p/'result.json')
 def test_exact30s_one_open_each_no_readiness_and_repeat_blocked(self):
  p,hw,code,r=self.run_case('normal');self.assertEqual(code,0);self.assertGreaterEqual(r['receive_window_s'],30);self.assertLess(r['receive_window_s'],30.03)
  self.assertEqual(hw.opened,['bridge','hand']);self.assertEqual(hw.closed,['bridge','hand']);self.assertFalse(r['readiness_granted']);self.assertFalse(r['F01_started']);self.assertEqual(r['tx_bytes'],0)
  self.assertEqual(len(o.rows(p/'settings.jsonl')),14);self.assertEqual(hw.owner_reads,14)
  with patch.object(x,'check',return_value={}):
   with self.assertRaisesRegex(o.CampaignAbort,'consumed'):x.observe(p,hw,lambda:self.fail('No second attestation/IO'))
  self.assertEqual(len(hw.opened),2)
 def test_corrupt_RX_retained_never_a_control_PASS(self):
  p,hw,code,r=self.run_case('corrupt');self.assertEqual(code,0);self.assertGreater(r['roles']['hand']['nontext_bytes'],0);self.assertEqual(r['classification'],'OBSERVATION_COMPLETE_ONLY');self.assertFalse(r['readiness_granted'])
  raw=b''.join(bytes.fromhex(v['hex']) for v in o.rows(p/'rx.jsonl') if v['role']=='hand');self.assertEqual(raw,(p/'hand.bin').read_bytes())
 def test_midstream_settings_and_other_owner_are_recorded(self):
  p,hw,code,r=self.run_case('changed');self.assertEqual(code,0);self.assertTrue(any(v['settings']['validation_error'] for v in o.rows(p/'settings.jsonl')));self.assertTrue(any(v['ownership']['other_pids'] for v in o.rows(p/'ownership.jsonl')))
 def test_interruption_closes_and_preserves_actual_status(self):
  p,hw,code,r=self.run_case('interrupt');self.assertEqual(code,130);self.assertEqual(r['actual_exit'],130);self.assertTrue((p/'ABORT.json').exists());self.assertEqual(len(hw.closed),2);self.assertLess(r['receive_window_s'],30)
 def test_preflight_failure_no_open_or_retry(self):
  p,hw,code,r=self.run_case('preflight_error');self.assertEqual(code,1);self.assertEqual(hw.opened,[]);self.assertTrue((p/'run.once').exists());self.assertIsNone(r['receive_window_s'])
 def test_close_error_never_normal_completion(self):
  p,hw,code,r=self.run_case('close_error');self.assertEqual(code,1);self.assertFalse(r['closed']);self.assertNotEqual(r['classification'],'OBSERVATION_COMPLETE_ONLY');self.assertTrue((p/'ABORT.json').exists())
 def test_same_shared_opener_and_no_settings_writes(self):
  sentinel=object()
  with patch.object(x.console_init,'open_console',return_value=sentinel) as opened:self.assertIs(x.Hardware().open('hand'),sentinel)
  opened.assert_called_once_with('hand')
  # No delegation to the old two-attempt diagnostic run/prepare or device programmer.
  import ast
  tree=ast.parse(Path(x.__file__).read_text());calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call)]
  self.assertFalse(any(getattr(n.func,'attr',None) in ('reset_input_buffer','setDTR','setRTS','flash','connect') for n in calls))
 def test_initial_attestation_requires_correct_text_and_EOF_aborts(self):
  clock=[0.];fake=type('IO',(),{})();fake.input_line=__import__('unittest').mock.Mock(side_effect=['wrong',None,'VM OFF'])
  with patch.object(x.o,'IO',return_value=fake),patch.object(x.time,'monotonic',side_effect=lambda:clock[0]),patch.object(x.time,'sleep',side_effect=lambda n:clock.__setitem__(0,clock[0]+n)),contextlib.redirect_stdout(io.StringIO()):x.attest_vm()
  fake.input_line.side_effect=o.CampaignAbort('EOF is not authorization')
  with patch.object(x.o,'IO',return_value=fake),contextlib.redirect_stdout(io.StringIO()):
   with self.assertRaisesRegex(o.CampaignAbort,'EOF'):x.attest_vm()
 def test_actual_preparation_and_wrapper_check_are_file_only(self):
  import subprocess
  with tempfile.TemporaryDirectory() as d,patch.object(x.Hardware,'open',side_effect=AssertionError('No hardware')),contextlib.redirect_stdout(io.StringIO()):
   p=Path(d)/'prepared';x.prepare(p);x.check(p)
   self.assertEqual(subprocess.run(['bash','-n',str(p/'run.sh')],capture_output=True).returncode,0)
   self.assertFalse((p/'run.once').exists());self.assertFalse((p/'result.json').exists())
if __name__=='__main__':unittest.main()
