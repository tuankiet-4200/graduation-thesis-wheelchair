"""Operator-only15s Hand RX plus before/after existing SWD snapshots.
No Bridge serial open; no MODE/START/STOP/K0/reset/ROM/flash command.
Read-only Hand FD, no DTR/RTS write/flush/baud-edge; existing parser and reader.
"""
from pathlib import Path
import fcntl,json,os,select,signal,sys,termios,time
R=Path('/home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01')
sys.path.insert(0,str(R/'tools'))
import capture_b_lite_hand as hand
import m10_rf5_operator as o
import m10_independent_operator as ids
import m10_rf5_deploy as deploy
import m10_rf5_serial_rx as rx
from types import SimpleNamespace

def receive(p,port):
 fd=None;rows=[];imu=[];buf=b'';start=time.monotonic();boot_text=[];nbytes=0;nontext=0
 try:
  fd=os.open(port,os.O_RDONLY|os.O_NOCTTY|os.O_NONBLOCK|os.O_CLOEXEC)
  fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);fcntl.ioctl(fd,termios.TIOCEXCL)
  before=hand.modem_state(fd);a=termios.tcgetattr(fd)
  a[0]=0;a[1]=0;a[3]=0;a[2]&=~(termios.PARENB|termios.CSTOPB|termios.CSIZE|termios.CRTSCTS|termios.HUPCL)
  a[2]|=termios.CS8|termios.CREAD|termios.CLOCAL;a[4]=a[5]=termios.B115200
  a[6][termios.VMIN]=0;a[6][termios.VTIME]=0;termios.tcsetattr(fd,termios.TCSANOW,a)
  after=hand.modem_state(fd);o.save(p/'serial_settings.json',dict(kernel=termios.tcgetattr(fd)[:6],modem_before=before,modem_after=after,opens=1,serial_TX=0,modem_writes=0,flushes=0))
  o.need(before is None or after is None or not ((before^after)&(termios.TIOCM_DTR|termios.TIOCM_RTS)),'Modem lines changed during settings; stop, no reopen')
  start=time.monotonic();print('WAIT 15s — Hand yen/Neutral, tha deadman. Khong bam/nghieng/K0/Triple.',flush=True)
  while time.monotonic()-start<15:
   ready,_,_=select.select([fd],[],[],.02)
   if not ready:continue
   raw=os.read(fd,4096);o.need(raw,'Hand serial EOF; no reopen');at=time.monotonic()-start
   with (p/'hand.bin').open('ab') as f:f.write(raw)
   nbytes+=len(raw);nontext+=rx.bad_bytes(raw);o.need(nbytes<=256000,'RX evidence cap exceeded')
   o.append(p/'rx.jsonl',dict(utc=o.UTC(),elapsed_s=at,hex=raw.hex()));buf+=raw
   o.need(at<=5 or not rx.bad_bytes(raw),'Hand corrupt RX beyond startup; preserve, no reopen/serial campaign')
   while b'\n' in buf:
    line,buf=buf.split(b'\n',1);text=hand.ANSI.sub('',line.decode(errors='replace'))
    if hand.BOOT.search(text):
     boot_text.append(dict(elapsed_s=at,line=text));o.need(not rows,'Boot text after Hand telemetry; continuity lost, no retry')
    v=hand.parse(text)
    if v:rows.append(dict(v,elapsed_s=at));o.append(p/'hand_state.jsonl',rows[-1])
    v=hand.parse_imu(text)
    if v:imu.append(dict(v,elapsed_s=at));o.append(p/'imu.jsonl',imu[-1])
   o.need(len(buf)<=16384,'Unterminated Hand line; stop, no serial investigation/reopen')
 finally:
  if fd is not None:os.close(fd)
 return dict(seconds=time.monotonic()-start,bytes=nbytes,nontext_bytes=nontext,boot_text=boot_text,rows=rows,imu=imu)

def assess(v):
 rows=v['rows'];last=rows[-1] if rows else {};recent=[r for r in rows if v['seconds']-r['elapsed_s']<=2]
 if len(recent)<3 or not hand.raw_live(v['imu'],v['seconds']):return 'NO_FRESH_PROGRESSING_HAND_IMU_LOGS'
 if last['cal']!=1 or last['reason']!='OK' or last['need_neutral']!=0:return 'HAND_CALIBRATION_OR_INPUT_NOT_READY'
 if last.get('diag_ok')!=1 or last.get('diag_age_ms',999)>40:return 'HAND_BUTTON_DIAGNOSTIC_STALE'
 if last.get('raw')!=1:return 'DEADMAN_NOT_RELEASED'
 if last['state']!='NEUTRAL':return 'HAND_NOT_NEUTRAL'
 if last.get('why')==8:return 'HAND_RADIO_OR_CHALLENGE_NOT_FRESH'
 if last.get('why')==0:return 'HAND_CONTEXT_NOT_CONNECTED'
 if last.get('db')!=1:return 'HAND_DEBOUNCE_OR_CONTROL_CONTEXT_NOT_RELEASED'
 if last.get('why')==5 and last.get('q')==1:return 'HAND_RELEASED_NEUTRAL_QUALIFIED; correlate central after snapshot'
 return 'HAND_STATE_REQUIRES_REVIEW'

def main(p,io=None,receiver=receive,preflight=None):
 pin=o.load(p/'preparation.json')
 for n,h in pin['files'].items():o.need(o.sha(R/n)==h,'Pinned local file changed: '+n)
 ids.references();o.need(not (p/'run.once').exists(),'Observation used; no repeat/reopen');o.once(p/'run.once')
 samples=[];v=None;error=None;code=1
 def deadline(*_):raise TimeoutError('30s observation bound')
 old=signal.signal(signal.SIGALRM,deadline);signal.alarm(30)
 try:
  usb=(preflight or (lambda:{r:deploy.Hardware().preflight(r) for r in ['hand','stm32']}))();o.save(p/'usb.json',usb)
  b=o.load(ids.MANIFEST)['boards']['stm32'];io=io or o.IO();read=io.snapshot_reader(SimpleNamespace(p=p,pins=dict(snapshot=b['snapshot'],diagnostics=b['hand_diagnostics'])),'boot')
  def sample(stage):
   row=read();o.append(p/'capture/boot/snapshots.jsonl',dict(row,stage=stage));s=row['snapshot'];d=row['diagnostics']
   o.need(s['version']==b['snapshot']['version'] and s['profile']==2 and d['version']==b['hand_diagnostics']['version'] and d['ack']==s['ack'] and d['tick']==s['tick'],'Snapshot/companion mismatch')
   samples.append(row);o.need(not s['authorized'] and not s['drive_permit'] and not s['stby'] and not s['ccr1'] and not s['ccr2'],'Unexpected active output; release Hand, VM stays off')
   o.need(s['starts']==samples[0]['snapshot']['starts'] and s['icr_starts']==samples[0]['snapshot']['icr_starts'],'Unexpected START; no continuation')
   return row
  before=sample('before');o.need(before['snapshot']['initialized'] and not before['snapshot']['icr_fault'] and not before['snapshot']['faults'] and before['diagnostics']['selected']==1,'Central state changed since review; preserve snapshot before Hand RX')
  v=receiver(p,usb['hand']['resolved']);o.save(p/'hand_observation.json',v);sample('after');code=0
 except BaseException as exc:error=type(exc).__name__+': '+str(exc);code=130 if isinstance(exc,KeyboardInterrupt) else 1
 finally:
  signal.alarm(0);signal.signal(signal.SIGALRM,old)
  report=dict(utc=o.UTC(),classification='OBSERVATION_ONLY' if code==0 else 'INCOMPLETE',actual_exit=code,error=error,serial_TX=0,movement_requested=False,reset_requested=False,Bridge_console_opened=False)
  if v:report.update(first_Hand_condition=assess(v),last_Hand=v['rows'][-1] if v['rows'] else None,live_IMU_logs=hand.raw_live(v['imu'],v['seconds']),RX_bytes=v['bytes'],nontext_bytes=v['nontext_bytes'],boot_text=v['boot_text'])
  if samples:
   a=samples[-1]['snapshot'];d=samples[-1]['diagnostics'];report['central_after']=dict(tick=a['tick'],mode=d['selected'],fault=a['icr_fault'],accepted_live=d['accepted_live'],received_at=d['received_at'],accepted=d['accepted'],rejected=d['rejected'],flags=d['flags'],command=d['command'],rx_age_ms=(a['tick']-d['accepted_rx_at'])&0xffffffff,proof_age_ms=(a['tick']-d['accepted_beacon'])&0xffffffff,starts=a['starts'],stby=a['stby'],ccr1=a['ccr1'],ccr2=a['ccr2'])
  o.save(p/'result.json',report);o.save(p/'inventory.json',{str(f.relative_to(p)):o.sha(f) for f in p.rglob('*') if f.is_file() and f.name!='inventory.json'})
 print('OBSERVATION ONLY exit='+str(code)+' error='+str(error),flush=True)
 print(report.get('first_Hand_condition','No complete Hand observation'),flush=True)
 if v:print('Hand: '+str(report['last_Hand']),flush=True)
 print('Central: '+str(report.get('central_after')),flush=True);print('Evidence: '+str(p),flush=True)
 return code

if __name__=='__main__':raise SystemExit(main(Path(__file__).resolve().parent))
