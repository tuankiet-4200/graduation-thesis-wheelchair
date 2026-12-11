from pathlib import Path
import datetime,hashlib,json,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[7]
E=Path(__file__).resolve().parent.parent
label=sys.argv[1];cmd=sys.argv[2:];log=E/'logs'/(label+'.txt');record=E/'logs'/(label+'.command.json')
assert cmd and not log.exists() and not record.exists()
start=time.monotonic();utc=datetime.datetime.now(datetime.timezone.utc).isoformat()
with log.open('wb') as f:
 try: p=subprocess.run(cmd,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,timeout=180);code=p.returncode
 except subprocess.TimeoutExpired: code=124
v={'argv':cmd,'cwd':str(ROOT),'started_utc':utc,'ended_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'elapsed_s':time.monotonic()-start,'exit_code':code,'log':str(log.relative_to(ROOT)),'sha256':hashlib.sha256(log.read_bytes()).hexdigest()}
record.write_text(json.dumps(v,indent=2)+'\n');print(label,'exit',code,'log',log,flush=True);sys.exit(code)
