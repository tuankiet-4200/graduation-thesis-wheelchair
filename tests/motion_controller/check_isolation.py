"""Read-only portable-core/21-profile boundary check; no target operations."""
from pathlib import Path
import subprocess,json,hashlib
import xml.etree.ElementTree as ET
root=Path(__file__).resolve().parents[2];p=root/'firmware/stm32_controller'
ioc='firmware/stm32_controller/STM32_GPIO_Register.ioc'
assert (root/ioc).read_bytes()==subprocess.check_output(['git','show','HEAD:'+ioc],cwd=root)
configs=ET.parse(p/'.cproject').findall('./storageModule/cconfiguration');assert len(configs)==21
# Stable accepted19-profile baseline;HEAD includes M73 after checkpoint commit.
BASELINE="9294c9953d1175d6d5cd53c6bac09caa99a1455a"
old=ET.fromstring(subprocess.check_output(['git','show',BASELINE+':firmware/stm32_controller/.cproject'],cwd=root))
by_name={c.find('storageModule').get('name'):c for c in configs}
old_names=set()
for c in old.findall('./storageModule/cconfiguration'):
    name=c.find('storageModule').get('name');old_names.add(name)
    assert ET.canonicalize(ET.tostring(c).decode(),strip_text=True)==ET.canonicalize(ET.tostring(by_name[name]).decode(),strip_text=True),name
assert set(by_name)-old_names=={'M73_Motion_Logic_Bench','M73_Motion_Powered_Bench'}
for config in configs:
    name=config.find('storageModule').get('name');entries=config.findall('.//sourceEntries/entry')
    assert entries and all(e.get('name')for e in entries)
    included=any(e.get('name')=='MotionControl'for e in entries)
    assert included==(name not in old_names)
changed=subprocess.check_output(['git','diff','HEAD','--name-only','--','firmware'],cwd=root).decode().splitlines()
assert set(changed)<={'firmware/stm32_controller/.cproject','firmware/stm32_controller/.gitignore','firmware/stm32_controller/.settings/language.settings.xml'},changed
core=list((p/'MotionControl').glob('Inc/*.h'))+list((p/'MotionControl').glob('Src/*.c'));assert len(core)==8
baseline=json.loads((root/'docs/testing/evidence/M7_3BC_MOTION_ODOMETRY_CORE/source_manifest.json').read_text())
expected={r['path']:r['sha256']for r in baseline['files']if r['path'].startswith('firmware/stm32_controller/MotionControl/')}
for path in core:
    assert hashlib.sha256(path.read_bytes()).hexdigest()==expected[str(path.relative_to(root))]
    for forbidden in ('stm32f4xx','HAL_','malloc(', 'calloc(', 'realloc(', 'GPIO','TIM4','FreeRTOS'):
        assert forbidden not in path.read_text(),path
print('PASS21 profile isolation:19 original configurations/ioc and8 accepted portable core files unchanged;MotionControl only in2 isolated M73 profiles')
