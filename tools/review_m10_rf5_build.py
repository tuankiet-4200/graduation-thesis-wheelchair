"""Offline post-link identity/config/usage review; never opens a device."""
from pathlib import Path
import hashlib,json,subprocess,re,shlex,datetime
R=Path(__file__).resolve().parents[1];O=R/'docs/testing/evidence/M10_RF5/build_20261217_02'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(argv,path):
 p=subprocess.run(list(map(str,argv)),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=True);path.write_bytes(p.stdout);return p.stdout.decode(errors='replace')
def git(*a):return subprocess.check_output(['git',*a],cwd=R,text=True).strip()
HEAD=git('rev-parse','HEAD');boards={};usage={}
for role,location in [('hand',O/'hand'),('bridge',R/'docs/testing/evidence/M10_RF5/build_20261217_01/bridge'),('stm32',O/'powered')]:
 v=json.loads((location/'verification.json').read_text());assert v['status']=='PASS';build=Path(v['build_directory']);art=v['artifacts']
 for a in art:assert sha(R/a['path'])==a['sha256'],a['path']
 cfg={};compiled=[];commands=[]
 if role!='stm32':
  db=json.loads((build/'compile_commands.json').read_text())
  local=[x for x in db if '/work/'+role+'/firmware/' in x['file']]
  for x in local:
   p=Path(x['file']);name='firmware/'+str(p).split('/firmware/',1)[1]
   assert p.read_bytes()==subprocess.check_output(['git','show',HEAD+':'+name],cwd=R),name
   compiled.append(dict(path=name,sha256=sha(p),command=x['command']))
  app=next(x for x in local if x['file'].endswith('/main/'+('app_icr.c' if role=='hand' else 'app_b_lite.c')))
  for flag in ['-DHAND_MODE_TRIPLE_CLICK=1','-DHAND_RF_TWO_STAGE=1','-DICR_HAND_INTERACTIVE_V2=1','-DICR_LITE=1','-fstack-usage']:assert flag in app['command'],(role,flag)
  for file in ['hand_mode.c','hand_rf.c','triple_click.c']:
   assert any(x['file'].endswith('/'+file) for x in local),file
  if role=='bridge':assert any(x['file'].endswith('/hand_mode_bridge.c') for x in local)
  cc=Path(shlex.split(app['command'])[0]);size=cc.with_name('xtensa-esp32-elf-size');nm=cc.with_name('xtensa-esp32-elf-nm')
  cfg={k:v for k,v in re.findall(r'^(CONFIG_\w+)=(.*)$',(build/'sdkconfig').read_text(),re.M)}
  assert cfg['CONFIG_ESP_MAIN_TASK_STACK_SIZE']=='3584' and cfg['CONFIG_ICR_LITE']=='y'
  if role=='bridge':assert cfg['CONFIG_B_LITE_VOICE']=='y'
  config_hashes={str(p.relative_to(R)):sha(p) for p in [build/'sdkconfig',build/'config/sdkconfig.h',build/'CMakeCache.txt',build/'compile_commands.json']}
  desc=json.loads((build/'project_description.json').read_text());build_commit=desc.get('project_version')
 else:
  cc=next(Path('/opt/st/stm32cubeide_2.2.0/plugins').glob('com.st.stm32cube.ide.mcu.externaltools.gnu-tools-for-stm32.*/tools/bin/arm-none-eabi-gcc'));size=cc.with_name('arm-none-eabi-size');nm=cc.with_name('arm-none-eabi-nm')
  text=(location/'00_build.txt').read_text();commands=[l for l in text.splitlines() if l.startswith('arm-none-eabi-gcc ') and ' -c ' in l]
  assert commands
  for line in commands:
   for flag in ['-DSTM32_OBSTACLE=0','-DICR_HAND_INTERACTIVE_V2=1','-DICR_LITE=1','-DB2_HAND_DEMO_MS=30000','-DB2_ALLOW_VM=1']:assert flag in line,flag
   if '-x assembler' not in line:
    assert '-fstack-usage' in line
    token=next(t for t in shlex.split(line) if t.endswith('.c'))
    file=(build/token).resolve();name='firmware/'+str(file).split('/firmware/',1)[1]
    assert file.read_bytes()==subprocess.check_output(['git','show',HEAD+':'+name],cwd=R),name
    compiled.append(dict(path=name,sha256=sha(file),command=line))
   assert not re.search(r'DEMO_DEGRADED|ObstacleAcquisition|ObstacleIntegration|ObstacleMonitor',line),line
  config_hashes={str(p.relative_to(R)):sha(p) for p in [build.parent/'.cproject',build/'makefile',build/'sources.mk']}
  build_commit=HEAD
 elf=next(R/a['path'] for a in art if a['path'].endswith('.elf'))
 sections=run([size,'-A',elf],location/'size_sections.txt');totals=run([size,elf],location/'size_totals.txt');symbols=run([nm,'-S','--size-sort',elf],location/'symbols_sizes.txt');toolchain=run([cc,'--version'],location/'toolchain.txt')
 if role=='stm32':
  assert not re.search(r'\b(?:obstacle_\w*|vl53\w*|om_\w*|MX_I2C\w*|HAL_IWDG\w*|HAL_WWDG\w*)$',symbols,re.M)
  for symbol in ['icr_recovery_mode_hand','b2_recovery_stationary','icr_motion_hw_recovery_stationary']:assert re.search(r'\b'+symbol+r'$',symbols,re.M),symbol
 stacks=[]
 for p in build.rglob('*.su'):
  for line in p.read_text(errors='replace').splitlines():
   cols=line.split('\t')
   if len(cols)>=3 and cols[1].isdigit():stacks.append(dict(function=cols[0].rsplit(':',1)[-1],bytes=int(cols[1]),kind=cols[2],file=str(p.relative_to(R))))
 selected=[x for x in stacks if x['function'] in ('app_main','main','b2_recovery_stationary','icr_motion_hw_recovery_stationary','motion_step','icr_stm32_step','voice_receive','icr_voice_receive','tc_step','hm_hand_packet','hmb_tick','hmb_receive','status_report','vbl_receive','vudp_decode')]
 boards[role]=dict(status='BUILT / NOT DEPLOYED / PENDING HARDWARE VERIFICATION',source_checkpoint=HEAD if role!='bridge' else '6a2ac153321c699207802cdc02bcae3203993537',compiled_sources_match_final_checkpoint=HEAD,compiled_source_identity=compiled,source_sha256=v['source_sha256'],artifacts=art,configuration_sha256=config_hashes,toolchain=toolchain.splitlines()[0],build_version=build_commit,warnings=v['warnings'],snapshot=v.get('snapshot'),hand_diagnostics=v.get('hand_diagnostics'),build_verification=str((location/'verification.json').relative_to(R)),build_verification_sha256=sha(location/'verification.json'))
 usage[role]=dict(size_totals=totals,sections=sections,selected_stack_frames=selected,largest_frames=sorted(stacks,key=lambda x:x['bytes'],reverse=True)[:12],main_task_stack=3584 if role!='stm32' else 'MSP in128KiB RAM; linker minimum reservation1024B, not a fixed stack cap')
 if role=='stm32':boards[role]['actual_compile_commands']=commands
print(json.dumps({k:{'bin':next(a for a in b['artifacts'] if a['path'].endswith('.bin') and 'bootloader' not in a['path'] and 'partition' not in a['path']),'usage':usage[k]['size_totals'],'frames':usage[k]['selected_stack_frames']} for k,b in boards.items()},indent=2))
old=json.loads((R/'docs/testing/evidence/M10_SYSTEM/session_20261217_01/deployment_pins.json').read_text())
manifest=dict(IDF_revision=subprocess.check_output(['git','-C','/home/kietnt/esp/esp-idf','describe','--always','--dirty'],text=True).strip(),status='BUILT / NOT DEPLOYED / PENDING HARDWARE VERIFICATION',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),candidate='M10 RF5 synchronized candidate with Hand UNKNOWN recovery-proof correction',checkpoint=HEAD,triple_checkpoint='6a2ac153321c699207802cdc02bcae3203993537',F01_checkpoint='eee3941dc2a6054b10a1feced100c3376dcbcc0c',boards=boards,usage=usage,protocol=dict(RF=5,RF_bytes=46,UART=3,UART_bytes=46,UART_frame_bytes=49,UDP=2,PC='Voice indoor V3 unchanged',mixed_RF4_RF5_allowed=False),obstacles=dict(STM32_OBSTACLE=0,physical_path_linked=False,DEMO_DEGRADED_enabled=False,protection_claimed=False),builder=dict(path='tools/build_m10_rf5.py',sha256=sha(R/'tools/build_m10_rf5.py')),rollback=old['deployed_artifacts'],Voice_V3=old['PC_source_files'],limits=dict(proof_ms=120,source_deadline_ms=160,UART_rx_ms=200,queue_ms=20,Voice_source_ms=300,Voice_publisher_ms=50,Voice_motion_ms=4000,HAND_motion_ms=30000,Monitor_startup_ms=440,PWM_CCR_cap=160),limitations=['NOT deployed or hardware verified','Bridge artifact built at6a2ac153, all its actually compiled repository inputs match15e72f78; unused Hand app is the only firmware change','initial Hand6a2ac153 build inbuild_01 retained but NOT eligible','Stack frames are static local allocations, not full call-chain or measured high-water/WCET','independent STM32 CPU-hang watchdog not configured','physical obstacle acquisition excluded, no obstacle protection','Voice PC requires coordinated pause/actual mode ACK/resume'])
(O/'candidate_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');(O/'usage_review.json').write_text(json.dumps(usage,indent=2)+'\n')
