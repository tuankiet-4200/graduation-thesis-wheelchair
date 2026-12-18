"""Replay the exact fresh6788ms post-ACK proof and a labelled synthetic next sample.
No serial, SWD, network, UDP or firmware build. Original evidence never mutated.
"""
from pathlib import Path
from unittest.mock import patch
import ast,copy,json,sys,tempfile,unittest,contextlib,io
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import m10_rf5_operator as o
import m10_hand_timing_operator as h
E=R/'docs/testing/evidence/M10_TRIPLE_CLICK/settle_voice_20261218_01';P=h.ROOT/'triple'
class Tests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.p=Path(self.temp.name)
  for n in ['console','capture/idle']:(self.p/n).mkdir(parents=True,exist_ok=True)
  for n in ['console/hand_mode.jsonl','console/modes.jsonl','pins.json','state.json','capture/idle/snapshots.jsonl']:(self.p/n).write_bytes((P/n).read_bytes())
  self.ack=o.rows(P/'console/modes.jsonl')[-1]['monotonic_s'];self.boundary=self.ack-2;self.now=self.ack+7.029479
  self.s=o.Session(self.p,o.IO());self.clock=patch.object(o.time,'monotonic',side_effect=lambda:self.now);self.clock.start();self.refresh_console()
 def tearDown(self):self.clock.stop();self.temp.cleanup()
 def refresh_console(self):o.save(self.p/'console/live.json',dict(initial_ack=True,monotonic_s=self.now))
 def next_sample(self):
  row=copy.deepcopy(o.rows(self.p/'capture/idle/snapshots.jsonl')[-1]);row['snapshot']['tick']+=330;row['snapshot']['ack']+=1;row['diagnostics']['ack']=row['snapshot']['ack'];row['requested_monotonic_s']+=.33;row['monotonic_s']+=.33;row['synthetic_test_extension']=True
  o.append(self.p/'capture/idle/snapshots.jsonl',row)
 def test_exact_historical_function_aborts_at6788ms_despite_freshness(self):
  tree=ast.parse((E/'before/tools/m10_rf5_operator.py').read_text());node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='triple_gate_ready');namespace=dict(vars(o));exec(compile(ast.Module(body=[node],type_ignores=[]),'old_gate','exec'),namespace)
  self.assertLess(self.now-o.rows(self.p/'capture/idle/snapshots.jsonl')[-1]['monotonic_s'],1)
  with self.assertRaisesRegex(o.CampaignAbort,'post-ACK telemetry'):namespace['triple_gate_ready'](self.s,1,self.boundary)
 def test_pending_then_next_valid_sample_passes_full7000ms(self):
  with self.assertRaises(o.SettlingPending):o.triple_gate_ready(self.s,1,self.boundary)
  self.next_sample();self.now+=.4;self.refresh_console();_,row=o.triple_gate_ready(self.s,1,self.boundary)
  self.assertEqual(row['snapshot']['tick']-o.rows(self.p/'capture/idle/snapshots.jsonl')[-23]['snapshot']['tick'],7118)
 def test_wait_loop_collects_proof_without_retrying_command(self):
  calls=[]
  class FakeIO:
   def sleep(_,n):
    calls.append(n);self.now+=n;self.refresh_console()
    if len(calls)==5:self.next_sample()
  self.s.io=FakeIO()
  with contextlib.redirect_stdout(io.StringIO()):h.wait_toggle(self.s,1,self.boundary)
  self.assertGreaterEqual(len(calls),5);self.assertEqual(len(o.rows(self.p/'toggle_results.jsonl')),1)
  self.assertFalse((self.p/'console/requests').exists());self.assertFalse((self.p/'ABORT.json').exists())
 def test_same_deadline_expires_even_if_console_keeps_heartbeating(self):
  class FakeIO:
   def sleep(_,n):self.now+=n;self.refresh_console()
  self.s.io=FakeIO()
  # Isolate only the accumulating state; no telemetry repair/retry/extra command.
  with patch.object(o,'triple_gate_ready',side_effect=o.SettlingPending('accumulating')),patch.object(self.s,'live',return_value=[]),contextlib.redirect_stdout(io.StringIO()):
   with self.assertRaisesRegex(o.CampaignAbort,'within40s'):h.wait_toggle(self.s,1,self.boundary,budget=40)
  self.assertGreaterEqual(self.now-self.ack,47)
 def test_genuine_abnormalities_do_not_become_pending(self):
  original=o.rows(self.p/'capture/idle/snapshots.jsonl')
  for name in ['START','output','fault','gap','mode','stale','counter','ABORT','console_stale']:
   with self.subTest(name=name):
    rows=copy.deepcopy(original)
    if name=='START':rows[-1]['snapshot']['starts']+=1
    if name=='output':rows[-1]['snapshot']['stby']=1
    if name=='fault':rows[-1]['snapshot']['faults']=8
    if name=='gap':rows[-2]['snapshot']['tick']-=1001
    if name=='mode':rows[-1]['diagnostics']['selected']=4
    if name=='stale':self.now=self.ack+9
    if name=='counter':rows[-1]['snapshot']['uart_errors']+=1
    if name=='ABORT':o.save(self.p/'ABORT.json',{'reason':'retained'})
    self.refresh_console()
    if name=='console_stale':o.save(self.p/'console/live.json',dict(initial_ack=True,monotonic_s=self.now-2))
    (self.p/'capture/idle/snapshots.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
    with self.assertRaises(o.CampaignAbort) as caught:o.triple_gate_ready(self.s,1,self.boundary)
    self.assertNotIsInstance(caught.exception,o.SettlingPending)
    if name=='ABORT':(self.p/'ABORT.json').unlink()  # Test fixture only.
    self.now=self.ack+7.029479
 def test_wrong_ACK_correlation_still_fails_immediately(self):
  f=self.p/'console/hand_mode.jsonl';f.write_text(f.read_text().replace('RESULT gesture=1 attempt=1 outcome=1 known','RESULT gesture=2 attempt=1 outcome=1 known'))
  with self.assertRaisesRegex(o.CampaignAbort,'correlation'):o.triple_gate_ready(self.s,1,self.boundary)
 def test_motion_safety_and_firmware_sources_unchanged(self):
  before=ast.parse((E/'before/tools/m10_rf5_operator.py').read_text());after=ast.parse((R/'tools/m10_rf5_operator.py').read_text())
  funcs=lambda tree:{n.name:ast.dump(n) for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
  a,b=funcs(before),funcs(after)
  old_io=next(n for n in before.body if getattr(n,'name',None)=='IO');new_io=next(n for n in after.body if getattr(n,'name',None)=='IO')
  self.assertEqual([ast.dump(n) for n in old_io.body if getattr(n,'name',None)!='input_line'],[ast.dump(n) for n in new_io.body if getattr(n,'name',None)!='input_line'])
  for name in ['Session','hand_ack','capture','fault']:self.assertEqual(a[name],b[name],name)
  # The later RF-only preparation changed only the final display message.
  # Match both exact known messages and compare every preceding safety statement.
  old_finish=next(n for n in before.body if isinstance(n,ast.FunctionDef) and n.name=='finish')
  new_finish=next(n for n in after.body if isinstance(n,ast.FunctionDef) and n.name=='finish')
  expected_old=ast.parse("print('A/B closure records present. Return Home using C5, then review.')").body[0]
  expected_new=ast.parse("print('A/B closure records present. RF-only: Wi-Fi unchanged; offline review next.' if s.pins.get('rf_only') else 'A/B closure records present. Return Home using C5, then review.')").body[0]
  self.assertEqual(ast.dump(old_finish.body[-1]),ast.dump(expected_old))
  self.assertEqual(ast.dump(new_finish.body[-1]),ast.dump(expected_new))
  self.assertEqual([ast.dump(n) for n in old_finish.body[:-1]],[ast.dump(n) for n in new_finish.body[:-1]])
  old_udp=next(n for n in before.body if getattr(n,'name',None)=='udp_stop');new_udp=next(n for n in after.body if getattr(n,'name',None)=='udp_stop')
  self.assertEqual([ast.dump(n) for n in old_udp.body[:-1]],[ast.dump(n) for n in new_udp.body[:-1]])
  self.assertIn('CONNECTIVITY STOP CONFIRMED',ast.unparse(new_udp.body[-1]))
  import subprocess
  self.assertFalse(subprocess.check_output(['git','diff','HEAD','--','firmware'],cwd=R,text=True))
if __name__=='__main__':
 result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests));o.save(E/'focused_tests.json',dict(tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),hardware_execution=False,synthetic_next_sample_used=True));sys.exit(not result.wasSuccessful())
