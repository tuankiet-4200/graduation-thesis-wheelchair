from pathlib import Path
import serial,time,datetime,json,re,termios
r=Path('/home/kietnt/Projects/graduation-thesis-wheelchair/docs/testing/evidence/M9_UART_DIAGNOSTIC/session_20261211_01');import sys
board,port=sys.argv[1:3];out=r/'serial';s=serial.Serial(port=None,baudrate=115200,timeout=.05,exclusive=True);s.dtr=False;s.rts=False;s.port=port;s.open()
summary=[]
try:
 for baud in [115200,57600,74880,38400,230400,9600]:
  s.baudrate=baud;time.sleep(.15);s.reset_input_buffer();start=time.monotonic();utc=datetime.datetime.now(datetime.timezone.utc).isoformat();b=bytearray();chunks=[]
  while time.monotonic()-start<2.5:
   data=s.read(min(s.in_waiting or 1,8192))
   if data:b.extend(data);chunks.append({'host_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'bytes':len(data),'offset':len(b)-len(data)})
  name=f'{board}_{baud}';assert not (out/(name+'.raw')).exists();(out/(name+'.raw')).write_bytes(b)
  txt=bytes(b).decode('utf8',errors='replace');(out/(name+'.txt')).write_text(txt)
  recognizable=[l for l in txt.splitlines() if re.search(r'(hand_m9:|hand_m42b:|bridge_m41:|CONTROL_INPUT|ELF file SHA|rf_m42b:)',l)]
  d={'board_label_from_prior_mapping':board,'port':port,'baud':baud,'started_utc':utc,'duration_s':time.monotonic()-start,'bytes':len(b),'LF':b.count(10),'printable_fraction':sum(32<=x<127 or x in [9,10,13] for x in b)/max(len(b),1),'recognizable':recognizable[:12],'settings':s.get_settings(),'termios':termios.tcgetattr(s.fileno()),'DTR':s.dtr,'RTS':s.rts,'sent_bytes':0,'intentional_reset':False,'chunks':chunks}
  (out/(name+'.json')).write_text(json.dumps(d,indent=2,default=lambda x:x.hex() if isinstance(x,bytes) else str(x))+'\n');summary.append({k:v for k,v in d.items() if k not in ['chunks','termios']});print(board,baud,'bytes',len(b),'LF',b.count(10),'recognizable',len(recognizable),flush=True)
  # Stop when existing application logs are actually readable; no blind baud hunting after success.
  if len(recognizable)>=2:break
finally:
 s.baudrate=115200;s.close();(out/(board+'_probe_summary.json')).write_text(json.dumps({'trials':summary,'host_baud_restored':115200,'closed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()},indent=2)+'\n')
