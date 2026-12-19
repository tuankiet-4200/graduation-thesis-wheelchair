"""Ordinary bounded10s debug observation; never control admission.
Preserves raw RX even without LF. Reuses existing Hand parser and SWD snapshots.
Extra observation reads only RAM fields located offline in deployed ELF.
"""
from pathlib import Path
import importlib.util,json,os,fcntl,select,termios,time,subprocess
R=Path('/home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01')
OLD=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/assembled_hand_input_20261220_01/probe.py'
spec=importlib.util.spec_from_file_location('retained_input_observer',OLD);base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
o=base.o;h=base.hand
LAYOUT=R/'docs/testing/evidence/M10_SYSTEM/assembled_hand_debug_review_20261220_01/ram_layout.json'

class RuntimeIO(o.IO):
 def snapshot_reader(self,session,segment):
  import b2_hardware as hw
  read=super().snapshot_reader(session,segment);layout=o.load(LAYOUT);index=0
  def sample():
   nonlocal index
   row=read();address=layout['read_address'];size=layout['read_bytes'];index+=1
   args=[str(hw.programmer_cli()),'-c','port=SWD','sn=37FF71064E57343643E71443','mode=HOTPLUG','freq=4000','-r32',hex(address),str(size)]
   log=session.p/f'ram_{index}.txt';start=time.monotonic()
   try:q=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=5)
   except subprocess.TimeoutExpired as exc:log.write_bytes(exc.output or b'');raise
   log.write_bytes(q.stdout);o.append(session.p/'ram_cli.jsonl',dict(argv=args,exit=q.returncode,utc=o.UTC(),sha256=o.sha(log)))
   o.need(q.returncode==0,'RAM read failed; preserve, no reconnect')
   raw=b''.join(v.to_bytes(4,'little') for v in hw.decode(q.stdout.decode(errors='replace'),address,size//4));values={}
   for name,f in layout['fields'].items():
    data=raw[f['address']-address:f['address']-address+f['bytes']];values[name]=data.hex() if name=='tx_frame' else int.from_bytes(data,'little')
   o.append(session.p/'runtime_ram.jsonl',dict(utc=o.UTC(),read_elapsed_s=time.monotonic()-start,values=values,consistency='live RAM; separate from frozen snapshot'))
   return row
  return sample

def receive(p,port):
 fd=None;rows=[];imu=[];buf=b'';boots=[];bins={};trims=0;nbytes=0;start=time.monotonic()
 try:
  fd=os.open(port,os.O_RDONLY|os.O_NOCTTY|os.O_NONBLOCK|os.O_CLOEXEC);fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);fcntl.ioctl(fd,termios.TIOCEXCL)
  before=h.modem_state(fd);a=termios.tcgetattr(fd);a[0]=0;a[1]=0;a[3]=0
  a[2]&=~(termios.PARENB|termios.CSTOPB|termios.CSIZE|termios.CRTSCTS|termios.HUPCL);a[2]|=termios.CS8|termios.CREAD|termios.CLOCAL
  a[4]=a[5]=termios.B115200;a[6][termios.VMIN]=a[6][termios.VTIME]=0;termios.tcsetattr(fd,termios.TCSANOW,a)
  o.save(p/'serial_settings.json',dict(kernel=termios.tcgetattr(fd)[:6],modem_before=before,modem_after=h.modem_state(fd),opens=1,modem_writes=0,flushes=0,TX=0))
  print('WAIT 10s — chi quan sat, khong gate serial. Tha deadman/Neutral, VM roi.',flush=True);start=time.monotonic()
  while time.monotonic()-start<10:
   ready,_,_=select.select([fd],[],[],.02)
   if not ready:continue
   raw=os.read(fd,4096);o.need(raw,'Serial EOF; preserve, no reopen');at=time.monotonic()-start
   with (p/'hand.bin').open('ab') as f:f.write(raw)
   o.append(p/'rx.jsonl',dict(utc=o.UTC(),elapsed_s=at,hex=raw.hex()));nbytes+=len(raw);o.need(nbytes<=1000000,'Raw evidence cap1MB exceeded')
   bucket=bins.setdefault(str(int(at)),dict(bytes=0,nontext=0,LF=0));bucket['bytes']+=len(raw);bucket['nontext']+=base.rx.bad_bytes(raw);bucket['LF']+=raw.count(b'\n');buf+=raw
   while b'\n' in buf:
    line,buf=buf.split(b'\n',1);text=h.ANSI.sub('',line.decode(errors='replace'))
    if h.BOOT.search(text):boots.append(dict(elapsed_s=at,line=text))
    v=h.parse(text)
    if v:rows.append(dict(v,elapsed_s=at));o.append(p/'hand_state.jsonl',rows[-1])
    v=h.parse_imu(text)
    if v:imu.append(dict(v,elapsed_s=at));o.append(p/'imu.jsonl',imu[-1])
   if len(buf)>4096:trims+=len(buf)-1024;buf=buf[-1024:] # Parser only; all original bytes stay in hand.bin/rx.jsonl.
 finally:
  if fd is not None:os.close(fd)
 elapsed=time.monotonic()-start;(p/'parser_tail.bin').write_bytes(buf)
 return dict(seconds=elapsed,bytes=nbytes,nontext_bytes=sum(v['nontext'] for v in bins.values()),boot_text=boots,rows=rows,imu=imu,per_second=bins,parser_trimmed_bytes=trims,raw_discarded_bytes=0,interpretation='Observation only; incomplete startup/tail lines and corrupt RX do not abort or authorize anything')

def main(p):
 code=base.main(p,io=RuntimeIO(),receiver=receive)
 result=o.load(p/'result.json');ram=o.rows(p/'runtime_ram.jsonl');raw=o.load(p/'hand_observation.json') if (p/'hand_observation.json').exists() else None
 if raw:
  late=[v for t,v in raw['per_second'].items() if int(t)>=2]
  late_bytes=sum(v['bytes'] for v in late);late_bad=sum(v['nontext'] for v in late)
  stream='NON_TEXT_CONTINUES_AFTER_INITIAL_DRAIN' if late_bad else 'LATE_RX_HAS_NO_NONTEXT' if late_bytes else 'NO_LATE_RX; INITIAL_DATA_MAY_BE_BACKLOG'
  result['debug_RX']=dict(stream_observation=stream,late_bytes=late_bytes,late_nontext=late_bad,per_second=raw['per_second'],parser_trimmed_bytes=raw['parser_trimmed_bytes'],raw_discarded_bytes=0,boot_continuity='NOT_ESTABLISHED' if raw['boot_text'] else 'No boot text observed; physical reset not measured',not_control_admission=True)
  print(stream,flush=True)
  print('RX theo giay: '+str(raw['per_second']),flush=True)
 if len(ram)>=2:
  first,last=ram[0]['values'],ram[-1]['values'];delta=(last['status_at']-first['status_at'])&0xffffffff
  result['STM32_TX']=dict(first=first,last=last,status_at_delta_ms=delta,meaning='STATUS scheduling progresses' if delta and delta<0x80000000 else 'No STATUS scheduling progress between these samples; inspect tx_busy/HAL state/count',limit='HAL/RAM observations do not prove physical PA2 signal or Bridge reception')
  print('STM32 TX: status_at delta='+str(delta)+' busy='+str(last['tx_busy'])+' HALstate='+str(last['uart_state'])+' remaining='+str(last['uart_tx_remaining'])+' lastPacket type/source='+str(last['last_packet_type'])+'/'+str(last['last_packet_source']),flush=True)
 o.save(p/'result.json',result);o.save(p/'inventory.json',{str(f.relative_to(p)):o.sha(f) for f in p.rglob('*') if f.is_file() and f.name!='inventory.json'})
 return code

if __name__=='__main__':raise SystemExit(main(Path(__file__).resolve().parent))
