"""Offline evidence seal/check. Never opens serial, USB, debugger or a board.

Run from any directory. First run seals an inventory; subsequent runs also
validate that inventory. closeout_check.txt is excluded because it captures stdout.
"""
from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[7]
E=Path(__file__).resolve().parent.parent

def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
 return h.hexdigest()
def read(p):return json.loads(p.read_text())
def git(*args):return subprocess.check_output(['git',*args],cwd=R,text=True).strip()

before=read(E/'preservation_before.json');prep=read(E/'preparation.json')
assert git('branch','--show-current')==prep['branch']=='develop'
assert git('rev-parse','HEAD')==prep['head']=='277d4c2808ea805b6dc410d36273b3fb15e14f79'
assert not git('diff','--cached','--name-only')
subprocess.run(['git','diff','--check'],cwd=R,check=True)
protected=before['protected_sha256'];assert len(protected)==11468
for name,expected in protected.items():assert digest(R/name)==expected,name
source=before['source_sha256'];assert len(source)==88
for name,expected in source.items():
 target=E/'PROJECT_STATUS_before.md' if name=='PROJECT_STATUS.md' else R/name
 assert digest(target)==expected,name
assert digest(R/'PROJECT_STATUS.md')!=source['PROJECT_STATUS.md']
assert digest(R/prep['manifest'])==prep['manifest_sha256']
artifacts=0
for record in prep['records'].values():
 for artifact in record['artifacts']:
  p=R/artifact['path'];assert p.stat().st_size==artifact['bytes']
  assert digest(p)==artifact['sha256'],str(p)
  artifacts+=1
for name in ['hand','bridge']:
 assert (E/'logs'/f'flash_{name}.txt').read_text().count('Hash of data verified.')==3
assert digest(E/'raw/stm32_new_readback.bin')=='3350b11a94ee4c5fc87459e479d9f26ce9c00822013ac7bd141ca0120494bf0f'
for name in ['hand','bridge','hand_reconnect','hand_restored']:
 m=read(E/'raw'/f'{name}_console.meta.json')
 assert m.get('ended_utc') and digest(E/'raw'/f'{name}_console.raw')==m['sha256']
bridge=(E/'raw/bridge_console.txt').read_text()
assert 'FIRST_FAULT' not in bridge and 'FIRST_TIMEOUT' not in bridge
v=read(E/'verification.json');assert v['snapshot_count']==5158
assert v['status']=='B1 HARDWARE FAIL / BLOCKED; partial functional PASS'
assert set(v['running_commands'])=={'1','2','3','4'}
snapshots=0
for p in (E/'raw').glob('*.json'):
 s=read(p)
 if 'output_invariant_observed' in s:
  assert s['output_invariant_observed'],p.name;snapshots+=1
assert snapshots==5158
assert v['final']['runtime']['starts']==9 and v['final']['runtime']['authorized']==0
assert read(E/'test_stop.json')['no_more_K0_reset_flash_source_build']
result={'protected_files_checked':len(protected),'protected_files_unchanged':True,
 'source_checkpoint_files_checked':len(source),'source_checkpoint_unchanged':87,
 'intentional_updated_checkpoint':'PROJECT_STATUS.md; original byte-identical copy preserved',
 'selected_artifact_configuration_files_checked':artifacts,'all_selected_hashes_match':True,
 'branch':prep['branch'],'head':prep['head'],'index_empty':True,
 'firmware_source_change':False,'offline_only':True}
after=E/'preservation_after.json'
if after.exists():assert read(after)==result
else:after.write_text(json.dumps(result,indent=2)+'\n')
inventory=E/'closeout_inventory.json'
paths=[p for p in E.rglob('*') if p.is_file() and p.name not in ['closeout_inventory.json','closeout_check.txt'] and '__pycache__' not in p.parts]
paths.extend([R/'PROJECT_STATUS.md',R/'docs/testing/B1_ICR_FRESHNESS_INTENT_HARDWARE_CLOSEOUT.md'])
observed={str(p.relative_to(R)):digest(p) for p in sorted(paths)}
if inventory.exists():assert read(inventory)['sha256']==observed,'Closeout inventory changed'
else:inventory.write_text(json.dumps({'sha256':observed,'exclusions':['closeout_inventory.json (self)','closeout_check.txt (stdout)','__pycache__']},indent=2)+'\n')
print(f'OFFLINE PASS: {len(protected)} historical files unchanged;87/88 checkpoint files unchanged; original PROJECT_STATUS preserved.')
print(f'OFFLINE PASS: {artifacts} selected artifacts/configs full hashes match; ESP write verification and STM32 readback match.')
print(f'OFFLINE PASS:4 captures CLOSED;5158 snapshots inhibit; directions1/2/3/4 observed;{len(observed)} closeout files sealed/checked.')
print('Git:develop HEAD277d4c2808ea805b6dc410d36273b3fb15e14f79; index empty; diff --check PASS; pre-existing dirty workspace preserved.')
print('Hardware verdict remains FAIL/BLOCKED. No device access, firmware edit/build or correction in this offline check.')
