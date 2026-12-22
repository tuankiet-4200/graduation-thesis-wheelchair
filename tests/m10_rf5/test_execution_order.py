"""Pure sequencing guards; runtime/authority protections must stay fail-closed."""
from pathlib import Path
from unittest.mock import patch
import ast,contextlib,io,json,tempfile,time,sys,unittest
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import m10_rf5_operator as o
E=R/'docs/testing/evidence/M10_RF5/vmoff_order_20261217_03'
class NoHardware:
 def __getattr__(self,name):raise AssertionError('Unexpected IO: '+name)
class Order(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(prefix='rf5_order_');self.addCleanup(self.tmp.cleanup);self.p=Path(self.tmp.name)
  self.s=o.Session.__new__(o.Session);self.s.p=self.p;self.s.pins={};self.s.io=NoHardware()
 def file(self,name,value=None):
  p=self.p/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(value or {}))
 def ready(self):
  self.file('preflight.json');self.file('console/live.json',{'initial_ack':True});self.file('capture/idle/live.json')
 def test_C2_before_C1_does_not_consume_marker_or_abort(self):
  self.ready()
  with self.assertRaisesRegex(o.PrerequisiteNotReady,'C1'):o.require_order(self.s,'pc-idle')
  self.assertFalse((self.p/'pc_idle.once').exists());self.assertFalse((self.p/'ABORT.json').exists())
  self.file('pc/udp_stop/exit.json',{'actual_exit':0});o.require_order(self.s,'pc-idle')
 def test_AB_or_C3_C4_without_prior_stages_is_not_started(self):
  for action in ['console','capture-idle','capture-fault','check-c1','pc-idle','fault','finish']:
   with self.subTest(action=action),self.assertRaises(o.PrerequisiteNotReady):o.require_order(self.s,action)
  self.assertFalse(list(self.p.glob('*.once')))
 def test_consumed_marker_precedes_missing_prerequisite(self):
  for action,marker in [('pc-idle','pc_idle.once'),('fault','fault.once'),('capture-fault','capture_fault.once'),('finish','finish.once')]:
   self.file(marker)
   with self.subTest(action=action),self.assertRaisesRegex(o.CampaignAbort,'consumed'):o.require_order(self.s,action)
 def test_existing_ABORT_never_softens(self):
  self.file('ABORT.json',{'reason':'original'});before=(self.p/'ABORT.json').read_bytes()
  with self.assertRaisesRegex(o.CampaignAbort,'ABORT'):o.require_order(self.s,'pc-idle')
  self.assertEqual((self.p/'ABORT.json').read_bytes(),before)
 def test_failed_or_malformed_STOP_receipt_is_fatal(self):
  self.ready();self.file('pc/udp_stop/exit.json',{'actual_exit':2})
  with self.assertRaisesRegex(o.CampaignAbort,'STOP failed'):o.require_order(self.s,'pc-idle')
  (self.p/'pc/udp_stop/exit.json').write_text('not JSON')
  with self.assertRaises(json.JSONDecodeError):o.require_order(self.s,'pc-idle')
 def test_pending_ACK_is_prerequisite_but_ended_process_is_fatal(self):
  self.file('preflight.json');self.file('console/live.json',{'initial_ack':False})
  with self.assertRaises(o.PrerequisiteNotReady):o.require_order(self.s,'capture-idle')
  self.file('console/ending.json')
  with self.assertRaises(o.CampaignAbort):o.require_order(self.s,'capture-idle')
 def test_P0_missing_vs_wrong_pin_identity(self):
  self.s.pins={'require_p0':True};self.file('pins.json',self.s.pins)
  with self.assertRaises(o.PrerequisiteNotReady):o.require_order(self.s,'preflight')
  self.file('p0_plan.json',{'pins_sha256':'bad'})
  with self.assertRaises(o.CampaignAbort):o.require_order(self.s,'preflight')
  self.file('p0_plan.json',{'pins_sha256':o.sha(self.p/'pins.json')});o.require_order(self.s,'preflight')
 def test_exhausted_live_budget_is_still_fatal_before_marker(self):
  self.file('pc/udp_stop/exit.json',{'actual_exit':0});self.file('capture/idle/budget.json',{'monotonic_s':time.monotonic()-50})
  with patch.object(o,'verify_local'),patch.object(self.s,'wait_admit'),self.assertRaisesRegex(o.CampaignAbort,'reserve'):o.pc_idle(self.s)
  self.assertFalse((self.p/'pc_idle.once').exists())
 def test_motion_telemetry_authority_and_runtime_policies_unchanged(self):
  before=ast.parse((E/'preimages/tools/m10_rf5_operator.py').read_text());after=ast.parse((R/'tools/m10_rf5_operator.py').read_text())
  def methods(tree):return {node.name+'.'+f.name:ast.dump(f) for node in tree.body if isinstance(node,ast.ClassDef) for f in node.body if isinstance(f,ast.FunctionDef)}
  a,b=methods(before),methods(after)
  for name in a:self.assertEqual(a[name],b[name],name)
  funcs=lambda tree:{node.name:ast.dump(node) for node in tree.body if isinstance(node,ast.FunctionDef)}
  a,b=funcs(before),funcs(after)
  for name in ['udp_stop','hand_ack','console','verify_local','copy_output','latch']:self.assertEqual(a[name],b[name],name)
if __name__=='__main__':
 result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Order))
 o.save(E/'order_tests.json',dict(scope='Pure missing-prerequisite vs fatal guard regression; no hardware',tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),hardware_execution=False,operator_sha256=o.sha(R/'tools/m10_rf5_operator.py')));sys.exit(not result.wasSuccessful())
