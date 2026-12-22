"""One operator-only RF5 readback continuation; no Bridge write/erase/upload.
Original failed deployment is immutable. Separate bounded app-start/STM32 steps
require verified recovery; Hand PASS is referenced, never redeployed or fabricated.
"""
from pathlib import Path
import argparse,contextlib,datetime,hashlib,importlib.util,json,os,signal,subprocess,sys,time
import m10_rf5_deploy as dep
R=dep.R
SOURCE=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/deploy_20261217_01'
REVIEW=R/'docs/testing/evidence/M10_RF5/bridge_readback_recovery_20261217_01'
INVENTORY=REVIEW/'original_attempt_inventory.json'
VM=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261217_01'
CHUNK=1024
UTC=dep.UTC;load=dep.load;save=dep.save;sha=dep.sha;need=dep.need;once=dep.once;append=dep.append

def audit_source(source,inventory):
 need(source.resolve()!=Path('/'),'Invalid source root')
 for name,v in inventory.items():
  path=R/name;need(path.resolve().is_relative_to(source.resolve()),'Source inventory escapes original root')
  need(path.is_file() and path.stat().st_size==v['bytes'] and sha(path)==v['sha256'],'Original evidence changed: '+name)
 # No new hardware operations may have occurred in the original aborted session.
 actual={str(p.relative_to(R)) for p in source.rglob('*') if p.is_file()};need(actual==set(inventory),'Original attempt inventory changed')
 m=dep.inputs();need(load(source/'ABORT.json')['actor']=='bridge','Original Bridge ABORT missing')
 hand=load(source/'hand/result.json');need(hand['status']=='FLASH_VERIFY_FULL_READBACK_IDENTITY_PASS' and load(source/'hand/worker_exit.json')['actual_exit']==0,'Retained Hand not PASS')
 need(hand['MAC']==dep.MAC['hand'],'Wrong retained Hand MAC')
 bridge=load(source/'bridge/result.json');need(bridge['status']=='FAIL/INCOMPLETE' and load(source/'bridge/worker_exit.json')['actual_exit']==1,'Preserve exact original Bridge failure')
 need(bridge['MAC']==dep.MAC['bridge'] and bridge['write_returned'],'Bridge prior write not complete')
 need(bridge['error']=='FatalError: Packet content transfer stopped (received 3969 bytes)','Unexpected original failure')
 need(not (source/'stm32.once').exists() and not list((source/'stm32').iterdir()),'Original STM32 already attempted')
 # Verify retained Hand full identity, not merely its summary.
 for image in m['images']['hand']:
  f=Path(hand['readbacks'][image['offset']]['path']);need(f.resolve().is_relative_to((source/'hand').resolve()),'Hand readback provenance')
  need(f.stat().st_size==image['bytes'] and sha(f)==image['sha256'],'Retained Hand full readback changed')
 ops=[json.loads(x) for x in (source/'bridge/operations.jsonl').read_text().splitlines()];text=(source/'bridge/worker.log').read_text();images=sorted(m['images']['bridge'],key=lambda v:int(v['offset'],16))
 writes=[x for x in ops if x['stage']=='WRITE_ONCE'];need(len(writes)==1 and text.count('Hash of data verified.')==3,'Unique prior write/all3 MD5 not proven')
 import re
 args=['write_flash','--flash_mode','dio','--flash_size','2MB','--flash_freq','40m']
 for image in images:
  args += [image['offset'],str(R/image['path'])]
  need(re.search(r'Wrote '+str(image['bytes'])+r' bytes(?: \([^)]*\))? at 0x'+format(int(image['offset'],16),'08x')+r'\b',text),'Missing prior write size/address')
 need(writes[0]['equivalent_esptool_arguments']==args,'Prior write arguments differ')
 need(not any(x['stage']=='APPLICATION_RESET_AFTER_IDENTITY' for x in ops),'Original Bridge unexpectedly started')
 cached=[]
 for op in ops:
  if op['stage']!='READ_CHUNK':continue
  address=int(op['address'],16);n=op['bytes'];image=next((v for v in images if int(v['offset'],16)<=address and address+n<=int(v['offset'],16)+v['bytes']),None)
  need(image is not None and op['verified'] is True and n==op['requested_bytes'],'Unverified/out-of-range retained chunk')
  f=source/'bridge'/op['file'];offset=address-int(image['offset'],16);data=f.read_bytes()
  need(len(data)==n and sha(f)==op['sha256'] and data==(R/image['path']).read_bytes()[offset:offset+n],'Retained chunk byte/hash mismatch')
  cached.append(dict(address=address,bytes=n,path=str(f),sha256=op['sha256'],region=image['offset']))
 cached.sort(key=lambda c:c['address']);missing=[]
 for image in images:
  start=int(image['offset'],16);at=start;end=start+image['bytes'];chunks=[c for c in cached if c['region']==image['offset']]
  for c in chunks:need(c['address']==at,'Gap/overlap in retained verified prefix');at+=c['bytes']
  full=source/'bridge'/f'bridge_{hex(start)}_readback.bin';data=b''.join(Path(c['path']).read_bytes() for c in chunks)
  need(full.read_bytes()==data==(R/image['path']).read_bytes()[:len(data)],'Original assembled prefix mismatch')
  while at<end:
   n=min(CHUNK,end-at);missing.append(dict(address=at,bytes=n,region=image['offset']));at+=n
 need(len(cached)==110 and sum(c['bytes'] for c in cached)==446848,'Unexpected retained readback coverage')
 need(len(missing)==387 and missing[0]['address']==0x76000 and sum(c['bytes'] for c in missing)==395936,'Unexpected recovery read plan')
 return dict(original_source=str(source),prior_write='ONE WRITE COMPLETED; three region MD5 PASS',cache=cached,requests=missing,images=images,scope='Full identity will combine original verified bytes +new live missing bytes; no claim of all-live reread. Requires no intervening flash writes.')

def checks(p):
 need(not (p/'ABORT.json').exists(),'Recovery ABORT latched; no retry')
 pins=load(p/'pins.json');need(sha(__file__)==pins['helper_sha256'] and sha(INVENTORY)==pins['source_inventory_sha256'],'Recovery helper/inventory changed')
 need(sha(R/'tools/m10_rf5_deploy.py')==pins['deployment_helper_sha256'],'Original deployment helper changed')
 for name,h in pins['tools'].items():need(sha(name)==h,'Pinned loader/tool changed')
 for name,h in pins['scripts'].items():need(sha(p/name)==h,'Recovery wrapper changed')
 source=Path(pins['source']);plan=audit_source(source,load(INVENTORY));need(plan==load(p/'plan.json'),'Recovery plan changed')
 return pins,plan

class Hardware:
 def preflight(self,role):return dep.Hardware().preflight(role)
 def connect(self):
  import serial
  _,_,_,rom=dep.modules();port=serial.Serial(port=None,baudrate=38400,timeout=3,exclusive=True)
  port.dtr=False;port.rts=False;port.port=dep.PORT['bridge'];port.open()
  try:
   chip=rom(port,38400);chip.connect(mode='no_reset',attempts=1)
   need(chip.sync_stub_detected,'Existing RAM stub unavailable; stop. No reset/upload/reflash fallback.')
   device=rom.STUB_CLASS(chip)  # Wrap detected stub; NEVER run_stub or upload.
   need(port.baudrate==38400 and port.bytesize==8 and port.parity=='N' and port.stopbits==1 and not port.xonxoff and not port.rtscts and not port.dsrdtr,'Unexpected serial transfer settings')
   return device,dict(baudrate=port.baudrate,bytesize=port.bytesize,parity=port.parity,stopbits=port.stopbits,timeout_s=port.timeout,flow_control='none',DTR=port.dtr,RTS=port.rts,reset=False,stub_upload=False)
  except BaseException:port.close();raise
 def cli(self,*args):return dep.Hardware().cli(*args)

def backend(p,pins):
 mock=os.environ.get('M10_RF5_RECOVERY_MOCK_BACKEND')
 if mock:
  need(pins.get('mock_only') is True and sha(mock)==pins.get('mock_backend_sha256'),'Mock backend forbidden in real recovery')
  spec=importlib.util.spec_from_file_location('rf5_recovery_mock',mock);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module.Hardware(p)
 need(not pins.get('mock_only'),'Mock recovery cannot access physical hardware');return Hardware()

def bridge_identity(p,plan):
 need(load(p/'bridge/worker_exit.json')['actual_exit']==0,'Bridge readback worker did not exit0')
 r=load(p/'bridge/result.json');need(r['status']=='COMPLETE_IDENTITY_PASS_PRIOR_WRITE_CACHED_AND_LIVE' and r['MAC']==dep.MAC['bridge'],'Bridge recovered identity incomplete')
 need(r['prior_write_source']==plan['original_source'],'Prior-write provenance differs')
 for image in plan['images']:
  f=Path(r['readbacks'][image['offset']]['path']);need(f.resolve().is_relative_to((p/'bridge').resolve()),'Recovered readback escapes new session')
  need(f.stat().st_size==image['bytes'] and sha(f)==image['sha256'],'Recovered full identity changed')
 return r

def readback(p,hw,plan,state):
 out=p/'bridge';cache={};device=None
 for c in plan['cache']:
  file=out/f'cached_{c["address"]:08x}.bin'
  with file.open('xb') as f:f.write(Path(c['path']).read_bytes())
  need(sha(file)==c['sha256'],'Copied retained chunk differs');cache[c['address']]=dict(path=str(file),bytes=c['bytes'],origin=c['path'])
 save(out/'cache_provenance.json',plan['cache']);state['prior_write_source']=plan['original_source'];state['write_performed']=False;state['erase_performed']=False;state['reset_performed']=False;state['stub_uploaded']=False
 try:
  device,settings=hw.connect();state['serial_settings']=settings;save(out/'state.json',state)
  mac=':'.join(f'{x:02x}' for x in device.read_mac());state['MAC']=mac;append(out/'operations.jsonl',dict(utc=UTC(),op='READ_MAC',observed=mac));need(mac==dep.MAC['bridge'],'Wrong Bridge MAC; no flash read performed')
  print('Bridge live MAC PASS. Reading387 missing chunks,1024 bytes maximum; no retry.',flush=True)
  source={v['offset']:(R/v['path']).read_bytes() for v in plan['images']}
  for index,request in enumerate(plan['requests']):
   state['stage']='READ_MISSING';state['pending_request']=request;save(out/'state.json',state);start=time.monotonic()
   try:data=device.read_flash(request['address'],request['bytes'])
   except BaseException as exc:
    append(out/'operations.jsonl',dict(utc=UTC(),op='READ_MISSING',**request,status='FAILED/UNUSABLE',error=type(exc).__name__+': '+str(exc),elapsed_s=time.monotonic()-start));raise
   file=out/f'live_{request["address"]:08x}.bin'
   with file.open('xb') as f:f.write(data)
   offset=request['address']-int(request['region'],16);valid=len(data)==request['bytes'] and data==source[request['region']][offset:offset+request['bytes']]
   append(out/'operations.jsonl',dict(utc=UTC(),op='READ_MISSING',**request,file=file.name,actual_bytes=len(data),sha256=sha(file),verified=valid,elapsed_s=time.monotonic()-start))
   need(valid,'Short/corrupt readback: entire failed request unusable, no retry')
   cache[request['address']]=dict(path=str(file),bytes=len(data),origin='LIVE THIS SESSION')
   if index%25==0 or index==len(plan['requests'])-1:print('Verified',index+1,'/',len(plan['requests']),hex(request['address']),flush=True)
  for image in plan['images']:
   at=int(image['offset'],16);end=at+image['bytes'];file=out/f'bridge_{hex(at)}_readback.bin'
   with file.open('xb') as f:
    while at<end:
     c=cache[at];f.write(Path(c['path']).read_bytes());at+=c['bytes']
   need(at==end and file.stat().st_size==image['bytes'] and sha(file)==image['sha256'],'Full readback SHA256 mismatch')
   state['readbacks'][image['offset']]=dict(path=str(file),bytes=image['bytes'],sha256=sha(file),scope='Original verified bytes +new live missing bytes; prior successful programming verified')
  state['status']='COMPLETE_IDENTITY_PASS_PRIOR_WRITE_CACHED_AND_LIVE'
 finally:
  if device is not None:device._port.close()  # Leave stub running, NO application reset.


def work(p,action):
 pins,plan=checks(p);out=p/({'readback':'bridge','start-bridge':'bridge_start','stm32':'stm32'}[action]);need((p/(action+'.once')).exists(),'Operator authorization missing');once(out/'worker.once',dict(utc=UTC()))
 hw=backend(p,pins);state=dict(status='IN PROGRESS',action=action,readbacks={},started_utc=UTC());start=time.monotonic();device=None
 def expired(sig,frame):raise TimeoutError('Bounded recovery step expired; no retry')
 signal.signal(signal.SIGALRM,expired);signal.alarm(600 if action=='readback' else 90)
 class Tee:
  def __init__(self,f):self.f=f
  def write(self,s):self.f.write(s);self.f.flush();sys.__stdout__.write(s);sys.__stdout__.flush();return len(s)
  def flush(self):self.f.flush();sys.__stdout__.flush()
 try:
  with (out/'worker.log').open('x') as log,contextlib.redirect_stdout(Tee(log)),contextlib.redirect_stderr(Tee(log)):
   state['USB']=hw.preflight('stm32' if action=='stm32' else 'bridge');save(out/'state.json',state)
   if action=='readback':readback(p,hw,plan,state)
   elif action=='start-bridge':
    bridge_identity(p,plan);device,settings=hw.connect();mac=':'.join(f'{x:02x}' for x in device.read_mac());need(mac==dep.MAC['bridge'],'Wrong Bridge before app start')
    state.update(MAC=mac,serial_settings=settings,reset_requested=True);save(out/'state.json',state);device.hard_reset();state['status']='BRIDGE_APPLICATION_START_REQUESTED_AFTER_FULL_IDENTITY'
   else:
    bridge_identity(p,plan);need(load(p/'bridge_start/result.json')['status']=='BRIDGE_APPLICATION_START_REQUESTED_AFTER_FULL_IDENTITY' and load(p/'bridge_start/worker_exit.json')['actual_exit']==0,'Start verified Bridge first')
    state['role']='stm32';dep.run_stm(p,out,hw,dep.inputs(),state);state['status']='FLASH_VERIFY_FULL_READBACK_IDENTITY_PASS'
 except BaseException as exc:
  state['status']='FAIL/INCOMPLETE';state['error']=type(exc).__name__+': '+str(exc);dep.latch(p,action,state['error']);raise
 finally:
  if device is not None:device._port.close()
  signal.alarm(0);state.update(ended_utc=UTC(),elapsed_s=time.monotonic()-start);save(out/'result.json',state)
 print(state['status']+'; original deployment ABORT unchanged. VM remains disconnected.',flush=True)

def perform(p,action):
 pins,plan=checks(p);hw=backend(p,pins)
 if action!='readback':bridge_identity(p,plan)
 if action=='stm32':need(load(p/'bridge_start/worker_exit.json')['actual_exit']==0,'Verified Bridge app start required')
 need(not (p/(action+'.once')).exists(),'One attempt already consumed')
 metadata=hw.preflight('stm32' if action=='stm32' else 'bridge');out=p/({'readback':'bridge','start-bridge':'bridge_start','stm32':'stm32'}[action]);save(out/'usb_preflight.json',dict(utc=UTC(),**metadata))
 phrase={'readback':'BRIDGE READ ONLY NO WRITES VM OFF','start-bridge':'START VERIFIED BRIDGE VM OFF','stm32':'STM32F407VET6 '+dep.SN+' VM OFF'}[action]
 print('Physically identify board and cable; close all owners. VM disconnected. No Hand operation.',flush=True)
 need(input('Type '+phrase+': ')==phrase,'Explicit physical confirmation missing')
 if action=='readback':need(input('Type NO INTERVENING FLASH WRITES after confirming Bridge has not been reflashed since the failed attempt: ')=='NO INTERVENING FLASH WRITES','Cached evidence assumption not confirmed')
 once(p/(action+'.once'),dict(utc=UTC(),physical_attestation=phrase,scope=action));cmd=[sys.executable,'-B',str(Path(__file__).resolve()),'--session',str(p),'worker',action]
 save(out/'worker_launch.json',dict(argv=cmd,timeout_s=610 if action=='readback' else 100,utc=UTC()));child=subprocess.Popen(cmd)
 try:code=child.wait(610 if action=='readback' else 100)
 except BaseException as exc:
  if child.poll() is None:child.send_signal(signal.SIGINT)
  try:child.wait(6)
  except subprocess.TimeoutExpired:child.kill();child.wait()
  dep.latch(p,action,str(exc));raise
 finally:save(out/'worker_exit.json',dict(utc=UTC(),actual_exit=child.returncode))
 need(code==0,'Recovery step failed; stop, no retry')
 if action=='readback':bridge_identity(p,plan);print('FULL BRIDGE IDENTITY PASS (cached+live). No reset/write. Next separate command starts this verified app.')


def c0(p):
 pins,plan=checks(p);bridge=bridge_identity(p,plan);need(load(p/'bridge_start/worker_exit.json')['actual_exit']==0,'Bridge app not started')
 sr=load(p/'stm32/result.json');need(sr['status']=='FLASH_VERIFY_FULL_READBACK_IDENTITY_PASS' and load(p/'stm32/worker_exit.json')['actual_exit']==0,'STM32 not identity PASS')
 source=Path(plan['original_source']);hand=load(source/'hand/result.json');records={'hand':hand,'bridge':bridge,'stm32':sr};images=dep.inputs()['images'];paths={}
 for role,parts in images.items():
  for image in parts:
   f=Path(records[role]['readbacks'][image['offset']]['path']);root=source/'hand' if role=='hand' else p/role
   need(f.resolve().is_relative_to(root.resolve()) and f.stat().st_size==image['bytes'] and sha(f)==image['sha256'],'Wrong readback provenance/identity')
   paths[(role,image['sha256'])]=str(f)
 vm=Path(pins['verification_session']);vp=load(vm/'pins.json');need(vp.get('mock_only')==pins['mock_only'],'Mock/actual session mixing forbidden')
 need(not (vm/'ABORT.json').exists() and not (vm/'preflight.once').exists(),'VM-OFF session already consumed')
 need(vp['manifest_sha256']==dep.inputs()['candidate_manifest_sha256'],'VM-OFF candidate mismatch')
 ans=input('Type VM OFF: ');need(ans=='VM OFF','VM confirmation missing');attest=input('Type DEPLOYED RF5 after checking all3 identities: ');need(attest=='DEPLOYED RF5','Deployment confirmation missing');home=input('Exact current Home NetworkManager connection name: ');need(home and home!='wheelchair-b-lite','Need Home profile')
 responses=[ans,*[paths[(v['name'].split('/')[0],v['sha256'])] for v in vp['identity_images']],attest,home]
 save(p/'verification_preflight_inputs.json',dict(utc=UTC(),original_Hand_PASS=str(source/'hand/result.json'),original_Bridge_FAIL=str(source/'bridge/result.json'),recovered_Bridge_identity=str(p/'bridge/result.json'),STM32=str(p/'stm32/result.json'),readbacks=responses[1:-2],scope='Original FAIL/ABORT retained; no copy or rewrite of historical verdicts'))
 r=subprocess.run(['bash',str(vm/'terminal_c0_preflight.sh')],input='\n'.join(responses)+'\n',text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(p/'verification_preflight.log').write_text(r.stdout);save(p/'verification_preflight_exit.json',dict(actual_exit=r.returncode,utc=UTC()));print(r.stdout,end='');need(r.returncode==0,'VM-OFF C0 failed; preserve its ABORT')


def prepare(p,mock=False,source=SOURCE,verification=VM):
 plan=audit_source(source,load(INVENTORY));p.mkdir(parents=True,exist_ok=False)
 for folder in ('bridge','bridge_start','stm32'):(p/folder).mkdir()
 oldpin=load(SOURCE/'pins.json');pin=dict(mock_only=mock,mock_backend_sha256=sha(R/'tests/m10_rf5/recovery_mock.py') if mock else None,helper_sha256=sha(__file__),deployment_helper_sha256=sha(R/'tools/m10_rf5_deploy.py'),source_inventory_sha256=sha(INVENTORY),source=str(source),verification_session=str(verification),tools=oldpin['tools'],scripts={})
 import shlex
 prefix=shlex.join([dep.PYTHON,'-B','-u',str(Path(__file__).resolve()),'--session',str(p)])
 for file,action in [('terminal_r0_plan.sh','plan'),('terminal_r1_readback.sh','readback'),('terminal_r2_start_bridge.sh','start-bridge'),('terminal_r3_stm32.sh','stm32'),('terminal_c0_recovered_identity.sh','c0')]:
  (p/file).write_text('#!/usr/bin/env bash\nset -euo pipefail\ncd '+shlex.quote(str(R))+'\nexec '+prefix+' '+action+'\n')
 pin['scripts']={f.name:sha(f) for f in p.glob('*.sh')};save(p/'pins.json',pin);save(p/'plan.json',plan);print('OFFLINE PREPARED:',p)

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--session',type=Path,required=True);parser.add_argument('action',choices=['prepare','plan','readback','start-bridge','stm32','worker','c0']);parser.add_argument('value',nargs='?');a=parser.parse_args();p=a.session.resolve()
 if a.action=='prepare':prepare(p);return
 try:
  if a.action=='plan':
   _,plan=checks(p);print(json.dumps(dict(retained_chunks=len(plan['cache']),retained_bytes=sum(c['bytes'] for c in plan['cache']),new_reads=len(plan['requests']),new_bytes=sum(c['bytes'] for c in plan['requests']),first_missing=hex(plan['requests'][0]['address']),reset=False,stub_upload=False,flash_write=False,original_FAIL_preserved=True),indent=2))
  elif a.action=='worker':need(a.value in ('readback','start-bridge','stm32'),'Invalid worker action');work(p,a.value)
  elif a.action=='c0':c0(p)
  else:perform(p,a.action)
 except BaseException as exc:dep.latch(p,a.action,type(exc).__name__+': '+str(exc));raise
if __name__=='__main__':main()
