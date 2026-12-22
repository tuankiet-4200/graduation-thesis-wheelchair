"""Exercise the real one-terminal launcher, separately for Triple and F-01.
Only fake IO/network programs execute. No serial/SWD/UDP/microphone/hardware.
"""
from pathlib import Path
import json,os,subprocess,sys
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import m10_rf5_simple as simple
import m10_rf5_operator as o
O=Path(sys.argv[1]).resolve();O.mkdir(parents=True,exist_ok=False);binary=O/'bin';binary.mkdir()
for name,text in [('nmcli','''#!/usr/bin/env python3
import sys
s=' '.join(sys.argv[1:])
if 'DEVICE,TYPE' in s:print('mockwifi:wifi')
elif 'GENERAL.CONNECTION' in s:print('wheelchair-b-lite')
elif 'powersave' in s:print('disable')
else:print('MOCK connection activated')
'''),('iw',"#!/usr/bin/env python3\nprint('Power save: off')\n")]:
 p=binary/name;p.write_text(text);p.chmod(0o755)
env={**os.environ,'PATH':str(binary)+os.pathsep+os.environ['PATH'],'M10_RF5_MOCK_BACKEND':str(R/'tests/m10_rf5/mock_io.py'),'M10_MOCK_CASE':'normal','PYTHONDONTWRITEBYTECODE':'1'}
results=[]
for phase in ('triple','fault'):
 p=simple.prepare(O/phase,phase,mock_only=True)
 with (O/(phase+'.log')).open('w') as log:
  q=subprocess.run(['bash',str(p/'run.sh')],cwd=R,env=env,input='VM OFF\nDEPLOYED RF5\nMockHome\n',text=True,stdout=log,stderr=subprocess.STDOUT,timeout=100)
 assert q.returncode==0,(phase,q.returncode,O/(phase+'.log'))
 assert not (p/'ABORT.json').exists() and (p/'console/initialization.json').exists()
 assert not o.load(p/'pins.json').get('serial_diagnostic')
 assert (p/'phase_idle_complete.json').exists()==(phase=='triple')
 assert (p/'phase_fault_complete.json').exists()==(phase=='fault')
 if phase=='triple':assert not (p/'fault.once').exists() and not (p/'capture_fault.once').exists()
 else:
  assert not (p/'pc_idle.once').exists()
  assert o.load(p/'pc/fault/exit.json')['actual_exit']==2
 traces=[json.loads(line) for f in p.glob('mock_*.jsonl') for line in f.read_text().splitlines()]
 assert sum(x['action']=='serial_open' for x in traces)==2
 assert sum(x.get('line')=='/confirm 1' for x in traces)==(phase=='fault')
 assert o.load(p/'console/ending.json')['planned']
 for segment in ('idle','fault'):
  if (p/('capture_'+segment+'.once')).exists():assert o.load(p/f'capture/{segment}/ending.json')['status']=='INTENTIONAL_OPERATOR_CLOSURE'
 assert o.load(p/'console/initialization.json')['disruptions']
 # One-time launcher remains consumed; no re-open on another invocation.
 before=sum(x['action']=='serial_open' for x in traces)
 with (O/(phase+'_repeat.log')).open('w') as log:
  retry=subprocess.run(['bash',str(p/'run.sh')],cwd=R,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=10)
 assert retry.returncode!=0 and not (p/'ABORT.json').exists()  # reject before any action
 after=[json.loads(line) for f in p.glob('mock_*.jsonl') for line in f.read_text().splitlines()]
 assert sum(x['action']=='serial_open' for x in after)==before
 results.append(dict(phase=phase,actual_exit=q.returncode,serial_opens=2,manual_confirmations=int(phase=='fault'),no_diagnostic_reopen=True,independent_completion=True,repeat_blocked_before_hardware=True))
 o.save(O/'results.json',results);print('PASS one-terminal mock',phase,flush=True)
o.save(O/'scope.json',dict(hardware_execution=False,scope='Exact one-terminal launcher and existing scripts with pinned fake IO; two independent phases',results=results))
