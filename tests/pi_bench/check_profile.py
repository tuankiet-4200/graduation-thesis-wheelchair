"""Offline M7.2B profile/accepted-source isolation and compile-time power guard."""
from pathlib import Path
import hashlib
import json
import subprocess
import xml.etree.ElementTree as ET
root=Path(__file__).resolve().parents[2];project=root/'firmware/stm32_controller'
base=json.loads(Path(__file__).with_name('baseline.json').read_text())
configs={c.find('storageModule').get('name'):c for c in ET.parse(project/'.cproject').findall('./storageModule/cconfiguration')}
names=['M72_PI_Logic_Bench','M72_PI_Powered_Bench']
assert set(configs)==set(base['configuration_sha256'])|set(names)|{'M73_Motion_Logic_Bench','M73_Motion_Powered_Bench'}
for name,h in base['configuration_sha256'].items():assert hashlib.sha256(ET.canonicalize(ET.tostring(configs[name]).decode(),strip_text=True).encode()).hexdigest()==h,name
for f,h in base['preserved_source_sha256'].items():assert hashlib.sha256((root/f).read_bytes()).hexdigest()==h,f
for vm,name in enumerate(names):
    c=configs[name];vals=[v.get('value','') for v in c.findall('.//listOptionValue')]
    assert vals.count('M72_ALLOW_VM='+str(vm))==vals.count('M72_PROFILE='+str(vm+1))==vals.count('STM32_M72_PI_BENCH=1')==3
    entries={e.get('name'):e for e in c.findall('.//sourceEntries/entry')}
    assert set(entries)=={'Core','Drivers','M6Bench','M6EncoderBench','M6DualBench','EncoderSpeed','SpeedControl','M7PIBench'}
    assert set(entries['M6DualBench'].get('excluding').split('|'))=={'Src/dual_main.c','Src/dual_bench.c'}
for name,c in configs.items():
    if name in {'M73_Motion_Logic_Bench','M73_Motion_Powered_Bench'}:
        assert any(e.get('name')=='SpeedControl'for e in c.findall('.//sourceEntries/entry'))
        assert not any(e.get('name')=='M7PIBench'for e in c.findall('.//sourceEntries/entry'))
        continue
    if name not in names:assert not any(e.get('name') in {'M7PIBench','SpeedControl'} for e in c.findall('.//sourceEntries/entry')),name
bad=subprocess.run(['gcc','-E','-x','c','-','-DM72_ALLOW_VM=1','-DM72_PROFILE=1',
 *['-I'+str(project/p/'Inc') for p in ['M7PIBench','M6Bench','M6EncoderBench','M6DualBench','EncoderSpeed','SpeedControl']],
 '-I'+str(root/'tests/dual_motor_encoder/fake_hal')],input='#include "pi_bench.h"\n',text=True,capture_output=True)
assert bad.returncode and 'Invalid_M72_profile_permission_pair' in bad.stderr
print('PASS21 profile isolation;17 original configs and accepted PI/encoder/driver C/H unchanged; power identity mismatch rejected')
