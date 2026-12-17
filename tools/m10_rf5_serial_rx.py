"""Bounded RX-only console qualification. No serial write/mode/UDP/reset API.
Two separately invoked30s windows maximum; only an INCOMPLETE first window may
be reopened. Official campaigns retain their independent no-retry rule.
"""
from pathlib import Path
import argparse,importlib.util,json,os,re,shlex,signal,sys,termios,time
import m10_rf5_deploy as d
R=d.R;SECONDS=30;MAX_BYTES=1000000
HAND=re.compile(r'\bCONTROL_INPUT\b.*\bstate=NEUTRAL\b.*\breason=OK\b.*\bcal=1\b.*\bneed_neutral=0\b')
BRIDGE=re.compile(r'^[IWE] \(\d+\) (?:wifi|voice|b_lite_bridge|bridge_trace):.*\S')
FAULT=re.compile(r'Guru Meditation|abort\(\)|FIRST_FAULT reason|UART_RECOVERY|Rebooting')
class ReadinessMissing(RuntimeError):pass
def clean(raw):return re.sub(r'\x1b\[[0-9;]*[A-Za-z]','',raw.decode('ascii',errors='replace')).strip()
def bad_bytes(raw):return sum(x not in (9,10,13,27) and not 32<=x<=126 for x in raw)
def serial_settings(port):
 cfg=port.get_settings();a=termios.tcgetattr(port.fileno());c=a[2];i=a[0]
 kernel=dict(ispeed=a[4],ospeed=a[5],B115200=termios.B115200,CS8=(c&termios.CSIZE)==termios.CS8,PARENB=bool(c&termios.PARENB),CSTOPB=bool(c&termios.CSTOPB),CRTSCTS=bool(c&getattr(termios,'CRTSCTS',0)),IXON=bool(i&termios.IXON),IXOFF=bool(i&termios.IXOFF),ISTRIP=bool(i&termios.ISTRIP),ICANON=bool(a[3]&termios.ICANON),raw_flags=a[:6])
 d.need(cfg['baudrate']==115200 and cfg['bytesize']==8 and cfg['parity']=='N' and cfg['stopbits']==1 and not any(cfg[x] for x in ['xonxoff','rtscts','dsrdtr']),'Unexpected pyserial settings')
 d.need(a[4]==a[5]==termios.B115200 and kernel['CS8'] and not any(kernel[k] for k in ['PARENB','CSTOPB','CRTSCTS','IXON','IXOFF','ISTRIP','ICANON']),'Kernel serial framing/speed mismatch')
 return dict(pyserial=cfg,kernel=kernel,DTR_requested=port.dtr,RTS_requested=port.rts,exclusive=port.exclusive)
def open_serial(role):
 import serial
 port=serial.Serial(port=None,baudrate=115200,bytesize=serial.EIGHTBITS,parity=serial.PARITY_NONE,stopbits=serial.STOPBITS_ONE,timeout=0,xonxoff=False,rtscts=False,dsrdtr=False,exclusive=True)
 port.dtr=False;port.rts=False;port.port=d.PORT[role]
 try:port.open();serial_settings(port);return port
 except BaseException:port.close();raise
def assess(chunks,now):
 results={};fatal=False
 for role in ['hand','bridge']:
  rs=[r for r in chunks if r['role']==role];buf=b'';lines=[]
  for r in rs:
   buf+=bytes.fromhex(r['hex'])
   while b'\n' in buf:
    line,buf=buf.split(b'\n',1);lines.append((r['monotonic_s'],clean(line)))
  recent=[r for r in rs if now-r['monotonic_s']<=5];bad=sum(bad_bytes(bytes.fromhex(r['hex'])) for r in recent)
  fault=any(FAULT.search(line) for _,line in lines);fatal|=fault
  good=[(t,l) for t,l in lines if (HAND.search(l) if role=='hand' else BRIDGE.search(l) and 'MODE_RESULT' not in l)]
  fresh=[(t,l) for t,l in good if now-t<=5]
  ready=(len(fresh)>=3 and fresh[-1][0]-fresh[0][0]>=1) if role=='hand' else bool(good)
  results[role]=dict(bytes=sum(len(bytes.fromhex(r['hex'])) for r in rs),recent_bad_bytes=bad,valid_lines=len(good),fresh_valid_lines=len(fresh),last_valid_monotonic=good[-1][0] if good else None,ready=bool(ready and not bad and not fault),fatal_pattern=fault)
 return dict(PASS=all(v['ready'] for v in results.values()),fatal=fatal,roles=results)
class Hardware:
 def now(self):return time.monotonic()
 def sleep(self,n):time.sleep(n)
 def preflight(self,role):
  v=d.Hardware().preflight(role);node=Path('/sys/class/tty')/Path(v['resolved']).name/'device';v['tty_sysfs']=str(node.resolve());v['USB_metadata']=[]
  for p in [node.resolve(),*node.resolve().parents]:
   if (p/'driver').exists():v.setdefault('driver',str((p/'driver').resolve()))
   if (p/'idVendor').exists():
    entry={'path':str(p)}
    for n in ['idVendor','idProduct','manufacturer','product']:
     if (p/n).exists():entry[n]=(p/n).read_text(errors='backslashreplace').strip()
    if (p/'serial').exists():entry['serial_raw_hex']=(p/'serial').read_bytes().hex()
    v['USB_metadata'].append(entry)
  return v
 def open(self,role):return open_serial(role)
 def settings(self,port):return serial_settings(port)
def checks(p):
 pin=d.load(p/'pins.json')
 for name,h in pin['files'].items():d.need(d.sha(name)==h,'Diagnostic source/tool pin changed: '+name)
 for name,h in pin['scripts'].items():d.need(d.sha(p/name)==h,'Diagnostic wrapper changed')
 return pin
def valid_ready(p,expected_pin):
 d.need(d.sha(p/'pins.json')==expected_pin,'Wrong diagnostic configuration')
 checks(p)
 if not (p/'ready.json').exists():raise ReadinessMissing('Complete the receive-only serial diagnostic before C0/B')
 ready=d.load(p/'ready.json');result=Path(ready['result']);d.need(result.resolve().is_relative_to(p.resolve()) and d.sha(result)==ready['sha256'],'Diagnostic result identity changed')
 v=d.load(result);d.need(v['status']=='PASS' and v['closed'] and v['tx_bytes']==0,'Serial diagnostic not closed RX-only PASS')
 for name,h in v['files'].items():d.need(d.sha(result.parent/name)==h,'Diagnostic raw evidence changed')
 if v['boot_id']!=Path('/proc/sys/kernel/random/boot_id').read_text().strip() or not 0<=time.monotonic()-v['ended_monotonic_s']<=180:raise ReadinessMissing('Serial diagnostic readiness is stale; stop for review, no automatic rerun')
 return v
def run(p,index,hw,prompt=input):
 pin=checks(p);d.need(not (p/'STOP.json').exists() and not (p/'ready.json').exists(),'Diagnostic already stopped/passed; no more opening')
 d.need(not (p/f'attempt_{index}.once').exists(),'Diagnostic attempt consumed')
 if index==2:d.need(d.load(p/'attempt_1/result.json')['status']=='INCOMPLETE','Only one controlled reopen after INCOMPLETE is allowed')
 d.need(prompt('VM disconnected, dead-man released/Neutral, monitors closed. Type RX ONLY VM OFF: ')=='RX ONLY VM OFF','Physical attestation missing')
 out=p/f'attempt_{index}';d.once(p/f'attempt_{index}.once',dict(utc=d.UTC()));ports={};chunks=[];start=hw.now();state=dict(started_utc=d.UTC(),status='IN PROGRESS',closed=False,tx_bytes=0,seconds=SECONDS,boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip());code=1
 def deadline(sig,frame):raise TimeoutError('Fixed35s diagnostic worker deadline')
 signal.signal(signal.SIGALRM,deadline);signal.alarm(35)
 try:
  usb={role:hw.preflight(role) for role in ['hand','bridge']};d.need(usb['hand']['resolved']!=usb['bridge']['resolved'],'Serial roles overlap');state['USB']=usb
  for role in ['hand','bridge']:
   ports[role]=hw.open(role);state.setdefault('settings',{})[role]=hw.settings(ports[role]);print(role,json.dumps(state['settings'][role]),flush=True)
  started=hw.now();shown=set()
  while hw.now()-started<SECONDS:
   for role,port in ports.items():
    raw=port.read(4096)
    if raw:
     with (out/(role+'.bin')).open('ab') as file:file.write(raw)
     rec=dict(utc=d.UTC(),monotonic_s=hw.now(),role=role,hex=raw.hex());chunks.append(rec);d.append(out/'rx.jsonl',rec)
     d.need((out/(role+'.bin')).stat().st_size<=MAX_BYTES,'RX evidence cap exceeded')
     if role not in shown:print(f'[{role}] first RX: '+raw[:80].hex(),flush=True);shown.add(role)
   hw.sleep(.02)
  result=assess(chunks,hw.now());state['assessment']=result
  d.need(not result['fatal'],'Fault/panic/recovery log observed; stop, not a framing retry')
  state['status']='PASS' if result['PASS'] else 'INCOMPLETE';code=0 if result['PASS'] else 2
 except BaseException as exc:
  state.update(status='INTERRUPTED' if isinstance(exc,KeyboardInterrupt) else 'FAIL',error=type(exc).__name__+': '+str(exc));code=130 if isinstance(exc,KeyboardInterrupt) else 1
  d.save(p/'STOP.json',dict(utc=d.UTC(),reason=state['error']));print(state['error'],flush=True)
 finally:
  for role,port in ports.items():
   try:port.close()
   except BaseException as exc:state.update(status='FAIL',close_error=str(exc));code=1;d.save(p/'STOP.json',dict(utc=d.UTC(),reason='Port close failed'))
  signal.alarm(0);state.update(closed=not state.get('close_error'),actual_exit=code,ended_utc=d.UTC(),ended_monotonic_s=hw.now(),elapsed_s=hw.now()-start,files={f.name:d.sha(f) for f in out.iterdir() if f.is_file()});d.save(out/'result.json',state)
 if code==0:d.save(p/'ready.json',dict(result=str(out/'result.json'),sha256=d.sha(out/'result.json')))
 print(state['status']+': both ports closed; TX=0. '+('Proceed promptly to P0/C0/B.' if code==0 else 'Do not start official verification. Only INCOMPLETE attempt1 permits the separate manual attempt2 command.'),flush=True);return code
def prepare(p,mock_only=False):
 import serial,serial.serialposix
 p.mkdir(parents=True,exist_ok=False)
 for i in [1,2]:(p/f'attempt_{i}').mkdir()
 files={str(Path(f).resolve()):d.sha(f) for f in [__file__,d.__file__,serial.__file__,serial.serialposix.__file__]}
 pin=dict(mock_only=mock_only,files=files,scripts={},mock_backend_sha256=d.sha(R/'tests/m10_rf5/serial_rx_mock.py') if mock_only else None)
 for name,action in [('terminal_d0_plan.sh','plan'),('terminal_d1_rx.sh','1'),('terminal_d2_reopen.sh','2')]:
  argv=[d.PYTHON,'-B','-u',str(Path(__file__).resolve()),'--session',str(p),action]
  (p/name).write_text('#!/usr/bin/env bash\nset -euo pipefail\ncd '+shlex.quote(str(R))+'\nexec '+shlex.join(argv)+'\n')
 pin['scripts']={f.name:d.sha(f) for f in p.glob('*.sh')};d.save(p/'pins.json',pin);print('OFFLINE RX DIAGNOSTIC PREPARED:',p)
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--session',type=Path,required=True);parser.add_argument('action',choices=['prepare','plan','1','2']);args=parser.parse_args();p=args.session.resolve()
 if args.action=='prepare':prepare(p);return
 pin=checks(p)
 if args.action=='plan':print('RX ONLY:115200/8N1/no flow; two manual30s windows maximum; no TX/reset/UDP. Hand calibrated Neutral +readable Bridge required.');return
 mock=os.getenv('M10_SERIAL_RX_MOCK')
 if mock:
  d.need(pin['mock_only'] and d.sha(mock)==pin['mock_backend_sha256'],'Mock forbidden in actual diagnostic');spec=importlib.util.spec_from_file_location('rx_mock',mock);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);hw=module.Hardware(p)
 else:d.need(not pin['mock_only'],'Mock diagnostic cannot access hardware');hw=Hardware()
 raise SystemExit(run(p,int(args.action),hw))
if __name__=='__main__':main()
