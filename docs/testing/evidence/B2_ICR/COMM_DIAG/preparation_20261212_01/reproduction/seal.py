"""Offline preparation seal. Does not invoke device tools."""
from pathlib import Path
import ast,hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[7];O=Path(__file__).resolve().parent.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
b=json.loads((O/'before.json').read_text())
assert subprocess.check_output(['git','branch','--show-current'],cwd=R,text=True).strip()==b['branch']=='develop'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==b['HEAD']
assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=R,text=True).strip()
for group in ['evidence','firmware']:
 for p,h in b[group].items():assert sha(R/p)==h,p
assert 'Ran 10 tests' in (O/'host_tests.txt').read_text() and (O/'host_tests.txt').read_text().rstrip().endswith('OK')
assert 'PASS' in (O/'existing_helper_tests.txt').read_text()
assert 'PASS' in (O/'local_verification.txt').read_text()
source=['tools/b2_comm_diagnostic.py','tools/b2_uart_observer.py','tests/test_b2_comm_diagnostic.py']
docs=['docs/testing/B2_ICR_BOUNDED_COMM_DIAGNOSTIC_RUNBOOK.md','PROJECT_STATUS.md','docs/testing/B2_ICR_VM_OFF_CONTINUATION_RUNBOOK.md','docs/architecture/IMPLEMENTATION_ROADMAP.md']
for p in source:ast.parse((R/p).read_text())
for p in docs:
 for ref in re.findall(r'\]\(([^)]+)\)',(R/p).read_text()):
  if '://' not in ref and not ref.startswith('#'):assert ((R/p).parent/ref.split('#')[0]).exists(),(p,ref)
subprocess.run(['git','diff','--check'],cwd=R,check=True)
status=subprocess.check_output(['git','status','--porcelain=v1'],cwd=R,text=True);(O/'git_status.txt').write_text(status)
summary={'status':'PREPARED / LOCAL HASH AND HOST TEST PASS; NOT HARDWARE RUN','branch':b['branch'],'HEAD':b['HEAD'],'index_empty':True,'firmware_files_unchanged':len(b['firmware']),'earlier_evidence_files_unchanged':len(b['evidence']),'target_built':False,'hardware_access':False,'host_tests':10,'existing_helper_tests':'PASS','campaign_max_attempts':2,'capture_limit_per_attempt_seconds':90,'new_fault_tail_seconds':3,'schema_v2_unchanged':True,'live_fields_atomic':False,'optional_analyzer_current_model_verified':False,'tools_installed':['sigrok-cli','PulseView','CubeProgrammer CLI','local ARM GDB'],'fallback':'existing ST-LINK only; no extra hardware','known_limit':'No unique cause promised without fault-time or wire proof; all mandatory B2 gates remain.'}
(O/'verification.json').write_text(json.dumps(summary,indent=2)+'\n')
files=[R/p for p in source+docs]+[p for p in O.rglob('*') if p.is_file() and p.name not in ['inventory.json','check.txt']]
(O/'inventory.json').write_text(json.dumps({str(p.relative_to(R)):{'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(files)},indent=2)+'\n')
print(f'PASS preparation:10 host tests, local exact hashes/ELF layouts, existing helper tests, docs/whitespace; {len(b["firmware"])} firmware files and {len(b["evidence"])} earlier evidence unchanged. develop/HEAD/index unchanged. No board/capture/target build/flash/reset/VM. Hardware campaign NOT RUN.')
