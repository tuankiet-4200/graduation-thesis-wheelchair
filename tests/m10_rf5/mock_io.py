"""Fake hardware for executing the exact assembled operator shell/Python scripts.
No serial, ST-Link, UDP, microphone or network API. All effects are temp files.
"""
from pathlib import Path
import io,json,os,queue,re,threading,time
from m10_rf5_operator import IO as RealIO,save,load,append,UTC
class IO(RealIO):
 def __init__(self,p):
  self.p=Path(p);self.dir=self.p/'mock_hardware';self.dir.mkdir(exist_ok=True);self.role_case=os.getenv('M10_MOCK_CASE','normal');self.actions=[];self.last_tick=0;self.child_kind=None
  self.message_counts={'bridge':0,'hand':0};self.last_input=0
 def trace(self,action,**kw):append(self.p/('mock_'+str(os.getpid())+'.jsonl'),dict(action=action,utc=UTC(),**kw))
 def get(self,key,default=0):
  p=self.dir/(key+'.json');return load(p) if p.exists() else default
 def set(self,key,value):save(self.dir/(key+'.json'),value)
 def sleep(self,n):time.sleep(min(n,.02 if load(self.p/'pins.json').get('remaining_only') and n>=.2 else .001))
 def prompt(self,text):
  self.trace('prompt',text=text)
  if os.getenv('M10_MOCK_USE_REAL_C0_INPUT')=='1':return input(text)
  if 'readback file for ' in text:
   name=text.split('readback file for ',1)[1][:-2];pins=load(self.p/'pins.json')
   image=next(i for i in pins['identity_images'] if i['name']==name)
   path=next(Path(load(self.p/'pins.json')['manifest_path']).parents[5]/n for n,h in pins['files'].items() if h==image['sha256']) if False else None
   from m10_rf5_operator import ROOT
   return str(next(ROOT/n for n,h in pins['files'].items() if h==image['sha256']))
  if 'Home NetworkManager' in text:return 'MockHome'
  if 'DEPLOYED RF5' in text:return 'DEPLOYED RF5'
  if 'Type ARM ONLY' in text:return 'ARM ONLY'
  if 'ONE MONITOR START' in text:return 'ONE MONITOR START VM OFF'
  if 'FAULT CLICK DONE' in text:
   self.send('hand','I hand_mode: REQUEST gesture=3 attempt=1 query=0\nI hand_mode: RESULT gesture=3 attempt=1 outcome=3 known=0 actual=0 epoch=0000000000000010\n');time.sleep(.02);return 'FAULT CLICK DONE'
  if 'Type HELD' in text:self.set('held',True);return 'HELD'
  if 'K0 BLOCKED' in text:return 'K0 BLOCKED'
  if 'Type RELEASED' in text:self.set('held',False);time.sleep(.03);return 'RELEASED'
  if 'Type RECOVERED' in text:self.set('fault',False);self.set('recoveries',1);return 'RECOVERED'
  if 'Type QUERY HAND' in text:
   self.send('hand','I hand_mode: REQUEST gesture=3 attempt=2 query=1\nI hand_mode: RESULT gesture=3 attempt=2 outcome=5 known=1 actual=1 epoch=0000000000000014\n');time.sleep(.04);return 'QUERY HAND'
  if 'VM OFF' in text:return 'VM OFF'
  raise AssertionError('Unscripted operator prompt '+text)
 def usb(self):
  self.trace('usb')
  if self.role_case in ('missing_usb','busy_usb'):raise RuntimeError(self.role_case)
  return dict(bridge='/dev/MOCK_BRIDGE',hand='/dev/MOCK_HAND')
 def send(self,role,text):
  folder=self.dir/role;folder.mkdir(exist_ok=True)
  count=len(list(folder.glob('*.txt')));(folder/f'{count:04}.txt').write_text(text)
 def serial(self,role):
  owner=self;self.trace('serial_open',role=role)
  class Port:
   last_hand=0
   boot_sent=False
   def read(self,n):
    single=load(owner.p/'pins.json').get('single_console')
    if single and not self.boot_sent:
     self.boot_sent=True
     return (b'p\x8cp\x00\n' if role=='hand' else b'')+b'rst:0x1 (POWERON_RESET),boot:0x13 (SPI_FAST_FLASH_BOOT)\n'
    if load(owner.p/'pins.json').get('serial_diagnostic') or single:
     if owner.role_case=='corrupt_console':return b'p\x8cp|\x00p\x80\x0c\xf0\xfc'
     if role=='hand' and time.monotonic()-self.last_hand>.2:
      self.last_hand=time.monotonic();return b'I (123) gesture: CONTROL_INPUT state=NEUTRAL reason=OK cal=1 need_neutral=0\n'
    folder=owner.dir/role;files=sorted(folder.glob('*.txt')) if folder.exists() else []
    index=owner.message_counts[role]
    if index<len(files):owner.message_counts[role]+=1;return files[index].read_bytes()
    return b''
   def write(self,data):
    owner.trace('serial_write',role=role,hex=data.hex());assert role=='bridge'
    mode=1 if b'hand' in data else 4;owner.set('selected',mode)
    if owner.role_case!='no_ack':owner.send('bridge',f'I voice: MODE_RESULT request={len(list((owner.dir/role).glob("*.txt")))+1 if (owner.dir/role).exists() else 1} outcome=10 selected={mode} state={3 if owner.get("fault",False) else 0} session=0000000000000010\n')
    return len(data)
   def close(self):owner.trace('serial_close',role=role)
  return Port()
 def serial_settings(self,port):return dict(MOCK_ONLY=True,baudrate=115200,bytesize=8,parity='N',stopbits=1)
 def snapshot_reader(self,s,segment):
  self.trace('snapshot_reader',segment=segment);tick=10000 if segment=='idle' else 100000;counter=0;started=None
  def sample():
   nonlocal tick,counter,started
   tick=(int(time.monotonic()*1000)&0xffffffff) if s.pins.get('independent_scope') else tick+250;counter+=1;starts=self.get('starts',0);fault=self.get('fault',False);ever=self.get('ever_fault',False)
   if starts and not ever:
    if started is None:started=(int(self.get('start_host_monotonic_s')*1000)&0xffffffff) if s.pins.get('independent_scope') else tick
    if ((tick-started)&0xffffffff)>=(440 if s.pins.get('independent_scope') else 500):self.set('fault',True);self.set('ever_fault',True);fault=ever=True
   active=starts and not ever
   a={name:0 for _,name in s.pins['snapshot']['fields']};d={name:0 for _,name in s.pins['diagnostics']['fields']}
   a.update(version=0xB2000003,profile=2,tick=tick,initialized=1,ack=counter,feedback_valid=1,stationary_ms=200,output_inhibited=int(not active),starts=starts,icr_starts=starts,generation=starts,icr_stops=self.get('stops'),recoveries=self.get('recoveries'),start_ms=started or 0,stop_ms=(started or 100000)+440 if ever else 0,icr_state=3 if fault else 2 if active else 0,command=1 if active else 0)
   if active:a.update(authorized=1,drive_permit=1,stby=1,ccr1=100,ccr2=100,pi_enabled_mask=3,target_right_millirpm=30000,target_left_millirpm=30000)
   if ever:a.update(first_valid=1,first_tick=100440,first_origin=8,first_stage=4,first_monitor_reason=1,first_monitor_start_ms=100000,first_monitor_trip_ms=100440)
   if fault:a.update(icr_fault=4,faults=8)
   if self.role_case=='repeated_start' and counter>=2:a.update(starts=2,icr_starts=2,generation=2)
   d.update(version=0xB2D20002,ack=counter,selected=self.get('selected',4),released=int(not self.get('held',False)),accepted_live=1)
   return dict(utc=UTC(),monotonic_s=time.monotonic(),snapshot=a,diagnostics=d)
  return sample
 def physical_triple(self,mode,id):
  self.set('selected',mode)
  self.send('hand',f'I hand_mode: REQUEST gesture={id} attempt=1 query=0\nI hand_mode: RESULT gesture={id} attempt=1 outcome=1 known=1 actual={mode} epoch=0000000000000010\n')
  self.send('bridge',f'I voice: MODE_RESULT request={20+id} outcome=10 selected={mode} state=0 session=0000000000000010\nI hand_mode: RESULT gesture={id} attempt=1 outcome=1 actual={mode} submitted=1\n')
  time.sleep(.03)
 def child(self,argv,env,out):
  self.trace('child',argv=argv);owner=self;out=Path(out)
  if '--interactive-mic' in argv:
   self.child_kind='idle';self.actions=['/pause','/gate triple_hand','/gate setup_held','/gate held_ready','/gate held_checked','/gate triple_voice','/resume','/gate resumed','/quit'] if load(self.p/'pins.json').get('remaining_only') else ['/pause','/gate single','/gate double','/gate hold','/gate triple_hand','/gate setup_held','/gate held_ready','/gate held_checked','/gate triple_voice','/resume','/gate resumed','/quit']
  elif 'Forward' in argv:self.child_kind='fault';self.actions=['/confirm 1']
  else:self.child_kind='stop'
  class Output:
   def __init__(self):self.q=queue.Queue()
   def __iter__(self):return self
   def __next__(self):
    line=self.q.get(timeout=60)  # Fake stdout may stay quiet across two real7s settling windows; production stream has no such queue timeout.
    if line is None:raise StopIteration
    return line
  class Child:
   def __init__(self):
    self.returncode=None;self.stdout=Output();self.stdin=self;self.started=False
    if owner.child_kind=='idle':
     self.event(dict(event='READY'))
     if not load(owner.p/'pins.json').get('remaining_only'):self.event(dict(event='PENDING_CONFIRMATION',command={'intent':'FORWARD'}))
     if owner.role_case=='asr_timeout':self.event(dict(event='ASR_TIMEOUT'))
    if owner.child_kind=='fault':self.stdout.q.put('PENDING_CONFIRMATION: /confirm 1\n')
   def event(self,v):append(out/'events.jsonl',v);self.stdout.q.put(json.dumps(v)+'\n')
   def write(self,line):
    line=line.strip();owner.trace('manual_pc_line',line=line)
    if line=='/pause':self.event(dict(event='STOP',confirmed=True));self.event(dict(event='PAUSED',STOP_confirmed=True))
    elif line=='/resume':self.event(dict(event='RESUMED'))
    elif line=='/quit':self.event(dict(event='WORKER_DIAGNOSTICS',diagnostics={'first_exception':None,'unhandled_timeout':None,'processes':[{'exitcode':0}]}));self.returncode=0;self.stdout.q.put(None)
    elif line=='/confirm 1':assert owner.child_kind=='fault' and not self.started;self.started=True;owner.set('start_host_monotonic_s',time.monotonic());owner.set('starts',1)
    else:raise AssertionError(line)
   def flush(self):pass
   def poll(self):
    if owner.child_kind=='fault' and self.started and owner.get('fault',False) and self.returncode is None:
     self.stdout.q.put(json.dumps(dict(state='FAULT',transport_state='FAULT',request_trace=[{'type':'START','authority':'ACCEPTED'}]))+'\n');self.returncode=2;self.stdout.q.put(None)
    return self.returncode
   def communicate(self,timeout=None):owner.set('stops',owner.get('stops')+1);self.returncode=0;return ('{"state":"DEVICE_OUTPUT","authority":"STOPPED"}\n',None)
   def send_signal(self,signal):owner.trace('child_interrupt',signal=int(signal));self.returncode=2;self.stdout.q.put(None)
   def wait(self,timeout=None):return self.returncode
   def kill(self):self.returncode=-9;self.stdout.q.put(None)
  return Child()
 def authorize_only(self):
  self.trace('fresh_ARM_only');return dict(authorized={'authority':'AUTHORIZED'},stopped={'authority':'STOPPED'},request_trace=[{'type':'ARM'},{'type':'STOP'}])
 def input_line(self):
  if not self.actions:return None
  # Give capture enough modeled central time between every operator action.
  segment='fault' if self.child_kind=='fault' else 'idle';p=self.p/f'capture/{segment}/live.json'
  if not p.exists():return None
  tick=load(p)['snapshot']['tick']
  if tick-self.last_tick<6500:return None
  remaining=load(self.p/'pins.json').get('remaining_only')
  if remaining and self.actions[0] in ('/gate triple_hand','/gate triple_voice'):
   if not getattr(self,'triple_wait',None):
    self.physical_triple(1 if self.actions[0]=='/gate triple_hand' else 4,1 if self.actions[0]=='/gate triple_hand' else 2)
    self.triple_wait=time.monotonic();return None
   if time.monotonic()-self.triple_wait<7.5:return None
   self.triple_wait=None
  self.last_tick=tick;line=self.actions.pop(0)
  if line=='/gate hold':self.set('stops',self.get('stops')+1);time.sleep(.02)
  if line=='/gate triple_hand' and not remaining:self.physical_triple(1,1)
  if line=='/gate held_ready':self.set('held',True)
  if line=='/gate held_checked':self.set('held',False)
  if line=='/gate triple_voice' and not remaining:self.physical_triple(4,2)
  return line
