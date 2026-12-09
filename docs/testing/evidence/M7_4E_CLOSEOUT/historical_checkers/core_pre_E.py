"""Read-only M7.4B boundary: new core is absent from all21 STM32 profiles."""
from pathlib import Path
import hashlib
import json
import subprocess
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[2]
firmware = root / 'firmware/stm32_controller'
for path in ('.cproject', 'STM32_GPIO_Register.ioc'):
    relative = str((firmware / path).relative_to(root))
    assert (root / relative).read_bytes() == subprocess.check_output(
        ['git', 'show', 'HEAD:' + relative], cwd=root), relative
configs = ET.parse(firmware / '.cproject').findall('./storageModule/cconfiguration')
assert len(configs) == 21
for config in configs:
    entries = config.findall('.//sourceEntries/entry')
    assert entries
    assert all(e.get('name') not in ('', '.', 'MotionMonitor') for e in entries)
changed = subprocess.check_output(['git', 'diff', 'HEAD', '--name-only', '--', 'firmware'], cwd=root).decode().splitlines()
assert set(changed) <= {'firmware/stm32_controller/.settings/language.settings.xml'}, changed
source = json.loads((root / 'docs/testing/evidence/M7_4A_THRESHOLD_REPLAY/sources.json').read_text())
for item in source['reviewed_source_files'] + source['decoder_files']:
    assert hashlib.sha256((root / item['path']).read_bytes()).hexdigest() == item['sha256'], item['path']
for path in list((firmware / 'MotionMonitor').glob('Inc/*.h')) + list((firmware / 'MotionMonitor').glob('Src/*.c')):
    for token in ('HAL_', 'stm32f4xx', 'malloc(', 'calloc(', 'realloc(', 'GPIO', 'TIM4', 'FreeRTOS'):
        assert token not in path.read_text(), (path, token)
print('PASS M7.4B isolation:21 existing profiles/ioc unchanged;no MotionMonitor source entry;'
      'all A-reviewed sources/decoders unchanged;new pure-C core has no HAL/allocation dependency')
