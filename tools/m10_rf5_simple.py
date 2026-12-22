"""Small operator launcher: existing guards and PC runtime, one terminal/one phase.

prepare is offline. run is OPERATOR ONLY: it opens serial/SWD, switches Wi-Fi and
sends the declared STOP/mode/authorization commands. Never run on hardware by Codex.
"""
from pathlib import Path
import argparse,os,shlex,signal,subprocess,sys,threading,time
import m10_rf5_operator as op
import prepare_m10_rf5_resume as retained

R=op.ROOT;PY='/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python'

def prepare(p,phase,mock_only=False):
 retained.prepare(p,mock_only=mock_only,remaining_only=phase=='triple',single_console=True,phase=phase)
 p=Path(p);pins=op.load(p/'pins.json')
 argv=[PY,'-B','-u',str(Path(__file__).resolve()),'--session',str(p),'run']
 (p/'run.sh').write_text('#!/usr/bin/env bash\nset -euo pipefail\ncd '+shlex.quote(str(R))+'\nexec '+shlex.join(argv)+'\n')
 pins['scripts']={f.name:op.sha(f) for f in p.glob('*.sh')};op.save(p/'pins.json',pins);op.save(p/'script_hashes.json',pins['scripts'])
 return p

def run(p):
 p=Path(p);pins=op.load(p/'pins.json');phase=pins['standalone_phase']
 op.need(phase in ('triple','fault') and pins.get('single_console') and not pins.get('serial_diagnostic'),'Independent single-console phase required')
 # One launcher attempt. Missing initial prerequisites are checked before this marker.
 retained.checks(p);op.need(not (p/'run.once').exists(),'Launcher already used; no retry')
 op.once(p/'run.once');children=[];exits=[];streams=[]
 command=[PY,'-B','-u',str(R/'tools/m10_rf5_operator.py'),'--session',str(p)]
 def start(action,background=False,script=None):
  argv=['bash',str(p/script)] if script else command+[action]
  if background:
   f=(p/(action+'_launcher.log')).open('x');streams.append(f)
   child=subprocess.Popen(argv,cwd=R,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
   def copy():
    for line in child.stdout:
     f.write(line);f.flush()
     if action=='console':print('[B] '+line,end='',flush=True)
   thread=threading.Thread(target=copy,daemon=True);thread.start()
   children.append((action,child,thread));return child
  child=subprocess.Popen(argv,cwd=R);children.append((action,child,None))
  code=child.wait();op.need(code==0,'Stage '+action+' exit='+str(code)+'; no retry');return child
 def wait_for(path,budget,predicate=lambda v:True):
  start_at=time.monotonic()
  while time.monotonic()-start_at<budget:
   op.need(not (p/'ABORT.json').exists(),'ABORT latched; stop this phase')
   for name,child,_ in children:
    if child.poll() is not None:op.need(child.returncode==0,'Background '+name+' exited '+str(child.returncode))
   if path.exists() and predicate(op.load(path)):return
   time.sleep(.05)
  raise op.CampaignAbort('Bounded wait expired: '+str(path.relative_to(p)))
 try:
  print('VM OFF throughout. ONE independent '+phase.upper()+' phase. No RX diagnostic/reopen. Ctrl+C aborts; no retry.',flush=True)
  op.save(p/'p0_plan.json',dict(utc=op.UTC(),pins_sha256=op.sha(p/'pins.json'),scope='OFFLINE checks integrated into launcher'))
  # Existing explicit VM/deployment/Home attestations and actual USB ownership checks.
  retained.preflight(p)
  console=start('console',True)
  wait_for(p/'console/live.json',40,lambda v:v['initial_ack'])
  capture=start('capture-idle',True)
  wait_for(p/'capture/idle/live.json',10)
  start('connect-stop',script='terminal_c1_connect_stop.sh')
  if phase=='triple':start('pc-idle')
  else:
   # This is admission only, not a fabricated Triple phase completion.
   op.save(p/'capture/idle/operator_stop.json',dict(utc=op.UTC(),actor='launcher: standalone F-01 admission complete'))
  op.need(capture.wait(timeout=6)==0,'Admission capture did not close')
  if phase=='fault':
   capture=start('capture-fault',True);wait_for(p/'capture/fault/live.json',10)
   start('fault');op.need(capture.wait(timeout=6)==0,'Fault capture did not close')
  start('finish');op.need(console.wait(timeout=6)==0,'Console did not close')
  start('home-review',script='terminal_c5_home_review.sh')
  print(phase.upper()+' PROCEDURE COMPLETE. Preserve raw evidence for offline closeout; no automatic acceptance.',flush=True)
 except BaseException as exc:
  op.latch(p,'launcher',type(exc).__name__+': '+str(exc))
  print('ABORT — VM stays disconnected. No retry. Closing owned processes.',flush=True)
  raise
 finally:
  # PC cleanup retains its priority STOP; no mode/recovery/retry is requested here.
  for name,child,_ in children:
   if child.poll() is None:child.send_signal(signal.SIGINT)
  for name,child,thread in children:
   try:child.wait(timeout=6)
   except subprocess.TimeoutExpired:
    child.kill();child.wait();op.latch(p,'launcher',name+' cleanup exceeded6s')
   if thread:thread.join(1)
   exits.append(dict(action=name,actual_exit=child.returncode))
  for f in streams:f.close()
  op.save(p/'launcher_exit.json',dict(utc=op.UTC(),phase=phase,ABORT=(p/'ABORT.json').exists(),processes=exits))

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--session',type=Path,required=True);parser.add_argument('--phase',choices=['triple','fault']);parser.add_argument('action',choices=['prepare','run']);a=parser.parse_args()
 if a.action=='prepare':
  parser.error('--phase required for prepare') if not a.phase else prepare(a.session.resolve(),a.phase)
 else:run(a.session.resolve())
if __name__=='__main__':main()
