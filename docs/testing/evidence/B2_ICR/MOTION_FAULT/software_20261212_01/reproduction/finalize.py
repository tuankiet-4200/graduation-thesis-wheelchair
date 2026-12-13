"""Seal current correction artifacts/source/evidence offline. No board APIs."""
from pathlib import Path
import ast,hashlib,json,subprocess
R=Path(__file__).resolve().parents[7];O=Path(__file__).resolve().parent.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
p=O/'final_manifest.json';v=json.loads(p.read_text());before=json.loads((O/'preservation_before.json').read_text())
paths=list(before['inputs'])+['tests/icr_motion/test_fault.c','tests/icr_motion/test_clock_sweep.py','docs/testing/B2_ICR_MOTION_FAULT_CORRECTION.md','docs/testing/B2_ICR_MOTION_FAULT_RETEST_RUNBOOK.md','docs/architecture/IMPLEMENTATION_ROADMAP.md']
v['source_after']={n:sha(R/n) for n in sorted(set(paths))}
for n in paths:
 if n.endswith('.py'):ast.parse((R/n).read_text(),filename=n)
 dst=O/'after'/n;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes((R/n).read_bytes())
(O/'tracked_delta.patch').write_bytes(subprocess.check_output(['git','diff','--binary'],cwd=R))
v['root_cause_certainty'].update({'old_repro_log':'repro_before.txt','old_repro_result':'Motion FEEDBACK7 -> old EXTERNAL14; controls17/starts1/monitor trip0;360ms<440ms','source_clock_contract':'Second Motion evaluation needs evaluation-time age_ms, not refreshed acquisition timestamp'})
v['first_fault_policy']='First downstream B2 fault since initialization; physical off before capture, then PI/Motion/Monitor cleanup; unchanged by subsequent trips or successful K0'
v['tests']={'focused_record':'focused_final_cleanup.json','base_B2':[13,2764],'clock_age_cause_regression_checks':473,'platform_vmoff_checks':20884,'platform_powered_mock_checks':20785,'clock_interleavings_normal_sanitized':1200,'core_regressions':'regressions.json'}
v['preservation']={'original_B2_evidence_files':len(before['protected_evidence_sha256']),'reused_core_files':len(before['reused_core_sha256']),'before_record':'preservation_before.json','config_protocol_encoder_pin_timer_parameters':'unchanged'}
v['hardware_episode_attribution']='Original hidden Motion reason cannot be recovered; strong matching software reproduction, not proof of unique hardware cause/fix'
v['git']={'branch':'develop','head':before['head'],'staged':False,'committed':False,'pushed':False}
v['next_single_step']='Operator runs one corrected FORWARD VM-OFF case with explicit new manifest; return evidence for offline closeout'
v['evidence_files']=[{'path':str(p.relative_to(R)),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(O.rglob('*')) if p.is_file() and p.name not in ['final_manifest.json','integrity_check.txt'] and '__pycache__'not in p.parts]
p.write_text(json.dumps(v,indent=2)+'\n')
print('Sealed',len(v['source_after']),'source/doc inputs;',len(v['evidence_files']),'evidence files; no device access.')
