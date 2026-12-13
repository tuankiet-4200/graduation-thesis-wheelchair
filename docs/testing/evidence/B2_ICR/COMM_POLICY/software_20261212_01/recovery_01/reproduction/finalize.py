"""Validate serial-stage outputs and create the new explicit candidate manifest.
No board APIs. Earlier incomplete/stale attempts remain immutable.
"""
from pathlib import Path
import json,hashlib,subprocess,re
R=Path(__file__).resolve().parents[8];O=Path(__file__).resolve().parent.parent;S=O.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
records={}
for stage in ['tests','vmoff','powered','hand','bridge']:
 p=O/stage/'verification.json';v=json.loads(p.read_text());assert v['status']=='PASS',(stage,v['status'])
 assert all(sha(R/n)==h for n,h in v['source_sha256'].items()),stage
 for a in v.get('artifacts',[]):assert sha(R/a['path'])==a['sha256'] and (R/a['path']).stat().st_size==a['bytes']
 for c in v['commands']:
  if 'sha256'in c:assert sha(R/c['log'])==c['sha256']
 records[stage]=v
# Check only the approved clone concurrency attributes differ; original remains intact.
for stage in ['vmoff','powered']:
 copy=O/'work'/stage/'firmware/stm32_controller/.cproject'
 assert copy.read_text()==(R/'firmware/stm32_controller/.cproject').read_text().replace('parallelizationNumber="optimal"','parallelizationNumber="1"')
 assert not records[stage]['warnings']
# Final selected records contain only successful producing commands; full failed
# setup history remains separately linked, never erased or reclassified.
selected=O/'selected';selected.mkdir(exist_ok=True)
for stage in ['vmoff','powered','hand','bridge']:
 rec=records[stage];producing=[]
 for name in (['build','objcopy','symbols'] if stage in ['vmoff','powered'] else ['configure','build']):
  matching=[c for c in rec['commands'] if c['exit_code']==0 and Path(c['log']).name.endswith('_'+name+'.txt')]
  assert matching,(stage,name);producing.append(matching[-1])
 summary={**rec,'commands':producing,'attempt_history':str((O/stage/'verification.json').relative_to(R)),'failed_setup_commands':[c for c in rec['commands'] if c['exit_code'] not in [0,None]],'status':'PASS'}
 (selected/(stage+'.json')).write_text(json.dumps(summary,indent=2)+'\n')
profiles={stage:{'verification':str((O/'selected'/(stage+'.json')).relative_to(R)),'profile':records[stage]['profile'],'artifacts':records[stage]['artifacts'],'snapshot':records[stage]['snapshot'],'source_configuration_sha256':records[stage]['source_sha256']['firmware/stm32_controller/.cproject'],'effective_build_configuration_sha256':records[stage]['isolated_cproject_sha256'],'build_jobs':1,'IDE_heap_limit_MiB':768} for stage in ['vmoff','powered']}
esp={stage:{'verification':str((O/'selected'/(stage+'.json')).relative_to(R)),'artifacts':records[stage]['artifacts'],'input_config_sha256':records[stage]['input_config_sha256'],'warnings':records[stage]['warnings'],'warning_disposition':records[stage]['warning_disposition'],'build_jobs':1,'SDK':'ESP-IDF5.4.1 / ESP32'} for stage in ['hand','bridge']}
associated={k:next(a for a in rec['artifacts'] if a['path'].endswith('.bin') and not any(x in Path(a['path']).name for x in ['bootloader','partition'])) for k,rec in esp.items()}
for rec in profiles.values():assert rec['snapshot']['version']==0xB2000003 and rec['snapshot']['words']==len(rec['snapshot']['fields'])==88
reused=json.loads((O/'reused_independent_tests.json').read_text());assert all(sha(R/p)==h for p,h in reused['protected_module_files_unchanged'].items())
for c in reused['commands']:assert c['exit_code']==0 and sha(R/c['log'])==c['sha256']
before=json.loads((S/'before.json').read_text())
changes={p:sha(R/p) for p,h in before['inputs'].items() if (R/p).exists() and sha(R/p)!=h}
for p in ['tests/icr/test_comm_policy.c','tests/icr_motion/test_comm_platform.c','tests/test_b2_policy_retest.py','tools/b2_policy_retest.py']:
 changes[p]=sha(R/p)
v={'status':'IMPLEMENTED / HOST-TESTED / TARGET-BUILT; NOT FLASHED / NOT HARDWARE-VERIFIED','classification':{'Implemented':True,'Host-tested':True,'Target-built':True,'Hardware-verified':False},'branch':subprocess.check_output(['git','branch','--show-current'],cwd=R,text=True).strip(),'head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),'hardware_access':False,'profiles':profiles,'esp_builds':esp,'associated_esp':associated,'schema':{'snapshot_version':0xB2000003,'snapshot_words':88,'snapshot_bytes':352,'wire_version':2,'first_downstream_fields_immutable_through_K0':True,'parse_reason_positive_codes':{'1':'COBS recoverable','2':'LENGTH recoverable','3':'CRC recoverable','4':'PARTIAL recoverable','5':'CAPACITY hard','6':'valid-CRC SCHEMA/version hard','7':'INTERNAL hard','unknown':'hard'}},'timing_ms':{'UART_partial':10,'queue_main':20,'sample':40,'publication':20,'STATUS':40,'beacon_admission':120,'beacon_expiry':160,'receive':200,'startup':440},'policy_scope':'STM32 UART error handler only; shared decoder/parser rebuilt on associated ESPs, Bridge/RF hard policy unchanged','resync_semantics':'Stop/revoke/session once; retain pre-error deadlines through revocation; admitted current-session source report including INVALID can resync but never restores motion; release/VALID Neutral/new press required; second error before resync hard-latches; existing fault never auto-clears','source_after':changes,'host_tests':str((O/'tests/verification.json').relative_to(R)),'reused_independent_tests':str((O/'reused_independent_tests.json').relative_to(R)),'operator_tool_tests':str((O/'operator_tests.json').relative_to(R)),'recovery_audit':str((O/'recovery_audit.json').relative_to(R)),'resource_policy':{'serial':True,'jobs':1,'persistent_workspace':str((O/'work').relative_to(R)),'job_log':str((O/'job_invocations.jsonl').relative_to(R)),'OS_swap_modified':False,'old_artifacts_deleted':False},'physical_error_cause_fixed':False,'full_B2_acceptance':False,'powered_validation':'BLOCKED','MOTOR-STARTUP-01':'OPEN','diagnostic_campaign':'CLOSED after Attempt1, never reopened','next_single_step':'Operator accepts candidate and executes VM-OFF production retest runbook; no powered testing'}
assert v['branch']=='develop';(S/'final_manifest.json').write_text(json.dumps(v,indent=2)+'\n')
for name,rec in [(k,next(a for a in val['artifacts'] if a['path'].endswith('.bin'))) for k,val in profiles.items()]+list(associated.items()):print(name,rec['bytes'],rec['sha256'])
print('Manifest',sha(S/'final_manifest.json'))
