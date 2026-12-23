"""M10 RF5 isolated sequential builder. No board/serial/flash/reset APIs.
All mutable work is on disk inside this recovery namespace, not tmpfs. Jobs=1.
"""
from pathlib import Path
import argparse,datetime,hashlib,json,os,re,shutil,subprocess,sys,fcntl
R=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
ap=argparse.ArgumentParser();ap.add_argument('stage',choices=['powered','hand','bridge']);ap.add_argument('--out',type=Path,required=True)
ap.add_argument('--hand-demo-ms',type=int,choices=range(4000,30001,1000),default=4000,help='Explicit raised-wheel HAND duration; powered build only, default4000')
ap.add_argument('--hand-interactive-v2',action='store_true',default=True,help='Explicit paired Hand/STM32 natural transition candidate; Bridge image retained')
ap.add_argument("--voice-path-diag",action="store_true",help="Approved diagnostic STM32/Bridge only; record dirty source snapshot")
ap.add_argument("--hand-final",action="store_true",help="Approved manual Neutral/NVS + HAND continuous candidate; Hand or STM32 only")
ap.add_argument('--hand-recalibration',action='store_true',help='Hand-only reviewed dirty-source snapshot; no commit required')
ap.add_argument('--m11',action='store_true',help='Reviewed Android/status-mode extension; retained final diagnostic configuration, no Hand build')
ap.add_argument('--pwm-cap',type=int,choices=(200,300,400,500),help='Explicit M11 STM32 candidate saturation ceiling in permille')
ap.add_argument('--mode-release',action='store_true',help='Reviewed independent released-button mode witness, affected RF5 boards only')
a=ap.parse_args()
if a.mode_release:assert a.hand_final and not a.hand_recalibration, 'Mode-release retains final calibration configuration'
if a.m11:
 assert a.stage in ('bridge','powered') and a.hand_final and a.voice_path_diag
 allowed={'firmware/stm32_controller/SpeedControl/Inc/pi_speed.h','firmware/stm32_controller/ICRMotion/Src/icr_motion.c','firmware/stm32_controller/ICRMotion/Src/icr_motion_hw.c','firmware/common/icr/icr.c','firmware/common/icr/icr.h','firmware/common/icr/icr_lite.c','firmware/esp32_bridge/main/voice_b_lite.c','firmware/esp32_bridge/main/voice_b_lite.h','firmware/esp32_bridge/main/voice_udp_protocol.c','firmware/esp32_bridge/main/voice_udp_protocol.h'}
 if a.mode_release:allowed|={'firmware/common/icr/hand_mode.c','firmware/common/icr/hand_mode.h','firmware/common/icr/hand_rf.c','firmware/common/icr/hand_rf.h','firmware/common/input/triple_click.h','firmware/esp32_hand/main/app_icr.c','firmware/esp32_bridge/main/app_b_lite.c','firmware/esp32_bridge/main/hand_mode_bridge.c','firmware/esp32_bridge/main/hand_mode_bridge.h'}
 changed=set(subprocess.check_output(['git','diff','HEAD','--name-only','--','firmware'],cwd=R,text=True).splitlines())
 assert changed<=allowed, 'Unexpected firmware changes in M11'

if a.pwm_cap is not None:assert a.stage=='powered' and a.m11 and a.hand_final and a.voice_path_diag, 'PWM build only in retained M11 powered configuration'
if a.hand_final:assert a.stage in ("hand","powered","bridge"), "Affected boards only"
if a.hand_demo_ms!=4000 and a.stage!='powered':ap.error('Extended HAND demo duration is powered-STM32-only')
# The synchronized RF5 candidate requires V2 on BOTH ESPs and STM32.
if a.mode_release:
 assert a.stage in ('hand','bridge','powered'), 'Affected boards only'
elif a.hand_recalibration:
 assert a.stage=='hand' and a.hand_final and not a.voice_path_diag, 'Recalibration builds Hand only with retained final config'
 review=R/'docs/testing/evidence/M10_HAND_FINAL/recalibration_correction_20261222_01/receipt.json'
 approved=json.loads(review.read_text())['source_SHA256']
 firmware={n:h for n,h in approved.items() if n.startswith('firmware/')}
 assert len(firmware)==6 and all(n.startswith('firmware/esp32_hand/') and sha(R/n)==h for n,h in firmware.items()), 'Reviewed firmware snapshot changed'
 assert set(subprocess.check_output(['git','diff','HEAD','--name-only','--','firmware'],cwd=R,text=True).splitlines())==set(firmware), 'Unexpected firmware delta'
elif a.voice_path_diag:
 assert a.stage in ['powered','bridge'], 'No Hand build in diagnostic task'
else:
 assert not subprocess.check_output(['git','diff','HEAD','--','firmware'],cwd=R), 'Firmware differs from checkpoint'
O=a.out.resolve();O.mkdir(parents=True,exist_ok=True);assert R in O.parents, 'Evidence output must be inside this repository'
lock=(O/'software_stage.lock').open('a')
try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
except BlockingIOError:raise SystemExit('Another software stage is running; wait, do not parallelize')
D=O/a.stage;D.mkdir(exist_ok=True);W=O/'work'/a.stage
status=D/'verification.json';v=json.loads(status.read_text()) if status.exists() else {'stage':a.stage,'status':'IN PROGRESS','hardware_access':False,'parallelism':1,'commands':[],'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()}

def save():status.write_text(json.dumps(v,indent=2)+'\n')
def resources():
 mem={x.split(':')[0]:int(x.split()[1])*1024 for x in Path('/proc/meminfo').read_text().splitlines() if x.split(':')[0] in ['MemAvailable','SwapFree','MemTotal']}
 return {**mem,'disk_free':shutil.disk_usage(O).free,'utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
if status.exists():
 hist=D/('checkpoint_'+str(len(list(D.glob('checkpoint_*.json')))).zfill(2)+'.json');shutil.copyfile(status,hist)
v['status']='IN PROGRESS';v.pop('error',None)
v['resources_before']=resources();assert v['resources_before']['MemAvailable']>=1500*1024**2,'Wait for RAM; no OS/swap changes'
if a.hand_recalibration:
 v['reviewed_dirty_source_snapshot']=True;v['review_receipt']=str(review.relative_to(R));v['review_receipt_sha256']=sha(review)
assert v['resources_before']['disk_free']>=3*1024**3,'Insufficient disk; do not delete evidence'
# Wrappers force even nested tool invocations to one worker, without touching OS tools.
B=O/'serial_bin';B.mkdir(exist_ok=True)
for tool in ['make','ninja']:
 real=shutil.which(tool);assert real and B not in Path(real).parents
 script="""#!/usr/bin/python3
import os,sys,json,datetime,re
args=[];skip=False
for arg in sys.argv[1:]:
 if skip:
  skip=False
  if arg.isdigit():continue
 if arg in ['-j','--jobs']:skip=True;continue
 if re.fullmatch(r'-j[0-9]+',arg) or arg.startswith('--jobs='):continue
 args.append(arg)
args.insert(0,'-j1')
with open(LOG,'a') as f:f.write(json.dumps({'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'tool':REAL,'argv':args})+'\\n')
os.execv(REAL,[REAL,*args])
""".replace('REAL',repr(real)).replace('LOG',repr(str(O/'job_invocations.jsonl')))
 (B/tool).write_text(script);(B/tool).chmod(0o755)
env={**os.environ,'PATH':str(B)+os.pathsep+os.environ['PATH'],'MAKEFLAGS':'-j1','CMAKE_BUILD_PARALLEL_LEVEL':'1','PYTHONDONTWRITEBYTECODE':'1'}
def run(name,argv):
 idx=len(v['commands']);p=D/f'{idx:02d}_{name}.txt';item={'argv':list(map(str,argv)),'log':str(p.relative_to(R)),'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'exit_code':None}
 v['commands'].append(item);save()
 with p.open('w') as f:c=subprocess.run(item['argv'],cwd=R,stdout=f,stderr=subprocess.STDOUT,env=env)
 item.update(exit_code=c.returncode,sha256=sha(p),ended_utc=datetime.datetime.now(datetime.timezone.utc).isoformat());save();print(a.stage,name,c.returncode,flush=True)
 if c.returncode:raise RuntimeError(str(p)+' failed')
 return p

def source_map(paths):return {str(p.relative_to(R)):sha(p) for root in paths for p in (R/root).rglob('*') if p.is_file() and p.suffix in ['.c','.h'] and 'build'not in p.parts}
try:
 if a.stage=='tests':
  current=source_map(['firmware/common','firmware/esp32_hand/main','firmware/esp32_bridge/main','firmware/esp32_components','tests/icr_lite','firmware/stm32_controller/ICR','firmware/stm32_controller/ICRMotion','firmware/stm32_controller/MotionControl','firmware/stm32_controller/MotionMonitor','firmware/stm32_controller/SpeedControl','tests/icr','tests/icr_motion','tests/icr_hand','tests/icr_bridge']);reuse=v.get('source_sha256')==current;v['source_sha256']=current;save()
  commands=[('lite',['make','-j1','-B','-C','tests/icr_lite','test','sanitize','apps','apps_sanitize','platform','platform_sanitize','backend','backend_sanitize']),('icr',['make','-j1','-B','-C','tests/icr','test','sanitize','policy','policy_sanitize']),('hand',['make','-j1','-B','-C','tests/icr_hand','test','sanitize']),('bridge',['make','-j1','-B','-C','tests/icr_bridge','test','sanitize']),('b2',['make','-j1','-B','-C','tests/icr_motion','test','platform','sanitize','platform_sanitize','comm','comm_sanitize','fault','fault_sanitize'])]
  for name,cmd in commands:
   prior=next((x for x in v['commands'] if x['exit_code']==0 and Path(x['log']).name.endswith('_'+name+'.txt')),None)
   if prior and reuse:continue
   run(name,cmd)
 elif a.stage in ['vmoff','powered']:
  P=W/'firmware/stm32_controller';orig=R/'firmware/stm32_controller'
  if not (W/'prepared.json').exists():
   if not P.exists():
    P.mkdir(parents=True)
    for n in ['Core','Drivers','ICR','ICRMotion','M6Bench','M6EncoderBench','M6DualBench','EncoderSpeed','SpeedControl','MotionControl','MotionMonitor']:shutil.copytree(orig/n,P/n)
    shutil.copytree(R/'firmware/common',P.parent/'common')
    for p in [orig/'.cproject',orig/'.project',*orig.glob('*.ld')]:shutil.copy2(p,P/p.name)
   v['source_sha256']={str(p.relative_to(W)):sha(p) for p in W.rglob('*') if p.is_file()}
   assert all(sha(R/n)==h for n,h in v['source_sha256'].items()),'Incomplete clone differs; preserve it and use a new output namespace'
   config=(P/'.cproject').read_text();assert '<?fileVersion 4.0.0?>' in config
   config=config.replace('parallelizationNumber="optimal"','parallelizationNumber="1"');assert config.count('value="STM32_ICR_MOTION=1"/>')==6
   extra='<listOptionValue builtIn="false" value="ICR_LITE=1"/><listOptionValue builtIn="false" value="STM32_OBSTACLE=0"/>'
   if a.pwm_cap is not None:extra+='<listOptionValue builtIn="false" value="B2_PWM_CAP_PERMILLE='+str(a.pwm_cap)+'"/>';v['pwm_cap_permille']=a.pwm_cap
   if a.hand_final:extra+='<listOptionValue builtIn="false" value="B2_HAND_CONTINUOUS=1"/>'
   if a.voice_path_diag:extra+='<listOptionValue builtIn="false" value="VPD_ENABLED=1"/>'
   if a.hand_interactive_v2:extra+='<listOptionValue builtIn="false" value="ICR_HAND_INTERACTIVE_V2=1"/>'
   if a.hand_demo_ms!=4000:extra+='<listOptionValue builtIn="false" value="B2_HAND_DEMO_MS='+str(a.hand_demo_ms)+'"/>'
   config=config.replace('value="STM32_ICR_MOTION=1"/>','value="STM32_ICR_MOTION=1"/>'+extra);(P/'.cproject').write_text(config)
   v['hand_demo_ms']=a.hand_demo_ms
   v['hand_interactive_v2']=a.hand_interactive_v2
   v['isolated_cproject_sha256']=sha(P/'.cproject');v['configuration_note']='Isolated clone: jobs1, ICR_LITE=1, explicitly selected HAND demo duration; original config untouched'
   (W/'prepared.json').write_text(json.dumps(v['source_sha256'],indent=2)+'\n');save()
  assert all(sha(R/n)==h for n,h in v['source_sha256'].items()),'Source changed; preserve work and use new recovery stage'
  assert v.get('pwm_cap_permille')==a.pwm_cap,'Prepared PWM cap differs; use a new namespace'
  assert v.get('hand_demo_ms',4000)==a.hand_demo_ms,'Prepared HAND duration differs; preserve work/use new namespace'
  assert v.get('hand_interactive_v2',False)==a.hand_interactive_v2,'Prepared HAND behavior differs; preserve work/use new namespace'
  profile='ICR_Motion_VMOff' if a.stage=='vmoff' else 'ICR_Motion_Powered';v['profile']=profile;save()
  ide=Path('/opt/st/stm32cubeide_2.2.0');tool=next((ide/'plugins').glob('com.st.stm32cube.ide.mcu.externaltools.gnu-tools-for-stm32.*/tools/bin'))
  log=run('build',[ide/'headless-build.sh','-no-indexer','-configuration',W/'ide_config_serial','-data',W/'workspace_serial','-import',P,'-build','STM32_GPIO_Register/'+profile,'-vmargs','-Xms64m','-Xmx768m'])
  elf=P/profile/('STM32_GPIO_Register_'+profile+'.elf');assert elf.exists(),'No ELF despite IDE status'
  run('objcopy',[tool/'arm-none-eabi-objcopy','-O','binary',elf,elf.with_suffix('.bin')])
  sym=run('symbols',[tool/'arm-none-eabi-nm',elf]).read_text();defs={x.split()[-1]:int(x.split()[0],16) for x in sym.splitlines() if len(x.split())>=3}
  for n in ['g_b2_snapshot','icr_frame_error','motion_step','mm_update','pi_speed_update']:assert n in defs
  assert not any(n.startswith(('obstacle_','vl53','om_','ge_','gl_','wb_','stm32_runtime_','demo_runtime_')) for n in defs)
  header=(orig/'ICRMotion/Inc/icr_motion_hw.h').read_text();status_fields=header.split('#define B2_STATUS_FIELDS(X)',1)[1].split('#define B2_DECLARE',1)[0];fields=re.findall(r'X\((uint32_t|int32_t),(\w+)\)',status_fields)
  v['snapshot']={'version':int(re.search(r'B2_SNAPSHOT_VERSION\s+UINT32_C\((0x[\da-fA-F]+)\)',header)[1],16),'words':len(fields),'fields':fields,'addresses':{n:defs[n] for n in ['g_b2_snapshot','g_b2_snapshot_request']}}
  if a.hand_interactive_v2:
   diag=header.split('#define B2_HAND_DIAG_FIELDS(Y)',1)[1].split('#define B2_DIAG_DECLARE',1)[0]
   df=re.findall(r'Y\((uint32_t|int32_t),(\w+)\)',diag);assert len(df)==45
   dv=int(re.search(r'B2_HAND_DIAG_VERSION\s+UINT32_C\((0x[\da-fA-F]+)\)',header)[1],16);assert dv==0xB2D20002
   v['hand_diagnostics']={'version':dv,'words':len(df),'fields':df,'address':defs['g_b2_hand_diag'],'same_snapshot_request_ack':True}
  assert v['snapshot']['version']==0xB2000003 and len(fields)==88
  v['warnings']=[x for x in log.read_text().splitlines() if 'warning:'in x or 'error:'in x];assert not v['warnings']
  dest=D/'artifacts';dest.mkdir(exist_ok=True);v['artifacts']=[]
  for p in [elf,elf.with_suffix('.bin'),elf.with_suffix('.map')]:
   q=dest/p.name;shutil.copyfile(p,q);v['artifacts'].append({'path':str(q.relative_to(R)),'bytes':q.stat().st_size,'sha256':sha(q)})
  v['build_directory']=str(elf.parent)
 else:
  board=a.stage;P=W/'firmware'/('esp32_'+board);out=W/'build'
  if not (W/'prepared.json').exists():
   W.mkdir(parents=True)
   for n in ['esp32_hand','esp32_bridge','esp32_components','common']:shutil.copytree(R/'firmware'/n,W/'firmware'/n,ignore=shutil.ignore_patterns('build','__pycache__','.git','sdkconfig.old'))
   v['source_sha256']={str(p.relative_to(W)):sha(p) for p in (W/'firmware').rglob('*') if p.is_file()}
   cfg=R/('docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/'+
       ('two_stage_20261215_01/hand/artifacts/sdkconfig' if board=='hand' else
        'two_stage_faultfix_20261215_01/bridge/artifacts/sdkconfig'))
   out.mkdir();shutil.copyfile(cfg,out/'sdkconfig.base');effective=cfg.read_text()+'\nCONFIG_ICR_LITE=y\n'
   v['approved_config_overrides']={}
   if board=='hand' and 'CONFIG_HAND_GESTURE_FINAL_MOUNT_V2=y' in (P/'sdkconfig.b_lite').read_text().splitlines():
    settings=dict(re.findall(r'^(CONFIG_HAND_GESTURE_(?:ENTER_DEG|NEUTRAL_DEG|NEUTRAL_DWELL_MS))=(\d+)$',(P/'sdkconfig.b_lite').read_text(),re.M))
    assert settings=={'CONFIG_HAND_GESTURE_ENTER_DEG':'14','CONFIG_HAND_GESTURE_NEUTRAL_DEG':'12','CONFIG_HAND_GESTURE_NEUTRAL_DWELL_MS':'40'}
    for key,val in settings.items():
     if re.search(r'^'+key+r'=.*$',effective,re.M):effective=re.sub(r'^'+key+r'=.*$',key+'='+val,effective,flags=re.M)
     else:effective+='\n'+key+'='+val+'\n'
    effective+='\nCONFIG_HAND_GESTURE_FINAL_MOUNT_V2=y\n'
    v['approved_config_overrides']={**settings,'CONFIG_HAND_GESTURE_FINAL_MOUNT_V2':'y'}
   if a.hand_final and board=="hand":
    effective+='\nCONFIG_HAND_MANUAL_CALIBRATION=y\n'
    v['approved_config_overrides']['CONFIG_HAND_MANUAL_CALIBRATION']='y'
   (out/'sdkconfig').write_text(effective);v['input_config_sha256']=sha(cfg);(W/'prepared.json').write_text(json.dumps(v['source_sha256'],indent=2)+'\n');save()
  assert all(sha(R/n)==h for n,h in v['source_sha256'].items())
  prefix=['bash','-c','source "$1/export.sh" >/dev/null && shift && export PATH="$1:$PATH" && shift && exec "$@"','b2-serial-idf',Path.home()/'esp/esp-idf',B]
  if not (out/'build.ninja').exists():
   v['hand_interactive_v2']=a.hand_interactive_v2;save()
   selection=['-DICR_HAND_INTERACTIVE_V2=ON','-DICR_TRIPLE_CLICK=ON','-DCMAKE_C_FLAGS=-fstack-usage']
   if a.voice_path_diag:selection+=['-DVPD_DIAGNOSTICS=ON']
   run('configure',[*prefix,'idf.py','-C',P,'-B',out,'-DSDKCONFIG='+str(out/'sdkconfig'),'-DSDKCONFIG_DEFAULTS='+str(P/'sdkconfig.defaults')+';'+str(P/'sdkconfig.b_lite'),'-DIDF_TARGET=esp32',*selection,'reconfigure'])
  assert v.get('hand_interactive_v2',False)==a.hand_interactive_v2,'Prepared HAND behavior differs; preserve work/use new namespace'
  log=run('build',[*prefix,'ninja','-C',out,'-j1','all'])
  base_values=dict(re.findall(r'^(CONFIG_\w+)=(.*)$',(out/'sdkconfig.base').read_text(),re.M));new_values=dict(re.findall(r'^(CONFIG_\w+)=(.*)$',(out/'sdkconfig').read_text(),re.M));assert new_values.get('CONFIG_ICR_LITE')=='y';expected={**base_values,**v.get('approved_config_overrides',{})};assert all(new_values.get(k)==val for k,val in expected.items()), 'Unapproved existing SDK value changed'
  disabled=re.findall(r'^# (CONFIG_\w+) is not set$',(out/'sdkconfig.base').read_text(),re.M);assert not any(new_values.get(k)=='y' for k in disabled),'Previously disabled SDK value enabled';v['effective_config_sha256']=sha(out/'sdkconfig');elf=next(out.glob('*.elf'))
  v['warnings']=[l for p in [log] for l in p.read_text().splitlines() if 'warning:'in l or 'error:'in l]
  assert all('warning: config BTDM_CTRL_CONTROLLER_DEBUG_MODE_1' in l and 'visible if' in l for l in v['warnings']),v['warnings']
  v['config_delta']={k:{'before':base_values.get(k),'after':new_values.get(k)} for k in sorted(set(base_values)|set(new_values)) if base_values.get(k)!=new_values.get(k)}
  v['warning_disposition']='Existing ESP-IDF5.4.1 BT Kconfig visible-if warning only; no C compiler warning; existing SDK values unchanged except the explicitly recorded approved Hand overrides'
  dest=D/'artifacts';dest.mkdir(exist_ok=True);v['artifacts']=[]
  for p in [elf,elf.with_suffix('.bin'),elf.with_suffix('.map'),out/'sdkconfig',out/'config/sdkconfig.h',out/'flasher_args.json',out/'bootloader/bootloader.bin',out/'partition_table/partition-table.bin']:
   q=dest/str(p.relative_to(out)).replace('/','__');shutil.copyfile(p,q);v['artifacts'].append({'path':str(q.relative_to(R)),'bytes':q.stat().st_size,'sha256':sha(q)})
  v['board']=board;v['build_directory']=str(out)
 assert all(sha(R/n)==h for n,h in v['source_sha256'].items())
 v['hand_final']=a.hand_final;v['voice_path_diag']=a.voice_path_diag;v['builder_sha256']=sha(Path(__file__));v['resources_after']=resources();v['status']='PASS';save();print('PASS stage',a.stage,flush=True)
except BaseException as ex:v['status']='FAIL/INTERRUPTED';v['error']=str(ex);v['resources_after']=resources();save();raise
