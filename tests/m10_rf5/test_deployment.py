"""Deployment commands/guards/readbacks mocked; firmware and hardware untouched."""
from pathlib import Path
import contextlib,hashlib,io,json,os,subprocess,sys,tempfile,unittest
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import m10_rf5_deploy as d
from prepare_m10_rf5_vmoff import prepare as prepare_verification
O=R/os.environ.get('RF5_DEPLOY_TEST_OUT','docs/testing/evidence/M10_RF5/deployment_preparation_20261217_03');O.mkdir(parents=True,exist_ok=False)
class Deployment(unittest.TestCase):
 def setup_case(self,name):
  p=O/name
  with contextlib.redirect_stdout(io.StringIO()):d.prepare(p,mock=True,verification=O/'mock_existing_verification')
  return p
 def invoke(self,p,action,role=None,answers='',case='normal',expect=0,extra=None):
  env={**os.environ,'M10_RF5_DEPLOY_MOCK_BACKEND':str(R/'tests/m10_rf5/deploy_mock.py'),'RF5_DEPLOY_MOCK_CASE':case,'PYTHONDONTWRITEBYTECODE':'1',**(extra or {})}
  command=[sys.executable,'-B',str(R/'tools/m10_rf5_deploy.py'),'--session',str(p),action,*([role] if role else [])]
  if action=='deploy':command=['bash',str(p/({'hand':'terminal_d1_hand.sh','bridge':'terminal_d2_bridge.sh','stm32':'terminal_d3_stm32.sh'}[role]))]
  elif action=='plan':command=['bash',str(p/'terminal_d0_hashes.sh')]
  elif action=='verification-preflight':command=['bash',str(p/'terminal_c0_from_deployment.sh')]
  if command[0]=='bash':subprocess.run(['bash','-n',command[1]],check=True)
  proc=subprocess.run(command,input=answers,text=True,cwd=R,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=30)
  log=p/f'test_{action}_{Path(role).name if role else "none"}_{len(list(p.glob("test_*.log")))}.log';log.write_text(proc.stdout)
  self.assertEqual(proc.returncode,expect,proc.stdout[-3000:]);return proc
 def deploy(self,p,role,**kw):
  answer=('STM32F407VET6 '+d.SN if role=='stm32' else role.upper()+' '+d.MAC[role])+' VM OFF\n'
  return self.invoke(p,'deploy',role,answer,**kw)
 def trace(self,p):return [json.loads(line) for f in p.glob('mock_*.jsonl') for line in f.read_text().splitlines()]
 def test_normal_all_boards_and_existing_C0_wrapper(self):
  p=self.setup_case('normal');self.invoke(p,'plan')
  for role in ('hand','bridge','stm32'):
   self.deploy(p,role);r=d.load(p/role/'result.json');self.assertEqual(r['status'],'FLASH_VERIFY_FULL_READBACK_IDENTITY_PASS')
  tr=self.trace(p);self.assertEqual(sum(x['op']=='ROM_connect_once' for x in tr),2);self.assertEqual(sum(x['op']=='write_flash_once' for x in tr),2);self.assertEqual(sum(x['op']=='final_app_reset' for x in tr),2)
  self.assertEqual(sum(x['op']=='CubeProgrammer' for x in tr),3)
  v=O/'mock_existing_verification'
  with contextlib.redirect_stdout(io.StringIO()):prepare_verification(v,d.M.parent/'candidate_manifest.json',mock_only=True)
  vp=d.load(v/'pins.json');backend=R/'tests/m10_rf5/deploy_verification_c0_mock.py';vp['mock_backend_sha256']=d.sha(backend);d.save(v/'pins.json',vp)
  self.invoke(p,'verification-preflight',str(v),'VM OFF\nDEPLOYED RF5\nMockHome\n',extra={'M10_RF5_MOCK_BACKEND':str(backend)})
  saved=d.load(v/'preflight.json');self.assertEqual(len(saved['readback_references']),7)
  self.assertTrue(all(str(p) in x['path'] for x in saved['readback_references']))
  for x in saved['readback_references']:self.assertTrue(Path(x['path']).is_relative_to(p/x['name'].split('/')[0]))
  self.assertFalse((p/'ABORT.json').exists())
 def test_bad_MAC_never_uploads_or_writes(self):
  p=self.setup_case('wrong_mac');self.deploy(p,'hand',case='wrong_mac',expect=1);ops=[x['op'] for x in self.trace(p)]
  self.assertNotIn('RAM_stub',ops);self.assertNotIn('write_flash_once',ops);self.assertNotIn('final_app_reset',ops);self.assertTrue((p/'ABORT.json').exists())
 def test_USB_failures_no_worker_or_ROM(self):
  for case in ('missing_usb','busy_usb'):
   p=self.setup_case(case);self.deploy(p,'hand',case=case,expect=1);self.assertFalse((p/'hand/worker.once').exists());self.assertNotIn('ROM_connect_once',[x['op'] for x in self.trace(p)])
 def test_write_or_read_failure_never_resets_or_retries(self):
  for case in ('write_failure','short_read','corrupt_read'):
   p=self.setup_case(case);self.deploy(p,'hand',case=case,expect=1);before=self.trace(p)
   self.assertNotIn('final_app_reset',[x['op'] for x in before]);self.assertEqual(sum(x['op']=='write_flash_once' for x in before),1)
   self.deploy(p,'hand',expect=1);self.assertEqual(before,self.trace(p));self.assertTrue((p/'ABORT.json').exists())
 def test_enforce_board_order_and_physical_confirmation(self):
  p=self.setup_case('order');self.deploy(p,'bridge',expect=1);self.assertFalse((p/'bridge/worker.once').exists())
  p=self.setup_case('physical');self.invoke(p,'deploy','hand',answers='HAND WRONG VM OFF\n',expect=1);self.assertNotIn('ROM_connect_once',[x['op'] for x in self.trace(p)])
 def test_target_checks_before_STM_write_and_bad_readback(self):
  for case in ('wrong_stlink','wrong_chip','stm_readback_mismatch'):
   p=self.setup_case(case)
   # Prior successful ESP records are copied from the completed mock campaign;
   # each referred readback is rehashed by the same wrapper before C0.
   import shutil
   for role in ('hand','bridge'):shutil.copyfile(O/'normal'/role/'result.json',p/role/'result.json')
   self.deploy(p,'stm32',case=case,expect=1);cmds=[x for x in self.trace(p) if x['op']=='CubeProgrammer']
   self.assertEqual(len(cmds),3 if case=='stm_readback_mismatch' else 1)
 def test_API_header_and_artifact_contract(self):
  self.assertIn('addr_filename',d.verify_api_arguments());self.assertEqual(len(d.inputs()['images']),3)
 def test_missing_file_and_tampered_helper_pin_abort_before_device(self):
  p=self.setup_case('tampered_pin');pin=d.load(p/'pins.json');pin['helper_sha256']='0'*64;d.save(p/'pins.json',pin);self.deploy(p,'hand',expect=1);self.assertFalse(list(p.glob('mock_*.jsonl')))
if __name__=='__main__':
 # Force normal case first because later negative fixtures reference its records.
 suite=unittest.TestSuite();suite.addTest(Deployment('test_normal_all_boards_and_existing_C0_wrapper'))
 for name in unittest.defaultTestLoader.getTestCaseNames(Deployment):
  if name!='test_normal_all_boards_and_existing_C0_wrapper':suite.addTest(Deployment(name))
 result=unittest.TextTestRunner(verbosity=2).run(suite)
 d.save(O/'scope.json',dict(scope='OFFLINE deployment and existing C0 wrapper tests with pinned fake hardware; no physical commands',tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),hardware_execution=False,helper_sha256=d.sha(R/'tools/m10_rf5_deploy.py')))
 sys.exit(not result.wasSuccessful())
