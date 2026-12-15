"""Local source/artifact/analysis verification only; no hardware operations."""
from pathlib import Path
import hashlib
import importlib.util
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
assert v['status']=='PASS' and sum(c['argv'][-1:]==['all'] for c in v['commands'])==1
assert all(c['exit_code']==0 and sha(R/c['log'])==c['sha256'] for c in v['commands'])
assert all(sha(R/n)==h for n,h in v['source_sha256'].items())
assert [n for n,h in b['sources'].items() if sha(R/n)!=h]==['firmware/esp32_bridge/main/bridge_trace.c']
for n,a in {**b['raw'],**b['artifacts']}.items():
    p=R/n;assert p.stat().st_size==a['bytes'] and sha(p)==a['sha256'],n
previous=json.loads((R/b['previous_preservation']).read_text())
for n,h in previous['protected_sources'].items():assert sha(R/n)==h,n
for n,a in previous['raw_inputs'].items():
    p=R/n;assert p.stat().st_size==a['bytes'] and sha(p)==a['sha256']
for rec in [*m['profiles'].values(),*m['esp_builds'].values()]:
    for a in rec['artifacts']:
        p=R/a['path'];assert p.stat().st_size==a['bytes'] and sha(p)==a['sha256']
for key in ['parent_manifest','tests','preservation']:
    assert sha(R/m[key]['path'])==m[key]['sha256']
parent=json.loads((R/m['parent_manifest']['path']).read_text())
assert m['profiles']==parent['profiles'] and m['esp_builds']['hand']==parent['esp_builds']['hand']
image=next(a for a in m['esp_builds']['bridge']['artifacts'] if a['path'].endswith('wheelchair_bridge_m4_1.bin'))
assert image['bytes']==808832 and image['sha256']=='ce99b123914aad4f6b8e1d2db81851a69dfd384523ad4add61c40f01fc69dce2'
cfg=(O/'bridge/artifacts/sdkconfig').read_text()
old=(R/next(a['path'] for a in parent['esp_builds']['bridge']['artifacts'] if a['path'].endswith('/sdkconfig'))).read_text()
values=lambda s:dict(re.findall(r'^(CONFIG_\w+)=(.*)$',s,re.M))
assert values(cfg)==values(old) and 'CONFIG_FREERTOS_CHECK_STACKOVERFLOW_CANARY=y' in cfg
symbols=(O/'new_symbols.txt').read_text()
assert re.search(r'\b00001000 b logger_stack\b',symbols)
assert re.search(r'\b000001c8 b logger_record\b',symbols)
assert re.search(r'\b00000064 b logger_line\b',symbols)
assert sha(R/m['rollback']['archive'])==m['rollback']['archive_sha256']
assert subprocess.check_output(['git','rev-parse','demo-hand-interactive-v1^{commit}'],cwd=R,text=True).strip()==m['rollback']['commit']
tests=json.loads((R/m['tests']['path']).read_text())
assert tests['evaluations']==50
for n,h in tests['logs_sha256'].items():assert sha(R/n)==h,n
assert (O/'host_tests.log').read_text().count('PASS first-event trace')==34
assert sha(R/'tools/bridge_first_incident.py')==m['operator_tools']['tools/bridge_first_incident.py']
sys.path.insert(0,str(R/'tools'))
import bridge_first_incident as bt
for n in ['export.log','export_san.log']:
    record=bt.decode(O/n,m['bridge_trace']);assert record['reason']==1 and record['tx_ok']==1
print('PASS local package:50 focused evaluations,one Bridge build808832/ce99b123…69dce2,real4096-byte ELF stack,canary retained.')
print('Exact STM38092/Hand771360/Voice/common/RF/original806384/failed808832/V1/raw retained. No device accessed; NOT FLASHED/HARDWARE-VERIFIED.')
