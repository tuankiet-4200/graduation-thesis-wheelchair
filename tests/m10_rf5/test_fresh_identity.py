"""New fresh-ROM workflow, actual installed read API, fake hardware only."""
from pathlib import Path
from unittest.mock import patch
import contextlib,hashlib,io,json,os,struct,subprocess,sys,unittest
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import m10_rf5_fresh_identity as f
from prepare_m10_rf5_vmoff import prepare as prepare_vm
O=R/os.getenv('RF5_FRESH_TEST_OUT','docs/testing/evidence/M10_RF5/bridge_fresh_rom_20261217_01/mock_01');O.mkdir(parents=True,exist_ok=False)
class Fresh(unittest.TestCase):
 def prepare(self,name):
  p=O/name
  with contextlib.redirect_stdout(io.StringIO()):f.prepare(p,mock=True,verification=O/'mock_VMoff')
  return p
 def step(self,p,action,case='normal',expected=0,answers=None,extra=None):
  env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','M10_RF5_FRESH_MOCK_BACKEND':str(R/'tests/m10_rf5/fresh_identity_mock.py'),'RF5_FRESH_MOCK_CASE':case,**(extra or {})}
  name={'read':'terminal_f1_bridge_readonly.sh','stm32':'terminal_f2_stm32.sh','c0':'terminal_c0_fresh_identity.sh','plan':'terminal_f0_plan.sh'}[action]
  if answers is None:answers={'read':'BRIDGE FRESH ROM READ ONLY VM OFF\n','stm32':'STM32F407VET6 '+f.dep.SN+' VM OFF\n','plan':''}[action]
  subprocess.run(['bash','-n',p/name],check=True)
  q=subprocess.run(['bash',str(p/name)],input=answers,cwd=R,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=30)
  (p/f'test_{action}_{len(list(p.glob("test_*.log")))}.log').write_text(q.stdout);self.assertEqual(q.returncode,expected,q.stdout[-2500:]);return q
 def trace(self,p):return [json.loads(x) for file in p.glob('mock_*.jsonl') for x in file.read_text().splitlines()]
 def test_normal_three_full_reads_then_only_one_reset_then_STM32_and_C0(self):
  p=self.prepare('normal');self.step(p,'plan');self.step(p,'read');r=f.identity(p)
  self.assertEqual(r['reused_bytes'],0);self.assertFalse(r['write_performed']);self.assertFalse(r['erase_performed'])
  tr=self.trace(p);reads=[x for x in tr if x['op']=='READ_FLASH_WHOLE_IMAGE'];self.assertEqual([(x['offset'],x['bytes']) for x in reads],[('0x1000',25984),('0x8000',3072),('0x10000',813728)])
  self.assertEqual(sum(x['op']=='FRESH_ROM_CONNECT' for x in tr),1);self.assertEqual(sum(x['op']=='STANDARD_RAM_STUB' for x in tr),1);self.assertEqual(sum(x['op']=='FINAL_APP_RESET' for x in tr),1)
  self.assertGreater([x['op'] for x in tr].index('FINAL_APP_RESET'),max(i for i,x in enumerate(tr) if x['op']=='READ_FLASH_WHOLE_IMAGE'))
  self.step(p,'stm32');self.assertEqual(sum(x['op']=='STM32_CLI' for x in self.trace(p)),3)
  vm=O/'mock_VMoff'
  with contextlib.redirect_stdout(io.StringIO()):prepare_vm(vm,f.dep.M.parent/'candidate_manifest.json',mock_only=True)
  pin=f.load(vm/'pins.json');backend=R/'tests/m10_rf5/deploy_verification_c0_mock.py';pin['mock_backend_sha256']=f.sha(backend);f.save(vm/'pins.json',pin)
  self.step(p,'c0',answers='VM OFF\nDEPLOYED RF5\nMockHome\n',extra={'M10_RF5_MOCK_BACKEND':str(backend)})
  for v in f.load(vm/'preflight.json')['readback_references']:
   role=v['name'].split('/')[0];self.assertTrue(Path(v['path']).is_relative_to(f.OLD/'hand' if role=='hand' else p/role))
  self.assertFalse((p/'ABORT.json').exists())
 def test_wrong_mac_no_stub_or_read(self):
  p=self.prepare('wrong_mac');self.step(p,'read','wrong_mac',1);ops=[x['op'] for x in self.trace(p)];self.assertNotIn('STANDARD_RAM_STUB',ops);self.assertNotIn('READ_FLASH_WHOLE_IMAGE',ops)
 def test_missing_busy_USB_no_device_connection(self):
  for case in ('missing_usb','busy_usb'):
   p=self.prepare(case);self.step(p,'read',case,1);self.assertNotIn('FRESH_ROM_CONNECT',[x['op'] for x in self.trace(p)])
 def test_new_connect_failure_stops_without_retry(self):
  p=self.prepare('connect_failed');self.step(p,'read','connect_failed',1);tr=self.trace(p);self.assertEqual(sum(x['op']=='FRESH_ROM_CONNECT' for x in tr),1);self.step(p,'read',expected=1);self.assertEqual(tr,self.trace(p))
 def test_read_failure_short_or_mismatch_no_app_reset_no_STM32(self):
  for case in ('transfer_error','short_read','byte_mismatch'):
   p=self.prepare(case);self.step(p,'read',case,1);tr=self.trace(p);self.assertNotIn('FINAL_APP_RESET',[x['op'] for x in tr]);self.assertEqual(sum(x['op']=='READ_FLASH_WHOLE_IMAGE' for x in tr),1)
   self.step(p,'read',expected=1);self.assertEqual(tr,self.trace(p));self.step(p,'stm32',expected=1);self.assertNotIn('STM32_CLI',[x['op'] for x in self.trace(p)])
 def test_reset_failure_preserves_identity_but_blocks_STM32(self):
  p=self.prepare('reset_failed');self.step(p,'read','reset_failed',1);r=f.load(p/'bridge/result.json');self.assertEqual(r['identity_status'],'ALL_THREE_IMAGES_BYTE_AND_SHA256_PASS');self.assertEqual(r['status'],'FAIL/INCOMPLETE');self.step(p,'stm32',expected=1)
 def test_STM32_before_identity_no_hardware(self):
  p=self.prepare('premature_STM');self.step(p,'stm32',expected=1);self.assertEqual(self.trace(p),[])
 def test_wrong_physical_attestation_before_device(self):
  p=self.prepare('wrong_confirm');self.step(p,'read',expected=1,answers='NO\n');self.assertNotIn('FRESH_ROM_CONNECT',[x['op'] for x in self.trace(p)])
 def test_history_and_helper_tamper_fail_closed(self):
  p=self.prepare('helper_tamper');pin=f.load(p/'pins.json');pin['helper_sha256']='0'*64;f.save(p/'pins.json',pin);self.step(p,'read',expected=1);self.assertEqual(self.trace(p),[])
  original=f.load(f.INVENTORY);bad={k:dict(v) for k,v in original.items()};bad[next(iter(bad))]['sha256']='0'*64
  with patch.object(f,'load',side_effect=lambda path:bad if Path(path)==f.INVENTORY else json.loads(Path(path).read_text())):
   with self.assertRaises(RuntimeError):f.preserved()
 def test_actual_supported_command_reads_whole_output_no_device(self):
  raw=b'full image fixture\x00'*200;path=O/'installed_read_command.bin'
  class Device:
   def read_flash(self,address,size,progress=None):
    self_outer.assertEqual((address,size),(0x1000,len(raw)));return raw
  self_outer=self
  with contextlib.redirect_stdout(io.StringIO()):f.Hardware().read_image(Device(),dict(offset='0x1000',bytes=len(raw)),path)
  self.assertEqual(path.read_bytes(),raw);self.assertEqual(f.read_api_contract(),['address','filename','no_progress','size'])
 def test_installed_loader_retains_digest_check(self):
  _,_,loader,_=f.dep.modules();raw=bytes(range(256))*20;frames=[raw[:4096],raw[4096:],hashlib.md5(raw).digest()]
  class Protocol:
   IS_STUB=True;ESP_READ_FLASH=loader.ESPLoader.ESP_READ_FLASH;FLASH_SECTOR_SIZE=4096
   def __init__(self,wrong=False):self.frames=iter(frames[:-1]+[b'\x00'*16] if wrong else frames);self.command=None;self.acks=[]
   def check_command(self,desc,op,params):self.command=struct.unpack('<IIII',params)
   def read(self):return next(self.frames)
   def write(self,v):self.acks.append(struct.unpack('<I',v)[0])
  p=Protocol();self.assertEqual(loader.ESPLoader.read_flash(p,0x10000,len(raw)),raw);self.assertEqual(p.command,(0x10000,len(raw),4096,64));self.assertEqual(p.acks,[4096,len(raw)])
  with self.assertRaises(Exception):loader.ESPLoader.read_flash(Protocol(True),0x10000,len(raw))
if __name__=='__main__':
 result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Fresh));f.save(O/'scope.json',dict(scope='OFFLINE ONLY: exact fresh-session shell wrappers and installed esptool command/protocol API, fake hardware',tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),helper_sha256=f.sha(R/'tools/m10_rf5_fresh_identity.py'),hardware_execution=False,Bridge_write_erase_performed=False));sys.exit(not result.wasSuccessful())
