"""Read-only dual-profile isolation and unchanged baseline checks."""
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET
root = Path(__file__).resolve().parents[2]
project = root / 'firmware/stm32_controller'
path = 'firmware/stm32_controller/.cproject'
before = ET.fromstring(subprocess.check_output(['git','show','HEAD:' + path],cwd=root))
after = ET.parse(project / '.cproject').getroot()
def configs(tree):
    return {c.find('storageModule').get('name'): c for c in tree.findall('./storageModule/cconfiguration')}
old, new = configs(before), configs(after)
names = ['M6_Dual_Motor_Encoder_Bench','M6_Dual_Motor_Encoder_Powered_Bench']
for name, c in old.items():
    assert ET.canonicalize(ET.tostring(c).decode(),strip_text=True) == ET.canonicalize(
        ET.tostring(new[name]).decode(),strip_text=True), name
for vm, name in enumerate(names):
    c = new[name]
    values = [v.get('value','') for v in c.findall('.//listOptionValue')]
    assert values.count('M6_DUAL_ALLOW_VM=' + str(vm)) == 3
    assert values.count('M6_DUAL_PROFILE=' + str(vm + 1)) == 3
    assert not any(v.startswith('M6_BENCH_ALLOW_VM=') for v in values)
    assert values.count('STM32_M6_DUAL_BENCH=1') == 3
    entries = {e.get('name'):e for e in c.findall('.//sourceEntries/entry')}
    assert set(entries) == {'Core','Drivers','M6Bench','M6EncoderBench','M6DualBench'}
    assert set(entries['M6Bench'].get('excluding').split('|')) == {'Src/bench_main.c','Src/m6_bench.c','Src/tb6612_motor.c'}
    assert set(entries['M6EncoderBench'].get('excluding').split('|')) == {'Src/encoder_main.c','Src/encoder_bench.c'}
    for src in (project/'Core/Src').glob('*.c'):
        if src.name not in {'system_stm32f4xx.c','syscalls.c','sysmem.c'}:
            assert 'Src/'+src.name in entries['Core'].get('excluding').split('|')
for name,c in new.items():
    if name not in names + ['M7_Encoder_Calibration_Bench','M7_Encoder_Calibration_Powered_Bench','M7_Encoder_Speed_Observation_Bench','M7_Dual_Wheel_Speed_Powered_Bench','M72_PI_Logic_Bench','M72_PI_Powered_Bench','M73_Motion_Logic_Bench','M73_Motion_Powered_Bench']:
        assert not any(e.get('name')=='M6DualBench' for e in c.findall('.//sourceEntries/entry'))
for folder in ['M6Bench','M6EncoderBench','M6MotorEncoderBench','Core']:
    for f in (project/folder).rglob('*'):
        if f.is_file() and f.suffix in {'.c','.h'}:
            assert f.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(f.relative_to(root))],cwd=root),f
ioc='firmware/stm32_controller/STM32_GPIO_Register.ioc'
assert (root/ioc).read_bytes()==subprocess.check_output(['git','show','HEAD:'+ioc],cwd=root)
bad = subprocess.run(['gcc','-E','-x','c','-', '-DM6_DUAL_ALLOW_VM=1','-DM6_DUAL_PROFILE=1',
                      '-I'+str(project/'M6DualBench/Inc'),'-I'+str(project/'M6Bench/Inc'),
                      '-I'+str(project/'M6EncoderBench/Inc'),'-I'+str(root/'tests/dual_motor_encoder/fake_hal')],
                     input='#include "dual_bench.h"\n',text=True,capture_output=True)
assert bad.returncode != 0 and 'Invalid_dual_profile_permission_pair' in bad.stderr
print('PASS dual VM0/profile1 + VM1/profile2, entry/source isolation; old configurations/source/ioc unchanged')
