"""Offline existing evidence verification; no device calls and no original writes."""
from pathlib import Path
import collections
import hashlib
import json
import sys
R=Path(__file__).resolve().parents[6]
sys.path.insert(0,str(R/'tools'))
import b2_hardware as hw
O=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
old=R/'docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/software_20261214_01/final_manifest.json'
layout=json.loads(old.read_text())['profiles']['powered']['snapshot']
address=layout['addresses']['g_b2_snapshot'];fields=layout['fields']
base=R/'docs/testing/evidence/B_LITE/hardware/hand_interactive_v2'
results=[]
for name in ['readiness_once/capture_bdzf9seo','retest_02/capture_2xq663en','retest_03/capture_n7s64g39','retest_03/capture_nssuuahd']:
    folder=base/name;m=json.loads((folder/'manifest.json').read_text())
    rows=[json.loads(x) for x in (folder/'snapshots.jsonl').read_text().splitlines()]
    snapshots=[x['snapshot'] for x in rows];decoded=[]
    for filename,record in m['files'].items():
        p=folder/filename
        assert p.stat().st_size==record['bytes'] and sha(p)==record['sha256'],p
    for c in m['commands']:
        p=folder/c['log'];assert sha(p)==c['sha256'],p
        if c['exit_code'] or '-r32' not in c['argv']:continue
        i=c['argv'].index('-r32')
        if int(c['argv'][i+1],0)!=address:continue
        values=hw.decode(p.read_text(),address,layout['words'])
        d={n:(v if t=='uint32_t' or v<0x80000000 else v-0x100000000) for (t,n),v in zip(fields,values)}
        decoded.append(d)
    assert decoded==snapshots and len(rows)==m['samples'],name
    assert all(hw.safe_snapshot(s,'powered',layout['version']) is None for s in snapshots)
    motions=[];groups=collections.defaultdict(set)
    for generation in sorted({s['generation'] for s in snapshots}):
        active=[s for s in snapshots if s['generation']==generation and s['drive_permit']]
        if not active:continue
        a=active[0]
        stop=next((s for s in snapshots if s['generation']==generation and s['tick']>=a['tick'] and not s['drive_permit'] and s['stop_ms']>=a['start_ms']),None)
        groups[(a['session_hi'],a['session_lo'])].add((a['intent'],a['command'],generation))
        motions.append({'generation':generation,'session':[a['session_hi'],a['session_lo']],
            'intent':a['intent'],'command':a['command'],'start_ms':a['start_ms'],
            'stop_ms':stop['stop_ms'] if stop else None,
            'duration_ms':stop['stop_ms']-a['start_ms'] if stop else None,
            'stop_reason':stop['motion_reason'] if stop else None,
            'targets':sorted({(s['target_right_millirpm'],s['target_left_millirpm']) for s in active}),
            'peak_abs_RPM_milli':[max(abs(s[k]) for s in active) for k in ('speed_right_millirpm','speed_left_millirpm')],
            'max_CCR':[max(s[k] for s in active) for k in ('ccr1','ccr2')]})
    counters={k:[snapshots[0][k],snapshots[-1][k]] for k in ('starts','icr_stops','comm_soft','comm_resyncs','comm_hard','uart_errors','parse_errors','overflows')}
    results.append({'path':str(folder.relative_to(R)),'original_status':m['status'],
        'rows':len(rows),'all_raw_snapshots_equal_JSONL':True,'all_sample_output_gates_valid':True,
        'host_first_last':[rows[0]['host_utc'],rows[-1]['host_utc']],
        'states':sorted({s['icr_state'] for s in snapshots}),
        'fault_values':{k:sorted({s[k] for s in snapshots}) for k in ('icr_fault','faults','first_valid','monitor_reason')},
        'counters':counters,'motions':motions,
        'same_session_multiple_intents':[{'session':session,'intents_commands_generations':sorted(v)} for session,v in groups.items() if len(v)>1],
        'capture_errors':[{'exit_code':c['exit_code'],'log':c['log']} for c in m['commands'] if c['exit_code']],
        'interpretation':'Capture deadline/CLI interruption is a host-capture result, not proof of firmware fault. No physical button timing in these snapshots.'})
identity=base/'identity_live_once/readback_hand_3fd506fn'
proof=json.loads((identity/'result.json').read_text())
baseline=json.loads((O/'baseline.json').read_text());raw=baseline['raw_hardware']
for path,record in raw.items():
    p=R/path
    assert p.stat().st_size==record['bytes'] and sha(p)==record['sha256'],p
report={'captures':results,'identity':proof,'cold_boot_failure_01_exists':(base/'cold_boot_failure_01').exists(),
    'original_hardware_files_unchanged':len(raw),'limitations':[
    'Soft incident counters prove revocation/resynchronization, not a unique RF/UART/IMU root cause.',
    'Stored comm_beacon_ms can belong to an older incident; do not assign every later STOP to that expiry.',
    'No synchronized publisher/central per-event cause in old88-word captures; new companion supplies first software revoke classification.',
    'Operator reports physical held four-direction success separately; raw button state/physical Neutral not measured.',
    'No updated candidate hardware acceptance; no unique cold-boot root cause demonstrated.']}
(O/'hardware_review.json').write_text(json.dumps(report,indent=2)+'\n')
print('PASS offline raw dumps/receipts; original hardware files unchanged:',len(raw))
for x in results:print(x['path'],x['rows'],x['counters'])
