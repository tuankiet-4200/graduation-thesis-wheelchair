from pathlib import Path
import json,subprocess,concurrent.futures,sys,hashlib,re
W=Path(Path('/tmp/m73d_work_path').read_text());L=W/'logs';L.mkdir(exist_ok=True)
names=sys.argv[1:] or ['differential_drive','wheel_odometry','motion_controller']
def suite(name):
 results=[]
 for target in ('test','sanitize'):
  attempt=1
  while (L/f'{name}_{target}_{attempt}.txt').exists():attempt+=1
  path=L/f'{name}_{target}_{attempt}.txt';cmd=['make','-B','-C','tests/'+name,target]
  with path.open('wb') as f:r=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
  out=path.read_text();item={'suite':name,'target':target,'attempt':attempt,'command':cmd,'exit_code':r.returncode,'log':str(path),'log_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'summaries':[s for s in out.splitlines()if 'PASS' in s or 'Ran 'in s or s.startswith('OK') or 'FAIL' in s or 'error:'in s]}
  (W/f'{name}_{target}_{attempt}.json').write_text(json.dumps(item,indent=2)+'\n');results.append(item)
  print(json.dumps({'suite':name,'target':target,'attempt':attempt,'exit_code':r.returncode,'result_tail':item['summaries'][-2:]}),flush=True)
  if r.returncode:break
 return results
all_results=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
 for x in pool.map(suite,names):all_results+=x
(W/'latest_test_batch.json').write_text(json.dumps(all_results,indent=2)+'\n')
raise SystemExit(1 if any(r['exit_code']for r in all_results)else 0)
