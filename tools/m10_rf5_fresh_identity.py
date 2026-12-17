"""Operator-only fresh ESP32 ROM/stub read-only RF5 identity. No Bridge write API.
Three installed esptool read_flash commands, complete byte/SHA identity, then one
application reset. Failed old deployment/recovery directories stay immutable.
"""
from pathlib import Path
from types import SimpleNamespace
import argparse,ast,contextlib,importlib.util,json,os,signal,subprocess,sys,time,traceback
import m10_rf5_deploy as dep
R=dep.R;UTC=dep.UTC;load=dep.load;save=dep.save;sha=dep.sha;need=dep.need;once=dep.once;append=dep.append
OLD=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/deploy_20261217_01'
FAILED=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/readback_bridge_resume_20261217_01'
E=R/'docs/testing/evidence/M10_RF5/bridge_fresh_rom_20261217_01'
INVENTORY=E/'failed_attempts_inventory.json'
VM=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261217_01'
BAUD=115200

def preserved():
 inventory=load(INVENTORY)
 for name,v in inventory.items():
  f=R/name;need(f.is_file() and f.stat().st_size==v['bytes'] and sha(f)==v['sha256'],'Historical attempt changed: '+name)
 actual={str(f.relative_to(R)) for root in (OLD,FAILED) for f in root.rglob('*') if f.is_file()};need(actual==set(inventory),'Historical attempt file set changed')
 need(load(OLD/'bridge/result.json')['status']=='FAIL/INCOMPLETE' and load(OLD/'bridge/worker_exit.json')['actual_exit']==1,'Original FAIL must remain')
 fr=load(FAILED/'bridge/result.json');need(fr['status']=='FAIL/INCOMPLETE' and fr['readbacks']=={} and load(FAILED/'bridge/worker_exit.json')['actual_exit']==1,'No-reset FAIL must remain')
 need((OLD/'ABORT.json').exists() and (FAILED/'ABORT.json').exists(),'Historical ABORT missing')
 need(not (OLD/'stm32.once').exists() and not list((OLD/'stm32').iterdir()) and not list((FAILED/'stm32').iterdir()),'Prior STM32 attempt detected')
 hand=load(OLD/'hand/result.json');need(hand['status']=='FLASH_VERIFY_FULL_READBACK_IDENTITY_PASS' and hand['MAC']==dep.MAC['hand'] and load(OLD/'hand/worker_exit.json')['actual_exit']==0,'Retained Hand not PASS')
 for image in dep.inputs()['images']['hand']:
  f=Path(hand['readbacks'][image['offset']]['path']);need(f.resolve().is_relative_to((OLD/'hand').resolve()) and f.stat().st_size==image['bytes'] and sha(f)==image['sha256'],'Retained Hand identity changed')

def read_api_contract():
 _,cmds,_,_=dep.modules();tree=ast.parse(Path(cmds.__file__).read_text());fn=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='read_flash')
 attrs={x.attr for x in ast.walk(fn) if isinstance(x,ast.Attribute) and isinstance(x.value,ast.Name) and x.value.id=='args'}
 need(attrs=={'no_progress','address','size','filename'},'Installed read_flash API changed');return sorted(attrs)

def checks(p):
 need(not (p/'ABORT.json').exists(),'Fresh-session ABORT latched; no retry')
 pins=load(p/'pins.json');need(sha(__file__)==pins['helper_sha256'] and sha(INVENTORY)==pins['historical_inventory_sha256'],'Fresh helper/history pin changed')
 need(sha(R/'tools/m10_rf5_deploy.py')==pins['deployment_helper_sha256'],'Unchanged STM32 helper differs')
 for n,h in pins['tools'].items():need(sha(n)==h,'Installed tool changed: '+n)
 for n,h in pins['scripts'].items():need(sha(p/n)==h,'Operator script changed')
 preserved();dep.inputs();return pins

class Hardware:
 def preflight(self,role):return dep.Hardware().preflight(role)
 def connect_rom(self):
  import serial
  _,_,_,rom=dep.modules();port=serial.Serial(port=None,baudrate=BAUD,timeout=3,exclusive=True)
  port.dtr=False;port.rts=False;port.port=dep.PORT['bridge'];port.open()
  try:
   chip=rom(port,BAUD);chip.connect(mode='default_reset',attempts=1)
   need(not chip.sync_stub_detected,'Fresh ROM reset not established; stop, no stale-stub reuse')
   self.settings(chip);return chip
  except BaseException:port.close();raise
 def settings(self,device):
  p=device._port
  need(p.baudrate==BAUD and p.bytesize==8 and p.parity=='N' and p.stopbits==1 and not p.xonxoff and not p.rtscts and not p.dsrdtr,'Unexpected serial parameters')
  return p.get_settings()
 def read_image(self,device,image,dest):
  _,cmds,_,_=dep.modules()
  # Installed supported CLI operation implementation. It verifies the stub MD5
  # and writes the complete file; no custom chunk/cache/retry machinery here.
  cmds.read_flash(device,SimpleNamespace(address=int(image['offset'],16),size=image['bytes'],filename=str(dest),no_progress=False))
 def cli(self,*args):return dep.Hardware().cli(*args)

def backend(p,pin):
 f=os.environ.get('M10_RF5_FRESH_MOCK_BACKEND')
 if f:
  need(pin.get('mock_only') is True and sha(f)==pin.get('mock_backend_sha256'),'Mock forbidden in actual session')
  spec=importlib.util.spec_from_file_location('rf5_fresh_mock',f);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module.Hardware(p)
 need(not pin.get('mock_only'),'Mock session cannot access hardware');return Hardware()

def identity(p):
 need(load(p/'bridge/worker_exit.json')['actual_exit']==0,'Fresh Bridge worker must exit0')
 r=load(p/'bridge/result.json');need(r['status']=='ALL_LIVE_BRIDGE_IDENTITY_PASS_APP_START_REQUESTED' and r['MAC']==dep.MAC['bridge'] and r.get('application_reset_completed') is True,'Fresh Bridge identity/application-start gate missing')
 for image in dep.inputs()['images']['bridge']:
  f=Path(r['readbacks'][image['offset']]['path']);need(f.resolve().is_relative_to((p/'bridge').resolve()) and f.stat().st_size==image['bytes'] and sha(f)==image['sha256'],'Fresh readback changed/provenance mismatch')
 return r

def bridge_read(p,hw,state):
 out=p/'bridge';device=None;state.update(write_performed=False,erase_performed=False,reused_bytes=0,identity_status='INCOMPLETE',application_reset_completed=False)
 def event(op,**kw):
  append(out/'operations.jsonl',dict(utc=UTC(),op=op,**kw));state['stage']=op;save(out/'state.json',state);print(op,json.dumps(kw),flush=True)
 try:
  event('FRESH_ROM_CONNECT',before='default_reset',attempts=1,baud=BAUD)
  device=hw.connect_rom();state['serial_settings_ROM']=hw.settings(device)
  mac=':'.join(f'{x:02x}' for x in device.read_mac());state['MAC']=mac;event('ROM_MAC',observed=mac,expected=dep.MAC['bridge']);need(mac==dep.MAC['bridge'],'Wrong Bridge MAC; no stub upload/flash reads')
  event('STANDARD_RAM_STUB_UPLOAD');device=device.run_stub();need(device.IS_STUB,'Standard RAM stub not active');state['serial_settings_stub']=hw.settings(device)
  device.flash_set_parameters(2*1024*1024)  # RAM driver geometry only; no flash write/erase.
  for image in sorted(dep.inputs()['images']['bridge'],key=lambda x:int(x['offset'],16)):
   file=out/f'bridge_{image["offset"]}_readback.bin';need(not file.exists(),'Readback destination exists')
   event('READ_FLASH_ONCE',offset=image['offset'],bytes=image['bytes'],output=str(file),SDK_API='esptool.cmds.read_flash',cache_reuse=False)
   start=time.monotonic()
   try:hw.read_image(device,image,file)
   except BaseException as exc:
    append(out/'operations.jsonl',dict(utc=UTC(),op='READ_FLASH_FAILED',offset=image['offset'],error=type(exc).__name__+': '+str(exc),elapsed_s=time.monotonic()-start));raise
   exists=file.exists();actual=file.stat().st_size if exists else None;digest=sha(file) if exists else None
   valid=exists and actual==image['bytes'] and digest==image['sha256'] and file.read_bytes()==(R/image['path']).read_bytes()
   event('READ_FLASH_RESULT',offset=image['offset'],actual_bytes=actual,sha256=digest,byte_identity=valid,elapsed_s=time.monotonic()-start)
   need(valid,'Live image mismatch/short read: preserve evidence; no retry/reflash')
   state['readbacks'][image['offset']]=dict(path=str(file),bytes=actual,sha256=digest,scope='ALL LIVE THIS FRESH ROM SESSION; no old chunks')
  state['identity_status']='ALL_THREE_IMAGES_BYTE_AND_SHA256_PASS';event('FULL_IDENTITY_PASS')
  # This is the ONLY application reset, after all three full readbacks pass.
  state['application_reset_requested']=True;event('APPLICATION_RESET_AFTER_FULL_IDENTITY');device.hard_reset();state['application_reset_completed']=True
  state['status']='ALL_LIVE_BRIDGE_IDENTITY_PASS_APP_START_REQUESTED'
 finally:
  if device is not None:device._port.close()

def worker(p,action):
 pin=checks(p);out=p/('bridge' if action=='read' else 'stm32');need((p/(action+'.once')).exists(),'No operator authorization');once(out/'worker.once',dict(utc=UTC()))
 hw=backend(p,pin);state=dict(action=action,status='IN PROGRESS',readbacks={},started_utc=UTC());started=time.monotonic()
 def deadline(sig,frame):raise TimeoutError('Fixed fresh identity/deployment worker deadline; no retry')
 signal.signal(signal.SIGALRM,deadline);signal.alarm(600 if action=='read' else 90)
 class Tee:
  def __init__(self,f):self.f=f
  def write(self,t):self.f.write(t);self.f.flush();sys.__stdout__.write(t);sys.__stdout__.flush();return len(t)
  def flush(self):self.f.flush();sys.__stdout__.flush()
 try:
  with (out/'worker.log').open('x') as log,contextlib.redirect_stdout(Tee(log)),contextlib.redirect_stderr(Tee(log)):
   try:
    state['USB']=hw.preflight('bridge' if action=='read' else 'stm32');save(out/'state.json',state)
    if action=='read':bridge_read(p,hw,state)
    else:
     identity(p);state['role']='stm32';dep.run_stm(p,out,hw,dep.inputs(),state);state['status']='FLASH_VERIFY_FULL_READBACK_IDENTITY_PASS'
   except BaseException:traceback.print_exc();raise
 except BaseException as exc:
  state['status']='FAIL/INCOMPLETE';state['error']=type(exc).__name__+': '+str(exc);dep.latch(p,action,state['error']);raise
 finally:
  signal.alarm(0);state.update(ended_utc=UTC(),elapsed_s=time.monotonic()-started);save(out/'result.json',state)
 print(state['status']+'. VM disconnected; failed old sessions unchanged.',flush=True)

def perform(p,action):
 pin=checks(p)
 if action=='stm32':identity(p)
 need(not (p/(action+'.once')).exists(),'One attempt already consumed; no retry')
 hw=backend(p,pin);out=p/('bridge' if action=='read' else 'stm32');save(out/'usb_preflight.json',dict(utc=UTC(),**hw.preflight('bridge' if action=='read' else 'stm32')))
 phrase='BRIDGE FRESH ROM READ ONLY VM OFF' if action=='read' else 'STM32F407VET6 '+dep.SN+' VM OFF'
 print('Physically identify the named board/cable. Close all serial/debug owners. No Hand operation; VM physically disconnected.',flush=True)
 need(input('Type '+phrase+': ')==phrase,'Physical/reset/read-only authorization missing')
 once(p/(action+'.once'),dict(utc=UTC(),physical_attestation=phrase));command=[sys.executable,'-B',str(Path(__file__).resolve()),'--session',str(p),'worker',action]
 limit=610 if action=='read' else 100;save(out/'worker_launch.json',dict(argv=command,timeout_s=limit,utc=UTC()));child=subprocess.Popen(command)
 try:code=child.wait(limit)
 except BaseException as exc:
  if child.poll() is None:child.send_signal(signal.SIGINT)
  try:child.wait(6)
  except subprocess.TimeoutExpired:child.kill();child.wait()
  dep.latch(p,action,str(exc));raise
 finally:save(out/'worker_exit.json',dict(utc=UTC(),actual_exit=child.returncode))
 need(code==0,'Fresh session failed; stop, preserve evidence, no retry')
 if action=='read':identity(p);print('FRESH BRIDGE FULL IDENTITY PASS. Application start requested. STM32 step is now eligible.')

def c0(p):
 pin=checks(p);br=identity(p);sr=load(p/'stm32/result.json');need(sr['status']=='FLASH_VERIFY_FULL_READBACK_IDENTITY_PASS' and load(p/'stm32/worker_exit.json')['actual_exit']==0,'STM32 identity not PASS')
 records={'hand':load(OLD/'hand/result.json'),'bridge':br,'stm32':sr};paths={}
 for role,images in dep.inputs()['images'].items():
  for image in images:
   f=Path(records[role]['readbacks'][image['offset']]['path']);root=OLD/'hand' if role=='hand' else p/role
   need(f.resolve().is_relative_to(root.resolve()) and f.stat().st_size==image['bytes'] and sha(f)==image['sha256'],'Readback identity/provenance mismatch');paths[(role,image['sha256'])]=str(f)
 vm=Path(pin['verification_session']);vp=load(vm/'pins.json');need(vp.get('mock_only')==pin['mock_only'],'Mock/actual mixing forbidden');need(not (vm/'ABORT.json').exists() and not (vm/'preflight.once').exists(),'VM-OFF session consumed/aborted');need(vp['manifest_sha256']==dep.inputs()['candidate_manifest_sha256'],'Wrong VM-OFF candidate')
 off=input('Type VM OFF: ');need(off=='VM OFF','VM confirmation missing');attest=input('Type DEPLOYED RF5 after all3 identity checks: ');need(attest=='DEPLOYED RF5','Deployment attestation missing');home=input('Exact current Home NetworkManager connection: ');need(home and home!='wheelchair-b-lite','Need Home profile')
 answers=[off,*[paths[(v['name'].split('/')[0],v['sha256'])] for v in vp['identity_images']],attest,home]
 save(p/'verification_preflight_inputs.json',dict(utc=UTC(),original_Hand_PASS=str(OLD/'hand/result.json'),original_failed_attempts=[str(OLD),str(FAILED)],fresh_Bridge=str(p/'bridge/result.json'),new_STM32=str(p/'stm32/result.json'),readbacks=answers[1:-2]))
 q=subprocess.run(['bash',str(vm/'terminal_c0_preflight.sh')],input='\n'.join(answers)+'\n',text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(p/'verification_preflight.log').write_text(q.stdout);save(p/'verification_preflight_exit.json',dict(utc=UTC(),actual_exit=q.returncode));print(q.stdout,end='');need(q.returncode==0,'VM-OFF C0 failed; keep ABORT')

def prepare(p,mock=False,verification=VM):
 preserved();read_api_contract();p.mkdir(parents=True,exist_ok=False)
 for n in ('bridge','stm32'):(p/n).mkdir()
 oldpin=load(OLD/'pins.json');_,cmds,loader,rom=dep.modules();target=sys.modules[rom.__module__].__file__;tools={**oldpin['tools'],str(Path(target).resolve()):sha(target)}
 pin=dict(mock_only=mock,mock_backend_sha256=sha(R/'tests/m10_rf5/fresh_identity_mock.py') if mock else None,helper_sha256=sha(__file__),historical_inventory_sha256=sha(INVENTORY),deployment_helper_sha256=sha(R/'tools/m10_rf5_deploy.py'),tools=tools,verification_session=str(verification),scripts={})
 import shlex
 prefix=shlex.join([dep.PYTHON,'-B','-u',str(Path(__file__).resolve()),'--session',str(p)])
 for file,action in [('terminal_f0_plan.sh','plan'),('terminal_f1_bridge_readonly.sh','read'),('terminal_f2_stm32.sh','stm32'),('terminal_c0_fresh_identity.sh','c0')]:
  (p/file).write_text('#!/usr/bin/env bash\nset -euo pipefail\ncd '+shlex.quote(str(R))+'\nexec '+prefix+' '+action+'\n')
 pin['scripts']={f.name:sha(f) for f in p.glob('*.sh')};save(p/'pins.json',pin);print('OFFLINE PREPARED, no devices:',p)

def main():
 a=argparse.ArgumentParser();a.add_argument('--session',type=Path,required=True);a.add_argument('action',choices=['prepare','plan','read','stm32','worker','c0']);a.add_argument('value',nargs='?');args=a.parse_args();p=args.session.resolve()
 if args.action=='prepare':prepare(p);return
 try:
  if args.action=='plan':checks(p);read_api_contract();print('OFFLINE PIN/API PASS: fresh ROM at115200; one stub;3 whole-image reads; no writes/erase; no cached chunks; app reset only after full PASS.')
  elif args.action=='worker':need(args.value in ('read','stm32'),'Invalid worker');worker(p,args.value)
  elif args.action=='c0':c0(p)
  else:perform(p,args.action)
 except BaseException as exc:dep.latch(p,args.action,type(exc).__name__+': '+str(exc));raise
if __name__=='__main__':main()
