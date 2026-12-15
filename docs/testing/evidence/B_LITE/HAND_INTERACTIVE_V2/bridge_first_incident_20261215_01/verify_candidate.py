"""Local artifact/source/raw verification only. Never contacts boards."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys

O=Path(__file__).resolve().parent
R=O.parents[5]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((O/'final_manifest.json').read_text())
b=json.loads((O/'before.json').read_text())
v=json.loads((O/'bridge/verification.json').read_text())
assert v['status']=='PASS'
assert sum(c['argv'][-1:] == ['all'] for c in v['commands'])==1
assert all(c['exit_code']==0 and sha(R/c['log'])==c['sha256'] for c in v['commands'])
assert all(sha(R/n)==h for n,h in v['source_sha256'].items())
changed=[n for n,h in b['source_hashes'].items() if sha(R/n)!=h]
assert set(changed)=={'firmware/esp32_bridge/main/app_b_lite.c','firmware/esp32_bridge/main/CMakeLists.txt'}
for n,a in {**b['raw_inputs'],**b['artifacts']}.items():
    p=R/n;assert p.stat().st_size==a['bytes'] and sha(p)==a['sha256'],n
for board in [*m['profiles'].values(),*m['esp_builds'].values()]:
    for a in board['artifacts']:
        p=R/a['path'];assert p.stat().st_size==a['bytes'] and sha(p)==a['sha256']
for k in ['tests','preservation','parent_manifest']:
    assert sha(R/m[k]['path'])==m[k]['sha256']
parent=json.loads((R/m['retained_peers']['parent_manifest']).read_text())
assert sha(R/m['retained_peers']['parent_manifest'])==m['retained_peers']['parent_manifest_sha256']
assert m['profiles']==parent['profiles'] and m['esp_builds']['hand']==parent['esp_builds']['hand']
image=next(a for a in m['esp_builds']['bridge']['artifacts'] if a['path'].endswith('wheelchair_bridge_m4_1.bin'))
assert image['bytes']==808832 and image['sha256']=='2da0ad47c131e7739d41661b84a273d83f03f02a41ab08a692fd4462385057d5'
assert sha(R/m['rollback']['archive'])==m['rollback']['archive_sha256']
assert subprocess.check_output(['git','rev-parse','demo-hand-interactive-v1^{commit}'],cwd=R,text=True).strip()==m['rollback']['commit']
tests=json.loads((R/m['tests']['path']).read_text())
for n,h in tests['logs_sha256'].items():assert sha(R/n)==h,n
s=(O/'focused_final.log').read_text();assert s.count('PASS first-event trace')==34 and 'FAIL' not in s
lines=[x for x in (O/'retained.log').read_text().splitlines() if x.startswith('PASS B-Lite actual Bridge')]
assert len(lines)==24 and lines[:8]==lines[8:16]==lines[16:]
header=(R/'firmware/esp32_bridge/main/bridge_trace.h').read_text()
fields=re.findall(r'X\((\w+)\)',header.split('#define BT_FIELDS(X)',1)[1].split('#define BT_DECLARE',1)[0])
assert fields==m['bridge_trace']['fields'] and len(fields)==114
sys.path.insert(0,str(R/'tools'))
import bridge_first_incident as bt
for n in ['export_final.log','export_san_final.log']:
    record=bt.decode(O/n,m['bridge_trace']);assert record['reason']==1 and record['tx_ok']==1
print('PASS local package:one Bridge build808832,67 focused evaluations; exact STM38092/Hand771360/Voice/common/RF/old artifacts/raw/V1 retained.')
print('NOT FLASHED/HARDWARE-VERIFIED; powered HAND BLOCKED. No device accessed.')
