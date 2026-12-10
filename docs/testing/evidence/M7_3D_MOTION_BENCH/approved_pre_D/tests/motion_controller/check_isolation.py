"""Read-only host-only profile/source boundary check; no probe or target calls."""
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET
root=Path(__file__).resolve().parents[2]
p=root/'firmware/stm32_controller'
for name in ('.cproject','STM32_GPIO_Register.ioc'):
    path=p/name
    assert path.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(path.relative_to(root))],cwd=root)
configs=ET.parse(p/'.cproject').findall('./storageModule/cconfiguration')
assert len(configs)==19
for config in configs:
    entries=config.findall('.//sourceEntries/entry')
    assert entries and all(e.get('name') and not e.get('name').startswith('MotionControl') for e in entries)
    assert not any('MotionControl' in v.get('value','')for v in config.findall('.//listOptionValue'))
changed=subprocess.check_output(['git','diff','HEAD','--name-only','--','firmware'],cwd=root).decode().splitlines()
assert set(changed)<={'firmware/stm32_controller/.settings/language.settings.xml'},changed
core=list((p/'MotionControl').glob('Inc/*.h'))+list((p/'MotionControl').glob('Src/*.c'))
assert len(core)==8
for path in core:
    text=path.read_text()
    for forbidden in ('stm32f4xx','HAL_','malloc(', 'calloc(', 'realloc(', 'GPIO','TIM4','FreeRTOS'):
        assert forbidden not in text,(path,forbidden)
print('PASS host-only isolation:19 unchanged STM32 profiles/ioc,8 portable files,existing firmware unchanged;no HAL/allocation/profile activation')
