#!/usr/bin/env python3
"""Offline-only re-decode of saved CLI dumps. Never opens a device."""
from pathlib import Path
import hashlib,json,sys
R=Path(__file__).resolve().parents[5]
sys.path.insert(0,str(R/'tools'))
import b2_hardware as hw
OUT=Path(__file__).resolve().parent
M=R/'docs/testing/evidence/B_LITE/software_20261212_02_comm_recovery/final_manifest.json'
v=json.loads(M.read_text());layout=v['profiles']['vmoff']['snapshot']
image=next(x for x in v['profiles']['vmoff']['artifacts'] if x['path'].endswith('.bin'))
results={}
for name in ['stops_e20qhq9u','stops_0dsigyy2','forward_l5g5wvls','hand-functional_50hszki2']:
    outer=R/'docs/testing/evidence/B_LITE/hardware/comm_recovery_retest'/name
    om=json.loads((outer/'operator_manifest.json').read_text())
    assert om['manifest_sha256']==hw.sha(M)
    for file,rec in om['files'].items():
        p=outer/file;assert p.stat().st_size==rec['bytes'] and hw.sha(p)==rec['sha256'],p
    capture=next(outer.glob('capture_*'));m=json.loads((capture/'manifest.json').read_text())
    assert m['started_manifest_sha256']==hw.sha(M)
    for file,rec in m['files'].items():
        p=capture/file;assert p.stat().st_size==rec['bytes'] and hw.sha(p)==rec['sha256'],p
    assert m['firmware_identity']=={k:image[k] for k in ['bytes','sha256']}
    assert hw.sha(capture/'stm32_readback.bin')==image['sha256']
    rows=[json.loads(x) for x in (capture/'snapshots.jsonl').read_text().splitlines()]
    dumps=[]
    for command in m['commands']:
        p=capture/command['log'];assert hw.sha(p)==command['sha256']
        argv=command['argv']
        if '-r32' not in argv:continue
        at=argv.index('-r32')
        if int(argv[at+1],0)!=layout['addresses']['g_b2_snapshot']:continue
        raw=hw.decode(p.read_text(),layout['addresses']['g_b2_snapshot'],layout['words'])
        dumps.append({field:(word if kind=='uint32_t' or word<0x80000000 else word-0x100000000) for (kind,field),word in zip(layout['fields'],raw)})
    offset=0
    for row in rows:
        # A CLI snapshot poll may retry the request acknowledgement.
        while offset<len(dumps) and dumps[offset]!=row['snapshot']:offset+=1
        assert offset<len(dumps),'Saved row has no matching raw dump'
        offset+=1
        assert hw.safe_snapshot(row['snapshot'],'vmoff',layout['version']) is None
    ss=[x['snapshot'] for x in rows];first,last=ss[0],ss[-1]
    transitions=[{'index':i,'host_elapsed_s':rows[i]['host_elapsed_s'],**{k:ss[i][k] for k in ['tick','icr_state','icr_fault','intent','command','authorized','starts','start_ms','stop_ms','monitor_state','monitor_reason','monitor_trip_ms','icr_stops','faults']}}
                 for i in range(1,len(ss)) if any(ss[i][k]!=ss[i-1][k] for k in ['icr_state','icr_fault','intent','authorized','starts','monitor_state'])]
    mapping={label:sum(s['command']==cmd and s['drive_permit'] and s['authorized'] and s['motion_state']==cmd+1 and s['target_right_millirpm']==right and s['target_left_millirpm']==left and s['starts']>first['starts'] for s in ss)
             for label,cmd,right,left in [('FORWARD',1,30000,30000),('BACKWARD',2,-30000,-30000),('LEFT',3,30000,-30000),('RIGHT',4,-30000,30000)]}
    trips=[]
    for i in range(1,len(ss)):
        s=ss[i]
        if s['monitor_state']==3 and ss[i-1]['monitor_state']!=3 and s['starts']>first['starts']:
            trips.append({'start_ms':s['start_ms'],'trip_ms':s['monitor_trip_ms'],'elapsed_ms':(s['monitor_trip_ms']-s['start_ms'])&0xffffffff,'reason':s['monitor_reason'],'faults':s['faults']})
    events=json.loads((capture/'operator_events.json').read_text())
    results[name]={'capture':str(capture.relative_to(R)),'samples':len(ss),'span_ms':last['tick']-first['tick'],'all_sampled_VM_OFF_invariants':'PASS','delta':{k:last[k]-first[k] for k in ['rx_bytes','uart_errors','parse_errors','overflows','starts','generation','icr_stops','comm_soft','comm_resyncs']},'mapping_samples':mapping,'monitor_trips':trips,'transitions':transitions,'cues':[{'cue':e['cue'],'tick':e['snapshot']['tick']} for e in events], 'original_error':json.loads((outer/'assessment.json').read_text())['error']}
    if name.startswith('stops'):
        fields=[k for k in first if k.startswith('first_')]
        assert all(all(s[k]==first[k] for k in fields) for s in ss),'Historical first record changed'
        assert first['icr_stops']==last['icr_stops']==87 and all(s['stop_ms']==0 for s in ss)
        assert not any(e['cue']=='press2' for e in events)
        results[name]['independent_coverage']={'release_STOP':'PARTIAL / Monitor preempted','Neutral_STOP':'NOT EXERCISED','held_no_resume_after_Neutral_STOP':'NOT EXERCISED','first_record_immutable':True}
assert results['forward_l5g5wvls']['mapping_samples']['FORWARD']>0
assert all(results['hand-functional_50hszki2']['mapping_samples'][label]>0 for label in ['BACKWARD','LEFT','RIGHT'])
tests=R/'docs/testing/evidence/B_LITE/software_20261212_02_comm_recovery/tests/verification.json'
saved=json.loads(tests.read_text());assert saved['status']=='PASS'
for path,sha in saved['source_sha256'].items():assert hw.sha(R/path)==sha,path
for command in saved['commands']:assert hw.sha(R/command['log'])==command['sha256']
result={'status':'OFFLINE VERIFICATION PASS','hardware_access':False,'candidate_manifest_sha256':hw.sha(M),'firmware_identity':{k:image[k] for k in ['bytes','sha256']},'captures':results,'prior_host_tests':{'record':str(tests.relative_to(R)),'source_hashes_verified':len(saved['source_sha256']),'successful_logs':[c['log'] for c in saved['commands'] if c['exit_code']==0],'earlier_failed_attempts_preserved':[c['log'] for c in saved['commands'] if c['exit_code']!=0]}}
(OUT/'saved_verification.json').write_text(json.dumps(result,indent=2)+'\n')
print(result['status'])
for name,rec in results.items():print(name,rec['samples'],rec['mapping_samples'],rec['monitor_trips'],rec['delta'])
