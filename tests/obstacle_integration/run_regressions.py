"""Fresh native host compilation in isolated temporary test dirs; no target build."""
from pathlib import Path
import argparse,datetime,hashlib,json,os,shutil,subprocess,tempfile
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--only',nargs='+');a=p.parse_args()
out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
results=[]
commands=[('obstacle',['make','-j1','-C','tests/obstacle_integration','test','sanitize','platform','platform_sanitize']),
          ('monitor',['make','-j1','-C','tests/obstacle_monitor','test','sanitize']),
          ('measurement',['make','-j1','-C','tests/sensor_measurement','test','sanitize']),
          ('icr',['make','-j1','-C','tests/icr_lite','test','sanitize','backend','backend_sanitize','hand_v2','hand_v2_sanitize','hand_v2_faults','hand_v2_faults_sanitize','hand_v2_platform','hand_v2_platform_sanitize']),
          ('parser',['make','-j1','-C','tests/protocol','test','sanitize']),
          ('sdk_preparation',['python3','-B','tests/obstacle_integration/test_preparation.py'])]
with tempfile.TemporaryDirectory(prefix='m10_3_host_') as t:
    work=Path(t);(work/'firmware').symlink_to(ROOT/'firmware',target_is_directory=True)
    (work/'tools').symlink_to(ROOT/'tools',target_is_directory=True)
    for name in ['obstacle_integration','obstacle_monitor','sensor_measurement','icr_lite','icr_motion','dual_motor_encoder','protocol']:
        shutil.copytree(ROOT/'tests'/name,work/'tests'/name,ignore=shutil.ignore_patterns('build','__pycache__'))
    for name,command in commands:
        if a.only and name not in a.only:continue
        started=datetime.datetime.now(datetime.timezone.utc).isoformat()
        log=out/(name+'.log')
        with log.open('w') as f:
            proc=subprocess.run(command,cwd=work,stdout=f,stderr=subprocess.STDOUT,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
        item={'name':name,'argv':command,'exit':proc.returncode,'utc':started,'log':log.name,'sha256':hashlib.sha256(log.read_bytes()).hexdigest(),'provenance':'fresh native host compilation/execution; SDK check syntax-only, not target executable'}
        results.append(item);(out/'results.json').write_text(json.dumps(results,indent=2)+'\n')
        print(name,proc.returncode,flush=True)
        if proc.returncode:raise SystemExit(proc.returncode)
