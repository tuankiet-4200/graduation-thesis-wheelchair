"""Hand-only operator deployment + isolated two-toggle, zero-START verification.
prepare/check are offline. flash/run/worker are OPERATOR ONLY; no Bridge/STM flash.
Uses installed esptool write_flash/read_flash and existing RF5 console/SWD guards.
"""
from pathlib import Path
from types import SimpleNamespace
import argparse,contextlib,importlib.util,json,os,re,shlex,signal,subprocess,sys,threading,time,traceback
import m10_rf5_deploy as d
import m10_rf5_operator as op
from prepare_m10_rf5_vmoff import prepare as assemble
R=d.R;PY=d.PYTHON
M=R/'docs/testing/evidence/M10_TRIPLE_CLICK/hand_build_20261218_01/deployment_manifest.json'
ROOT=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_timing_20261218_01'
REVIEW=R/'docs/testing/evidence/M10_TRIPLE_CLICK/settle_voice_20261218_01'

def verify(p):
 pin=d.load(p/'pins.json');d.need(not (p/'ABORT.json').exists(),'ABORT latched; no retry')
 for n,h in pin['files'].items():d.need(d.sha(R/n)==h,'Operator/source/artifact pin changed: '+n)
 for n,h in pin['scripts'].items():d.need(d.sha(p/n)==h,'Wrapper changed: '+n)
 for n,h in pin['installed_tools'].items():d.need(d.sha(n)==h,'Installed tool changed: '+n)
 m=d.load(pin['manifest']);d.need(d.sha(pin['manifest'])==pin['manifest_sha256'],'New Hand manifest changed')
 d.need(m['hardware_execution'] is False and m['affected_boards']==['hand'],'Not a Hand-only candidate')
 d.inputs();return pin,m

def prepare(root,manifest=M,mock_only=False,diagnostic_only=False):
 from prepare_m10_rf5_resume import identities
 identities();manifest=Path(manifest).resolve();m=d.load(manifest)
 if diagnostic_only:d.need(m.get('diagnostic_only') is True,'Need reviewed diagnostic-only Hand manifest')
 root=Path(root).resolve();root.mkdir(parents=True,exist_ok=False);p=root/'deploy';(p/'hand').mkdir(parents=True)
 _,cmds,loader,rom=d.modules();import serial
 files={str(manifest.relative_to(R)):d.sha(manifest)}
 files.update(m['source_files']);files[m['candidate_manifest']]=m['candidate_manifest_sha256']
 for f in [Path(__file__),R/'tools/m10_rf5_deploy.py',R/'tools/m10_rf5_operator.py',R/'tools/m10_rf5_fresh_identity.py']:
  files[str(f.relative_to(R))]=d.sha(f)
 for image in m['images']:files[image['path']]=image['sha256']
 tools={str(Path(x).resolve()):d.sha(x) for x in [cmds.__file__,loader.__file__,sys.modules[rom.__module__].__file__,serial.__file__,sys.executable]}
 scripts={}
 for name,action in [('flash_hand.sh','flash'),('check.sh','check')]:
  argv=[PY,'-B','-u',str(Path(__file__).resolve()),'--root',str(root),action]
  (p/name).write_text('#!/usr/bin/env bash\nset -euo pipefail\ncd '+shlex.quote(str(R))+'\nexec '+shlex.join(argv)+'\n');scripts[name]=d.sha(p/name)
 pin=dict(manifest=str(manifest),manifest_sha256=d.sha(manifest),files=files,installed_tools=tools,scripts=scripts,mock_only=mock_only)
 if mock_only:pin['mock_backend']=str(R/'tests/m10_rf5/hand_timing_mock.py');pin['mock_backend_sha256']=d.sha(pin['mock_backend'])
 d.save(p/'pins.json',pin)
 test=assemble(root/'triple',R/m['candidate_manifest'],mock_only=mock_only);tp=d.load(test/'pins.json')
 tp.update(single_console=True,standalone_phase='triple',isolated_timing=True,deploy_root=str(root))
 if diagnostic_only:tp.update(remaining_voice=True,rf_only=True,initial_mode=1,planned_toggles=[4],eligibility_diagnostic=True)
 for n in ['tools/m10_hand_timing_operator.py','tools/m10_rf5_console_init.py','tools/m10_rf5_serial_rx.py','tools/m10_rf5_deploy.py']:
  tp['files'][n]=d.sha(R/n)
 tp['files'].update(files)
 tp['files']['tools/m10_hand_eligibility_decode.py']=d.sha(R/'tools/m10_hand_eligibility_decode.py')
 if mock_only:tp.update(mock_backend_sha256=d.sha(R/'tests/m10_rf5/hand_timing_mock.py'))
 argv=[PY,'-B','-u',str(Path(__file__).resolve()),'--root',str(root),'run']
 (test/'run.sh').write_text('#!/usr/bin/env bash\nset -euo pipefail\ncd '+shlex.quote(str(R))+'\nexec '+shlex.join(argv)+'\n')
 tp['scripts']={f.name:d.sha(f) for f in test.glob('*.sh')};d.save(test/'pins.json',tp);d.save(test/'script_hashes.json',tp['scripts'])
 print('PREPARED, NO HARDWARE:',root)

class Hardware(d.Hardware):
 def connect(self,role):
  import serial
  _,_,loader,rom=d.modules();loader.WRITE_BLOCK_ATTEMPTS=1
  port=serial.Serial(port=None,baudrate=115200,timeout=3,exclusive=True,xonxoff=False,rtscts=False,dsrdtr=False)
  port.dtr=False;port.rts=False;port.port=d.PORT['hand'];port.open()
  try:
   chip=rom(port,115200);chip.connect(mode='default_reset',attempts=1)
   d.need(not chip.sync_stub_detected,'Fresh ROM not established; no stale-stub reconnect');return chip
  except BaseException:port.close();raise
 def read_image(self,chip,image,dest):
  _,cmds,_,_=d.modules()
  cmds.read_flash(chip,SimpleNamespace(address=int(image['offset'],16),size=image['bytes'],filename=str(dest),no_progress=False))

def backend(p,pin):
 f=os.getenv('M10_HAND_TIMING_MOCK')
 if f:
  d.need(pin['mock_only'] and f==pin.get('mock_backend') and d.sha(f)==pin.get('mock_backend_sha256'),'Mock forbidden for real deployment')
  spec=importlib.util.spec_from_file_location('hand_timing_mock',f);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module.Hardware(p)
 d.need(not pin['mock_only'],'Mock cannot access real hardware');return Hardware()

def identity(root):
 p=root/'deploy';pin,m=verify(p);result=d.load(p/'hand/result.json')
 d.need(result['status']=='HAND_FLASH_FULL_IDENTITY_PASS' and result['MAC']==d.MAC['hand'] and result['application_reset_completed'],'Hand deployment/full identity incomplete')
 d.need(d.load(p/'hand/worker_exit.json')['actual_exit']==0,'Deployment worker did not exit0')
 for image in m['images']:
  f=Path(result['readbacks'][image['offset']]['path'])
  d.need(f.resolve().is_relative_to((p/'hand').resolve()) and f.stat().st_size==image['bytes'] and d.sha(f)==image['sha256'] and f.read_bytes()==(R/image['path']).read_bytes(),'Full Hand readback identity/provenance mismatch')
 return result

def worker(root):
 p=root/'deploy';pin,m=verify(p);d.need((p/'flash.once').exists(),'Manual authorization absent');d.once(p/'hand/worker.once',dict(utc=d.UTC()))
 state=dict(status='IN PROGRESS',MAC=None,readbacks={},write_returned=False,application_reset_completed=False);chip=None
 def alarm(*_):raise TimeoutError('Fixed600s Hand programming/full identity budget; no retry')
 signal.signal(signal.SIGALRM,alarm);signal.alarm(600)
 class Tee:
  def __init__(self,f):self.f=f
  def write(self,s):self.f.write(s);self.f.flush();sys.__stdout__.write(s);sys.__stdout__.flush();return len(s)
  def flush(self):self.f.flush();sys.__stdout__.flush()
 def event(stage,**kw):
  state['stage']=stage;d.append(p/'hand/operations.jsonl',dict(utc=d.UTC(),stage=stage,**kw));d.save(p/'hand/state.json',state);print(stage,json.dumps(kw),flush=True)
 try:
  with (p/'hand/worker.log').open('x') as f,contextlib.redirect_stdout(Tee(f)),contextlib.redirect_stderr(Tee(f)):
   try:
    hw=backend(p,pin);state['USB']=hw.preflight('hand');event('CONNECT_ROM_ONCE',baud=115200,attempts=1)
    chip=hw.connect('hand');state['MAC']=':'.join(f'{b:02x}' for b in chip.read_mac())
    event('MAC',observed=state['MAC'],expected=d.MAC['hand']);d.need(state['MAC']==d.MAC['hand'],'Wrong Hand MAC; no stub/write')
    chip=chip.run_stub();chip.WRITE_FLASH_ATTEMPTS=1;chip.flash_set_parameters(2*1024*1024)
    state['write_may_have_occurred']=True;event('WRITE_ONCE',images=m['images'],erase_all=False,attempts=1);hw.flash(chip,m['images']);state['write_returned']=True
    for image in sorted(m['images'],key=lambda v:int(v['offset'],16)):
     dest=p/'hand'/('hand_'+image['offset']+'_readback.bin');event('FULL_READ_ONCE',offset=image['offset'],bytes=image['bytes'],API='esptool.cmds.read_flash')
     hw.read_image(chip,image,dest)
     valid=dest.is_file() and dest.stat().st_size==image['bytes'] and d.sha(dest)==image['sha256'] and dest.read_bytes()==(R/image['path']).read_bytes()
     event('FULL_READ_RESULT',offset=image['offset'],byte_and_SHA_identity=valid);d.need(valid,'Readback incomplete/mismatch; no retry/reflash')
     state['readbacks'][image['offset']]=dict(path=str(dest),bytes=dest.stat().st_size,sha256=d.sha(dest))
    event('FULL_IDENTITY_PASS_APPLICATION_RESET');chip.hard_reset();state['application_reset_completed']=True;state['status']='HAND_FLASH_FULL_IDENTITY_PASS'
   except BaseException:traceback.print_exc();raise
 except BaseException as exc:
  state.update(status='FAIL/INCOMPLETE',error=type(exc).__name__+': '+str(exc));d.latch(p,'hand',state['error']);raise
 finally:
  signal.alarm(0)
  if chip is not None:chip._port.close()
  state['ended_utc']=d.UTC();d.save(p/'hand/result.json',state)

def flash(root):
 p=root/'deploy';pin,_=verify(p);d.need(not (p/'flash.once').exists(),'Deployment already attempted; no retry')
 hw=backend(p,pin);d.save(p/'hand/usb_preflight.json',hw.preflight('hand'))
 phrase='HAND '+d.MAC['hand']+' VM OFF'
 print('Trace Hand cable USB0:4; close all consoles/debuggers. VM physically disconnected. Only HAND will be programmed.',flush=True)
 d.need(input('Type '+phrase+': ')==phrase,'Physical Hand/VM authorization missing')
 d.once(p/'flash.once',dict(utc=d.UTC(),attestation=phrase));argv=[PY,'-B','-u',str(Path(__file__).resolve()),'--root',str(root),'worker'];child=subprocess.Popen(argv)
 try:
  code=child.wait(610);d.need(code==0,'Hand deployment failed; preserve evidence, no retry')
 except BaseException as exc:
  d.latch(p,'operator',type(exc).__name__+': '+str(exc))
  if child.poll() is None:child.send_signal(signal.SIGINT)
  try:child.wait(6)
  except subprocess.TimeoutExpired:child.kill();child.wait()
  raise
 finally:d.save(p/'hand/worker_exit.json',dict(utc=d.UTC(),actual_exit=child.returncode))
 identity(root);print('HAND FLASH/FULL READBACK PASS. Bridge/STM32 unchanged. Eligible for isolated zero-START test.',flush=True)

def references(root):
 from prepare_m10_rf5_resume import identities
 old,_=identities();result=identity(root);_,m=verify(root/'deploy')
 refs=[v for v in old if not v['name'].startswith('hand/')]
 for image in m['images']:
  refs.append(dict(name='hand/'+Path(image['path']).name,path=result['readbacks'][image['offset']]['path'],sha256=image['sha256']))
 return refs

def prepare_voice(root,mock_only=False):
 """Independent remaining direction only; no deployment preparation or access."""
 from prepare_m10_rf5_resume import identities
 inventory=d.load(REVIEW/'original_inventory.json')
 for n,v in inventory.items():d.need((R/n).stat().st_size==v['bytes'] and d.sha(R/n)==v['sha256'],'Historical attempt changed: '+n)
 acceptance=d.load(REVIEW/'voice_to_hand_acceptance.json')
 d.need(acceptance['actual_central_HAND_ACK'] and acceptance['matching_Hand_Bridge_confirmation'] and acceptance['zero_START'] and acceptance['review_sha256']==d.sha(REVIEW/'actual_review.json'),'VOICE-to-HAND retained scope missing')
 old,receipts=identities();m=d.load(M);result=d.load(ROOT/'deploy/hand/result.json')
 d.need(result['status']=='HAND_FLASH_FULL_IDENTITY_PASS' and result['MAC']==d.MAC['hand'] and result['application_reset_completed'] and d.load(ROOT/'deploy/hand/worker_exit.json')['actual_exit']==0,'Current Hand deployment identity not PASS')
 refs=[v for v in old if not v['name'].startswith('hand/')]
 for image in m['images']:
  f=Path(result['readbacks'][image['offset']]['path']);d.need(f.resolve().is_relative_to((ROOT/'deploy/hand').resolve()) and f.stat().st_size==image['bytes'] and d.sha(f)==image['sha256'] and f.read_bytes()==(R/image['path']).read_bytes(),'Retained new Hand readback differs')
  refs.append(dict(name='hand/'+Path(image['path']).name,path=str(f),sha256=image['sha256']))
 root=Path(root).resolve();root.mkdir(parents=True,exist_ok=False)
 p=assemble(root/'triple',R/m['candidate_manifest'],mock_only=mock_only);pin=d.load(p/'pins.json')
 pin.update(single_console=True,standalone_phase='triple',isolated_timing=True,remaining_voice=True,rf_only=True,initial_mode=1,planned_toggles=[4],retained_readbacks=refs)
 for f in [Path(__file__),R/'tools/m10_rf5_console_init.py',R/'tools/m10_rf5_serial_rx.py',R/'tools/m10_rf5_deploy.py',M,REVIEW/'voice_to_hand_acceptance.json',REVIEW/'actual_review.json',REVIEW/'original_inventory.json',ROOT/'deploy/hand/result.json',ROOT/'deploy/hand/worker_exit.json',*[Path(v['path']) for v in refs],*receipts]:pin['files'][str(f.relative_to(R))]=d.sha(f)
 pin['files'].update(m['source_files'])
 if mock_only:pin['mock_backend_sha256']=d.sha(R/'tests/m10_rf5/hand_timing_mock.py')
 argv=[PY,'-B','-u',str(Path(__file__).resolve()),'--root',str(root),'run']
 (p/'run.sh').write_text('#!/usr/bin/env bash\nset -euo pipefail\ncd '+shlex.quote(str(R))+'\nexec '+shlex.join(argv)+'\n')
 pin['scripts']={f.name:d.sha(f) for f in p.glob('*.sh')};d.save(p/'pins.json',pin);d.save(p/'script_hashes.json',pin['scripts'])
 print('PREPARED remaining HAND-to-VOICE only; no deploy/flash or hardware:',p)

def wait_toggle(s,mode,boundary,budget=40):
 print('ONE stationary Triple Click to '+('HAND' if mode==1 else 'VOICE')+'. Press200–300ms, release150–250ms. Wait actual ACK +7s settling. No repeat.',flush=True)
 start=time.monotonic();matched=False;waiting_printed=False
 while time.monotonic()-start<budget:
  s.clear();s.live('idle')
  records=[r for r in op.rows(s.p/'console/hand_mode.jsonl') if r['monotonic_s']>=boundary and r['role']=='hand']
  for r in records:
   why=re.search(r'\bwhy=(\w+)',r['line'])
   if why and why[1]=='ELIGIBILITY_LOST':
    from m10_hand_eligibility_decode import decode,summary
    diagnosis=decode(r['line']);diagnosis.update(receipt_utc=r['utc'],receipt_monotonic_s=r['monotonic_s'])
    op.save(s.p/'eligibility_reject.json',diagnosis);print(summary(diagnosis),flush=True)
   op.need(not why or why[1] in ('OK','COMPLETE'),'Triple rejected: '+r['line'])
   op.need('UNKNOWN gesture=' not in r['line'] and not re.search(r'RESULT .*outcome=[235]',r['line']),'Triple refused/unknown; no retry')
  requests=[r for r in records if 'REQUEST gesture=' in r['line']]
  op.need(len(requests)<=1,'Extra Triple request')
  central=[r for r in op.rows(s.p/'console/modes.jsonl') if r['monotonic_s']>=boundary]
  op.need(len(central)<=1 and all(r['outcome']==10 and r['selected']==mode and r['state']==0 for r in central),'Wrong/extra actual central mode')
  results=[r for r in records if re.search(r'RESULT .*outcome=1 known=1',r['line'])]
  if requests and time.monotonic()-requests[0]['monotonic_s']>2:op.need(results and central,'Missing mode acknowledgement after recognized Triple')
  if results and central:
   op.hand_ack(s,mode,boundary)
   if not matched:print('ACTUAL '+('HAND' if mode==1 else 'VOICE')+' ACK MATCHED; settling7s...',flush=True);matched=True
   try:_,row=op.triple_gate_ready(s,mode,boundary)
   except op.SettlingPending:
    if time.monotonic()-central[0]['monotonic_s']>=7 and not waiting_printed:
     print('WAIT: valid post-ACK telemetry still accumulating; same40s gate deadline, no further click.',flush=True);waiting_printed=True
    s.io.sleep(.05);continue  # Same40s deadline, no new command or click.
   op.append(s.p/'toggle_results.jsonl',dict(utc=op.UTC(),selected=mode,tick=row['snapshot']['tick'],scope='Actual ACKs and settled zero-START gate'))
   print('PASS '+('HAND' if mode==1 else 'VOICE')+' ACK +SETTLED. Release button, keep IMU Neutral.',flush=True);return
  s.io.sleep(.05)
 raise op.CampaignAbort('No complete declared Triple/ACK/settled gate within40s; no retry')

def run(root):
 p=root/'triple';s=op.Session(p,op.IO());op.verify_local(s)
 refs=s.pins['retained_readbacks'] if s.pins.get('retained_readbacks') else references(root)
 for v in refs:op.need(d.sha(v['path'])==v['sha256'],'Retained deployment readback changed')
 op.need(not (p/'run.once').exists(),'Test already attempted; no retry');op.once(p/'run.once');children=[];logs=[];exits=[]
 command=[PY,'-B','-u',str(R/'tools/m10_rf5_operator.py'),'--session',str(p)]
 def launch(action,background=False,script=None,stdin=None):
  argv=['bash',str(p/script)] if script else command+[action]
  if background:
   f=(p/(action+'_launcher.log')).open('x');logs.append(f);c=subprocess.Popen(argv,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
   def copy():
    for line in c.stdout:
     f.write(line);f.flush()
     if action=='console':print(line,end='',flush=True)
   t=threading.Thread(target=copy,daemon=True);t.start();children.append((action,c,t));return c
  env={**os.environ,**({'M10_MOCK_USE_REAL_C0_INPUT':'1'} if s.pins['mock_only'] and stdin else {})}
  c=subprocess.Popen(argv,stdin=subprocess.PIPE if stdin else None,env=env,text=True);children.append((action,c,None))
  if stdin:c.communicate(stdin)
  else:c.wait()
  op.need(c.returncode==0,action+' failed; no retry');return c
 def wait(path,budget,predicate=lambda v:True):
  start=time.monotonic()
  while time.monotonic()-start<budget:
   s.clear()
   for name,c,_ in children:op.need(c.poll() is None or c.returncode==0,name+' exited unexpectedly')
   if path.exists() and predicate(d.load(path)):return
   time.sleep(.05)
  raise op.CampaignAbort('Bounded stage readiness expired: '+str(path))
 try:
  print('REMAINING HAND-to-VOICE ONLY: fresh HAND admission, ONE physical Triple, zero START, no microphone/held-source/F-01.' if s.pins.get('remaining_voice') else 'ISOLATED TRIPLE ONLY: zero START, no microphone, held-source or F-01. VM disconnected.',flush=True)
  if s.pins.get('rf_only'):print('RF/serial/SWD only. No Wi-Fi switch, UDP or Voice client. Leave network unchanged.',flush=True)
  op.need(input('Type VM OFF after checking motor VM is physically disconnected: ')=='VM OFF','VM attestation missing')
  home=None
  if not s.pins.get('rf_only'):
   home=input('Home Wi-Fi profile [type FPT Telecom]: ');op.need(home and home!='wheelchair-b-lite','Home required')
  byname={r['name']:r for r in refs};answers=['VM OFF',*[byname[i['name']]['path'] for i in s.pins['identity_images']],'DEPLOYED RF5']+([home] if home else [])
  launch('preflight',stdin='\n'.join(answers)+'\n');console=launch('console',True)
  wait(p/'console/live.json',40,lambda v:v['initial_ack']);capture=launch('capture-idle',True);wait(p/'capture/idle/live.json',10)
  if s.pins.get('rf_only'):
   s.wait_admit('idle',seconds=7)
   admitted=s.live('idle');op.need(all(r['diagnostics']['selected']==1 for r in admitted),'HAND admission mode changed')
   op.need(len(op.rows(p/'console/modes.jsonl'))==1 and not any('REQUEST gesture=' in r['line'] for r in op.rows(p/'console/hand_mode.jsonl')),'Unrequested mode gesture before admission')
   op.save(p/'rf_admission.json',dict(utc=op.UTC(),scope='Fresh HAND ACK +7s current output-off/stationary paired telemetry; no UDP dependency',tick=admitted[-1]['snapshot']['tick'],planned_STARTs=0))
   print('HAND ADMISSION PASS: actual ACK +7s output-off/stationary telemetry. Zero START. No UDP required.',flush=True)
  else:launch('connect-stop',script='terminal_c1_connect_stop.sh')
  boundary=time.monotonic()
  if s.pins['mock_only']:
   f=os.environ.get('M10_RF5_MOCK_BACKEND');op.need(f and d.sha(f)==s.pins['mock_backend_sha256'],'Mock backend required')
   spec=importlib.util.spec_from_file_location('hand_toggle_mock',f);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);s.io=mod.IO(p)
  for mode in s.pins.get('planned_toggles',[1,4]):
   if s.pins['mock_only']:s.io.physical_triple(mode,mode)
   wait_toggle(s,mode,boundary);boundary=time.monotonic()
  op.save(p/'phase_idle_complete.json',dict(utc=op.UTC(),scope='Remaining HAND-to-VOICE only; prior VOICE-to-HAND retained independently; zeroSTART; offline review required' if s.pins.get('remaining_voice') else 'Isolated natural Triple HAND thenVOICE; zeroSTART; offline review required'))
  op.save(p/'capture/idle/operator_stop.json',dict(utc=op.UTC(),actor='declared isolated Triple gates completed'))
  op.need(capture.wait(6)==0,'Capture did not close normally')
  closing=input('Type VM OFF to close this isolated test (VM remained disconnected): ')
  op.need(closing=='VM OFF','Final VM attestation missing')
  launch('finish',stdin=closing+'\n');op.need(console.wait(6)==0,'Console did not close normally')
  if s.pins.get('rf_only'):launch('review')
  else:launch('home-review',script='terminal_c5_home_review.sh')
  print('ISOLATED PROCEDURE COMPLETE. Preserve raw evidence for offline acceptance. No further checks/movement.',flush=True)
 except BaseException as exc:op.latch(p,'isolated',type(exc).__name__+': '+str(exc));print('ABORT. VM stays disconnected; no retry. Closing owned captures.',flush=True);raise
 finally:
  for _,c,_ in children:
   if c.poll() is None:c.send_signal(signal.SIGINT)
  for name,c,t in children:
   try:c.wait(6)
   except subprocess.TimeoutExpired:c.kill();c.wait();op.latch(p,'cleanup',name+' exceeded6s')
   if t:t.join(1)
   exits.append(dict(action=name,actual_exit=c.returncode))
  for f in logs:f.close()
  op.save(p/'launcher_exit.json',dict(utc=op.UTC(),ABORT=(p/'ABORT.json').exists(),processes=exits))

def main():
 a=argparse.ArgumentParser();a.add_argument('--root',type=Path,default=ROOT);a.add_argument('--manifest',type=Path,default=M);a.add_argument('action',choices=['prepare','prepare-diagnostic','prepare-voice','check','flash','worker','run']);args=a.parse_args();root=args.root.resolve()
 if args.action in ('prepare','prepare-diagnostic'):prepare(root,manifest=args.manifest,diagnostic_only=args.action=='prepare-diagnostic')
 elif args.action=='prepare-voice':prepare_voice(root)
 elif args.action=='check':verify(root/'deploy');op.verify_local(op.Session(root/'triple',op.IO()));print('OFFLINE pins/artifacts PASS. No device access.')
 elif args.action=='flash':flash(root)
 elif args.action=='worker':worker(root)
 else:run(root)
if __name__=='__main__':main()
