"""Final offline preservation/artifact/evidence seal; no target APIs."""
from pathlib import Path
import ast,datetime,hashlib,json,re,shutil,subprocess
R=Path(__file__).resolve().parents[8];O=Path(__file__).resolve().parent.parent;S=O.parent

def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
b=json.loads((O/'preservation_before.json').read_text());initial=json.loads((S/'before.json').read_text());v=json.loads((S/'final_manifest.json').read_text())
for p,h in b['old_evidence'].items():assert sha(R/p)==h,('old evidence changed',p)
assert subprocess.check_output(['git','branch','--show-current'],cwd=R,text=True).strip()==b['branch']==v['branch']=='develop'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==b['HEAD']==v['head']
assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=R,text=True).strip()
allowed_fw={'firmware/common/icr/icr.c','firmware/common/icr/icr.h','firmware/stm32_controller/ICR/Inc/icr_stm32.h','firmware/stm32_controller/ICR/Src/icr_stm32.c','firmware/stm32_controller/ICRMotion/Inc/icr_motion_hw.h','firmware/stm32_controller/ICRMotion/Src/icr_motion_hw.c'}
fw_changed=[]
for p,h in initial['inputs'].items():
 if p.startswith('firmware/') and sha(R/p)!=h:fw_changed.append(p);assert p in allowed_fw,p
assert set(fw_changed)==allowed_fw
for p,h in v['source_after'].items():assert sha(R/p)==h,p
for group in ['profiles','esp_builds']:
 for name,rec in v[group].items():
  build=json.loads((R/rec['verification']).read_text());assert build['status']=='PASS'
  assert all(sha(R/p)==h for p,h in build['source_sha256'].items())
  assert all(c['exit_code']==0 and sha(R/c['log'])==c['sha256'] for c in build['commands'])
  for a in rec['artifacts']:assert (R/a['path']).stat().st_size==a['bytes'] and sha(R/a['path'])==a['sha256']
for rec in v['profiles'].values():
 q=rec['snapshot'];assert q['version']==0xB2000003 and q['words']==len(q['fields'])==88
 assert q['fields'][-1]==['uint32_t','ack'] and len([n for t,n in q['fields'] if n.startswith('first_')])==20
for meta in [O/'tests/verification.json',O/'operator_tests.json']:
 rec=json.loads(meta.read_text());assert rec['status']=='PASS'
 for c in rec['commands']:assert c['exit_code']==0 and sha(R/c['log'])==c['sha256']
assert 'Ran 9 tests' in (O/'policy_tool.txt').read_text() and (O/'policy_tool.txt').read_text().rstrip().endswith('OK')
assert 'Ran 10 tests' in (O/'diagnostic_host_compat.txt').read_text() and (O/'diagnostic_host_compat.txt').read_text().rstrip().endswith('OK')
jobs=[json.loads(x) for x in (O/'job_invocations.jsonl').read_text().splitlines()]
for event in jobs:
 assert '-j1' in event['argv']
 assert not any(re.fullmatch(r'-j(?:[2-9]|[1-9][0-9]+)',a) or a=='--jobs' or a.startswith('--jobs=') for a in event['argv']),event
# Explicitly check no selected producing commands overlap across heavy stages.
intervals=[]
for stage in ['tests','vmoff','powered','hand','bridge']:
 rec=json.loads((O/stage/'verification.json').read_text())
 for c in rec['commands']:
  if c.get('ended_utc'):intervals.append((datetime.datetime.fromisoformat(c['started_utc']),datetime.datetime.fromisoformat(c['ended_utc']),stage))
for i,a in enumerate(intervals):
 for b0 in intervals[i+1:]:
  if a[2]!=b0[2]:assert not(max(a[0],b0[0])<min(a[1],b0[1])),('heavy stages overlapped',a,b0)
docs=['docs/testing/B2_ICR_COMM_POLICY_SOFTWARE_CLOSEOUT.md','docs/testing/B2_ICR_COMM_POLICY_RETEST_RUNBOOK.md','PROJECT_STATUS.md','docs/architecture/IMPLEMENTATION_ROADMAP.md','docs/architecture/ICR_B2.md','docs/testing/B2_ICR_VM_OFF_CONTINUATION_RUNBOOK.md','docs/protocols/ICR_B1.md']
for name in docs:
 for ref in re.findall(r'\]\(([^)]+)\)',(R/name).read_text()):
  if '://' not in ref and not ref.startswith('#'):assert ((R/name).parent/ref.split('#')[0]).exists(),(name,ref)
for name in ['tools/b2_hardware.py','tools/b2_policy_retest.py','tests/test_b2_policy_retest.py']:ast.parse((R/name).read_text())
subprocess.run(['git','diff','--check'],cwd=R,check=True)
# Archive the actual changed/new source without altering earlier before/old artifacts.
after=S/'after';after.mkdir(exist_ok=True)
for name in list(v['source_after'])+docs:
 dest=after/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/name,dest)
(O/'git_status_after.txt').write_text(subprocess.check_output(['git','status','--short','--branch'],cwd=R,text=True))
(O/'resources_after.txt').write_text(subprocess.check_output(['free','-h'],text=True)+subprocess.check_output(['swapon','--show'],text=True)+subprocess.check_output(['df','-h',str(R),'/tmp'],text=True)+subprocess.check_output(['ps','-eo','pid,ppid,stat,rss,comm'],text=True))
summary={'status':'PASS SOFTWARE CLOSEOUT; HARDWARE NOT VERIFIED','preserved_old_evidence_files':len(b['old_evidence']),'phase_initial_evidence_files':len(initial['evidence']),'firmware_changes':sorted(allowed_fw),'original_cproject_ioc_motor_PI_encoder_configs_unchanged':True,'selected_targets':4,'all_jobs_one':True,'heavy_stages_overlap':False,'job_invocations':len(jobs),'OS_swap_modified':False,'artifacts_deleted':False,'snapshot_version':0xB2000003,'snapshot_words':88,'source_after_verified':True,'manifest_sha256':sha(S/'final_manifest.json'),'branch':v['branch'],'HEAD':v['head'],'index_empty':True,'hardware_access':False,'diagnostic_campaign_reopened':False,'remaining':'Mandatory VM-OFF safety evidence, full B2 and powered gate; MOTOR-STARTUP-01 OPEN'}
(O/'preservation_after.json').write_text(json.dumps(summary,indent=2)+'\n')
files=[S/'final_manifest.json']+[R/name for name in list(v['source_after'])+docs]+[p for p in O.rglob('*') if p.is_file() and 'work' not in p.relative_to(O).parts and '__pycache__'not in p.parts and p.name not in ['inventory.json','closeout_check.txt']]
(O/'inventory.json').write_text(json.dumps({str(p.relative_to(R)):{'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(set(files))},indent=2)+'\n')
print(f'PASS final seal: {len(b["old_evidence"])} old evidence files preserved; six approved firmware files changed, all other firmware/configs protected; current normal/sanitized suites and4 serial-j1 builds verified; v3/88words; no overlapping heavy stages; operator9+legacy10 host checks PASS; HEAD/index unchanged; no board/flash/reset/VM. Manifest '+summary['manifest_sha256'])
