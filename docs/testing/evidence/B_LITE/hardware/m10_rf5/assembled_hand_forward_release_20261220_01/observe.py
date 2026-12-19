"""PROPOSED one raised-wheel HAND Forward/release trial. Operator controls VM.
Read-only observer except existing snapshot-request RAM word. No serial, MODE,
UDP, START/STOP injection, reset, flash or automatic restart. Electrical review
and separate operator powered approval must precede execution.
"""
from pathlib import Path
import signal,sys,time
R=Path('/home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01')
sys.path.insert(0,str(R/'tools'))
import m10_rf5_operator as o
import m10_independent_operator as ids

OFF=('authorized','drive_permit','stby','ccr1','ccr2','pi_enabled_mask')
HARD=('comm_hard','uart_errors','parse_errors','overflows')
def off(s):return bool(s['output_inhibited'] and not any(s[k] for k in OFF))
def delta(a,b):return (a-b)&0xffffffff
def fresh(row):
 s=row['snapshot'];d=row['diagnostics']
 return bool(d['accepted_live'] and not s['comm_hold'] and delta(s['tick'],d['accepted_rx_at'])<200 and delta(s['tick'],d['accepted_beacon'])<160)
def guard(row,base,allowed):
 s=row['snapshot'];d=row['diagnostics'];b=base['snapshot']
 o.need(0<=row['monotonic_s']-row['requested_monotonic_s']<=1,'Snapshot delivery stale; release and cut VM')
 o.need(s['version']==0xB2000003 and s['profile']==2 and s['initialized'] and d['version']==0xB2D20002 and s['ack']==d['ack'] and s['tick']==d['tick'],'Snapshot/companion mismatch')
 o.need(d['selected']==1 and not s['faults'] and not s['icr_fault'],'Wrong mode or actual fault; cut VM')
 o.need(all(s[n]==b[n] for n in HARD),'New UART/parser/integrity error; cut VM')
 o.need(s['comm_soft']==b['comm_soft'] and fresh(row),'New communication interruption/proof expiry; cut VM')
 backend=delta(s['starts'],b['starts']);icr=delta(s['icr_starts'],b['icr_starts'])
 o.need(icr<=allowed and backend<=allowed,'Unexpected/repeated START; cut VM')
 o.need(delta(s['generation'],b['generation'])==backend,'Backend START/generation mismatch')
 o.need(s['ccr1']<=160 and s['ccr2']<=160 and abs(s['duty_right'])<=200 and abs(s['duty_left'])<=200,'PWM/duty cap exceeded')
 powered=any(s[n] for n in ('stby','ccr1','ccr2','pi_enabled_mask'))
 o.need(not powered or (icr==backend==1 and s['authorized'] and s['drive_permit'] and s['pi_enabled_mask']==3),'Output authority mismatch')
 if s['authorized']:o.need(icr==1 and s['command']==1,'Unexpected command/source')
 # An accepted ICR START may precede backend begin. Do not apply target guards
 # to an off/transition frame, or require observing the brief press-Neutral frame.
 if s['drive_permit']:
  o.need(s['command']==1 and s['motion_state']==2 and s['target_right_millirpm']==s['target_left_millirpm']==30000,'Wrong active Forward targets; expected +30000/+30000')
 o.need(s['feedback_valid'],'Feedback invalid; cut VM')
 return icr,backend

class Trial:
 def __init__(self,p,io,clock):
  self.p=p;self.io=io;self.clock=clock;self.rows=[];self.allowed=0
  b=o.load(ids.MANIFEST)['boards']['stm32'];session=type('S',(),dict(p=p,pins=dict(snapshot=b['snapshot'],diagnostics=b['hand_diagnostics'])))()
  self.reader=io.snapshot_reader(session,'boot');self.base=None
 def sample(self):
  row=self.reader();o.append(self.p/'capture/boot/snapshots.jsonl',row)
  if self.base is None:self.base=row
  self.rows.append(row);guard(row,self.base,self.allowed);return row
 def released(self,row):
  s=row['snapshot'];d=row['diagnostics'];o.need(off(s) and d['released'] and d['flags']==1 and not d['command'] and s['stationary_ms']>=200,'Need released valid HAND/output-off/stationary state')
 def idle(self,seconds):
  start=self.clock()
  while self.clock()-start<seconds:self.released(self.sample());self.io.sleep(.02)
 def drain(self):
  while self.io.input_line() is not None:pass # Keyboard only, never serial flush.
 def enter(self,text,monitor=True):
  self.drain();print(text,flush=True);end=self.clock()+120
  while self.clock()<end:
   if monitor:self.released(self.sample())
   answer=self.io.input_line()
   if answer=='':return
   if answer is not None:
    o.need(answer.upper()!='ABORT','Explicit operator abort')
    print('Chi Enter de xac nhan, hoac ABORT. Chua gui lenh chuyen dong.',flush=True)
   self.io.sleep(.05)
  raise o.CampaignAbort('Operator confirmation120s expired; no assumed authorization')

def run(p,io=None,clock=time.monotonic):
 pin=o.load(p/'preparation.json')
 for n,h in pin['files'].items():o.need(o.sha(R/n)==h,'Pinned dependency changed: '+n)
 ids.references();o.need(not (p/'run.once').exists(),'Trial already used; no repeat')
 o.once(p/'run.once');io=io or o.IO();trial=None;code=1;error=None;report=None
 def alarm(*_):raise TimeoutError('240s host observation budget')
 previous=signal.signal(signal.SIGALRM,alarm);signal.alarm(240)
 try:
  trial=Trial(p,io,clock);trial.idle(2)
  trial.enter('VERIFIED — HAND released/fresh/output-off. CHI SAU KHI DA DUYET NGUON: cutoff OFF, noi VM, bat cutoff ON; khong duoc twitch. Enter khi powered-idle on dinh; ABORT neu bat thuong.')
  o.save(p/'powered_idle_operator_receipt.json',dict(utc=o.UTC(),scope='Operator confirms reviewed electrical/fixture/cutoff readiness and powered idle; no fabricated voltage values'))
  trial.idle(1);trial.drain();trial.allowed=1
  print('ACTION — Hand Neutral, NHAN GIU DEADMAN, roi nghieng FORWARD. NHA NUT NGAY KHI THAY HAI BANH QUAY (giu tu the nghieng). KHONG NHAN LAN HAI. Neu khong dung/huong sai: CAT VM NGAY.',flush=True)
  end=clock()+30;started=None;neutral_seen=False;stopped=None
  while clock()<end:
   row=trial.sample();s=row['snapshot'];d=row['diagnostics'];icr=delta(s['icr_starts'],trial.base['snapshot']['icr_starts'])
   if d['control'] and d['neutral'] and not neutral_seen:neutral_seen=True;print('VERIFIED — central da nhan nhan nut o Neutral; co the nghieng FORWARD.',flush=True)
   if icr and started is None:started=clock();print('START observed — NHA DEADMAN NGAY; KHONG DOI LIMIT. Cutoff san sang.',flush=True)
   if started is not None:
    if off(s) and d['stop_source']==1 and d['stop_at']!=trial.base['diagnostics']['stop_at']:
     stopped=row;o.save(p/'first_off_after_Hand_STOP.json',row);break
    o.need(clock()-started<3,'Short trial window exceeded; RELEASE and CUT VM now')
   io.sleep(.02)
  o.need(stopped is not None,'No independently observed Hand STOP in action window; cut VM, no retry')
  print('VERIFIED — Hand STOP/output-off. Giu nut tha, khong khoi dong lai; cho banh dung.',flush=True)
  tail_start=clock();end=clock()+10
  while clock()<end:
   row=trial.sample();s=row['snapshot'];o.need(off(s),'Output restarted after STOP; cut VM')
   if clock()-tail_start>=2 and s['stationary_ms']>=200:break
   io.sleep(.02)
  else:raise o.CampaignAbort('Output-off tail did not settle; cut VM')
  trial.drain();print('ACTION — CAT cutoff OFF VA RUT VM. Khi ca2 banh da quay Forward dung va dung sau nha nut khi VM con ON: Enter. Neu khong, go FAIL. Khong can giu Hand luc go.',flush=True)
  end=clock()+120
  while clock()<end:
   answer=io.input_line()
   if answer is not None:
    if answer in ('','FAIL'):report=dict(utc=o.UTC(),motors_forward_and_release_stop=answer=='',VM_physically_disconnected_attested=True,physical_VM_edge_time=None);o.save(p/'operator_report.json',report);break
    print('Enter = dung; FAIL = khong. VM phai da cat/roi.',flush=True)
   # Closure still observes starts/output. A later incident stays in raw result;
   # it never invalidates an earlier independent observation by rewriting it.
   row=trial.sample();o.need(off(row['snapshot']),'Output during closure');io.sleep(.02)
  o.need(report is not None,'Final operator receipt incomplete')
  code=0
 except BaseException as exc:
  error=type(exc).__name__+': '+str(exc);code=130 if isinstance(exc,KeyboardInterrupt) else 1
  print('ABORT — NHA DEADMAN, CAT cutoff OFF VA RUT VM NGAY. Khong K0/reset/thu lai. '+error,flush=True)
 finally:
  signal.alarm(0);signal.signal(signal.SIGALRM,previous)
  rows=trial.rows if trial else [];result=dict(utc=o.UTC(),classification='OBSERVATION_COMPLETE; OFFLINE REVIEW REQUIRED' if code==0 else 'ABORT/INCOMPLETE',actual_exit=code,error=error,samples=len(rows),planned_STARTs=1,operator_report=report,software_motion_or_STOP_commands=0,serial_opens=0,hardware_execution='OPERATOR ONLY',limits_unchanged=pin['deployed_limits'])
  if rows:
   a=rows[0]['snapshot'];s=rows[-1]['snapshot'];result['deltas']={n:delta(s[n],a[n]) for n in ['starts','icr_starts','generation','icr_stops','comm_soft','comm_resyncs','comm_hard','uart_errors','parse_errors','overflows']};result['last']=rows[-1]
  o.save(p/'result.json',result);o.save(p/'inventory.json',{str(f.relative_to(p)):o.sha(f) for f in p.rglob('*') if f.is_file() and f.name!='inventory.json'})
 print('Evidence: '+str(p)+'; review truoc huong khac/ground.',flush=True);return code

if __name__=='__main__':raise SystemExit(run(Path(__file__).resolve().parent))
