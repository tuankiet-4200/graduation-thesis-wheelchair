"""Offline334x88/45 raw verification and artifact preservation. No hardware API."""
from pathlib import Path
import collections
import hashlib
import json
import statistics
import subprocess
import sys
R=Path(__file__).resolve().parents[6];O=Path(__file__).resolve().parent
sys.path.insert(0,str(R/'tools'))
import b2_hardware as hw
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rel=lambda p:str(p.relative_to(R))
M=O.parent/'rx_frame_completion_20261215_01/final_manifest.json';v=json.loads(M.read_text())
base=R/'docs/testing/evidence/B_LITE/hardware/hand_interactive_v2'
C=base/'rx_frame_completion_20261215_01/readiness_once/capture_a4yi_z1m'
D=base/'rx_frame_completion/deploy_stm32/flash_4da3qjas'
console=base/'rx_frame_completion_20261215_01/console/console_86tf6xf6.log'
inventory={}
for folder in [C,D,console.parent]:
    for p in folder.rglob('*'):
        if p.is_file():inventory[rel(p)]={'bytes':p.stat().st_size,'sha256':sha(p)}
m=json.loads((C/'manifest.json').read_text());deployment=json.loads((D/'manifest.json').read_text())
assert m['started_manifest_sha256']==deployment['started_manifest_sha256']==sha(M)
for folder,meta in [(C,m),(D,deployment)]:
    for name,a in meta['files'].items():
        p=folder/name;assert p.stat().st_size==a['bytes'] and sha(p)==a['sha256'],p
    for c in meta['commands']:assert c['exit_code']==0 and sha(folder/c['log'])==c['sha256']
assert sha(C/'stm32_readback.bin')==sha(D/'stm32_readback.bin')=='3868e2fb3b0eaf19bd8e61f0a4bcc34493ce6df77ee2ce40de707fc111dab505'
rows=[json.loads(x) for x in (C/'snapshots.jsonl').read_text().splitlines()]
ss=[x['snapshot'] for x in rows];dd=[json.loads(x)['diagnostics'] for x in (C/'hand_diagnostics.jsonl').read_text().splitlines()]
profile=v['profiles']['powered'];layouts={profile['snapshot']['addresses']['g_b2_snapshot']:profile['snapshot'],profile['hand_diagnostics']['address']:profile['hand_diagnostics']}
decoded={a:[] for a in layouts}
for c in m['commands']:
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
assert all(not s[k] for s in ss for k in ('starts','authorized','faults','icr_fault','first_valid','stby','ccr1','ccr2','pi_enabled_mask'))
counters={k:[ss[0][k],ss[-1][k],ss[-1][k]-ss[0][k]] for k in ('comm_soft','comm_resyncs','icr_stops','uart_errors','parse_errors','overflows','rx_bytes')}
delta_ticks=ss[-1]['tick']-ss[0]['tick']
metrics={k:{'first':dd[0][k],'last':dd[-1][k],'min':min(x[k] for x in dd),'max':max(x[k] for x in dd)} for k in (
    'service_gap','service_gap_max','rx_pending_max','rx_oldest_age_max','rx_slice_bytes_max','rx_slice_ms_max',
    'rx_tail_batches','rx_tail_bytes','rx_left_max','rx_incident_depth','rx_incident_byte_at','rx_incident_at','feedback_ms_max','publish_ms_max','accepted_live')}
events=[];last=None
for s,d in zip(ss,dd):
    if d['comm_at']==last:continue
    last=d['comm_at'];events.append({'tick':s['tick'],'soft':s['comm_soft'],**{k:d[k] for k in ('comm_at','comm_cause','comm_rx_age','comm_beacon_age','service_gap','service_gap_max','accepted_rx_at','accepted_beacon','received_beacon','accepted_live')}})
text=console.read_text();line_counts=collections.Counter(text.splitlines())
assert text.count('B_LITE_BRIDGE wire3 boot=')==1 and text.count('MODE_RESULT')==1
assert 'LOCAL_TX id=1 bytes=11 hex=0a6d6f64652068616e640a command=mode hand' in text
assert 'MODE_RESULT request=1 outcome=10 selected=1 state=0' in text

artifacts={}
def collect(x):
    if isinstance(x,dict):
        if all(k in x for k in ('path','bytes','sha256')):
            p=R/x['path'];assert p.stat().st_size==x['bytes'] and sha(p)==x['sha256'];artifacts[x['path']]={'bytes':x['bytes'],'sha256':x['sha256']}
        for y in x.values():collect(y)
    elif isinstance(x,list):
        for y in x:collect(y)
collect(v)
parent=O.parent/'responsiveness_20261214_01/final_manifest.json';collect(json.loads(parent.read_text()))
assert sha(parent)=='4890dd0e616ba86b4fbd5778102731599590d5d81a81b7d68b315a949e40594c'
old=json.loads((M.parent/'preservation.json').read_text())
for name,a in old['protected_old_artifacts'].items():
    p=R/name;assert p.stat().st_size==a['bytes'] and sha(p)==a['sha256'];artifacts[name]=a
for board in ['powered']:
    verify=json.loads((M.parent/board/'verification.json').read_text())
    assert all(sha(R/n)==h for n,h in verify['source_sha256'].items()),'Production changed during review'
hand=json.loads((parent.parent/'hand/verification.json').read_text())
assert all(sha(R/n)==h for n,h in hand['source_sha256'].items()),'Hand/Bridge/common sources changed'
tag=subprocess.check_output(['git','rev-parse','demo-hand-interactive-v1^{commit}'],cwd=R,text=True).strip()
assert tag=='31c3c96371dd50e0e099d04f2bbbbb7df6796c57'
archive=R/v['rollback']['archive'];assert sha(archive)==v['rollback']['archive_sha256']
report={'status':'RAW/HASH verification PASS; functional communication gate FAIL;37980 NOT approved for powered',
    'original_capture_status':m['status'],'deployment_status':deployment['status'],
    'raw_snapshots_and_companions_verified':[len(ss),len(dd)],'CLI_exit0_verified':len(m['commands']),
    'counter_first_last_delta':counters,'STM_record_span_ms':delta_ticks,'soft_per_STM_minute':counters['comm_soft'][2]*60000/delta_ticks,
    'accepted_first_last':[dd[0]['accepted'],dd[-1]['accepted']],'rejected_first_last':[dd[0]['rejected'],dd[-1]['rejected']],
    'sampled_last_causes':dict(collections.Counter(d['comm_cause'] for d in dd)),
    'cause_limit':'334 sampled last-cause records are all3; not737 individual event traces. RX residence first-event fields remain0; dropped queues are not included in consumed-byte age maximum.',
    'latest_events':events,'metrics':metrics,
    'tail_delta':{'batches':dd[-1]['rx_tail_batches']-dd[0]['rx_tail_batches'],'bytes':dd[-1]['rx_tail_bytes']-dd[0]['rx_tail_bytes']},
    'peer_ID_distinct_counts':{k:len({d[k] for d in dd}) for k in ('packet_bridge_hi','packet_bridge_lo','packet_hand_hi','packet_hand_lo')},
    'session_delta':ss[-1]['session_lo']-ss[0]['session_lo'],'all_sampled_outputs_off_no_fault':True,
    'causal_conclusion':'Extended RX can consume its20ms allowance before non-RX work; unchanged start-to-start20ms guard then correctly reports internal service failure and flushes/retires. Hardware phase maxima support RX-dominated overrun; maxima are not necessarily simultaneous and do not isolate diagnostics vs restriction/parse cost.',
    'console':{'path':rel(console),'bytes':console.stat().st_size,'41_lines':line_counts['41'],
        'rst_prefixed_lines':sum(n for line,n in line_counts.items() if line.startswith('rst:')),
        'exact_repeated_truncated_rst_lines':line_counts['rst:ets Jul 29 2019 12:21:46'],
        'complete_application_boot_banners':1,'first_command_actual_MODE_RESULT':True,
        'interpretation':'Boot-log anomaly preserved, no independent reset count inferred. Stable peer ID during334 samples does not support repetitive Bridge resets as cause of steady-state service storm.'},
    'implementation':'Proposal C before implementation, per user requirement; no production edits or target build in this review'}
(O/'review.json').write_text(json.dumps(report,indent=2)+'\n')
(O/'input_inventory.json').write_text(json.dumps(inventory,indent=2)+'\n')
(O/'preservation.json').write_text(json.dumps({'status':'PASS','artifacts':artifacts,'inputs':len(inventory),
    'V1_commit':tag,'V1_archive_sha256':sha(archive),'production_sources_unchanged':True,'firmware_builds':0,'hardware_access':False,'git_mutations':False},indent=2)+'\n')
print(report['status']);print('samples',len(ss),'CLI',len(m['commands']),'input_files',len(inventory));print('soft/min',report['soft_per_STM_minute']);print('metrics',metrics)
