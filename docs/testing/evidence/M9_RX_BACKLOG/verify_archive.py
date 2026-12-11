#!/usr/bin/env python3
"""Offline SHA integrity only. No builds, external tools or device access."""
from pathlib import Path
import hashlib
import json

root = Path(__file__).resolve().parent
for name in ('session_20261210_01', 'prior_firmware_archive',
             'software_20261210_01', 'software_20261210_02'):
    folder = root / name
    manifest = json.loads((folder / 'manifest.json').read_text())['files']
    actual = {str(p.relative_to(folder)) for p in folder.rglob('*')
              if p.is_file() and p.name != 'manifest.json'}
    assert actual == set(manifest), name + ': unexpected/missing archive files'
    for path, expected in manifest.items():
        data = (folder / path).read_bytes()
        assert len(data) == expected['bytes'], path
        assert hashlib.sha256(data).hexdigest() == expected['sha256'], path
    print('PASS', name, len(manifest), 'files')
final = root / 'software_20261210_02'
v = json.loads((final / 'verification.json').read_text())
assert v['status'] == 'IMPLEMENTED / HOST TESTED / BUILT' and not v['hardware_access']
assert v['historical_profile_blocks_unchanged'] == 23
for path, expected in v['source_sha256'].items():
    assert hashlib.sha256((final / 'source' / path).read_bytes()).hexdigest() == expected
for artifact in v['build']['artifacts']:
    assert hashlib.sha256((final / 'artifacts' / Path(artifact['path']).name).read_bytes()).hexdigest() == artifact['sha256']
print('PASS final204 source inputs, V4 artifacts and software-only verdict; no hardware access')
