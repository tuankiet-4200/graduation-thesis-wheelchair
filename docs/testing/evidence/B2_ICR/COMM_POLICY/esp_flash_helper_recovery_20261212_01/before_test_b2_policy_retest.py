"""Host-only operator tooling tests. No serial/ST-LINK commands executed."""
from pathlib import Path
import contextlib,io,json,sys,tempfile,unittest
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'tools'))
import b2_policy_retest as p
import b2_hardware as hw
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.v=p.load()
  cls.image=next(x for x in cls.v['profiles']['vmoff']['artifacts'] if x['path'].endswith('.bin'))
 def snap(self,**kw):
  a=dict(version=0xB2000003,profile=1,tick=1000,start_ms=900,authorized=0,drive_permit=0,pi_enabled_mask=0,icr_fault=0,faults=0,command=0,motion_state=0,stby=0,ccr1=0,ccr2=0,output_inhibited=1,icr_state=1,starts=0,intent=0,comm_soft=0,monitor_state=0)
  return {**a,**kw}
 def ev(self,t,**kw):return dict(snapshot=self.snap(**kw),host_elapsed_s=t,host_utc='HOST FIXTURE',sample_delay_bound_s=.05)
 def test_local_hashes_no_device(self):
  with patch.object(p.subprocess,'run',side_effect=AssertionError('No process')):self.assertTrue(p.load())
 def test_reset_guard(self):
  a=self.snap(authorized=1,drive_permit=1,pi_enabled_mask=3,command=1,motion_state=2)
  self.assertTrue(p.eligible_reset(a))
  for edit in [dict(tick=1100),dict(stby=1),dict(ccr1=1),dict(profile=2),dict(icr_fault=2),dict(drive_permit=0),dict(command=4)]:self.assertFalse(p.eligible_reset({**a,**edit}))
 def test_schema_mismatch_rejected(self):
  with tempfile.TemporaryDirectory() as tmp:
   v=json.loads(json.dumps(self.v));v['profiles']['vmoff']['snapshot']['words']=87
   path=Path(tmp)/'bad.json';path.write_text(json.dumps(v))
   with self.assertRaises(AssertionError):p.load(path)
 def test_old_running_or_stale_sample_cannot_reset(self):
  with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
   out=Path(tmp);ops=[];h=p.Operator('stm32-reset',self.image)
   h(self.ev(0,authorized=1,drive_permit=1,pi_enabled_mask=3,command=1,motion_state=2),out,ops.append)
   self.assertFalse(ops)
   h=p.Operator('stm32-reset',self.image)
   for e in [self.ev(0),self.ev(5),self.ev(7)]:h(e,out,ops.append)
   stale=self.ev(7.2,authorized=1,drive_permit=1,pi_enabled_mask=3,command=1,motion_state=2,starts=1)
   stale['sample_delay_bound_s']=.5;h(stale,out,ops.append);self.assertFalse(ops)
 def test_stm_reset_once_only_explicit_case(self):
  with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
   out=Path(tmp);ops=[]
   def run(args):
    ops.append(args)
    if args[0]=='-u':Path(args[3]).write_bytes((R/self.image['path']).read_bytes())
   h=p.Operator('stm32-reset',self.image)
   for e in [self.ev(0),self.ev(2),self.ev(5),self.ev(7),self.ev(7.2,authorized=1,drive_permit=1,pi_enabled_mask=3,command=1,motion_state=2,starts=1),self.ev(8)]:h(e,out,run)
   self.assertEqual(sum(a==['-rst'] for a in ops),1);self.assertTrue((out/'pre_reset.json').exists())
 def test_no_fixture_no_manual_action(self):
  with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
   h=p.Operator('loss',self.image,False);out=Path(tmp)
   h(self.ev(0),out,None);h(self.ev(5),out,None)
   with self.assertRaises(RuntimeError):h(self.ev(9,authorized=1,drive_permit=1,monitor_state=2),out,None)
   self.assertFalse(h.action)
 def test_no_reset_for_other_cases(self):
  with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
   out=Path(tmp);ops=[];h=p.Operator('right',self.image)
   for e in [self.ev(0),self.ev(5),self.ev(7),self.ev(8,authorized=1,drive_permit=1,pi_enabled_mask=3,command=4,motion_state=5)]:h(e,out,ops.append)
   self.assertFalse(ops)
 def test_new_hard_fault_stops(self):
  with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
   h=p.Operator('baseline',self.image);h(self.ev(0),Path(tmp),None)
   with self.assertRaises(RuntimeError):h(self.ev(3,icr_fault=2),Path(tmp),None)
 def test_ready_no_K0_soft_no_abort(self):
  with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
   h=p.Operator('baseline',self.image);out=Path(tmp)
   h(self.ev(0),out,None);h(self.ev(10,comm_soft=1),out,None)
   self.assertIn('no K0',h.events[-1]['text']);self.assertEqual(len([e for e in h.events if e['cue']=='recovery']),1)
if __name__=='__main__':unittest.main(verbosity=2)
