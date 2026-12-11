#!/usr/bin/env python3
"""Archive integrity only; no subprocess, build or hardware access."""
from pathlib import Path
import hashlib
import json

root = Path(__file__).resolve().parent
files = json.loads((root / 'manifest.json').read_text())['files']
actual = {str(p.relative_to(root)) for p in root.rglob('*')
          if p.is_file() and p.name != 'manifest.json'}
assert actual == set(files)
for name, item in files.items():
    data = (root / name).read_bytes()
    assert len(data) == item['bytes'], name
    assert hashlib.sha256(data).hexdigest() == item['sha256'], name
summary = json.loads((root / 'summary.json').read_text())
assert summary['Test_A']['status'] == 'FAIL'
assert summary['Test_A']['first_deadline']['now_ms'] == 10709
assert summary['Test_A']['first_deadline']['safety_interval_ms'] == 6
assert summary['STM32_flash_count'] == 1 and summary['new_builds'] == 0
assert summary['Test_B']['ARM_GATE_ARM_RUN'] == 'NOT RUN'
assert hashlib.sha256((root / 'stm32_V4_readback.bin').read_bytes()).hexdigest() == '6155bca3a712c010c1eca9d6247b3f0c07b0baf1094773ebb0187ac0bce31510'
print('PASS', len(files), 'V4 hardware evidence files; identity and Test A failure retained; no device access')
