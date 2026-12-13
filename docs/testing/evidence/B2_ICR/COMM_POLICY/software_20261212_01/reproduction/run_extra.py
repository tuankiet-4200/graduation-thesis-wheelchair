"""Focused host regressions only; raw commands/results retained."""
from pathlib import Path
import subprocess,json,hashlib,datetime
R=Path(__file__).resolve().parents[7];O=Path(__file__).resolve().parent.parent
commands=[('core_policy',['make','-C','tests/icr','policy','policy_sanitize']),('platform_policy',['make','-C','tests/icr_motion','comm','comm_sanitize']),('motion_fault_clock',['make','-C','tests/icr_motion','fault','fault_sanitize','clock_sweep','clock_sweep_sanitize']),('hardware_tool',['python3','tests/icr_motion/test_hardware_tool.py'])]
result={'hardware_access':False,'commands':[],'status':'IN PROGRESS'}
for name,argv in commands:
 path=O/(name+'_final.txt');start=datetime.datetime.now(datetime.timezone.utc).isoformat()
 with path.open('w') as f:p=subprocess.run(argv,cwd=R,stdout=f,stderr=subprocess.STDOUT)
 result['commands'].append({'argv':argv,'exit_code':p.returncode,'started_utc':start,'log':str(path.relative_to(R)),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
 (O/'extra_tests.json').write_text(json.dumps(result,indent=2)+'\n');print(name,p.returncode,flush=True)
 if p.returncode:raise SystemExit(p.returncode)
result['status']='PASS';(O/'extra_tests.json').write_text(json.dumps(result,indent=2)+'\n')
