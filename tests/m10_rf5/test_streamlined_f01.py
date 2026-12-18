"""Bounded operator correction and post-transition proof; file/clock-only tests."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch
import ast,contextlib,copy,io,sys,tempfile,unittest
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import m10_independent_operator as m
import m10_rf5_operator as o
E=R/'docs/testing/evidence/M10_SYSTEM/f01_streamlined_20261218_01'
class Tests(unittest.TestCase):
 def make(self,p,values,clock=None):
  o.save(p/'pins.json',dict(mock_only=False));v=iter(values)
  def read():
   value=next(v,None)
   if value=='EOF':raise o.CampaignAbort('EOF is not authorization')
   return value
  def sleep(n):
   if clock is not None:clock[0]+=n
  r=m.Run(p,SimpleNamespace(mock=False,input_line=read,sleep=sleep));r.health=Mock(return_value=[]);return r
 def test_invalid_confirmation_can_be_corrected_without_command(self):
  with tempfile.TemporaryDirectory() as d,contextlib.redirect_stdout(io.StringIO()):
   p=Path(d);r=self.make(p,[None,'/confirm 1','wrong',''])
   r.ask('Enter AUTHORIZE MODE HAND','')
   self.assertEqual(len(o.rows(p/'input_rejections.jsonl')),2)
   self.assertEqual([x['actual'] for x in o.rows(p/'operator_inputs.jsonl')],[''])
   self.assertFalse((p/'console/requests').exists())
 def test_EOF_after_invalid_input_never_confirms(self):
  with tempfile.TemporaryDirectory() as d,contextlib.redirect_stdout(io.StringIO()):
   p=Path(d);r=self.make(p,[None,'wrong','EOF'])
   with self.assertRaisesRegex(o.CampaignAbort,'EOF'):r.ask('Enter AUTHORIZE MODE HAND','')
   self.assertFalse((p/'operator_inputs.jsonl').exists())
 def test_invalid_input_does_not_restart35s_deadline(self):
  with tempfile.TemporaryDirectory() as d,contextlib.redirect_stdout(io.StringIO()):
   p=Path(d);clock=[0.];r=self.make(p,[None]+['wrong']*40,clock)
   r.health.side_effect=lambda:clock.__setitem__(0,clock[0]+1)
   with patch.object(m.time,'monotonic',side_effect=lambda:clock[0]):
    with self.assertRaisesRegex(o.CampaignAbort,'35s'):r.ask('Enter AUTHORIZE MODE HAND','')
   self.assertGreater(len(o.rows(p/'input_rejections.jsonl')),1)
   self.assertFalse((p/'operator_inputs.jsonl').exists())
 def rows(self):
  out=[]
  for host,tick,fault,active in [(9.4,9400,0,1),*[(10.1+i*.3,10100+i*300,4,0) for i in range(25)]]:
   a={k:0 for k in (*o.OFF,*o.HARD)};a.update(tick=tick,starts=1,icr_starts=1,generation=1,icr_fault=fault,output_inhibited=1-active,stationary_ms=200)
   if active:a.update(authorized=1,stby=1)
   out.append(dict(monotonic_s=host,requested_monotonic_s=host,snapshot=a,diagnostics=dict(selected=4)))
  return out
 def proof_run(self,p,rows):
  r=self.make(p,[]);r.health=Mock(return_value=rows);r.s.live=lambda _:rows;r.segment='fault'
  r.wait=lambda fn,budget=12:fn();return r
 def test_old_settle_rejects_pre_boundary_ACTIVE_new_proof_passes(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);r=self.proof_run(p,self.rows());before=ast.parse((E/'before/tools/m10_independent_operator.py').read_text())
   node=next(n for n in ast.walk(before) if isinstance(n,ast.FunctionDef) and n.name=='settle');ns=dict(vars(m));exec(compile(ast.Module(body=[node],type_ignores=[]),'before_settle','exec'),ns)
   with patch.object(m.time,'monotonic',return_value=17.5):
    with self.assertRaisesRegex(o.CampaignAbort,'output-off'):ns['settle'](r,4,True,since=10.)
    result=r.settle(4,True,since=10.);self.assertEqual(result['samples'],25)
    self.assertEqual(result['last_tick']-result['first_tick'],7200)
 def test_post_boundary_wrong_state_counter_output_gap_still_abort(self):
  for kind in ['fault','mode','output','counter','gap']:
   with self.subTest(kind=kind),tempfile.TemporaryDirectory() as d:
    rows=self.rows()
    if kind=='fault':rows[-1]['snapshot']['icr_fault']=0
    if kind=='mode':rows[-1]['diagnostics']['selected']=1
    if kind=='output':rows[-1]['snapshot']['stby']=1
    if kind=='counter':rows[-1]['snapshot']['starts']=2
    if kind=='gap':rows[-1]['snapshot']['tick']+=1001
    r=self.proof_run(Path(d),rows)
    with patch.object(m.time,'monotonic',return_value=17.5):
     with self.assertRaises(o.CampaignAbort):r.settle(4,True,since=10.)
 def test_incomplete7s_is_pending_not_PASS(self):
  with tempfile.TemporaryDirectory() as d:
   r=self.proof_run(Path(d),self.rows()[:-2])
   with patch.object(m.time,'monotonic',return_value=17.5):self.assertIsNone(r.settle(4,True,since=10.))
 def test_boot_flood_quiet_raw_writer_separate(self):
  with tempfile.TemporaryDirectory() as d:
   r=self.make(Path(d),[]);out=io.StringIO()
   with contextlib.redirect_stdout(out):
    r.show_console_line('rst:0x1 POWERON_RESET\n');r.show_console_line('CONTROL_INPUT state=NEUTRAL\n');r.show_console_line('ABORT: unexpected reset\n')
   self.assertNotIn('POWERON_RESET',out.getvalue());self.assertNotIn('CONTROL_INPUT',out.getvalue());self.assertIn('ABORT',out.getvalue())
 def test_Home_profile_auto_readonly_spaces_and_AP_rejection(self):
  good=[SimpleNamespace(returncode=0,stdout='wlan0:wifi\n'),SimpleNamespace(returncode=0,stdout='FPT Telecom\n')]
  with patch.object(o.subprocess,'run',side_effect=good) as run:
   result=o.IO().home_profile();self.assertEqual(result['profile'],'FPT Telecom')
   self.assertEqual(run.call_count,2);self.assertFalse(any('up' in c.args[0] for c in run.call_args_list))
  for name in ['wheelchair-b-lite','--','']:
   with patch.object(o.subprocess,'run',side_effect=[good[0],SimpleNamespace(returncode=0,stdout=name)]):
    with self.assertRaises(o.CampaignAbort):o.IO().home_profile()
 def test_no_audio_bypasses_only_unused_assets_not_source_pins(self):
  p=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/f01_recovery_vmoff_20261218_07'
  pin=o.load(p/'pins.json');pin.update(requires_audio=False,independent_scope='f01')
  s=o.Session.__new__(o.Session);s.p=p;s.pins=pin;s.clear=lambda:None
  realsha=o.sha
  def sha(n):
   self.assertNotIn(str(n),[pin['whisper']['binary'],pin['whisper']['model']]);return realsha(n)
  # Old host hashes are historical, so isolate only the unchanged pin mechanism.
  pin['files']={};pin['scripts']={}
  with patch.object(o,'sha',side_effect=sha):o.verify_local(s)
  pin['files']={'missing_source.py':'0'*64}
  with self.assertRaisesRegex(o.CampaignAbort,'Pinned file mismatch'):o.verify_local(s)
  pin['files']={};pin['independent_scope']='other'
  with self.assertRaisesRegex(o.CampaignAbort,'Audio exclusion'):o.verify_local(s)
if __name__=='__main__':unittest.main()
