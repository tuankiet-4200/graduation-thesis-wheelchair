"""Pre-programming sysfs normalization recovery; retained ESP identities, STM32 only.
No ESP connection/read/write action is exposed. All historical attempts immutable.
"""
from pathlib import Path
import argparse,contextlib,importlib.util,os,shlex,signal,subprocess,sys,time,traceback
import m10_rf5_deploy as d
import m10_rf5_fresh_identity as fresh
R=d.R;E=R/'docs/testing/evidence/M10_RF5/stlink_serial_resume_20261217_01'
INVENTORY=E/'historical_attempts_inventory.json'
BRIDGE=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/readback_bridge_fresh_rom_20261217_01'

def retained():
 inventory=d.load(INVENTORY)
 for name,v in inventory.items():
  f=R/name;d.need(f.is_file() and f.stat().st_size==v['bytes'] and d.sha(f)==v['sha256'],'Historical evidence changed: '+name)
 roots=(fresh.OLD,fresh.FAILED,BRIDGE)
 d.need({str(f.relative_to(R)) for root in roots for f in root.rglob('*') if f.is_file()}==set(inventory),'Historical file set changed')
 fresh.preserved();br=fresh.identity(BRIDGE)
 abort=d.load(BRIDGE/'ABORT.json');d.need(abort['actor']=='stm32' and abort['error']=='RuntimeError: Expected ST-Link SN not uniquely present','Unexpected prior failure')
 d.need(not (BRIDGE/'stm32.once').exists() and not list((BRIDGE/'stm32').iterdir()),'Prior STM32 execution detected; stop for review')
 return {'hand':d.load(fresh.OLD/'hand/result.json'),'bridge':br}

def checks(p):
 d.need(not (p/'ABORT.json').exists(),'Continuation ABORT latched; no retry')
 pin=d.load(p/'pins.json')
 for file,h in pin['files'].items():d.need(d.sha(file)==h,'Pinned source/history/tool changed: '+file)
 for name,h in pin['scripts'].items():d.need(d.sha(p/name)==h,'Wrapper changed: '+name)
 retained();d.inputs();return pin

def backend(p,pin):
 file=os.environ.get('M10_RF5_STM32_MOCK_BACKEND')
 if file:
  d.need(pin['mock_only'] and d.sha(file)==pin['mock_backend_sha256'],'Mock forbidden in actual continuation')
  spec=importlib.util.spec_from_file_location('stm32_resume_mock',file);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module.Hardware(p)
 d.need(not pin['mock_only'],'Mock session must not access hardware');return d.Hardware()

def verified_stm(p):
 d.need(d.load(p/'stm32/worker_exit.json')['actual_exit']==0,'STM32 worker not exit0')
 state=d.load(p/'stm32/result.json');d.need(state['status']=='FLASH_VERIFY_FULL_READBACK_IDENTITY_PASS','STM32 full identity missing')
 image=d.inputs()['images']['stm32'][0];file=Path(state['readbacks'][image['offset']]['path'])
 d.need(file.resolve().is_relative_to((p/'stm32').resolve()) and file.stat().st_size==image['bytes'] and d.sha(file)==image['sha256'] and file.read_bytes()==(R/image['path']).read_bytes(),'STM32 readback identity/provenance mismatch')
 return state

def worker(p):
 pin=checks(p);out=p/'stm32';d.need((p/'stm32.once').exists(),'Missing operator authorization');d.once(out/'worker.once',dict(utc=d.UTC()))
 hw=backend(p,pin);state=dict(role='stm32',status='IN PROGRESS',readbacks={},started_utc=d.UTC(),write_may_have_occurred=False);start=time.monotonic()
 def deadline(sig,frame):raise TimeoutError('Fixed90s STM32 worker budget expired; no retry')
 class Tee:
  def __init__(self,f):self.f=f
  def write(self,t):self.f.write(t);self.f.flush();sys.__stdout__.write(t);sys.__stdout__.flush();return len(t)
  def flush(self):self.f.flush();sys.__stdout__.flush()
 signal.signal(signal.SIGALRM,deadline);signal.alarm(90)
 try:
  with (out/'worker.log').open('x') as log,contextlib.redirect_stdout(Tee(log)),contextlib.redirect_stderr(Tee(log)):
   try:
    state['USB']=hw.preflight('stm32');d.save(out/'state.json',state)
    d.run_stm(p,out,hw,d.inputs(),state);state['status']='FLASH_VERIFY_FULL_READBACK_IDENTITY_PASS'
   except BaseException:traceback.print_exc();raise
 except BaseException as exc:
  state.update(status='FAIL/INCOMPLETE',error=type(exc).__name__+': '+str(exc));d.latch(p,'stm32',state['error']);raise
 finally:
  signal.alarm(0);state.update(ended_utc=d.UTC(),elapsed_s=time.monotonic()-start);d.save(out/'result.json',state)
 print('FLASH_VERIFY_FULL_READBACK_IDENTITY_PASS; original Hand/Bridge evidence unchanged.',flush=True)

def deploy(p):
 pin=checks(p);d.need(not (p/'stm32.once').exists(),'One attempt consumed; no retry');hw=backend(p,pin)
 d.save(p/'stm32/usb_preflight.json',dict(utc=d.UTC(),**hw.preflight('stm32')))
 phrase='STM32F407VET6 '+d.SN+' VM OFF';d.need(input('Physically identify STM32/ST-Link. Type '+phrase+': ')==phrase,'Missing physical authorization')
 d.once(p/'stm32.once',dict(utc=d.UTC(),physical_attestation=phrase))
 argv=[sys.executable,'-B',str(Path(__file__).resolve()),'--session',str(p),'worker'];d.save(p/'stm32/worker_launch.json',dict(utc=d.UTC(),argv=argv,timeout_s=100));child=subprocess.Popen(argv)
 try:code=child.wait(100)
 except BaseException as exc:
  if child.poll() is None:child.send_signal(signal.SIGINT)
  try:child.wait(6)
  except subprocess.TimeoutExpired:child.kill();child.wait()
  d.latch(p,'stm32',str(exc));raise
 finally:d.save(p/'stm32/worker_exit.json',dict(utc=d.UTC(),actual_exit=child.returncode))
 d.need(code==0,'STM32 deployment failed; no retry');verified_stm(p);print('STM32 FULL IDENTITY PASS; C0 is now eligible.')

def c0(p):
 pin=checks(p);records=retained();records['stm32']=verified_stm(p);vm=Path(pin['verification_session']);vp=d.load(vm/'pins.json')
 d.need(vp['mock_only']==pin['mock_only'] and vp['manifest_sha256']==d.inputs()['candidate_manifest_sha256'],'Wrong verification session')
 d.need(not (vm/'preflight.once').exists() and not (vm/'ABORT.json').exists(),'VM-OFF C0 consumed/aborted')
 paths={}
 for role,images in d.inputs()['images'].items():
  for image in images:paths[(role,image['sha256'])]=records[role]['readbacks'][image['offset']]['path']
 off=input('Type VM OFF: ');d.need(off=='VM OFF','VM confirmation missing')
 att=input('Type DEPLOYED RF5: ');d.need(att=='DEPLOYED RF5','Deployment confirmation missing')
 home=input('Exact current Home NetworkManager connection: ');d.need(home and home!='wheelchair-b-lite','Home profile required')
 answers=[off,*[paths[(v['name'].split('/')[0],v['sha256'])] for v in vp['identity_images']],att,home]
 d.once(p/'c0.once',dict(utc=d.UTC()));d.save(p/'verification_preflight_inputs.json',dict(utc=d.UTC(),Hand=str(fresh.OLD/'hand/result.json'),Bridge=str(BRIDGE/'bridge/result.json'),STM32=str(p/'stm32/result.json'),readbacks=answers[1:-2]))
 q=subprocess.run(['bash',str(vm/'terminal_c0_preflight.sh')],input='\n'.join(answers)+'\n',text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
 (p/'verification_preflight.log').write_text(q.stdout);d.save(p/'verification_preflight_exit.json',dict(utc=d.UTC(),actual_exit=q.returncode));print(q.stdout,end='');d.need(q.returncode==0,'C0 failed; preserve ABORT')

def prepare(p,mock=False,verification=fresh.VM):
 retained();d.inputs();p.mkdir(parents=True,exist_ok=False);(p/'stm32').mkdir()
 files={str(f.resolve()):d.sha(f) for f in [Path(__file__),R/'tools/m10_rf5_deploy.py',R/'tools/m10_rf5_fresh_identity.py',INVENTORY]}
 files.update(d.load(BRIDGE/'pins.json')['tools'])
 pin=dict(mock_only=mock,mock_backend_sha256=d.sha(R/'tests/m10_rf5/stm32_resume_mock.py') if mock else None,files=files,verification_session=str(verification),scripts={})
 for name,action in [('terminal_s0_plan.sh','plan'),('terminal_s1_stm32.sh','deploy'),('terminal_c0_retained_identity.sh','c0')]:
  argv=[d.PYTHON,'-B','-u',str(Path(__file__).resolve()),'--session',str(p),action]
  (p/name).write_text('#!/usr/bin/env bash\nset -euo pipefail\ncd '+shlex.quote(str(R))+'\nexec '+shlex.join(argv)+'\n')
 pin['scripts']={f.name:d.sha(f) for f in p.glob('*.sh')};d.save(p/'pins.json',pin);print('OFFLINE PREPARED STM32-only continuation:',p)

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--session',type=Path,required=True);parser.add_argument('action',choices=['prepare','plan','deploy','worker','c0']);args=parser.parse_args();p=args.session.resolve()
 if args.action=='prepare':prepare(p);return
 try:
  if args.action=='plan':checks(p);print('OFFLINE PASS: retained Hand/Bridge full identity; historical ABORT unchanged; STM32-only deploy then C0; no ESP access.')
  elif args.action=='deploy':deploy(p)
  elif args.action=='worker':worker(p)
  else:c0(p)
 except BaseException as exc:d.latch(p,args.action,type(exc).__name__+': '+str(exc));raise
if __name__=='__main__':main()
