"""Automatic physical proofs, explicit fresh Enter authorization and readable UI."""
from pathlib import Path
from unittest.mock import patch,Mock
from types import SimpleNamespace
import contextlib,io,sys,tempfile,threading,unittest
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import m10_independent_operator as m
import m10_rf5_operator as o
class Tests(unittest.TestCase):
 def make(self,p,input_line):
  o.save(p/'pins.json',dict(mock_only=False));x=SimpleNamespace(mock=False,input_line=input_line,sleep=lambda _:None)
  r=m.Run(p,x);r.health=Mock(return_value=[]);return r
 def test_enter_is_required_and_saved_as_manual_authorization(self):
  with tempfile.TemporaryDirectory() as d,contextlib.redirect_stdout(io.StringIO()):
   p=Path(d);r=self.make(p,Mock(side_effect=[None,'']))
   r.ask('Press ENTER to AUTHORIZE MODE HAND once: ','')
   receipt=o.rows(p/'operator_inputs.jsonl');self.assertEqual(receipt[0]['actual'],'');self.assertIn('AUTHORIZE MODE HAND',receipt[0]['prompt']);self.assertFalse(r.prompt_active)
 def test_queued_enter_discarded_new_enter_required(self):
  with tempfile.TemporaryDirectory() as d,contextlib.redirect_stdout(io.StringIO()):
   p=Path(d);r=self.make(p,Mock(side_effect=['',None,None,'']))
   r.ask('AUTHORIZE MODE HAND','')
   self.assertEqual(o.rows(p/'input_rejections.jsonl')[0]['actual'],'')
   self.assertEqual(len(o.rows(p/'operator_inputs.jsonl')),1)
   self.assertFalse((p/'console/requests').exists())
 def test_manual_deadline_stays35s(self):
  with tempfile.TemporaryDirectory() as d,contextlib.redirect_stdout(io.StringIO()):
   p=Path(d);r=self.make(p,Mock(return_value=None))
   with patch.object(m.time,'monotonic',side_effect=[0,35.1]):
    with self.assertRaisesRegex(o.CampaignAbort,'gate35s'):r.ask('AUTHORIZE MODE HAND','')
   self.assertFalse(r.prompt_active)
 def test_routine_background_status_is_quiet_but_important_events_show(self):
  with tempfile.TemporaryDirectory() as d:
   r=self.make(Path(d),Mock());r.prompt_active=True;out=io.StringIO()
   with contextlib.redirect_stdout(out):
    r.show_console_line('[B STATUS] elapsed=20s\n');r.show_console_line('[hand] Hand state/calibration: FORWARD\n');r.show_console_line('[bridge] MODE_RESULT selected=1\n');r.show_console_line('ABORT fault\n')
   self.assertNotIn('elapsed',out.getvalue());self.assertNotIn('state/calibration',out.getvalue());self.assertIn('MODE_RESULT',out.getvalue());self.assertIn('ABORT',out.getvalue())
 def test_automatic_physical_proof_has_no_keyboard_attestation(self):
  with tempfile.TemporaryDirectory() as d,contextlib.redirect_stdout(io.StringIO()):
   p=Path(d);r=self.make(p,Mock(side_effect=AssertionError('No keyboard expected')))
   observed={'line':'actual calibrated FORWARD/raw-held fixture'}
   with patch.object(m,'wait_physical',return_value=observed) as wait:
    self.assertEqual(m.physical_action(r,True,'held_before.json'),observed)
   wait.assert_called_once_with(r,True,budget=35);self.assertFalse((p/'operator_inputs.jsonl').exists());self.assertEqual(o.load(p/'held_before.json'),observed)
if __name__=='__main__':unittest.main()
