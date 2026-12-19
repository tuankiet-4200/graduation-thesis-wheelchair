"""One operator-only30s RX observation. No control admission/write/reset/reopen API.
prepare/check are file-only; run requires physical VM-OFF attestation. Corrupt RX is
recorded as evidence, never converted into readiness or permission for F-01.
"""
from pathlib import Path
import argparse,json,os,re,signal,subprocess,sys,termios,time
import m10_rf5_operator as o
import m10_rf5_serial_rx as rx
import m10_rf5_console_init as console_init
import m10_independent_operator as identities
R=o.ROOT
PYTHON='/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python'
SECONDS=30
class Hardware(rx.Hardware):
 def open(self,role):return console_init.open_console(role)
 def settings(self,port):
  # Read the SAME open descriptor; never open a stty/second reader or set baud.
  a=termios.tcgetattr(port.fileno())
  try:rx.serial_settings(port);validation_error=None
  except RuntimeError as exc:validation_error=str(exc)
  return dict(pyserial=port.get_settings(),kernel_raw_flags=a[:6],B115200=termios.B115200,
              DTR_requested=port.dtr,RTS_requested=port.rts,exclusive=port.exclusive,
              validation_error=validation_error,connection_setup=port.m10_connection_setup)
 def ownership(self,device):
  q=subprocess.run(['fuser','-v',device],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=1)
  pids=[int(x) for x in re.findall(r'\b\d+\b',q.stdout)]
  return dict(device=device,own_PID=os.getpid(),actual_exit=q.returncode,pids=pids,
              other_pids=[p for p in pids if p!=os.getpid()],stdout=q.stdout,stderr=q.stderr,
              limit='Snapshot only; advisory flock is not physical or continuous ownership proof')
def check(p):
 pin=o.load(p/'pins.json')
 o.need(pin['kind']=='RX_ONLY_OBSERVATION_ONCE' and pin['seconds']==30,'Wrong observation scope')
 for name,h in pin['files'].items():o.need(o.sha(R/name)==h,'Pinned dependency changed: '+name)
 o.need(identities.references()==pin['readback_refs'],'Retained image identity changed')
 for name,h in pin['scripts'].items():o.need(o.sha(p/name)==h,'Observation script changed')
 return pin

def observe(p,hw,attest):
 check(p)
 o.need(not any((p/n).exists() for n in ['run.once','result.json','ABORT.json']),'Observation consumed; no second opening/retry')
 attest()  # No port/profile/ownership access before explicit physical attestation.
 o.once(p/'run.once');ports={};chunks=[];failure=None;actual_exit=1;opened_at=None;capture_end=None
 start=hw.now();deadline=start+35  # Same bounded worker budget as existing RX diagnostic.
 def alarm(sig,frame):raise TimeoutError('Fixed35s observation worker budget')
 old_handler=signal.signal(signal.SIGALRM,alarm);signal.alarm(35)
 try:
  usb={role:hw.preflight(role) for role in o.PORTS}
  o.need(usb['hand']['resolved']!=usb['bridge']['resolved'],'USB roles overlap')
  o.save(p/'usb.json',usb)
  for role in o.PORTS:ports[role]=hw.open(role)
  opened_at=hw.now();end=opened_at+SECONDS;next_settings=opened_at
  print('WAIT — đang nhận RX30s. Giữ deadman thả/Neutral; không gõ, không mở console khác.',flush=True)
  def settings():
   for role,port in ports.items():
    o.append(p/'settings.jsonl',dict(utc=o.UTC(),monotonic_s=hw.now(),role=role,settings=hw.settings(port)))
    o.append(p/'ownership.jsonl',dict(utc=o.UTC(),monotonic_s=hw.now(),role=role,ownership=hw.ownership(usb[role]['resolved'])))
  while hw.now()<end:
   o.need(hw.now()<deadline,'Fixed35s observation worker budget')
   for role,port in ports.items():
    raw=port.read(4096)
    if raw:
     with (p/(role+'.bin')).open('ab') as out:out.write(raw)
     rec=dict(utc=o.UTC(),monotonic_s=hw.now(),role=role,hex=raw.hex());chunks.append(rec);o.append(p/'rx.jsonl',rec)
     o.need((p/(role+'.bin')).stat().st_size<=1000000,'RX evidence cap exceeded; no retry')
   if hw.now()>=next_settings:settings();next_settings+=5
   hw.sleep(.02)
  capture_end=hw.now();settings();actual_exit=0
 except BaseException as exc:
  if capture_end is None:capture_end=hw.now()
  failure=type(exc).__name__+': '+str(exc);actual_exit=130 if isinstance(exc,KeyboardInterrupt) else 1
  o.latch(p,'RX-only',failure)
 finally:
  close_errors=[]
  for role,port in ports.items():
   try:port.close()
   except BaseException as exc:close_errors.append(dict(role=role,error=str(exc)))
  if close_errors:
   failure=failure or 'Port close error';actual_exit=1;o.latch(p,'RX-only',failure)
  signal.alarm(0);signal.signal(signal.SIGALRM,old_handler)
  summary={}
  for role in o.PORTS:
   data=b''.join(bytes.fromhex(r['hex']) for r in chunks if r['role']==role)
   summary[role]=dict(bytes=len(data),nontext_bytes=rx.bad_bytes(data),CONTROL_INPUT_occurrences=data.count(b'CONTROL_INPUT'))
  result=dict(utc=o.UTC(),classification='OBSERVATION_COMPLETE_ONLY' if actual_exit==0 else 'INCOMPLETE/INTERRUPTED',
      actual_exit=actual_exit,error=failure,closed=not close_errors,close_errors=close_errors,
      requested_RX_seconds=30,receive_window_s=None if opened_at is None else capture_end-opened_at,
      total_elapsed_s=hw.now()-start,receive_ended_monotonic_s=capture_end,tx_bytes=0,
      opens={role:1 for role in ports},roles=summary,readiness_granted=False,F01_started=False,
      files={f.name:o.sha(f) for f in p.iterdir() if f.is_file() and f.name!='result.json'})
  o.save(p/'result.json',result)
 closed_note=('đã đóng '+str(len(ports))+' cổng' if not close_errors else 'đóng cổng chưa xác nhận; xem close_errors')
 print(('ĐÃ THU XONG' if actual_exit==0 else 'DỪNG — '+str(failure))+': '+closed_note+'; hostTX=0. Evidence: '+str(p),flush=True)
 print('Không chạy lại, không F-01 tiếp. Gửi evidence review, rồi ưu tiên lắp ráp/nguồn.',flush=True)
 return actual_exit

def attest_vm():
 print('VM phải NGẮT VẬT LÝ. Hand thả/Neutral; console khác đã đóng. Gõ VM OFF để bắt đầu một lượt RX30s:',flush=True)
 start=time.monotonic();io=o.IO()
 # Reject input/EOF rather than treating it as implicit approval; no IO yet.
 while time.monotonic()-start<120:
  value=io.input_line()
  if value=='VM OFF':return
  if value is not None:print('Chưa bắt đầu — chỉ nhập VM OFF; hạn ban đầu không gia hạn.',flush=True)
  time.sleep(.05)
 raise o.CampaignAbort('Initial VM attestation120s expired; no port opened')

def prepare(p):
 import serial,serial.serialposix
 refs=identities.references();p.mkdir(parents=True,exist_ok=False)
 dependencies=[Path(__file__),Path(o.__file__),Path(rx.__file__),Path(console_init.__file__),Path(identities.__file__),R/'tools/m10_rf5_deploy.py']
 # External installed libraries use absolute paths, Path joining preserves them.
 dependencies += [Path(serial.__file__),Path(serial.serialposix.__file__)]
 pin=dict(kind='RX_ONLY_OBSERVATION_ONCE',seconds=30,files={str(f.relative_to(R)) if f.is_relative_to(R) else str(f):o.sha(f) for f in dependencies},readback_refs=refs,scripts={})
 import shlex
 for name,action in [('run.sh','run'),('check.sh','check')]:
  (p/name).write_text('#!/usr/bin/env bash\nset -euo pipefail\ncd '+shlex.quote(str(R))+'\nexec '+shlex.join([PYTHON,'-B','-u',str(Path(__file__).resolve()),'--session',str(p),action])+'\n')
 pin['scripts']={f.name:o.sha(f) for f in p.glob('*.sh')};o.save(p/'pins.json',pin);check(p)
 print('PREPARED RX-only once, no hardware IO: '+str(p))
def main():
 a=argparse.ArgumentParser();a.add_argument('--session',type=Path,required=True);a.add_argument('action',choices=['prepare','check','run']);v=a.parse_args();p=v.session.resolve()
 if v.action=='prepare':prepare(p)
 elif v.action=='check':check(p);print('OFFLINE PIN/IMAGE PASS; no port access')
 else:raise SystemExit(observe(p,Hardware(),attest_vm))
if __name__=='__main__':main()
