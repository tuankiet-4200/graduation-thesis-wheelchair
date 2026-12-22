"""Recovery regression uses original actual evidence READ ONLY and fake physical IO."""
from pathlib import Path
import contextlib,hashlib,io,json,os,shutil,subprocess,sys,unittest
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import m10_rf5_readback_recovery as rb
from prepare_m10_rf5_vmoff import prepare as prepare_vm
O=R/os.environ.get('RF5_RECOVERY_TEST_OUT','docs/testing/evidence/M10_RF5/bridge_readback_recovery_20261217_01/mock_01');O.mkdir(parents=True,exist_ok=False)
class Recovery(unittest.TestCase):
 def prepare(self,name):
  p=O/name
  with contextlib.redirect_stdout(io.StringIO()):rb.prepare(p,mock=True,verification=O/'verification_mock')
  return p
 def run_step(self,p,action,case='normal',expected=0,answers=None,extra=None):
  scripts={'readback':'terminal_r1_readback.sh','start-bridge':'terminal_r2_start_bridge.sh','stm32':'terminal_r3_stm32.sh','c0':'terminal_c0_recovered_identity.sh','plan':'terminal_r0_plan.sh'}
  env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','M10_RF5_RECOVERY_MOCK_BACKEND':str(R/'tests/m10_rf5/recovery_mock.py'),'RF5_RECOVERY_MOCK_CASE':case,**(extra or {})}
  if answers is None:answers={'readback':'BRIDGE READ ONLY NO WRITES VM OFF\nNO INTERVENING FLASH WRITES\n','start-bridge':'START VERIFIED BRIDGE VM OFF\n','stm32':'STM32F407VET6 '+rb.dep.SN+' VM OFF\n','plan':''}[action]
  f=p/f'{action}_{len(list(p.glob("test_*.log")))}.log'
  subprocess.run(['bash','-n',str(p/scripts[action])],check=True)
  q=subprocess.run(['bash',str(p/scripts[action])],input=answers,cwd=R,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=30);f.write_text(q.stdout)
  self.assertEqual(q.returncode,expected,q.stdout[-2000:]);return q
 def trace(self,p):return [json.loads(x) for f in p.glob('mock_*.jsonl') for x in f.read_text().splitlines()]
 def test_normal_full_chain_with_actual_source_and_retained_Hand(self):
  p=self.prepare('normal');self.run_step(p,'plan');self.run_step(p,'readback');r=rb.load(p/'bridge/result.json')
  self.assertEqual(r['status'],'COMPLETE_IDENTITY_PASS_PRIOR_WRITE_CACHED_AND_LIVE');self.assertFalse(r['write_performed']);self.assertFalse(r['reset_performed']);self.assertFalse(r['stub_uploaded'])
  trace=self.trace(p);reads=[x for x in trace if x['op']=='read_flash'];self.assertEqual(len(reads),387);self.assertEqual(sum(x['length'] for x in reads),395936);self.assertEqual(reads[0]['address'],0x76000);self.assertEqual(reads[-1]['length'],672)
  self.assertNotIn('application_reset',[x['op'] for x in trace]);self.run_step(p,'start-bridge');self.run_step(p,'stm32')
  self.assertEqual(sum(x['op']=='application_reset' for x in self.trace(p)),1);self.assertEqual(sum(x['op']=='CubeProgrammer' for x in self.trace(p)),3)
  vm=O/'verification_mock'
  with contextlib.redirect_stdout(io.StringIO()):prepare_vm(vm,rb.dep.M.parent/'candidate_manifest.json',mock_only=True)
  vp=rb.load(vm/'pins.json');backend=R/'tests/m10_rf5/deploy_verification_c0_mock.py';vp['mock_backend_sha256']=rb.sha(backend);rb.save(vm/'pins.json',vp)
  self.run_step(p,'c0',answers='VM OFF\nDEPLOYED RF5\nMockHome\n',extra={'M10_RF5_MOCK_BACKEND':str(backend)})
  refs=rb.load(vm/'preflight.json')['readback_references'];self.assertEqual(len(refs),7)
  for x in refs:
   role=x['name'].split('/')[0];self.assertTrue(Path(x['path']).is_relative_to(rb.SOURCE/'hand' if role=='hand' else p/role))
  self.assertFalse((p/'ABORT.json').exists());self.assertEqual(rb.load(rb.SOURCE/'bridge/result.json')['status'],'FAIL/INCOMPLETE')
 def test_wrong_MAC_no_flash_read(self):
  p=self.prepare('wrong_mac');self.run_step(p,'readback',case='wrong_mac',expected=1);self.assertNotIn('read_flash',[x['op'] for x in self.trace(p)])
 def test_missing_busy_USB_before_connect(self):
  for case in ('missing_usb','busy_usb'):
   p=self.prepare(case);self.run_step(p,'readback',case=case,expected=1);self.assertNotIn('existing_stub_connect',[x['op'] for x in self.trace(p)])
 def test_no_stub_never_resets_or_uploads(self):
  p=self.prepare('no_stub');self.run_step(p,'readback',case='no_stub',expected=1);trace=self.trace(p);self.assertEqual(sum(x['op']=='existing_stub_connect' for x in trace),1);self.assertNotIn('application_reset',[x['op'] for x in trace])
 def test_transfer_fail_short_corrupt_stop_without_retry(self):
  for case in ('short_read','wrong_bytes','transfer_error'):
   p=self.prepare(case);self.run_step(p,'readback',case=case,expected=1);trace=self.trace(p);self.assertEqual(sum(x['op']=='read_flash' for x in trace),1)
   self.run_step(p,'readback',expected=1);self.assertEqual(trace,self.trace(p));self.run_step(p,'stm32',expected=1);self.assertNotIn('CubeProgrammer',[x['op'] for x in self.trace(p)])
 def test_STM32_and_start_gated_on_full_Bridge_identity(self):
  for action in ('stm32','start-bridge'):
   p=self.prepare('premature_'+action);self.run_step(p,action,expected=1);self.assertEqual(self.trace(p),[])
 def test_no_intervening_write_attestation_missing(self):
  p=self.prepare('no_attestation');self.run_step(p,'readback',answers='BRIDGE READ ONLY NO WRITES VM OFF\nNO\n',expected=1);self.assertNotIn('existing_stub_connect',[x['op'] for x in self.trace(p)])
 def test_helper_pin_tamper(self):
  p=self.prepare('tamper');v=rb.load(p/'pins.json');v['helper_sha256']='0'*64;rb.save(p/'pins.json',v);self.run_step(p,'readback',expected=1);self.assertFalse(list(p.glob('mock_*.jsonl')))
 def test_actual_inventory_verified_and_original_status_preserved(self):
  plan=rb.audit_source(rb.SOURCE,rb.load(rb.INVENTORY));self.assertEqual(len(plan['cache']),110);self.assertEqual(rb.load(rb.SOURCE/'ABORT.json')['actor'],'bridge');self.assertFalse((rb.SOURCE/'stm32.once').exists())
if __name__=='__main__':
 result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Recovery))
 rb.save(O/'scope.json',dict(scope='OFFLINE ONLY: actual retained evidence audit +exact shell recovery/start/STM32/C0 mocked, no hardware',tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),helper_sha256=rb.sha(R/'tools/m10_rf5_readback_recovery.py'),original_evidence_modified=False,hardware_execution=False));sys.exit(not result.wasSuccessful())
