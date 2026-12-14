"""Offline source/profile isolation; no target or probe access."""
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET
PI_PROFILES={'M72_PI_Logic_Bench','M72_PI_Powered_Bench',
             'M73_Motion_Logic_Bench','M73_Motion_Powered_Bench',
             'M74_Motion_Logic_Bench','M74_Motion_Powered_Bench',
             'ICR_Motion_VMOff','ICR_Motion_Powered'}

def validate_profiles(current, baseline):
    configs=ET.fromstring(current).findall('./storageModule/cconfiguration')
    old=ET.fromstring(baseline).findall('./storageModule/cconfiguration')
    names=[c.find('storageModule').get('name') for c in configs]
    assert len(names)==len(set(names)), 'Duplicate profile'
    by_name=dict(zip(names,configs))
    assert set(names)=={c.find('storageModule').get('name') for c in old}, 'Profile set changed'
    assert PI_PROFILES<=set(names), 'Missing approved PI consumer'
    for c in old:
        name=c.find('storageModule').get('name')
        assert ET.canonicalize(ET.tostring(c).decode(),strip_text=True)==ET.canonicalize(ET.tostring(by_name[name]).decode(),strip_text=True), name
    for name,c in by_name.items():
        source=any(e.get('name')=='SpeedControl' for e in c.findall('.//sourceEntries/entry'))
        include=any('SpeedControl' in v.get('value','') for v in c.findall('.//listOptionValue'))
        assert source==(name in PI_PROFILES), ('Unexpected PI source membership',name)
        assert include==(name in PI_PROFILES), ('Unexpected PI include membership',name)
    return len(names),len(PI_PROFILES)

def main():
    root=Path(__file__).resolve().parents[2]
    project=root/'firmware/stm32_controller'
    path='firmware/stm32_controller/STM32_GPIO_Register.ioc'
    assert (root/path).read_bytes()==subprocess.check_output(['git','show','HEAD:'+path],cwd=root),path
    count,consumers=validate_profiles((project/'.cproject').read_bytes(),subprocess.check_output(['git','show','HEAD:firmware/stm32_controller/.cproject'],cwd=root))
    for folder in ['Core','M6Bench','M6EncoderBench','M6DualBench','M6MotorEncoderBench','M7CalibrationBench','EncoderSpeed','M7SpeedBench','M7PoweredSpeedBench']:
        for f in (project/folder).rglob('*'):
            if f.suffix in {'.c','.h'}:
                assert f.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(f.relative_to(root))],cwd=root),f
    for f in (project/'SpeedControl').rglob('*'):
        if f.suffix in {'.c','.h'}:
            text=f.read_text()
            assert 'stm32f4xx' not in text and 'HAL_' not in text and 'malloc(' not in text and 'encoder_speed.h' not in text,f
    print(f'PASS PI isolation: all{count} HEAD profiles unchanged; {consumers} approved PI consumers/{count-consumers} excluded; C/H/ioc unchanged, pure C PI')

if __name__=='__main__':main()
