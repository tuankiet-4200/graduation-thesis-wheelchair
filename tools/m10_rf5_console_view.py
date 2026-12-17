"""Display-only serial presentation and read-only file status. No hardware API."""
from pathlib import Path
import argparse,json,re,time
URGENT=re.compile(r'hand_mode|MODE[_ ]|\bSTOP(?:PED)?\b|triple|FAULT|RECOVER|Guru|panic|abort|\berror\b|^[EW] \(',re.I)
IMPORTANT=re.compile(URGENT.pattern+r'|calibrat',re.I)
CONTROL=re.compile(r'\bCONTROL_INPUT\b')
MPU=re.compile(r'\bmpu6050:',re.I)
def hand_state(line):
 if not CONTROL.search(line):return None
 values={key:re.search(r'\b'+key+r'=(\w+)',line) for key in ['state','cal','need_neutral','reason']}
 if not all(values.values()):return None
 return tuple(values[key][1] for key in ['state','cal','need_neutral','reason'])
def text_line(line):return re.sub(r'\x1b\[[0-9;]*[A-Za-z]','',line).strip()
class ConsoleView:
 def __init__(self,start,emit=print):
  self.start=start;self.next=start+5;self.emit=emit;self.hand=None;self.mode=None;self.rx={'hand':0,'bridge':0};self.last={};self.bad=set();self.ready_pending=False
 def out(self,text):self.emit(text)
 def received(self,role,data,now):
  self.rx[role]+=len(data);self.last[role]=now
  if role not in self.bad and any(x not in (9,10,13,27) and not 32<=x<=126 for x in data):
   self.bad.add(role);self.out('['+role+'] non-text RX observed; raw bytes retained; admission guards remain active.')
 def line(self,role,line,now):
  line=text_line(line)
  if not line:return
  state=hand_state(line) if role=='hand' else None
  if URGENT.search(line):self.out('['+role+'] '+line)
  elif state is not None:
   if state!=self.hand:
    ready=state==('NEUTRAL','1','0','OK')
    self.out('[hand] '+('HAND READY: cal=1, NEUTRAL, OK' if ready else 'Hand state/calibration: '+str(state)))
  elif not MPU.search(line):self.out('['+role+'] '+line)
  if state is not None:self.hand=state
 def request(self,mode):self.out('[B] MODE REQUEST '+('VOICE' if mode==4 else 'HAND')+' sent; waiting for actual central ACK.')
 def actual(self,result,initial=False):
  if result['outcome']==10:self.mode=result['selected']
  if initial and result['outcome']==10 and result['selected']==4:
   self.ready_pending=True
 def summary(self,now):
  if self.ready_pending:
   self.ready_pending=False
   self.out('[B] READY / VOICE ACK CONFIRMED. Start Terminal A, then C1 -> C2. KEEP B RUNNING; inspect/copy using terminal_status.sh in another terminal.')
  if now<self.next:return
  self.next=now+5
  age=lambda role:'-' if role not in self.last else f'{now-self.last[role]:.1f}s'
  self.out(f'[B STATUS] elapsed={now-self.start:.0f}s rx H/B={self.rx["hand"]}/{self.rx["bridge"]} Hand={self.hand or "waiting"} mode={self.mode if self.mode is not None else "waiting ACK"} last RX H/B={age("hand")}/{age("bridge")}. Raw capture continues.')

def load_optional(path):
 try:return json.loads(path.read_text())
 except (FileNotFoundError,json.JSONDecodeError):return None
def tail_rows(path,limit=524288):
 try:
  with path.open('rb') as f:
   f.seek(0,2);size=f.tell();f.seek(max(0,size-limit));raw=f.read()
  lines=raw.split(b'\n')[:-1]
  if size>limit:lines=lines[1:]
  out=[]
  for line in lines:
   try:out.append(json.loads(line))
   except (ValueError,UnicodeDecodeError):continue
  return out
 except FileNotFoundError:return []
def status(p,last=20):
 # No mkdir/save/append/marker/pin mutation, and no serial/USB/network backend.
 live=load_optional(p/'console/live.json');ending=load_optional(p/'console/ending.json');abort=load_optional(p/'ABORT.json');modes=tail_rows(p/'console/modes.jsonl')
 print('READ ONLY:',p)
 print('B:', 'ABORT / do not retry' if abort else 'CLOSED' if ending else 'RUNNING' if live else 'not started')
 if live:print(f'Heartbeat age: {time.monotonic()-live["monotonic_s"]:.2f}s; initial_ACK={live["initial_ack"]}')
 if abort:print('ABORT:',json.dumps(abort))
 if modes:print('Latest actual mode:',json.dumps(modes[-1]))
 print('Completed markers:',', '.join(n for n in ['preflight.once','console.once','capture_idle.once','udp_stop.once','pc_idle.once','capture_fault.once','fault.once','finish.once'] if (p/n).exists()) or 'none')
 for role in ['hand','bridge']:
  file=p/f'console/{role}.bin';print(role+' raw bytes:',file.stat().st_size if file.exists() else 0)
 buffers={'hand':'','bridge':''};important=[];latest_hand=None
 for r in tail_rows(p/'console/rx.jsonl'):
  role=r['role'];buffers[role]+=bytes.fromhex(r['hex']).decode(errors='replace')
  while '\n' in buffers[role]:
   line,buffers[role]=buffers[role].split('\n',1);line=text_line(line)
   if role=='hand' and hand_state(line):latest_hand=(r['utc'],hand_state(line))
   if URGENT.search(line) or (not CONTROL.search(line) and IMPORTANT.search(line)):important.append((r['utc'],role,line))
 if latest_hand:print('Latest Hand telemetry:',latest_hand)
 print('Important serial lines (bounded tail; full raw files unchanged):')
 for utc,role,line in important[-last:]:print(utc,'['+role+']',line)
 for name in ['console/hand_mode.jsonl','pc/idle/ack_cues.jsonl','pc/idle/events.jsonl','pc/fault/exit.json','pc/fault/fresh_authorization.json']:
  file=p/name
  if not file.exists():continue
  print('Evidence:',file)
  if file.suffix=='.json':
   value=load_optional(file) or {};text=json.dumps(value);print(text[:1500]+(' ... (see full file)' if len(text)>1500 else ''))
  else:
   for row in tail_rows(file)[-last:]:
    text=json.dumps(row)
    if name.startswith('console/') or name.endswith('ack_cues.jsonl') or IMPORTANT.search(text) or row.get('event') in ['READY','PAUSED','RESUMED','PENDING_CONFIRMATION','FAIL_CLOSED','UNCERTAIN']:print(text)
 print('Connectivity STOP evidence:',p/'pc/udp_stop/console.log')
 stop=p/'pc/udp_stop/console.log'
 if stop.exists():
  with stop.open('rb') as f:f.seek(0,2);size=f.tell();f.seek(max(0,size-8192));tail=f.read().decode(errors='replace')
  for line in [x for x in tail.splitlines() if IMPORTANT.search(x)][-3:]:print(line[:600]+(' ... (see full file)' if len(line)>600 else ''))
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--session',type=Path,required=True);parser.add_argument('--last',type=int,default=20);a=parser.parse_args();status(a.session.resolve(),max(1,min(a.last,100)))
if __name__=='__main__':main()
