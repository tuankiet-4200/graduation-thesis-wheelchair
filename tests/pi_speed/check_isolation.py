"""Offline source/profile isolation; no target or probe access."""
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET
root=Path(__file__).resolve().parents[2]
project=root/'firmware/stm32_controller'
for path in ['firmware/stm32_controller/STM32_GPIO_Register.ioc']:
    assert (root/path).read_bytes()==subprocess.check_output(['git','show','HEAD:'+path],cwd=root),path
configs=ET.parse(project/'.cproject').findall('./storageModule/cconfiguration')
assert len(configs)==21
old=ET.fromstring(subprocess.check_output(['git','show','HEAD:firmware/stm32_controller/.cproject'],cwd=root))
new_by_name={c.find('storageModule').get('name'):c for c in configs}
for c in old.findall('./storageModule/cconfiguration'):
    assert ET.canonicalize(ET.tostring(c).decode(),strip_text=True)==ET.canonicalize(ET.tostring(new_by_name[c.find('storageModule').get('name')]).decode(),strip_text=True)
for c in configs:
    if c.find('storageModule').get('name') in {'M72_PI_Logic_Bench','M72_PI_Powered_Bench','M73_Motion_Logic_Bench','M73_Motion_Powered_Bench'}:continue
    assert not any(e.get('name')=='SpeedControl' for e in c.findall('.//sourceEntries/entry'))
    assert not any('SpeedControl' in v.get('value','') for v in c.findall('.//listOptionValue'))
for folder in ['Core','M6Bench','M6EncoderBench','M6DualBench','M6MotorEncoderBench','M7CalibrationBench','EncoderSpeed','M7SpeedBench','M7PoweredSpeedBench']:
    for f in (project/folder).rglob('*'):
        if f.suffix in {'.c','.h'}:
            assert f.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(f.relative_to(root))],cwd=root),f
for f in (project/'SpeedControl').rglob('*'):
    if f.suffix in {'.c','.h'}:
        text=f.read_text()
        assert 'stm32f4xx' not in text and 'HAL_' not in text and 'malloc(' not in text and 'encoder_speed.h' not in text,f
print('PASS pure C PI isolation: all17 old profiles, existing C/H/ioc unchanged; no runtime/estimator/HAL coupling')
