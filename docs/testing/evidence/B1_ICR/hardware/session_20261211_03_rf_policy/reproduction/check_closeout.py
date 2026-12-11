"""Read-only offline integrity check. Never opens any hardware surface."""
from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[7];E=Path(__file__).resolve().parent.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
v=json.loads((E/'preservation_before.json').read_text());inventory=json.loads((E/'closeout_inventory.json').read_text())
for name,h in v['protected_sha256'].items():assert sha(R/name)==h,name
for name,h in v['source_sha256'].items():
 p=E/'PROJECT_STATUS_before.md' if name=='PROJECT_STATUS.md' else R/name
 assert sha(p)==h,name
for name,h in inventory['sha256'].items():assert sha(R/name)==h,name
prep=json.loads((E/'preparation.json').read_text())
assert sha(R/prep['manifest'])==prep['manifest_sha256']
for record in prep['records'].values():
 for artifact in record['artifacts']:assert sha(R/artifact['path'])==artifact['sha256']
for board in ('hand','bridge'):
 meta=json.loads((E/'raw'/(board+'_console.meta.json')).read_text());assert meta['ended_utc'] and 'error' not in meta
 assert sha(E/'raw'/(board+'_console.raw'))==meta['sha256']
assert sha(E/'raw/stm32_identity_readback.bin')=='2632ab35f2b46e12fdf0cfbb2afacdbeaba07b3b6c0acba1bf3c0f22fad9acba'
for p in (E/'logs').glob('*.command.json'):
 c=json.loads(p.read_text());assert c['exit_code']==0 and sha(R/c['log'])==c['sha256'],p
assert subprocess.check_output(['git','branch','--show-current'],cwd=R,text=True).strip()=='develop'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==prep['head']
assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=R)
subprocess.run(['git','diff','--check'],cwd=R,check=True)
print('PASS offline closeout:9258 historical files,80 task-start inputs (PROJECT_STATUS prior copy), selected artifacts/flash logs/readback,636 snapshots, closed consoles, documents and Git HEAD/index preserved. No hardware/source/build action.')
