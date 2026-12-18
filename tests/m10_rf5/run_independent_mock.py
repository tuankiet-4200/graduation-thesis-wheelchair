"""Run exact generated shells with fake USB/serial/SWD/network/PC only."""
from pathlib import Path
import json,os,subprocess,sys
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import m10_independent_operator as m
import m10_rf5_operator as o
E=Path(sys.argv[1]).resolve();E.mkdir(exist_ok=False,parents=True);bin=E/'bin';bin.mkdir()
for name,body in [('nmcli',"s=' '.join(sys.argv[1:])\nif 'DEVICE,TYPE' in s:print('mockwifi:wifi')\nelif 'GENERAL.CONNECTION' in s:print('wheelchair-b-lite')\nelif 'powersave' in s:print('disable')\nelse:print('MOCK connection activated')\n"),('iw',"print('Power save: off')\n")]:
 p=bin/name;p.write_text('#!/usr/bin/env python3\nimport sys\n'+body);p.chmod(0o755)
cases=[('held','normal'),('f01','normal'),('held','missing_usb'),('held','mode_no_ack'),('held','held_start'),('held','bad_held_proof'),('held','stale_telemetry'),('held','missing_vm'),('f01','stop_timeout'),('f01','wrong_fault'),('f01','wrong_forward_targets'),('f01','input_corrections'),('f01','premature_confirm'),('f01','delayed_telemetry'),('f01','stdin_eof'),('f01','confirm_timeout'),('f01','cleanup_failure'),('f01','held_k0_recovers'),('f01','recovery_missing'),('f01','arm_fails'),('f01','unexpected_pc_exit'),('f01','released_proof_stale'),('held','console_replay'),('held','admission_early_press'),('held','physical_missing')]
if len(sys.argv)>2:cases=[c for c in cases if c[1] in sys.argv[2].split(',') or (c[0]+':'+c[1]) in sys.argv[2].split(',')]
results=[]
for scope,case in cases:
 p=m.prepare(E/(scope+'_'+case),scope,mock_only=True)
 env={**os.environ,'PATH':str(bin)+os.pathsep+os.environ['PATH'],'M10_RF5_MOCK_BACKEND':str(m.MOCK),'M10_MOCK_CASE':case,'PYTHONDONTWRITEBYTECODE':'1'}
 with (E/(scope+'_'+case+'.log')).open('x') as log:
  q=subprocess.run(['bash',str(p/'run.sh')],cwd=R,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=125)
 traces=[json.loads(line) for f in p.glob('mock_*.jsonl') for line in f.read_text().splitlines()]
 writes=[bytes.fromhex(v['hex']).decode() for v in traces if v['action']=='serial_write']
 assert not any('reset' in x.lower() or 'flash' in x.lower() for x in writes)
 assert not any('gesture=' in x for x in writes)
 confirms=sum(v['action']=='manual_pc_line' and v['line']=='/confirm 1' for v in traces)
 assert confirms<=1 and not any('--interactive-mic' in v.get('argv',[]) for v in traces)
 if case in ('normal','input_corrections','premature_confirm','delayed_telemetry'):
  assert q.returncode==0 and not (p/'ABORT.json').exists(),(scope,case,q.returncode)
  assert (p/('phase_idle_complete.json' if scope=='held' else 'phase_fault_complete.json')).exists()
  assert o.load(p/'console/ending.json')['planned']
  assert o.load(p/'launcher_exit.json')['ABORT'] is False
  assert confirms==(scope=='f01')
  if scope=='held':assert not any(v['action']=='child' for v in traces) and writes==['\nmode voice\n','\nmode hand\n']
  else:
   assert writes==['\nmode voice\n','\nmode hand\n','\nmode voice\n']
   assert sum(v['action']=='manual_START_authorization' for v in traces)==0
   assert sum(v['action']=='prompt' and v.get('expected')=='/confirm 1' for v in traces)==1
   assert o.load(p/'pc/fault/exit.json')['actual_exit']==2
   assert sum(v['action']=='fresh_ARM_only' for v in traces)==1
 elif case=='missing_usb':
  assert q.returncode!=0 and not (p/'run.once').exists() and not (p/'ABORT.json').exists()
 else:
  assert q.returncode!=0 and (p/'ABORT.json').exists(),(scope,case,q.returncode)
  if case in ('stop_timeout','wrong_fault','held_k0_recovers','recovery_missing','unexpected_pc_exit'):assert not any(v['action']=='fresh_ARM_only' for v in traces)
 if case in ('input_corrections','premature_confirm'):
  rejects=o.rows(p/'input_rejections.jsonl');assert rejects and all(x['classification'].startswith('NOT_AUTHORIZED') for x in rejects)
  assert sum(v['action']=='manual_K0' for v in traces)==2
 if case in ('stdin_eof','confirm_timeout'):
  assert confirms==0 and not any(v['action']=='manual_K0' for v in traces)
 if case=='cleanup_failure':
  assert (p/'phase_fault_complete.json').exists() and o.load(p/'launcher_exit.json')['ABORT']
  assert o.load(p/'home_cleanup.json')['actual_exit']==0
 if case=='wrong_forward_targets':
  assert confirms==1 and 'Wrong Forward targets' in o.load(p/'ABORT.json')['reason']
  assert not any(v['action']=='fresh_ARM_only' for v in traces)
  assert not any('mode hand' in w for w in writes)
 if case=='physical_missing':
  assert not any(v['action']=='manual_mode_authorization' for v in traces)
  assert writes==['\nmode voice\n'] and not (p/'held_before.json').exists()
 if case=='admission_early_press':
  log=(E/(scope+'_'+case+'.log')).read_text()
  assert 'VOICE MODE ACK CONFIRMED — ADMISSION NOT COMPLETE' in log
  assert 'ADMISSION PASS — NOW PRESS AND HOLD DEADMAN, TILT FORWARD' not in log
  assert not (p/'initial_admission.json').exists() and not (p/'held_before.json').exists()
  assert not (p/'operator_inputs.jsonl').exists()
  assert writes==['\nmode voice\n']
  assert 'Need actual released/calibrated Neutral telemetry' in o.load(p/'ABORT.json')['reason']
 if case in ('normal','input_corrections','premature_confirm','delayed_telemetry'):
  assert sum(v['action']=='manual_mode_authorization' for v in traces)==(1 if scope=='held' else 2)
  assert not any('Type HELD' in v.get('text','') or 'Type RELEASED' in v.get('text','') for v in traces if v['action']=='prompt')
  assert sum(v['action']=='mock_operator_physical_action' for v in traces)==2
  receipt=o.load(p/'initial_admission.json')
  log=(E/(scope+'_'+case+'.log')).read_text()
  assert receipt['seconds']==7 and receipt['deadman_press_permitted']==(scope=='held')
  if scope=='held':
   assert log.index('WAIT [1/7]')<log.index('ADMISSION PASS — NOW PRESS AND HOLD DEADMAN, TILT FORWARD')
   assert o.load(p/'held_before.json')['monotonic_s']>=receipt['completed_monotonic_s']
  else:assert 'F-01 START ADMISSION PASS' in log
 if case!='missing_usb':
  before=[(v['action'],v.get('hex')) for v in traces]
  with (E/(scope+'_'+case+'_second_invocation.log')).open('x') as log:
   repeat=subprocess.run(['bash',str(p/'run.sh')],cwd=R,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=15)
  assert repeat.returncode!=0
  after=[json.loads(line) for f in p.glob('mock_*.jsonl') for line in f.read_text().splitlines()]
  assert [(v['action'],v.get('hex')) for v in after]==before,'Retry performed IO'
  for f in p.glob('capture/*/ending.json'):
   status=o.load(f)['status'];assert status in ('INTENTIONAL_OPERATOR_CLOSURE','FAIL/INTERRUPTED')
 results.append(dict(scope=scope,case=case,actual_exit=q.returncode,manual_START_confirmations=confirms,PASS=True,hardware_execution=False))
 o.save(E/'results.json',results);print('PASS',scope,case,flush=True)
