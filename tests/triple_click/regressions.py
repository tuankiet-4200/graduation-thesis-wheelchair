"""Fresh compatibility executions in a new directory; native host only."""
import argparse,json,os,subprocess,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--out',required=True,type=Path);a=p.parse_args();O=a.out.resolve();O.mkdir(parents=True,exist_ok=False)
results=[]
env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1','PYTHONDONTWRITEBYTECODE':'1','PYTHONPATH':str(R/'tools/voice')+os.pathsep+str(R/'tools/voice/tests')}
def run(name,args):
    log=O/(name+'.log')
    with log.open('w') as f:r=subprocess.run(args,cwd=R,env=env,stdout=f,stderr=subprocess.STDOUT)
    results.append(dict(name=name,argv=args,exit=r.returncode,sha256=hashlib.sha256(log.read_bytes()).hexdigest()))
    (O/'results.json').write_text(json.dumps(results,indent=2)+'\n');print(name,r.returncode,flush=True)
    if r.returncode:raise SystemExit(r.returncode)
# Original byte-level RF4 lease regression, generated output confined to this new namespace.
run('RF4_lease',['make','-j1','-C','tests/icr_lite','-f','Makefile.two_stage','O='+str(O),'lease_tests'])
names=['session_0','session_1','session_san_0','session_san_1']
run('compile_voice',['make','-j1','-C','tests/triple_click','O='+str(O),*[str(O/n) for n in names]])
for name in names:
    for case in 'arm run results wrap loss uart replay future'.split():run(name+'_'+case,[str(O/name),case])
run('pc_coordination',['python3','-B','tests/m10_system/test_pc_coordination.py'])
run('M10_1_tools',['python3','-B','-m','unittest','discover','-s','tests/voice_campaign','-v'])
