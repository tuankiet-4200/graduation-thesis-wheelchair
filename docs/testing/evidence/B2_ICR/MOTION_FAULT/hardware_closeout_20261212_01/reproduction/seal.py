"""Offline closeout preservation/seal only. No build, flash, serial or board APIs."""
from pathlib import Path
import ast,hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[7];O=Path(__file__).resolve().parent.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
before=json.loads((O/'preservation_before.json').read_text());v=json.loads((O/'verification.json').read_text())
assert subprocess.check_output(['git','branch','--show-current'],cwd=R,text=True).strip()=='develop'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==before['head']=='427a7ea2a1d909635b9d1dff4d144895f742d790'
assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=R)
for group in ['protected_evidence_sha256','unchanged_code_sha256']:
 for n,h in before[group].items():assert sha(R/n)==h,n
assert all(v['recomputed_settled_K0_baseline_14_checks'].values()) and v['first_fault_stable']
assert v['first_fault']['first_monitor_trip_ms']-v['first_fault']['first_monitor_start_ms']==440
assert v['last_recorded_state']['icr_fault']==4 and v['last_recorded_state']['faults']==8
assert not v['full_B2_acceptance'] and not v['hardware_episode_original_unique_cause_proven']
docs=['AGENTS.md','PROJECT_STATUS.md','docs/architecture/IMPLEMENTATION_ROADMAP.md','docs/testing/B2_ICR_MOTION_FAULT_CORRECTION.md','docs/testing/B2_ICR_MOTION_FAULT_HARDWARE_RETEST_CLOSEOUT.md','docs/testing/B2_ICR_UART_SESSION_SYNC_LIMITATION.md','docs/testing/B2_ICR_VM_OFF_CONTINUATION_RUNBOOK.md']
for n in docs:
 p=R/n
 for t in re.findall(r'\]\(([^)]+)\)',p.read_text()):
  if '://'not in t and not t.startswith('#'):assert (p.parent/t.split('#')[0]).exists(),(n,t)
for p in (O/'reproduction').glob('*.py'):ast.parse(p.read_text(),filename=str(p))
subprocess.run(['git','diff','--check'],cwd=R,check=True)
summary={'evidence_files_unchanged':len(before['protected_evidence_sha256']),'firmware_test_helper_config_files_unchanged':len(before['unchanged_code_sha256']),'offline_validation':'PASS','targeted_hardware_verdict':v['verdict'],'full_B2_acceptance':False,'post_flash_sync_root_cause':'OPEN/unresolved','board_access_rebuild_flash_reset_commit_push':False,'head':before['head'],'index_empty':True}
(O/'preservation_after.json').write_text(json.dumps(summary,indent=2)+'\n')
(O/'git_status_after.txt').write_text(subprocess.check_output(['git','status','--short'],cwd=R,text=True))
paths=[p for p in O.rglob('*') if p.is_file() and p.name not in ['closeout_inventory.json','closeout_check.txt'] and '__pycache__'not in p.parts]
paths += [R/n for n in docs]
(O/'closeout_inventory.json').write_text(json.dumps({'sha256':{str(p.relative_to(R)):sha(p) for p in sorted(paths)},'excluded':['closeout_inventory.json(self)','closeout_check.txt(stdout)']},indent=2)+'\n')
print(f"PASS offline closeout: {summary['evidence_files_unchanged']} original evidence files and{summary['firmware_test_helper_config_files_unchanged']} code/config inputs unchanged; firmware/readback/raw snapshot verification PASS; recovered baseline14/14; targeted FORWARD440ms PASS, full B2 pending; documentation references/whitespace PASS; HEAD427a7ea2/index unchanged. No board accessed or fault cleared.")
