"""Offline candidate assembly. No target/device operations."""
from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[7];S=Path(__file__).resolve().parent.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text())
def check(rec):
 p=R/rec['path'];assert p.stat().st_size==rec['bytes'] and sha(p)==rec['sha256'],p
oldpath=R/'docs/testing/evidence/B2_ICR/COMM_POLICY/software_20261212_01/final_manifest.json';old=read(oldpath)
profiles={}
for name in ['vmoff','powered']:
 p=S/name/'verification.json';v=read(p);assert v['status']=='PASS' and not v['warnings']
 assert all(sha(R/k)==h for k,h in v['source_sha256'].items())
 for rec in v['artifacts']:check(rec)
 assert all(c['exit_code']==0 and sha(R/c['log'])==c['sha256'] for c in v['commands'])
 clone=S/'work'/name/'firmware/stm32_controller/.cproject'
 assert clone.read_text()==(R/'firmware/stm32_controller/.cproject').read_text().replace('parallelizationNumber="optimal"','parallelizationNumber="1"')
 assert v['snapshot']['version']==0xB2000003 and v['snapshot']['words']==88 and v['snapshot']['fields']==old['profiles'][name]['snapshot']['fields']
 profiles[name]={'verification':str(p.relative_to(R)),'profile':v['profile'],'artifacts':v['artifacts'],'snapshot':v['snapshot'],'source_configuration_sha256':v['source_sha256']['firmware/stm32_controller/.cproject'],'effective_build_configuration_sha256':v['isolated_cproject_sha256'],'build_jobs':1,'IDE_heap_limit_MiB':768}
for rec in old['esp_builds'].values():
 for a in rec['artifacts']:check(a)
 v=read(R/rec['verification']);assert all(sha(R/k)==h for k,h in v['source_sha256'].items())
tests=read(S/'tests/verification.json');assert tests['status']=='PASS'
delta=[p for p,h in tests['source_sha256'].items() if sha(R/p)!=h]
assert delta==['tests/icr_motion/test_uart_platform.c']
commands=[c for c in tests['commands'] if c['exit_code']==0]
for c in commands:assert sha(R/c['log'])==c['sha256']
unit=read(S/'uart_platform_final.json');assert unit['exit_code']==0 and sha(R/unit['log'])==unit['sha256'] and all(sha(R/p)==h for p,h in unit['source_sha256'].items())
srdr=read(S/'srdr/selected.json');srdr_result=read(R/srdr['verification']);assert srdr_result['status']=='PASS' and all(c['exit_code']==0 and sha(R/c['log'])==c['sha256'] for c in srdr_result['commands'])
tools=read(S/'operator_helper_tests.json');assert tools['exit_code']==0 and sha(R/tools['log'])==tools['sha256']
selected={'status':'PASS','regression_commands':commands,'attempt_history':str((S/'tests/verification.json').relative_to(R)),'new_uart_final':str((S/'uart_platform_final.json').relative_to(R)),'srdr':srdr['verification'],'tooling':str((S/'operator_helper_tests.json').relative_to(R)),'coverage_note':'Only test_uart_platform.c changed after the full stage, adding queued/partial discard assertions; its entire normal+sanitized 2-profile suite was rerun and supersedes the earlier unit runs. Production inputs and other tests are unchanged. Failed scaffolding/initial test attempts remain preserved.'}
(S/'tests/selected.json').write_text(json.dumps(selected,indent=2)+'\n')
changed=[p for p,rec in read(S/'preservation_before.json').items() if p.startswith('firmware/') and sha(R/p)!=rec['sha256']]
assert changed==['firmware/stm32_controller/ICR/Src/icr_stm32.c'],changed
manifest={'status':'IMPLEMENTED / HOST-TESTED / TARGET-BUILT; corrected STM32 NOT FLASHED / NOT HARDWARE-VERIFIED','classification':{'Implemented':True,'Host-tested':True,'Target-built':True,'Hardware-verified':False},'branch':subprocess.check_output(['git','branch','--show-current'],cwd=R,text=True).strip(),'head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),'hardware_access':False,'scope':'STM32 ICR UART repair only: abort -> SR/DR discard -> queue/parser discard -> checked rearm. TRANSPORT remains hard latched. Policy C, motor/PI/encoder/pins/clocks/baud unchanged.','previous_manifest':{'path':str(oldpath.relative_to(R)),'sha256':sha(oldpath)},'profiles':profiles,'esp_builds':old['esp_builds'],'associated_esp':old['associated_esp'],'ESP_disposition':'RETAIN exact already flashed/full-readback verified candidates; no ESP build/flash/readback in this software task','retained_esp_hardware_evidence':['docs/testing/evidence/B2_ICR/hardware/comm_policy_retest/flash_esp_yvv4layi/','docs/testing/evidence/B2_ICR/hardware/comm_policy_retest/bridge_chunked_readback_slsal78g/'],'schema':old['schema'],'timing_ms':old['timing_ms'],'source_after':{p:sha(R/p) for p in changed},'host_tests':str((S/'tests/selected.json').relative_to(R)),'register_evidence_verification':str((S/'register_evidence_verification.json').relative_to(R)),'resource_policy':{'serial':True,'jobs':1,'IDE_heap_limit_MiB':768,'persistent_workspace':str((S/'work').relative_to(R)),'job_log':str((S/'job_invocations.jsonl').relative_to(R)),'OS_swap_modified':False,'old_artifacts_deleted':False},'root_cause_scope':'Persistent ORE/RXNE0 recovery loop strongly corroborated by register evidence and reproduced on host; original ORE trigger remains unknown. Not all physical communication problems solved.','Policy_C_semantics_changed':False,'physical_error_cause_fixed':False,'full_B2_acceptance':False,'powered_validation':'BLOCKED','MOTOR-STARTUP-01':'OPEN','diagnostic_campaign':'CLOSED; not reopened','next_single_step':'Operator verifies and flashes only corrected STM32 VM-OFF, then accepts restored RX/READY baseline before RIGHT and remaining safety cases'}
assert manifest['branch']=='develop';(S/'final_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
for name,rec in profiles.items():
 a=next(x for x in rec['artifacts'] if x['path'].endswith('.bin'));print(name,a['bytes'],a['sha256'])
print('Manifest',sha(S/'final_manifest.json'))
