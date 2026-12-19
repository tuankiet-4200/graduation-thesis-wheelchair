"""One operator Hand-only USB off>=5s/on; no automatic reset or control commands.
Reuses existing tolerant10s RX, deployed identities and HOTPLUG snapshots/RAM.
USB wait budgets concern non-actuating operator orchestration, not runtime safety.
"""
from pathlib import Path
import importlib.util,os,signal,time
R=Path('/home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01')
OLD=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/assembled_hand_debug_20261220_01/debug.py'
spec=importlib.util.spec_from_file_location('retained_usb_debug',OLD);debug=importlib.util.module_from_spec(spec);spec.loader.exec_module(debug)
o=debug.o

class System:
 def now(self):return time.monotonic()
 def sleep(self,n):time.sleep(n)
 def node(self,role):
  p=Path(o.PORTS[role])
  try:
   target=p.resolve(strict=True);s=target.stat();return dict(path=str(target),inode=s.st_ino,rdev=s.st_rdev)
  except FileNotFoundError:return None
 def preflight(self,role):return debug.base.deploy.Hardware().preflight(role)
 def hand_access_ready(self):return os.access(o.PORTS['hand'],os.R_OK|os.W_OK)

def cycle(p,hw,bridge):
 def check_bridge():o.need(hw.node('bridge')==bridge,'Bridge USB disappeared/changed; stop, keep VM off')
 def event(name,**extra):o.append(p/'usb_events.jsonl',dict(utc=o.UTC(),monotonic_s=hw.now(),event=name,**extra))
 def wait(want_present):
  deadline=hw.now()+60
  while bool(hw.node('hand'))!=want_present:
   check_bridge();o.need(hw.now()<deadline,'Hand USB unplug/reconnect60s operator wait expired; no retry');hw.sleep(.1)
  check_bridge()
 o.need(hw.node('hand') is not None,'Hand must initially remain connected until ACTION cue')
 check_bridge()
 event('ACTION_UNPLUG_HAND_ONLY');print('ACTION — RUT USB HAND O DAU LAPTOP. KHONG RUT BRIDGE/STM32. Giu MPU yen, tha deadman.',flush=True)
 wait(False);off=hw.now();event('HAND_DISCONNECTED');print('WAIT — da thay Hand roi USB; dang dem5giay. CHUA CAM LAI.',flush=True)
 while hw.now()-off<5:
  check_bridge();o.need(hw.node('hand') is None,'Hand reconnected before5s; preserve, no second cycle');hw.sleep(min(.1,5-(hw.now()-off)))
 event('ACTION_RECONNECT',off_observed_s=hw.now()-off);print('ACTION — CAM LAI USB HAND VAO DUNG CONG CU. MPU yen/Neutral, deadman tha.',flush=True)
 wait(True);on=hw.now();event('HAND_RECONNECTED',off_observed_s=on-off)
 ready_by=hw.now()+5
 while not hw.hand_access_ready():
  check_bridge();o.need(hw.node('hand') is not None,'Hand disappeared again; no second cycle')
  o.need(hw.now()<ready_by,'Reconnected Hand device permissions not ready; preserve evidence');hw.sleep(.1)
 verified=hw.preflight('hand');o.save(p/'hand_reconnected.json',verified);check_bridge()
 return dict(disconnected=True,reconnected=True,off_observed_s=on-off,by_path=o.PORTS['hand'],new_device=verified,Bridge_USB_unchanged=True)

def summary(result,rows,capture,power,ram):
 last=capture['rows'][-1] if capture and capture['rows'] else {}
 cal=bool(last.get('cal')==1 and last.get('state')=='NEUTRAL' and last.get('reason')=='OK' and last.get('need_neutral')==0 and debug.base.hand.raw_live(capture['imu'],capture['seconds']))
 proof=False;continuous=False;epoch=None;starts=False
 if len(rows)>=2:
  first=rows[0]['snapshot'];s=rows[-1]['snapshot'];d=rows[-1]['diagnostics'];delta=(s['tick']-first['tick'])&0xffffffff
  continuous=0<delta<0x80000000;starts=all(r['snapshot']['starts']==first['starts'] and r['snapshot']['icr_starts']==first['icr_starts'] for r in rows)
  proof=bool(d['selected']==1 and not s['icr_fault'] and not s['faults'] and d['accepted_live'] and d['released'] and d['flags']==1 and not d['command'] and (d['packet_session_lo'],d['packet_session_hi'])==(s['session_lo'],s['session_hi']) and ((s['tick']-d['accepted_rx_at'])&0xffffffff)<200 and ((s['tick']-d['accepted_beacon'])&0xffffffff)<160 and s['output_inhibited'] and not s['authorized'] and not s['drive_permit'] and not s['stby'] and not s['ccr1'] and not s['ccr2'])
  result['central']=dict(tick=s['tick'],mode=d['selected'],fault=s['icr_fault'],accepted_live=d['accepted_live'],flags=d['flags'],accepted=d['accepted'],rx_age_ms=(s['tick']-d['accepted_rx_at'])&0xffffffff,proof_age_ms=(s['tick']-d['accepted_beacon'])&0xffffffff,stby=s['stby'],CCR=[s['ccr1'],s['ccr2']],no_new_START=starts)
 if len(ram)>=2:
  a,b=ram[0]['values']['last_packet_bridge'],ram[-1]['values']['last_packet_bridge'];epoch=bool(a and a==b)
 # A fresh VALID released report cannot be published by deployed Hand while
 # hc_capture.ready/calibrated is false. Keep this inference separate from logs;
 # unreadable console must not conceal an actually recovered control path.
 result.update(powercycle=power,last_Hand=last,calibrated_Neutral_direct=cal,calibrated_Neutral=bool(cal or proof),calibration_evidence='DIRECT_CAL1_NEUTRAL_LOG' if cal else 'IMPLIED_BY_CURRENT_VALID_HAND_PROOF' if proof else 'NOT_VERIFIED',fresh_central_Hand_proof=proof,STM32_tick_continuous=continuous,Bridge_epoch_unchanged=epoch)
 complete=bool(result['actual_exit']==0 and power and power['off_observed_s']>=5 and proof and starts and continuous and epoch)
 result['functional_observation']=('CALIBRATION_AND_RELEASED_HAND_PROOF_OBSERVED' if cal else 'FRESH_RELEASED_HAND_PROOF_OBSERVED; calibration inferred from deployed gate') if complete else 'RECOVERY_NOT_YET_CONFIRMED; no automatic second powercycle'
 return result

def main(p,hw=None,io=None,receiver=debug.receive):
 pin=o.load(p/'preparation.json')
 for n,h in pin['files'].items():o.need(o.sha(R/n)==h,'Pinned local dependency changed: '+n)
 debug.base.ids.references();o.need(not (p/'run.once').exists(),'Single powercycle attempt already used; no repeat')
 hw=hw or System();o.need(hw.node('hand') and hw.node('bridge'),'Keep Hand and Bridge initially connected; wait for ACTION')
 bridge=hw.node('bridge');usb={r:hw.preflight(r) for r in ['hand','stm32']}
 usb['bridge']=dict(by_path=o.PORTS['bridge'],node=bridge,serial_not_opened=True)
 o.save(p/'usb_before.json',usb);o.once(p/'run.once')
 code=1;error=None;rows=[];capture=None;power=None
 def alarm(*_):raise TimeoutError('180s operator workflow budget; no retry')
 previous=signal.signal(signal.SIGALRM,alarm);signal.alarm(180)
 try:
  b=o.load(debug.base.ids.MANIFEST)['boards']['stm32'];io=io or debug.RuntimeIO();session=type('Session',(),dict(p=p,pins=dict(snapshot=b['snapshot'],diagnostics=b['hand_diagnostics'])))();read=io.snapshot_reader(session,'boot')
  def sample(stage):
   row=read();o.append(p/'capture/boot/snapshots.jsonl',dict(row,stage=stage));s=row['snapshot'];d=row['diagnostics']
   o.need(s['version']==b['snapshot']['version'] and s['profile']==2 and d['version']==b['hand_diagnostics']['version'] and d['ack']==s['ack'] and d['tick']==s['tick'],'Snapshot/companion mismatch')
   rows.append(row);o.need(not s['authorized'] and not s['drive_permit'] and not s['stby'] and not s['ccr1'] and not s['ccr2'],'Unexpected output; keep VM disconnected')
   o.need(s['starts']==rows[0]['snapshot']['starts'] and s['icr_starts']==rows[0]['snapshot']['icr_starts'],'Unexpected START; no continuation')
   return row
  before=sample('before');s=before['snapshot'];o.need(s['initialized'] and not s['icr_fault'] and not s['faults'] and before['diagnostics']['selected']==1,'Central state changed; preserve before snapshot, no USB action')
  power=cycle(p,hw,bridge);capture=receiver(p,power['new_device']['resolved']);o.save(p/'hand_observation.json',capture)
  o.need(hw.node('bridge')==bridge,'Bridge USB continuity lost');sample('after');code=0
 except BaseException as exc:error=type(exc).__name__+': '+str(exc);code=130 if isinstance(exc,KeyboardInterrupt) else 1
 finally:
  signal.alarm(0);signal.signal(signal.SIGALRM,previous)
  result=summary(dict(utc=o.UTC(),classification='OBSERVATION_ONLY' if code==0 else 'INCOMPLETE',actual_exit=code,error=error,reset_commands_sent=0,serial_TX=0,movement_requested=False,Bridge_serial_opened=False),rows,capture,power,o.rows(p/'runtime_ram.jsonl'))
  o.save(p/'result.json',result);o.save(p/'inventory.json',{str(f.relative_to(p)):o.sha(f) for f in p.rglob('*') if f.is_file() and f.name!='inventory.json'})
 print(result['functional_observation'],flush=True);print('cal='+str(result['calibrated_Neutral'])+' fresh_Hand_proof='+str(result['fresh_central_Hand_proof'])+' error='+str(error),flush=True)
 print('VM VAN ROI. Khong START/thu lai. Evidence: '+str(p),flush=True);return code

if __name__=='__main__':raise SystemExit(main(Path(__file__).resolve().parent))
