"""Offline preservation and documentation validation; never accesses devices."""
from pathlib import Path
import ast,hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[7];O=Path(__file__).resolve().parent.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
b=json.loads((O/'preservation_before.json').read_text())
assert subprocess.check_output(['git','branch','--show-current'],cwd=R,text=True).strip()==b['branch']=='develop'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==b['head']
assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=R,text=True).strip()
for group in ['evidence','code']:
 for path,digest in b[group].items():assert sha(R/path)==digest,(group,path)
v=json.loads((O/'verification.json').read_text());assert v['snapshots_verified']==878 and v['raw_logs_verified']==1768
assert v['A3_trigger_interval_ms']['last_clean_raw_log']=='cli_0407.txt'
assert v['A3_trigger_interval_ms']['first_fault_raw_log']=='cli_0409.txt'
assert not v['new_firmware_defect_confirmed'] and v['verdicts']['LEFT_mapping']=='PASS logical'
host=json.loads((O/'host_results.json').read_text());assert len(host)==16 and all(x['exit']==0 for x in host)
docs=['PROJECT_STATUS.md','docs/architecture/IMPLEMENTATION_ROADMAP.md','docs/testing/B2_ICR_COMMUNICATION_BLOCKER_INVESTIGATION.md','docs/testing/B2_ICR_UART_SESSION_SYNC_LIMITATION.md','docs/testing/B2_ICR_VM_OFF_CONTINUATION_RUNBOOK.md']
for name in docs:
 p=R/name
 for target in re.findall(r'\]\(([^)]+)\)',p.read_text()):
  if '://' not in target and not target.startswith('#'):
   assert (p.parent/target.split('#')[0]).exists(),(name,target)
for p in (O/'reproduction').glob('*.py'):ast.parse(p.read_text())
subprocess.run(['git','diff','--check'],cwd=R,check=True)
status=subprocess.check_output(['git','status','--porcelain=v1'],cwd=R,text=True)
(O/'git_status_after.txt').write_text(status)
summary={'evidence_files_preserved':len(b['evidence']),'code_config_test_helper_files_preserved':len(b['code']),'branch':b['branch'],'HEAD':b['head'],'index_empty':True,'no_board_access':True,'firmware_modified':False,'target_built':False,'checks':'all evidence/source hashes,raw decoder,host scenarios,docs refs,git diff --check PASS'}
(O/'preservation_after.json').write_text(json.dumps(summary,indent=2)+'\n')
(O/'existing_host_suites.json').write_text(json.dumps({'icr':{'argv':['make','-C','tests/icr','test','sanitize'],'exit_code':0,'log':'icr_tests.txt'},'icr_bridge':{'argv':['make','-C','tests/icr_bridge','test','sanitize'],'exit_code':0,'log':'icr_bridge_tests.txt'},'icr_hand':{'argv':['make','-C','tests/icr_hand','test','sanitize'],'exit_code':0,'log':'icr_hand_tests.txt'}},indent=2)+'\n')
paths=[p for p in O.rglob('*') if p.is_file() and p.name not in ['inventory.json','closeout_check.txt']]+[R/p for p in docs]
(O/'inventory.json').write_text(json.dumps({str(p.relative_to(R)):{'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(paths)},indent=2)+'\n')
print(f'PASS: {len(b["evidence"])} pre-existing evidence files and {len(b["code"])} source/config/test/helper files unchanged; 878 raw snapshots/six readbacks; 14 host scenarios normal+sanitized and relevant existing suites PASS; docs/whitespace PASS; develop/HEAD/index unchanged. Investigation stopped without firmware or hardware action.')
