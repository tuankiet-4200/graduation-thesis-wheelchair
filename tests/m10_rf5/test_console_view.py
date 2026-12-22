"""Display-only changes, raw/parser equivalence and read-only inspection."""
from pathlib import Path
import ast,contextlib,copy,hashlib,io,json,subprocess,sys,time,unittest
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import m10_rf5_console_view as v
E=R/'docs/testing/evidence/M10_RF5/console_view_20261217_05';O=E/'tests_01';O.mkdir(exist_ok=False)
class View(unittest.TestCase):
 def test_telemetry_suppressed_but_readiness_transitions_visible(self):
  out=[];view=v.ConsoleView(0,out.append)
  for i in range(1000):
   for line in [f'I ({i}) mpu6050: ax=0 samples={i}',f'I ({i}) gesture: CONTROL_INPUT state=NEUTRAL reason=CALIBRATING cal=0 need_neutral=1']:
    view.received('hand',(line+'\n').encode(),i/1000);view.line('hand',line,i/1000)
  view.line('hand','I (2000) gesture: CONTROL_INPUT state=NEUTRAL reason=OK cal=1 need_neutral=0',2)
  self.assertEqual(len(out),2);self.assertIn('HAND READY',out[-1]);self.assertGreater(view.rx['hand'],10000)
 def test_important_events_immediate_and_periodic_summary_bounded(self):
  out=[];view=v.ConsoleView(0,out.append)
  lines=['I (1) hand_mode: REQUEST gesture=1 attempt=1','I (2) hand_mode: RESULT gesture=1 outcome=1','I (3) voice: MODE_RESULT request=1 outcome=10 selected=4','I (4) voice: STOP confirmed','E (5) mpu6050: I2C error','E (6) b_lite_bridge: FIRST_FAULT reason=1','I (7) gesture: calibration complete','W (8) bridge: recovery complete']
  for line in lines:view.line('bridge',line,0)
  self.assertEqual(len(out),len(lines))
  view.summary(4);self.assertEqual(len(out),len(lines));view.summary(5);view.summary(6);view.summary(10);self.assertEqual(sum('B STATUS' in x for x in out),2)
 def test_READY_after_actual_ACK_and_heartbeat_display_tick_only(self):
  out=[];view=v.ConsoleView(0,out.append);view.request(4);self.assertFalse(any('ACK CONFIRMED' in x for x in out))
  ack=dict(outcome=10,selected=4);original=copy.deepcopy(ack);view.actual(ack,initial=True)
  self.assertFalse(any('ACK CONFIRMED' in x for x in out));view.summary(5.1);self.assertEqual(sum('READY / VOICE ACK CONFIRMED' in x for x in out),1)
  view.summary(10);self.assertEqual(sum('READY / VOICE ACK CONFIRMED' in x for x in out),1);self.assertEqual(ack,original)
 def test_status_is_read_only_running_partial_tail_and_ABORT(self):
  p=O/'status';(p/'console').mkdir(parents=True);now=time.monotonic()
  files={'console/live.json':dict(monotonic_s=now,initial_ack=True),'console/modes.jsonl':dict(utc='test',monotonic_s=now,outcome=10,selected=4,state=0),'console/rx.jsonl':dict(utc='test',monotonic_s=now,role='hand',hex=b'I (1) gesture: CONTROL_INPUT state=NEUTRAL reason=OK cal=1 need_neutral=0\n'.hex())}
  for n,value in files.items():(p/n).write_text(json.dumps(value)+('\n' if n.endswith('.jsonl') else ''))
  with (p/'console/rx.jsonl').open('a') as f:f.write('{partial')
  (p/'console/hand.bin').write_bytes(b'RAW UNCHANGED')
  def hashes():return {str(x.relative_to(p)):hashlib.sha256(x.read_bytes()).hexdigest() for x in p.rglob('*') if x.is_file()}
  before=hashes();q=subprocess.run([sys.executable,'-B',str(R/'tools/m10_rf5_console_view.py'),'--session',str(p)],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);self.assertEqual(q.returncode,0);self.assertIn('RUNNING',q.stdout);self.assertIn('NEUTRAL',q.stdout);self.assertEqual(before,hashes())
  (p/'ABORT.json').write_text(json.dumps(dict(reason='KeyboardInterrupt')));before=hashes()
  with contextlib.redirect_stdout(io.StringIO()) as capture:v.status(p)
  self.assertIn('do not retry',capture.getvalue());self.assertEqual(before,hashes())
 def test_console_raw_parser_deadlines_heartbeat_AST_unchanged(self):
  old=ast.parse((E/'preimages/tools/m10_rf5_operator.py').read_text());new=ast.parse((R/'tools/m10_rf5_operator.py').read_text())
  class StripDisplay(ast.NodeTransformer):
   def visit_ImportFrom(self,n):return None if n.module=='m10_rf5_console_view' else n
   def visit_Assign(self,n):return None if any(isinstance(t,ast.Name) and t.id=='view' for t in n.targets) else self.generic_visit(n)
   def visit_Expr(self,n):
    if isinstance(n.value,ast.Call):
     f=n.value.func
     if isinstance(f,ast.Name) and f.id=='print':return None
     if isinstance(f,ast.Attribute) and isinstance(f.value,ast.Name) and f.value.id=='view':return None
    return self.generic_visit(n)
  a=next(n for n in old.body if isinstance(n,ast.FunctionDef) and n.name=='console');b=next(n for n in new.body if isinstance(n,ast.FunctionDef) and n.name=='console')
  self.assertEqual(ast.dump(StripDisplay().visit(a)),ast.dump(StripDisplay().visit(b)))
  before={n.name:ast.dump(n) for n in old.body if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name!='console'}
  after={n.name:ast.dump(n) for n in new.body if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name!='console'}
  self.assertEqual(before,after)
if __name__=='__main__':
 result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(View))
 (E/'view_tests.json').write_text(json.dumps(dict(tests=result.testsRun,errors=len(result.errors),failures=len(result.failures),hardware_execution=False,operator_sha256=hashlib.sha256((R/'tools/m10_rf5_operator.py').read_bytes()).hexdigest(),view_sha256=hashlib.sha256((R/'tools/m10_rf5_console_view.py').read_bytes()).hexdigest()),indent=2)+'\n');sys.exit(not result.wasSuccessful())
