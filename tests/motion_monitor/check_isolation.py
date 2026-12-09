"""Read-only M7.4B boundary: new core is absent from all21 STM32 profiles."""
from pathlib import Path
import hashlib
import json
import subprocess
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[2]
firmware = root / 'firmware/stm32_controller'
# M7.4 integration adds two explicitly isolated profiles. The shared checker
# pins all21 older configurations/ioc to M7.3, including after checkpoint commit.
import runpy
runpy.run_path(str(root / 'tests/motion_fault_bench/check_isolation.py'))
source = json.loads((root / 'docs/testing/evidence/M7_4A_THRESHOLD_REPLAY/sources.json').read_text())
for item in source['reviewed_source_files'] + source['decoder_files']:
    assert hashlib.sha256((root / item['path']).read_bytes()).hexdigest() == item['sha256'], item['path']
for path in list((firmware / 'MotionMonitor').glob('Inc/*.h')) + list((firmware / 'MotionMonitor').glob('Src/*.c')):
    for token in ('HAL_', 'stm32f4xx', 'malloc(', 'calloc(', 'realloc(', 'GPIO', 'TIM4', 'FreeRTOS'):
        assert token not in path.read_text(), (path, token)
print('PASS M7.4 core isolation:21 accepted profiles unchanged;MotionMonitor only in2 isolated M74 profiles;'
      'all A-reviewed sources/decoders unchanged;new pure-C core has no HAL/allocation dependency')
