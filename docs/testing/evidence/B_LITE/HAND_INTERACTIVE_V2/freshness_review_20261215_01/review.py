"""Offline full raw verification; no hardware API or mutation of input evidence."""
from pathlib import Path
import ast
import collections
import hashlib
import json
import sys
import traceback

O=Path(__file__).resolve().parent
R=O.parents[5]
sys.path.insert(0,str(R/'tools'))
import b2_hardware as hw
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rel=lambda p:str(p.relative_to(R))
base=R/'docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/runtime_simplification_20261215_01'
C=base/'readiness_once/capture_7gk3hg5c'
D=base/'deploy_stm32/flash_lc1kzbt6'
console=base/'console/console_9es0veoe.log'
M=R/'docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/runtime_simplification_20261215_01/final_manifest.json'
v=json.loads(M.read_text());profile=v['profiles']['powered']
inventory={}
for folder in [C,D,console.parent]:
    for p in folder.rglob('*'):
        if p.is_file():inventory[rel(p)]={'bytes':p.stat().st_size,'sha256':sha(p)}
for folder in [C,D]:
    m=json.loads((folder/'manifest.json').read_text())
    assert m['started_manifest_sha256']==sha(M)
    for n,a in m['files'].items():
        p=folder/n;assert p.stat().st_size==a['bytes'] and sha(p)==a['sha256'],p
    for c in m['commands']:assert c['exit_code']==0 and sha(folder/c['log'])==c['sha256']
    assert sha(folder/'stm32_readback.bin')=='1bfef6812cfd4ce18af778609ea82a28e7548d3b69043e16b54783f220e5e647'
cm=json.loads((C/'manifest.json').read_text())
rows=[json.loads(x) for x in (C/'snapshots.jsonl').read_text().splitlines()]
ss=[x['snapshot'] for x in rows]
dd=[json.loads(x)['diagnostics'] for x in (C/'hand_diagnostics.jsonl').read_text().splitlines()]
layouts={profile['snapshot']['addresses']['g_b2_snapshot']:profile['snapshot'],profile['hand_diagnostics']['address']:profile['hand_diagnostics']}
decoded={a:[] for a in layouts}
for c in cm['commands']:
    a=c['argv']
    if '-r32' not in a:continue
    i=a.index('-r32');address=int(a[i+1],0)
    if address not in layouts:continue
    l=layouts[address];words=hw.decode((C/c['log']).read_text(),address,l['words'])
    decoded[address].append({n:(x if t=='uint32_t' or x<0x80000000 else x-0x100000000) for (t,n),x in zip(l['fields'],words)})
assert decoded[profile['snapshot']['addresses']['g_b2_snapshot']]==ss
assert decoded[profile['hand_diagnostics']['address']]==dd and len(ss)==len(dd)==334
assert all(s['ack']==d['ack'] and s['tick']==d['tick'] for s,d in zip(ss,dd))
assert all(hw.safe_snapshot(s,'powered',profile['snapshot']['version']) is None for s in ss)
assert all(not s[k] for s in ss for k in ('starts','authorized','drive_permit','faults','icr_fault','first_valid','stby','ccr1','ccr2','pi_enabled_mask'))
gate=(R/'docs/testing/B_LITE_HAND_RX_RUNTIME_RUNBOOK.md').read_text().split("<<'GATE'\n")[1].split('\nGATE')[0]
try:
    exec(compile(gate,'original_offline_gate','exec'),{})
    raise RuntimeError('Gate unexpectedly passed')
except AssertionError:
    tb=traceback.extract_tb(sys.exc_info()[2]);line=next(t.lineno for t in tb if t.filename=='original_offline_gate')
assert line==20
predicates=[]
for node in ast.parse(gate).body:
    if not isinstance(node,ast.Assert):continue
    if node.lineno<18:continue
    # Explicitly evaluate aggregate predicates with verified captured data only.
    env={'ss':ss,'dd':dd,'rows':rows,'keys':('comm_soft','comm_resyncs','icr_stops','uart_errors','parse_errors','overflows')}
    ok=eval(compile(ast.Expression(node.test),'predicate','eval'),env)
    predicates.append({'line':node.lineno,'passes':ok,'predicate':ast.get_source_segment(gate,node.test)})
bad=[]
for i,(row,s,d) in enumerate(zip(rows,ss,dd)):
    failures={}
    if s['comm_hold']:failures['comm_hold']=s['comm_hold']
    if s['icr_state']!=1:failures['icr_state']=s['icr_state']
    for n,want in [('selected',1),('released',1),('flags',1),('command',0),('accepted_live',1)]:
        if d[n]!=want:failures[n]=d[n]
    for n,at,limit in [('proof_age',d['accepted_beacon'],160),('accepted_rx_age',d['accepted_rx_at'],200)]:
        age=(s['tick']-at)&0xffffffff
        if age>=limit:failures[n]=age
    if failures:bad.append({'snapshot':i+1,'tick':s['tick'],'host_utc':row['host_utc'],'fields':failures,'snapshot_record':s,'diagnostic_record':d})
events=[];last=None
for i,(s,d) in enumerate(zip(ss,dd)):
    if s['comm_soft']==last:continue
    last=s['comm_soft']
    e={'snapshot':i+1,'sample_tick':s['tick'],'soft':s['comm_soft'],'stop_count':s['icr_stops'],'cause':d['comm_cause'],'comm_at':d['comm_at'],'stop_at':d['stop_at'],'stop_source':d['stop_source'],
       'proof_beacon':s['comm_beacon_ms'],'accepted_rx':s['comm_rx_ms'],'rx_age_at_incident':d['comm_rx_age'],'proof_age_at_incident':d['comm_beacon_age'],
       'proof_age_at_acceptance':s['comm_rx_ms']-s['comm_beacon_ms'],'stop_to_expiry':d['comm_at']-d['stop_at'],'prebaseline_cached':i==0}
    assert e['comm_at']==e['proof_beacon']+160
    assert e['comm_at']-e['accepted_rx']==e['rx_age_at_incident']
    assert e['accepted_rx']<=e['stop_at']<e['comm_at'] and e['stop_source']==2
    e['classification']='Bridge STOP precedes expiry. Saved-proof retirement is consistent, but no sample between STOP/expiry proves pre-STOP released/active state; individually initiating vs already-retired expiry is not uniquely observable.'
    events.append(e)
metrics={k:{'first':dd[0][k],'last':dd[-1][k],'min':min(x[k] for x in dd),'max':max(x[k] for x in dd)} for k in (
    'service_gap','service_gap_max','rx_pending_max','rx_oldest_age_max','rx_slice_bytes_max','rx_slice_ms_max','rx_tail_batches','rx_tail_bytes','rx_left_max','feedback_ms_max','publish_ms_max')}
counters={k:{'first':ss[0][k],'last':ss[-1][k],'delta':ss[-1][k]-ss[0][k]} for k in ('comm_soft','comm_resyncs','icr_stops','uart_errors','parse_errors','overflows','rx_bytes')}
span=ss[-1]['tick']-ss[0]['tick']
text=console.read_text();counts=collections.Counter(text.splitlines())
assert 'B_LITE_BRIDGE wire3 boot=68fcd4192db5dc6a' in text and 'outcome=10 selected=1 state=0' in text
assert len({(d['packet_bridge_hi'],d['packet_bridge_lo'],d['packet_hand_hi'],d['packet_hand_lo']) for d in dd})==1
report={'status':'raw/hash PASS, communication baseline functional FAIL; powered NOT APPROVED',
        'capture_status_preserved':cm['status'],'snapshots_companions':[len(ss),len(dd)],'CLI_commands':len(cm['commands']),'STM_span_ms':span,
        'exact_gate_failure':{'line':line,'predicate':gate.splitlines()[line-1],'first_failing_snapshot':bad[0]},'aggregate_gate_predicates':predicates,'other_failing_snapshots':bad[1:],
        'counters':counters,'session_low_first_last_delta':[ss[0]['session_lo'],ss[-1]['session_lo'],ss[-1]['session_lo']-ss[0]['session_lo']],
        'session_high_constant':ss[0]['session_hi'],'state_counts':dict(collections.Counter(s['icr_state'] for s in ss)),
        'accepted_delta':dd[-1]['accepted']-dd[0]['accepted'],'rejected_delta':dd[-1]['rejected']-dd[0]['rejected'],
        'metrics':metrics,'source_age_min_max':[min(d['source_age'] for d in dd),max(d['source_age'] for d in dd)],
        'observed_events':events,'event_limit':'7 new cached expiries follow Bridge STOP; no intervening sample proves each STOP retired the epoch before expiry. soft9 was overwritten between snapshot54 and55, cannot classify it individually. soft8 is cached12424ms before baseline.',
        'source_and_peer_scope':'All captured output/START/hardfault fields zero. Peer IDs stable; 332 READY,2 IDLE; no sampled last-cause SERVICE/residence and corresponding maxima4/3 stable. Not powered/full safety PASS.',
        'information_gap':'Bridge safe_stop trigger subtype/RF suspension or callback diagnostics/UART or RF parser reason are not exported in this console/capture. Cannot uniquely choose upstream physical cause or justify functional firmware fix.',
        'console':{'path':rel(console),'bytes':console.stat().st_size,'41_lines':counts['41'],'rst_prefixed':sum(n for k,n in counts.items() if k.startswith('rst:')),'application_banners':text.count('B_LITE_BRIDGE wire3 boot='),'UART_RECOVERY_records':text.count('UART_RECOVERY'),'first_fault_records':text.count('FIRST_FAULT'),'MODE_RESULT_count':text.count('MODE_RESULT')},
        'source_unchanged':True,'firmware_changes':False,'target_builds':0,'hardware_access':False}
(O/'review.json').write_text(json.dumps(report,indent=2)+'\n')
(O/'input_inventory.json').write_text(json.dumps(inventory,indent=2)+'\n')
print('PASS334 raw88+45 pairs,1003 capture CLI, exact gate line20 snapshot181 tick172310 comm_hold1; baseline FAIL')
print('counters',counters);print('new cached event counts',len(events)-1,'unobserved1, cached prebaseline1')
