"""Operator-only approved RF5 deployment. prepare/plan/tests are device-free.
Firmware/runtime/build inputs are never edited. No retry after a latched ABORT.
One ESP ROM connection, one write, all-live full byte readback, one final app reset.
"""
from pathlib import Path
from types import SimpleNamespace
import argparse,ast,contextlib,datetime,hashlib,importlib.util,io,json,os,re,signal,subprocess,sys,time
R=Path(__file__).resolve().parents[1]
M=R/'docs/testing/evidence/M10_RF5/build_20261217_02/deployment_manifest.json'
M_SHA='3fb5b497c8bc0e74fdad86eb5dd695d7f4d6a050127c5e2429372711ce1232a1'
HEAD='15e72f781694528d7d95ac03d8ff646de6bb00b1'
PYTHON='/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python'
MAC={'hand':'38:18:2b:2e:e9:d4','bridge':'38:3e:51:cb:11:dc'}
PORT={role:'/dev/serial/by-path/pci-0000:00:14.0-usb-0:'+slot+':1.0-port0' for role,slot in [('hand','4'),('bridge','2')]}
SN='37FF71064E57343643E71443'
APP={'hand':'14c539cdf42470a90496082415f8bdb4c13a45ccb0337eab391f8017dc2c7d31','bridge':'a66b641312f996d4a735352828a28c003242304c665d61fcb60bf1e8523c488c','stm32':'d839cf560dbeee142273c2a742f16621cd583b6a7859db2708b6c2de538b627a'}
UTC=lambda:datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def need(value,why):
 if not value:raise RuntimeError(why)
def load(p):return json.loads(Path(p).read_text())
def save(p,v):
 q=Path(str(p)+'.tmp');q.write_text(json.dumps(v,indent=2)+'\n');q.replace(p)
def append(p,v):
 with Path(p).open('a') as f:f.write(json.dumps(v)+'\n');f.flush()
def once(p,v):
 with Path(p).open('x') as f:json.dump(v,f);f.flush();os.fsync(f.fileno())
def latch(p,actor,error):
 try:once(p/'ABORT.json',dict(utc=UTC(),actor=actor,error=error))
 except FileExistsError:pass
def programmer():
 values=list(Path('/opt/st/stm32cubeide_2.2.0/plugins').glob('com.st.stm32cube.ide.mcu.externaltools.cubeprogrammer.*/tools/bin/STM32_Programmer_CLI'))
 need(len(values)==1,'Require one pinned CubeProgrammer CLI');return values[0]
def modules():
 import esptool,esptool.cmds,esptool.loader
 from esptool.targets.esp32 import ESP32ROM
 need(esptool.__version__=='4.13.0','Use pinned IDF esptool4.13.0')
 return esptool,esptool.cmds,esptool.loader,ESP32ROM
def inputs():
 need(sha(M)==M_SHA,'Reviewed deployment manifest changed');m=load(M)
 need(m['runtime_checkpoint']==HEAD and m['obstacles']==dict(STM32_OBSTACLE=0,physical_path_linked=False,DEMO_DEGRADED_enabled=False,protection_claimed=False),'Candidate/config mismatch')
 need(sha(R/m['candidate_manifest'])==m['candidate_manifest_sha256'],'Candidate manifest changed')
 for role,images in m['images'].items():
  for v in images:need((R/v['path']).stat().st_size==v['bytes'] and sha(R/v['path'])==v['sha256'],'Artifact mismatch: '+v['path'])
  app=next(v for v in images if int(v['offset'],16)==(0x08000000 if role=='stm32' else 0x10000));need(app['sha256']==APP[role],'Wrong/rejected application')
 # Offline loader transform must be a byte-for-byte NOP with the reviewed flash settings.
 _,cmds,_,rom=modules()
 for role in ('hand','bridge'):
  for v in m['images'][role]:
   raw=(R/v['path']).read_bytes();args=SimpleNamespace(chip='esp32',flash_mode='dio',flash_freq='40m',flash_size='2MB')
   with contextlib.redirect_stdout(io.StringIO()):effective=cmds._update_image_flash_params(rom,int(v['offset'],16),args,raw)
   need(effective==raw,'esptool would alter reviewed image bytes')
 return m

def args_for(images,handles):
 return SimpleNamespace(chip='esp32',flash_mode='dio',flash_freq='40m',flash_size='2MB',compress=True,no_compress=False,no_stub=False,force=False,encrypt=False,encrypt_files=None,ignore_flash_encryption_efuse_setting=False,erase_all=False,addr_filename=[(int(v['offset'],16),f) for v,f in zip(images,handles)])
def verify_api_arguments():
 _,cmds,_,_=modules();tree=ast.parse(Path(cmds.__file__).read_text());fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='write_flash')
 attrs={n.attr for n in ast.walk(fn) if isinstance(n,ast.Attribute) and isinstance(n.value,ast.Name) and n.value.id=='args'}
 need(attrs<=vars(args_for([],[])).keys(),'Installed write_flash API contract changed')
 return sorted(attrs)
def check_session(p):
 need(not (p/'ABORT.json').exists(),'Deployment ABORT latched; no retry')
 pin=load(p/'pins.json');need(sha(__file__)==pin['helper_sha256'] and sha(M)==pin['deployment_manifest_sha256'],'Deployment helper/pin changed')
 for n,h in pin['tools'].items():need(sha(n)==h,'Toolchain/loader changed: '+n)
 for n,h in pin.get('scripts',{}).items():need(sha(p/n)==h,'Deployment wrapper changed: '+n)
 inputs();return pin

def normalize_stlink_serial(raw):
 # Linux may expose the USB string as UTF-8 encoding of its Latin-1 bytes.
 # Accept either that exact reversible representation or the canonical hex SN.
 raw=raw.removesuffix(b'\n')
 if re.fullmatch(rb'[0-9A-Fa-f]{24}',raw):return raw.decode('ascii').upper()
 value=raw.decode('utf-8').encode('latin-1')
 if len(value)!=12:raise ValueError('Malformed ST-Link serial representation')
 return value.hex().upper()

def find_stlink(sysfs=Path('/sys/bus/usb/devices'),usb=Path('/dev/bus/usb')):
 matches=[]
 for serial in sysfs.glob('*/serial'):
  try:
   if normalize_stlink_serial(serial.read_bytes())==SN:matches.append(serial.parent)
  except (OSError,ValueError):continue
 need(len(matches)==1,'Expected ST-Link SN not uniquely present')
 probe=matches[0]
 need((probe/'idVendor').read_text().strip()=='0483' and (probe/'idProduct').read_text().strip()=='3748','Expected ST-Link VID/PID 0483:3748')
 return probe,usb/f'{int((probe/"busnum").read_text()):03}'/f'{int((probe/"devnum").read_text()):03}'

class Hardware:
 def preflight(self,role):
  if role in PORT:
   p=Path(PORT[role]);need(p.exists(),'Missing '+role+' by-path; do not remap')
   dev=p.resolve();need(os.access(dev,os.R_OK|os.W_OK),'Serial permission denied')
  else:
   probe,dev=find_stlink()
   need(dev.exists() and os.access(dev,os.R_OK|os.W_OK),'ST-Link USB permission denied')
  f=subprocess.run(['fuser','-s',str(dev)],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
  need(f.returncode==1,'Busy or unverifiable device: '+str(dev))
  result=dict(expected_by_path=PORT.get(role),resolved=str(dev),STLink_SN=SN if role=='stm32' else None,fuser_exit=f.returncode)
  if role=='stm32':result.update(sysfs_path=str(probe),VID='0483',PID='3748',serial_raw_hex=(probe/'serial').read_bytes().hex().upper())
  return result
 def connect(self,role):
  import serial
  _,_,loader,rom=modules();loader.WRITE_BLOCK_ATTEMPTS=1
  port=serial.Serial(port=None,baudrate=38400,timeout=3,exclusive=True);port.dtr=False;port.rts=False;port.port=PORT[role];port.open()
  try:device=rom(port,38400);device.connect(mode='default_reset',attempts=1);return device
  except BaseException:port.close();raise
 def flash(self,device,images):
  _,cmds,_,_=modules()
  with contextlib.ExitStack() as stack:
   handles=[stack.enter_context((R/v['path']).open('rb')) for v in images]
   cmds.write_flash(device,args_for(images,handles))  # Built-in per-region MD5 verification.
 def cli(self,args,out,index,timeout):
  command=[str(programmer()),'-c','port=SWD','sn='+SN,'mode='+('NORMAL' if '-d' in args else 'HOTPLUG'),'freq=4000',*map(str,args)]
  print('CubeProgrammer argv:',json.dumps(command),flush=True);start=time.monotonic();record=dict(argv=command,utc=UTC(),timeout_s=timeout)
  try:p=subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=timeout);data=p.stdout;code=p.returncode
  except subprocess.TimeoutExpired as e:data=e.output or b'';code=124
  log=out/f'cli_{index:02}.txt';log.write_bytes(data);record.update(actual_exit=code,elapsed_s=time.monotonic()-start,log=log.name,sha256=sha(log));append(out/'commands.jsonl',record)
  need(code==0,'CubeProgrammer failed; no retry');text=re.sub(r'\x1b\[[0-9;]*[A-Za-z]','',data.decode(errors='replace'));print(text,flush=True);return text

def backend(p):
 pin=check_session(p);mock=os.environ.get('M10_RF5_DEPLOY_MOCK_BACKEND')
 if mock:
  need(pin.get('mock_only') is True and sha(mock)==pin.get('mock_backend_sha256'),'Mock backend forbidden in actual deployment')
  spec=importlib.util.spec_from_file_location('rf5_deploy_mock',mock);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module.Hardware(p)
 need(not pin.get('mock_only'),'Mock deployment cannot access hardware');return Hardware()

def run_esp(p,role,out,hw,m,state):
 images=sorted(m['images'][role],key=lambda v:int(v['offset'],16));device=None
 def event(stage,**kw):
  state['stage']=stage;append(out/'operations.jsonl',dict(stage=stage,utc=UTC(),**kw));save(out/'state.json',state)
  print(role.upper()+': '+stage+' '+json.dumps(kw),flush=True)
 try:
  event('ROM_CONNECT',port=PORT[role],baud=38400,attempts=1);device=hw.connect(role)
  observed=':'.join(f'{x:02x}' for x in device.read_mac());event('ROM_MAC',observed=observed,expected=MAC[role]);need(observed==MAC[role],'Wrong board MAC; no stub/flash write')
  state['MAC']=observed;event('RAM_STUB_UPLOAD');device=device.run_stub();device.WRITE_FLASH_ATTEMPTS=1;device.flash_set_parameters(2*1024*1024)
  argv=['write_flash','--flash_mode','dio','--flash_size','2MB','--flash_freq','40m']
  for image in images:argv +=[image['offset'],str(R/image['path'])]
  event('WRITE_ONCE',equivalent_esptool_arguments=argv,write_flash_attempts=1,write_block_attempts=1,erase_all=False)
  state['write_may_have_occurred']=True;save(out/'state.json',state);hw.flash(device,images);state['write_returned']=True
  for image in images:
   at=int(image['offset'],16);count=image['bytes'];full=out/f'{role}_{hex(at)}_readback.bin'
   with full.open('xb') as joined:
    for offset in range(0,count,4096):
     n=min(4096,count-offset);data=device.read_flash(at+offset,n);chunk=out/f'chunk_{at+offset:08x}.bin';chunk.write_bytes(data)
     expected=(R/image['path']).read_bytes()[offset:offset+n]
     valid=len(data)==n and data==expected;event('READ_CHUNK',address=hex(at+offset),bytes=len(data),requested_bytes=n,file=chunk.name,sha256=sha(chunk),verified=valid)
     need(valid,'Short/corrupt readback; preserve entire failed chunk, no retry');joined.write(data)
   need(full.stat().st_size==count and sha(full)==image['sha256'],'Full readback SHA256 mismatch')
   state['readbacks'][image['offset']]=dict(path=str(full),bytes=count,sha256=sha(full),status='ALL_LIVE_FULL_READBACK_PASS');event('IMAGE_IDENTITY_PASS',offset=image['offset'],sha256=sha(full))
  event('APPLICATION_RESET_AFTER_IDENTITY');device.hard_reset();state['application_reset_requested']=True
 finally:
  if device is not None:device._port.close()

def stm_identity(text):
 need(re.search(r'ST-LINK SN\s*:\s*'+SN+r'\b',text),'Wrong/missing ST-Link SN')
 need(re.search(r'Device ID\s*:\s*0x413\b',text,re.I),'Wrong target MCU family')
 need(re.search(r'(NVM|Flash) size\s*:\s*512\s*KBytes',text,re.I),'Wrong MCU flash capacity')
 need('Error:' not in text,'CubeProgrammer reports an error')
def run_stm(p,out,hw,m,state):
 image=m['images']['stm32'][0];need(image['offset']=='0x08000000','Wrong STM32 image address')
 state['stage']='READ_ONLY_TARGET_PREFLIGHT';save(out/'state.json',state)
 text=hw.cli(['-r32','0x1FFF7A10','12'],out,0,5);stm_identity(text)
 from b2_hardware import decode
 uid=decode(text,0x1FFF7A10,3);need(any(uid) and not all(x==0xffffffff for x in uid),'Missing/invalid MCU UID');state['MCU_UID_words']=[hex(x) for x in uid]
 state['stage']='FLASH_VERIFY_RESET';state['write_may_have_occurred']=True;save(out/'state.json',state)
 text=hw.cli(['-d',str(R/image['path']),'0x08000000','-v','-rst'],out,1,30);stm_identity(text)
 need('File download complete' in text and 'Download verified successfully' in text,'Flash verification not proven');state['write_returned']=True
 state['stage']='HOTPLUG_FULL_READBACK';save(out/'state.json',state);dest=out/'stm32_0x08000000_readback.bin'
 text=hw.cli(['-u','0x08000000',str(image['bytes']),str(dest)],out,2,5);stm_identity(text)
 need(dest.is_file() and dest.stat().st_size==image['bytes'] and sha(dest)==image['sha256'],'STM32 readback SHA256 mismatch')
 state['readbacks'][image['offset']]=dict(path=str(dest),bytes=image['bytes'],sha256=sha(dest),status='ALL_LIVE_FULL_READBACK_PASS')

def worker(p,role):
 check_session(p);out=p/role;need((p/(role+'.once')).exists() and (out/'authorization.json').exists(),'No operator deployment authorization')
 once(out/'worker.once',dict(utc=UTC(),PID=os.getpid()));hw=backend(p);m=inputs();started=time.monotonic();state=dict(role=role,utc=UTC(),status='IN PROGRESS',stage='PREFLIGHT',readbacks={},write_may_have_occurred=False)
 def deadline(sig,frame):raise TimeoutError('Fixed600s board deployment budget expired; no retry')
 signal.signal(signal.SIGALRM,deadline);signal.alarm(600)
 class Tee:
  def __init__(self,file):self.file=file
  def write(self,text):self.file.write(text);self.file.flush();sys.__stdout__.write(text);sys.__stdout__.flush();return len(text)
  def flush(self):self.file.flush();sys.__stdout__.flush()
 try:
  with (out/'worker.log').open('x') as log,contextlib.redirect_stdout(Tee(log)),contextlib.redirect_stderr(Tee(log)):
   state['USB']=hw.preflight(role);save(out/'state.json',state)
   if role=='stm32':run_stm(p,out,hw,m,state)
   else:run_esp(p,role,out,hw,m,state)
   state['status']='FLASH_VERIFY_FULL_READBACK_IDENTITY_PASS'
 except BaseException as exc:
  state['status']='FAIL/INCOMPLETE';state['error']=type(exc).__name__+': '+str(exc);latch(p,role,state['error']);raise
 finally:
  signal.alarm(0);state.update(ended_utc=UTC(),elapsed_s=time.monotonic()-started);save(out/'result.json',state)
 print(role.upper()+': FLASH/VERIFY/FULL READBACK IDENTITY PASS. VM stays disconnected. Evidence: '+str(out),flush=True)

def plan(p):
 check_session(p);verify_api_arguments();m=inputs()
 print('OFFLINE HASH/HEADER/API PASS. No device accessed. Manifest',M_SHA)
 for role in ('hand','bridge','stm32'):
  print(role,'port',PORT.get(role),'MAC',MAC.get(role),'ST-Link',SN if role=='stm32' else '')
  for image in sorted(m['images'][role],key=lambda x:int(x['offset'],16)):print(image['offset'],image['bytes'],image['sha256'],str(R/image['path']))

def deploy(p,role):
 check_session(p)
 for previous in {'hand':(),'bridge':('hand',),'stm32':('hand','bridge')}[role]:need(load(p/previous/'result.json')['status']=='FLASH_VERIFY_FULL_READBACK_IDENTITY_PASS',previous+' identity not PASS')
 need(not (p/(role+'.once')).exists(),'One-attempt marker exists; do not rerun')
 hw=backend(p);metadata=hw.preflight(role);save(p/role/'usb_preflight.json',dict(utc=UTC(),**metadata))
 expected=('STM32F407VET6 '+SN if role=='stm32' else role.upper()+' '+MAC[role])+' VM OFF'
 print('Physically trace cable to '+role.upper()+'. Close all consoles/debuggers. Keep all dead-man/K0 buttons released, Hand Neutral. VM physically disconnected.',flush=True)
 typed=input('Type '+expected+' to authorize only this board: ');need(typed==expected,'Physical board/VM confirmation missing')
 once(p/(role+'.once'),dict(utc=UTC(),role=role,physical_attestation=typed));save(p/role/'authorization.json',dict(utc=UTC(),typed=typed,manifest_sha256=M_SHA,scope='One operator deployment, no retry'))
 command=[sys.executable,'-B',str(Path(__file__).resolve()),'--session',str(p),'worker',role];save(p/role/'worker_launch.json',dict(argv=command,utc=UTC(),timeout_s=610))
 child=subprocess.Popen(command);code=None
 try:code=child.wait(timeout=610)
 except BaseException as exc:
  if child.poll() is None:child.send_signal(signal.SIGINT)
  try:child.wait(6)
  except subprocess.TimeoutExpired:child.kill();child.wait()
  latch(p,role,type(exc).__name__+': '+str(exc));raise
 finally:save(p/role/'worker_exit.json',dict(utc=UTC(),actual_exit=child.returncode))
 need(code==0,'Deployment worker failed; no retry');result=load(p/role/'result.json');need(result['status']=='FLASH_VERIFY_FULL_READBACK_IDENTITY_PASS','Identity incomplete')
 for image in inputs()['images'][role]:
  v=result['readbacks'][image['offset']];need(sha(v['path'])==image['sha256'],'Readback artifact changed after worker')
 print('NEXT BOARD only after this PASS; do not exercise mixed RF4/RF5. All3 identities required before B/A/C verification.')

def verification_preflight(p,verification):
 pin=check_session(p);m=inputs();readbacks={}
 for role,images in m['images'].items():
  need(load(p/role/'worker_exit.json')['actual_exit']==0,'Nonzero deployment worker')
  r=load(p/role/'result.json');need(r['status']=='FLASH_VERIFY_FULL_READBACK_IDENTITY_PASS' and r['role']==role,'Deployment incomplete/wrong board')
  if role in MAC:need(r['MAC']==MAC[role],'Deployment board MAC mismatch')
  else:need(len(r['MCU_UID_words'])==3,'MCU identity missing')
  for image in images:
   file=Path(r['readbacks'][image['offset']]['path']);need(file.resolve().is_relative_to((p/role).resolve()),'Readback provenance belongs to another board/session');need(file.stat().st_size==image['bytes'] and sha(file)==image['sha256'],'Deployment readback changed');readbacks[(role,image['sha256'])]=str(file)
 vp=load(verification/'pins.json');need(bool(pin.get('mock_only'))==bool(vp.get('mock_only')),'Mock/actual session mixing forbidden')
 need(vp['manifest_sha256']==m['candidate_manifest_sha256'],'Verification candidate differs')
 need(not (verification/'ABORT.json').exists() and not (verification/'preflight.once').exists(),'Verification session already consumed/aborted')
 vm=input('Type VM OFF after physically checking motor power remains disconnected: ');need(vm=='VM OFF','VM confirmation missing')
 attest=input('Type DEPLOYED RF5 after checking all3 board PASS records above: ');need(attest=='DEPLOYED RF5','Deployment attestation missing')
 home=input('Exact Home NetworkManager connection name (still on Home Wi-Fi): ');need(home and home!='wheelchair-b-lite','Need current Home profile')
 answers=[vm,*[readbacks[(v['name'].split('/')[0],v['sha256'])] for v in vp['identity_images']],attest,home]
 save(p/'verification_preflight_inputs.json',dict(utc=UTC(),vm=vm,attestation=attest,readback_paths=answers[1:-2],home_connection=home,scope='Physical attestations typed by operator; only verified readback paths inserted automatically'))
 proc=subprocess.run(['bash',str(verification/'terminal_c0_preflight.sh')],input='\n'.join(answers)+'\n',text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
 (p/'verification_preflight.log').write_text(proc.stdout);save(p/'verification_preflight_exit.json',dict(actual_exit=proc.returncode,utc=UTC()));print(proc.stdout,end='');need(proc.returncode==0,'Verification C0 failed; preserve its ABORT')

def prepare(p,mock=False,verification=None):
 m=inputs();verify_api_arguments();p.mkdir(parents=True,exist_ok=False)
 for role in ('hand','bridge','stm32'):(p/role).mkdir()
 _,cmds,loader,rom=modules();import esptool,serial
 tools={str(Path(x).resolve()):sha(x) for x in [esptool.__file__,cmds.__file__,loader.__file__,serial.__file__,programmer()]}
 pins=dict(mock_only=mock,mock_backend_sha256=sha(R/'tests/m10_rf5/deploy_mock.py') if mock else None,helper_sha256=sha(__file__),deployment_manifest_sha256=M_SHA,source_checkpoint=HEAD,tools=tools)
 save(p/'pins.json',pins);save(p/'operator_approval.json',dict(scope='User-approved operator deployment +one consolidated VM-OFF session',VM='PHYSICALLY DISCONNECTED',Codex_hardware_execution=False,firmware_rebuild=False))
 import shlex
 prefix=shlex.join([PYTHON,'-B','-u',str(Path(__file__).resolve()),'--session',str(p)])
 for name,tail in [('terminal_d0_hashes.sh','plan'),('terminal_d1_hand.sh','deploy hand'),('terminal_d2_bridge.sh','deploy bridge'),('terminal_d3_stm32.sh','deploy stm32')]:
  (p/name).write_text('#!/usr/bin/env bash\nset -euo pipefail\ncd '+shlex.quote(str(R))+'\nexec '+prefix+' '+tail+'\n')
 need(verification is None or mock,'Verification override is mock-only')
 verification=Path(verification) if verification is not None else R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261217_01'
 (p/'terminal_c0_from_deployment.sh').write_text('#!/usr/bin/env bash\nset -euo pipefail\ncd '+shlex.quote(str(R))+'\nexec '+prefix+' verification-preflight '+shlex.quote(str(verification))+'\n')
 pins['scripts']={f.name:sha(f) for f in p.glob('*.sh')};save(p/'pins.json',pins);save(p/'script_hashes.json',pins['scripts']);print('PREPARED ONLY; NO HARDWARE:',p)

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--session',type=Path,required=True);ap.add_argument('action',choices=['prepare','plan','deploy','worker','verification-preflight']);ap.add_argument('value',nargs='?');a=ap.parse_args();p=a.session.resolve()
 if a.action=='prepare':prepare(p);return
 try:
  if a.action=='plan':plan(p)
  elif a.action in ('deploy','worker'):
   need(a.value in ('hand','bridge','stm32'),'Need explicit board');(deploy if a.action=='deploy' else worker)(p,a.value)
  else:verification_preflight(p,Path(a.value).resolve())
 except BaseException as exc:
  latch(p,a.action,type(exc).__name__+': '+str(exc));raise
if __name__=='__main__':main()
