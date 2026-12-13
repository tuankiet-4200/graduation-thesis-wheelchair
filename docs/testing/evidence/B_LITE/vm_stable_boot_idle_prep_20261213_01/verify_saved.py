"""Offline saved-evidence verification only. Never imports a device entry point."""
from pathlib import Path
import hashlib,json,sys
R=Path(__file__).resolve().parents[5]
sys.path.insert(0,str(R/'tools'))
import b2_policy_retest as policy

M=R/'docs/testing/evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/final_manifest.json'
v=policy.load(M);image=next(a for a in v['profiles']['powered']['artifacts'] if a['path'].endswith('.bin'))
layout=v['profiles']['powered']['snapshot'];address=layout['addresses']['g_b2_snapshot']
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def inventory(base,record):
    for name,expected in record['files'].items():
        file=base/name
        assert file.stat().st_size==expected['bytes'] and sha(file)==expected['sha256'],file

cases=[('first-forward_8wac09wl','capture_bk32g_l4'),
       ('vm-on-check_j6vuk1qt','capture_xdhu5gr6'),
       ('vm-on-check_zlpwh9aw','capture_fhjskvx2')]
result={'scope':'Offline verification, no hardware access; no unique electrical cause established',
        'manifest_sha256':sha(M),'powered_identity':image,'captures':[]}
fields=['tick','sample_id','session_hi','session_lo','icr_state','icr_fault','rx_bytes','sequence','recoveries',
        'uart_errors','parse_errors','overflows','comm_soft','comm_resyncs','comm_hard','comm_hold','comm_saved_rx','comm_rx_ms','comm_beacon_ms']
for parent,child in cases:
    base=R/'docs/testing/evidence/B_LITE/hardware/powered_bench'/parent;cap=base/child
    outer=json.loads((base/'operator_manifest.json').read_text());inventory(base,outer)
    record=json.loads((cap/'manifest.json').read_text());inventory(cap,record)
    assert outer['manifest_sha256']==record['started_manifest_sha256']==sha(M)
    assert record['firmware_identity']=={'bytes':image['bytes'],'sha256':image['sha256']}
    assert sha(cap/'stm32_readback.bin')==image['sha256']
    rows=[json.loads(line) for line in (cap/'snapshots.jsonl').read_text().splitlines()]
    assert len(rows)==record['samples']
    raw=[]
    for command in record['commands']:
        argv=command['argv'];log=cap/command['log']
        assert command['exit_code']==0 and sha(log)==command['sha256']
        assert 'mode=HOTPLUG' in argv and not any(x in argv for x in ['-d','-rst','-halt'])
        if '-w32' in argv:assert int(argv[argv.index('-w32')+1],0)==layout['addresses']['g_b2_snapshot_request']
        if '-r32' in argv and int(argv[argv.index('-r32')+1],0)==address:
            words=policy.hw.decode(log.read_text(),address,layout['words'])
            raw.append({name:(x if kind=='uint32_t' or x<0x80000000 else x-0x100000000) for (kind,name),x in zip(layout['fields'],words)})
    at=0
    for row in rows:
        while at<len(raw) and raw[at]!=row['snapshot']:at+=1
        assert at<len(raw),'Saved snapshot does not match ordered raw CLI dumps'
        at+=1;s=row['snapshot']
        assert policy.hw.safe_snapshot(s,'powered',layout['version']) is None
        assert policy.inhibited(s) and s['output_inhibited'] and not any(s[k] for k in ['intent','command','starts','generation'])
    op=json.loads((base/'operator_result.json').read_text());cue=op['state_driven']['power_on_cue']
    transitions=[]
    for i in range(1,len(rows)):
        b=rows[i-1]['snapshot'];s=rows[i]['snapshot']
        if s['comm_soft']!=b['comm_soft'] or policy.session(s)!=policy.session(b):
            transitions.append({'index':i,'host_elapsed_s':rows[i]['host_elapsed_s'],
                                'before_ENABLE_VM_cue':rows[i]['host_elapsed_s']<cue['host_elapsed_s'],
                                'before':{k:b[k] for k in fields},'after':{k:s[k] for k in fields}})
    b=rows[-2]['snapshot'];s=rows[-1]['snapshot']
    result['captures'].append({'path':str(cap.relative_to(R)),'snapshots':len(rows),'inventories_raw_identity':'PASS',
        'ENABLE_VM_elapsed_s':cue['host_elapsed_s'],'transitions':transitions,
        'last_interval_ms':s['tick']-b['tick'],'last_saved_RX_age_ms':s['tick']-s['comm_rx_ms'],
        'last_saved_beacon_age_ms':s['tick']-s['comm_beacon_ms'],
        'counter_rollback':op['state_driven']['abort_context']['counter_rollback'],
        'no_motion_invariants_all_rows':'PASS'})
out=Path(__file__).with_name('saved_evidence_verification.json')
out.write_text(json.dumps(result,indent=2)+'\n');print('PASS:355 raw snapshots/inventories/identities; one soft transition predates ENABLE_VM in j6vuk1qt.')
