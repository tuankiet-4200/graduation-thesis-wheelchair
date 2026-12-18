"""Operator-only M10 RF5 VM-OFF session. Import/prepare/mock never access hardware.
All physical IO is behind IO; --mock is restricted to explicitly mock sessions.
No firmware flash, reset, full readback or automatic confirmation API exists.
"""
from pathlib import Path
import argparse,datetime,hashlib,json,os,re,select,signal,subprocess,sys,threading,time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from voice_campaign import FirstAbnormality,CampaignAbort
OFF=('authorized','drive_permit','stby','ccr1','ccr2','pi_enabled_mask')
HARD=('comm_hard','uart_errors','parse_errors','overflows')
PORTS={'bridge':'/dev/serial/by-path/pci-0000:00:14.0-usb-0:2:1.0-port0','hand':'/dev/serial/by-path/pci-0000:00:14.0-usb-0:4:1.0-port0'}
UTC=lambda:datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,v):
 q=Path(str(p)+'.tmp');q.write_text(json.dumps(v,indent=2)+'\n');q.replace(p)
def load(p):return json.loads(Path(p).read_text())
def append(p,v):
 with Path(p).open('a') as f:f.write(json.dumps(v)+'\n');f.flush()
def need(x,reason):
 if not x:raise CampaignAbort(reason)
def once(p):
 with Path(p).open('x') as f:json.dump({'utc':UTC()},f)
class PrerequisiteNotReady(RuntimeError):
 """Only missing declared prior stages; never runtime, integrity or retry failures."""
class SettlingPending(CampaignAbort):
 """Valid live telemetry, but the required settled duration is still accumulating."""
def require_order(s,action):
 s.clear()
 if s.pins.get('rf_only'):need(action in ('preflight','console','capture-idle','finish'),'RF-only Triple scope excludes UDP/Voice/fault execution')
 markers={'preflight':'preflight.once','console':'console.once','capture-idle':'capture_idle.once','capture-fault':'capture_fault.once','udp-stop':'udp_stop.once','check-c1':'udp_stop.once','pc-idle':'pc_idle.once','fault':'fault.once','finish':'finish.once'}
 need(not (s.p/markers[action]).exists(),'Execution marker already consumed; no retry')
 def prior(path,message):
  if not (s.p/path).exists():raise PrerequisiteNotReady(message)
 if action=='preflight':
  if s.pins.get('require_p0'):
   prior('p0_plan.json','Run P0 before C0')
   need(load(s.p/'p0_plan.json')['pins_sha256']==sha(s.p/'pins.json'),'P0 belongs to different pins')
  require_serial_readiness(s)
  return
 prior('preflight.json','Complete C0 first')
 if action=='finish':
  prior('phase_idle_complete.json' if s.pins.get('standalone_phase')=='triple' else 'phase_fault_complete.json','Complete the declared phase before closure');return
 if action=='console':require_serial_readiness(s);return
 if action=='pc-idle':
  prior('pc/udp_stop/exit.json','Complete C1: UDP STOP required before C2')
  need(load(s.p/'pc/udp_stop/exit.json')['actual_exit']==0,'C1 STOP failed; no retry')
 if action in ('capture-fault','fault') and s.pins.get('standalone_phase')!='fault':prior('phase_idle_complete.json','Complete C2 before A fault/C3')
 if action in ('capture-fault','fault') and s.pins.get('standalone_phase')=='fault':
  prior('pc/udp_stop/exit.json','Connectivity STOP required before independent F-01')
  need(load(s.p/'pc/udp_stop/exit.json')['actual_exit']==0,'Connectivity STOP failed')
 prior('console/live.json','Start B and wait for actual VOICE ACK')
 need(not (s.p/'console/ending.json').exists(),'B already ended; no retry')
 if not load(s.p/'console/live.json')['initial_ack']:raise PrerequisiteNotReady('Wait for B actual VOICE ACK')
 if action=='capture-idle':return
 if action=='capture-fault':
  prior('capture/idle/ending.json','Wait for A idle to exit before A fault')
  need(load(s.p/'capture/idle/ending.json')['status']=='INTENTIONAL_OPERATOR_CLOSURE','A idle did not close normally')
  return
 segment='fault' if action=='fault' else 'idle'
 prior('capture/'+segment+'/live.json','Start A '+segment+' and wait for current telemetry')
 need(not (s.p/f'capture/{segment}/ending.json').exists(),'A already ended; no retry')

def require_serial_readiness(s):
 if s.pins.get('serial_diagnostic'):
  import m10_rf5_serial_rx as rx
  proof=s.pins['serial_diagnostic']
  try:rx.valid_ready(Path(proof['path']),proof['pins_sha256'])
  except rx.ReadinessMissing as exc:raise PrerequisiteNotReady(str(exc)) from exc

def report_not_started(p,action,exc):
 append(p/'sequence_rejections.jsonl',dict(utc=UTC(),action=action,reason=str(exc),classification='NOT_STARTED_PREREQUISITE',actual_exit=3))
 print('NOT STARTED: '+str(exc)+'. No execution marker or hardware action by this invocation.\nOrder: P0 -> C0 -> B -> A -> C1 -> C2 -> A fault -> C3 -> C4 -> C5.\nComplete the prerequisite; existing live budgets still apply.',flush=True)
def copy_output(child,path,session,buffer=None,emit=None):
 try:
  with path.open('x') as f:
   for line in child.stdout:
    if buffer is not None:buffer.append(line)
    f.write(line);f.flush()
    if emit is None:print(line,end='',flush=True)
    else:emit(line)
 except BaseException as exc:latch(session,'C/log','Raw PC writer failed: '+str(exc))
def rows(p):
 if not Path(p).exists():return []
 raw=Path(p).read_bytes();return [json.loads(x) for x in raw.split(b'\n')[:-1] if x]
def latch(p,who,reason):
 try:
  with (p/'ABORT.json').open('x') as f:json.dump(dict(utc=UTC(),actor=who,reason=reason),f)
 except FileExistsError:pass
class Session:
 def __init__(self,path,io):self.p=Path(path);self.io=io;self.pins=load(self.p/'pins.json')
 def clear(self):need(not (self.p/'ABORT.json').exists(),'ABORT latched; no retry')
 def state(self):return load(self.p/'state.json')
 def update(self,**fields):v=self.state();v.update(fields);save(self.p/'state.json',v)
 def live(self,segment):
  self.clear();need(not (self.p/f'capture/{segment}/ending.json').exists(),'Capture already ended')
  need(not (self.p/'console/ending.json').exists(),'Console ended');console=load(self.p/'console/live.json');need(time.monotonic()-console['monotonic_s']<1,'Console stale')
  rs=rows(self.p/f'capture/{segment}/snapshots.jsonl');need(rs,'Telemetry absent')
  need(time.monotonic()-rs[-1]['monotonic_s']<1,'Telemetry stale');self.guard(rs[-1],rs[0]['snapshot'],segment);return rs
 def admit(self,segment,fault=False,seconds=5):
  rs=self.live(segment);last=rs[-1];end=last['snapshot']['tick']
  window=[r for r in rs if ((end-r['snapshot']['tick'])&0xffffffff)<=int((seconds+1)*1000)]
  need(len(window)>2 and ((end-window[0]['snapshot']['tick'])&0xffffffff)>=seconds*1000,'Need current settled telemetry window')
  for r in window:
   s=r['snapshot'];need(all(not s[k] for k in OFF) and s['output_inhibited'] and s['stationary_ms']>=200,'Not output-off/stationary')
   need(bool(s['icr_fault'])==fault,'Fault/admission mismatch')
  for key in (*HARD,'starts','icr_starts','generation'):
   need(len({r['snapshot'][key] for r in window})==1,'Admission counter changed: '+key)
  need(all(0<((b['snapshot']['tick']-a['snapshot']['tick'])&0xffffffff)<=1000 for a,b in zip(window,window[1:])),'Telemetry gap in admission')
  return last
 def command(self,mode):
  self.clear();f=self.p/'console/requests';number=len(list(f.glob('*.json')))+1
  q=f/f'{number:02}.json';temporary=f/f'{number:02}.pending'
  with temporary.open('x') as out:json.dump(dict(mode=mode,utc=UTC(),request_id=number),out);out.flush();os.fsync(out.fileno())
  os.link(temporary,q);temporary.unlink()  # Publish complete JSON once, never a partial request.
  return number
 def mode(self,mode):
  before=len(rows(self.p/'console/modes.jsonl'));self.command(mode);start=time.monotonic()
  while time.monotonic()-start<5:
   self.clear();results=rows(self.p/'console/modes.jsonl')
   if len(results)>before:
    r=results[-1];need(r['outcome']==10 and r['selected']==mode,'Actual MODE refused/wrong mode');return r
   self.io.sleep(.02)
  raise CampaignAbort('No actual MODE ACK within5s; no retry')
 def wait_admit(self,segment,fault=False,seconds=5,budget=12):
  start=time.monotonic()
  while True:
   try:return self.admit(segment,fault,seconds)
   except CampaignAbort as e:
    self.clear()
    if time.monotonic()-start>=budget:raise
    self.io.sleep(.1)
 def guard(self,row,base,segment):
  s=row['snapshot'];d=row['diagnostics'];state=self.state()
  need(time.monotonic()-row.get('requested_monotonic_s',row['monotonic_s'])<=1,'Snapshot/companion delivery stale')
  need(d.get('service_gap_max',0)<=20,'Central20ms cooperative service guard exceeded')
  need(s['version']==0xB2000003 and s['profile']==2 and s['initialized']==1 and d['version']==0xB2D20002 and d['ack']==s['ack'],'Schema/profile/companion mismatch')
  need(s['ccr1']<=160 and s['ccr2']<=160,'PWM cap')
  need(not any(s[k] for k in ('stby','ccr1','ccr2','pi_enabled_mask')) or (s['authorized'] and s['drive_permit'] and not s['faults'] and not s['icr_fault'] and s['pi_enabled_mask']==3),'Output authority/fault gate')
  need(s['feedback_valid'],'Invalid paired feedback')
  need(d['selected'] in (1,4),'Unexpected selected mode')
  need(all(s[k]==base[k] for k in HARD),'Unexpected transport integrity fault')
  delta=(s['starts']-base['starts'])&0xffffffff
  need(delta==((s['icr_starts']-base['icr_starts'])&0xffffffff)==((s['generation']-base['generation'])&0xffffffff),'START/generation mismatch')
  allowed=1 if segment=='fault' and state.get('fault_armed') else 0
  need(delta<=allowed,'Unexpected/repeated START')
  if not delta:need(not any(s[k] for k in OFF),'Output before authorized START')
  if s['authorized']:
   need(segment=='fault' and delta==1 and s['command']==1 and d['selected']==4,'Wrong source/command')
   # Reviewed RF5 motion_defaults(): +30 RPM on both equal-diameter wheels.
   need(s['target_right_millirpm']==s['target_left_millirpm']==30000,
        f"Wrong Forward targets: right={s['target_right_millirpm']} left={s['target_left_millirpm']} millirpm; expected +30000 each")
   need(s['comm_soft']==base['comm_soft'],'Active communication expiry before intended fault')
  if s['faults'] or s['icr_fault'] or s['first_valid']:
   need(segment=='fault' and delta==1,'Unexpected fault/FIRST_FAULT')
   need(s['first_origin']==8 and s['first_stage']==4 and s['first_monitor_reason']==1,'Not intended Monitor startup fault')
   elapsed=(s['first_monitor_trip_ms']-s['first_monitor_start_ms'])&0xffffffff
   need(440<=elapsed<=460,'Monitor first-cause timing outside retained guard')
   need(not any(s[k] for k in OFF) and s['output_inhibited'],'Fault output not inhibited')
   if s['icr_fault']:need(s['icr_fault']==4 and s['faults']==8,'Unexpected latched fault')
  return delta

class IO:
 """Real physical IO is only instantiated by the operator subcommands."""
 mock=False
 def sleep(self,n):time.sleep(n)
 def prompt(self,text):return input(text)
 def usb(self):
  found={}
  for role,path in PORTS.items():
   p=Path(path);need(p.exists(),'Missing '+role+' USB; no transmission')
   result=subprocess.run(['fuser','-s',str(p.resolve())],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
   need(result.returncode==1,'Busy or unverifiable '+role+' serial')
   found[role]=str(p.resolve())
  need(found['hand']!=found['bridge'],'USB roles overlap');return found
 def home_profile(self):
  # Read-only NetworkManager discovery; no Wi-Fi switch during setup.
  receipts=[]
  def read(args):
   q=subprocess.run(['nmcli','--escape','no',*args],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=5)
   receipts.append(dict(argv=['nmcli','--escape','no',*args],actual_exit=q.returncode,stdout=q.stdout))
   need(q.returncode==0,'Cannot identify Home Wi-Fi; no device command sent');return q.stdout.strip()
  devices=read(['-t','-f','DEVICE,TYPE','device','status'])
  wifi=[line.rsplit(':',1)[0] for line in devices.splitlines() if line.rsplit(':',1)[-1]=='wifi']
  need(wifi,'No Wi-Fi interface; no device command sent')
  profile=read(['-g','GENERAL.CONNECTION','device','show',wifi[0]])
  need(profile not in ('','--','wheelchair-b-lite'),'Connect Home Wi-Fi before launcher; no device command sent')
  return dict(interface=wifi[0],profile=profile,commands=receipts)
 def serial(self,role):
  from m10_rf5_console_init import open_console
  return open_console(role)
 def serial_settings(self,port):
  from m10_rf5_serial_rx import serial_settings
  return serial_settings(port)
 def snapshot_reader(self,session,segment):
  import b2_hardware as hw
  schema=session.pins['snapshot'];diag=session.pins['diagnostics'];p=session.p/f'capture/{segment}';counter=0
  cli=hw.programmer_cli();events=[]
  def run(args):
   nonlocal counter
   argv=[str(cli),'-c','port=SWD','sn=37FF71064E57343643E71443','mode=HOTPLUG','freq=4000',*map(str,args)]
   log=p/f'cli_{counter:05}.txt';counter+=1;start=time.monotonic()
   try:r=subprocess.run(argv,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=5)
   except subprocess.TimeoutExpired as e:
    log.write_bytes(e.output or b'');append(p/'cli.jsonl',dict(argv=argv,exit=124,utc=UTC(),elapsed_s=time.monotonic()-start,sha256=sha(log)));raise
   log.write_bytes(r.stdout);append(p/'cli.jsonl',dict(argv=argv,exit=r.returncode,utc=UTC(),elapsed_s=time.monotonic()-start,sha256=sha(log)))
   need(r.returncode==0,'Snapshot CLI failure');return r.stdout.decode(errors='replace')
  address=schema['addresses'];current=hw.decode(run(['-r32',hex(address['g_b2_snapshot_request']),4]),address['g_b2_snapshot_request'],1)[0]
  def sample():
   nonlocal current
   requested=time.monotonic();current=(current+1)&0xffffffff or 1;run(['-w32',hex(address['g_b2_snapshot_request']),hex(current)])
   for attempt in range(4):
    vs=hw.decode(run(['-r32',hex(address['g_b2_snapshot']),schema['words']*4]),address['g_b2_snapshot'],schema['words'])
    s={name:v if kind=='uint32_t' or v<0x80000000 else v-0x100000000 for (kind,name),v in zip(schema['fields'],vs)}
    if s['ack']==current:break
    self.sleep(.02)
   need(s['ack']==current,'Snapshot request/ACK failed')
   vs=hw.decode(run(['-r32',hex(diag['address']),diag['words']*4]),diag['address'],diag['words'])
   d=dict(zip((n for _,n in diag['fields']),vs));return dict(utc=UTC(),monotonic_s=time.monotonic(),requested_monotonic_s=requested,snapshot=s,diagnostics=d)
  return sample
 def child(self,argv,env,out):
  return subprocess.Popen(argv,cwd=ROOT,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
 def authorize_only(self):
  sys.path.insert(0,str(ROOT/'tools/voice'))
  from voice_control.udp_transport import UDPClient
  client=UDPClient('192.168.4.1',8765,.15,'B_LITE_DEVICE')
  try:
   authorized=client.open();need(authorized['authority']=='AUTHORIZED' and not client.active,'Fresh ARM not authorized')
   stopped=client.stop();need(stopped['authority']=='STOPPED','ARM-only STOP not confirmed')
   return dict(authorized=authorized,stopped=stopped,request_trace=client.request_trace,cleanup_CLOSE_requested=True)
  finally:client.close()
 def input_line(self):
  if select.select([sys.stdin],[],[],0)[0]:
   line=sys.stdin.readline()
   need(line!='','Operator stdin closed; EOF is not authorization')
   return line.strip()
  return None

def verify_local(s):
 s.clear()
 for n,h in s.pins['files'].items():need((ROOT/n).is_file() and sha(ROOT/n)==h,'Pinned file mismatch: '+n)
 for name,h in s.pins.get('scripts',{}).items():need(sha(s.p/name)==h,'Session script changed: '+name)
 need(s.pins.get('requires_audio',True) or s.pins.get('independent_scope') in ('held','f01'),'Audio exclusion restricted to independent non-audio scope')
 if s.pins.get('requires_audio',True):
  for key in ('binary','model'):need(sha(s.pins['whisper'][key])==s.pins['whisper'][key+'_sha256'],'Whisper artifact changed')
 need(sha(s.pins['manifest_path'])==s.pins['manifest_sha256'],'Candidate manifest changed')
 need(s.pins['classification']=='BUILT / NOT DEPLOYED / PENDING HARDWARE VERIFICATION','Invalid candidate class')

def preflight(s):
 verify_local(s);once(s.p/'preflight.once')
 need(s.io.prompt('Type VM OFF (motor power physically disconnected): ')=='VM OFF','VM attestation missing')
 # Reuse full image readbacks made during a separately approved deployment.
 # This session does not read device flash or create a deployment PASS receipt.
 references=[]
 for image in s.pins['identity_images']:
  path=Path(s.io.prompt('Existing deployment readback file for '+image['name']+': ')).expanduser().resolve()
  need(path.is_file() and path.stat().st_size==image['bytes'] and sha(path)==image['sha256'],'Deployment identity file mismatch')
  references.append(dict(name=image['name'],path=str(path),sha256=sha(path),scope='Operator-supplied prior deployment readback; no new device read'))
 need(s.io.prompt('Type DEPLOYED RF5 to attest these readbacks belong to the currently connected boards: ')=='DEPLOYED RF5','No deployment attestation')
 save(s.p/'usb.json',dict(utc=UTC(),ports=s.io.usb()))
 home=None
 if not s.pins.get('rf_only'):
  home=s.io.prompt('Exact current Home NetworkManager connection name: ');need(home and home!='wheelchair-b-lite','Need Home connection')
 save(s.p/'preflight.json',dict(utc=UTC(),VM='PHYSICALLY DISCONNECTED',readback_references=references,home_connection=home,network_used=not s.pins.get('rf_only',False)))
 print('PREFLIGHT PASS. No device command sent. Start B, then A idle.')

def console_message(text,independent=False,single_console=False):
 if independent and text.startswith('[B] READY / VOICE ACK'):
  return '[B] VOICE MODE ACK CONFIRMED — ADMISSION NOT COMPLETE. KEEP DEADMAN RELEASED AND HAND NEUTRAL. DO NOT PRESS OR TILT.'
 if independent and text.startswith('[hand] HAND READY:'):
  return '[hand] CALIBRATION/NEUTRAL READY ONLY — wait for the current launcher instruction; this is not a press cue.'
 if single_console and text.startswith('[B] READY / VOICE ACK'):
  return '[B] READY / VOICE ACK CONFIRMED. Launcher continues automatically; no extra terminal command.'
 return text

def console(s):
 verify_local(s);need((s.p/'preflight.json').exists(),'C0 required');once(s.p/'console.once')
 s.io.usb();ports={};start=time.monotonic();buffers={'bridge':'','hand':''};sent=False;ack=False;done_requests=set();pending=None;hand_ready=None;startup_raw=[]
 import m10_rf5_serial_rx as rx
 from m10_rf5_console_init import ConsoleInitialization
 initialization=ConsoleInitialization(start) if s.pins.get('single_console') else None
 initial_mode=s.pins.get('initial_mode',4);need(initial_mode in (1,4),'Invalid initial mode')
 from m10_rf5_console_view import ConsoleView
 view=ConsoleView(start,emit=lambda text:print(console_message(text,bool(s.pins.get('independent_scope')),bool(initialization)),flush=True))
 pattern=re.compile(r'MODE_RESULT request=(\d+) outcome=(\d+) selected=(\d+) state=(\d+) session=([0-9a-fA-F]+)')
 try:
  for role in PORTS:ports[role]=s.io.serial(role)
  save(s.p/'console/serial_settings.json',{role:dict(**s.io.serial_settings(port),connection_setup=getattr(port,'m10_connection_setup',None)) for role,port in ports.items()})
  if initialization:print('Single-open console: up to5s initial open transients retained; require5 clean seconds and fresh calibrated Neutral, then actual VOICE ACK. No reopen/reset.',flush=True)
  while not (s.p/'operator_finished.json').exists():
   s.clear();now=time.monotonic();need(now-start<1200,'Fixed1200s console budget')
   for role,port in ports.items():
    data=port.read(4096)
    if data:
     with (s.p/f'console/{role}.bin').open('ab') as f:f.write(data)
     append(s.p/'console/rx.jsonl',dict(utc=UTC(),monotonic_s=now,role=role,hex=data.hex()))
     view.received(role,data,now)
     if initialization:initialization.raw(role,data,now)
     buffers[role]+=re.sub(r'\x1b\[[0-9;]*m','',data.decode(errors='replace'))
     if not sent:startup_raw.append(data)
     while '\n' in buffers[role]:
      line,buffers[role]=buffers[role].split('\n',1)
      view.line(role,line,now)
      if initialization:initialization.line(role,line,now)
      if role=='hand' and rx.HAND.search(line):hand_ready=now
      m=pattern.search(line)
      if m and role=='bridge':
       r=dict(utc=UTC(),monotonic_s=now,request=int(m[1]),outcome=int(m[2]),selected=int(m[3]),state=int(m[4]),epoch=m[5]);append(s.p/'console/modes.jsonl',r)
       if pending is not None:
        need(r['outcome']==10 and r['selected']==pending,'Actual requested MODE refused')
        if initialization and not ack:
         need(r['state']==0,'Initial '+('HAND' if initial_mode==1 else 'VOICE')+' ACK is not IDLE');initialization.actual_ack(now)
         save(s.p/'console/initialization.json',dict(utc=UTC(),status='CLEAN_WINDOW_AND_ACTUAL_'+('HAND' if initial_mode==1 else 'VOICE')+'_ACK_PASS',initial_selected=initial_mode,opened_once=True,clean_seconds=5,initial_transient_seconds=5,maximum_initialization_seconds=30,disruptions=initialization.disruptions))
         if initial_mode==1:print('READY / HAND ACK CONFIRMED. Launcher continues; keep Hand released/Neutral.',flush=True)
        view.actual(r,initial=not ack);pending=None;ack=True
       else:view.actual(r)
      if 'hand_mode' in line and ('REQUEST gesture=' in line or 'RESULT gesture=' in line or 'UNKNOWN gesture=' in line or 'CLICK ' in line):append(s.p/'console/hand_mode.jsonl',dict(utc=UTC(),monotonic_s=now,role=role,line=line))
      need(not re.search(r'Guru Meditation|abort\(\)|FIRST_FAULT reason|UART_RECOVERY|Rebooting',line),'Unexpected board fault/reset/line recovery')
   if initialization:initialization.health(now)
   if not sent and (initialization.ready_to_request(now) if initialization else now-start>=5):
    if s.pins.get('serial_diagnostic'):
     need(not any(rx.bad_bytes(raw) for raw in startup_raw),'Corrupted console RX before VOICE; no official retry')
     need(hand_ready is not None and now-hand_ready<=2,'Fresh Hand calibrated Neutral telemetry missing before VOICE')
    wire=b'\nmode '+(b'hand' if initial_mode==1 else b'voice')+b'\n';need(ports['bridge'].write(wire)==len(wire),'Partial initial mode command');append(s.p/'console/tx.jsonl',dict(utc=UTC(),hex=wire.hex(),mode=initial_mode));sent=True;pending=initial_mode;sent_at=now
    view.request(initial_mode)
   if sent and not ack:need(now-sent_at<=5,'No initial actual '+('HAND' if initial_mode==1 else 'VOICE')+' ACK')
   for req in sorted((s.p/'console/requests').glob('*.json')):
    if req.name in done_requests:continue
    need(ack and pending is None,'Competing console mode request');mode=load(req)['mode'];need(mode in (1,4),'Invalid mode request')
    wire=b'\nmode '+(b'hand' if mode==1 else b'voice')+b'\n';need(ports['bridge'].write(wire)==len(wire),'Partial mode request');append(s.p/'console/tx.jsonl',dict(utc=UTC(),hex=wire.hex(),mode=mode));pending=mode;done_requests.add(req.name);sent_at=now
    view.request(mode)
   if pending is not None:need(now-sent_at<=5,'Actual MODE result missing; no retry')
   save(s.p/'console/live.json',dict(utc=UTC(),monotonic_s=now,initial_ack=ack));view.summary(now);s.io.sleep(.02)
 except BaseException as exc:latch(s.p,'B',type(exc).__name__+': '+str(exc));raise
 finally:
  for port in ports.values():port.close()
  save(s.p/'console/ending.json',dict(utc=UTC(),planned=(s.p/'operator_finished.json').exists()))

def capture(s,segment):
 verify_local(s)
 need((s.p/'console/live.json').exists(),'B required');need(load(s.p/'console/live.json')['initial_ack'],'Actual VOICE ACK required')
 if segment=='fault' and s.pins.get('standalone_phase')!='fault':need((s.p/'phase_idle_complete.json').exists(),'Idle phase not complete')
 once(s.p/f'capture_{segment}.once')
 out=s.p/f'capture/{segment}';sample=s.io.snapshot_reader(s,segment);start=time.monotonic();base=None;last=None;status='IN PROGRESS';actual_exception=None
 try:
  save(out/'budget.json',dict(monotonic_s=start,seconds=300))
  while not (out/'operator_stop.json').exists():
   s.clear();need(time.monotonic()-start<298,'Fixed300s capture budget expiry')
   row=sample();v=row['snapshot'];append(out/'snapshots.jsonl',row)
   if base is None:
    if segment=='fault':
     previous=rows(s.p/'capture/idle/snapshots.jsonl')[-1]['snapshot']
     need(all(v[k]==previous[k] for k in ('starts','icr_starts','generation')),'START in capture-segment gap')
    base=v
   s.guard(row,base,segment)
   if last is not None:need(0<((v['tick']-last)&0xffffffff)<0x80000000,'Central tick stalled/reset')
   last=v['tick'];save(out/'live.json',row);s.io.sleep(.2)
  need(base is not None,'Empty capture');status='INTENTIONAL_OPERATOR_CLOSURE'
 except BaseException as exc:actual_exception=type(exc).__name__+': '+str(exc);status='FAIL/INTERRUPTED';latch(s.p,'A/'+segment,actual_exception);raise
 finally:save(out/'ending.json',dict(utc=UTC(),status=status,exception=actual_exception,files={p.name:sha(p) for p in out.iterdir() if p.is_file()}))

def udp_stop(s):
 s.wait_admit('idle');once(s.p/'udp_stop.once')
 env={**os.environ,'PYTHONPATH':str(ROOT/'tools/voice'),'PYTHONDONTWRITEBYTECODE':'1'}
 argv=[sys.executable,'-B','-u','-m','voice_control','--text','Stop','--udp','192.168.4.1:8765','--device-profile','B_LITE_DEVICE','--udp-timeout','.15']
 child=s.io.child(argv,env,s.p/'pc/udp_stop')
 try:text=child.communicate(timeout=8)[0]
 finally:
  if child.poll() is None:
   child.send_signal(signal.SIGINT)
   try:child.wait(6)
   except subprocess.TimeoutExpired:child.kill();child.wait()
 (s.p/'pc/udp_stop/console.log').write_text(text)
 save(s.p/'pc/udp_stop/exit.json',dict(actual_exit=child.returncode,utc=UTC()))
 need(child.returncode==0 and 'STOPPED' in text,'Connectivity STOP not confirmed')
 print('PASS — CONNECTIVITY STOP CONFIRMED. KEEP DEADMAN RELEASED/NEUTRAL; wait for the START authorization prompt.' if s.pins.get('independent_scope')=='f01' else 'UDP STOP PASS. Start the single persistent PC phase.')

def hand_ack(s,mode,since):
 records=[r for r in rows(s.p/'console/hand_mode.jsonl') if r['monotonic_s']>=since]
 matches=[r for r in records if r['role']=='hand' and re.search(r'RESULT .*outcome=1 known=1 actual='+str(mode)+r'\b',r['line'])]
 need(len(matches)==1,'Need exactly one actual Hand CONFIRMED result')
 request=[r for r in records if r['role']=='hand' and 'REQUEST gesture=' in r['line']]
 need(len(request)==1 and 'query=0' in request[0]['line'],'Need one new toggle gesture')
 key=re.search(r'gesture=(\d+) attempt=(\d+)',request[0]['line']).groups()
 need(re.search(r'gesture=(\d+) attempt=(\d+)',matches[0]['line']).groups()==key,'Hand ACK correlation mismatch')
 bridge=[r for r in records if r['role']=='bridge' and re.search(r'RESULT gesture='+key[0]+' attempt='+key[1]+' outcome=1 actual='+str(mode)+r' submitted=1\b',r['line'])]
 need(len(bridge)==1,'Missing matching Bridge RF result submission')
 central=[r for r in rows(s.p/'console/modes.jsonl') if r['monotonic_s']>=since]
 need(len(central)==1 and central[0]['outcome']==10 and central[0]['selected']==mode,'Need one matching central MODE_RESULT')
 return matches[0]

def triple_gate_ready(s,mode,since):
 match=hand_ack(s,mode,since)
 central=[r for r in rows(s.p/'console/modes.jsonl') if r['monotonic_s']>=since][-1]
 # Check live safety BEFORE reporting an accumulating duration as pending. Host
 # ACK age alone is not proof of seven central seconds sampled after the ACK.
 rs=s.live('idle');post=[r for r in rs if r.get('requested_monotonic_s',r['monotonic_s'])>=central['monotonic_s']]
 need(all(r['diagnostics']['selected']==mode for r in post),'Post-ACK mode changed')
 for r in post:
  v=r['snapshot'];base=rs[0]['snapshot']
  need(all(v[k]==base[k] for k in (*HARD,'starts','icr_starts','generation')),'Post-ACK integrity/START counter changed')
  need(v['feedback_valid'] and all(not v[k] for k in OFF) and v['output_inhibited'] and v['stationary_ms']>=200 and not any(v[k] for k in ('icr_fault','faults','first_valid')),'Not output-off/stationary after mode ACK')
 need(all(0<((b['snapshot']['tick']-a['snapshot']['tick'])&0xffffffff)<=1000 for a,b in zip(post,post[1:])),'Telemetry gap after mode ACK')
 if time.monotonic()-central['monotonic_s']<7:raise SettlingPending('ACK matched; wait at least7s after actual central ACK')
 if len(post)<=2 or ((post[-1]['snapshot']['tick']-post[0]['snapshot']['tick'])&0xffffffff)<7000:raise SettlingPending('ACK matched; wait for7s post-ACK telemetry')
 row=s.admit('idle',seconds=7)
 return match,row

def pc_idle(s):
 verify_local(s);need((s.p/'pc/udp_stop/exit.json').exists(),'UDP STOP required');s.wait_admit('idle')
 remaining=300-(time.monotonic()-load(s.p/'capture/idle/budget.json')['monotonic_s']);need(remaining>=260,'Need140s PC +120s closure reserve; do not extend capture')
 once(s.p/'pc_idle.once')
 out=s.p/'pc/idle';env={**os.environ,'PYTHONPATH':str(ROOT/'tools/voice'),'PYTHONDONTWRITEBYTECODE':'1'}
 wp=s.pins['whisper'];argv=[sys.executable,'-B','-u','-m','voice_control','--interactive-mic','--console','human','--event-log',str(out/'events.jsonl'),'--whisper-cli',wp['binary'],'--model',wp['model'],'--threads','2','--device','default','--asr-timeout','2','--vad-rms','.008','--vad-endpoint','.20','--clip-cap','2','--udp','192.168.4.1:8765','--device-profile','B_LITE_DEVICE','--udp-timeout','.15']
 remaining_only=s.pins.get('remaining_only',False)
 if remaining_only:
  proof=load(s.pins['retained_case_manifest'])
  need(all(proof['accepted_cases'].get(k)=='SCOPED_PASS' for k in ['forward_pending_pause','single_no_mode','double_no_mode','hold_no_mode']),'Retained prerequisite cases not accepted')
 child=s.io.child(argv,env,out);policy=FirstAbnormality();seen=0;last_stop=s.live('idle')[-1]['snapshot']['icr_stops'];stage='WAIT_HAND' if remaining_only else 'PENDING';paused=False;pending_seen=False;resumed=False;boundary=time.monotonic();start=boundary;error=None;cue_next=0;last_cue=None
 def copy():copy_output(child,out/'console.log',s.p)
 reader=threading.Thread(target=copy,daemon=True);reader.start()
 if remaining_only:print('REMAINING ONLY: wait microphone READY, type /pause; do NOT say Forward or repeat single/double/hold. Wait PAUSED +STOP confirmed, then make ONE stationary Triple Click. Wait correlated ACK +READY GATE cue before /gate triple_hand. No /confirm.',flush=True)
 else:print('Say Forward once. DO NOT confirm. At PENDING type /pause. Then use /gate single, double, hold, triple_hand, setup_held, held_ready, held_checked, triple_voice, resumed as instructed.',flush=True)
 try:
  while child.poll() is None:
   s.clear();s.live('idle');need(time.monotonic()-start<140,'Fixed140s microphone phase budget')
   es=rows(out/'events.jsonl')
   for event in es[seen:]:
    policy.feed(event);name=event['event']
    need(name not in ('CONFIRM_RESULT','TRANSPORT_START'),'No movement confirmation in idle phase')
    if name=='PENDING_CONFIRMATION':
     need(stage=='PENDING' and event['command']['intent']=='FORWARD','Unexpected/stale pending');pending_seen=True
    if name=='PAUSED':
     need((pending_seen or (remaining_only and stage=='WAIT_HAND')) and event.get('STOP_confirmed'),'Need declared pause and actual confirmed STOP')
     if remaining_only and not paused:
      need(not [r for r in rows(s.p/'console/modes.jsonl') if r['monotonic_s']>=boundary],'Mode changed before coordinated pause')
      boundary=event.get('at_monotonic_s',time.monotonic())
      print('PAUSED/STOP confirmed. IMU stationary on table, other hand on button. ONE Triple Click to HAND; do not repeat. Need Hand CONFIRMED +Bridge submission +central HAND ACK, then7s settled.',flush=True)
     paused=True
    if name=='RESUMED':need(stage=='RESUME','Resume before actual VOICE gate');resumed=True
   seen=len(es)
   if remaining_only and paused and stage in ('WAIT_HAND','HELD') and time.monotonic()>=cue_next:
    cue_next=time.monotonic()+.5;target=1 if stage=='WAIT_HAND' else 4;gate='triple_hand' if target==1 else 'triple_voice'
    try:
     confirmed,current=triple_gate_ready(s,target,boundary);cue='READY GATE /gate '+gate+' — correlated actual ACKs and7s post-ACK output-off telemetry PASS'
    except CampaignAbort as exc:cue='WAIT '+('HAND' if target==1 else 'VOICE')+' — '+str(exc)+'; no repeated click/automatic retry'
    if cue!=last_cue:
     last_cue=cue;print(cue,flush=True);append(out/'ack_cues.jsonl',dict(utc=UTC(),monotonic_s=time.monotonic(),gate=gate,cue=cue))
   line=s.io.input_line()
   if line is not None:
    need(line!='','EOF/empty operator input')
    if line.startswith('/confirm'):raise CampaignAbort('Confirmation forbidden in zero-START phase')
    if line.startswith('/gate '):
     action=line[6:];need(paused or action=='resumed','Pause required')
     expected={'PENDING':'single','SINGLE':'double','DOUBLE':'hold','HOLD':'triple_hand','WAIT_HAND':'triple_hand','HAND':'setup_held','SETUP_HELD':'held_ready','HOLDING':'held_checked','HELD':'triple_voice','RESUME':'resumed'}
     need(action==expected.get(stage),'Out-of-order operator gate')
     row=s.admit('idle',seconds=5);mode=row['diagnostics']['selected']
     if action in ('single','double','hold'):
      need(mode==4,'Mode changed after1/2/ordinary hold')
      need(not [r for r in rows(s.p/'console/hand_mode.jsonl') if r['monotonic_s']>=boundary and 'REQUEST gesture=' in r['line']],'Unintended Triple Click request')
      need(not [r for r in rows(s.p/'console/modes.jsonl') if r['monotonic_s']>=boundary],'Unexpected mode selection after1/2/hold')
      if action=='hold':need(row['snapshot']['icr_stops']>last_stop,'No central STOP after ordinary release')
      stage={'single':'SINGLE','double':'DOUBLE','hold':'HOLD'}[action]
     elif action=='triple_hand':
      if remaining_only:triple_gate_ready(s,1,boundary)
      else:hand_ack(s,1,boundary)
      need(mode==1,'HAND telemetry missing');stage='HAND'
     elif action=='setup_held':s.mode(4);stage='SETUP_HELD';print('Hold Hand in Neutral then tilt while VOICE. Enter /gate held_ready; keep held through HAND ACK, no new press.',flush=True)
     elif action=='held_ready':need(mode==4,'Need VOICE before held source');s.mode(1);stage='HOLDING'
     elif action=='held_checked':need(mode==1,'Need HAND current held-input rejection');stage='HELD';print('Release and return Neutral. Triple Click to VOICE, wait ACK/settled, /gate triple_voice.',flush=True)
     elif action=='triple_voice':
      if remaining_only:triple_gate_ready(s,4,boundary)
      else:hand_ack(s,4,boundary)
      need(mode==4,'VOICE telemetry missing');stage='VOICE';print('Type /resume, wait LISTENING, then /gate resumed. Do not speak another command.',flush=True)
     elif action=='resumed':need(resumed,'RESUMED event missing');stage='DONE';print('Type /quit now. No confirmation or new movement.',flush=True)
     last_stop=row['snapshot']['icr_stops'];boundary=time.monotonic();append(out/'gates.jsonl',dict(utc=UTC(),action=action,stage=stage,tick=row['snapshot']['tick'],operator_attestation=True))
     if stage in ('SINGLE','DOUBLE','HOLD'):print('Next: '+{'SINGLE':'two short clicks, wait settled, /gate double','DOUBLE':'normal Neutral press/hold/release, /gate hold','HOLD':'Triple Click to HAND, actual ACK +settled, /gate triple_hand'}[stage],flush=True)
    else:
     need(line in ('/pause','/resume','/quit','/stop','/cancel'),'Use only declared PC/gate commands')
     if line=='/resume':need(stage=='VOICE','Premature resume');stage='RESUME'
     if line=='/quit':need(stage=='DONE','Premature quit')
     child.stdin.write(line+'\n');child.stdin.flush()
   s.io.sleep(.02)
  for event in rows(out/'events.jsonl')[seen:]:policy.feed(event)
  need(child.returncode==0 and stage=='DONE','PC exit/incomplete declared stages');reader.join(1);need(not reader.is_alive(),'PC log reader stalled')
  s.wait_admit('idle',seconds=7);save(s.p/'phase_idle_complete.json',dict(utc=UTC(),scope='Remaining Triple/held/resume only; earlier cases retained separately' if remaining_only else 'Preliminary zero-START button/mode/pending procedure; offline review required'))
  save(s.p/'capture/idle/operator_stop.json',dict(utc=UTC(),actor='operator C2 complete'))
 except BaseException as exc:error=str(exc);latch(s.p,'C/idle',error);raise
 finally:
  if child.poll() is None:
   child.send_signal(signal.SIGINT)
   try:child.wait(6)
   except subprocess.TimeoutExpired:child.kill();child.wait();latch(s.p,'C/idle','Cleanup exceeded6s')
  save(out/'exit.json',dict(utc=UTC(),actual_exit=child.returncode,error=error,stage=stage,remaining_only=remaining_only))
 print('TRIPLE PHASE COMPLETE. Close this independent phase; F-01 remains separate.' if s.pins.get('standalone_phase')=='triple' else 'IDLE PHASE COMPLETE. A idle exits normally. Start A fault in same terminal, keep B open. VM remains disconnected.')

def fault(s):
 verify_local(s)
 if s.pins.get('standalone_phase')!='fault':need((s.p/'phase_idle_complete.json').exists(),'Idle phase required')
 s.wait_admit('fault')
 need(s.io.prompt('Type ONE MONITOR START VM OFF to authorize the sole logical START: ')=='ONE MONITOR START VM OFF','START not authorized')
 once(s.p/'fault.once')
 s.update(fault_armed=True);out=s.p/'pc/fault';env={**os.environ,'PYTHONPATH':str(ROOT/'tools/voice'),'PYTHONDONTWRITEBYTECODE':'1'}
 argv=[sys.executable,'-B','-u','-m','voice_control','--text','Forward','--udp','192.168.4.1:8765','--device-profile','B_LITE_DEVICE','--udp-timeout','.15']
 # Existing text runtime, no200ms test timer: operator types /confirm1 itself.
 child=s.io.child(argv,env,out);error=None;buffer=[]
 def copy():copy_output(child,out/'console.log',s.p,buffer)
 reader=threading.Thread(target=copy,daemon=True);reader.start();start=time.monotonic();confirmed=False
 try:
  while child.poll() is None:
   s.live('fault');need(time.monotonic()-start<20,'Bounded text confirmation/fault budget')
   line=s.io.input_line()
   if line is not None:
    need(not confirmed and line=='/confirm 1','Exactly one manual /confirm1 permitted');confirmed=True;child.stdin.write(line+'\n');child.stdin.flush()
   s.io.sleep(.02)
  reader.join(1);need(not reader.is_alive(),'Text log thread stalled')
  result=[json.loads(x) for x in buffer if x.strip().startswith('{') and '"transport_state"' in x];need(result,'Missing raw text result')
  result=result[-1];need(confirmed and child.returncode==2 and result.get('transport_state')=='FAULT','Expected central FAULT/actual exit2 not isolated')
  need(not any('UNCERTAIN' in x for x in buffer),'Feedback uncertainty before intended fault')
  s.wait_admit('fault',True);rs=s.live('fault');first=rs[0]['snapshot'];last=rs[-1]['snapshot']
  need(last['starts']-first['starts']==1,'Not exactly one START');need(any(r['snapshot']['authorized'] for r in rs),'No ACTIVE snapshot; retain incomplete scope, no retry')
  save(out/'exit.json',dict(utc=UTC(),actual_exit=child.returncode,classification='EXPECTED_MONITOR_FAULT_STIMULUS; not normal PC exit',result=result))
  boundary=time.monotonic();need(s.io.prompt('Triple Click once while FAULT. Wait UNKNOWN/refusal, then type FAULT CLICK DONE: ')=='FAULT CLICK DONE','Fault click attestation missing')
  need(not [r for r in rows(s.p/'console/modes.jsonl') if r['monotonic_s']>=boundary],'Triple Click bypassed FAULT')
  evidence=[r for r in rows(s.p/'console/hand_mode.jsonl') if r['role']=='hand' and r['monotonic_s']>=boundary]
  requests=[r for r in evidence if 'REQUEST gesture=' in r['line']]
  need(len(requests)==1 and 'query=0' in requests[0]['line'],'Fault Triple Click not actually recognized')
  failed_key=re.search(r'gesture=(\d+) attempt=(\d+)',requests[0]['line']).groups()
  need(any(re.search(r'RESULT gesture='+failed_key[0]+' attempt='+failed_key[1]+r' outcome=[23] known=[01]',r['line']) for r in evidence),'No actual fault-restricted RF result')
  need(s.io.prompt('Hold Hand tilted, no release. Type HELD to request recovery HAND (fault must remain): ')=='HELD','Held input attestation missing');s.mode(1);s.wait_admit('fault',True)
  before=s.live('fault')[-1]['snapshot'];need(s.io.prompt('While held press/release K0 once; type K0 BLOCKED: ')=='K0 BLOCKED','K0 rejection not observed')
  current=s.live('fault')[-1];need(current['snapshot']['recoveries']==before['recoveries'] and current['snapshot']['icr_fault']==4,'Held/stale K0 unexpectedly recovered')
  need(s.io.prompt('Release Hand/Neutral; wait fresh released proof. Type RELEASED: ')=='RELEASED','Release attestation missing')
  current=s.live('fault')[-1];need(current['diagnostics']['released']==1 and current['diagnostics']['accepted_live']==1,'Fresh released proof missing')
  need(s.io.prompt('Press/release K0 once now. Type RECOVERED: ')=='RECOVERED','K0 recovery attestation missing')
  after=s.wait_admit('fault')['snapshot'];need(after['recoveries']==before['recoveries']+1,'Exactly one recovery required');need(after['first_tick']==before['first_tick'],'First cause lost')
  need(s.io.prompt('Triple Click once to QUERY same unknown gesture, not toggle. Wait STATUS HAND. Type QUERY HAND: ')=='QUERY HAND','No reconciliation')
  r=s.live('fault')[-1];need(r['diagnostics']['selected']==1,'Unexpected mode after query')
  hm=rows(s.p/'console/hand_mode.jsonl');queries=[x for x in hm if x['role']=='hand' and x['monotonic_s']>=boundary and re.search(r'REQUEST gesture='+failed_key[0]+r' attempt=(\d+) query=1',x['line'])]
  need(len(queries)==1,'Need same-ID manual reconciliation QUERY')
  query_key=re.search(r'gesture=(\d+) attempt=(\d+)',queries[0]['line']).groups();need(int(query_key[1])>int(failed_key[1]),'QUERY attempt did not advance')
  need(any(x['role']=='hand' and re.search(r'RESULT gesture='+query_key[0]+' attempt='+query_key[1]+r' outcome=5 known=1 actual=1',x['line']) for x in hm if x['monotonic_s']>=boundary),'No actual STATUS HAND query result')
  s.mode(4);s.wait_admit('fault')
  need(s.io.prompt('Type ARM ONLY to request fresh authorization then STOP, with no START: ')=='ARM ONLY','Fresh authorization not requested')
  authorization=s.io.authorize_only();need(not any(x.get('type')=='START' for x in authorization['request_trace']),'Unexpected START in ARM-only check');save(out/'fresh_authorization.json',authorization)
  s.wait_admit('fault',seconds=7)
  need(s.live('fault')[-1]['snapshot']['starts']==first['starts']+1,'Restart after recovery')
  save(s.p/'phase_fault_complete.json',dict(utc=UTC(),planned_STARTs=1,scope='Preliminary F-01/released-proof/K0/no-restart; no post-recovery movement'))
  save(s.p/'capture/fault/operator_stop.json',dict(utc=UTC(),actor='operator C3 complete'))
 except BaseException as exc:error=str(exc);latch(s.p,'C/fault',error);raise
 finally:
  if child.poll() is None:
   child.send_signal(signal.SIGINT)
   try:child.wait(6)
   except subprocess.TimeoutExpired:child.kill();child.wait()
  if not (out/'exit.json').exists():save(out/'exit.json',dict(utc=UTC(),actual_exit=child.returncode,error=error))
 print('F-01 PHASE COMPLETE. VM remains disconnected. Run C4 closure; no further START.')

def finish(s):
 phase='idle' if s.pins.get('standalone_phase')=='triple' else 'fault'
 need((s.p/f'phase_{phase}_complete.json').exists(),'Declared phase required for closure')
 need(s.io.prompt('Type VM OFF to attest VM remained disconnected throughout: ')=='VM OFF','VM attestation missing');once(s.p/'finish.once')
 save(s.p/'operator_finished.json',dict(utc=UTC(),VM='NEVER CONNECTED',scope='Operator procedure ending; offline review still required'))
 start=time.monotonic()
 expected=['console/ending.json']+[f'capture/{name}/ending.json' for name in ('idle','fault') if (s.p/f'capture_{name}.once').exists()]
 while not all((s.p/path).exists() for path in expected):
  need(time.monotonic()-start<6,'A/B planned cleanup not complete within6s');s.io.sleep(.05)
 print('A/B closure records present. RF-only: Wi-Fi unchanged; offline review next.' if s.pins.get('rf_only') else 'A/B closure records present. Return Home using C5, then review.')

def review(s):
 # Read-only; ABORT is deliberately allowed here.
 inventory={str(p.relative_to(s.p)):sha(p) for p in s.p.rglob('*') if p.is_file() and p.name!='offline_review.json'}
 report=dict(utc=UTC(),scope='OFFLINE ONLY; no automatic hardware acceptance',ABORT=load(s.p/'ABORT.json') if (s.p/'ABORT.json').exists() else None,files=inventory,capture={})
 if s.pins.get('standalone_phase'):report['declared_phase']=s.pins.get('independent_scope',s.pins['standalone_phase'])
 for name in ('idle','fault'):
  f=s.p/f'capture/{name}/ending.json';report['capture'][name]=load(f) if f.exists() else ('NOT PLANNED IN HELD-SOURCE PHASE' if s.pins.get('independent_scope')=='held' else 'NOT PLANNED IN TRIPLE PHASE') if name=='fault' and s.pins.get('standalone_phase')=='triple' else 'INCOMPLETE'
 save(s.p/'offline_review.json',report)
 if s.pins.get('independent_scope'):
  summary=dict(scope='OFFLINE SUMMARY; hardware verdict requires review',phase=report['declared_phase'],ABORT=report['ABORT'],capture={k:v.get('status') if isinstance(v,dict) else v for k,v in report['capture'].items()},evidence=str(s.p),full_inventory='offline_review.json')
  print(json.dumps(summary,indent=2))
 else:print(json.dumps({k:v for k,v in report.items() if k!='files'},indent=2))

def main():
 p=argparse.ArgumentParser();p.add_argument('--session',type=Path,required=True);p.add_argument('action',choices=['preflight','console','capture-idle','capture-fault','check-c1','udp-stop','pc-idle','fault','finish','review','abort']);a=p.parse_args();pins=load(a.session/'pins.json');backend=os.environ.get('M10_RF5_MOCK_BACKEND')
 if backend:
  need(pins.get('mock_only') is True and sha(backend)==pins.get('mock_backend_sha256'),'Mock backend forbidden in real session')
  import importlib.util
  spec=importlib.util.spec_from_file_location('m10_rf5_mock_backend',backend);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);io=module.IO(a.session)
 else:need(not pins.get('mock_only'),'Mock session cannot access real hardware');io=IO()
 s=Session(a.session,io)
 try:
  if a.action=='abort':latch(s.p,'operator','Explicit operator abort; VM remains physically disconnected');print('ABORT latched. Interrupt PC, A/B if still running. No retry.');return
  if a.action=='review':review(s);return
  verify_local(s);require_order(s,a.action)
  if a.action=='check-c1':return
  {'preflight':preflight,'console':console,'capture-idle':lambda x:capture(x,'idle'),'capture-fault':lambda x:capture(x,'fault'),'udp-stop':udp_stop,'pc-idle':pc_idle,'fault':fault,'finish':finish}[a.action](s)
 except PrerequisiteNotReady as exc:report_not_started(s.p,a.action,exc);raise SystemExit(3)
 except BaseException as exc:
  latch(s.p,a.action,type(exc).__name__+': '+str(exc));raise
if __name__=='__main__':main()
