"""Local files/hashes only. No board, serial, flash or reset API."""
from pathlib import Path
import hashlib
import json
import subprocess

O=Path(__file__).resolve().parent
R=O.parents[5]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
b=json.loads((O/'before.json').read_text())
m=json.loads((O/'final_manifest.json').read_text())
changed=[n for n,h in b['source_hashes'].items() if sha(R/n)!=h]
assert sorted(changed)==sorted(b['intended_firmware_changes']),changed
for n,a in {**b['inputs'],**b['artifacts']}.items():
    p=R/n
    assert p.stat().st_size==a['bytes'] and sha(p)==a['sha256'],n
v=json.loads((R/m['profiles']['powered']['verification']).read_text())
assert v['status']=='PASS' and not v['warnings']
assert sum('headless-build.sh' in c['argv'][0] for c in v['commands'])==1
assert all(c['exit_code']==0 and sha(R/c['log'])==c['sha256'] for c in v['commands'])
assert all(sha(R/n)==h for n,h in v['source_sha256'].items())
for board in [*m['profiles'].values(),*m['esp_builds'].values()]:
    for a in board['artifacts']:
        p=R/a['path']
        assert p.stat().st_size==a['bytes'] and sha(p)==a['sha256']
image=next(a for a in v['artifacts'] if a['path'].endswith('.bin'))
assert image['bytes']==38092 and image['sha256']=='1bfef6812cfd4ce18af778609ea82a28e7548d3b69043e16b54783f220e5e647'
for field in ['tests','preservation','parent_manifest','runtime_review']:
    assert sha(R/m[field]['path'])==m[field]['sha256']
parent=json.loads((R/m['parent_manifest']['path']).read_text())
assert m['esp_builds']==parent['esp_builds']
assert sha(R/m['rollback']['archive'])==m['rollback']['archive_sha256']
tag=subprocess.check_output(['git','rev-parse','demo-hand-interactive-v1^{commit}'],cwd=R,text=True).strip()
assert tag==m['rollback']['commit']=='31c3c96371dd50e0e099d04f2bbbbb7df6796c57'
t=json.loads((R/m['tests']['path']).read_text())
assert sha(R/t['log'])==t['sha256'] and t['executions']==76
s=(R/t['log']).read_text()
assert s.count('\nPASS')==76 and 'FAIL' not in s and 'runtime error:' not in s
print('PASS local package:76 host executions,one STM32 build38092; previous evidence/artifacts/V1 archive+tag intact; exactly3 firmware files changed.')
print('NOT FLASHED/HARDWARE-VERIFIED. No device accessed.')
