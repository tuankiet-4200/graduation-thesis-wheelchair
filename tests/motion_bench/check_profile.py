"""Offline21-profile isolation/power guards; no hardware calls."""
from pathlib import Path
import subprocess,hashlib,json
import xml.etree.ElementTree as ET
root=Path(__file__).resolve().parents[2];project=root/'firmware/stm32_controller'
# Stable accepted19-profile baseline;HEAD includes M73 after checkpoint commit.
BASELINE="9294c9953d1175d6d5cd53c6bac09caa99a1455a"
old=ET.fromstring(subprocess.check_output(['git','show',BASELINE+':firmware/stm32_controller/.cproject'],cwd=root))
cs={c.find('storageModule').get('name'):c for c in ET.parse(project/'.cproject').findall('./storageModule/cconfiguration')}
names=['M73_Motion_Logic_Bench','M73_Motion_Powered_Bench'];oldcs={c.find('storageModule').get('name'):c for c in old.findall('./storageModule/cconfiguration')}
assert set(cs)==set(oldcs)|set(names)and len(cs)==21
for n,c in oldcs.items():assert ET.canonicalize(ET.tostring(c).decode(),strip_text=True)==ET.canonicalize(ET.tostring(cs[n]).decode(),strip_text=True),n
for vm,n in enumerate(names):
 c=cs[n];values=[v.get('value')for v in c.findall('.//listOptionValue')]
 assert values.count('M73_ALLOW_VM='+str(vm))==values.count('M73_PROFILE='+str(vm+1))==values.count('STM32_M73_MOTION_BENCH=1')==3
 entries={e.get('name'):e for e in c.findall('.//sourceEntries/entry')}
 assert set(entries)=={'Core','Drivers','M6Bench','M6EncoderBench','M6DualBench','EncoderSpeed','SpeedControl','MotionControl','M73MotionBench'}
 assert set(entries['M6DualBench'].get('excluding').split('|'))=={'Src/dual_main.c','Src/dual_bench.c'}
 assert not any(e.get('name')=='M7PIBench'for e in entries.values())
for n,c in oldcs.items():assert not any(e.get('name')in{'MotionControl','M73MotionBench'}for e in c.findall('.//sourceEntries/entry'))
bc=json.loads((root/'docs/testing/evidence/M7_3BC_MOTION_ODOMETRY_CORE/source_manifest.json').read_text())
for r in bc['files']:
 if r['path'].startswith('firmware/'):assert hashlib.sha256((root/r['path']).read_bytes()).hexdigest()==r['sha256']
for rel in ['SpeedControl','M7PIBench','M6DualBench','M6EncoderBench','M6Bench','Core']:
 for f in (project/rel).rglob('*'):
  if f.suffix in ('.c','.h'):assert f.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(f.relative_to(root))],cwd=root),f
p=project/'STM32_GPIO_Register.ioc';assert p.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(p.relative_to(root))],cwd=root)
incs=['M73MotionBench','MotionControl','SpeedControl','EncoderSpeed','M6DualBench','M6EncoderBench','M6Bench']
r=subprocess.run(['gcc','-E','-x','c','-','-DM73_ALLOW_VM=1','-DM73_PROFILE=1',*['-I'+str(project/k/'Inc')for k in incs],'-I'+str(root/'tests/dual_motor_encoder/fake_hal')],input='#include "motion_bench.h"\n',capture_output=True,text=True)
assert r.returncode and 'Invalid_M73_profile_permission_pair'in r.stderr
print('PASS M73 isolated2 profiles;19 original configs/sources/ioc and accepted8 MotionControl files unchanged;permission mismatch rejected')
