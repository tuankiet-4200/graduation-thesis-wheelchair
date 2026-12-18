"""Offline eligibility-failure reconstruction; no hardware access."""
from pathlib import Path
import json,re,sys
R=Path(__file__).resolve().parents[5];sys.path.insert(0,str(R/'tools'))
import m10_rf5_operator as o
from b2_hardware import decode
E=Path(__file__).parent;ROOT=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_to_voice_rf_only_20261218_01';P=ROOT/'triple'
inv=o.load(E/'failed_inventory.json');assert set(inv)=={str(f.relative_to(R)) for f in ROOT.rglob('*') if f.is_file()}
for n,v in inv.items():assert (R/n).stat().st_size==v['bytes'] and o.sha(R/n)==v['sha256']
pin=o.load(P/'pins.json')
for n,h in pin['files'].items():
 f=E/'before'/n
 if not f.exists() or o.sha(f)!=h:f=R/n
 assert o.sha(f)==h,n
for n,h in pin['scripts'].items():assert o.sha(P/n)==h
rs=o.rows(P/'capture/idle/snapshots.jsonl');cli=o.rows(P/'capture/idle/cli.jsonl');s=pin['snapshot'];d=pin['diagnostics'];assert len(cli)==3*len(rs)+1
for i,c in enumerate(cli):assert c['exit']==0 and o.sha(P/f'capture/idle/cli_{i:05}.txt')==c['sha256']
for i,r in enumerate(rs):
 words=decode((P/f'capture/idle/cli_{3*i+2:05}.txt').read_text(),s['addresses']['g_b2_snapshot'],s['words']);snapshot={n:v if k=='uint32_t' or v<0x80000000 else v-0x100000000 for (k,n),v in zip(s['fields'],words)}
 words=decode((P/f'capture/idle/cli_{3*i+3:05}.txt').read_text(),d['address'],d['words']);diag=dict(zip([n for _,n in d['fields']],words));assert snapshot==r['snapshot'] and diag==r['diagnostics'] and snapshot['ack']==diag['ack']
for n,h in o.load(P/'capture/idle/ending.json')['files'].items():assert o.sha(P/'capture/idle'/n)==h
lines=[]
for role in ('hand','bridge'):
 chunks=[r for r in o.rows(P/'console/rx.jsonl') if r['role']==role];assert b''.join(bytes.fromhex(r['hex']) for r in chunks)==(P/f'console/{role}.bin').read_bytes();buf=''
 for r in chunks:
  buf+=re.sub(r'\x1b\[[0-9;]*[A-Za-z]','',bytes.fromhex(r['hex']).decode(errors='replace'))
  while '\n' in buf:
   line,buf=buf.split('\n',1);lines.append(dict(role=role,utc=r['utc'],line=line))
records=o.rows(P/'console/hand_mode.jsonl');assert len(records)==3 and 'CLICK PRESS t=14429' in records[0]['line'] and 'CLICK RELEASE t=14615 p=186' in records[1]['line'] and 'CLICK REJECT t=14767 p=9' in records[2]['line']
modes=o.rows(P/'console/modes.jsonl');assert len(modes)==1 and modes[0]['selected']==1 and modes[0]['outcome']==10
assert o.load(P/'rf_admission.json')['planned_STARTs']==0 and not (P/'udp_stop.once').exists() and not (P/'toggle_results.jsonl').exists()
assert all(r['diagnostics']['selected']==1 and not any(r['snapshot'][k] for k in (*o.OFF,'starts','icr_starts','generation','faults','icr_fault','first_valid')) and r['snapshot']['output_inhibited'] for r in rs)
neutral=[r for r in lines if r['role']=='hand' and 'CONTROL_INPUT pitch_rel=' in r['line'] and 'state=NEUTRAL' in r['line']]
report=dict(scope='OFFLINE review; whole RF-only attempt ABORT retained, no mode-switch PASS',preserved_files=len(inv),snapshots=len(rs),CLI_receipts=len(cli),source_raw_hashes_decode_companion_ACK_PASS=True,HAND_ACK=modes[0],admission=o.load(P/'rf_admission.json'),gesture_records=records,derived_observer_timing=dict(first_raw_LOW=14409,first_raw_HIGH=14595,first_qualified_release=14615,second_candidate_LOW=14758,rejection=14767,second_candidate_elapsed_ms=9,candidate_release_gap_ms=163),interpretation='p=9 is elapsed second LOW candidate before20ms debounce. Not a completed9ms operator press. g=0 on REJECT is an unused diagnostic field, not a measured0ms gap.',last_periodic_Neutral_record=neutral[-1],missing_predicates=['radio status.ready/fault','RF have/received_at/fresh at rejection','mailbox read availability','snapshot ready/have_sample/acquired_ms/state/transitioning at rejection'],all_samples_zero_START_output_off=True,counter_deltas={k:rs[-1]['snapshot'][k]-rs[0]['snapshot'][k] for k in ('starts','icr_starts','generation','icr_stops','comm_soft','comm_resyncs','comm_hard','uart_errors','parse_errors','overflows')},ABORT=o.load(P/'ABORT.json'),capture_status=o.load(P/'capture/idle/ending.json')['status'],launcher_exit=o.load(P/'launcher_exit.json'),limitations=['Last complete STM32 pair precedes rejection; it cannot identify the exact local Hand predicate.','Periodic classifier Neutral and button-diagnostic age are not per-loop IMU sample-age or Hand RF challenge-age receipts.','No HAND-to-VOICE request/ACK occurred. Previously accepted VOICE-to-HAND remains separate.'],supported_cause='The aggregate neutral eligibility passed to tc_step became false before second press debounce. The exact constituent predicate is not retained; an ordinary-deadman/mode-specific implementation defect is not demonstrated by current evidence.',clock_note='Observer t durations derived within Hand only; SDK log tags, host receipt times and STM32 ticks are not assumed synchronized.')
o.save(E/'actual_review.json',report);print(json.dumps({k:report[k] for k in ['snapshots','CLI_receipts','counter_deltas','supported_cause']},indent=2))
