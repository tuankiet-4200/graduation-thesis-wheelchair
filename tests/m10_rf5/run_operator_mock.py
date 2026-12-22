"""Execute the actual assembled A/B/C shell scripts with pinned fake physical IO.
Only subprocesses are Bash/Python and two explicit fake network executables.
"""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,sys,tempfile,time
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
from prepare_m10_rf5_vmoff import prepare
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--retained',action='store_true');p.add_argument('--sequence-checks',action='store_true');p.add_argument('--serial-ready',action='store_true');p.add_argument('--remaining-only',action='store_true');p.add_argument('--nm-powersave-format',choices=['numeric','pretty','symbolic'],default='pretty');p.add_argument('--cases',nargs='+');a=p.parse_args();O=a.out.resolve();O.mkdir(parents=True,exist_ok=False)
manifest=R/'docs/testing/evidence/M10_RF5/build_20261217_02/candidate_manifest.json';results=[]
def run(case):
 session=O/case
 if a.retained:
  from prepare_m10_rf5_resume import prepare as retained_prepare
  diagnostic=None
  if a.serial_ready:
   import contextlib,io
   import m10_rf5_serial_rx as rx
   sys.path.insert(0,str(R/'tests/m10_rf5'));from serial_rx_mock import Hardware
   diagnostic=O/(case+'_RX');rx.prepare(diagnostic,mock_only=True)
   with contextlib.redirect_stdout(io.StringIO()):assert rx.run(diagnostic,1,Hardware(diagnostic),prompt=lambda _: 'RX ONLY VM OFF')==0
  retained_prepare(session,mock_only=True,serial_diagnostic=diagnostic,remaining_only=a.remaining_only)
 else:prepare(session,manifest,mock_only=True)
 binary=O/'mock_bin';binary.mkdir(exist_ok=True)
 for name,text in [('nmcli','''#!/usr/bin/env python3
import os,sys
s=' '.join(sys.argv[1:])
case=os.getenv('M10_MOCK_CASE')
if case=='network_connect_error' and 'connection up id wheelchair-b-lite' in s:print('MOCK connection failed');sys.exit(10)
if 'DEVICE,TYPE' in s:print('mockwifi:wifi')
elif 'GENERAL.CONNECTION' in s:print('wheelchair-b-lite')
elif 'powersave' in s:print('enable' if case=='profile_powersave_error' else os.getenv('M10_MOCK_NM_PROFILE','2 (disable)'))
else:print('MOCK connection activated')
'''),('iw',"#!/usr/bin/env python3\nimport os\nprint('Power save: on' if os.getenv('M10_MOCK_CASE')=='network_powersave_error' else 'Power save: off')\n")]:
  f=binary/name;f.write_text(text);f.chmod(0o755)
 env={**os.environ,'PATH':str(binary)+os.pathsep+os.environ['PATH'],'M10_RF5_MOCK_BACKEND':str(R/'tests/m10_rf5/mock_io.py'),'M10_MOCK_CASE':case,'M10_MOCK_NM_PROFILE':{'numeric':'2','pretty':'2 (disable)','symbolic':'disable'}[a.nm_powersave_format],'PYTHONDONTWRITEBYTECODE':'1'}
 children=[];logs=[]
 def launch(name,background=False,expect=0):
  c0=name=='terminal_c0_preflight.sh' and a.retained
  if c0:name='terminal_c0_retained_preflight.sh'
  script=session/name;subprocess.run(['bash','-n',script],check=True);log=O/(case+'_'+name+'.log');f=log.open('w');logs.append(f)
  step_env={**env,'M10_MOCK_USE_REAL_C0_INPUT':'1'} if c0 else env
  child=subprocess.Popen(['bash',str(script)],cwd=R,env=step_env,stdin=subprocess.PIPE if c0 else None,stdout=f,stderr=subprocess.STDOUT,text=True)
  if c0:child.stdin.write('VM OFF\nDEPLOYED RF5\nMockHome\n');child.stdin.close()
  if background:children.append(child);return child
  code=child.wait(timeout=30);results.append(dict(case=case,script=name,exit=code,log=log.name));(O/'results.json').write_text(json.dumps(results,indent=2)+'\n');assert code==expect,(case,name,code,log);return child
 def waitfile(path,predicate=lambda x:True,budget=12):
  start=time.monotonic()
  while time.monotonic()-start<budget:
   if path.exists() and predicate(json.loads(path.read_text())):return
   if (session/'ABORT.json').exists():raise AssertionError((session/'ABORT.json').read_text())
   time.sleep(.01)
  raise AssertionError('Mock deadline waiting '+str(path))
 try:
  if a.retained:
   if a.sequence_checks and case=='normal':
    launch('terminal_c0_preflight.sh',expect=3);assert not (session/'preflight.once').exists() and not (session/'ABORT.json').exists()
   launch('terminal_p0_offline_plan.sh')
  if a.sequence_checks and case=='normal':
   for script,marker in [('terminal_b_console.sh','console.once'),('terminal_a_idle.sh','capture_idle.once'),('terminal_c2_pc_idle.sh','pc_idle.once'),('terminal_c3_f01.sh','fault.once'),('terminal_c4_finish.sh','finish.once'),('terminal_c1_connect_stop.sh','udp_stop.once')]:
    launch(script,expect=3);assert not (session/marker).exists() and not (session/'ABORT.json').exists()
   assert not list(session.glob('mock_*.jsonl'))
  if case in ('missing_usb','busy_usb'):
   launch('terminal_c0_preflight.sh',expect=1);assert (session/'ABORT.json').exists() and not (session/'console.once').exists();return
  launch('terminal_c0_preflight.sh');b=launch('terminal_b_console.sh',True)
  if case=='corrupt_console':
   assert b.wait(10)==1 and (session/'ABORT.json').exists() and not (session/'console/tx.jsonl').exists()
   assert 'Corrupted console RX' in json.loads((session/'ABORT.json').read_text())['reason'];return
  if case=='no_ack':
   assert b.wait(14)==1 and (session/'ABORT.json').exists();return
  waitfile(session/'console/live.json',lambda x:x['initial_ack'])
  capture=launch('terminal_a_idle.sh',True)
  if case=='repeated_start':
   assert capture.wait(5)==1 and (session/'ABORT.json').exists();return
  waitfile(session/'capture/idle/live.json');time.sleep(.08)
  if case in ('network_connect_error','network_powersave_error','profile_powersave_error','preexisting_abort'):
   if case=='preexisting_abort':launch('abort.sh')
   launch('terminal_c1_connect_stop.sh',expect=10 if case=='network_connect_error' else 1)
   abort=json.loads((session/'ABORT.json').read_text())
   if case=='preexisting_abort':assert abort['actor']=='operator' and not (session/'network/c1_failure.json').exists()
   else:
    failure=json.loads((session/'network/c1_failure.json').read_text());assert abort['actor']=='C1/network' and failure['stage']==('connect' if case=='network_connect_error' else 'profile_powersave' if case=='profile_powersave_error' else 'actual_powersave')
   assert not (session/'udp_stop.once').exists() and not (session/'pc_idle.once').exists()
   assert not list((session/'pc/udp_stop').iterdir())
   assert capture.wait(5)==1 and b.wait(5)==1
   return
  if a.sequence_checks and case=='normal':
   for script,marker in [('terminal_c2_pc_idle.sh','pc_idle.once'),('terminal_a_fault.sh','capture_fault.once'),('terminal_c3_f01.sh','fault.once'),('terminal_c4_finish.sh','finish.once')]:
    launch(script,expect=3);assert not (session/marker).exists() and not (session/'ABORT.json').exists()
   assert not list((session/'pc/idle').iterdir()) and not list((session/'pc/udp_stop').iterdir())
  launch('terminal_c1_connect_stop.sh')
  if a.nm_powersave_format=='symbolic':
   c1=(session/'network/c1_console.log').read_text();assert 'Profile powersave: disable\n' in c1 and 'PROFILE POWERSAVE PASS' in c1 and 'Power save: off' in c1
  if case=='asr_timeout':
   launch('terminal_c2_pc_idle.sh',expect=1);assert (session/'ABORT.json').exists() and (session/'pc_idle.once').exists();launch('terminal_c2_pc_idle.sh',expect=1);launch('terminal_c3_f01.sh',expect=1)
   assert not (session/'fault.once').exists();return
  launch('terminal_c2_pc_idle.sh');assert capture.wait(5)==0
  capture=launch('terminal_a_fault.sh',True);waitfile(session/'capture/fault/live.json');time.sleep(.08)
  launch('terminal_c3_f01.sh');assert capture.wait(5)==0
  launch('terminal_c4_finish.sh');assert b.wait(5)==0
  launch('terminal_c5_home_review.sh');launch('offline_review.sh')
  assert not (session/'ABORT.json').exists()
  assert json.loads((session/'pc/fault/exit.json').read_text())['actual_exit']==2
  assert json.loads((session/'capture/idle/ending.json').read_text())['status']=='INTENTIONAL_OPERATOR_CLOSURE'
  assert json.loads((session/'capture/fault/ending.json').read_text())['status']=='INTENTIONAL_OPERATOR_CLOSURE'
  if a.retained:
   refs=json.loads((session/'preflight.json').read_text())['readback_references']
   from prepare_m10_rf5_resume import identities
   expected,_=identities();assert [(x['name'],x['path']) for x in refs]==[(x['name'],x['path']) for x in expected]
  all_traces=[json.loads(x) for p in session.glob('mock_*.jsonl') for x in p.read_text().splitlines()]
  if a.remaining_only:
   gates=[json.loads(x)['action'] for x in (session/'pc/idle/gates.jsonl').read_text().splitlines()]
   assert gates==['triple_hand','setup_held','held_ready','held_checked','triple_voice','resumed']
   events=[json.loads(x) for x in (session/'pc/idle/events.jsonl').read_text().splitlines()];assert not any(x['event']=='PENDING_CONFIRMATION' for x in events)
   cues=(session/'pc/idle/ack_cues.jsonl').read_text();assert 'READY GATE /gate triple_hand' in cues and 'READY GATE /gate triple_voice' in cues
  assert sum(x.get('action')=='manual_pc_line' and x.get('line')=='/confirm 1' for x in all_traces)==1
  assert sum(x.get('action')=='serial_open' for x in all_traces)==2
  # Actual markers prevent another capture/console/PC attempt; no state reset.
  retry=O/'retry_guard';prepare(retry,manifest,mock_only=True)
  shutil.copyfile(session/'fault.once',retry/'fault.once')
  log=O/'retry_guard.log'
  with log.open('w') as f:code=subprocess.run(['/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python','-B',str(R/'tools/m10_rf5_operator.py'),'--session',str(retry),'fault'],env=env,stdout=f,stderr=subprocess.STDOUT).returncode
  assert code==1 and 'marker already consumed' in json.loads((retry/'ABORT.json').read_text())['reason'] and not (session/'ABORT.json').exists()
 finally:
  for child in children:
   if child.poll() is None:child.send_signal(2)
  for child in children:
   try:child.wait(6)
   except subprocess.TimeoutExpired:child.kill();child.wait()
  for f in logs:f.close()
cases=a.cases or ['normal','missing_usb','busy_usb','no_ack','repeated_start','asr_timeout','network_connect_error','network_powersave_error','preexisting_abort']
for case in cases:
 run(case);print('PASS assembled scripts mocked',case,flush=True)
(O/'scope.json').write_text(json.dumps(dict(scope='EXACT assembled shell/Python scripts with explicitly pinned mock-only backend; NO physical IO',manifest_sha256=hashlib.sha256(manifest.read_bytes()).hexdigest(),backend_sha256=hashlib.sha256((R/'tests/m10_rf5/mock_io.py').read_bytes()).hexdigest(),hardware_execution=False,retained_identity_C0=a.retained,sequence_checks=a.sequence_checks,serial_readiness=a.serial_ready,remaining_only=a.remaining_only,nm_powersave_format=a.nm_powersave_format,cases=cases,not_hardware_acceptance=True),indent=2)+'\n')
