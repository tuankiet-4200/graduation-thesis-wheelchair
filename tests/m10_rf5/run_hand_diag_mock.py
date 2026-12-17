"""Actual Hand-only deploy + RF-only diagnostic launcher, explicit fake IO only."""
from pathlib import Path
import argparse,json,os,subprocess,sys
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import m10_hand_timing_operator as h
import m10_rf5_operator as o
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();O=a.out.resolve();O.mkdir(parents=True,exist_ok=False)
manifest=R/'docs/testing/evidence/M10_TRIPLE_CLICK/hand_diag_build_20261218_01/deployment_manifest.json';binary=O/'bin';binary.mkdir();results=[]
for name in ('nmcli','iw'):
 f=binary/name;f.write_text('#!/usr/bin/env python3\nfrom pathlib import Path\nPath('+repr(str(O/'NETWORK_CALLED'))+').write_text("FORBIDDEN")\nraise SystemExit(99)\n');f.chmod(0o755)
for case in ('normal','eligibility_rf','eligibility_mailbox'):
 root=O/case;h.prepare(root,manifest=manifest,mock_only=True,diagnostic_only=True)
 env={**os.environ,'PATH':str(binary)+os.pathsep+os.environ['PATH'],'M10_HAND_TIMING_MOCK':str(R/'tests/m10_rf5/hand_timing_mock.py'),'M10_RF5_MOCK_BACKEND':str(R/'tests/m10_rf5/hand_timing_mock.py'),'M10_HAND_MOCK_CASE':case,'PYTHONDONTWRITEBYTECODE':'1'}
 with (O/(case+'_deploy.log')).open('w') as f:
  flash=subprocess.run(['bash',str(root/'deploy/flash_hand.sh')],cwd=R,env=env,input='HAND 38:18:2b:2e:e9:d4 VM OFF\n',text=True,stdout=f,stderr=subprocess.STDOUT,timeout=15)
 assert flash.returncode==0,(case,'flash');h.identity(root)
 operations=o.rows(root/'deploy/mock_deploy.jsonl');assert sum(r['op']=='write_once' for r in operations)==1 and sum(r['op']=='whole_image_read' for r in operations)==3 and sum(r['op']=='ROM_connect_once' for r in operations)==1
 assert not any(r.get('role') in ('bridge','stm32') for r in operations)
 with (O/(case+'_run.log')).open('w') as f:
  run=subprocess.run(['bash',str(root/'triple/run.sh')],cwd=R,env=env,input='VM OFF\nVM OFF\n',text=True,stdout=f,stderr=subprocess.STDOUT,timeout=50)
 t=root/'triple';assert not (O/'NETWORK_CALLED').exists();assert not (t/'udp_stop.once').exists() and not (t/'pc_idle.once').exists() and not (t/'fault.once').exists()
 traces=[r for f in t.glob('mock_*.jsonl') for r in o.rows(f)];assert sum(r['action']=='serial_open' for r in traces)==2 and not any(r['action']=='child' for r in traces)
 assert all(not row['snapshot']['starts'] and not row['snapshot']['icr_starts'] for row in o.rows(t/'capture/idle/snapshots.jsonl'))
 assert [row['mode'] for row in o.rows(t/'console/tx.jsonl')]==[1]
 if case=='normal':
  assert run.returncode==0 and not (t/'ABORT.json').exists();assert [r['selected'] for r in o.rows(t/'toggle_results.jsonl')]==[4]
  assert [r['selected'] for r in o.rows(t/'console/modes.jsonl')]==[1,4]
  assert not (t/'eligibility_reject.json').exists() and o.load(t/'console/ending.json')['planned']
 else:
  assert run.returncode!=0 and (t/'ABORT.json').exists() and not (t/'phase_idle_complete.json').exists()
  diag=o.load(t/'eligibility_reject.json');assert diag['diagnostic_status']=='COMPLETE'
  assert diag['failed_predicates']==(['RF_challenge_fresh_lt120ms'] if case=='eligibility_rf' else ['mailbox_available'])
  assert (diag['RF_challenge_age_ms'],diag['IMU_sample_age_ms'])==((120,1) if case=='eligibility_rf' else (18,1))
  assert diag['observer_press_elapsed_ms']==9 and diag['gesture_state']=='NEUTRAL'
  assert 'previous failure cause is not inferred' in (O/(case+'_run.log')).read_text()
  assert [r['selected'] for r in o.rows(t/'console/modes.jsonl')]==[1]
 results.append(dict(case=case,actual_deploy_exit=flash.returncode,actual_test_exit=run.returncode,expected_outcome_PASS=True,hardware_execution=False));o.save(O/'results.json',results);print('PASS operator mock',case,flush=True)
o.save(O/'scope.json',dict(scope='Real shell/Python operator sequence with pinned file-only hardware double; new Hand bytes verified, no actual board/socket access',cases=len(results),all_PASS=True,zero_START=True,network_Voice_calls_forbidden=True,hardware_execution=False))
