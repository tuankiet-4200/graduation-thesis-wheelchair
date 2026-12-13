"""Read-only correction/preservation check; no builds/tests/devices."""
from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[7];O=Path(__file__).resolve().parent.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
v=json.loads((O/'final_manifest.json').read_text());before=json.loads((O/'preservation_before.json').read_text())
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==before['head']==v['head']
assert subprocess.check_output(['git','branch','--show-current'],cwd=R,text=True).strip()=='develop'
assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=R)
for n,h in before['protected_evidence_sha256'].items():assert sha(R/n)==h,n
for n,h in before['reused_core_sha256'].items():assert sha(R/n)==h,n
old=json.loads((R/'docs/testing/evidence/B2_ICR/software_20261211_01/final_manifest.json').read_text())
for n,h in old['source_after'].items():
 if n.startswith('firmware/') and not n.startswith('firmware/stm32_controller/ICRMotion/'):
  assert sha(R/n)==h,n
for n,h in v['source_after'].items():assert sha(R/n)==h,n
for name,p in v['profiles'].items():
 b=json.loads((R/p['verification']).read_text());assert b['status']=='PASS' and b['warnings']==[]
 assert b['snapshot']['version']==0xB2000002 and b['snapshot']['words']==78
 for n,h in b['source_sha256'].items():assert sha(R/n)==h,n
 for a in p['artifacts']:assert sha(R/a['path'])==a['sha256'] and (R/a['path']).stat().st_size==a['bytes'],a['path']
for a in v['evidence_files']:assert sha(R/a['path'])==a['sha256'],a['path']
for a in v['retained_esp'].values():assert sha(R/a['path'])==a['sha256']
assert json.loads((O/'focused_final_cleanup.json').read_text())['exit_code']==0
assert all(x['exit_code']==0 for x in json.loads((O/'regressions.json').read_text()))
subprocess.run(['git','diff','--check'],cwd=R,check=True)
print(f"PASS correction: {len(before['protected_evidence_sha256'])} original B2 evidence files and{len(before['reused_core_sha256'])} reused core files unchanged; source/config/pin/protocol preservation; focused normal/sanitized tests and2 target identities/schema2 hashes; HEAD427a7ea2/index unchanged. No board accessed.")
