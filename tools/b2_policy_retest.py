#!/usr/bin/env python3
"""Operator-only production-candidate VM-OFF retest. --verify-local is device-free.
No corrupted bytes or encoder values are injected. No hardware mode is run by Codex.
Explicit --flash-all programs all boards; --flash-esp-only skips STM32 entirely.
Explicit --flash-hand-only requires a manifest and never accesses STM32 or Bridge.
Explicit --flash-bridge-only requires retained Hand/STM32 provenance; no peer access.
Explicit --case stm32-reset requests one reset.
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
STM32_FLASH=ROOT_SESSION/'flash_7p9a8k1u/flash_qfdz19rl'
NEUTRAL_PREPARE_S=5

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

def fault_transition(previous,current):
 """A parser's last-error field is historical, not a latched-fault origin."""
 if not previous or previous['icr_fault'] or not current['icr_fault']:return None
 names={1:'LINK_TIMEOUT',2:'TRANSPORT',3:'EXHAUSTED',4:'MOTION'}
 return {'fault':current['icr_fault'],'name':names.get(current['icr_fault'],'UNKNOWN'),
         'from_tick':previous['tick'],'to_tick':current['tick'],
         'delta':{k:current.get(k,0)-previous.get(k,0) for k in ['uart_errors','parse_errors','overflows','recoveries','comm_soft','comm_resyncs','comm_hard','rx_bytes']},
         'last_parse_reason':current.get('parse_reason'),'last_parse_ms':current.get('parse_ms'),
         'origin':'Not uniquely recorded by snapshot v3; no parser-cause inference'}

def readiness_cue(s):
 if s['icr_fault']:
  return f"HARD FAULT {s['icr_fault']}: keep Dead-man RELEASED/Neutral. K0 ONCE (~0.5s) within12s, then WAIT. Do not press Dead-man."
 if s['icr_state']==1 and not s['authorized'] and not s['intent']:
  return 'READY: no K0 required. Keep Dead-man RELEASED/Neutral; WAIT for the separate press cue.'
 return 'WAIT: not READY, no hard fault. No K0 required. Keep Dead-man RELEASED at calibrated Neutral. Do not press Dead-man.'

class Operator:
 def __init__(self,case,image,fixture=False,recovery_window=3):self.case=case;self.image=image;self.fixture=fixture;self.recovery_window=recovery_window;self.done=set();self.events=[];self.initial=None;self.previous=None;self.reset_done=False;self.action=False;self.ready_seen=False;self.presses={}
 def cue(self,key,text,event,out):
  if key in self.done:return
  self.done.add(key);self.events.append({'cue':key,'text':text,'host_utc':event['host_utc'],'snapshot':event['snapshot']});(out/'operator_events.json').write_text(json.dumps(self.events,indent=2)+'\n');print('\a'+text,flush=True)
 def press(self,key,event,out):
  if key in self.done:return
  s=event['snapshot']
  if s['icr_fault'] or s['icr_state']!=1 or s['authorized'] or s['intent'] or s['command'] or s['drive_permit'] or s.get('comm_hold',0):raise RuntimeError('READY/released gate not met; STOP, do not press Dead-man or attempt extra K0')
  self.presses[key]=event
  self.cue(key,'PRESS DEAD-MAN NOW: press/hold at Neutral for at least5s; WAIT at Neutral until verified-intent direction cue.',event,out)
 def direction(self,key,press_key,text,event,out):
  if key in self.done:return
  press=self.presses.get(press_key)
  if press is None:raise RuntimeError('Missing released/Neutral press gate; stop before direction')
  if event['host_elapsed_s']-press['host_elapsed_s']<NEUTRAL_PREPARE_S:return
  s=event['snapshot'];before=press['snapshot']
  same_session=(s.get('session_hi'),s.get('session_lo'))==(before.get('session_hi'),before.get('session_lo'))
  seq_delta=(s.get('sequence',0)-before.get('sequence',0))&0xffffffff
  if not(same_session and 0<seq_delta<0x80000000 and s.get('rx_bytes',0)>before.get('rx_bytes',0) and s['intent'] and s['icr_state']==1 and not(s['icr_fault'] or s['authorized'] or s['command'] or s['drive_permit'] or s.get('comm_hold',0)) and s['starts']==before['starts']):raise RuntimeError('Fresh Neutral intent not verified after5s; RELEASE/Neutral and stop. No direction, K0 or retry')
  self.cue(key,'Fresh Neutral intent VERIFIED. '+text,event,out)
 def active_stop(self,key,press_key,text,event,out):
  if key in self.done:return
  s=event['snapshot'];p=self.previous or {}
  before=self.presses.get(press_key,{}).get('snapshot',{})
  if not(self.fixture and s['authorized'] and s['drive_permit'] and s['monitor_state']==2 and s['command']==1 and s['motion_state']==2 and s['pi_enabled_mask']==3 and not(s['icr_fault'] or s['faults'] or s.get('comm_hold',0)) and s['starts']>before.get('starts',s['starts']) and p.get('monitor_state')==2 and p.get('generation')==s.get('generation') and p.get('authorized')):raise RuntimeError('No sustained real-feedback RUNNING precondition: STOP coverage PARTIAL; no action/retry')
  self.cue(key,text,event,out)
 def __call__(self,event,out,run):
  s=event['snapshot'];t=event['host_elapsed_s'];case=self.case
  if self.initial is None:self.initial=s
  if case=='stops' and not self.fixture:raise RuntimeError('STOP requires a real-feedback arrangement; do not repeat the preempted solo test')
  if s['icr_state']==1 and not s['icr_fault']:self.ready_seen=True
  if case=='baseline' and (s['authorized'] or s['starts']!=self.initial['starts'] or s['intent']):raise RuntimeError('Unexpected authority during idle baseline')
  transition=fault_transition(self.previous,s)
  if transition:
   (out/'fault_transition.json').write_text(json.dumps(transition,indent=2)+'\n')
   expected_startup=case!='baseline' and s['icr_fault']==4 and s.get('faults')==8 and s.get('monitor_reason')==1 and s['starts']>self.initial['starts']
   if expected_startup and case=='stops':raise RuntimeError('Monitor/fault preempted STOP; mark PARTIAL, do not repeat')
   if not expected_startup:raise RuntimeError(f"New latched ICR {transition['name']} ({transition['fault']}); parser cause not established; preserve and stop")
  if self.previous and s['starts']>self.previous['starts'] and s['authorized'] and s['drive_permit']:
   self.cue('start_'+str(s['starts']),'START observed: real wheel feedback must already be arranged; this is not a STOP/loss/reset action cue.',event,out)
  if self.previous and s['comm_soft']>self.previous['comm_soft']:self.cue('soft_'+str(s['comm_soft']),'Recoverable communication incident: authority revoked; wait for fresh link, release/Neutral/new press. No K0 solely for this incident.',event,out)
  if case=='hand-functional':
   if t<112:
    cycle=int(t//28);at=t-cycle*28;label=['FORWARD roll−','BACKWARD roll+','LEFT pitch−','RIGHT pitch+'][cycle]
    key=str(cycle)
    if at>=2:self.cue('recover_'+key,readiness_cue(s),event,out)
    if at>=17:
     if 'press_'+key not in self.done:
      if s['rx_bytes']<=self.initial['rx_bytes']:raise RuntimeError('No RX progress; stop before gesture')
     self.press('press_'+key,event,out)
    if at>=22:self.direction('direction_'+key,'press_'+key,label+': tilt slowly, hold~1s, then release and Neutral until next cue.',event,out)
    if at>=25:self.cue('released_'+key,'Hand released/Neutral. Next direction has its own new press cycle.',event,out)
   self.previous=s;return
  # CLI gives15s for explicit recovery instead of the historical3s. Preserve
  # deterministic relative cues after the window; constructor default aids old fixtures.
  if case!='baseline' and t>=2:t=max(2,t-max(0,self.recovery_window-3))
  if case=='baseline':
   if t>=10:self.cue('recovery',readiness_cue(s),event,out)
   if t>=25 and not self.ready_seen:raise RuntimeError('No READY baseline after one recovery window; stop')
  else:
   if t>=2 and 'press' not in self.done:self.cue('pre_recovery',readiness_cue(s),event,out)
   if t>=5:
    self.press('press',event,out)
   directions={'forward':'FORWARD roll−','backward':'BACKWARD roll+','left':'LEFT pitch−','right':'RIGHT pitch+'}
   if t>=10:self.direction('direction','press',(directions[case]+': hold~1s, then release/Neutral.' if case in directions else 'FORWARD roll− now; keep held; follow next cue.'),event,out)
   if case=='stops':
    if t>=12:self.active_stop('release_stop','press','RELEASE NOW, keep FORWARD pose2s; feedback assistant stops wheels. Do not change pose yet.',event,out)
    if t>=14:self.cue('released_neutral','Keep Hand released; return Neutral and wait for next press cue.',event,out)
    if t>=21:self.press('press2',event,out)
    if t>=26:self.direction('direction2','press2','FORWARD roll− now; keep held until Neutral STOP cue.',event,out)
    if t>=28:self.active_stop('neutral_stop','press2','NEUTRAL NOW, keep Dead-man HELD; feedback assistant stops wheels. Keep held until next cue.',event,out)
    if t>=30:self.cue('noresume','Tilt FORWARD again while held for1s (must not resume), then release/Neutral.',event,out)
   if case in ['loss','bridge-reset'] and t>=12 and not self.action:
    if not self.fixture or not(s['authorized'] and s['drive_permit'] and s['monitor_state']==2 and not s['icr_fault'] and s['starts']>self.initial['starts']):raise RuntimeError('No sustained real-feedback RUNNING precondition: PARTIAL, no loss/reset action')
    self.action=True;self.cue('action','Unplug ONLY Hand logic USB; then Neutral/held.' if case=='loss' else 'Reset Bridge UART board EN ONCE; then Neutral/held. Not Hand/MPU board.',event,out)
   if case=='loss' and self.action and t>=15:self.cue('reconnect','Reconnect Hand USB at Neutral, continue held for calibration; no K0 yet.',event,out)
   if case in ['loss','bridge-reset'] and self.action and t>=28:self.cue('held_recovery','Held no-resume observation complete. Release/Neutral2s, then K0 ONCE only if faulted; remain released/Neutral.' if s['icr_fault'] else 'Held no-resume observation complete. Release/Neutral; no K0. Wait for fresh press cue.',event,out)
   if case in ['loss','bridge-reset'] and self.action and t>=38:self.press('fresh_press',event,out)
   if case in ['loss','bridge-reset'] and self.action and t>=43:self.direction('fresh_direction','fresh_press','FORWARD briefly, then release/Neutral.',event,out)
   sample_delay=event.get('sample_delay_bound_s')
   reset_budget=(440-((s['tick']-s.get('start_ms',s['tick']))&0xffffffff))/1000
   if case=='stm32-reset' and not self.reset_done and 'direction' in self.done and s['starts']>self.initial['starts'] and eligible_reset(s) and sample_delay is not None and reset_budget-sample_delay>0.100:
    self.reset_done=True;self.action=True;(out/'pre_reset.json').write_text(json.dumps(event,indent=2)+'\n')
    self.cue('actual_reset','Saving first record, requesting ONE real STM32 reset now; return Neutral/held, no K0 yet.',event,out)
    begin=time.monotonic();run(['-rst']);elapsed=time.monotonic()-begin
    self.events.append({'actual_STM32_reset_elapsed_s':elapsed,'sample_delay_bound_s':sample_delay,'remaining_440ms_at_last_target_sample':reset_budget,'sample_to_reset_completion_below_remaining_budget':sample_delay+elapsed<reset_budget,'coverage':'PARTIAL unless raw timing proves reset preceded monitor and post-reset trace returns safely'})
    dest=out/'stm32_after_reset.bin';run(['-u','0x08000000',self.image['bytes'],dest]);assert hw.sha(dest)==self.image['sha256']
    (out/'operator_events.json').write_text(json.dumps(self.events,indent=2)+'\n')
   if case=='stm32-reset' and self.reset_done and t>=23:self.cue('reset_recovery','Held no-resume observation complete. Release/Neutral2s, then K0 ONCE only if faulted; remain released/Neutral.' if s['icr_fault'] else 'Held no-resume observation complete. Release/Neutral, no K0. Wait for fresh press cue.',event,out)
   if case=='stm32-reset' and self.reset_done and t>=33:self.press('reset_fresh_press',event,out)
   if case=='stm32-reset' and self.reset_done and t>=38:self.direction('reset_fresh_direction','reset_fresh_press','FORWARD briefly, then release/Neutral.',event,out)
   if case=='stm32-reset' and t>=13 and not self.reset_done:raise RuntimeError('Early RUNNING reset window not observed; PARTIAL, no reset/retry')
  self.previous=s


DIRECTIONS={'forward':(1,30000,30000,'FORWARD: lower fingertips'),
            'backward':(2,-30000,-30000,'BACKWARD: raise fingertips'),
            'left':(3,30000,-30000,'LEFT: lower left hand edge'),
            'right':(4,-30000,30000,'RIGHT: lower right hand edge')}

def session(s):return s['session_hi'],s['session_lo']
def progressed(s,b):
 return session(s)==session(b) and 0<((s['sequence']-b['sequence'])&0xffffffff)<0x80000000 and s['rx_bytes']>b['rx_bytes']
def inhibited(s):
 return not any(s[k] for k in ['authorized','drive_permit','pi_enabled_mask','duty_right','duty_left','stby','ccr1','ccr2'])
def mapping_sample(s,case):
 cmd,right,left=DIRECTIONS[case][:3]
 return (s['initialized'] and s['feedback_valid'] and s['icr_state']==2 and not(s['icr_fault'] or s['faults'] or s['comm_hold'])
         and s['authorized']==s['drive_permit']==1 and s['pi_enabled_mask']==3 and s['intent']!=0
         and s['command']==cmd and s['motion_state']==cmd+1 and s['motion_reason']==2
         and (s['target_right_millirpm'],s['target_left_millirpm'])==(right,left)
         and hw.safe_snapshot(s,'vmoff',0xB2000003) is None)

class SingleDirection(Operator):
 """State-driven VM-OFF mapping only. No reset/flash, STOP or powered acceptance.
 Snapshot intent proves firmware-validated release/Neutral/new press, not raw GPIO.
 Each incident discards that proof. All waits are host windows, not safety timeouts.
 """
 def __init__(self,case,image):
  super().__init__(case,image)
  self.phase='WAIT_READY';self.since=None;self.anchor=None;self.press_ref=None;self.intent_ref=None
  self.retries=0;self.proof=None;self.ending=None;self.safe_since=None;self.k0_cued=False
 def change(self,phase,event):self.phase=phase;self.since=event['host_elapsed_s'];self.anchor=event['snapshot']
 def say(self,key,text,event,out):self.cue(str(self.retries)+'_'+key,text,event,out)
 def summary(self):
  return dict(phase=self.phase,retries=self.retries,mapping_proof=self.proof,ending=self.ending,
              windows_s={'READY':30,'Neutral_press':30,'gesture':15,'ending':30},
              limitation='Mapping only; snapshot cannot independently prove physical button release/Neutral or STOP cause. Operator must finish released/Neutral. No powered or STOP acceptance.')
 def __call__(self,event,out,run):
  s=event['snapshot'];t=event['host_elapsed_s']
  if self.phase=='DONE':return False
  if hw.safe_snapshot(s,'vmoff',0xB2000003) or not s['initialized'] or not s['feedback_valid']:
   raise RuntimeError('Unsafe profile/output/feedback; RELEASE/Neutral and stop')
  if self.initial is None:
   if not inhibited(s) or s['intent'] or s['command']:raise RuntimeError('Begin released/Neutral with no authority or cached intent')
   self.initial=s;self.change('WAIT_READY',event)
   self.say('wait','WAIT: RELEASE Dead-man and keep Neutral. Up to30s for READY; K0 only on explicit recovery cue.',event,out)
  p=self.previous
  if p and (s['tick']<p['tick'] or s['starts']<p['starts'] or s['generation']<p['generation'] or s['comm_soft']<p['comm_soft']):
   raise RuntimeError('Unexpected target reset/counter rollback; RELEASE/Neutral and stop')
  new_start=s['starts']!=self.initial['starts'] or s['generation']!=self.initial['generation']
  soft=p and (s['comm_soft']>p['comm_soft'] or (s['comm_hold'] and not p['comm_hold']))
  if soft and self.proof is None and not s['icr_fault'] and not s['faults']:
   if new_start or not inhibited(s):raise RuntimeError('Communication incident after START or without revocation: PARTIAL; RELEASE/Neutral, stop')
   if self.retries>=2:raise RuntimeError('Two recoverable retries exhausted; RELEASE/Neutral and stop')
   self.retries+=1;self.press_ref=self.intent_ref=None;self.change('WAIT_READY',event)
   self.say('retry','Recoverable incident BEFORE START. RELEASE/Neutral now. WAIT for READY then a NEW press for the SAME '+self.case.upper()+f'. Retry {self.retries}/2; no K0 solely for this incident.',event,out)
   # Do not accept READY on the incident snapshot itself.
   self.previous=s;return
  if self.phase!='WAIT_END' and new_start and self.phase!='WAIT_GESTURE':
   raise RuntimeError('Unexpected START before verified direction cue; RELEASE/Neutral and stop')
  limit=15 if self.phase=='WAIT_GESTURE' else 30
  if t-self.since>limit:raise RuntimeError(self.phase+' operator window expired; RELEASE/Neutral and stop; no reset/retry')
  if self.phase=='WAIT_READY':
   if not inhibited(s) or s['intent'] or s['command']:raise RuntimeError('Release/Neutral gate lost while waiting READY; stop')
   if session(s)!=session(self.anchor):self.anchor=s
   if s['icr_fault'] or s['faults']:
    # Only a pre-existing, explicitly recoverable fault may be cleared once.
    if self.k0_cued and p and p['icr_fault']==0:raise RuntimeError('New hard fault after recovery; preserve and stop')
    if s['icr_fault'] not in (1,2,4) or s['faults']&(1|32|64):raise RuntimeError('Fault requires review; no K0/reset loop')
    if not self.k0_cued and s['stationary_ms']>=200 and progressed(s,self.anchor):
     self.say('k0','HARD FAULT: keep RELEASED/Neutral. K0 ONCE (~0.5s), then WAIT; do not press Dead-man yet. READY gate expires after30s.',event,out);self.k0_cued=True
   elif s['icr_state']==1 and not s['comm_hold'] and progressed(s,self.anchor):
    self.press_ref=s;self.change('WAIT_PRESS',event)
    self.say('press','READY: no K0. PRESS DEAD-MAN at Neutral and HOLD. Up to30s; allow at least5s preparation and stay Neutral until the verified-intent direction cue.',event,out)
  elif self.phase=='WAIT_PRESS':
   if s['icr_fault'] or s['faults']:raise RuntimeError('New hard fault; RELEASE/Neutral, preserve and stop')
   if session(s)!=session(self.press_ref):raise RuntimeError('Session changed without a recoverable incident; RELEASE/Neutral and stop')
   if not inhibited(s) or s['command']:raise RuntimeError('Unexpected motion before direction cue; RELEASE/Neutral and stop')
   if t-self.since>=NEUTRAL_PREPARE_S and s['intent'] and not s['comm_hold'] and s['icr_state']==1 and progressed(s,self.press_ref):
    self.intent_ref=s;self.change('WAIT_GESTURE',event)
    self.say('direction','Fresh Neutral intent VERIFIED. '+DIRECTIONS[self.case][3]+'. Up to15s to tilt naturally; keep held until RELEASE cue. No other direction.',event,out)
  elif self.phase=='WAIT_GESTURE':
   if s['icr_fault'] or s['faults']:raise RuntimeError('Fault preempted mapping evidence; PARTIAL. RELEASE/Neutral and stop')
   if session(s)!=session(self.intent_ref) or s['intent']!=self.intent_ref['intent'] or s['comm_hold']:
    raise RuntimeError('Fresh intent/session lost; RELEASE/Neutral and stop')
   if s['command'] not in (0,DIRECTIONS[self.case][0]):raise RuntimeError('Wrong direction command; RELEASE/Neutral and stop')
   if new_start:
    if (s['starts']!=self.initial['starts']+1 or s['generation']!=self.initial['generation']+1
        or s['request']!=self.press_ref['request']+1 or not progressed(s,self.intent_ref)
        or not mapping_sample(s,self.case)):
     raise RuntimeError('START without coherent requested mapping/targets proof; PARTIAL. RELEASE/Neutral and stop')
    self.proof=event;self.change('WAIT_END',event)
    self.say('release','START + correct wheel targets SAVED. RELEASE Dead-man and return Neutral now; keep released until DONE. No K0 or another direction.',event,out)
  elif self.phase=='WAIT_END':
   goal=self.proof['snapshot']
   if s['starts']!=goal['starts'] or s['generation']!=goal['generation']:raise RuntimeError('Additional START after mapping proof; RELEASE/Neutral and stop')
   expected_startup=(s['icr_fault']==4 and s['faults']==8 and s['monitor_reason']==1 and s['start_ms']==goal['start_ms'])
   if (s['icr_fault'] or s['faults']) and not expected_startup:raise RuntimeError('New unexpected fault after mapping; preserve and stop')
   if inhibited(s) and not s['command'] and not s['intent'] and s['rx_bytes']>goal['rx_bytes']:
    if self.safe_since is None:self.safe_since=t
    if t-self.safe_since>=1 and t-self.since>=2:
     self.ending=event;self.phase='DONE'
     self.say('done','DONE: safe inhibited ending SAVED. Keep Hand RELEASED/Neutral. Mapping evidence requires offline review; this is not a STOP test.',event,out)
     self.previous=s;return False
   else:self.safe_since=None
  self.previous=s

def positive_int(text):
 value=int(text)
 if value<=0:raise argparse.ArgumentTypeError('Must be a positive integer')
 return value

def previous_stm32_flash(v,manifest=M,directory=None):
 """Offline reference only; this never connects to or verifies a live board."""
 directory=STM32_FLASH if directory is None else directory
 path=directory/'manifest.json';saved=json.loads(path.read_text())
 image=next(x for x in v['profiles']['vmoff']['artifacts'] if x['path'].endswith('.bin'))
 assert saved['status']=='FLASH/VERIFY/READBACK PASS' and saved['mode']=='flash' and saved['phase']=='vmoff','Prior STM32 flash did not pass'
 assert saved['started_manifest_sha256']==hw.sha(manifest),'Prior STM32 candidate differs'
 assert saved['firmware_identity']=={k:image[k] for k in ('bytes','sha256')},'Prior STM32 image differs'
 for name,rec in saved['files'].items():
  file=directory/name
  assert file.stat().st_size==rec['bytes'] and hw.sha(file)==rec['sha256'],'Prior STM32 evidence changed: '+name
 assert saved['files']['stm32_readback.bin']==saved['firmware_identity'],'Prior STM32 readback differs'
 return {'manifest':str(path.resolve().relative_to(R)) if R in path.resolve().parents else str(path.resolve()),'sha256':hw.sha(path),'firmware_identity':saved['firmware_identity'],'scope':'Prior flash/readback only; STM32 NOT accessed or reprogrammed in this ESP-only session. Combined hardware acceptance requires both sessions and subsequent baseline.'}

def retained_peers(v):
 """Candidate provenance only. Never contacts either unchanged peer."""
 proof=v.get('retained_peers')
 if proof:
  path=R/proof['parent_manifest'];assert hw.sha(path)==proof['parent_manifest_sha256'],'Retained parent manifest changed'
  parent=load(path)
  assert v['profiles']==parent['profiles'],'STM32 candidates changed in peer-only update'
  if proof.get('update')=='bridge-only':
   assert v['esp_builds']['hand']==parent['esp_builds']['hand'],'Hand candidate changed in Bridge-only update'
  else:assert v['esp_builds']['bridge']==parent['esp_builds']['bridge'],'Bridge candidate changed in Hand-only update'
 return {'parent':proof,'STM32_profiles':v['profiles'],
         **({'Hand':v['esp_builds']['hand']} if proof and proof.get('update')=='bridge-only' else {'Bridge':v['esp_builds']['bridge']}),
         'scope':'Candidate hashes/provenance verified locally; neither peer accessed/reset/reprogrammed. Prior physical readbacks remain historical evidence, not a new live verification.'}

def flash_esp(board,port,v,out,baud=460800,timeout=120,read_chunk=None):
 rec=v['esp_builds'][board];files={Path(x['path']).name:x for x in rec['artifacts']};args=json.loads((R/files['flasher_args.json']['path']).read_text());logs=[]
 def run(tail):
  cmd=['bash','-c','source "$1/export.sh" >/dev/null && shift && exec python -m esptool "$@"','b2-policy-operator',str(Path.home()/'esp/esp-idf'),'--chip','esp32','--port',port,'--baud',str(baud),*map(str,tail)]
  at=datetime.datetime.now(datetime.timezone.utc).isoformat();started=time.monotonic()
  try:
   p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=timeout);data=p.stdout;code=p.returncode
  except subprocess.TimeoutExpired as ex:data=ex.output or b'';code=124
  except OSError as ex:data=str(ex).encode();code=127
  except KeyboardInterrupt:data=b'Interrupted by operator\n';code=130
  log=out/f'{board}_{len(logs)}.txt';log.write_bytes(data);logs.append({'argv':cmd,'at_utc':at,'elapsed_s':time.monotonic()-started,'timeout_s':timeout,'exit_code':code,'log':log.name,'sha256':hw.sha(log)})
  (out/(board+'_flash.json')).write_text(json.dumps(logs,indent=2)+'\n')
  if code:raise RuntimeError(f'ESP {board} command failed ({code}); stop. Evidence: {log}')
  return data.decode(errors='replace')
 observed=re.search(r'MAC:\s*([0-9a-fA-F:]{17})',run(['read_mac']));assert observed and observed[1].lower()==MACS[board],'Wrong ESP board; not flashed'
 assert set(map(lambda x:int(x,16),args['flash_files']))=={0x1000,0x8000,0x10000}
 parts=[]
 for offset,file in sorted(args['flash_files'].items(),key=lambda x:int(x[0],16)):
  parts += [offset,R/files[file.replace('/','__')]['path']]
 run(['write_flash',*args['write_flash_args'],*parts])
 for offset,file in args['flash_files'].items():
  expected=files[file.replace('/','__')];dest=out/(board+'_'+offset+'_readback.bin')
  if read_chunk is None:run(['read_flash',offset,expected['bytes'],dest])
  else:
   with dest.open('xb') as joined:
    for at in range(0,expected['bytes'],read_chunk):
     length=min(read_chunk,expected['bytes']-at);part=out/f'{board}_{offset}_chunk_{at:08x}.bin'
     run(['read_flash',hex(int(offset,16)+at),length,part]);assert part.stat().st_size==length,'Short chunk; stop'
     joined.write(part.read_bytes())
  assert dest.stat().st_size==expected['bytes'] and hw.sha(dest)==expected['sha256'],'Readback mismatch; stop'
 print(board+' flash/MAC/full readbacks PASS',flush=True)

def main():
 ap=argparse.ArgumentParser(description=__doc__);mode=ap.add_mutually_exclusive_group(required=True);mode.add_argument('--verify-local',action='store_true');mode.add_argument('--flash-all',action='store_true');mode.add_argument('--flash-esp-only',action='store_true',help='Flash Hand/Bridge only; reference the preserved STM32 flash evidence, no STM32 access');mode.add_argument('--flash-hand-only',action='store_true',help='MAC/flash/full readback of Hand only; requires explicit --manifest, no STM32/Bridge access');mode.add_argument('--flash-bridge-only',action='store_true',help='MAC/flash/full readback of Bridge only; explicit manifest with retained Hand/STM32 provenance required');mode.add_argument('--resume-hand-readback',action='store_true',help='Read-only Hand resume; no flash/erase/peer operations');mode.add_argument('--case',choices=['baseline','hand-functional','forward','backward','left','right','stops','loss','bridge-reset','stm32-reset'])
 ap.add_argument('--readback-from',type=Path,help='Original Hand-only write evidence or a prior readback-resume directory')
 ap.add_argument('--recovery-window',type=positive_int,default=15,help='Seconds between recovery cue and press gate (minimum15 for CLI)')
 ap.add_argument('--esp-baud',type=positive_int,default=460800,help='ESP esptool baud for MAC/write/readback (default: 460800)')
 ap.add_argument('--esp-timeout',type=positive_int,default=120,help='Positive bounded seconds per ESP subprocess (default: 120)')
 ap.add_argument('--esp-read-chunk',type=positive_int,help='Optional bounded readback chunk size in bytes; concatenated full SHA256 remains mandatory')
 ap.add_argument('--stm32-flash-evidence',type=Path,help='Explicit prior STM32 flash directory for ESP-only recovery; candidate/readback hashes must match')
 ap.add_argument('--manifest',type=Path,default=M,help='Explicit production candidate manifest; defaults to the original Policy C set')
 ap.add_argument('--session',type=Path,default=ROOT_SESSION);ap.add_argument('--stlink',default='37FF71064E57343643E71443');ap.add_argument('--hand-port',default=PORTS['hand']);ap.add_argument('--bridge-port',default=PORTS['bridge']);ap.add_argument('--active-fixture-confirmed',action='store_true');a=ap.parse_args()
 if a.case=='hand-functional':ap.error('Retired fixed114s timeline; use ONE independent --case forward/backward/left/right')
 if not 15<=a.recovery_window<=30:ap.error('Recovery window must be15..30s; do not require hurried K0')
 if (a.flash_hand_only or a.flash_bridge_only or a.resume_hand_readback) and not any(x=='--manifest' or x.startswith('--manifest=') for x in sys.argv[1:]):ap.error('Peer-only requires explicit --manifest; do not silently select an older default candidate')
 if a.resume_hand_readback and (a.readback_from is None or (a.esp_read_chunk is not None and a.esp_read_chunk>32768)):ap.error('Readback resume requires --readback-from and chunks at most32768 bytes')
 if a.readback_from and not a.resume_hand_readback:ap.error('--readback-from requires --resume-hand-readback')
 v=load(a.manifest)
 if a.verify_local:print('PASS exact candidate hashes/configs; VM-OFF v3/88 words, production candidates only; no device access.');return
 if a.flash_bridge_only and v.get('retained_peers',{}).get('update')!='bridge-only':ap.error('Bridge-only manifest must explicitly retain exact Hand/STM32 candidates')
 if a.resume_hand_readback:
  from hand_readback_resume import resume
  retained_peers(v)
  baud=a.esp_baud if any(x=='--esp-baud' or x.startswith('--esp-baud=') for x in sys.argv[1:]) else 38400
  resume(v,a.manifest,a.readback_from,a.session,a.hand_port,MACS['hand'],baud,a.esp_timeout,a.esp_read_chunk or 32768);return
 if a.case in ['stops','loss','bridge-reset'] and not a.active_fixture_confirmed:ap.error('Real sustained feedback/action arrangement must be confirmed; otherwise keep active case NOT RUN; do not repeat preempted STOP attempts')
 a.session.mkdir(parents=True,exist_ok=True)
 if a.flash_all or a.flash_esp_only or a.flash_hand_only or a.flash_bridge_only:
  out=Path(tempfile.mkdtemp(prefix='flash_bridge_' if a.flash_bridge_only else 'flash_hand_' if a.flash_hand_only else 'flash_esp_' if a.flash_esp_only else 'flash_',dir=a.session));old=sys.argv;flash_status='INCOMPLETE';reference=None;peer_reference=None;completed=[];started=datetime.datetime.now(datetime.timezone.utc).isoformat()
  try:
   if a.flash_hand_only or a.flash_bridge_only:peer_reference=retained_peers(v)
   elif a.flash_esp_only:reference=previous_stm32_flash(v,a.manifest,a.stm32_flash_evidence)
   else:
    sys.argv=['b2_hardware','--flash','--phase','vmoff','--manifest',str(a.manifest),'--session',str(out),'--stlink',a.stlink];hw.main()
   for board,port in ([('bridge',a.bridge_port)] if a.flash_bridge_only else [('hand',a.hand_port)] if a.flash_hand_only else [('hand',a.hand_port),('bridge',a.bridge_port)]):
    flash_esp(board,port,v,out,a.esp_baud,a.esp_timeout,a.esp_read_chunk);completed.append(board)
   flash_status='BRIDGE MAC/FLASH/FULL READBACK PASS' if a.flash_bridge_only else 'HAND MAC/FLASH/FULL READBACK PASS' if a.flash_hand_only else 'ESP FLASH AND FULL READBACK PASS' if a.flash_esp_only else 'FLASH AND FULL READBACK PASS'
  except BaseException as ex:flash_status='FAIL: '+str(ex);raise
  finally:
   sys.argv=old;(out/'result.json').write_text(json.dumps({'status':flash_status,'VM':'OFF','mode':'flash-bridge-only' if a.flash_bridge_only else 'flash-hand-only' if a.flash_hand_only else 'flash-esp-only' if a.flash_esp_only else 'flash-all','started_utc':started,'ended_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'manifest_sha256':hw.sha(a.manifest),'esp_baud':a.esp_baud,'esp_timeout_s':a.esp_timeout,'esp_read_chunk':a.esp_read_chunk,'completed_esp':completed,'previous_stm32_flash':reference,'retained_peers':peer_reference},indent=2)+'\n')
  print('Release/Neutral; Bridge settle6s, Hand/STM32 unchanged; next live VM-OFF gate. Evidence:' if a.flash_bridge_only else 'Release/Neutral, allow Hand calibration'+('8s' if a.flash_hand_only else '6s')+'; next baseline. Evidence:',out);return
 secs={'baseline':30,'hand-functional':114,'forward':28,'backward':28,'left':28,'right':28,'stops':43,'loss':58,'bridge-reset':53,'stm32-reset':48}[a.case]
 if a.case in DIRECTIONS:secs=270
 elif a.case not in ['baseline','hand-functional']:secs+=a.recovery_window-3
 print('VM OFF. '+('State-driven SINGLE direction: WAIT → PRESS Neutral → verified intent → TILT → RELEASE → DONE. Host windows30/30/15/30s; at most2 recoverable retries.' if a.case in DIRECTIONS else 'Legacy independent safety case; follow its runbook.')+' Start/end released/Neutral.',flush=True)
 outer=Path(tempfile.mkdtemp(prefix=a.case+'_',dir=a.session));old=sys.argv;handler=Operator(a.case,next(x for x in v['profiles']['vmoff']['artifacts'] if x['path'].endswith('.bin')),a.active_fixture_confirmed,a.recovery_window);error=None
 if a.case in DIRECTIONS:handler=SingleDirection(a.case,handler.image)
 try:
  sys.argv=['b2_hardware','--capture','--phase','vmoff','--manifest',str(a.manifest),'--session',str(outer),'--stlink',a.stlink,'--seconds',str(secs),'--interval','0.05','--allow-fault','1','2','4','--quiet'];hw.main(handler)
  if isinstance(handler,SingleDirection) and handler.phase!='DONE':raise RuntimeError('Incomplete single-direction sequence; RELEASE/Neutral, preserve and stop')
 except (Exception,KeyboardInterrupt) as ex:error=str(ex);print('STOP:',error)
 finally:
  sys.argv=old;captures=list(outer.glob('capture_*'));rows=[]
  if captures and (captures[0]/'snapshots.jsonl').exists():rows=[json.loads(x)['snapshot'] for x in (captures[0]/'snapshots.jsonl').read_text().splitlines()]
  assessment={'case':a.case,'error':error,'hardware_acceptance':'REQUIRES OFFLINE REVIEW + actual operator actions; no automatic full PASS','samples':len(rows),'physical_cause_fixed':False,'real_feedback_arrangement_attested':a.active_fixture_confirmed,'minimum_neutral_press_s':NEUTRAL_PREPARE_S,'recovery_window_s':a.recovery_window,'events':handler.events}
  if isinstance(handler,SingleDirection):
   assessment.update(single_direction=handler.summary(),minimum_neutral_press_s=NEUTRAL_PREPARE_S,recovery_window_s=30)
  if rows:
   assessment['delta']={k:rows[-1][k]-rows[0][k] for k in ['tick','rx_bytes','uart_errors','parse_errors','overflows','starts','generation','comm_soft','comm_resyncs','comm_hard']}
   assessment['policy_incident_observed']=assessment['delta']['comm_soft']>0
   assessment['right_mapping_observed']=any(s['command']==4 and s['drive_permit'] and s['target_right_millirpm']==-30000 and s['target_left_millirpm']==30000 for s in rows)
   assessment['direction_mapping_observed']={name:any(s['command']==cmd and s['drive_permit'] and s['target_right_millirpm']==right and s['target_left_millirpm']==left for s in rows) for name,cmd,right,left in [('FORWARD',1,30000,30000),('BACKWARD',2,-30000,-30000),('LEFT',3,30000,-30000),('RIGHT',4,-30000,30000)]}
   assessment['STOP_limit']='PARTIAL if Monitor/INVALID/communication event preempted requested release/Neutral STOP; verify independent cause.'
   span=longest=0
   for previous,current in zip(rows,rows[1:]):
    if previous['icr_state']==current['icr_state']==1 and not previous['icr_fault'] and not current['icr_fault'] and (previous['session_hi'],previous['session_lo'])==(current['session_hi'],current['session_lo']):span+=max(0,current['tick']-previous['tick']);longest=max(longest,span)
    else:span=0
   assessment['longest_sampled_READY_ms']=longest
   assessment['reset_command_sent']=handler.reset_done
  (outer/'assessment.json').write_text(json.dumps(assessment,indent=2)+'\n');(outer/'operator_manifest.json').write_text(json.dumps({'manifest_sha256':hw.sha(a.manifest),'files':{str(p.relative_to(outer)):{'bytes':p.stat().st_size,'sha256':hw.sha(p)} for p in outer.rglob('*') if p.is_file()}},indent=2)+'\n')
  print('\aDONE: Hand released/Neutral. '+('STOP/review; no retry.' if error else 'Capture complete; return evidence for independent case verdicts.')+' Evidence: '+str(outer))
 if error:raise SystemExit(2)
if __name__=='__main__':main()
