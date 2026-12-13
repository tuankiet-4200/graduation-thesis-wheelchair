"""Sequential resumable software runner. No board/serial/flash/reset APIs.
All mutable work is on disk inside this recovery namespace, not tmpfs. Jobs=1.
"""
from pathlib import Path
import argparse,datetime,hashlib,json,os,re,shutil,subprocess,sys,fcntl
R=Path(__file__).resolve().parents[7];O=Path(__file__).resolve().parent.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
ap=argparse.ArgumentParser();ap.add_argument('stage',choices=['tests','vmoff','powered']);a=ap.parse_args()
lock=(O/'software_stage.lock').open('a')
try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
except BlockingIOError:raise SystemExit('Another software stage is running; wait, do not parallelize')
D=O/a.stage;D.mkdir(exist_ok=True);W=O/'work'/a.stage
status=D/'verification.json';v=json.loads(status.read_text()) if status.exists() else {'stage':a.stage,'status':'IN PROGRESS','hardware_access':False,'parallelism':1,'commands':[]}

def save():status.write_text(json.dumps(v,indent=2)+'\n')
def resources():
 mem={x.split(':')[0]:int(x.split()[1])*1024 for x in Path('/proc/meminfo').read_text().splitlines() if x.split(':')[0] in ['MemAvailable','SwapFree','MemTotal']}
 return {**mem,'disk_free':shutil.disk_usage(O).free,'utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
if status.exists():
 hist=D/('checkpoint_'+str(len(list(D.glob('checkpoint_*.json')))).zfill(2)+'.json');shutil.copyfile(status,hist)
v['status']='IN PROGRESS';v.pop('error',None)
v['resources_before']=resources();assert v['resources_before']['MemAvailable']>=1500*1024**2,'Wait for RAM; no OS/swap changes'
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
  v['source_sha256']=source_map(['firmware/common','firmware/stm32_controller/ICR','firmware/stm32_controller/ICRMotion','firmware/stm32_controller/MotionControl','firmware/stm32_controller/MotionMonitor','firmware/stm32_controller/SpeedControl','tests/icr','tests/icr_motion','tests/icr_hand','tests/icr_bridge']);save()
  commands=[('icr',['make','-j1','-B','-C','tests/icr','test','sanitize','policy','policy_sanitize']),('b2',['make','-j1','-B','-C','tests/icr_motion','test','platform','sanitize','platform_sanitize','comm','comm_sanitize','uart','uart_sanitize','fault','fault_sanitize'])]
  for name,cmd in commands:
   prior=next((x for x in v['commands'] if x['exit_code']==0 and Path(x['log']).name.endswith('_'+name+'.txt')),None)
   if prior and all(sha(R/n)==h for n,h in v['source_sha256'].items()):continue
   run(name,cmd)
 elif a.stage in ['vmoff','powered']:
  P=W/'firmware/stm32_controller';orig=R/'firmware/stm32_controller'
  if not (W/'prepared.json').exists():
   P.mkdir(parents=True)
   for n in ['Core','Drivers','ICR','ICRMotion','M6Bench','M6EncoderBench','M6DualBench','EncoderSpeed','SpeedControl','MotionControl','MotionMonitor']:shutil.copytree(orig/n,P/n)
   shutil.copytree(R/'firmware/common',P.parent/'common')
   for p in [orig/'.cproject',orig/'.project',*orig.glob('*.ld')]:shutil.copy2(p,P/p.name)
   v['source_sha256']={str(p.relative_to(W)):sha(p) for p in W.rglob('*') if p.is_file()}
   config=(P/'.cproject').read_text();assert '<?fileVersion 4.0.0?>' in config
   (P/'.cproject').write_text(config.replace('parallelizationNumber="optimal"','parallelizationNumber="1"'))
   v['isolated_cproject_sha256']=sha(P/'.cproject');v['configuration_note']='Only clone builder parallelism changed optimal→1; original config untouched'
   (W/'prepared.json').write_text(json.dumps(v['source_sha256'],indent=2)+'\n');save()
  assert all(sha(R/n)==h for n,h in v['source_sha256'].items()),'Source changed; preserve work and use new recovery stage'
  profile='ICR_Motion_VMOff' if a.stage=='vmoff' else 'ICR_Motion_Powered';v['profile']=profile;save()
  ide=Path('/opt/st/stm32cubeide_2.2.0');tool=next((ide/'plugins').glob('com.st.stm32cube.ide.mcu.externaltools.gnu-tools-for-stm32.*/tools/bin'))
  log=run('build',[ide/'headless-build.sh','-no-indexer','-configuration',W/'ide_config_serial','-data',W/'workspace_serial','-import',P,'-build','STM32_GPIO_Register/'+profile,'-vmargs','-Xms64m','-Xmx768m'])
  elf=P/profile/('STM32_GPIO_Register_'+profile+'.elf');assert elf.exists(),'No ELF despite IDE status'
  run('objcopy',[tool/'arm-none-eabi-objcopy','-O','binary',elf,elf.with_suffix('.bin')])
  sym=run('symbols',[tool/'arm-none-eabi-nm',elf]).read_text();defs={x.split()[-1]:int(x.split()[0],16) for x in sym.splitlines() if len(x.split())>=3}
  for n in ['g_b2_snapshot','icr_frame_error','motion_step','mm_update','pi_speed_update']:assert n in defs
  assert not any(n.startswith(('ge_','gl_','wb_','stm32_runtime_','demo_runtime_')) for n in defs)
  header=(orig/'ICRMotion/Inc/icr_motion_hw.h').read_text();fields=re.findall(r'X\((uint32_t|int32_t),(\w+)\)',header)
  v['snapshot']={'version':int(re.search(r'B2_SNAPSHOT_VERSION\s+UINT32_C\((0x[\da-fA-F]+)\)',header)[1],16),'words':len(fields),'fields':fields,'addresses':{n:defs[n] for n in ['g_b2_snapshot','g_b2_snapshot_request']}}
  assert v['snapshot']['version']==0xB2000003 and len(fields)==88
  v['warnings']=[x for x in log.read_text().splitlines() if 'warning:'in x or 'error:'in x];assert not v['warnings']
  dest=D/'artifacts';dest.mkdir(exist_ok=True);v['artifacts']=[]
  for p in [elf,elf.with_suffix('.bin'),elf.with_suffix('.map')]:
   q=dest/p.name;shutil.copyfile(p,q);v['artifacts'].append({'path':str(q.relative_to(R)),'bytes':q.stat().st_size,'sha256':sha(q)})
  v['build_directory']=str(elf.parent)
 assert all(sha(R/n)==h for n,h in v['source_sha256'].items())
 v['resources_after']=resources();v['status']='PASS';save();print('PASS stage',a.stage,flush=True)
except BaseException as ex:v['status']='FAIL/INTERRUPTED';v['error']=str(ex);v['resources_after']=resources();save();raise
