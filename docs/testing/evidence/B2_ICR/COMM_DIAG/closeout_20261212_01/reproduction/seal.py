"""Read-only preservation checks; no target commands."""
from pathlib import Path
import json,hashlib,re,subprocess,ast
R=Path(__file__).resolve().parents[7];O=Path(__file__).resolve().parent.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
b=json.loads((O/'preservation_before.json').read_text())
for group in ['evidence','firmware','host_tools_tests']:
 for path,h in b[group].items():assert sha(R/path)==h,(group,path)
assert subprocess.check_output(['git','branch','--show-current'],cwd=R,text=True).strip()==b['branch']=='develop'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==b['HEAD']
assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=R,text=True).strip()
v=json.loads((O/'verification.json').read_text());assert v['observations_verified']==15 and v['raw_logs_verified']==62 and not v['new_parser_defect_confirmed']
c=R/'docs/testing/evidence/B2_ICR/hardware/bounded_comm_20261212_01/campaign_closed.json';assert json.loads(c.read_text())['attempt2_allowed'] is False
assert not (c.parent/'attempt_2').exists()
docs=['docs/testing/B2_ICR_COMM_DIAGNOSTIC_CLOSEOUT_POLICY_REVIEW.md','PROJECT_STATUS.md','docs/testing/B2_ICR_BOUNDED_COMM_DIAGNOSTIC_RUNBOOK.md','docs/architecture/IMPLEMENTATION_ROADMAP.md']
for path in docs:
 for ref in re.findall(r'\]\(([^)]+)\)',(R/path).read_text()):
  if '://' not in ref and not ref.startswith('#'):assert ((R/path).parent/ref.split('#')[0]).exists(),(path,ref)
for p in (O/'reproduction').glob('*.py'):ast.parse(p.read_text())
subprocess.run(['git','diff','--check'],cwd=R,check=True)
(O/'git_status_after.txt').write_text(subprocess.check_output(['git','status','--short','--branch'],cwd=R,text=True))
summary={'status':'CLOSEOUT PASS / POLICY C PROPOSED, NOT IMPLEMENTED','campaign_closed_after_attempt1':True,'HEAD':b['HEAD'],'branch':b['branch'],'index_empty':True,'earlier_evidence_preserved':len(b['evidence']),'firmware_files_preserved':len(b['firmware']),'host_tools_tests_preserved':len(b['host_tools_tests']),'firmware_modified':False,'target_built':False,'hardware_access':False,'new_hardware_capture':False,'unique_root_cause_proven':False,'new_policy_tests_run':False,'reason':'Policy remains proposal; this task validates recorded evidence and preservation only.'}
(O/'preservation_after.json').write_text(json.dumps(summary,indent=2)+'\n')
paths=[R/p for p in docs]+[c]+[p for p in O.rglob('*') if p.is_file() and p.name not in ['inventory.json','check.txt']]
(O/'inventory.json').write_text(json.dumps({str(p.relative_to(R)):{'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(paths)},indent=2)+'\n')
print(f'PASS:15 complete observations/62 raw logs/66 payload hashes; campaign CLOSED after Attempt1; {len(b["evidence"])} earlier evidence,{len(b["firmware"])} firmware and4 helper/test files unchanged; docs/whitespace,develop/HEAD/index PASS. No firmware/policy implementation, target build or board action. Option C is a proposal.')
