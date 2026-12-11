#!/usr/bin/env python3
"""Offline archive verification. No subprocess/build/device access."""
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
v = json.loads((root / 'verification.json').read_text())
assert v['status'] == 'IMPLEMENTED / HOST TESTED / BUILT'
assert not v['hardware_access'] and v['index_empty']
assert v['historical_profile_blocks_unchanged'] == 23
assert v['protected_artifacts_verified'] == 2032
assert all(c['exit_code'] == 0 for c in v['commands'])
for n, expected in v['source_sha256'].items():
    assert hashlib.sha256((root / 'source' / n).read_bytes()).hexdigest() == expected, n
for a in v['build']['artifacts']:
    assert hashlib.sha256((root / 'artifacts' / Path(a['path']).name).read_bytes()).hexdigest() == a['sha256']
assert v['build']['tag'] == 'M9_ACK_EDGE_DIAGNOSTIC_VM_OFF_D1'
assert v['build']['errors'] == v['build']['warnings'] == 0
c = json.loads((root / 'codecheck.json').read_text())
assert c['feature_off_identical_text_sections'] == 32
assert len(c['critical_feature_on_identical']) == 2
print('PASS', len(files), 'ACK D1 software evidence files; diagnostic-only host/build identities and V5 preservation; no device access')
