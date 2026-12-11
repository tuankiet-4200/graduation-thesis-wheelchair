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
for name, x in files.items():
    b = (root / name).read_bytes()
    assert len(b) == x['bytes'], name
    assert hashlib.sha256(b).hexdigest() == x['sha256'], name
s = json.loads((root / 'summary.json').read_text())
assert all(s['operations'][x] == 0 for x in ('firmware_edits', 'builds', 'flashes', 'host_explicit_reset_commands'))
assert not s['operations']['V6']
assert hashlib.sha256((root / 'powered_readback.bin').read_bytes()).hexdigest() == s['STM32_identity']['sha256']
c = s['comparison']['planned_steady_window']
assert c['firmware_ms'] == 20385 and c['REPORT_staged'] == 765
assert c['HAL_notifications'] == c['recoveries'] == 0
assert s['comparison']['open_startup_window']['HAL_notifications'] == 50
assert s['comparison']['post_startup_to_final']['recoveries'] == 0
assert s['final_timing']['TIMEBASE'] == 0
assert s['final_timing']['DWT_over_max'] == 6
assert 'OPEN' in s['final_timing']['limitation']
assert 'quên cắm nguồn stm32' in json.loads((root / 'operator_controlled_restart.json').read_text())['operator_correction']['text']
for n in ('hand_controlled', 'bridge_controlled', 'hand_powered', 'bridge_powered'):
    assert json.loads((root / f'serial/{n}.meta.json').read_text())['ended_at_utc']
print('PASS', len(files), 'UART diagnostic evidence files; V5 identity, startup/steady distinction and timing limitation preserved; no device access')
