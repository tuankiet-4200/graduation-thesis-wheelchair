"""EOF must never be a manual Enter authorization. No hardware IO."""
from pathlib import Path
from unittest.mock import patch
import ast,io,sys,unittest
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import m10_rf5_operator as o
class Tests(unittest.TestCase):
 def test_historical_EOF_was_indistinguishable_from_Enter(self):
  p=R/'docs/testing/evidence/M10_REPOSITORY_CHECKPOINT/held_closeout_20261218_01/archived_input_line_before.py'
  namespace=dict(vars(o));exec(compile(p.read_text(),str(p),'exec'),namespace)
  for text in ['', '\n']:
   with patch.object(o.select,'select',return_value=([object()],[],[])),patch.object(o.sys,'stdin',io.StringIO(text)):
    self.assertEqual(namespace['input_line'](None),'')
 def test_real_Enter_is_accepted_but_EOF_fails_closed(self):
  with patch.object(o.select,'select',return_value=([object()],[],[])):
   with patch.object(o.sys,'stdin',io.StringIO('\n')):self.assertEqual(o.IO().input_line(),'')
   with patch.object(o.sys,'stdin',io.StringIO('')):
    with self.assertRaisesRegex(o.CampaignAbort,'EOF is not authorization'):o.IO().input_line()
 def test_no_input_and_confirmation_grammar_unchanged(self):
  with patch.object(o.select,'select',return_value=([],[],[])):self.assertIsNone(o.IO().input_line())
  with patch.object(o.select,'select',return_value=([object()],[],[])),patch.object(o.sys,'stdin',io.StringIO('/confirm 1\n')):self.assertEqual(o.IO().input_line(),'/confirm 1')
if __name__=='__main__':unittest.main()
