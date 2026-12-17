"""One assembled HAND-admission -> physical Triple VOICE mock. No hardware IO."""
from pathlib import Path
import argparse,json,os,subprocess,sys
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import m10_hand_timing_operator as h
import m10_rf5_operator as o
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();O=a.out.resolve();O.mkdir(parents=True,exist_ok=False)
root=O/'remaining';h.prepare_voice(root,mock_only=True);binary=O/'bin';binary.mkdir()
for name in ['nmcli','iw']:
 text='#!/usr/bin/env python3\nfrom pathlib import Path\nPath('+repr(str(O/'NETWORK_CALLED'))+').write_text("FORBIDDEN")\nraise SystemExit(99)\n'
 f=binary/name;f.write_text(text);f.chmod(0o755)
env={**os.environ,'PATH':str(binary)+os.pathsep+os.environ['PATH'],'M10_RF5_MOCK_BACKEND':str(R/'tests/m10_rf5/hand_timing_mock.py'),'M10_HAND_MOCK_CASE':'normal','PYTHONDONTWRITEBYTECODE':'1'}
with (O/'launcher.log').open('w') as f:q=subprocess.run(['bash',str(root/'triple/run.sh')],cwd=R,env=env,input='VM OFF\nVM OFF\n',text=True,stdout=f,stderr=subprocess.STDOUT,timeout=50)
p=root/'triple';assert q.returncode==0,(q.returncode,O/'launcher.log');assert not (p/'ABORT.json').exists()
assert [r['selected'] for r in o.rows(p/'console/modes.jsonl')]==[1,4]
assert [r['mode'] for r in o.rows(p/'console/tx.jsonl')]==[1]  # Admission only; no serial VOICE request.
assert [r['selected'] for r in o.rows(p/'toggle_results.jsonl')]==[4]
records=o.rows(p/'console/hand_mode.jsonl');assert sum(r['role']=='hand' and 'REQUEST gesture=' in r['line'] for r in records)==1
assert sum(r['role']=='hand' and 'CLICK RELEASE' in r['line'] for r in records)==3
assert not (p/'pc_idle.once').exists() and not (p/'fault.once').exists() and not (root/'deploy').exists()
assert (p/'rf_admission.json').exists() and not (p/'udp_stop.once').exists() and not (O/'NETWORK_CALLED').exists()
assert not list((p/'pc/udp_stop').iterdir()) and not list((p/'network').iterdir())
assert o.load(p/'preflight.json')['home_connection'] is None
assert o.load(p/'console/initialization.json')['initial_selected']==1
assert o.load(p/'console/ending.json')['planned'] and o.load(p/'capture/idle/ending.json')['status']=='INTENTIONAL_OPERATOR_CLOSURE'
traces=[r for f in p.glob('mock_*.jsonl') for r in o.rows(f)]
assert sum(r['action']=='serial_open' for r in traces)==2
assert not any(r.get('action')=='manual_pc_line' or '--interactive-mic' in r.get('argv',[]) or 'Forward' in r.get('argv',[]) for r in traces)
assert not any(r['action']=='child' for r in traces)
assert all(not r['snapshot']['starts'] and not r['snapshot']['icr_starts'] for r in o.rows(p/'capture/idle/snapshots.jsonl'))
with (O/'repeat.log').open('w') as f:again=subprocess.run(['bash',str(p/'run.sh')],cwd=R,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=5)
assert again.returncode!=0 and len(o.rows(p/'console/tx.jsonl'))==1
result=dict(hardware_execution=False,scope='Actual remaining-direction one-terminal scripts with pinned fake IO; network/Voice calls forbidden',actual_exit=q.returncode,initial_admission_mode='HAND',physical_Triple_toggles=['HAND-to-VOICE'],mode_ACKs=[1,4],movement_STARTs=0,microphone_processes=0,UDP_requests=0,WiFi_operations=0,flash_readback_operations=0,serial_opens=2,normal_closure=True,repeat_rejected_before_hardware=True)
o.save(O/'result.json',result);print(json.dumps(result,indent=2))
