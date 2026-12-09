"""Offline isolation and compile-time VM gate checks, no hardware operations."""
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET
root=Path(__file__).resolve().parents[2]
project=root/'firmware/stm32_controller'
path='firmware/stm32_controller/.cproject'
before=ET.fromstring(subprocess.check_output(['git','show','HEAD:'+path],cwd=root))
after=ET.parse(project/'.cproject').getroot()
def configs(t):return {c.find('storageModule').get('name'):c for c in t.findall('./storageModule/cconfiguration')}
old,new=configs(before),configs(after)
name='M7_Encoder_Speed_Observation_Bench'
assert set(new)==set(old)|{name,'M7_Dual_Wheel_Speed_Powered_Bench','M72_PI_Logic_Bench','M72_PI_Powered_Bench','M73_Motion_Logic_Bench','M73_Motion_Powered_Bench'}
for n,c in old.items():
    assert ET.canonicalize(ET.tostring(c).decode(),strip_text=True)==ET.canonicalize(ET.tostring(new[n]).decode(),strip_text=True),n
c=new[name];values=[v.get('value','') for v in c.findall('.//listOptionValue')]
assert values.count('M7_SPEED_ALLOW_VM=0')==values.count('STM32_M7_SPEED_BENCH=1')==3
assert values.count('../EncoderSpeed/Inc')==values.count('../M7SpeedBench/Inc')==1
assert not any(v.endswith('ALLOW_VM=1') for v in values)
entries={e.get('name'):e for e in c.findall('.//sourceEntries/entry')}
assert set(entries)=={'Core','Drivers','M6Bench','M6EncoderBench','M6DualBench','EncoderSpeed','M7SpeedBench'}
assert set(entries['M6DualBench'].get('excluding').split('|'))=={'Src/dual_main.c','Src/dual_bench.c'}
for n,c in new.items():
    if n not in {name,'M7_Dual_Wheel_Speed_Powered_Bench','M72_PI_Logic_Bench','M72_PI_Powered_Bench','M73_Motion_Logic_Bench','M73_Motion_Powered_Bench'}:
        assert not any(e.get('name') in {'EncoderSpeed','M7SpeedBench'} for e in c.findall('.//sourceEntries/entry')),n
for folder in ['Core','M6Bench','M6EncoderBench','M6DualBench','M6MotorEncoderBench','M7CalibrationBench']:
    for f in (project/folder).rglob('*'):
        if f.suffix in {'.c','.h'}:
            assert f.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(f.relative_to(root))],cwd=root),f
f=project/'STM32_GPIO_Register.ioc'
assert f.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(f.relative_to(root))],cwd=root)
bad=subprocess.run(['gcc','-E','-x','c','-','-DM7_SPEED_ALLOW_VM=1',
    *['-I'+str(project/p/'Inc') for p in ['M7SpeedBench','EncoderSpeed','M6DualBench','M6Bench','M6EncoderBench']],
    '-I'+str(root/'tests/dual_motor_encoder/fake_hal')],input='#include "speed_bench.h"\n',text=True,capture_output=True)
assert bad.returncode and 'Speed_observation_requires_VM_OFF' in bad.stderr
print('PASS speed observation isolation/VM1 rejection; all 15 old configs, C/H and ioc unchanged')
