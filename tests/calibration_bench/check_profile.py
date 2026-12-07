"""Offline calibration config isolation; old configs and MCU source must match HEAD."""
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET
root = Path(__file__).resolve().parents[2]
project = root/'firmware/stm32_controller'
before = ET.fromstring(subprocess.check_output(['git','show','HEAD:firmware/stm32_controller/.cproject'],cwd=root))
after = ET.parse(project/'.cproject').getroot()
def configs(tree):
    return {c.find('storageModule').get('name'):c for c in tree.findall('./storageModule/cconfiguration')}
old,new = configs(before),configs(after)
names = ['M7_Encoder_Calibration_Bench','M7_Encoder_Calibration_Powered_Bench']
for name,c in old.items():
    assert ET.canonicalize(ET.tostring(c).decode(),strip_text=True) == ET.canonicalize(ET.tostring(new[name]).decode(),strip_text=True),name
for vm,name in enumerate(names):
    c = new[name]; vals = [v.get('value','') for v in c.findall('.//listOptionValue')]
    assert vals.count(f'M7_BENCH_ALLOW_VM={vm}') == vals.count(f'M7_PROFILE_ID={vm+1}') == 3
    assert vals.count('STM32_M7_CALIBRATION_BENCH=1') == 3
    assert vals.count('../M7CalibrationBench/Inc') == 1
    entries = {e.get('name'):e for e in c.findall('.//sourceEntries/entry')}
    assert set(entries) == {'Core','Drivers','M6Bench','M6EncoderBench','M6DualBench','M7CalibrationBench'}
    assert set(entries['M6DualBench'].get('excluding').split('|')) == {'Src/dual_main.c','Src/dual_bench.c'}
    assert set(entries['M6Bench'].get('excluding').split('|')) == {'Src/bench_main.c','Src/m6_bench.c','Src/tb6612_motor.c'}
    for f in (project/'Core/Src').glob('*.c'):
        if f.name not in {'system_stm32f4xx.c','syscalls.c','sysmem.c'}:
            assert 'Src/'+f.name in entries['Core'].get('excluding').split('|')
for name,c in new.items():
    if name not in names + ['M7_Dual_Wheel_Speed_Powered_Bench']:
        assert not any(e.get('name') == 'M7CalibrationBench' for e in c.findall('.//sourceEntries/entry'))
for folder in ['Core','M6Bench','M6EncoderBench','M6DualBench','M6MotorEncoderBench']:
    for f in (project/folder).rglob('*'):
        if f.suffix in {'.c','.h'}:
            assert f.read_bytes() == subprocess.check_output(['git','show','HEAD:'+str(f.relative_to(root))],cwd=root),f
path='firmware/stm32_controller/STM32_GPIO_Register.ioc'
assert (root/path).read_bytes() == subprocess.check_output(['git','show','HEAD:'+path],cwd=root)
bad = subprocess.run(['gcc','-E','-x','c','-','-DM7_BENCH_ALLOW_VM=1','-DM7_PROFILE_ID=1',
                      *['-I'+str(project/p/'Inc') for p in ['M7CalibrationBench','M6DualBench','M6Bench','M6EncoderBench']],
                      '-I'+str(root/'tests/dual_motor_encoder/fake_hal')],
                     input='#include "calibration_bench.h"\n',text=True,capture_output=True)
assert bad.returncode != 0 and 'Invalid_calibration_profile_permission_pair' in bad.stderr
print('PASS M7 profiles/source/entry isolation, permission guard; old configurations/C/H/ioc unchanged')
