"""Fresh native-only Triple Click and actual ESP app loops with fake peripherals."""
import argparse,datetime,hashlib,json,os,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--out',required=True,type=Path);a=p.parse_args()
O=a.out.resolve();O.mkdir(parents=True,exist_ok=False)
results=[]
files=[*R.glob('firmware/common/icr/*.[ch]'),*R.glob('firmware/common/input/*.[ch]'),*R.glob('firmware/esp32_bridge/main/*.[ch]'),R/'firmware/esp32_hand/main/app_icr.c',*Path(__file__).parent.glob('*')]
hashfile=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
(O/'identity.json').write_text(json.dumps({str(f.relative_to(R)):hashfile(f) for f in files if f.is_file()},indent=2)+'\n')
def run(name,args,env=None):
    with (O/(name+'.log')).open('w') as log:
        result=subprocess.run(args,cwd=R,env=env,stdout=log,stderr=subprocess.STDOUT)
    results.append({'name':name,'argv':args,'exit':result.returncode,'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'log_sha256':hashfile(O/(name+'.log'))})
    (O/'results.json').write_text(json.dumps(results,indent=2)+'\n');print(name,result.returncode,flush=True)
    if result.returncode:raise SystemExit(result.returncode)
names=['mode','mode_san','hand','hand_san','bridge','bridge_san','hand_gesture','hand_gesture_san','bridge_gesture','bridge_gesture_san']
run('compile',['make','-j1','-C','tests/triple_click','O='+str(O),*[str(O/n) for n in names]])
env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1'}
for name in names:
    cases=['normal']
    if name.startswith('mode'):cases=['']
    elif name.startswith('hand_gesture'):cases=['normal','lost_ack','fault_query_recovery']
    elif name.startswith('bridge_gesture'):cases=['normal','ack_submission_fail']
    elif name.startswith('hand'):cases='normal callbacks pressure loss lost_stop challenge_loss duplicate reorder sample_before reset transition long'.split()
    elif name.startswith('bridge'):cases='normal callbacks rf_pressure loss lost_stop uart_loss uart_queue queued_rf stale_session replay release stop mode_voice mode_voice_held fault_recover'.split()
    for case in cases:run(name+('_'+case if case else ''),[str(O/name),*([case] if case else [])],env)
