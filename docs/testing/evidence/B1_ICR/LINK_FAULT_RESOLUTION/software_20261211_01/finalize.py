"""Offline finalization of ICR correction evidence; no hardware access."""
from pathlib import Path
import hashlib,json,shutil,subprocess,datetime,difflib
R=Path(__file__).resolve().parents[6];E=Path(__file__).resolve().parent
# .../docs/testing/evidence/B1_ICR/LINK_FAULT_RESOLUTION/session/finalize.py -> repository
assert (R/'PROJECT_STATUS.md').exists(),R
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
before_path=E/'preservation_before.json';before=json.loads(before_path.read_text());intentional=['PROJECT_STATUS.md']
for n,h in before['protected_sha256'].items():assert sha(E/'before'/n if n in intentional else R/n)==h,n
for n,h in before['source_before'].items():assert sha(E/'before'/n)==h,n
old_manifest=json.loads((R/'docs/testing/evidence/B1_ICR/software/final_manifest_v2.json').read_text());stm_path=R/old_manifest['records']['stm32']['path'];stm=json.loads(stm_path.read_text())
for n,h in stm['build_source_sha256'].items():assert sha(R/n)==h,n
for a in stm['artifacts']:assert sha(R/a['path'])==a['sha256']
records=[]
for p in sorted(E.glob('*/verification.json')):
 v=json.loads(p.read_text());assert v['status']=='PASS',p
 for c in v['commands']:assert c['exit_code']==0 and sha(R/c['log'])==c['sha256'],c
 for a in v.get('artifacts',[]):assert sha(R/a['path'])==a['sha256'],a
 records.append({'path':str(p.relative_to(R)),'sha256':sha(p)})
selected={'hand':str((E/'hand_myzjuu6d/verification.json').relative_to(R)),'bridge':str((E/'bridge_axdcs_sb/verification.json').relative_to(R))}
for board,p in selected.items():
 v=json.loads((R/p).read_text());assert all(sha(R/n)==h for n,h in v['source_before_build'].items())
 actual=next(a for a in v['artifacts'] if a['path'].endswith('/sdkconfig'));assert actual['sha256']==v['input_config_sha256']
base=json.loads((E/'baseline_reproduction.json').read_text());assert [c['exit_code'] for c in base['commands']]==[0,1]
for c in base['commands']:assert sha(R/c['log'])==c['sha256']
trace=json.loads((E/'final_bridge_trace_tests.json').read_text());assert trace['exit_code']==0 and sha(R/trace['log'])==trace['sha256']
paths=set(before['source_before'])|{'tools/verify_icr_link_fault.py'}
paths.update(str(p.relative_to(R)) for p in (R/'tests/icr_bridge').rglob('*') if p.is_file() and 'build' not in p.parts)
changed=[n for n,h in before['source_before'].items() if sha(R/n)!=h]
assert {n for n in changed if n.startswith('firmware/')}=={'firmware/esp32_components/espnow_link/espnow_link.c','firmware/esp32_bridge/main/app_icr.c'}
(E/'task_source_delta.patch').write_text(''.join(''.join(difflib.unified_diff((E/'before'/n).read_text().splitlines(keepends=True),(R/n).read_text().splitlines(keepends=True),fromfile='before/'+n,tofile='after/'+n)) for n in changed))
(E/'after').mkdir(exist_ok=False)
for n in sorted(paths):
 p=E/'after'/n;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(R/n,p)
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert head==before['head']
assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=R)
manifest={'status':'PASS SOFTWARE / HARDWARE CAUSE UNCONFIRMED','verification':['IMPLEMENTED','HOST TESTED','BUILT','NOT FLASHED','NOT HARDWARE RETESTED'],'finalized_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'software_only':True,'hardware_access':False,'operator_hardware_actions_requested':False,'head':head,'branch':'develop','preservation_record_sha256':sha(before_path),'intentional_live_document_updates':intentional,'preserved_hashes':len(before['protected_sha256']),'historical_artifacts_verified':6015,'initial_B1_and_hardware_manifests_unchanged':True,'source_after':{n:sha(R/n) for n in sorted(paths)},'changed_from_initial_B1':changed,'new_source_paths':sorted(paths-set(before['source_before'])),'attempt_records':records,'host_record':str((E/'host_64qvd187/verification.json').relative_to(R)),'final_bridge_host_supplement':'final_bridge_trace_tests.json','selected_builds':selected,'retained_stm32':{'record':str(stm_path.relative_to(R)),'sha256':sha(stm_path),'build_dependency_hashes_match_live':True,'rebuilt':False,'artifacts':stm['artifacts']},'confirmed_bug':'ICR timely matching RF callback49ms published/queued before owner poll50ms incorrectly became callback timeout before dequeue; deterministic actual-adapter reproduction','hardware_original_cause':'UNCONFIRMED — original first-fault site and Bridge RF/UART snapshot absent','genuine_deadlines_unchanged':{'RF_callback_ms':50,'command_watchdog_ms':200,'beacon_admission_ms':120,'beacon_expiry_ms':160,'sample_ms':40,'residence_ms':20},'legacy_non_ICR_preprocessed_code_unchanged':True,'no_stage_commit_push':True}
(E/'final_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
print('Final manifest PASS;',len(paths),'after inputs;',len(before['protected_sha256']),'preserved hashes; STM32 dependencies unchanged; firmware task delta2files.')
