"""Offline failed C1 correlation. Preserve receipts, including unpaired trailing read."""
from pathlib import Path
import sys,json,datetime
R=Path(__file__).resolve().parents[5];sys.path.insert(0,str(R/'tools'))
import m10_rf5_operator as o
from b2_hardware import decode
E=Path(__file__).parent;ROOT=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_to_voice_20261218_01';P=ROOT/'triple'
inv=o.load(E/'failed_inventory.json');assert set(inv)=={str(f.relative_to(R)) for f in ROOT.rglob('*') if f.is_file()}
for n,v in inv.items():assert (R/n).stat().st_size==v['bytes'] and o.sha(R/n)==v['sha256']
pin=o.load(P/'pins.json')
for n,h in pin['files'].items():
 preimage=E/'before'/n;f=preimage if preimage.exists() and o.sha(preimage)==h else R/n;assert o.sha(f)==h,n
for n,h in pin['scripts'].items():assert o.sha(P/n)==h
rs=o.rows(P/'capture/idle/snapshots.jsonl');cs=o.rows(P/'capture/idle/cli.jsonl');assert len(rs)==39 and len(cs)==120
for i,c in enumerate(cs):assert c['exit']==0 and o.sha(P/f'capture/idle/cli_{i:05}.txt')==c['sha256']
s=pin['snapshot'];d=pin['diagnostics']
for i,row in enumerate(rs):
 words=decode((P/f'capture/idle/cli_{3*i+2:05}.txt').read_text(),s['addresses']['g_b2_snapshot'],s['words']);snap={n:v if k=='uint32_t' or v<0x80000000 else v-0x100000000 for (k,n),v in zip(s['fields'],words)}
 words=decode((P/f'capture/idle/cli_{3*i+3:05}.txt').read_text(),d['address'],d['words']);diag=dict(zip([n for _,n in d['fields']],words));assert snap==row['snapshot'] and diag==row['diagnostics'] and snap['ack']==diag['ack']
for n,h in o.load(P/'capture/idle/ending.json')['files'].items():assert o.sha(P/'capture/idle'/n)==h
for role in ('hand','bridge'):assert b''.join(bytes.fromhex(r['hex']) for r in o.rows(P/'console/rx.jsonl') if r['role']==role)==(P/f'console/{role}.bin').read_bytes()
raw=json.loads(next(line for line in (P/'pc/udp_stop/console.log').read_text().splitlines() if line.startswith('{')));trace=raw['request_trace'];assert len(trace)==1 and trace[0]['type']=='STOP' and trace[0]['receive_monotonic_s'] is None
modes=o.rows(P/'console/modes.jsonl');assert len(modes)==1 and modes[0]['selected']==1 and modes[0]['outcome']==10 and modes[0]['state']==0
assert not (P/'console/hand_mode.jsonl').exists() and not (P/'toggle_results.jsonl').exists()
assert all(r['diagnostics']['selected']==1 and not any(r['snapshot'][k] for k in (*o.OFF,'starts','icr_starts','generation','faults','icr_fault','first_valid')) and r['snapshot']['output_inhibited'] for r in rs)
# A final snapshot-only read completed after ABORT. No matching companion exists;
# retain its evidence but never present it as a paired/current-admission sample.
words=decode((P/'capture/idle/cli_00119.txt').read_text(),s['addresses']['g_b2_snapshot'],s['words']);tail={n:v if k=='uint32_t' or v<0x80000000 else v-0x100000000 for (k,n),v in zip(s['fields'],words)}
assert tail['ack']==int(cs[118]['argv'][-1],16)==750
report=dict(scope='OFFLINE only; original C1 UDP timeout/ABORT preserved',preserved_files=len(inv),paired_snapshots=len(rs),CLI_receipts=len(cs),hashes_raw_decode_companion_ACK_PASS=True,initial_HAND_ACK=modes[0],UDP_raw_result=raw,UDP_actual_exit=o.load(P/'pc/udp_stop/exit.json')['actual_exit'],no_ARM_OPEN_in_request_trace=True,no_Triple_REQUEST_or_completed_gate=True,last_paired_sample_before_STOP_send_s=trace[0]['send_monotonic_s']-rs[-1]['monotonic_s'],paired_counter_deltas={k:rs[-1]['snapshot'][k]-rs[0]['snapshot'][k] for k in ('starts','icr_starts','generation','icr_stops','comm_soft','comm_resyncs','comm_hard','uart_errors','parse_errors','overflows')},trailing_unpaired_snapshot=dict(CLI='cli_00119.txt',receipt_UTC=cs[-1]['utc'],tick=tail['tick'],ack=tail['ack'],changes_from_last_pair={k:dict(before=rs[-1]['snapshot'][k],after=v) for k,v in tail.items() if v!=rs[-1]['snapshot'][k]},limitation='No companion; not an admitted paired sample. STOP/soft/resync changed but no unique packet identity/cause is recorded.'),capture_status=o.load(P/'capture/idle/ending.json')['status'],capture_exception=o.load(P/'capture/idle/ending.json')['exception'],ABORT=o.load(P/'ABORT.json'),launcher_exit=o.load(P/'launcher_exit.json'),source_findings=['DeviceSession.stop sends STOP directly without ARM/OPEN; it accepts a valid STOPPED/IDLE/active0/empty-token reply in HAND or VOICE.','vbl_receive handles STOP before the OPEN/ARM WRONG_MODE check; central STOP bypasses mode ownership.','Protocol send trace is not a packet capture. No matching response was received; exact RF/Wi-Fi/UDP/UART/Bridge/PC loss/delay/filtering location is unresolved.','Last complete paired sample precedes UDP send; earlier soft/resync/STOP increments cannot be caused by this later request. Trailing unpaired read cannot uniquely prove/deny that request reached central.'],classification='Unconfirmed UDP STOP/ACK transaction; firmware cross-source STOP defect not established. Requiring this network check for an RF-only zero-START button test is an unnecessary host preparation dependency.',dedicated_system_gap='M10-XSTOP-ACK-01: hardware PC-UDP STOP confirmation while HAND selected remains OPEN. Review in communication/arbitration fault scope; no firmware patch or extra diagnostic campaign justified now.')
o.save(E/'actual_review.json',report);print(json.dumps({k:report[k] for k in ('paired_snapshots','CLI_receipts','no_ARM_OPEN_in_request_trace','last_paired_sample_before_STOP_send_s','paired_counter_deltas','classification')},indent=2))
