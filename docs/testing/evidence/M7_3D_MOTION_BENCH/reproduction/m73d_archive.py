from pathlib import Path
import subprocess,json,hashlib,shutil,re,struct,sys,xml.etree.ElementTree as ET
R=Path.cwd();W=Path(Path('/tmp/m73d_work_path').read_text());D=R/'docs/testing/evidence/M7_3D_MOTION_BENCH';D.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,j):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(j,indent=2,ensure_ascii=False)+'\n')
def copy(src,rel):
 dst=D/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst);assert sha(src)==sha(dst)
def item(p,root):return {'path':str(p.relative_to(root)),'bytes':p.stat().st_size,'sha256':sha(p)}
# Immutable raw tool attempts, including initial failures/intermediate build runs.
for p in (W/'logs').iterdir():
 if p.is_file():copy(p,'logs/'+p.name)
for name in ['m73d_host_initial.log','m73d_host_second.log','m73d_helper_initial.log']:
 p=Path('/tmp')/name
 if p.is_file():copy(p,'logs/'+name)
for p in [W/'workspace/.metadata/.log',*sorted((W/'workspace/.metadata').glob('.bak_*.log'))]:
 if p.is_file():copy(p,'logs/workspace/'+p.name.replace('.bak_','scanner_previous_').replace('.log','scanner_current.log')if p.name=='.log'else'logs/workspace/'+p.name[1:])
for p in (W/'accepted').rglob('*'):
 if p.is_file():copy(p,Path('approved_pre_D')/p.relative_to(W/'accepted'))
# .gitignore was untouched at entry and is available verbatim from HEAD.
gitignore='firmware/stm32_controller/.gitignore';raw=subprocess.check_output(['git','show','HEAD:'+gitignore]);entry=json.loads((W/'entry.json').read_text());assert hashlib.sha256(raw).hexdigest()==entry[gitignore]
p=D/'approved_pre_D'/gitignore;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
allowed=['PROJECT_STATUS.md','docs/design/M7_3_DIFFERENTIAL_DRIVE_ODOMETRY_DESIGN.md','firmware/stm32_controller/.cproject',gitignore]+[str(p.relative_to(W/'accepted'))for p in (W/'accepted/tests').rglob('*.py')]
assert len(allowed)==12
preserved=[]
for p,h in entry.items():
 if p in allowed:
  assert sha(D/'approved_pre_D'/p)==h,p
 else:
  assert (R/p).is_file()and sha(R/p)==h,p
  preserved.append({'path':p,'sha256':h})
art=json.loads((W/'artifacts.json').read_text());protected=json.loads((W/'protected.json').read_text())
for r in art:assert sha(R/r['path'])==r['sha256'] and (R/r['path']).stat().st_size==r['bytes']
for r in protected:assert sha(Path(r['protected_copy']))==r['sha256']
assert subprocess.check_output(['git','ls-files','--stage','-z'])==(W/'entry_index.z').read_bytes()
assert not subprocess.check_output(['git','diff','--cached','--name-only'])
save(D/'preservation.json',{'entry_file_count':len(entry),'preserved_file_count':len(preserved),'preserved_entry_files':preserved,'allowed_updates':allowed,'approved_copy_prefix':'approved_pre_D','artifacts_unchanged':len(art),'protected_ELF_BIN_count':len(protected),'protected_bytes':sum(r['bytes']for r in protected),'IDE_bytes':(R/'firmware/stm32_controller/.settings/language.settings.xml').stat().st_size,'IDE_sha256':sha(R/'firmware/stm32_controller/.settings/language.settings.xml'),'index_sha256':hashlib.sha256((W/'entry_index.z').read_bytes()).hexdigest(),'index_unchanged':True,'staged_diff_empty':True})
save(D/'artifact_manifest.json',art);save(D/'protected_artifacts.json',protected)
records=[];latest={}
for p in W.glob('*.json'):
 j=json.loads(p.read_text())
 if not isinstance(j,dict)or not all(k in j for k in ('suite','target','attempt','log','exit_code')):continue
 r=j.copy();src=Path(r['log']);assert sha(src)==r['log_sha256'];r['archive_log']='logs/'+src.name
 text=src.read_text();r['printed_checks']=[int(m.replace(',',''))for m in re.findall(r'(?<![\d,])([\d,]+)\s+checks\b',text)];r['sanitizer_compile_flags']=sorted(set(re.findall(r'-fsanitize=[a-zA-Z0-9_,-]+',text)));r['Python_unittest_cases']=[int(m)for m in re.findall(r'Ran (\d+) tests? in',text)]
 r['execution_context']='outside sandbox (loopback/LSan permitted)'if r['suite']=='ap_coexist'and r['attempt']==2 or r['suite']=='voice_udp'and(r['target']=='sanitize'or r['attempt']==2)else'workspace sandbox'
 records.append(r);key=r['suite']+'/'+r['target']
 if key not in latest or latest[key]['attempt']<r['attempt']:latest[key]=r
assert len(latest)==68 and len({r['suite']for r in latest.values()})==34 and all(r['exit_code']==0 for r in latest.values())
# Collect actual counts, not sum of repeated/failed attempts.
new={}
for target in ['test','sanitize']:
 r=latest['motion_bench/'+target];text=(D/r['archive_log']).read_text();counts=[int(v)for v in re.findall(r'PASS M73 integrated .*?: (\d+) checks',text)]
 assert counts==[26786,22535,507,507,507,507];assert r['Python_unittest_cases']==[12]
 new[target]={'six_variant_checks':counts,'C_checks_sum':sum(counts),'offline_Python_tests':12,'C_sanitizers':['address','undefined','float-cast-overflow']if target=='sanitize'else[]}
save(D/'test_results.json',{'suite_count':34,'regression_suite_count':33,'latest_target_count':68,'latest':latest,'all_recorded_attempts':sorted(records,key=lambda x:(x['suite'],x['target'],x['attempt'])),'all_final_exit_zero':True,'new_motion_suite':new,'counts_note':'Printed counts are actual log lines;do not add repeated attempts or infer Python is C-sanitized. Initial fixture and sandbox failures retained.'})
for p in W.glob('build_*_*.json'):copy(p,p.name)
copy(W/'build_report.json','build_report.json')
report=json.loads((W/'build_report.json').read_text());assert report['profile_count']==21 and report['existing19_loadable_MATCH']
commands=[]
for p in sorted(W.glob('build_command_*.json')):
 n=int(p.stem.split('_')[-1]);out=json.loads((W/f'build_exit_{n}.json').read_text());text=(W/out['log']).read_text();built=re.findall(r'\*\*\*\* Build of configuration (.*?) for project',text)
 assert out['exit_code']==0 and not re.search(r'(?im)^.*(?:warning:|error:)',text)
 summary=re.findall(r'Build Finished\. (\d+) errors, (\d+) warnings',text);assert summary and all(e==w=='0'for e,w in summary)
 assert set(out['profiles'])<=set(built),(out['profiles'],built)
 commands.append({'attempt':n,'command':json.loads(p.read_text()),**out,'build_sections':built,'successful_summaries':len(summary),'compiler_errors':0,'compiler_warnings':0})
# Canonical .cproject matches isolated final build despite one blank-line whitespace cleanup.
a=ET.canonicalize(ET.tostring(ET.parse(R/'firmware/stm32_controller/.cproject').getroot()).decode(),strip_text=True);b=ET.canonicalize(ET.tostring(ET.parse(W/'source/firmware/stm32_controller/.cproject').getroot()).decode(),strip_text=True);assert a==b
save(D/'build_attempts.json',{'attempts':commands,'final_old19_from_attempt':1,'final_new2_from_attempt':3,'all21_canonical_configs_match_built_copy':True,'compiler_linker_status':'PASS0errors0warnings','background_scanner_status':'Non-blocking Eclipse language-settings Unhandled option exceptions, inherited cloned MCU option IDs including M72/M73. Raw workspace logs preserved. Not a compiler error;not silently repaired.','toolchain':'STM32CubeIDE2.2.0;ARM GNU14.3.1','static_RAM_bytes':88840,'reserved_heap_stack_bytes':1536,'SRAM_budget_bytes':131072,'SRAM_after_static_plus_reservation':40696,'FLASH_budget_bytes':524288,'CCM_budget_bytes_unused':65536,'recorder_bytes':81808,'WCET_peak_stack_measured':False})
for p in W.glob('inspect_*.json'):copy(p,p.name)
for p in W.glob('decoded_*.json'):copy(p,p.name)
fixtures=[]
for p in (R/'tests/motion_bench/build').glob('*.bin'):
 if p.name not in ('logic_status.bin','logic_trace.bin','powered_status.bin','powered_trace.bin'):continue
 fixtures.append({**item(p,R),'hex':p.read_bytes().hex(),'scope':'C fake-HAL fixture,NOT hardware RAM acquisition'})
save(D/'fake_HAL_wire_fixtures.json',{'fixtures':fixtures})
sys.path.insert(0,str(R/'tools'));import m73_motion as helper
def layout(names,formats,start=0):
 out=[];offset=start
 for name,f in zip(names,formats):out.append({'name':name,'offset':offset,'bytes':struct.calcsize('<'+f),'format':f});offset+=struct.calcsize('<'+f)
 assert len(names)==len(formats)
 return out
save(D/'abi.json',{'version':'0x00070301','endianness':'little','status_bytes':464,'record_bytes':272,'wheel_bytes':72,'geometry_bytes':64,'mailbox_bytes':24,'trace_header_bytes':208,'trace_capacity':300,'trace_bytes':81808,'status_header':layout(helper.HEADER,['I']*32),'status_geometry_offset':128,'status_record_offset':192,'record':layout(helper.RECORD,['I']*18+['d']*7),'record_wheel_offsets':[128,200],'wheel':layout(helper.WHEEL,['q']*2+['f']*4+['i']*2+['I']*6+['d']),'geometry':layout(helper.GEOMETRY,['d']*4+['I']*8),'mailbox':layout('stop request duration_ms binding revoke trace_ack'.split(),['I']*6),'trace_header':layout(helper.TRACE_HEADER,['I']*32),'trace_geometry_offset':128,'trace_gains_offset':192,'trace_records_offset':208,'coherence':'Frozen cookie+stable even publish_seq;live SWD not atomic;completed trace header stable,save original bytes before ACK/reuse'})
# Audit scripts captured verbatim for command reproducibility;not automatically executed by verifier.
for name in ['entry','build','compare','run_tests','docs','archive']:
 p=Path('/tmp')/('m73d_'+name+'.py')
 if p.exists():copy(p,'reproduction/'+p.name)
(D/'README.md').write_text('''# M7.3D verification archive

CODE/HOST/BUILD VERIFIED only,08/12/2026. No hardware access. Raw host/build logs
retain failed/intermediate attempts; `test_results.json` selects final PASS targets.
`build_report.json` compares all19 old BINs and records final2 new symbols/resources.
`build_attempts.json` discloses non-blocking Eclipse scanner exceptions separately
from compiler/linker0/0. No historical tested ELF is replaced by rebuilt debug ELF.

`preservation.json` covers entry files, approved pre-D copies, empty unchanged index
and IDE identity. `artifact_manifest.json` covers173 working original artifacts;
`protected_artifacts.json` records72 protected pre-build byte copies (temporary
backup paths may later disappear;original working artifacts/historical evidence
remain authoritative). New fixture hex is fake-HAL data, not hardware evidence.

Old BC manifests/reports are immutable historical records. Authorized D changes to
status/design/eight isolation checkers/profile configuration do not retroactively
match BC's live-source manifest; original bytes are under approved_pre_D. All8
accepted MotionControl files, old C/H,19 profile blocks and historical evidence
remain unchanged. No broad ignore/whitespace exception is introduced.

Run `python3 docs/testing/evidence/M7_3D_MOTION_BENCH/verify.py` offline. It hashes
files, checks recorded results and configuration identities; it does not run builds,
regression executables, hardware helpers, flash or Git mutations. Reproduction
scripts document actual commands, temporary paths and their limited lifetime.
''')
# Source bundle contains new integration/tests/helper, eight accepted core files,
# narrowed checker changes and current docs/config;never includes generated builds.
paths=['PROJECT_STATUS.md','docs/design/M7_3_DIFFERENTIAL_DRIVE_ODOMETRY_DESIGN.md','docs/testing/M7_3D_MOTION_BENCH_INTEGRATION.md','docs/testing/M7_3D_MOTION_HARDWARE_RUNBOOK.md','firmware/stm32_controller/.cproject','firmware/stm32_controller/.gitignore','tools/m73_motion.py']
paths+=allowed[4:]
for folder in ['firmware/stm32_controller/M73MotionBench','firmware/stm32_controller/MotionControl','tests/motion_bench']:
 for p in (R/folder).rglob('*'):
  if p.is_file()and not any(k in p.parts for k in ('build','__pycache__')):paths.append(str(p.relative_to(R)))
paths=sorted(set(paths));save(D/'source_manifest.json',{'scope':'Current M7.3D reviewed source/test/config/document bundle;not hardware-tested','files':[item(R/p,R)for p in paths],'file_count':len(paths)})
save(D/'verification.json',{'classification':'M7.3D — CODE/HOST/BUILD VERIFIED','review_gate':'M7.3D integration review pending;M7.3E NOT STARTED','branch':'feature/demo-runtime','HEAD':'9294c9953d1175d6d5cd53c6bac09caa99a1455a','host_suites_PASS':34,'host_targets_PASS':68,'new_C_checks_each_target':51349,'new_offline_Python_cases_each_target':12,'profile_builds_PASS':21,'existing19_loadable_identity':True,'accepted_core_files_unchanged':8,'working_artifacts_unchanged':173,'protected_ELF_BIN_count':72,'historical_evidence_unchanged':True,'index_unchanged_empty_diff':True,'IDE_unchanged_unstaged':True,'geometry':{'powered':'Missing track;default geometry gate closed;all ARM rejected','logic':'Synthetic0.172m only','diameter_CPR':'Nominal0.043m/1400;not new physical calibration'},'hardware_access':False,'flash_reset_halt_motor_command':False,'hardware_PASS_claim':False,'stage_commit_push':False,'M73E_M74_started':False,'limits':['Gen9 intermittent startup failure','A/B startup timing mismatch','unresolved startup root cause','Gen12 late count discrepancy','missing complete bounded startup/no-motion/persistent mismatch detection','unverified source dynamics and loaded tracking','unverified physical geometry calibration','unverified ground motion and trajectory accuracy','pending production integration','unmeasured target WCET/peak stack','non-blocking inherited Eclipse scanner exceptions'],'reports':['test_results.json','build_report.json','build_attempts.json','artifact_manifest.json','protected_artifacts.json','preservation.json','source_manifest.json','abi.json','inspect_logic.json','inspect_powered.json'],'notes':'No powered ground authorization;geometry/source/time/stack evidence still required. No accepted core defect discovered.'})
print('Archive generated',D,'sources',len(paths),'preserved',len(preserved),'host results',len(latest))
