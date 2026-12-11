#!/usr/bin/env python3
"""Offline archive integrity only. No subprocess/build/hardware access."""
from pathlib import Path
import hashlib
import json

root = Path(__file__).resolve().parent
files = json.loads((root / 'manifest.json').read_text())['files']
actual = {str(p.relative_to(root)) for p in root.rglob('*')
          if p.is_file() and p.name != 'manifest.json'}
assert actual == set(files)
for name, expected in files.items():
    b = (root / name).read_bytes()
    assert len(b) == expected['bytes'], name
    assert hashlib.sha256(b).hexdigest() == expected['sha256'], name
s = json.loads((root / 'summary.json').read_text())
assert all(s[k] == 0 for k in ('flash_count', 'reset_count', 'new_builds', 'firmware_source_edits'))
assert not s['V6_created']
assert all(x.startswith('NOT RUN') for x in s['functional_results'].values())
assert s['observations']['recoveries'] == 25
assert s['observations']['HAL_error_notifications'] == 50
assert s['observations']['REPORT_staged'] == 0
assert hashlib.sha256((root / 'current_readback.bin').read_bytes()).hexdigest() == s['firmware']['STM32']['bin_sha256']
for name in ('hand', 'bridge'):
    m = json.loads((root / f'serial/{name}_01.meta.json').read_text())
    assert m['ended_at_utc'] and m['lines'] == 0 and not m['intentional_reset']
    assert bytes.fromhex(m['remaining_hex']) == (root / f'serial/{name}_01.raw').read_bytes()
print('PASS', len(files), 'functional V5 evidence files; identity, UART blocker and NOT RUN outcomes retained; no device access')
