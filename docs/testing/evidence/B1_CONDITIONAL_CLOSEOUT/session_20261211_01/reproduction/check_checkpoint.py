"""Offline source/archive/coverage checks only; no tests/builds/devices."""
from pathlib import Path
import hashlib,json,os,subprocess
R=Path(__file__).resolve().parents[6];O=Path(__file__).resolve().parent.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def paths(*args):return [os.fsdecode(n) for n in subprocess.check_output(['git',*args],cwd=R).split(b'\0') if n]
v=json.loads((O/'archive_inventory.json').read_text());b=json.loads((O/'git_inventory_before.json').read_text())
for n,h in json.loads((O/'functional_and_historical_before.json').read_text()).items():assert sha(R/n)==h,n
tracked=set(paths('ls-files','-z'));visible=set(paths('ls-files','--others','--exclude-standard','-z'))
for r in b['changed_files']:
 n=r['path'];assert n in tracked or n in visible or n in v['files'],'Unclassified original change:'+n
 for_check=R/n;assert for_check.exists(),'Original removed:'+n
for n,r in v['files'].items():assert (R/n).stat().st_size==r['bytes'] and sha(R/n)==r['sha256'],n
prep=json.loads((R/'docs/testing/evidence/B1_ICR/hardware/session_20261211_04_freshness_intent/preparation.json').read_text())
selected=0
for record in prep['records'].values():
 for a in record['artifacts']:
  n=a['path'];assert n in v['files'] and v['files'][n]['sha256']==a['sha256'] and v['files'][n]['bytes']==a['bytes'],n
  selected+=1
assert selected==19
assert not paths('diff','--name-only','--diff-filter=D','-z')
subprocess.run(['git','merge-base','--is-ancestor',b['head'],'HEAD'],cwd=R,check=True)
assert subprocess.check_output(['git','rev-parse','feature/demo-runtime'],cwd=R,text=True).strip()==b['head']
for name in ['AGENTS.md','PROJECT_STATUS.md','docs/architecture/IMPLEMENTATION_ROADMAP.md','docs/testing/B1_ICR_CONDITIONAL_ACCEPTANCE.md','docs/testing/OPERATOR_LED_HARDWARE_WORKFLOW.md','docs/testing/B1_ICR_EVIDENCE_ARCHIVE.md']:
 assert (R/name).is_file()
assert 'FAIL / BLOCKED' in (R/'docs/testing/B1_ICR_FRESHNESS_INTENT_HARDWARE_CLOSEOUT.md').read_text()
result={'conditional_verdict':'B1 Conditional Hardware PASS — Core Hand Control (VM-OFF)',
 'historical_verdict_unchanged':True,'original_visible_changes_classified':len(b['changed_files']),
 'no_original_removed':True,'functional_and_historical_hashes_unchanged':44,
 'archive_payload_originals_match':len(v['files']),'selected_artifacts_configuration_records_match':selected,
 'archive_restore_verification':json.loads((O/'archive_verification.json').read_text()),
 'historical_HEAD_ancestor_and_demo_branch_unchanged':True,
 'new_firmware_change_build_regression_hardware':False,'push':False,
 'next_single_step':'B2 Hand Motor Integration — SOFTWARE-ONLY'}
(O/'checkpoint_verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(result,ensure_ascii=False,indent=2))
