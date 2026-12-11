from pathlib import Path
import subprocess,sys,json,datetime,time,hashlib
root=Path('/home/kietnt/Projects/graduation-thesis-wheelchair')
e=root/'docs/testing/evidence/M9_V5_FUNCTIONAL_RETEST/session_20261211_01'
label=sys.argv[1];cmd=sys.argv[2:];p=e/(label+'.txt');assert not p.exists()
t=time.monotonic();utc=datetime.datetime.now(datetime.timezone.utc).isoformat()
r=subprocess.run(cmd,cwd=root,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);p.write_bytes(r.stdout)
(e/(label+'.command.json')).write_text(json.dumps({'command':cmd,'cwd':str(root),'started_utc':utc,'elapsed_s':time.monotonic()-t,'exit_code':r.returncode,'sha256':hashlib.sha256(r.stdout).hexdigest()},indent=2)+'\n')
print(r.stdout.decode(errors='replace'));sys.exit(r.returncode)
