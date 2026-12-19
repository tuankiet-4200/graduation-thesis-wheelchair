"""Initial VM-only120s; all action deadlines default35s. Clock/file-only tests."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch
import ast,contextlib,io,sys,tempfile,unittest
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import m10_independent_operator as m
import m10_rf5_operator as o
E=R/'docs/testing/evidence/M10_SYSTEM/initial_attestation_20261219_01'
class Tests(unittest.TestCase):
 def setup_run(self,p,response_at=None,eof_at=None):
  o.save(p/'pins.json',dict(independent_scope='f01'));clock=[0.]
  def read():
   if eof_at is not None and clock[0]>=eof_at:raise o.CampaignAbort('EOF is not authorization')
   return 'VM OFF' if response_at is not None and clock[0]>=response_at else None
  fake=SimpleNamespace(mock=False,input_line=read,sleep=lambda n:clock.__setitem__(0,clock[0]+n),usb=Mock(side_effect=AssertionError('No USB')),home_profile=Mock(side_effect=AssertionError('No network read')))
  r=m.Run(p,fake);return r,clock,fake
 def test_VM_OFF_at100s_accepted_initial_only(self):
  with tempfile.TemporaryDirectory() as d,contextlib.redirect_stdout(io.StringIO()):
   p=Path(d);r,clock,_=self.setup_run(p,100)
   with patch.object(m.time,'monotonic',side_effect=lambda:clock[0]):r.ask('initial VM OFF','VM OFF',initial_vm=True)
   self.assertGreaterEqual(clock[0],100);self.assertLess(clock[0],120)
   self.assertEqual(o.rows(p/'operator_inputs.jsonl')[0]['actual'],'VM OFF');self.assertFalse((p/'run.once').exists())
 def test_actual_run_timeout120_before_every_hardware_call(self):
  with tempfile.TemporaryDirectory() as d,contextlib.redirect_stdout(io.StringIO()):
   p=Path(d);r,clock,fake=self.setup_run(p)
   with patch.object(m,'check',return_value=[]),patch.object(m,'backend',return_value=fake),patch.object(m.time,'monotonic',side_effect=lambda:clock[0]),patch.object(m.subprocess,'run',side_effect=AssertionError('No hardware/process command')):
    with self.assertRaisesRegex(o.CampaignAbort,'gate120s expired'):m.run(p)
   self.assertGreaterEqual(clock[0],120);fake.usb.assert_not_called();fake.home_profile.assert_not_called()
   self.assertFalse(list(p.glob('*.once')));self.assertFalse((p/'ABORT.json').exists());self.assertFalse((p/'operator_inputs.jsonl').exists())
 def test_other_VM_attestation_remains35s(self):
  with tempfile.TemporaryDirectory() as d,contextlib.redirect_stdout(io.StringIO()):
   p=Path(d);r,clock,_=self.setup_run(p,100)
   with patch.object(m.time,'monotonic',side_effect=lambda:clock[0]):
    with self.assertRaisesRegex(o.CampaignAbort,'gate35s expired'):r.ask('final VM OFF','VM OFF')
   self.assertGreaterEqual(clock[0],35);self.assertLess(clock[0],36)
 def test_120s_forbidden_after_execution_or_wrong_prompt(self):
  for context in ['segment','child','marker','expected']:
   with self.subTest(context=context),tempfile.TemporaryDirectory() as d:
    p=Path(d);r,_,_=self.setup_run(p)
    if context=='segment':r.segment='fault'
    if context=='child':r.children=[object()]
    if context=='marker':(p/'run.once').write_text('{}')
    with self.assertRaisesRegex(o.CampaignAbort,'only allowed before execution'):
     r.ask('not an initial attestation','' if context=='expected' else 'VM OFF',initial_vm=True)
 def test_EOF_never_authorizes_even_with_longer_wait(self):
  with tempfile.TemporaryDirectory() as d,contextlib.redirect_stdout(io.StringIO()):
   p=Path(d);r,clock,_=self.setup_run(p,eof_at=50)
   with patch.object(m.time,'monotonic',side_effect=lambda:clock[0]):
    with self.assertRaisesRegex(o.CampaignAbort,'EOF'):r.ask('initial','VM OFF',initial_vm=True)
   self.assertFalse((p/'operator_inputs.jsonl').exists())
 def test_only_ask_and_initial_call_changed(self):
  before=ast.parse((E/'before_m10_independent_operator.py').read_text());after=ast.parse((R/'tools/m10_independent_operator.py').read_text())
  oldrun=next(n for n in before.body if getattr(n,'name',None)=='run');newrun=next(n for n in after.body if getattr(n,'name',None)=='run')
  calls=[n for n in ast.walk(oldrun) if isinstance(n,ast.Call) and getattr(n.func,'attr',None)=='ask' and any(isinstance(a,ast.Constant) and a.value=='VM OFF' for a in n.args)]
  self.assertEqual(len(calls),1);calls[0].keywords.append(ast.keyword(arg='initial_vm',value=ast.Constant(True)))
  for tree in [before,after]:
   cls=next(n for n in tree.body if getattr(n,'name',None)=='Run');cls.body=[n for n in cls.body if getattr(n,'name',None)!='ask']
  self.assertEqual(ast.dump(before),ast.dump(after))
if __name__=='__main__':unittest.main()
