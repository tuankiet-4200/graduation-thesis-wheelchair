"""Check checkpoint evidence bytes and source identities; no build/device/Git mutation."""
from pathlib import Path
import hashlib
import json

root = Path(__file__).resolve().parents[2]
evidence = root / 'docs/testing/evidence/M7_4B_MOTION_MONITOR'
manifest = json.loads((evidence / 'manifest.json').read_text())
for item in manifest['files']:
    path = root / item['path']
    assert path.stat().st_size == item['bytes'], item['path']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == item['sha256'], item['path']
a = root / 'docs/testing/evidence/M7_4A_THRESHOLD_REPLAY'
for item in json.loads((a / 'manifest.json').read_text())['files']:
    assert hashlib.sha256((a / item['path']).read_bytes()).hexdigest() == item['sha256']
for trial in json.loads((a / 'sources.json').read_text())['trials']:
    for key in ('raw', 'JSON'):
        assert hashlib.sha256((root / trial[key]).read_bytes()).hexdigest() == trial[key+'_sha256']
print(f"PASS M7.4B evidence: {len(manifest['files'])} source/test/doc/result/log identities; "
      'M7.4A manifest and26 raw/JSON trace pairs unchanged;no hardware verification implied')
