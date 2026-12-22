"""Focused real-evidence absence of ACK and correlated post-ACK settling guards."""
from pathlib import Path
from unittest.mock import patch
import ast,copy,json,sys,time,unittest
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'));import m10_rf5_operator as o
E=R/'docs/testing/evidence/M10_RF5/remaining_20261218_07';O=E/'tests_01';O.mkdir(exist_ok=False)
class Remaining(unittest.TestCase):
 def fixture(self,name,ack_age=8):
  p=O/name;(p/'console').mkdir(parents=True);s=o.Session.__new__(o.Session);s.p=p
  now=time.monotonic();self.now=now;self.ack=now-ack_age;before=self.ack-1
  records=[dict(role='hand',monotonic_s=self.ack,line='REQUEST gesture=1 attempt=1 query=0'),dict(role='hand',monotonic_s=self.ack,line='RESULT gesture=1 attempt=1 outcome=1 known=1 actual=1'),dict(role='bridge',monotonic_s=self.ack,line='RESULT gesture=1 attempt=1 outcome=1 actual=1 submitted=1')]
  (p/'console/hand_mode.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in records));(p/'console/modes.jsonl').write_text(json.dumps(dict(monotonic_s=self.ack,outcome=10,selected=1))+'\n')
  rows=[dict(monotonic_s=self.ack+.1+i*.4,requested_monotonic_s=self.ack+.05+i*.4,snapshot={'tick':10000+400*i},diagnostics={'selected':1}) for i in range(20)]
  s.live=lambda segment:rows;s.admit=lambda *a,**kw:rows[-1];return s,before,rows
 def test_real_session06_has_no_local_request_or_ACK(self):
  p=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261217_06';s=o.Session.__new__(o.Session);s.p=p
  with self.assertRaisesRegex(o.CampaignAbort,'Hand CONFIRMED'):o.hand_ack(s,1,0)
 def test_four_seconds_after_ACK_is_not_ready(self):
  s,b,rs=self.fixture('four_seconds',4)
  with self.assertRaisesRegex(o.CampaignAbort,'at least7s'):o.triple_gate_ready(s,1,b)
 def test_correlated_ACK_and_post_ACK_settled_rows_pass(self):
  s,b,rs=self.fixture('pass');m,row=o.triple_gate_ready(s,1,b);self.assertIn('gesture=1',m['line']);self.assertEqual(row,rs[-1])
 def test_wrong_ids_duplicate_results_or_changed_mode_rejected(self):
  for case in ['wrong_id','duplicate','mode']:
   s,b,rs=self.fixture(case);file=s.p/'console/hand_mode.jsonl';text=file.read_text()
   if case=='wrong_id':file.write_text(text.replace('RESULT gesture=1 attempt=1 outcome=1 known','RESULT gesture=9 attempt=1 outcome=1 known'))
   elif case=='duplicate':file.write_text(text+text.splitlines()[1]+'\n')
   else:rs[-1]['diagnostics']['selected']=4
   with self.assertRaises(o.CampaignAbort):o.triple_gate_ready(s,1,b)
 def test_pre_ACK_telemetry_cannot_supply_settling(self):
  s,b,rs=self.fixture('pre_ack');rs[:]=[dict(r,requested_monotonic_s=self.ack-.1) for r in rs]
  with self.assertRaisesRegex(o.CampaignAbort,'post-ACK'):o.triple_gate_ready(s,1,b)
 def test_all_safety_IO_transport_F01_and_hand_ACK_functions_unchanged(self):
  before=ast.parse((E/'preimages/tools/m10_rf5_operator.py').read_text());after=ast.parse((R/'tools/m10_rf5_operator.py').read_text())
  funcs=lambda tree:{n.name:ast.dump(n) for n in tree.body if isinstance(n,(ast.ClassDef,ast.FunctionDef))}
  a,b=funcs(before),funcs(after)
  for n in a:
   if n!='pc_idle':self.assertEqual(a[n],b[n],n)
if __name__=='__main__':
 result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Remaining));(E/'remaining_tests.json').write_text(json.dumps(dict(tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),hardware_execution=False),indent=2)+'\n');sys.exit(not result.wasSuccessful())
