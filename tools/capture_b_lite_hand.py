#!/usr/bin/env python3
"""Operator-only bounded Hand console reader. --verify-local never opens a port.
Receive-only FD; no serial writes, DTR/RTS ioctls, reset, ROM queries or retries.
Kernel/USB driver transitions on first-open/last-close cannot be guaranteed absent.
"""
from pathlib import Path
import argparse,collections,datetime,fcntl,hashlib,json,math,os,re,select,statistics,struct,sys,tempfile,termios,time

R=Path(__file__).resolve().parents[1]
MANIFEST=R/'docs/testing/evidence/B_LITE/software_20261212_02_comm_recovery/final_manifest.json'
SESSION=R/'docs/testing/evidence/B_LITE/hardware/comm_recovery_retest'
PORT='/dev/serial/by-path/pci-0000:00:14.0-usb-0:4:1.0-port0'
MAC='38:18:2b:2e:e9:d4'
ANSI=re.compile(r'\x1b\[[0-?]*[ -/]*[@-~]')
POSE=re.compile(r'pitch_rel=([-+\d.]+) roll_rel=([-+\d.]+) state=(\w+) reason=(\w+) cal=(\d+) need_neutral=(\d+) map=(\w+)')
BUTTON=re.compile(r'btn\[ok/raw/db/why/q/intent/age\]=(\d+)/(\d+)/(\d+)/(\d+)/(\d+)/(\d+)/(\d+)')
IMU=re.compile(r'addr=0x([\da-fA-F]+) ax=([-+\d.]+)g ay=([-+\d.]+)g az=([-+\d.]+)g gx=([-+\d.]+)dps gy=([-+\d.]+)dps gz=([-+\d.]+)dps samples=(\d+)')
BOOT=re.compile(r'\brst:0x|\bboot:0x|ESP-ROM:|ets Jun\s+8\s+2016|B_LITE_HAND wire3 boot=')
WHY=['WAIT_LINK','FAULT','INPUT_INVALID','NEED_RELEASE','NEED_NEUTRAL','WAIT_PRESS','WAIT_DIRECTION','ACTIVE','RF_HOLD']
ORIENTATION_PLAN=[
 (0,'NEUTRAL_INITIAL','NEUTRAL: comfortable resting wrist, fingers facing forward; Dead-man RELEASED throughout.'),
 (6,'FORWARD','FORWARD: lower fingertips about15–20 degrees slowly over2s; hold. Keep forearm still, no button.'),
 (12,'NEUTRAL_1','Return comfortable NEUTRAL, button remains RELEASED.'),
 (15,'BACKWARD','BACKWARD: raise fingertips about15–20 degrees slowly over2s; hold. No button.'),
 (21,'NEUTRAL_2','Return comfortable NEUTRAL, button remains RELEASED.'),
 (24,'LEFT','LEFT: lower the left edge of your hand about15–20 degrees slowly over2s; hold. Do not sweep/yaw. No button.'),
 (30,'NEUTRAL_3','Return comfortable NEUTRAL, button remains RELEASED.'),
 (33,'RIGHT','RIGHT: lower the right edge of your hand about15–20 degrees slowly over2s; hold. Do not sweep/yaw. No button.'),
 (39,'NEUTRAL_FINAL','Return comfortable NEUTRAL and stay released until DONE at44s.')]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
utc=lambda:datetime.datetime.now(datetime.timezone.utc).isoformat()

def profile(manifest=MANIFEST):
 manifest=manifest.resolve()
 v=json.loads(manifest.read_text());hand=v['esp_builds']['hand'];cfg=next(a for a in hand['artifacts'] if a['path'].endswith('/sdkconfig'));p=R/cfg['path']
 assert sha(p)==cfg['sha256'],'Config hash mismatch'
 values=dict(re.findall(r'^(CONFIG_\w+)=(.*)$',p.read_text(),re.M))
 assert values['CONFIG_ESP_CONSOLE_UART_NUM']=='0' and values['CONFIG_ESP_CONSOLE_UART_BAUDRATE']=='115200'
 assert values['CONFIG_LOG_DEFAULT_LEVEL']=='3' and values['CONFIG_ESP_CONSOLE_UART_DEFAULT']=='y'
 assert all(values.get(k)=='y' for k in ['CONFIG_ICR_ENABLED','CONFIG_ICR_LITE','CONFIG_HAND_MPU6050_ENABLED','CONFIG_HAND_GESTURE_ENABLED','CONFIG_HAND_GESTURE_MAPPING_VERIFIED'])
 flash=R/v['existing_flash_evidence'];first=json.loads((flash/'hand_flash.json').read_text())[0];log=flash/first['log']
 assert sha(log)==first['sha256'] and MAC in log.read_text().lower()
 a=first['argv'];assert a[a.index('--port')+1]==PORT and 'read_mac'in a
 image=next(a for a in hand['artifacts'] if a['path'].endswith('.bin'));assert sha(R/image['path'])==image['sha256']
 return dict(port=PORT,historical_mac=MAC,baud=115200,framing='8N1',console_uart=0,
             identity_basis='Historical exact-port MAC association plus local selected-candidate hashes; no live MAC/ROM query. New-image hardware identity requires its separate operator flash/readback record',
             manifest=str(manifest.relative_to(R)),manifest_sha256=sha(manifest),config=cfg,image=image,
             historical_identity_log=str(log.relative_to(R)),historical_identity_log_sha256=sha(log))

def parse(line):
 clean=ANSI.sub('',line);m=POSE.search(clean);b=BUTTON.search(clean)
 if not m:return None
 pitch,roll,state,reason,cal,need,mapping=m.groups()
 row=dict(pitch_rel=float(pitch),roll_rel=float(roll),state=state,reason=reason,cal=int(cal),need_neutral=int(need),mapping=mapping)
 stamp=re.search(r'\b[IEWDV] \((\d+)\)',clean)
 if stamp:row['esp_log_ms']=int(stamp[1])
 if b:
  row.update(dict(zip(['diag_ok','raw','db','why','q','intent','diag_age_ms'],map(int,b.groups()))))
  row['why_name']=WHY[row['why']] if row['why']<len(WHY) else 'UNKNOWN'
  row['NOT_RELEASED_from_diag']=int(not row['raw'] or row['db']!=1) if row['diag_ok'] else None
 # These are diagnostic samples, not a wire packet or sensor acquisition-age proof.
 row['VALID_wire_bit']=None;row['ENABLE_wire_bit']=None
 return row

def parse_imu(line):
 clean=ANSI.sub('',line);m=IMU.search(clean)
 if not m:return None
 values=list(map(float,m.groups()[1:7]))
 if not all(math.isfinite(x) for x in values):return None
 row=dict(address=int(m[1],16),accel_g=values[:3],gyro_dps=values[3:],sample_count=int(m[8]))
 stamp=re.search(r'\b[IEWDV] \((\d+)\)',clean)
 if stamp:row['esp_log_ms']=int(stamp[1])
 return row

def orientation_index(now):
 return max(i for i,(at,_,_) in enumerate(ORIENTATION_PLAN) if at<=now)

def raw_live(rows,now):
 recent=[r for r in rows if now-2<=r['elapsed_s']<=now]
 if len(recent)<3 or now-recent[-1]['elapsed_s']>1:return False
 first,last=recent[0],recent[-1]
 if 'esp_log_ms' not in first or 'esp_log_ms' not in last:return False
 target=(last['esp_log_ms']-first['esp_log_ms'])&0xffffffff
 samples=(last['sample_count']-first['sample_count'])&0xffffffff
 return 500<=target<=2500 and 0<samples<0x80000000 and abs(target-1000*(last['elapsed_s']-first['elapsed_s']))<=500

def orientation_summary(rows):
 phases={}
 for _,label,_ in ORIENTATION_PLAN:
  held=[r for r in rows if r['phase']==label and r['stable_window']]
  record={'samples':len(held)}
  if held:
   record.update(accel_median_g=[statistics.median(r['accel_g'][i] for r in held) for i in range(3)],
                 accel_range_g=[[min(r['accel_g'][i] for r in held),max(r['accel_g'][i] for r in held)] for i in range(3)],
                 gyro_median_dps=[statistics.median(r['gyro_dps'][i] for r in held) for i in range(3)],
                 accel_norm_range_g=[min(math.sqrt(sum(x*x for x in r['accel_g'])) for r in held),max(math.sqrt(sum(x*x for x in r['accel_g'])) for r in held)])
  phases[label]=record
 required=['NEUTRAL_INITIAL','FORWARD','BACKWARD','LEFT','RIGHT','NEUTRAL_FINAL']
 return dict(phases=phases,coverage_complete=all(phases[k]['samples']>=3 for k in required),
             mapping_verified=False,rotation_selected=False,
             limitations=['Sensor-frame scaled raw values, rounded0.01g/0.1dps at about2Hz; no high-rate gyro integration or exact rotation proof.',
                          'Pose labels follow host cues/receipt time; operator must report missed/different actions. First2s of each cue excluded from held statistics.'])

def qualified(rows,now):
 recent=[r for r in rows if now-2<=r['elapsed_s']<=now]
 return len(recent)>=2 and recent[-1]['elapsed_s']-recent[0]['elapsed_s']>=.4 and now-recent[-1]['elapsed_s']<=1.0 and all(
  r['state']=='NEUTRAL' and r['cal']==1 and r['need_neutral']==0 and r['mapping']=='VERIFIED' and
  r.get('diag_ok')==1 and r.get('raw')==1 and r.get('db')==1 and r.get('q')==1 and
  r.get('intent')==0 and r.get('why')==5 and r.get('diag_age_ms',9999)<=40 for r in recent)

def modem_state(fd):
 try:return struct.unpack('I',fcntl.ioctl(fd,termios.TIOCMGET,struct.pack('I',0)))[0]
 except OSError:return None

def existing_reader(port):
 """Read host /proc metadata only; never kill/disconnect another console."""
 target=str(Path(port).resolve())
 for proc in Path('/proc').iterdir():
  if not proc.name.isdigit():continue
  try:files=list((proc/'fd').iterdir())
  except OSError:continue
  for fd in files:
   try:
    if os.readlink(fd)==target:return int(proc.name)
   except OSError:pass
 return None

def record(port,out,seconds=20,button_check=False,orientation=False):
 if orientation and (button_check or seconds!=44):raise ValueError('Orientation is fixed44s, Dead-man released; no button check')
 rows=[];imu_rows=[];events=[];fd=None;before=after=None;error=None;status='IN PROGRESS';button_allowed=False;checked=False;released=False;press_at=None;start=None;pending=b'';phase=0;phase_began=0
 def cue(text):
  events.append(dict(host_utc=utc(),elapsed_s=time.monotonic()-start,text=text));print('\a'+text,flush=True)
 try:
  fd=os.open(port,os.O_RDONLY|os.O_NOCTTY|os.O_NONBLOCK|os.O_CLOEXEC)
  fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);fcntl.ioctl(fd,termios.TIOCEXCL)
  before=modem_state(fd);a=termios.tcgetattr(fd)
  a[0]=0;a[1]=0;a[3]=0
  a[2]&=~(termios.PARENB|termios.CSTOPB|termios.CSIZE|termios.CRTSCTS|termios.HUPCL)
  a[2]|=termios.CS8|termios.CREAD|termios.CLOCAL;a[4]=a[5]=termios.B115200
  a[6][termios.VMIN]=0;a[6][termios.VTIME]=0;termios.tcsetattr(fd,termios.TCSANOW,a)
  after=modem_state(fd)
  if before is not None and after is not None and ((before^after)&(termios.TIOCM_DTR|termios.TIOCM_RTS)):raise RuntimeError('DTR/RTS state changed during configuration; stop, no retry')
  start=time.monotonic();cue(ORIENTATION_PLAN[0][2]+' No K0/reset/recalibration.' if orientation else 'WAIT: Neutral, Dead-man RELEASED. No K0, no tilt. Do not press unless explicitly cued.')
  with (out/'raw.bin').open('xb') as raw,(out/'received.jsonl').open('x') as received:
   while time.monotonic()-start<seconds:
    now=time.monotonic()-start
    if orientation:
     next_phase=orientation_index(now)
     if next_phase!=phase:
      if next_phase!=phase+1 or now-ORIENTATION_PLAN[next_phase][0]>.5:raise RuntimeError('Orientation cue missed/delayed; return Neutral/released, stop, no rushed actions')
      if next_phase==1 and not raw_live(imu_rows,now):raise RuntimeError('Fresh progressing raw IMU logs not established; no tilt, no retry')
      phase=next_phase;phase_began=now;cue(ORIENTATION_PLAN[phase][2])
     if now>=6 and (not imu_rows or now-imu_rows[-1]['elapsed_s']>1.5):raise RuntimeError('Raw IMU logs stopped; return Neutral/released and stop')
    if not orientation and now>=10 and not checked:
     checked=True;button_allowed=button_check and now<10.5 and qualified(rows,now)
     if button_allowed:press_at=now
     cue('PRESS DEAD-MAN NOW, keep Neutral; hold until RELEASE cue in1s.' if button_allowed else 'WAIT: NO PRESS. Qualification not established or observation-only; remain released/Neutral.')
    if button_allowed and not released and now>=press_at+1:released=True;cue('RELEASE DEAD-MAN NOW; stay Neutral/released until DONE.')
    ready,_,_=select.select([fd],[],[],min(.05,max(0,seconds-now)))
    if not ready:continue
    data=os.read(fd,4096)
    if not data:raise RuntimeError('Serial disconnected/EOF; preserve evidence, no reconnect')
    raw.write(data);raw.flush();at=time.monotonic()-start
    received.write(json.dumps(dict(host_utc=utc(),elapsed_s=at,bytes_hex=data.hex()))+'\n');received.flush()
    pending+=data
    while b'\n'in pending:
     line,pending=pending.split(b'\n',1);text=ANSI.sub('',line.decode(errors='replace'))
     if BOOT.search(text):raise RuntimeError('Boot/reset banner observed (possibly buffered); unchanged-boot continuation is NOT established. Stop, no retry')
     row=parse(text)
     if row:
      row.update(host_utc=utc(),elapsed_s=at);rows.append(row)
      if orientation and row.get('diag_ok')==1 and (row.get('raw')==0 or row.get('db')==2 or row.get('intent',0)!=0):raise RuntimeError('Button press/intent observed during released-only orientation check; release/Neutral and stop')
      if button_allowed and not released and (row['state']!='NEUTRAL' or row['cal']!=1 or row['need_neutral']!=0):
       released=True;cue('RELEASE NOW: Neutral/validity lost during button phase; no more button actions.')
     imu=parse_imu(text)
     if imu:
      if orientation and imu_rows:
       old=imu_rows[-1]
       if not 0<((imu['sample_count']-old['sample_count'])&0xffffffff)<0x80000000:raise RuntimeError('Raw sample counter duplicate/backward; continuity unverified, stop')
      imu.update(host_utc=utc(),elapsed_s=at,phase=ORIENTATION_PLAN[phase][1] if orientation else 'OBSERVATION',stable_window=orientation and at-phase_began>=2 and orientation_index(at)==phase)
      imu_rows.append(imu)
    if len(pending)>16384:pending=b'' # Raw/chunks preserved; bound an unterminated garbage line.
  if orientation and (not rows or not orientation_summary(imu_rows)['coverage_complete']):raise RuntimeError('Orientation coverage incomplete; preserve raw/labels and stop, mapping NOT verified')
  status='CAPTURE COMPLETE; diagnostic evidence only, not hardware acceptance' if rows else 'NO GESTURE DIAGNOSTICS; evidence inconclusive, no retry'
 except (Exception,KeyboardInterrupt) as ex:
  error=str(ex) or 'Interrupted';status='STOP: '+error
 finally:
  if fd is not None:os.close(fd) # HUPCL stays cleared; do not restore/toggle modem lines.
  summary=dict(status=status,error=error,elapsed_s=time.monotonic()-start if start else 0,
    rows=rows,imu_rows=imu_rows,events=events,orientation_requested=orientation,button_check_requested=button_check,button_cue_sent=button_allowed,
    observations={k:dict(collections.Counter(str(r.get(k,'missing')) for r in rows)) for k in ['state','reason','cal','need_neutral','raw','db','why_name','q','intent','NOT_RELEASED_from_diag']},
    serial_bytes_written=0,reset_requested=False,modem_control_writes=0,modem_after_open=before,modem_after_config=after,
    limitations=['No DTR/RTS write ioctls; kernel/USB first-open/last-close pulses cannot be excluded by software.',
     'No live MAC verification. No GPIO or wire flags are measured directly; console diagnostics only.',
     'VALID/ENABLE not logged as packet bits; sensor-acquisition freshness cannot be reconstructed exactly.',
     '500ms/200ms logging cannot measure20ms debounce timing. Host receipt timestamps are not target event timestamps.'])
  (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
  if orientation:(out/'orientation.json').write_text(json.dumps(orientation_summary(imu_rows),indent=2)+'\n')
  print('\aDONE: Dead-man RELEASED/Neutral. '+status+'\nEvidence: '+str(out),flush=True)
 return summary

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--verify-local',action='store_true');ap.add_argument('--manifest',type=Path,default=MANIFEST);ap.add_argument('--port',default=PORT);ap.add_argument('--seconds',type=int,choices=range(15,21));mode=ap.add_mutually_exclusive_group();mode.add_argument('--button-check',action='store_true');mode.add_argument('--orientation-check',action='store_true',help='Fixed44s labeled raw IMU poses, Dead-man always released; no reset or firmware changes');ap.add_argument('--session',type=Path,default=SESSION);a=ap.parse_args()
 if a.orientation_check and a.seconds is not None:ap.error('Orientation uses fixed44s; omit --seconds')
 seconds=44 if a.orientation_check else (a.seconds or 20)
 p=profile(a.manifest);assert a.port==p['port'],'Use the exact historically verified Hand by-path port'
 if a.verify_local:print(json.dumps(p,indent=2));return
 session=a.session.resolve();assert session==SESSION or SESSION in session.parents,'Keep evidence under current comm_recovery_retest session'
 session.mkdir(parents=True,exist_ok=True);out=Path(tempfile.mkdtemp(prefix=('hand_orientation_' if a.orientation_check else 'hand_console_')+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d_%H%M%S_'),dir=session))
 identity=dict(p,started_utc=utc(),mode='operator receive-only console capture',seconds=seconds,button_check=a.button_check,orientation_check=a.orientation_check)
 try:
  identity['resolved_port']=str(Path(a.port).resolve(strict=True));busy=existing_reader(a.port)
  if busy:raise RuntimeError(f'Port already held by PID{busy}; leave that console unchanged, do not kill/reopen it')
  (out/'identity.json').write_text(json.dumps(identity,indent=2)+'\n');result=record(a.port,out,seconds,a.button_check,a.orientation_check)
 except Exception as ex:
  (out/'preflight_failure.json').write_text(json.dumps(dict(error=str(ex),identity=identity),indent=2)+'\n');print('STOP:',ex,'Evidence:',out);raise SystemExit(2)
 finally:
  (out/'manifest.json').write_text(json.dumps(dict(files={p.name:dict(bytes=p.stat().st_size,sha256=sha(p)) for p in out.iterdir() if p.is_file()},candidate_manifest_sha256=p['manifest_sha256'],reset_requested=False),indent=2)+'\n')
 if result['error'] or not result['rows']:raise SystemExit(2)
if __name__=='__main__':main()
