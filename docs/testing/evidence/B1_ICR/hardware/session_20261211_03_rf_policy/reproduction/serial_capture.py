from pathlib import Path
import datetime,hashlib,json,serial,sys,time
E=Path(__file__).resolve().parent.parent;name=sys.argv[1];identities=json.loads((E/'board_identities.json').read_text());port=identities['esp32'][name]['port'];d=E/'raw';raw=d/(name+'_console.raw');assert not raw.exists()
s=serial.Serial(port=None,baudrate=115200,timeout=.2,exclusive=True);s.dtr=False;s.rts=False;s.port=port;s.open()
meta={'port':port,'baud':115200,'dtr':False,'rts':False,'intentional_reset':False,'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'argv':sys.argv};mp=d/(name+'_console.meta.json');mp.write_text(json.dumps(meta,indent=2)+'\n');print('CAPTURE OPEN',name,port,flush=True)
start=time.monotonic();buf=b'';lines=0
try:
 with raw.open('wb',buffering=0) as f,(d/(name+'_console.lines.jsonl')).open('w',buffering=1) as j,(d/(name+'_console.txt')).open('w',buffering=1) as t:
  while time.monotonic()-start<3600 and not (E/(name+'_console.stop')).exists():
   data=s.read(s.in_waiting or 1)
   if not data:continue
   f.write(data);buf+=data
   while b'\n' in buf:
    line,buf=buf.split(b'\n',1);text=line.decode(errors='replace');lines+=1;j.write(json.dumps({'host_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'elapsed_s':time.monotonic()-start,'text':text},ensure_ascii=False)+'\n');t.write(text+'\n')
except Exception as x:meta['error']=repr(x);raise
finally:
 s.close();meta.update(ended_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),lines=lines,trailing_hex=buf.hex(),bytes=raw.stat().st_size if raw.exists() else 0,sha256=hashlib.sha256(raw.read_bytes()).hexdigest() if raw.exists() else None);mp.write_text(json.dumps(meta,indent=2)+'\n');print('CAPTURE CLOSED',name,lines,flush=True)
