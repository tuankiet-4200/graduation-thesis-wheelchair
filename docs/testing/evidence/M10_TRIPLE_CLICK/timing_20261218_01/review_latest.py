"""Offline only: preserve/reconstruct latest independent Triple attempt."""
from pathlib import Path
import json,re,sys
R=Path(__file__).resolve().parents[5];sys.path.insert(0,str(R/'tools'))
import m10_rf5_operator as o
from b2_hardware import decode
E=Path(__file__).parent;P=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_remaining_20261218/triple';inv=o.load(E/'latest_trial_preserved.json')
assert set(inv)=={str(f.relative_to(R)) for f in P.rglob('*') if f.is_file()}
for n,v in inv.items():assert (R/n).stat().st_size==v['bytes'] and o.sha(R/n)==v['sha256']
pins=o.load(P/'pins.json')
for n,h in pins['files'].items():assert o.sha(R/n)==h,n
rs=o.rows(P/'capture/idle/snapshots.jsonl');receipts=o.rows(P/'capture/idle/cli.jsonl');schema=pins['snapshot'];di=pins['diagnostics']
assert len(receipts)==3*len(rs)+1
for i,c in enumerate(receipts):assert c['exit']==0 and o.sha(P/f'capture/idle/cli_{i:05}.txt')==c['sha256']
for i,row in enumerate(rs):
 words=decode((P/f'capture/idle/cli_{3*i+2:05}.txt').read_text(),schema['addresses']['g_b2_snapshot'],schema['words']);snap={n:v if k=='uint32_t' or v<0x80000000 else v-0x100000000 for (k,n),v in zip(schema['fields'],words)}
 words=decode((P/f'capture/idle/cli_{3*i+3:05}.txt').read_text(),di['address'],di['words']);diag=dict(zip([n for _,n in di['fields']],words));assert snap==row['snapshot'] and diag==row['diagnostics'] and snap['ack']==diag['ack']
lines=[]
for role in ('hand','bridge'):
 parts=[r for r in o.rows(P/'console/rx.jsonl') if r['role']==role];assert b''.join(bytes.fromhex(r['hex']) for r in parts)==(P/f'console/{role}.bin').read_bytes();buf=''
 for r in parts:
  buf+=re.sub(r'\x1b\[[0-9;]*[A-Za-z]','',bytes.fromhex(r['hex']).decode(errors='replace'))
  while '\n' in buf:
   line,buf=buf.split('\n',1);lines.append(dict(role=role,utc=r['utc'],line=line))
control=[r for r in lines if r['role']=='hand' and 'CONTROL_INPUT' in r['line'] and 'btn[' in r['line']]
button_changes=[];prev=None
for r in control:
 m=re.search(r'btn\[.*?\]=([^\s]+)',r['line']);values=m[1].split('/')
 key=values[1:4]
 if prev!=key:button_changes.append(r);prev=key
es=o.rows(P/'pc/idle/events.jsonl');pause=next(x for x in es if x['event']=='PAUSED');abort=o.load(P/'ABORT.json');hm=[r for r in lines if 'hand_mode' in r['line']]
assert not hm and len(o.rows(P/'console/modes.jsonl'))==1
assert all(row['diagnostics']['selected']==4 and not any(row['snapshot'][k] for k in ('starts','icr_starts','generation','authorized','drive_permit','stby','ccr1','ccr2','pi_enabled_mask','faults')) for row in rs)
after_pause=[r for r in control if r['utc']>=pause['at_utc']];assert all('state=NEUTRAL' in r['line'] and 'cal=1' in r['line'] and 'need_neutral=0' in r['line'] for r in after_pause)
report=dict(scope='OFFLINE reconstruction; original ABORT retained',preserved_files=len(inv),snapshots=len(rs),CLI_receipts=len(receipts),raw_hashes_decode_companion_ACK_PASS=True,console_initialization=o.load(P/'console/initialization.json'),actual_mode_records=o.rows(P/'console/modes.jsonl'),pause_utc=pause['at_utc'],button_changes=button_changes,Hand_mode_records=0,all_after_pause_Hand_logs_Neutral_calibrated=True,ABORT=abort,PC_exit=o.load(P/'pc/idle/exit.json'),deltas={k:rs[-1]['snapshot'][k]-rs[0]['snapshot'][k] for k in ('starts','icr_starts','icr_stops','comm_soft','comm_resyncs','comm_hard','uart_errors','parse_errors','overflows')},operator_report='Operator physically pressed three times; retained as observation, not reconstructed edge timing.',conclusion='No recognized local Triple/REQUEST or HAND ACK. IMU invalidation is not demonstrated in this latest attempt.500ms CONTROL_INPUT logging cannot reconstruct individual presses/gaps or uniquely prove timing rejection. New edge diagnostics address that evidence gap.',clock_note='Host receipt times and Hand log milliseconds are separate clocks; no synchronized-clock assumption.')
o.save(E/'latest_trial_review.json',report);print(json.dumps({k:report[k] for k in ('snapshots','CLI_receipts','Hand_mode_records','all_after_pause_Hand_logs_Neutral_calibrated','deltas')},indent=2))
