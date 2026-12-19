"""Operator-only boot observation; reuses existing HOTPLUG snapshot request/ACK.
No serial open, MODE, START, STOP, K0, reset, flash readback or power action.
VM stays physically disconnected; Hand released/Neutral throughout.
"""
from pathlib import Path
import json,signal,sys,time
R=Path('/home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01')
sys.path.insert(0,str(R/'tools'))
import m10_rf5_operator as o
import m10_independent_operator as ids
import m10_rf5_deploy as deploy
from types import SimpleNamespace

def main(p,io=None,preflight=None):
 pin=o.load(p/'preparation.json')
 for n,h in pin['files'].items():o.need(o.sha(R/n)==h,'Pinned local file changed: '+n)
 ids.references() # Local retained full identity files only; never live flash reads.
 o.need(not (p/'run.once').exists(),'Observation already used; preserve it, no automatic repeat')
 o.once(p/'run.once');samples=[];code=1;error=None
 def deadline(*_):raise TimeoutError('25s boot observation budget')
 old=signal.signal(signal.SIGALRM,deadline);signal.alarm(25)
 try:
  o.save(p/'usb.json',(preflight or (lambda:deploy.Hardware().preflight('stm32')))())
  b=o.load(ids.MANIFEST)['boards']['stm32']
  session=SimpleNamespace(p=p,pins=dict(snapshot=b['snapshot'],diagnostics=b['hand_diagnostics']))
  io=io or o.IO();read=io.snapshot_reader(session,'boot')
  print('WAIT — chi doc STM32; VM roi, Hand tha/Neutral. Khong bam deadman/K0/Triple.',flush=True)
  for _ in range(8):
   row=read();s=row['snapshot'];d=row['diagnostics'];o.append(p/'capture/boot/snapshots.jsonl',row)
   o.need(s['version']==b['snapshot']['version'] and s['profile']==2,'Snapshot layout/profile mismatch')
   o.need(d['version']==b['hand_diagnostics']['version'] and d['ack']==s['ack'] and d['tick']==s['tick'],'Companion identity/ACK mismatch')
   samples.append(row);io.sleep(.15)
  code=0
 except BaseException as exc:
  error=type(exc).__name__+': '+str(exc);code=130 if isinstance(exc,KeyboardInterrupt) else 1
 finally:
  signal.alarm(0);signal.signal(signal.SIGALRM,old)
  result=dict(utc=o.UTC(),classification='OBSERVATION_ONLY' if code==0 else 'INCOMPLETE',actual_exit=code,error=error,samples=len(samples),motion_requested=False,serial_opened=False)
  if samples:
   s=samples[-1]['snapshot'];d=samples[-1]['diagnostics'];first=samples[0]
   result['current']={k:s[k] for k in ['tick','initialized','icr_state','icr_fault','faults','command','authorized','output_inhibited','starts','icr_starts','generation','motion_state','motion_reason','monitor_state','monitor_reason','first_valid','first_tick','first_origin','first_stage','first_monitor_reason','target_right_millirpm','target_left_millirpm','drive_permit','pi_enabled_mask','stby','ccr1','ccr2']}
   result['hand']={k:d[k] for k in ['selected','control','neutral','released','flags','command','source_age','accepted_live','accepted','rejected','stop_source','stop_at']}
   result['hand'].update(last_hand_receipt_age_ms=(s['tick']-d['received_at'])&0xffffffff,accepted_rx_age_ms=(s['tick']-d['accepted_rx_at'])&0xffffffff,accepted_beacon_age_ms=(s['tick']-d['accepted_beacon'])&0xffffffff,packet_session_matches=(d['packet_session_lo'],d['packet_session_hi'])==(s['session_lo'],s['session_hi']))
   result['deltas']={k:(s[k]-first['snapshot'][k])&0xffffffff for k in ['starts','icr_starts','rx_bytes','uart_errors','parse_errors','overflows','comm_soft','comm_resyncs','comm_hard']}
   result['deltas']['accepted']=(d['accepted']-first['diagnostics']['accepted'])&0xffffffff;result['deltas']['rejected']=(d['rejected']-first['diagnostics']['rejected'])&0xffffffff
   h=result['hand']
   result['first_condition']=('NOT_INITIALIZED' if not s['initialized'] else 'FAULT_LATCHED' if s['icr_fault'] or s['faults'] else 'NOT_HAND_SELECTED' if d['selected']!=1 else 'NO_CURRENT_HAND_PROOF' if not d['accepted_live'] or s['comm_hold'] or h['accepted_rx_age_ms']>=200 or h['accepted_beacon_age_ms']>=160 else 'CURRENT_SOURCE_OBSERVED; inspect released/valid flags; no START tested')
  o.save(p/'result.json',result)
  o.save(p/'inventory.json',{str(f.relative_to(p)):o.sha(f) for f in p.rglob('*') if f.is_file() and f.name!='inventory.json'})
 print('OBSERVATION ONLY: exit='+str(code)+' samples='+str(len(samples))+' error='+str(error),flush=True)
 if samples:
  print('MODE='+str(d['selected'])+' ICR_STATE='+str(s['icr_state'])+' FAULT='+str(s['icr_fault'])+' backend_faults='+str(s['faults'])+' initialized='+str(s['initialized']),flush=True)
  print(result['first_condition'],flush=True)
  print('HAND flags='+str(d['flags'])+' cmd='+str(d['command'])+' accepted_live='+str(d['accepted_live'])+' rx/proof_age_ms='+str(h['accepted_rx_age_ms'])+'/'+str(h['accepted_beacon_age_ms'])+'; deltas='+str(result['deltas']),flush=True)
  print('targets R/L='+str(s['target_right_millirpm'])+'/'+str(s['target_left_millirpm'])+' STBY='+str(s['stby'])+' CCR='+str(s['ccr1'])+'/'+str(s['ccr2'])+' first_origin/stage/monitor='+str(s['first_origin'])+'/'+str(s['first_stage'])+'/'+str(s['first_monitor_reason']),flush=True)
 print('Full result: '+str(p/'result.json'),flush=True)
 return code

if __name__=='__main__':raise SystemExit(main(Path(__file__).resolve().parent))
