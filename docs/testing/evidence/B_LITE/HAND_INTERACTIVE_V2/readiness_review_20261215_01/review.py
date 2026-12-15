"""Offline verification of deployed artifacts/raw capture. No device calls."""
from pathlib import Path
import collections
import datetime
import hashlib
import json
import statistics
import sys
R=Path(__file__).resolve().parents[6];O=Path(__file__).resolve().parent
sys.path.insert(0,str(R/'tools'))
import b2_hardware as hw
import capture_b_lite_hand as hand
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rel=lambda p:str(p.relative_to(R))
candidate=R/'docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/responsiveness_20261214_01/final_manifest.json'
v=json.loads(candidate.read_text());B=R/'docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/responsiveness'
C=B/'readiness/capture_nc6w_8mp';m=json.loads((C/'manifest.json').read_text())
assert m['started_manifest_sha256']==sha(candidate)
inputs={rel(p):{'bytes':p.stat().st_size,'sha256':sha(p)} for p in B.rglob('*') if p.is_file()}
for name,a in m['files'].items():
    p=C/name;assert p.stat().st_size==a['bytes'] and sha(p)==a['sha256'],p
for c in m['commands']:assert c['exit_code']==0 and sha(C/c['log'])==c['sha256']
rows=[json.loads(x) for x in (C/'snapshots.jsonl').read_text().splitlines()]
dr=[json.loads(x) for x in (C/'hand_diagnostics.jsonl').read_text().splitlines()]
s=[x['snapshot'] for x in rows];d=[x['diagnostics'] for x in dr]
layout=v['profiles']['powered']['snapshot'];diag=v['profiles']['powered']['hand_diagnostics']
decoded={layout['addresses']['g_b2_snapshot']:[],diag['address']:[]}
for c in m['commands']:
    a=c['argv']
    if '-r32' not in a:continue
    i=a.index('-r32');address=int(a[i+1],0)
    if address not in decoded:continue
    l=diag if address==diag['address'] else layout
    words=hw.decode((C/c['log']).read_text(),address,l['words'])
    decoded[address].append({n:(x if t=='uint32_t' or x<0x80000000 else x-0x100000000) for (t,n),x in zip(l['fields'],words)})
assert decoded[layout['addresses']['g_b2_snapshot']]==s and len(s)==277
assert decoded[diag['address']]==d and len(d)==276
assert all(a['ack']==b['ack'] and a['tick']==b['tick'] for a,b in zip(s,d))
assert all(hw.safe_snapshot(x,'powered',layout['version']) is None for x in s)

deploy=[]
for folder,meta in [(B/'deploy_stm32/flash_drg_bjs1','manifest.json'),(B/'deploy_hand/flash_hand_hgy_qh8r','result.json')]:
    a=json.loads((folder/meta).read_text());assert a.get('started_manifest_sha256',a.get('manifest_sha256'))==sha(candidate)
    deploy.append({'path':rel(folder),'status':a['status']})
stm=next(a for a in v['profiles']['powered']['artifacts'] if a['path'].endswith('.bin'))
assert sha(C/'stm32_readback.bin')==sha(B/'deploy_stm32/flash_drg_bjs1/stm32_readback.bin')==stm['sha256']
H=B/'deploy_hand/flash_hand_hgy_qh8r'
for c in json.loads((H/'hand_flash.json').read_text()):assert c['exit_code']==0 and sha(H/c['log'])==c['sha256']
esp={Path(a['path']).name:a for a in v['esp_builds']['hand']['artifacts']}
for address,name in [('0x1000','bootloader__bootloader.bin'),('0x8000','partition_table__partition-table.bin'),('0x10000','wheelchair_hand_m4_2a.bin')]:
    p=H/f'hand_{address}_readback.bin';a=esp[name];assert p.stat().st_size==a['bytes'] and sha(p)==a['sha256']

incidents=[];last=None
for a,b in zip(s,d):
    key=(a['comm_soft'],b['comm_at'])
    if key==last:continue
    last=key;entry={'counter':a['comm_soft'],'first_sample_tick':a['tick'],
        'before_capture':b['comm_at']<s[0]['tick'],**{k:b[k] for k in ('comm_at','comm_cause','comm_rx_age','comm_beacon_age','stop_at','stop_source')}}
    if b['comm_cause']==1:
        entry.update(last_accepted_rx=b['comm_at']-b['comm_rx_age'],issued_beacon=b['comm_at']-b['comm_beacon_age'],
            beacon_age_at_last_acceptance=b['comm_beacon_age']-b['comm_rx_age'])
        after_stop=entry['last_accepted_rx']<b['stop_at']<b['comm_at']
        entry.update(retired_proof_after_preceding_STOP=after_stop,
            expiry_after_STOP_ms=b['comm_at']-b['stop_at'] if after_stop else None,
            classification='Saved-proof cleanup after Bridge STOP; not another initiating failure' if after_stop else 'Proof expiry without a preceding received wire STOP since last accepted input')
    incidents.append(entry)
active=[a for a in s if a['drive_permit']]
f=s[-1];assert f['first_origin']==8 and f['first_monitor_reason']==1
assert f['first_tick']==f['first_monitor_trip_ms']==291825 and f['start_ms']==291383
assert all(a['raw_a']==a['raw_b']==a['speed_right_millirpm']==a['speed_left_millirpm']==0 for a in s)
assert f['comm_soft']==active[-1]['comm_soft']==44 and f['stby']==f['ccr1']==f['ccr2']==f['pi_enabled_mask']==0
hand_folder=B/'hand_console/hand_a3fy6022';raw=(hand_folder/'raw.bin').read_bytes()
assert sha(hand_folder/'raw.bin')==json.loads((hand_folder/'receipt.json').read_text())['raw_sha256']
chunks=[json.loads(x) for x in (hand_folder/'received.jsonl').read_text().splitlines()]
assert b''.join(bytes.fromhex(x['bytes_hex']) for x in chunks)==raw
poses=[z for line in raw.decode(errors='replace').splitlines() if (z:=hand.parse(line))]
assert poses
peer={k:sorted({a[k] for a in d}) for k in ('packet_bridge_hi','packet_bridge_lo','packet_hand_hi','packet_hand_lo','service_gap_max')}
counter={k:[s[0][k],s[-1][k]] for k in ('starts','comm_soft','comm_resyncs','comm_hard','uart_errors','parse_errors','overflows','rx_bytes')}
stops=[];last_stop=d[0]['stop_at']
for a in d[1:]:
    if a['stop_at']!=last_stop:
        stops.append({'at':a['stop_at'],'source':a['stop_source'],'first_diagnostic_tick':a['tick']});last_stop=a['stop_at']
host_elapsed=(datetime.datetime.fromisoformat(rows[-1]['host_utc'])-datetime.datetime.fromisoformat(rows[0]['host_utc'])).total_seconds()
tick_elapsed=(s[-1]['tick']-s[0]['tick'])/1000
report={'status':'OFFLINE RAW/DEPLOYMENT HASH VERIFICATION PASS; readiness acceptance NOT CLOSED',
    'candidate_manifest_sha256':sha(candidate),'deployment':deploy,'original_capture_status':m['status'],
    'operator_addendum':'VM disconnected; deadman held Neutral first, directional gestures later. Not inserted into originals.',
    'raw_snapshots_equal_JSONL':len(s),'raw_companion_equal_JSONL':len(d),'all_available_ACK_pairs_match':True,
    'missing_final_companion':'Base capture rejects unexpected fault before invoking companion callback; no final29-word read was attempted. Do not fabricate it.',
    'commands_all_exit0':len(m['commands']),'sample_output_checks_pass':True,
    'host_first_last_UTC':[rows[0]['host_utc'],rows[-1]['host_utc']],
    'counters':counter,'diagnostic_accepted_rejected':{k:[d[0][k],d[-1][k]] for k in ('accepted','rejected')},
    'peers_and_service_max':peer,'incidents':incidents,
    'new_incident_counts':dict(collections.Counter(a['comm_cause'] for a in incidents if not a['before_capture'])),
    'new_wire_STOPs':stops,
    'proof_expiry_classification':{'new_primary':2,'new_saved_proof_after_Bridge_STOP':3,'pre_capture_latest':1,
        'limitation':'Uses receive STOP time and preserved last-accepted proof; does not identify why Bridge emitted STOP. No additional session retirement is inferred from the cleanup counter.'},
    'first_fault':{k:f[k] for k in f if k.startswith('first_')},
    'motion':{'command':active[0]['command'],'name':'TURN_LEFT','start_ms':f['start_ms'],'Monitor_trip_output_off_decision_ms':f['first_tick'],
        'elapsed_ms':f['first_tick']-f['start_ms'],'normal_stop_ms':f['stop_ms'],
        'active_samples':[{k:a[k] for k in ('tick','command','authorized','drive_permit','target_right_millirpm','target_left_millirpm','duty_right','duty_left','ccr1','ccr2','stby','pi_enabled_mask','refreshes')} for a in active],
        'final_outputs_off':True,'all_sampled_encoder_and_RPM_zero':True,'final_refreshes':f['refreshes'],
        'saved_proof_at_fault_retirement':{'rx':f['comm_rx_ms'],'beacon':f['comm_beacon_ms'],'rx_age_at_trip':f['first_tick']-f['comm_rx_ms'],'beacon_age_at_trip':f['first_tick']-f['comm_beacon_ms']},
        'interpretation':'Real latched startup protection consistent with VM disconnected + directional command. Not evidence of powered motor failure/communication-induced final STOP. stop_ms0 is no normal STOP timestamp.'},
    'Hand_serial':{'pose_rows':len(poses),'initial_garbage_prefix_preserved':True,
        'values':{k:dict(collections.Counter(str(a.get(k)) for a in poses)) for k in ('state','cal','need_neutral','mapping','raw','db','why_name','q','intent')},
        'limitations':'Hand clock differs from central; receipt may include buffering. Do not align ESP uptime directly to STM tick.'},
    'timing':{'host_span_s':host_elapsed,'STM_tick_span_s':tick_elapsed,'ratio_observed':tick_elapsed/host_elapsed,
        'UART_byte_rate_counted':(s[-1]['rx_bytes']-s[0]['rx_bytes'])/tick_elapsed,
        'CLI_duration_median_s':statistics.median(c['elapsed_s'] for c in m['commands']),
        'warning':'CLI wall duration is not MCU stall duration; clock drift/offset and snapshot acquisition lag preclude exact causal alignment to SWD transactions.'},
    'conclusion':'Confirmed STM32 RX residence violations, two initiating proof expiries, six Bridge-origin STOPs; three additional proof-expiry counters are saved-proof cleanup after STOP. Proof-path stage, Bridge STOP trigger and SWD contribution not uniquely localized. No justified firmware correction/deadline change yet.'}
(O/'review.json').write_text(json.dumps(report,indent=2)+'\n')
(O/'input_inventory.json').write_text(json.dumps(inputs,indent=2)+'\n')
print(report['status']);print('incidents new',report['new_incident_counts']);print('Hand',report['Hand_serial'])
print('inputs preserved',len(inputs))
