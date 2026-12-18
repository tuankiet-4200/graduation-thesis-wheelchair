"""Display regression: mode ACK/calibration cannot be mistaken for action admission."""
from pathlib import Path
import sys,unittest,ast
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import m10_rf5_operator as o
class Tests(unittest.TestCase):
 def test_mode_ACK_is_explicitly_not_admission(self):
  s=o.console_message('[B] READY / VOICE ACK CONFIRMED. Start Terminal A',True,True)
  self.assertIn('VOICE MODE ACK CONFIRMED',s);self.assertIn('ADMISSION NOT COMPLETE',s)
  self.assertIn('KEEP DEADMAN RELEASED AND HAND NEUTRAL',s);self.assertIn('DO NOT PRESS OR TILT',s)
  self.assertNotIn('NOW PRESS',s)
 def test_calibration_ready_is_not_press_permission(self):
  s=o.console_message('[hand] HAND READY: cal=1, NEUTRAL, OK',True,True)
  self.assertIn('READY ONLY',s);self.assertIn('not a press cue',s)
 def test_other_workflows_and_events_keep_existing_output(self):
  self.assertEqual(o.console_message('FAULT raw evidence',True,True),'FAULT raw evidence')
  self.assertEqual(o.console_message('[B] READY / VOICE ACK',False,True),'[B] READY / VOICE ACK CONFIRMED. Launcher continues automatically; no extra terminal command.')
 def test_safety_and_settling_functions_are_unchanged(self):
  E=R/'docs/testing/evidence/M10_SYSTEM/admission_cue_20261218_01/before/tools'
  def nodes(path):return {n.name:ast.dump(n) for n in ast.parse(path.read_text()).body if hasattr(n,'name')}
  a,b=nodes(E/'m10_rf5_operator.py'),nodes(R/'tools/m10_rf5_operator.py')
  old_io=next(n for n in ast.parse((E/'m10_rf5_operator.py').read_text()).body if getattr(n,'name',None)=='IO');new_io=next(n for n in ast.parse((R/'tools/m10_rf5_operator.py').read_text()).body if getattr(n,'name',None)=='IO')
  self.assertEqual([ast.dump(n) for n in old_io.body if getattr(n,'name',None)!='input_line'],[ast.dump(n) for n in new_io.body if getattr(n,'name',None)!='input_line'])
  for name in ['Session','capture','hand_ack','fault','finish']:self.assertEqual(a[name],b[name],name)
  old_udp=next(n for n in ast.parse((E/'m10_rf5_operator.py').read_text()).body if getattr(n,'name',None)=='udp_stop')
  new_udp=next(n for n in ast.parse((R/'tools/m10_rf5_operator.py').read_text()).body if getattr(n,'name',None)=='udp_stop')
  self.assertEqual([ast.dump(n) for n in old_udp.body[:-1]],[ast.dump(n) for n in new_udp.body[:-1]])
  self.assertIn('CONNECTIVITY STOP CONFIRMED',ast.unparse(new_udp.body[-1]))
  a=ast.parse((E/'m10_independent_operator.py').read_text());b=ast.parse((R/'tools/m10_independent_operator.py').read_text())
  old=next(n for n in a.body if isinstance(n,ast.ClassDef) and n.name=='Run');new=next(n for n in b.body if isinstance(n,ast.ClassDef) and n.name=='Run')
  for name in ['health','wait','settle','mode','cleanup']:
   self.assertEqual(ast.dump(next(n for n in old.body if getattr(n,'name',None)==name)),ast.dump(next(n for n in new.body if getattr(n,'name',None)==name)),name)
if __name__=='__main__':unittest.main()
