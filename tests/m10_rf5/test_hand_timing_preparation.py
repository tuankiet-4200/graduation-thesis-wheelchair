"""Run Hand flash/identity and isolated launcher with explicit fake hardware only."""
from pathlib import Path
import argparse,contextlib,io,json,os,subprocess,sys,time
from unittest.mock import patch
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'));sys.path.insert(0,str(R/'tests/m10_rf5'))
import m10_hand_timing_operator as h
import m10_rf5_operator as op
import m10_rf5_deploy as d
from hand_timing_mock import IO
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--gates-only',action='store_true');p.add_argument('--normal-only',action='store_true');a=p.parse_args();O=a.out.resolve();O.mkdir(parents=True,exist_ok=False);results=[]
binary=O/'bin';binary.mkdir()
for name,text in [('nmcli','''#!/usr/bin/env python3
import sys
s=' '.join(sys.argv[1:])
if 'DEVICE,TYPE' in s:print('mockwifi:wifi')
elif 'GENERAL.CONNECTION' in s:print('wheelchair-b-lite')
elif 'powersave' in s:print('disable')
else:print('MOCK connection activated')
'''),('iw',"#!/usr/bin/env python3\nprint('Power save: off')\n")]:
 f=binary/name;f.write_text(text);f.chmod(0o755)
def env(case):return {**os.environ,'PATH':str(binary)+os.pathsep+os.environ['PATH'],'M10_HAND_TIMING_MOCK':str(R/'tests/m10_rf5/hand_timing_mock.py'),'M10_RF5_MOCK_BACKEND':str(R/'tests/m10_rf5/hand_timing_mock.py'),'M10_HAND_MOCK_CASE':case,'PYTHONDONTWRITEBYTECODE':'1'}
for case in (() if a.gates_only else ('normal',) if a.normal_only else ('normal','wrong_mac','write_failure','short_read','corrupt_read','busy_usb')):
 root=O/case;h.prepare(root,mock_only=True);log=O/(case+'.log')
 with log.open('w') as f:
  q=subprocess.run(['bash',str(root/'deploy/flash_hand.sh')],cwd=R,env=env(case),input='HAND '+d.MAC['hand']+' VM OFF\n',text=True,stdout=f,stderr=subprocess.STDOUT,timeout=15)
 events=op.rows(root/'deploy/mock_deploy.jsonl');ops=[r['op'] for r in events]
 if case=='normal':
  assert q.returncode==0 and ops.count('ROM_connect_once')==1 and ops.count('write_once')==1 and ops.count('whole_image_read')==3 and ops.count('application_reset')==1
  h.identity(root)
  with (O/'isolated.log').open('w') as f:
   test=subprocess.run(['bash',str(root/'triple/run.sh')],cwd=R,env=env(case),input='VM OFF\nMockHome\nVM OFF\n',text=True,stdout=f,stderr=subprocess.STDOUT,timeout=50)
  assert test.returncode==0,(test.returncode,O/'isolated.log')
  assert not (root/'triple/ABORT.json').exists() and [r['selected'] for r in op.rows(root/'triple/toggle_results.jsonl')]==[1,4]
  assert not (root/'triple/pc_idle.once').exists() and not (root/'triple/fault.once').exists()
  traces=[r for f in (root/'triple').glob('mock_*.jsonl') for r in op.rows(f)]
  assert sum(r['action']=='serial_open' for r in traces)==2
  assert not any(r.get('action')=='manual_pc_line' or '--interactive-mic' in r.get('argv',[]) or 'Forward' in r.get('argv',[]) for r in traces)
  assert len(op.rows(root/'triple/console/hand_mode.jsonl'))==18  #12 edges+4 Hand+2 Bridge result records
  assert op.load(root/'triple/console/ending.json')['planned']
  with (O/'retry.log').open('w') as f:retry=subprocess.run(['bash',str(root/'deploy/flash_hand.sh')],cwd=R,env=env(case),stdout=f,stderr=subprocess.STDOUT,timeout=5)
  assert retry.returncode!=0 and len(op.rows(root/'deploy/mock_deploy.jsonl'))==len(events)
 else:
  assert q.returncode!=0 and 'application_reset' not in ops
  if case=='wrong_mac':assert 'RAM_stub' not in ops and 'write_once' not in ops
  if case=='busy_usb':assert 'ROM_connect_once' not in ops and not (root/'deploy/flash.once').exists()
 results.append(dict(case=case,expected_result_PASS=True,actual_exit=q.returncode));op.save(O/'results.json',results);print('PASS mock',case,flush=True)
# Local gate rejection checks: no sleep/hardware, using the same file-backed IO.
for case in (() if a.normal_only else ('rejected','missing_ack')):
 root=O/case;(root/'console').mkdir(parents=True);op.save(root/'pins.json',{})
 session=op.Session(root,IO(root));session.live=lambda _:[];boundary=time.monotonic()
 with patch.dict(os.environ,env(case)):
  session.io.physical_triple(1,99)
  pending=sorted((session.io.dir/'hand').glob('*.txt'))
  lines=[p.read_text() for p in pending][-2:]
  for line in lines:
   if ('CLICK REJECT' in line if case=='rejected' else 'REQUEST gesture=99' in line):op.append(session.p/'console/hand_mode.jsonl',dict(utc=op.UTC(),monotonic_s=boundary-3 if case=='missing_ack' else boundary,role='hand',line=line))
  try:
   with contextlib.redirect_stdout(io.StringIO()):h.wait_toggle(session,1,boundary-4,budget=.1)
  except op.CampaignAbort as ex:assert ('Triple rejected' if case=='rejected' else 'Missing mode acknowledgement') in str(ex),str(ex)
  else:raise AssertionError(case+' admitted')
 results.append(dict(case=case,expected_result_PASS=True));op.save(O/'results.json',results)
op.save(O/'scope.json',dict(hardware_execution=False,scope='Hand-only actual deployment scripts and one-terminal isolated launcher with pinned fake IO/network; normal+failure paths',tests=len(results),all_PASS=True))
