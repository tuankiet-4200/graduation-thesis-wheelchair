"""Actual sysfs serial defect +unique VID/PID/serial guards +STM32/C0 mocks only."""
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import ast,contextlib,io,json,os,subprocess,sys,unittest
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import m10_rf5_stm32_resume as s
from prepare_m10_rf5_vmoff import prepare as prepare_vm
d=s.d;O=R/os.getenv('RF5_STLINK_TEST_OUT','docs/testing/evidence/M10_RF5/stlink_serial_resume_20261217_01/mock_01');O.mkdir(parents=True,exist_ok=False)
RAW=b'7\xc3\xbfq\x06NW46C\xc3\xa7\x14C'
class Serial(unittest.TestCase):
 def usb(self,name,records):
  root=O/name;root.mkdir();sysfs=root/'sysfs';sysfs.mkdir();usb=root/'usb';usb.mkdir()
  for i,(raw,vid,pid) in enumerate(records):
   probe=sysfs/f'1-{i+1}';probe.mkdir()
   for file,value in [('serial',raw),('idVendor',vid.encode()),('idProduct',pid.encode()),('busnum',b'1'),('devnum',str(i+1).encode())]:(probe/file).write_bytes(value)
   (usb/'001').mkdir(exist_ok=True);(usb/'001'/f'{i+1:03}').touch()
  return sysfs,usb
 def test_observed_raw_and_canonical_representation(self):
  self.assertEqual(RAW.hex().upper(),'37C3BF71064E57343643C3A71443')
  for raw in [RAW,RAW+b'\n',d.SN.encode(),d.SN.lower().encode()+b'\n']:self.assertEqual(d.normalize_stlink_serial(raw),d.SN)
 def test_malformed_representation_rejected(self):
  for raw in [b'',b'\xff',b'0'*23,b'0'*25,b'Z'*24,b' '+d.SN.encode(),d.SN.encode()+b'\r\n',RAW+b'\n\n','\u20ac'.encode()*12]:
   with self.subTest(raw=repr(raw)),self.assertRaises(ValueError):d.normalize_stlink_serial(raw)
 def test_raw_device_enumeration_and_preflight(self):
  sf,usb=self.usb('raw_sysfs',[(RAW+b'\n','0483','3748')]);probe,dev=d.find_stlink(sf,usb)
  with patch.object(d,'find_stlink',return_value=(probe,dev)),patch.object(d.subprocess,'run',return_value=SimpleNamespace(returncode=1)) as process:
   result=d.Hardware().preflight('stm32')
  self.assertEqual(result['STLink_SN'],d.SN);self.assertEqual((result['VID'],result['PID']),('0483','3748'));self.assertEqual(result['serial_raw_hex'],(RAW+b'\n').hex().upper())
  self.assertEqual(process.call_args.args[0],['fuser','-s',str(dev)])
 def test_wrong_serial_and_no_device(self):
  for name,records in [('wrong',[(b'0'*24,'0483','3748')]),('none',[]),('malformed',[(b'\xff','0483','3748')])]:
   sf,usb=self.usb(name,records)
   with self.assertRaisesRegex(RuntimeError,'not uniquely present'):d.find_stlink(sf,usb)
 def test_duplicate_devices_across_serial_encodings(self):
  sf,usb=self.usb('duplicates',[(RAW,'0483','3748'),(d.SN.encode(),'0483','3748')])
  with self.assertRaisesRegex(RuntimeError,'not uniquely present'):d.find_stlink(sf,usb)
 def test_wrong_VID_or_PID_never_accepted(self):
  for name,vid,pid in [('vid','1234','3748'),('pid','0483','374b')]:
   sf,usb=self.usb(name,[(RAW,vid,pid)])
   with self.assertRaisesRegex(RuntimeError,'VID/PID'):d.find_stlink(sf,usb)
 def test_busy_device_and_permissions_still_fail(self):
  sf,usb=self.usb('busy',[(RAW,'0483','3748')]);probe,dev=d.find_stlink(sf,usb)
  with patch.object(d,'find_stlink',return_value=(probe,dev)):
   with patch.object(d.os,'access',return_value=False),self.assertRaisesRegex(RuntimeError,'permission'):d.Hardware().preflight('stm32')
   with patch.object(d.subprocess,'run',return_value=SimpleNamespace(returncode=0)),self.assertRaisesRegex(RuntimeError,'Busy'):d.Hardware().preflight('stm32')
 def test_programming_and_other_hardware_paths_unchanged(self):
  before=ast.parse((s.E/'m10_rf5_deploy_before_serial_fix.py').read_text());after=ast.parse((R/'tools/m10_rf5_deploy.py').read_text())
  def funcs(tree):
   out={}
   for node in tree.body:
    if isinstance(node,ast.FunctionDef):out[node.name]=ast.dump(node)
    elif isinstance(node,ast.ClassDef):
     for f in node.body:
      if isinstance(f,ast.FunctionDef):out[node.name+'.'+f.name]=ast.dump(f)
   return out
  a,b=funcs(before),funcs(after)
  self.assertEqual([name for name in a if a[name]!=b[name]],['Hardware.preflight'])
  self.assertEqual(set(b)-set(a),{'normalize_stlink_serial','find_stlink'})
class Continuation(unittest.TestCase):
 def prepare(self,name):
  p=O/name
  with contextlib.redirect_stdout(io.StringIO()):s.prepare(p,mock=True,verification=O/'mock_VMoff')
  return p
 def step(self,p,action,expected=0,case='normal',answers=None,extra=None):
  name={'plan':'terminal_s0_plan.sh','deploy':'terminal_s1_stm32.sh','c0':'terminal_c0_retained_identity.sh'}[action]
  subprocess.run(['bash','-n',p/name],check=True)
  env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','M10_RF5_STM32_MOCK_BACKEND':str(R/'tests/m10_rf5/stm32_resume_mock.py'),'RF5_STM32_MOCK_CASE':case,**(extra or {})}
  if answers is None:answers='STM32F407VET6 '+d.SN+' VM OFF\n' if action=='deploy' else ''
  q=subprocess.run(['bash',str(p/name)],input=answers,text=True,cwd=R,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=30)
  (p/f'test_{action}_{len(list(p.glob("test_*.log")))}.log').write_text(q.stdout);self.assertEqual(q.returncode,expected,q.stdout[-2500:]);return q
 def trace(self,p):return [json.loads(x) for x in (p/'mock_trace.jsonl').read_text().splitlines()] if (p/'mock_trace.jsonl').exists() else []
 def test_normal_STM32_only_then_original_C0(self):
  p=self.prepare('normal');self.step(p,'plan');self.step(p,'deploy');s.verified_stm(p)
  tr=self.trace(p);self.assertEqual(sum(x['op']=='STM32_CLI' for x in tr),3);self.assertTrue(all(x['op'] in ('STM32_CLI','USB_preflight') for x in tr))
  vm=O/'mock_VMoff'
  with contextlib.redirect_stdout(io.StringIO()):prepare_vm(vm,d.M.parent/'candidate_manifest.json',mock_only=True)
  pin=d.load(vm/'pins.json');backend=R/'tests/m10_rf5/deploy_verification_c0_mock.py';pin['mock_backend_sha256']=d.sha(backend);d.save(vm/'pins.json',pin)
  self.step(p,'c0',answers='VM OFF\nDEPLOYED RF5\nMockHome\n',extra={'M10_RF5_MOCK_BACKEND':str(backend)})
  for v in d.load(vm/'preflight.json')['readback_references']:
   role=v['name'].split('/')[0];root=s.fresh.OLD/'hand' if role=='hand' else s.BRIDGE/'bridge' if role=='bridge' else p/'stm32';self.assertTrue(Path(v['path']).is_relative_to(root))
 def test_USB_failure_before_worker_and_retry_blocked(self):
  p=self.prepare('missing_usb');self.step(p,'deploy',1,'missing_usb');self.assertTrue((p/'ABORT.json').exists());self.assertFalse((p/'stm32.once').exists());self.assertFalse((p/'stm32/worker.once').exists())
  trace=self.trace(p);self.step(p,'deploy',1);self.assertEqual(trace,self.trace(p))
 def test_target_or_readback_failure_preserved_and_blocks_C0(self):
  for case,count in [('wrong_chip',1),('bad_readback',3)]:
   p=self.prepare(case);self.step(p,'deploy',1,case);tr=self.trace(p);self.assertEqual(sum(x['op']=='STM32_CLI' for x in tr),count)
   self.assertEqual(d.load(p/'stm32/worker_exit.json')['actual_exit'],1);self.assertEqual(d.load(p/'stm32/result.json')['status'],'FAIL/INCOMPLETE');self.step(p,'deploy',1);self.step(p,'c0',1);self.assertEqual(tr,self.trace(p))
 def test_confirmation_and_C0_before_identity_rejected(self):
  p=self.prepare('wrong_confirm');self.step(p,'deploy',1,answers='NO\n');self.assertFalse((p/'stm32.once').exists());self.assertFalse(any(x['op']=='STM32_CLI' for x in self.trace(p)))
  p=self.prepare('premature_C0');self.step(p,'c0',1);self.assertEqual(self.trace(p),[])
 def test_pin_and_history_corruption_fail_closed(self):
  p=self.prepare('bad_pin');pin=d.load(p/'pins.json');pin['files'][str(R/'tools/m10_rf5_deploy.py')]='0'*64;d.save(p/'pins.json',pin);self.step(p,'deploy',1);self.assertEqual(self.trace(p),[])
  inventory=d.load(s.INVENTORY);bad={k:dict(v) for k,v in inventory.items()};bad[next(iter(bad))]['sha256']='0'*64
  with patch.object(d,'load',side_effect=lambda path:bad if Path(path)==s.INVENTORY else json.loads(Path(path).read_text())):
   with self.assertRaises(RuntimeError):s.retained()
if __name__=='__main__':
 result=unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(Serial),unittest.defaultTestLoader.loadTestsFromTestCase(Continuation)]))
 d.save(O/'scope.json',dict(scope='OFFLINE ONLY: observed raw sysfs serial, actual enumeration/VID/PID/unique guards on fake sysfs; exact STM32-only wrappers and existing C0 with mocks',tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),helper_sha256=d.sha(R/'tools/m10_rf5_deploy.py'),continuation_sha256=d.sha(R/'tools/m10_rf5_stm32_resume.py'),hardware_execution=False))
 sys.exit(not result.wasSuccessful())
