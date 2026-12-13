"""Offline finalization only. Never executes a device tool/build/test."""
from pathlib import Path
import ast,hashlib,json,subprocess,re
R=Path(__file__).resolve().parents[6];B=Path(__file__).resolve().parent.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
p=B/'final_manifest.json';v=json.loads(p.read_text());baseline=json.loads((B/'baseline.json').read_text())
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==baseline['head']
paths=subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','-z'],cwd=R).decode().split('\0')
selected=[n for n in paths if n and (n.startswith(('firmware/','tests/','tools/')) or n in ['AGENTS.md','PROJECT_STATUS.md','docs/architecture/IMPLEMENTATION_ROADMAP.md','docs/architecture/ICR_B2.md','docs/testing/B2_ICR_SOFTWARE_CLOSEOUT.md','docs/testing/B2_ICR_HARDWARE_RUNBOOK.md'])]
# Only changed/new live source/test/tools/docs plus protected relevant baseline.
changed=set(subprocess.check_output(['git','diff','--name-only'],cwd=R,text=True).splitlines())
untracked=set(subprocess.check_output(['git','ls-files','--others','--exclude-standard'],cwd=R,text=True).splitlines())
selected=sorted(set(n for n in selected if n in changed|untracked)|set(baseline['input_sha256']))
v['source_after']={n:sha(R/n) for n in selected}
for n in selected:
 if n.endswith('.py'):ast.parse((R/n).read_text(),filename=n)
source=B/'source_snapshot'
for n in selected:
 q=source/n;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes((R/n).read_bytes())
(B/'source_changes.patch').write_bytes(subprocess.check_output(['git','diff','--binary'],cwd=R))
# Untracked source/tests/docs are preserved separately under source_snapshot.
v['software_only']=True;v['flashed']=False;v['hardware_tested']=False
v['integration_verified']='Host only: actual UART/controller/driver sources with fake HAL; not physical integration'
v['completed_local_date']='2026-12-12'
v['host_results']={
 'b2_final':json.loads((B/'host_final_b2.json').read_text()),
 'b2_cases_checks':[13,2764],'platform_vmoff_checks':21176,'platform_powered_mock_checks':21077,
 'core_regression':'host_t639dcsd/verification.json',
 'ICR_Hand_Bridge_regression':'host_f7gcc2sw/verification.json commands icr/icr_hand/icr_bridge exit0; subsequent obsolete21-profile wrapper failed',
 'normal_ASan_UBSan':'PASS focused binaries; historical wrapper failure explicitly retained'}
v['failed_attempts']={
 'host_initial.txt':'test indentation warning promoted to error; fixed braces/line separation',
 'host_attempt02.txt':'fixture incorrectly expected nonzero duty at perfect zero PI error; corrected fixture below target',
 'host_attempt03.txt':'fixture rewrote delta under duplicate acquisition ID; odometry correctly failed closed',
 'host_attempt04.txt':'same fixture issue before correction',
 'vmoff_s4glq5d6':'profile missing existing M6Bench HAL TIM vendor include/source; corrected profile only',
 'host_f7gcc2sw':'historical M7 wrapper asserts21 profiles, stale at B1 baseline; actual focused normal/sanitized binaries PASS in subsequent core run'}
v['selected_builds']={n:p['verification'] for n,p in v['profiles'].items()}
v['git']={'branch':'develop','head':baseline['head'],'index_empty':not bool(subprocess.check_output(['git','diff','--cached','--name-only'],cwd=R)),'committed':False,'pushed':False}
v['remaining_open']=['MOTOR-STARTUP-01','B1 pending-intent revocation/early timeout cause','Bridge active reset PARTIAL','STM32 active reset NOT RUN','RF callback late/missing recovery not fully verified','physical STOP latency/powered integration unverified']
v['next_operator_action']='Begin B2 Stage A VM-OFF using runbook, physical preparation and exact identities first'
v['evidence_files']=[{'path':str(p.relative_to(R)),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(B.rglob('*')) if p.is_file() and p.name not in ['final_manifest.json','integrity_check.txt'] and '__pycache__'not in p.parts]
p.write_text(json.dumps(v,indent=2)+'\n')
print('Finalized',len(selected),'source/doc inputs;',len(v['evidence_files']),'evidence files; failed attempts preserved; no board/build/test actions.')
