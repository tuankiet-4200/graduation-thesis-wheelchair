#!/usr/bin/env python3
"""Offline archive verification. No subprocess, build or hardware access."""
from pathlib import Path
import hashlib
import json

root = Path(__file__).resolve().parent
manifest = json.loads((root / 'manifest.json').read_text())['files']
actual = {str(p.relative_to(root)) for p in root.rglob('*')
          if p.is_file() and p.name != 'manifest.json'}
assert actual == set(manifest)
for name, item in manifest.items():
    data = (root / name).read_bytes()
    assert len(data) == item['bytes'], name
    assert hashlib.sha256(data).hexdigest() == item['sha256'], name
v = json.loads((root / 'verification.json').read_text())
assert v['status'] == 'IMPLEMENTED / HOST TESTED / BUILT' and not v['hardware_access']
assert v['historical_profile_blocks_unchanged'] == 23
for name, expected in v['source_sha256'].items():
    assert hashlib.sha256((root / 'source' / name).read_bytes()).hexdigest() == expected
for artifact in v['build']['artifacts']:
    assert hashlib.sha256((root / 'artifacts' / Path(artifact['path']).name).read_bytes()).hexdigest() == artifact['sha256']
print('PASS', len(manifest), 'V5 software evidence files;205 inputs and V5 artifacts; no device access')
