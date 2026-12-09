"""Offline check against all 16 configurations/source bytes at M7.1C-B entry."""
from pathlib import Path
import hashlib
import json
import subprocess
import xml.etree.ElementTree as ET
root=Path(__file__).resolve().parents[2];project=root/'firmware/stm32_controller'
base=json.loads(Path(__file__).with_name('baseline.json').read_text())
configs={c.find('storageModule').get('name'):c for c in ET.parse(project/'.cproject').findall('./storageModule/cconfiguration')}
name='M7_Dual_Wheel_Speed_Powered_Bench'
assert set(configs)==set(base['configuration_sha256'])|{name,'M72_PI_Logic_Bench','M72_PI_Powered_Bench','M73_Motion_Logic_Bench','M73_Motion_Powered_Bench'}
for n,h in base['configuration_sha256'].items():
    assert hashlib.sha256(ET.canonicalize(ET.tostring(configs[n]).decode(),strip_text=True).encode()).hexdigest()==h,n
for f,h in base['preserved_source_sha256'].items():assert hashlib.sha256((root/f).read_bytes()).hexdigest()==h,f
c=configs[name];values=[v.get('value','') for v in c.findall('.//listOptionValue')]
for flag in ['STM32_M7_POWERED_SPEED_BENCH=1','M7_BENCH_ALLOW_VM=1','M7_PROFILE_ID=2','g_m71_input=g_m71c_input',
             'g_m71_status=g_m71c_execution_status','g_m71_snapshot=g_m71c_execution_snapshot',
             'g_m71_snapshot_request=g_m71c_execution_snapshot_request']:
    assert values.count(flag)==3,flag
for inc in ['M7PoweredSpeedBench','EncoderSpeed','M7CalibrationBench']:assert values.count('../'+inc+'/Inc')==1
entries={e.get('name'):e for e in c.findall('.//sourceEntries/entry')}
assert set(entries)=={'Core','Drivers','M6Bench','M6EncoderBench','M6DualBench','M7CalibrationBench','EncoderSpeed','M7PoweredSpeedBench'}
assert entries['M7CalibrationBench'].get('excluding')=='Src/calibration_main.c'
assert set(entries['M6DualBench'].get('excluding').split('|'))=={'Src/dual_main.c','Src/dual_bench.c'}
for n,c in configs.items():
    if n!=name:assert not any(e.get('name')=='M7PoweredSpeedBench' for e in c.findall('.//sourceEntries/entry')),n
bad=subprocess.run(['gcc','-E','-x','c','-','-DSTM32_M7_POWERED_SPEED_BENCH=1','-Dg_m71_input=g_m71c_input',
   *['-I'+str(project/p/'Inc') for p in ['M7PoweredSpeedBench','M7CalibrationBench','EncoderSpeed','M6DualBench','M6Bench','M6EncoderBench']],
   '-I'+str(root/'tests/dual_motor_encoder/fake_hal')],input='#include "powered_speed_bench.h"\n',text=True,capture_output=True)
assert bad.returncode and 'Requires_isolated_powered_speed_profile' in bad.stderr
print('PASS powered speed source/entry/binding isolation; all16 old configurations and source hashes unchanged')
