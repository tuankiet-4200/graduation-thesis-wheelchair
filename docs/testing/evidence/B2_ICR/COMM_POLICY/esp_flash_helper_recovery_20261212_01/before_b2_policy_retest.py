#!/usr/bin/env python3
"""Operator-only production-candidate VM-OFF retest. --verify-local is device-free.
No corrupted bytes or encoder values are injected. No hardware mode is run by Codex.
Explicit --flash-all programs boards; explicit --case stm32-reset requests one reset.
Other cases NEVER reset a board automatically. Evidence and independent verdicts retained.
"""
from pathlib import Path
import argparse,datetime,hashlib,json,re,subprocess,sys,tempfile,time
import b2_hardware as hw
R=Path(__file__).resolve().parents[1]
M=R/'docs/testing/evidence/B2_ICR/COMM_POLICY/software_20261212_01/final_manifest.json'
ROOT_SESSION=R/'docs/testing/evidence/B2_ICR/hardware/comm_policy_retest'
PORTS={'hand':'/dev/serial/by-path/pci-0000:00:14.0-usb-0:4:1.0-port0','bridge':'/dev/serial/by-path/pci-0000:00:14.0-usb-0:2:1.0-port0'}
MACS={'hand':'38:18:2b:2e:e9:d4','bridge':'38:3e:51:cb:11:dc'}

def load(path=M):
 v=json.loads(path.read_text());assert v['profiles']['vmoff']['snapshot']['version']==0xB2000003
 for rec in v['profiles'].values():
  layout=rec['snapshot']
  assert layout['version']==0xB2000003 and layout['words']==len(layout['fields'])==88 and layout['fields'][-1]==['uint32_t','ack'],'Wrong v3 layout'
  for address in layout['addresses'].values():assert 0x20000000<=address<0x20020000 and address%4==0,'Invalid SRAM address'
 for rec in [*v['profiles'].values(),*v['esp_builds'].values()]:
  for p in rec['artifacts']:assert hw.sha(R/p['path'])==p['sha256'] and (R/p['path']).stat().st_size==p['bytes'],p['path']
 return v

def eligible_reset(s):
 return hw.safe_snapshot(s,'vmoff',0xB2000003) is None and s['authorized']==s['drive_permit']==1 and s['pi_enabled_mask']==3 and not s['icr_fault'] and not s['faults'] and s['command']==1 and s['motion_state']==2 and ((s['tick']-s['start_ms'])&0xffffffff)<=150

class Operator:
 def __init__(self,case,image,fixture=False):self.case=case;self.image=image;self.fixture=fixture;self.done=set();self.events=[];self.initial=None;self.previous=None;self.reset_done=False;self.action=False;self.ready_seen=False
 def cue(self,key,text,event,out):
  if key in self.done:return
  self.done.add(key);self.events.append({'cue':key,'text':text,'host_utc':event['host_utc'],'snapshot':event['snapshot']});(out/'operator_events.json').write_text(json.dumps(self.events,indent=2)+'\n');print('\a'+text,flush=True)
 def __call__(self,event,out,run):
  s=event['snapshot'];t=event['host_elapsed_s'];case=self.case
  if self.initial is None:self.initial=s
  if s['icr_state']==1 and not s['icr_fault']:self.ready_seen=True
  if case=='baseline' and (s['authorized'] or s['starts']!=self.initial['starts'] or s['intent']):raise RuntimeError('Unexpected authority during idle baseline')
  if self.previous and s['icr_fault'] in [1,2] and self.previous['icr_fault']==0 and not (self.action or self.reset_done):raise RuntimeError('New hard communication fault; preserve and stop, no repeated K0')
  if self.previous and s['comm_soft']>self.previous['comm_soft']:self.cue('soft_'+str(s['comm_soft']),'Recoverable frame incident observed; follow planned release/Neutral cycle, no K0 solely for soft error.',event,out)
  if case=='baseline':
   if t>=10:self.cue('recovery','K0 ONCE (~0.5s), Hand released/Neutral.' if s['icr_fault'] else 'READY: no K0. Keep Hand released/Neutral.',event,out)
   if t>=25 and not self.ready_seen:raise RuntimeError('No READY baseline after one recovery window; stop')
  else:
   if t>=2 and 'press' not in self.done:self.cue('pre_recovery','K0 ONCE (~0.5s) now, Hand released/Neutral.' if s['icr_fault'] else 'READY: no K0; wait for press cue.',event,out)
   if t>=5:
    if 'press' not in self.done and (s['icr_fault'] or s['icr_state']!=1):raise RuntimeError('Case requires READY; recover once in baseline, do not perform gesture now')
    self.cue('press','Press/hold Hand at Neutral for1s.',event,out)
   if t>=7:self.cue('direction',('RIGHT: tilt pitch+; hold~1s, then release/Neutral.' if case=='right' else 'FORWARD roll− now; '+('release after~0.3s, then Neutral.' if case=='stops' else 'keep held; follow next cue.')),event,out)
   if case=='stops':
    if t>=17:
     if 'press2' not in self.done and s['icr_fault']:raise RuntimeError('Monitor/fault preempted STOP; mark PARTIAL, do not repeat')
     self.cue('press2','Neutral/released2s, then press/hold Neutral1s.',event,out)
    if t>=21:self.cue('neutralstop','FORWARD briefly(~0.3s), return Neutral while held; keep held.',event,out)
    if t>=25:self.cue('noresume','Tilt FORWARD again while held for1s (must not resume), then release/Neutral.',event,out)
   if case in ['loss','bridge-reset'] and t>=9 and not self.action:
    if not self.fixture or not(s['authorized'] and s['drive_permit'] and s['monitor_state']==2 and not s['icr_fault'] and s['starts']>self.initial['starts']):raise RuntimeError('No sustained real-feedback RUNNING precondition: PARTIAL, no loss/reset action')
    self.action=True;self.cue('action','Unplug ONLY Hand logic USB; then Neutral/held.' if case=='loss' else 'Reset Bridge UART board EN ONCE; then Neutral/held. Not Hand/MPU board.',event,out)
   if case=='loss' and self.action and t>=12:self.cue('reconnect','Reconnect Hand USB at Neutral, continue held for calibration; no K0 yet.',event,out)
   if case in ['loss','bridge-reset'] and self.action and t>=25:self.cue('held_recovery','While Hand held/Neutral: K0 ONCE only if faulted; do not release yet.' if s['icr_fault'] else 'Keep Hand held/Neutral; no K0. Must not resume.',event,out)
   if case in ['loss','bridge-reset'] and self.action and t>=35:
    if s['icr_fault']:raise RuntimeError('Recovery incomplete; stop before new press')
    self.cue('fresh','Release/Neutral2s → fresh press/hold Neutral1s → FORWARD briefly → release/Neutral.',event,out)
   sample_delay=event.get('sample_delay_bound_s')
   reset_budget=(440-((s['tick']-s.get('start_ms',s['tick']))&0xffffffff))/1000
   if case=='stm32-reset' and not self.reset_done and 'direction' in self.done and s['starts']>self.initial['starts'] and eligible_reset(s) and sample_delay is not None and reset_budget-sample_delay>0.100:
    self.reset_done=True;self.action=True;(out/'pre_reset.json').write_text(json.dumps(event,indent=2)+'\n')
    self.cue('actual_reset','Saving first record, requesting ONE real STM32 reset now; return Neutral/held, no K0 yet.',event,out)
    begin=time.monotonic();run(['-rst']);elapsed=time.monotonic()-begin
    self.events.append({'actual_STM32_reset_elapsed_s':elapsed,'sample_delay_bound_s':sample_delay,'remaining_440ms_at_last_target_sample':reset_budget,'sample_to_reset_completion_below_remaining_budget':sample_delay+elapsed<reset_budget,'coverage':'PARTIAL unless raw timing proves reset preceded monitor and post-reset trace returns safely'})
    dest=out/'stm32_after_reset.bin';run(['-u','0x08000000',self.image['bytes'],dest]);assert hw.sha(dest)==self.image['sha256']
    (out/'operator_events.json').write_text(json.dumps(self.events,indent=2)+'\n')
   if case=='stm32-reset' and self.reset_done and t>=20:self.cue('reset_recovery','Neutral/held: K0 ONCE only if faulted; otherwise no K0. Must not start.' if s['icr_fault'] else 'Neutral/held, no K0. Must not start.',event,out)
   if case=='stm32-reset' and self.reset_done and t>=30:
    if s['icr_fault']:raise RuntimeError('Post-reset recovery incomplete; stop')
    self.cue('reset_fresh','Release/Neutral2s → fresh press Neutral1s → FORWARD briefly → release/Neutral.',event,out)
   if case=='stm32-reset' and t>=10 and not self.reset_done:raise RuntimeError('Early RUNNING reset window not observed; PARTIAL, no reset/retry')
  self.previous=s

def flash_esp(board,port,v,out):
 rec=v['esp_builds'][board];files={Path(x['path']).name:x for x in rec['artifacts']};args=json.loads((R/files['flasher_args.json']['path']).read_text());logs=[]
 def run(tail):
  cmd=['bash','-c','source "$1/export.sh" >/dev/null && shift && exec python -m esptool "$@"','b2-policy-operator',str(Path.home()/'esp/esp-idf'),'--chip','esp32','--port',port,'--baud','460800',*map(str,tail)]
  at=datetime.datetime.now(datetime.timezone.utc).isoformat()
  try:
   p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=120);data=p.stdout;code=p.returncode
  except subprocess.TimeoutExpired as ex:data=ex.output or b'';code=124
  log=out/f'{board}_{len(logs)}.txt';log.write_bytes(data);logs.append({'argv':cmd,'at_utc':at,'exit_code':code,'log':log.name,'sha256':hw.sha(log)})
  (out/(board+'_flash.json')).write_text(json.dumps(logs,indent=2)+'\n');assert code==0,log
  return data.decode(errors='replace')
 observed=re.search(r'MAC:\s*([0-9a-fA-F:]{17})',run(['read_mac']));assert observed and observed[1].lower()==MACS[board],'Wrong ESP board; not flashed'
 assert set(map(lambda x:int(x,16),args['flash_files']))=={0x1000,0x8000,0x10000}
 parts=[]
 for offset,file in sorted(args['flash_files'].items(),key=lambda x:int(x[0],16)):
  parts += [offset,R/files[file.replace('/','__')]['path']]
 run(['write_flash',*args['write_flash_args'],*parts])
 for offset,file in args['flash_files'].items():
  expected=files[file.replace('/','__')];dest=out/(board+'_'+offset+'_readback.bin');run(['read_flash',offset,expected['bytes'],dest]);assert hw.sha(dest)==expected['sha256'],'Readback mismatch; stop'
 print(board+' flash/MAC/full readbacks PASS',flush=True)

def main():
 ap=argparse.ArgumentParser(description=__doc__);mode=ap.add_mutually_exclusive_group(required=True);mode.add_argument('--verify-local',action='store_true');mode.add_argument('--flash-all',action='store_true');mode.add_argument('--case',choices=['baseline','right','stops','loss','bridge-reset','stm32-reset'])
 ap.add_argument('--session',type=Path,default=ROOT_SESSION);ap.add_argument('--stlink',default='37FF71064E57343643E71443');ap.add_argument('--hand-port',default=PORTS['hand']);ap.add_argument('--bridge-port',default=PORTS['bridge']);ap.add_argument('--active-fixture-confirmed',action='store_true');a=ap.parse_args();v=load()
 if a.verify_local:print('PASS exact candidate hashes/configs; VM-OFF v3/88 words, production candidates only; no device access.');return
 if a.case in ['loss','bridge-reset'] and not a.active_fixture_confirmed:ap.error('Real sustained feedback/action arrangement must be confirmed; otherwise keep active case NOT RUN')
 a.session.mkdir(parents=True,exist_ok=True)
 if a.flash_all:
  out=Path(tempfile.mkdtemp(prefix='flash_',dir=a.session));old=sys.argv;flash_status='INCOMPLETE'
  try:
   sys.argv=['b2_hardware','--flash','--phase','vmoff','--manifest',str(M),'--session',str(out),'--stlink',a.stlink];hw.main()
   for board,port in [('hand',a.hand_port),('bridge',a.bridge_port)]:flash_esp(board,port,v,out)
   flash_status='FLASH AND FULL READBACK PASS'
  except BaseException as ex:flash_status='FAIL: '+str(ex);raise
  finally:
   sys.argv=old;(out/'result.json').write_text(json.dumps({'status':flash_status,'VM':'OFF','manifest_sha256':hw.sha(M)},indent=2)+'\n')
  print('Release/Neutral, allow Hand calibration6s; next baseline. Evidence:',out);return
 secs={'baseline':90,'right':25,'stops':40,'loss':55,'bridge-reset':50,'stm32-reset':45}[a.case]
 print('VM OFF. Single fixed cue sequence; no continuous terminal monitoring. Start released/Neutral. End released/Neutral.',flush=True)
 outer=Path(tempfile.mkdtemp(prefix=a.case+'_',dir=a.session));old=sys.argv;handler=Operator(a.case,next(x for x in v['profiles']['vmoff']['artifacts'] if x['path'].endswith('.bin')),a.active_fixture_confirmed);error=None
 try:
  sys.argv=['b2_hardware','--capture','--phase','vmoff','--manifest',str(M),'--session',str(outer),'--stlink',a.stlink,'--seconds',str(secs),'--interval','0.05','--allow-fault','1','2','4','--quiet'];hw.main(handler)
 except (Exception,KeyboardInterrupt) as ex:error=str(ex);print('STOP:',error)
 finally:
  sys.argv=old;captures=list(outer.glob('capture_*'));rows=[]
  if captures and (captures[0]/'snapshots.jsonl').exists():rows=[json.loads(x)['snapshot'] for x in (captures[0]/'snapshots.jsonl').read_text().splitlines()]
  assessment={'case':a.case,'error':error,'hardware_acceptance':'REQUIRES OFFLINE REVIEW + actual operator actions; no automatic full PASS','samples':len(rows),'physical_cause_fixed':False,'events':handler.events}
  if rows:
   assessment['delta']={k:rows[-1][k]-rows[0][k] for k in ['tick','rx_bytes','uart_errors','parse_errors','overflows','starts','generation','comm_soft','comm_resyncs','comm_hard']}
   assessment['policy_incident_observed']=assessment['delta']['comm_soft']>0
   assessment['right_mapping_observed']=any(s['command']==4 and s['drive_permit'] and s['target_right_millirpm']==-30000 and s['target_left_millirpm']==30000 for s in rows)
   assessment['STOP_limit']='PARTIAL if Monitor/INVALID/communication event preempted requested release/Neutral STOP; verify independent cause.'
   span=longest=0
   for previous,current in zip(rows,rows[1:]):
    if previous['icr_state']==current['icr_state']==1 and not previous['icr_fault'] and not current['icr_fault'] and (previous['session_hi'],previous['session_lo'])==(current['session_hi'],current['session_lo']):span+=max(0,current['tick']-previous['tick']);longest=max(longest,span)
    else:span=0
   assessment['longest_sampled_READY_ms']=longest
   assessment['reset_command_sent']=handler.reset_done
  (outer/'assessment.json').write_text(json.dumps(assessment,indent=2)+'\n');(outer/'operator_manifest.json').write_text(json.dumps({'manifest_sha256':hw.sha(M),'files':{str(p.relative_to(outer)):{'bytes':p.stat().st_size,'sha256':hw.sha(p)} for p in outer.rglob('*') if p.is_file()}},indent=2)+'\n')
  print('\aDONE: Hand released/Neutral. '+('STOP/review; no retry.' if error else 'Capture complete; return evidence for independent case verdicts.')+' Evidence: '+str(outer))
 if error:raise SystemExit(2)
if __name__=='__main__':main()
