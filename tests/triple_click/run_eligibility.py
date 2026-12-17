"""Native actual-Hand-main-loop predicate investigation; no firmware target build.
Fake IMU/radio/button/clock; actual deadman, RF/central/mode coordinators and app.
"""
from pathlib import Path
import argparse,hashlib,json,os,subprocess
R=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();O=a.out.resolve();O.mkdir(parents=True,exist_ok=False)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();results=[]
sources=['firmware/esp32_hand/main/app_icr.c','firmware/common/input/triple_click.c','firmware/common/input/triple_click.h','firmware/common/input/momentary_button.h','firmware/common/icr/hand_rf.c','firmware/common/icr/icr_lite.c','tests/triple_click/test_hand_gesture_loop.c','tests/triple_click/run_eligibility.py']
(O/'identity.json').write_text(json.dumps({n:sha(R/n) for n in sources},indent=2)+'\n')
def run(name,argv,env=None):
 with (O/(name+'.log')).open('w') as f:q=subprocess.run(argv,cwd=R,env=env,stdout=f,stderr=subprocess.STDOUT)
 results.append(dict(name=name,argv=list(map(str,argv)),actual_exit=q.returncode,log_sha256=sha(O/(name+'.log'))));(O/'results.json').write_text(json.dumps(results,indent=2)+'\n');print(name,q.returncode,flush=True)
 if q.returncode:raise SystemExit(q.returncode)
names=['hand_gesture','hand_gesture_san','hand','hand_san']
run('compile',['make','-j1','-C','tests/triple_click','O='+str(O),*[str(O/n) for n in names]])
env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1'}
cases=[f'elig_{mode}_{cause}' for mode in ('hand','voice') for cause in ('clean','rf','radio','available','ready','sample','stale','transition','direction','state')]
for name in names:
 for case in (cases+['normal','natural','lost_ack','fault_query_recovery'] if name.startswith('hand_gesture') else ['normal','loss','transition']):run(name+'_'+case,[str(O/name),case],env)
(O/'scope.json').write_text(json.dumps(dict(executions=len(results)-1,all_PASS=True,scope='Actual Hand app main-loop, fake peripherals; both initial modes and per-predicate fault injections. Not a unique hardware root-cause reproduction.',hardware_execution=False,target_firmware_build=False),indent=2)+'\n')
