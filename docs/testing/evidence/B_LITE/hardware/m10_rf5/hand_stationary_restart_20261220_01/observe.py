"""Operator proposal: one physical Hand EN press, stationary released calibration.
Software sends no reset/MODE/START. Reuses unchanged tolerant Hand RX and SWD.
"""
from pathlib import Path
import builtins,importlib.util
R=Path('/home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01')
OLD=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/assembled_hand_debug_20261220_01/debug.py'
spec=importlib.util.spec_from_file_location('retained_ordinary_debug',OLD);debug=importlib.util.module_from_spec(spec);spec.loader.exec_module(debug)
o=debug.o

def receive(p,port):
 # Display adapter only. Hardware opener/parser remain the preserved implementation.
 def cue(*args,**kwargs):
  if args and str(args[0]).startswith('WAIT 10s'):
   builtins.print('ACTION — BAM EN/RST CUA HAND DUNG 1 LAN (KHONG BOOT/DEADMAN). GIU MPU YEN/NEUTRAL, THA DEADMAN DEN KHI XONG.',flush=True)
  else:builtins.print(*args,**kwargs)
 previous=debug.__dict__.get('print');debug.print=cue
 try:return debug.receive(p,port)
 finally:
  if previous is None:debug.__dict__.pop('print',None)
  else:debug.print=previous

def summarize(p):
 result=o.load(p/'result.json');capture=o.load(p/'hand_observation.json') if (p/'hand_observation.json').exists() else None
 rows=o.rows(p/'capture/boot/snapshots.jsonl');last=capture['rows'][-1] if capture and capture['rows'] else {}
 calibrated=bool(last.get('cal')==1 and last.get('state')=='NEUTRAL' and last.get('reason')=='OK' and last.get('need_neutral')==0)
 restarted=bool(last.get('esp_log_ms',0)<30000 and last.get('esp_log_ms',0)>0)
 proof=False
 if rows:
  s=rows[-1]['snapshot'];d=rows[-1]['diagnostics'];proof=bool(d['selected']==1 and not s['icr_fault'] and not s['faults'] and d['accepted_live'] and d['released'] and d['flags']==1 and not d['command'] and (d['packet_session_lo'],d['packet_session_hi'])==(s['session_lo'],s['session_hi']) and ((s['tick']-d['accepted_rx_at'])&0xffffffff)<200 and ((s['tick']-d['accepted_beacon'])&0xffffffff)<160 and s['output_inhibited'] and not s['authorized'] and not s['drive_permit'] and not s['stby'] and not s['ccr1'] and not s['ccr2'])
 no_start=bool(rows and len(rows)>=2 and all(r['snapshot']['starts']==rows[0]['snapshot']['starts'] and r['snapshot']['icr_starts']==rows[0]['snapshot']['icr_starts'] for r in rows))
 result['restart_observation']=dict(Hand_recent_boot_log_observed=restarted,calibrated_Neutral_at_end=calibrated,current_central_released_Hand_proof=proof,no_new_START=no_start,scope='Calibration/released input path only; not powered motion acceptance')
 result['functional_observation']='CALIBRATION_AND_RELEASED_HAND_PROOF_OBSERVED' if result['actual_exit']==0 and restarted and calibrated and proof and no_start else 'INCOMPLETE_RECOVERY; no automatic second restart'
 o.save(p/'result.json',result);o.save(p/'inventory.json',{str(f.relative_to(p)):o.sha(f) for f in p.rglob('*') if f.is_file() and f.name!='inventory.json'})
 print(result['functional_observation'],flush=True);print('VM VAN ROI. Khong nhan/nghieng/START. Evidence: '+str(p),flush=True)
 return result

def main(p):
 code=debug.base.main(p,io=o.IO(),receiver=receive);summarize(p);return code

if __name__=='__main__':raise SystemExit(main(Path(__file__).resolve().parent))
