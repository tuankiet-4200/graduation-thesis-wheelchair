import datetime,json,pathlib,serial,sys,time
root=pathlib.Path('/home/kietnt/Projects/graduation-thesis-wheelchair/docs/testing/evidence/M9_THREE_BOARD_HARDWARE/session_20261210_01')
name,port=sys.argv[1:3]; folder=root/'serial';folder.mkdir(exist_ok=True)
raw_path=folder/(name+'.raw'); lines_path=folder/(name+'.lines.jsonl'); text_path=folder/(name+'.txt')
assert not raw_path.exists()
s=serial.Serial(port=None,baudrate=115200,timeout=.2,exclusive=True);s.dtr=False;s.rts=False;s.port=port;s.open()
reset_requested='--reset' in sys.argv[3:]
if reset_requested:
 s.reset_input_buffer(); s.rts=True; time.sleep(.1); s.rts=False
meta={'port':port,'baud':115200,'dtr':False,'rts':False,'intentional_reset':reset_requested,'started_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'argv':sys.argv}
(folder/(name+'.meta.json')).write_text(json.dumps(meta,indent=2)+'\n'); print('CAPTURE OPEN',name,port,flush=True)
buffer=b''; start=time.monotonic();n=0
try:
 with raw_path.open('wb',buffering=0) as raw,lines_path.open('w',buffering=1) as lines,text_path.open('w',buffering=1) as text:
  while time.monotonic()-start<3600 and not (folder/(name+'.stop')).exists():
   data=s.read(s.in_waiting or 1)
   if not data:continue
   raw.write(data);buffer+=data
   while b'\n' in buffer:
    line,buffer=buffer.split(b'\n',1); string=line.decode('utf-8',errors='replace');n+=1
    now=datetime.datetime.now(datetime.timezone.utc).isoformat()
    lines.write(json.dumps({'host_read_utc':now,'host_elapsed_s':time.monotonic()-start,'line':string},ensure_ascii=False)+'\n')
    text.write(string+'\n')
except Exception as e:
 meta['error']=repr(e);raise
finally:
 s.close();meta.update({'ended_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'lines':n,'remaining_hex':buffer.hex()})
 (folder/(name+'.meta.json')).write_text(json.dumps(meta,indent=2)+'\n');print('CAPTURE CLOSED',name,n,flush=True)
