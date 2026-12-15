"""Offline raw receipt verification; no programmer or serial API called."""
from pathlib import Path
import collections
import hashlib
import json
import re
import subprocess
import sys
R=Path(__file__).resolve().parents[6];O=Path(__file__).resolve().parent
sys.path.insert(0,str(R/'tools'))
import b2_hardware as hw
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rel=lambda p:str(p.relative_to(R))
base=R/'docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/responsiveness'
root=base/'capture_influence/compare_wg_dz1qn';comparison=json.loads((root/'comparison.json').read_text())
M=R/'docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/responsiveness_20261214_01/final_manifest.json'
manifest=json.loads(M.read_text());profile=manifest['profiles']['powered'];captures=[];inventory={}
for folder in [root,base/'console']:
    for p in folder.rglob('*'):
        if p.is_file():inventory[rel(p)]={'bytes':p.stat().st_size,'sha256':sha(p)}
for p in sorted(root.glob('**/manifest.json')):
    m=json.loads(p.read_text());assert m['started_manifest_sha256']==sha(M)
    for name,a in m['files'].items():
        f=p.parent/name;assert f.stat().st_size==a['bytes'] and sha(f)==a['sha256'],f
    for c in m['commands']:assert c['exit_code']==0 and sha(p.parent/c['log'])==c['sha256']
    expected={profile['snapshot']['addresses']['g_b2_snapshot']:profile['snapshot'],profile['hand_diagnostics']['address']:profile['hand_diagnostics']}
    decoded={a:[] for a in expected}
    for c in m['commands']:
        args=c['argv']
        if '-r32' not in args:continue
        i=args.index('-r32');address=int(args[i+1],0)
        if address not in expected:continue
        l=expected[address];values=hw.decode((p.parent/c['log']).read_text(),address,l['words'])
        decoded[address].append({n:(v if t=='uint32_t' or v<0x80000000 else v-0x100000000) for (t,n),v in zip(l['fields'],values)})
    rows=[json.loads(x) for x in (p.parent/'snapshots.jsonl').read_text().splitlines()]
    ds=[json.loads(x)['diagnostics'] for x in (p.parent/'hand_diagnostics.jsonl').read_text().splitlines()]
    ss=[x['snapshot'] for x in rows]
    assert decoded[profile['snapshot']['addresses']['g_b2_snapshot']]==ss
    assert decoded[profile['hand_diagnostics']['address']]==ds
    assert len(ss)==len(ds)==m['samples']
    assert all(a['ack']==b['ack'] and a['tick']==b['tick'] for a,b in zip(ss,ds))
    assert all(hw.safe_snapshot(s,'powered',profile['snapshot']['version']) is None for s in ss)
    assert all(not s[k] for s in ss for k in ('starts','authorized','first_valid','faults','icr_fault','stby','ccr1','ccr2','pi_enabled_mask'))
    assert sha(p.parent/'stm32_readback.bin')==profile['artifacts'][1]['sha256']
    events=[];previous=None
    for a,b in zip(ss,ds):
        if b['comm_at']==previous:continue
        previous=b['comm_at'];events.append({'sample_tick':a['tick'],'soft':a['comm_soft'],**{k:b[k] for k in ('comm_at','comm_cause','comm_rx_age','comm_beacon_age','stop_at','service_gap_max')}})
    captures.append({'path':rel(p.parent),'original_status':m['status'],'samples':len(ss),'CLI_all_exit0':len(m['commands']),
        'raw88_and29_match_JSONL':True,'events':events})

for name,a,b in [('quiet',comparison['phases']['before_quiet'],comparison['phases']['after_quiet']),('live',comparison['phases']['after_quiet'],comparison['phases']['live_last'])]:
    measured=comparison[name];sa,sb=a['snapshot'],b['snapshot'];da,db=a['diagnostics'],b['diagnostics']
    assert measured['STM_elapsed_ms']==sb['tick']-sa['tick']
    for k,x in measured['deltas'].items():assert x==(sb[k]-sa[k] if k in sa else db[k]-da[k])
    assert measured['source_progressed']

console=base/'console/console_k6xdbzzx.log';text=console.read_text(errors='replace')
lines=[x for x in text.splitlines() if 'mode hand' in x and x[:4]=='2026']
acks=[x for x in text.splitlines() if 'MODE_RESULT' in x]
assert len(lines)==2 and len(acks)==1 and 'request=1 outcome=10 selected=1 state=0' in acks[0]

def function(source,name):
    at=source.index(name+'(');start=source.rfind('\n',0,at)+1;end=source.index('\n}',at)+2
    return source[start:end]
same=[]
for path,names in [
 ('firmware/esp32_bridge/main/app_b_lite.c',['console_poll','status_report']),
 ('firmware/esp32_components/espnow_link/espnow_link.c',['rl_poll','rl_event']),
 ('firmware/common/icr/icr_lite.c',['icr_bridge_status','icr_bridge_receive','icr_bridge_take','icr_hand_status'])]:
    old=subprocess.check_output(['git','show','demo-hand-interactive-v1:'+path],cwd=R).decode().replace('\r\n','\n')
    current=(R/path).read_text()
    for name in names:
        a,b=function(old,name),function(current,name)
        same.append({'path':path,'function':name,'same_as_V1':a==b})
assert all(x['same_as_V1'] for x in same)

report={'status':'PASS offline raw/comparison arithmetic/unchanged V1 transport-function checks',
    'captures':captures,'comparison':{k:comparison[k] for k in ('status','quiet','live')},
    'quiet_last_residence_ms_before_endpoint':comparison['quiet']['last_incident_age_at_end_ms'],
    'SWD_conclusion':'Residence event111547 predates the post-quiet endpoint by10904ms; polling is not necessary. One unequal pair does not prove polling improves reliability.',
    'console':{'path':rel(console),'host_send_lines':lines,'central_result_lines':acks,
        'mode_sequence_semantics':'Allocated only by successful vbl_mode, persistent across vbl_reset; not a keypress counter.',
        'observed_input_fate':'Unknown: no Bridge raw-input/line/queue/TX-stage records. Do not assert first was dropped or processed.',
        'source_findings':'Parser can silently discard an overflowing unterminated line. Missing context warns without allocation. Allocated transaction timeout preserves sequence, next queues2.',
        'host_characterization_is_not_wire_receipt':True},
    'V1_transport_functions':same,
    'RCA':'Reproduced nominal64-byte service splitting a legitimate98-byte HELLO+Hand burst: deferred tail can exceed20ms despite17ms service intervals. Fix targets this scheduler limitation; physical attribution of every event/proof delay remains unmeasured.',
    'preserved_candidate_manifest_sha256':sha(M),'no_hardware_access':True}
(O/'review.json').write_text(json.dumps(report,indent=2)+'\n')
(O/'input_inventory.json').write_text(json.dumps(inventory,indent=2)+'\n')
print(report['status']);print('capture sample counts',[x['samples'] for x in captures]);print('inputs',len(inventory))
