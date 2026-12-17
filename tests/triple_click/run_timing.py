"""Only timing observer, real Hand loop and ordinary HAND host regressions.
Fresh native GCC/sanitizer binaries; no firmware target build or hardware IO.
"""
from pathlib import Path
import argparse,hashlib,json,os,subprocess
R=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--gesture-only',action='store_true');a=p.parse_args();O=a.out.resolve();O.mkdir(parents=True,exist_ok=False)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
results=[]
def run(name,argv,env=None):
 with (O/(name+'.log')).open('w') as log:q=subprocess.run(argv,cwd=R,env=env,stdout=log,stderr=subprocess.STDOUT)
 results.append(dict(name=name,argv=list(map(str,argv)),actual_exit=q.returncode,log_sha256=sha(O/(name+'.log'))));(O/'results.json').write_text(json.dumps(results,indent=2)+'\n');print(name,q.returncode,flush=True)
 if q.returncode:raise SystemExit(q.returncode)
names=['hand_gesture','hand_gesture_san'] if a.gesture_only else ['mode','mode_san','hand','hand_san','hand_gesture','hand_gesture_san']
run('compile',['make','-j1','-C','tests/triple_click','O='+str(O),*[str(O/n) for n in names]])
env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1'}
for name in names:
 cases=[''] if name.startswith('mode') else ['normal','natural','lost_ack','fault_query_recovery'] if name.startswith('hand_gesture') else 'normal callbacks pressure loss lost_stop challenge_loss duplicate reorder sample_before reset transition long'.split()
 for case in cases:run(name+('_'+case if case else ''),[str(O/name),*([case] if case else [])],env)
files=[*R.glob('firmware/common/input/triple_click.[ch]'),R/'firmware/esp32_hand/main/app_icr.c',*Path(__file__).parent.glob('*')]
(O/'identity.json').write_text(json.dumps({str(f.relative_to(R)):sha(f) for f in files if f.is_file()},indent=2)+'\n')
(O/'scope.json').write_text(json.dumps(dict(scope='Fresh native host executions only, fake peripherals; not a target firmware build or hardware verification',executions=len(results)-1,all_PASS=True,hardware_execution=False,firmware_target_build=False),indent=2)+'\n')
