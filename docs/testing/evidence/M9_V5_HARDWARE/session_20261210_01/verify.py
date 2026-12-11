#!/usr/bin/env python3
"""Offline archive integrity only. No subprocess, build or device access."""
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
s = json.loads((root / 'summary.json').read_text())
assert s['STM32_flash_count'] == 1 and s['new_builds'] == 0
assert s['firmware_source_changes'] == 0 and not s['V6_created']
assert s['Test_A']['status'] == 'FAIL'
assert all(x.startswith('NOT RUN') for x in s['Test_B'].values())
a = json.loads((root / 'test_A_result.json').read_text())['latest']
assert a['runtime']['time_faults'] == 0
assert a['runtime']['first_deadline']['valid'] == 0
assert a['runtime']['service']['max_interval_cycles'] == 81064
assert a['runtime']['service']['over_max_cycles'] == 1
assert a['grant']['backlog_events'] == a['uart']['recoveries'] == 0
assert a['app']['inhibited'] == 1 and a['app']['motor_enabled'] == 0
assert hashlib.sha256((root / 'stm32_V5_readback.bin').read_bytes()).hexdigest() == s['BIN']['sha256']
for board in ('hand', 'bridge'):
    assert json.loads((root / f'serial/{board}_01.meta.json').read_text())['ended_at_utc']
print('PASS', len(files), 'V5 hardware evidence files; identity, DWT timing failure and NOT RUN gate preserved; no device access')
