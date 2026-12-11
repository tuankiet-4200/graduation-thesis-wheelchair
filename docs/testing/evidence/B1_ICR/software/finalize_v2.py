from pathlib import Path
import hashlib,json,re,shutil,subprocess,datetime
r=Path.cwd();base=r/'docs/testing/evidence/B1_ICR/software'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
records={b:base/n/'verification.json' for b,n in {'hand':'hand_lgoap4tt','bridge':'bridge_n51c9nkz','stm32':'stm32_fh6n4o7q','host':'host_cy7390so'}.items()}
result={'date':'2026-12-11','phase':'B1_ICR','verification':['IMPLEMENTED','HOST TESTED','BUILT','NOT FLASHED','NOT HARDWARE TESTED'],'hardware_access':False,'branch':subprocess.check_output(['git','branch','--show-current'],text=True).strip(),'checkpoint':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),'records':{},'commands':[]}
assert result['branch']=='develop'
assert not subprocess.check_output(['git','diff','--cached','--name-only'])
for board,p in records.items():
 v=json.loads(p.read_text());assert v['status']=='PASS'
 for c in v['commands']: assert c['exit_code']==0 and sha(r/c['log'])==c['sha256']
 for a in v.get('artifacts',[]): assert sha(r/a['path'])==a['sha256']
 result['records'][board]={'path':str(p.relative_to(r)),'sha256':sha(p),'status':v['status'],'artifacts':v.get('artifacts',[]),'configuration':v.get('actual_config',{})}
 if board=='stm32':
  for n,h in v['build_source_sha256'].items(): assert sha(r/n)==h,n
  assert '0 errors, 0 warnings' in (p.parent/'build.txt').read_text()
  result['stm32_build_inputs_match_live_source']=True
  text=(p.parent/'symbols.txt').read_text();assert not re.search(r'\b(?:HAL_TIM_PWM_Start|motion_start|mm_begin|om_update|sf_init|rc_commit|wb_begin|gl_poll)\b',text)
  binfile=next(r/a['path'] for a in v['artifacts'] if a['path'].endswith('.bin'));assert b'ICR_B1_COMMUNICATION_OUTPUT_INHIBITED' in binfile.read_bytes()
 else:
  if board!='host':
   cfg=v['actual_config'];assert cfg['CONFIG_ICR_ENABLED']=='y' and cfg['CONFIG_RF_POLICY_ENABLED']=='y'
   whole=(p.parent/'artifacts/sdkconfig').read_text()
   for option in ('CONFIG_RF_BENCH_ENABLED=y','CONFIG_RF_OBSERVATION_ENABLED=y','CONFIG_HAND_CONTROL_GESTURE_INPUT=y','CONFIG_HAND_CONTROL_BUTTON=y','CONFIG_BRIDGE_UDP_BRINGUP=y','CONFIG_HAND_AP_STA_OBSERVATION=y'):
    assert option not in whole,option
# Final compact live source snapshot, excluding SDK/cache/generated build outputs.
paths=set()
for name in ('firmware/common/icr','firmware/common/protocol','firmware/common/input','firmware/esp32_components/icr','firmware/esp32_components/espnow_link','firmware/esp32_hand/components/mpu6050','firmware/esp32_hand/components/hand_gesture','firmware/esp32_hand/components/hand_control_input','firmware/esp32_hand/components/hand_policy','firmware/stm32_controller/ICR','tests/icr'):
 for p in (r/name).rglob('*'):
  if p.is_file() and not any(x in p.parts for x in ('build','__pycache__')): paths.add(str(p.relative_to(r)))
for board in ('hand','bridge'):
 for name in ('CMakeLists.txt','sdkconfig.defaults','sdkconfig.icr_b1','main/CMakeLists.txt','main/Kconfig.projbuild','main/app_icr.c'): paths.add(f'firmware/esp32_{board}/{name}')
paths.update(('firmware/stm32_controller/.cproject','firmware/stm32_controller/.project','firmware/stm32_controller/STM32F407VETX_FLASH.ld','firmware/stm32_controller/Core/Src/main.c','firmware/stm32_controller/Core/Src/stm32f4xx_it.c','firmware/stm32_controller/Core/Inc/runtime_profile.h','tools/verify_icr_b1.py'))
# Reused RF test fixture files are part of executable host provenance.
paths.update(('tests/hand/test_idf.c','tests/hand/idf_shim.h'))
snapshot=base/'source_snapshot_v2';result['source_snapshot']='source_snapshot_v2';snapshot.mkdir(exist_ok=False)
result['source_sha256']={}
for n in sorted(paths):
 p=r/n;dest=snapshot/n;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest);result['source_sha256'][n]=sha(p)
# Prove old firmware/raw evidence has not changed since preservation.
inv=json.loads((r/'docs/testing/evidence/B1_ICR/preservation/inventory.json').read_text())['files']
protected={n:v for n,v in inv.items() if n.startswith(('docs/testing/evidence/M9','firmware/stm32_controller/build/','firmware/esp32_hand/build/','firmware/esp32_bridge/build/'))}
assert all(sha(r/n)==v['sha256'] for n,v in protected.items())
result['historical_preservation_verified_files']=len(protected)
arc=json.loads((r/'docs/testing/evidence/B1_ICR/preservation/archive.json').read_text());assert sha(r/arc['archive'])==arc['sha256'];result['preservation_archive']=arc
old=subprocess.check_output(['git','show','HEAD:firmware/stm32_controller/.cproject'],text=True);blocks=re.findall(r'<cconfiguration\b.*?</cconfiguration>',old,re.S);cur=(r/'firmware/stm32_controller/.cproject').read_text();assert all(b in cur for b in blocks);result['legacy_profiles_unchanged']=len(blocks)
# Custom code only in generated USER CODE regions; clock/pin/peripheral functions unchanged.
for n in ('firmware/stm32_controller/Core/Src/main.c','firmware/stm32_controller/Core/Src/stm32f4xx_it.c'):
 old=subprocess.check_output(['git','show','HEAD:'+n],text=True);new=(r/n).read_text()
 strip=lambda s: re.sub(r'/\* USER CODE BEGIN (.*?) \*/.*?/\* USER CODE END \1 \*/','',s,flags=re.S)
 assert strip(old)==strip(new),n
result['generated_configuration_outside_user_code_unchanged']=True
changed=subprocess.check_output(['git','diff','--name-only'],text=True).splitlines()
assert not any(any(x in n for x in ('MotionControl/','MotionMonitor/','ObstacleMonitor/','SensorMeasurement/','PIControl/','Encoder/')) for n in changed)
result['git_implementation_staged']=False;result['git_implementation_committed']=False;result['remote_push']=False
arm=next(Path('/opt/st/stm32cubeide_2.2.0/plugins').glob('com.st.stm32cube.ide.mcu.externaltools.gnu-tools-for-stm32.*/tools/bin/arm-none-eabi-gcc'))
xtensa=next((Path.home()/'.espressif/tools/xtensa-esp-elf').glob('*/xtensa-esp-elf/bin/xtensa-esp32-elf-gcc'))
for name,argv in [('host_compiler',['gcc','--version']),('arm_compiler',[str(arm),'--version']),('xtensa_compiler',[str(xtensa),'--version']),('idf_commit',['git','-C',str(Path.home()/'esp/esp-idf'),'rev-parse','HEAD']),('whitespace',['git','diff','--check'])]:
 p=subprocess.run(argv,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);assert p.returncode==0
 log=base/(name+'_v2.txt');log.write_text(p.stdout);result['commands'].append({'argv':argv,'exit_code':p.returncode,'log':str(log.relative_to(r)),'sha256':sha(log)})
result['attempts']=[]
for p in sorted(base.glob('*/verification.json')):
 v=json.loads(p.read_text());status=v.get('status') or ('FAIL' if any(c['exit_code'] for c in v['commands']) else 'INCOMPLETE')
 result['attempts'].append({'record':str(p.relative_to(r)),'status':status,'sha256':sha(p)})
result['warnings']={'stm32':'0 errors, 0 warnings','esp32':'No compiler warnings in selected builds. Existing ESP-IDF Kconfig warning: BTDM_CTRL_CONTROLLER_DEBUG_MODE_1 visible-if unsupported.'}
result['result']='PASS'
(base/'final_manifest_v2.json').write_text(json.dumps(result,indent=2)+'\n')
print('FINAL PASS:',len(paths),'source files;',len(protected),'historical files preserved;',len(blocks),'old profile blocks unchanged')
