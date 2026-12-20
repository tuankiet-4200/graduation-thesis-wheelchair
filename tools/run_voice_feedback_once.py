"""One operator-only Voice diagnostic. check is FILE ONLY; run uses hardware.
Reuses Voice shell, corrected M10.1 recorder and existing endpoint pcap reader.
No serial/SWD/firmware commands, mode selection or automatic movement confirmation.
"""
from pathlib import Path
import argparse,hashlib,importlib.util,json,os,pwd,re,selectors,signal,subprocess,sys,time
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'tools'))
from voice_campaign import FirstAbnormality
from voice_campaign.recorder import RecorderLifecycle
from m10_rf5_nm_powersave import require_disabled
PCAP_SOURCE=R/'docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_feedback_once_20261216_01/pcap_records.py'
spec=importlib.util.spec_from_file_location('voice_existing_pcap',PCAP_SOURCE);pcap=importlib.util.module_from_spec(spec);spec.loader.exec_module(pcap)
BUDGET=120;PYTHON='/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def utc():
 from datetime import datetime,timezone
 return datetime.now(timezone.utc).isoformat()
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def append(p,v):
 with p.open('a') as f:f.write(json.dumps(v)+'\n')
def need(v,reason):
 if not v:raise RuntimeError(reason)
def check(p):
 pin=json.loads((p/'pins.json').read_text())
 for n,h in pin['files'].items():need(sha(R/n)==h,'Pinned source/input changed: '+n)
 need(pin['budget_s']==BUDGET and pin['planned_STARTs']==1,'Wrong test scope')
 for n,h in pin.get('external_files',{}).items():need(sha(Path(n))==h,'Pinned external input changed: '+n)
 for n in ['pc','network','setup']:need((p/n).is_dir(),'Missing directory '+n)
 return pin
class EventTail:
 def __init__(self,p):self.p=p;self.offset=0;self.buffer=b''
 def read(self):
  if not self.p.exists():return []
  with self.p.open('rb') as f:f.seek(self.offset);data=f.read(1048576);self.offset=f.tell()
  self.buffer+=data;rows=[]
  while b'\n' in self.buffer:
   line,self.buffer=self.buffer.split(b'\n',1)
   if line:rows.append(json.loads(line))
  return rows
class Hardware:
 now=staticmethod(time.monotonic);sleep=staticmethod(time.sleep)
 def ask(self,text):
  print(text,flush=True);end=self.now()+120
  while self.now()<end:
   if hasattr(self,'poll'):self.poll()
   if not selectors_wait(sys.stdin,min(.2,end-self.now())):continue
   line=sys.stdin.readline();need(line!='','EOF is not authorization')
   if line.strip()=='':return
   need(line.strip().upper()!='ABORT','Operator ABORT')
   print('Chi Enter de xac nhan; ABORT de dung. Khong gui lenh chuyen dong.',flush=True)
  raise RuntimeError('Operator attestation120s expired; no authorization')
 def discard_input(self):
  while selectors_wait(sys.stdin,0):need(sys.stdin.readline()!='','EOF before microphone')
 def command(self,argv,p):
  start=self.now();q=subprocess.run(argv,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=5,env={**os.environ,'LC_ALL':'C'})
  append(p/'setup/commands.jsonl',dict(utc=utc(),argv=argv,actual_exit=q.returncode,elapsed_s=self.now()-start,output=q.stdout))
  need(q.returncode==0,'Preflight command failed; see setup/commands.jsonl');return q.stdout.strip()
 def preflight(self,p):
  route=json.loads(self.command(['ip','-j','route','get','192.168.4.1'],p));need(len(route)==1,'Ambiguous route')
  interface=route[0]['dev'];need(re.fullmatch(r'[a-zA-Z0-9_.:-]+',interface),'Invalid route interface')
  connection=self.command(['nmcli','--escape','no','-g','GENERAL.CONNECTION','device','show',interface],p)
  ssid=self.command(['nmcli','--escape','no','-g','802-11-wireless.ssid','connection','show','id',connection],p)
  link=self.command(['iw','dev',interface,'link'],p)
  profile=self.command(['nmcli','-g','802-11-wireless.powersave','connection','show','id',connection],p)
  runtime=self.command(['iw','dev',interface,'get','power_save'],p)
  need(ssid=='wheelchair-b-lite' and re.search(r'^\s*SSID: wheelchair-b-lite\s*$',link,re.M),'Not connected to device SoftAP')
  require_disabled(profile);need(runtime=='Power save: off','Runtime Wi-Fi power save is not off')
  print('WAIT — sudo chi cho passive capture/cleanup; nhap password neu duoc hoi (chua mo Voice).',flush=True)
  q=subprocess.run(['/usr/bin/sudo','-v'],timeout=120);need(q.returncode==0,'Capture sudo authorization failed')
  # Check the recorder's actual noninteractive shell authorization BEFORE
  # consuming the live attempt; sudo -v alone does not prove this permission.
  self.command(['/usr/bin/sudo','-n','--','/bin/sh','-c','true'],p)
  return dict(utc=utc(),route=route,interface=interface,connection=connection,SSID=ssid,link=link,profile_powersave=profile,runtime_powersave=runtime,VM='Operator attests physically disconnected')
 def start_capture(self,p,interface):
  capture_budget=getattr(self,'capture_budget_s',BUDGET)
  need(type(capture_budget) is int and 0<capture_budget<=600,'Invalid passive capture budget')
  user=pwd.getpwuid(os.getuid()).pw_name;need(os.getuid()!=0,'Run launcher as normal user, not sudo')
  argv=['/usr/bin/sudo','-n','--','/bin/sh','-c','printf "%s\\n" "$$"; exec "$@"','voice-passive',
        '/usr/bin/timeout','--foreground','--signal=INT','--kill-after=3',str(capture_budget),'/usr/bin/tcpdump',
        '-Z',user,'-p','-n','-i',interface,'--immediate-mode','--time-stamp-type=host','--time-stamp-precision=micro','-s','0','-U','-c','20000','-w',str(p/'network/traffic.pcap'),pcap.FILTER]
  save(p/'network/spec.json',dict(argv=argv,filter=pcap.FILTER,interface=interface,budget_s=capture_budget,max_bytes=pcap.MAX_BYTES))
  self.capture_log=(p/'network/tcpdump.stderr.log').open('xb')
  # Retain the terminal session authenticated by sudo -v. A new session loses
  # sudo-rs's per-terminal/session credential scope; PID ownership stays explicit.
  proc=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=self.capture_log,start_new_session=False)
  # Retain ownership even if PID handshake fails; bounded timeout is independent.
  self.capture_process=proc;os.set_blocking(proc.stdout.fileno(),False);data=b'';end=self.now()+5
  while b'\n' not in data and self.now()<end:
   if selectors_wait(proc.stdout,.1):
    part=os.read(proc.stdout.fileno(),64)
    if not part:break
    data+=part
  line=data.split(b'\n',1)[0].strip();need(b'\n' in data and line.isdigit() and int(line)>1,'Capture PID/permission handshake failed')
  save(p/'network/process.json',dict(owner_pid=proc.pid,recorder_pid=int(line)))
  return proc,int(line)
 def capture_ready(self,p,interface):
  return (p/'network/traffic.pcap').is_file() and ('listening on '+interface) in (p/'network/tcpdump.stderr.log').read_text(errors='replace')
 def interrupt_capture(self,pid):
  return subprocess.run(['/usr/bin/sudo','-n','--','/bin/kill','-INT',str(pid)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=3)
 def udp_stop(self,p):
  sys.path.insert(0,str(R/'tools/voice'));from voice_control.udp_transport import UDPClient
  c=UDPClient('192.168.4.1',8765,.15,'B_LITE_DEVICE');error=None;reply=None
  try:reply=c.stop();return reply
  except BaseException as exc:error=type(exc).__name__+': '+str(exc);raise
  finally:
   save(p/'network/udp_stop.json',dict(utc=utc(),reply=reply,error=error,request_trace=c.request_trace))
   c.close()
 def start_voice(self,p):
  return subprocess.Popen(['bash',str(R/'tools/voice/scripts/run_device_mic.sh')],cwd=R,
        env={**os.environ,'VOICE_PYTHON':sys.executable,'VOICE_LOG_DIR':str(p/'pc')})
 def interrupt_voice(self,proc):proc.send_signal(signal.SIGINT)
 def anchor(self):
  before=time.monotonic_ns();wall=time.time_ns();after=time.monotonic_ns()
  return dict(utc_ns=wall,monotonic_before_ns=before,monotonic_after_ns=after)
 def close_handles(self):
  if hasattr(self,'capture_log'):self.capture_log.close()
  if hasattr(self,'capture_process') and self.capture_process.stdout:self.capture_process.stdout.close()
def selectors_wait(stream,seconds):
 import select
 return bool(select.select([stream],[],[],max(0,seconds))[0])
def verify_connectivity(p,reply):
 meta,packets=pcap.read_pcap(p/'network/traffic.pcap',partial=True)
 match=lambda j:isinstance(j,dict) and j.get('session')==reply['session'] and j.get('request')==reply['request']
 outgoing=[x for x in packets if x['direction']=='PC_TO_DEVICE' and match(x['json']) and x['json'].get('type')=='STOP']
 incoming=[x for x in packets if x['direction']=='DEVICE_TO_PC' and match(x['json']) and x['json'].get('authority')=='STOPPED' and x['json'].get('mode')=='VOICE']
 need(outgoing and incoming,'Full bidirectional STOP not yet visible in pcap')
 need(outgoing[0]['timestamp_ns']<=incoming[0]['timestamp_ns'],'Pcap clock ordering invalid')
 return dict(interface_visibility_only=True,outgoing_index=outgoing[0]['index'],incoming_index=incoming[0]['index'],pcap_RTT_ms=(incoming[0]['timestamp_ns']-outgoing[0]['timestamp_ns'])/1e6,meta=meta)
def run(p,hw=None):
 hw=hw or Hardware();need(not any((p/n).exists() for n in ['run.once','ABORT.json','result.json']),'Attempt consumed; no retry (no IO performed)');check(p)
 consumed=False;capture=None;voice=None;life=None;reply=None;failure=None;capture_failure=None;exit_voice=None;recorder=None;VM_final=False;starts=0;stopped=False;ready=False;policy=FirstAbnormality();sigint=False;stop_due=None
 def handler(*_):
  nonlocal sigint
  first=not sigint;sigint=True
  if first and voice is None:raise KeyboardInterrupt()
 old=signal.signal(signal.SIGINT,handler)
 def latch(reason):
  nonlocal failure
  if failure is None:
   failure=reason;save(p/'ABORT.json',dict(utc=utc(),reason=reason));print('ABORT — CAT VM VA RUT VM NGAY. Khong /resume/confirm lai. '+reason,flush=True)
 try:
  hw.ask('[1/4] VM RỜI, cutoff OFF; bánh nâng/cố định, không người, cutoff trong tầm tay. Enter xác nhận; ABORT để dừng.')
  net=hw.preflight(p);append(p/'setup/preflight.jsonl',net)
  with (p/'run.once').open('x') as f:f.write(json.dumps(dict(utc=utc(),scope='One capture/connectivity/mic trial; no retry'))+'\n')
  consumed=True;save(p/'VM_initial_attestation.json',dict(utc=utc(),VM_disconnected=True))
  life=RecorderLifecycle(clock=hw.now,budget_s=BUDGET,emit=lambda e:append(p/'network/recorder_events.jsonl',e))
  append(p/'network/clock_anchors.jsonl',hw.anchor())
  capture,pid=hw.start_capture(p,net['interface']);life.bind_pid(pid,capture)
  end=hw.now()+7
  while not hw.capture_ready(p,net['interface']):
   need(capture.poll() is None and hw.now()<end,'Capture not ready; VM stays disconnected');hw.sleep(.05)
  need(capture.poll() is None,'Recorder ended before connectivity STOP')
  reply=hw.udp_stop(p)
  need(reply['status']=='ACK' and reply['authority']=='STOPPED' and reply['mode']=='VOICE' and reply['state']=='IDLE' and reply['active']==0 and reply['token']=='','Require actual central VOICE/STOPPED/IDLE before power')
  end=hw.now()+1
  while True:
   try:proof=verify_connectivity(p,reply);break
   except ValueError:
    need((p/'network/traffic.pcap').stat().st_size<24 and hw.now()<end and capture.poll() is None,'Invalid pcap header/filter; no retry')
    hw.sleep(.05) # File drain only; never another STOP.
   except RuntimeError:
    need(hw.now()<end and capture.poll() is None,'Capture lacks connectivity packets; no UDP retry');hw.sleep(.05)
  save(p/'network/connectivity_capture.json',proof)
  print('[2/4] VERIFIED — actual VOICE ACK +full STOP request/ACK in pcap; powersave OFF. Mic đang mở. Không lặp mic-only.',flush=True)
  if hasattr(hw,'ready_gate'):
   print('VM vẫn RỜI. READY chỉ là microphone sẵn sàng; CHỜ câu hỏi cho phép nối VM và powered-idle PASS. Chưa nói Forward hoặc /confirm.',flush=True)
  else:
   print('Sau READY: cutoff OFF→nối VM→ON; bánh phải đứng yên. Nói Forward, kiểm hướng, /confirm ID đúng MỘT lần. Thấy quay: nói Stop ngay. Sau dừng: cutoff OFF/rút VM rồi /quit.',flush=True)
  hw.discard_input();append(p/'network/clock_anchors.jsonl',hw.anchor());voice=hw.start_voice(p);tail=EventTail(p/'pc/voice_events.jsonl');count=0
  while True:
   child_exit=voice.poll()
   if sigint:latch('Operator Ctrl+C');stop_due=stop_due or hw.now()
   if capture.poll() is not None:
    capture_failure='Recorder ended before requested cleanup';latch(capture_failure);stop_due=stop_due or hw.now()
   if (p/'network/traffic.pcap').stat().st_size>pcap.MAX_BYTES:
    capture_failure='Capture64MiB budget exceeded';latch(capture_failure);stop_due=stop_due or hw.now()
   for e in tail.read():
    count+=1;name=e['event']
    try:
     # A non-actuating typo before START may be corrected within V3's original10s.
     if name!='CONFIRMATION_REJECTED' or starts:policy.feed(e)
     if name=='READY':
      ready=True
      if hasattr(hw,'ready_gate'):hw.ready_gate(p)
      print('[3/4] ACTION — READY. '+('Powered idle đã PASS. ' if hasattr(hw,'ready_gate') else 'Có thể nối/bật VM như trên, kiểm idle; ')+'Forward →manual confirm MỘT lần →nói STOP NGAY khi quay. Không gõ Enter ở cue này.',flush=True)
     if name=='PENDING_CONFIRMATION':need(starts==0 and e['command']['intent']=='FORWARD','Unexpected/new movement pending; no additional movement')
     if name=='CONFIRM_RESULT':
      starts+=1;r=e.get('response') or {};need(starts==1 and r.get('authority')=='ACCEPTED' and r.get('state')=='ACTIVE' and r.get('mode')=='VOICE','Unexpected/repeated or unaccepted START')
     if name=='STOP':
      need(e.get('confirmed'),'STOP unconfirmed')
      if starts:
       stopped=True;print('[4/4] STOP confirmed: quan sát bánh dừng khi VM còn ON; cutoff OFF/rút VM, rồi /quit. KHÔNG thêm hướng/confirm.',flush=True)
     if name=='TERMINAL':need(stopped,'Automatic terminal/LIMIT before explicit STOP; not spoken STOP acceptance')
     if hasattr(hw,'event'):hw.event(e,p)
    except RuntimeError as exc:
     latch(str(exc));stop_due=stop_due or (hw.now()+.30 if name=='UNCERTAIN' else hw.now())
    if name=='TRANSPORT_END' and failure:stop_due=hw.now() # H/T payload flushed before interrupting app.
   if child_exit is not None:break # Final complete JSON records were drained first.
   if stop_due is not None and hw.now()>=stop_due:
    hw.interrupt_voice(voice);break
   hw.sleep(.02)
  if voice.poll() is None:
   try:exit_voice=voice.wait(timeout=3)
   except subprocess.TimeoutExpired:
    voice.kill();exit_voice=voice.wait(timeout=2);latch('Voice cleanup required kill; actual exit retained')
  else:exit_voice=voice.returncode
  append(p/'network/clock_anchors.jsonl',hw.anchor())
  save(p/'pc/exit.json',dict(utc=utc(),actual_exit=exit_voice,supervised_stop_requested=stop_due is not None))
  if exit_voice!=0:latch('Voice actual exit='+str(exit_voice))
  if not (ready and starts==1 and stopped):latch('Required one START/confirmed STOP sequence incomplete')
 except BaseException as exc:
  message=type(exc).__name__+': '+str(exc)
  if consumed:latch(message)
  else:failure=message;append(p/'setup/blocked.jsonl',dict(utc=utc(),reason=message,test_consumed=False));print('BLOCKED setup — chưa capture/UDP/mic; VM rời. '+message,flush=True)
 finally:
  if voice is not None and voice.poll() is None:
   try:hw.interrupt_voice(voice);exit_voice=voice.wait(timeout=3)
   except BaseException as exc:
    failure=failure or 'Voice cleanup: '+str(exc)
    try:voice.kill();exit_voice=voice.wait(timeout=2)
    except BaseException as kill_exc:failure=failure or 'Voice kill: '+str(kill_exc)
   save(p/'pc/exit.json',dict(utc=utc(),actual_exit=exit_voice,supervised_stop_requested=True))
  # Automatic closure is explicitly operator-authorized by this one launcher;
  # preserve actual exit/provenance, separate pcap quality from test failure.
  if capture is not None and life is not None:
   try:
    if capture.poll() is None:
     life.request_stop(reason='operator',send_interrupt=hw.interrupt_capture)
     life.record['cleanup_trigger']='operator-authorized launcher automatic cleanup; no fabricated manual keypress'
    actual=capture.wait(timeout=4)
   except BaseException as exc:actual=capture.poll();capture_failure=capture_failure or 'Capture cleanup: '+str(exc)
   log=(p/'network/tcpdump.stderr.log').read_text(errors='replace');drops=re.search(r'(\d+) packets dropped by kernel',log);quality=False
   try:meta,packets=pcap.read_pcap(p/'network/traffic.pcap');quality=True;save(p/'network/packet_inventory.json',dict(meta=meta,sha256=sha(p/'network/traffic.pcap')))
   except BaseException as exc:capture_failure=capture_failure or 'Pcap incomplete: '+str(exc)
   recorder=life.finish(actual,closed=actual is not None,packet_file_complete=quality,kernel_drops=int(drops[1]) if drops else None,prior_failure=capture_failure)
   save(p/'network/recorder_end.json',recorder)
   if not recorder['classification']['capture_ok']:failure=failure or 'Recorder not complete/normal-provenance; retain raw status'
  elif getattr(hw,'capture_process',None) is not None:
   proc=hw.capture_process
   try:proc.terminate();actual=proc.wait(timeout=4)
   except BaseException:actual=proc.poll()
   save(p/'network/unbound_capture_end.json',dict(actual_exit=actual,closed=actual is not None,reason='PID handshake failed; owned sudo terminated, independent120s bound retained'))
  hw.close_handles();signal.signal(signal.SIGINT,old)
 if consumed:
  try:hw.ask('VM PHẢI ĐÃ RÚT, cutoff OFF. Enter xác nhận đóng nguồn; không thử lại trong session này.');VM_final=True
  except BaseException as exc:failure=failure or 'Final VM attestation: '+str(exc)
  if failure and not (p/'ABORT.json').exists():save(p/'ABORT.json',dict(utc=utc(),reason=failure))
  save(p/'result.json',dict(utc=utc(),classification='ABORT/INCOMPLETE' if failure else 'OBSERVATION_COMPLETE; OFFLINE REVIEW REQUIRED',failure=failure,app_actual_exit=exit_voice,observed_START_ACKs=starts,confirmed_STOP_after_START=stopped,final_VM_disconnected_operator_attested=VM_final,physical_VM_edge_time=None,recorder_classification=None if recorder is None else recorder['classification'],note='No physical motor/STOP cause verdict without operator observations and packet/event correlation'))
  save(p/'inventory.json',{str(f.relative_to(p)):sha(f) for f in p.rglob('*') if f.is_file() and f.name!='inventory.json'})
 print('Evidence: '+str(p),flush=True);return 2 if failure else 0
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('session',type=Path);ap.add_argument('--check',action='store_true');a=ap.parse_args()
 if a.check:check(a.session);print('FILE-ONLY preparation check PASS')
 else:raise SystemExit(run(a.session))
