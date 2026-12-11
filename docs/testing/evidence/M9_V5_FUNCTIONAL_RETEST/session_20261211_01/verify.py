#!/usr/bin/env python3
"""Offline integrity only. No subprocess/build/device access."""
from pathlib import Path
import hashlib
import json

root = Path(__file__).resolve().parent
files = json.loads((root / 'manifest.json').read_text())['files']
actual = {str(p.relative_to(root)) for p in root.rglob('*')
          if p.is_file() and p.name != 'manifest.json'}
assert actual == set(files)
for name, v in files.items():
    b = (root / name).read_bytes()
    assert len(b) == v['bytes'], name
    assert hashlib.sha256(b).hexdigest() == v['sha256'], name
s = json.loads((root / 'summary.json').read_text())
assert s['physical_K0']['result'] == 'PASS'
assert s['physical_K0']['presses'] == s['physical_K0']['releases'] == 1
assert s['physical_K0']['API_level_deliveries'] == 2
assert s['authorization_ACK']['result'].startswith('FAIL')
assert s['authorization_ACK']['samples'] == 203
assert all(s['operations'][k] == 0 for k in ('firmware_edits', 'builds', 'flashes', 'explicit_resets', 'Hand_press_attempts'))
assert not s['operations']['V6']
assert s['communication_delta']['HAL_notifications'] == s['communication_delta']['recoveries'] == 0
assert s['communication_delta']['epoch_unchanged']
assert hashlib.sha256((root / 'current_readback.bin').read_bytes()).hexdigest() == s['readback_sha256']
rows = [json.loads(x) for x in (root / 'observer/samples.jsonl').read_text().splitlines()]
assert len(rows) == 203
assert all(d['state'] == 5 and d['grant_phase'] == 0 and d['inhibited'] == 1 and d['motor_enabled'] == 0 for d in rows)
for n in ('hand_01', 'bridge_01'):
    assert json.loads((root / f'serial/{n}.meta.json').read_text())['ended_at_utc']
print('PASS', len(files), 'V5 functional retest evidence files; K0 delivery, ACK gate failure and NOT RUN scope preserved; no device access')
