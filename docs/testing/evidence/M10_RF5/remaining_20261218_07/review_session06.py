"""Offline only: immutable raw session06 correlation and scoped acceptance."""
from pathlib import Path
import json,re,datetime,sys
R=Path(__file__).resolve().parents[5];sys.path.insert(0,str(R/'tools'))
from m10_rf5_deploy import sha
from b2_hardware import decode
E=Path(__file__).parent;P=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261217_06'
load=lambda p:json.loads(p.read_text());rows=lambda p:[json.loads(l) for l in p.read_text().splitlines()];seconds=lambda a,b:(datetime.datetime.fromisoformat(b)-datetime.datetime.fromisoformat(a)).total_seconds()
inv=load(E/'session06_inventory.json')
assert set(inv)=={str(f.relative_to(R)) for f in P.rglob('*') if f.is_file()}
for n,v in inv.items():assert (R/n).stat().st_size==v['bytes'] and sha(R/n)==v['sha256']
pins=load(P/'pins.json')
for n,h in pins['files'].items():
 f=E/'preimages'/n
 if not f.exists():f=R/n
 assert sha(f)==h,n
for n,h in pins['scripts'].items():assert sha(P/n)==h
rs=rows(P/'capture/idle/snapshots.jsonl');cs=rows(P/'capture/idle/cli.jsonl');assert len(cs)==3*len(rs)+1
for i,c in enumerate(cs):assert c['exit']==0 and sha(P/f'capture/idle/cli_{i:05}.txt')==c['sha256']
schema=pins['snapshot'];diag=pins['diagnostics']
for i,row in enumerate(rs):
 w=decode((P/f'capture/idle/cli_{3*i+2:05}.txt').read_text(),schema['addresses']['g_b2_snapshot'],schema['words']);s={n:v if k=='uint32_t' or v<0x80000000 else v-0x100000000 for (k,n),v in zip(schema['fields'],w)}
 w=decode((P/f'capture/idle/cli_{3*i+3:05}.txt').read_text(),diag['address'],diag['words']);d=dict(zip([n for _,n in diag['fields']],w));assert s==row['snapshot'] and d==row['diagnostics'] and s['ack']==d['ack']
for n,h in load(P/'capture/idle/ending.json')['files'].items():assert sha(P/'capture/idle'/n)==h
rx=rows(P/'console/rx.jsonl');lines=[]
for role in ['hand','bridge']:
 rr=[r for r in rx if r['role']==role];assert b''.join(bytes.fromhex(r['hex']) for r in rr)==(P/f'console/{role}.bin').read_bytes();buf=''
 for r in rr:
  buf+=re.sub(r'\x1b\[[0-9;]*[A-Za-z]','',bytes.fromhex(r['hex']).decode(errors='replace'))
  while '\n' in buf:
   text,buf=buf.split('\n',1);m=re.search(r'\((\d+)\)',text);lines.append(dict(role=role,host_utc=r['utc'],host_monotonic_s=r['monotonic_s'],device_log_ms=int(m[1]) if m else None,line=text))
assert not [x for x in lines if 'hand_mode' in x['line']]
assert not (P/'console/hand_mode.jsonl').exists()
mode=rows(P/'console/modes.jsonl');assert len(mode)==1 and mode[0]['selected']==4 and mode[0]['outcome']==10
assert {r['diagnostics']['selected'] for r in rs}=={4}
assert all(all(not r['snapshot'][n] for n in ['starts','icr_starts','generation','authorized','drive_permit','stby','ccr1','ccr2','pi_enabled_mask','icr_fault','faults']) and r['snapshot']['output_inhibited'] for r in rs)
control=[x for x in lines if x['role']=='hand' and 'CONTROL_INPUT' in x['line']]
triple=[next(x for x in control if x['device_log_ms']==stamp) for stamp in [210682,211002,211202]]
assert 'FAST_MOTION' in triple[1]['line'] and 'need_neutral=1' in triple[1]['line'] and 'state=NEUTRAL' in triple[2]['line']
gates=rows(P/'pc/idle/gates.jsonl');assert [g['action'] for g in gates]==['single','double','hold']
es=rows(P/'pc/idle/events.jsonl');ready=next(x for x in es if x['event']=='READY');pending=next(x for x in es if x['event']=='PENDING_CONFIRMATION');pause=next(x for x in es if x['event']=='PAUSED');stop=next(x for x in es if x['event']=='STOP' and x.get('reason')=='operator pause before mode change');end=next(x for x in es if x['event']=='TRANSPORT_END' and x.get('reason')=='operator pause before mode change')
assert pause['STOP_confirmed'] and stop['confirmed'] and end['last_response']['authority']=='STOPPED' and end['last_response']['active']==0 and end['last_response']['token']==''
assert pending['command']['intent']=='FORWARD' and seconds(pending['at_utc'],stop['at_utc'])<10
assert not any(x['event'] in ['TRANSPORT_START','CONFIRM_RESULT','ASR_TIMEOUT','ASR_RECOVERED'] for x in es)
connect=json.loads(next(l for l in (P/'pc/udp_stop/console.log').read_text().splitlines() if l.startswith('{')));assert load(P/'pc/udp_stop/exit.json')['actual_exit']==0 and connect['transport_state']=='STOPPED'
worker=next(x for x in es if x['event']=='WORKER_DIAGNOSTICS')['diagnostics'];assert worker['first_exception'] is None and worker['unhandled_timeout'] is None
abort=load(P/'ABORT.json');exit=load(P/'pc/idle/exit.json');assert exit['stage']=='HOLD' and exit['actual_exit']==2
report=dict(scope='OFFLINE correlation; full campaign ABORT preserved, scoped functional acceptance only',original_ABORT=abort,PC_exit=exit,raw_files=len(inv),CLI_receipts=len(cs),paired_snapshots=len(rs),all_hashes_source_pins_raw_decode_and_ACK_pairs_PASS=True,actual_VOICE_ACK=mode[0],connectivity_STOP=dict(trace=connect['request_trace'],response=connect['outputs'][-1]),microphone_READY_utc=ready['at_utc'],forward_pending=pending,pause_STOP=end,pause_confirmed_utc=pause['at_utc'],pending_to_pause_STOP_s=seconds(pending['at_utc'],stop['at_utc']),gates=gates,triple_attempt_observations=triple,Hand_request_result_records=0,Bridge_mode_after_initial_records=0,all_selected_modes=[4],last_reported_return_to_Neutral_to_abort_s=seconds(triple[2]['host_utc'],abort['utc']),clock_note='device log milliseconds only within Hand; host receipt timestamps correlate records; central tick clock not assumed synchronized',timing_limit='CONTROL_INPUT logs every500ms or state changes no faster than200ms; exact physical press/gap durations cannot be reconstructed',supported_failure='FAST_MOTION invalidates continuous Neutral and cancels Triple Click observer. No recorded Hand recognition/request; acknowledgement loss or tooling filter not supported as initiating cause. Timing violations cannot be excluded.',counter_deltas={k:rs[-1]['snapshot'][k]-rs[0]['snapshot'][k] for k in ['starts','icr_starts','generation','icr_stops','comm_soft','comm_resyncs','comm_hard','uart_errors','parse_errors','overflows']},all_samples_output_off_zero_START=True,notes=['One earlier Forward transcript was safely discarded stale before the fresh pending; no general recognition reliability inference.','Long-hold negative mode gate passed. FAST_MOTION also occurred in that interval; STOP increment is not independent release-only causality proof.','Cleanup STOP reason Ctrl+C/EOF occurred after the supervisor latch, distinct from successful pending pause STOP.','No held-source, VOICE-return/resume or F-01 phase completion; no C4 ending fabricated.'])
(E/'actual_review.json').write_text(json.dumps(report,indent=2)+'\n')
accept=dict(classification='SCOPED HARDWARE FUNCTIONAL PASS; WHOLE CAMPAIGN REMAINS ABORT',session=str(P),inventory_sha256=sha(E/'session06_inventory.json'),review_sha256=sha(E/'actual_review.json'),accepted_cases={k:'SCOPED_PASS' for k in ['connectivity_stop','microphone_ready','forward_pending_pause','single_no_mode','double_no_mode','hold_no_mode']},limitations=report['notes'],remaining=['Triple Click HAND','held-deadman source transition','Triple Click VOICE and persistent-runtime resume/no restart','F-01 restricted/valid K0 recovery and fresh authorization'],no_source_changes_or_motor_acceptance=True)
(E/'independent_acceptance.json').write_text(json.dumps(accept,indent=2)+'\n');print(json.dumps({k:report[k] for k in ['paired_snapshots','CLI_receipts','Hand_request_result_records','counter_deltas','last_reported_return_to_Neutral_to_abort_s']},indent=2))
