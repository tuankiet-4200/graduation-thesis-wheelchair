#!/usr/bin/env python3
"""Offline consolidation; saved dumps only, never calls a programmer or MCU."""
from pathlib import Path
import hashlib
import json
import sys

R=next(p for p in Path(__file__).resolve().parents if (p/'PROJECT_STATUS.md').is_file())
sys.path.insert(0,str(R/'tools'))
import b2_hardware as hw
import b_lite_powered_bench as bench

O=Path(__file__).resolve().parent
B=R/'docs/testing/evidence/B_LITE/hardware/powered_bench/bridge_uart_recovery_retest'
M=R/'docs/testing/evidence/B_LITE/BRIDGE_UART_RECOVERY/software_20261213_01/final_manifest.json'
MATCHED={'first-backward_pvh5rnxx','first-backward_yqku7blz','first-backward_weh4j1j7',
         'first-left_u2xsbxo3','first-left_wwhp83io','first-right_cwdxoy5b'}
MISMATCH='first-right_a_t1cjcw'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def files(parent,table):
    for name,record in table.items():
        p=parent/name
        assert p.stat().st_size==record['bytes'] and sha(p)==record['sha256'],p
def select(s,keys):return {k:s[k] for k in keys.split()}
def wrapped(a,z,bits):return ((z-a+(1<<(bits-1)))%(1<<bits))-(1<<(bits-1))

def main():
    manifest=bench.policy.load(M);record=manifest['profiles']['powered'];layout=record['snapshot']
    image=next(a for a in record['artifacts'] if a['path'].endswith('.bin'))
    cases=[];endpoints={}
    for parent in sorted(B.iterdir()):
        if not any(parent.name.startswith(prefix) for prefix in ['first-backward_','first-left_','first-right_']):continue
        capture,=parent.glob('capture_*')
        raw=json.loads((capture/'manifest.json').read_text());result=json.loads((parent/'operator_result.json').read_text())
        outer=json.loads((parent/'operator_manifest.json').read_text())
        assert outer['manifest_sha256']==raw['started_manifest_sha256']==result['manifest_sha256']==sha(M)
        assert result['helper_sha256']==sha(O/'b_lite_powered_bench.py.before')
        files(parent,outer['files']);files(capture,raw['files'])
        rows=[json.loads(s) for s in (capture/'snapshots.jsonl').read_text().splitlines()] if (capture/'snapshots.jsonl').exists() else []
        assert len(rows)==raw['samples'];decoded=[]
        for command in raw['commands']:
            argv=command['argv'];log=capture/command['log']
            assert sha(log)==command['sha256'] and 'mode=HOTPLUG' in argv
            assert not any(op in argv for op in ['-d','-rst','-halt','-e','-w8','-w16'])
            if command['exit_code']:
                assert command['exit_code']==1 and 'DEV_USB_COMM_ERR' in log.read_text(errors='replace') and not rows
            if '-w32' in argv:assert int(argv[argv.index('-w32')+1],0)==layout['addresses']['g_b2_snapshot_request']
            if '-r32' in argv and int(argv[argv.index('-r32')+1],0)==layout['addresses']['g_b2_snapshot']:
                words=hw.decode(log.read_text(),layout['addresses']['g_b2_snapshot'],layout['words'])
                decoded.append({name:x if kind=='uint32_t' or x<0x80000000 else x-0x100000000
                                for (kind,name),x in zip(layout['fields'],words)})
        cursor=0
        for event in rows:
            while cursor<len(decoded) and decoded[cursor]!=event['snapshot']:cursor+=1
            assert cursor<len(decoded),(parent.name,'Raw snapshot mismatch');cursor+=1
            assert hw.safe_snapshot(event['snapshot'],'powered',layout['version']) is None
            assert all(abs(event['snapshot'][k])<=200 for k in ['duty_right','duty_left'])
        if raw['firmware_identity']:
            assert raw['firmware_identity']=={'bytes':image['bytes'],'sha256':image['sha256']}
            assert sha(capture/'stm32_readback.bin')==image['sha256']
        else:assert not rows
        item={'case':parent.name,'capture':str(capture.relative_to(R)),'hashes_raw_identity':'PASS within available evidence',
              'samples':len(rows),'error':result['error'],'direction':result.get('direction'),
              'classification':'START not exercised' if not rows else 'No new START / pre-motion interruption'}
        if rows:
            S=[e['snapshot'] for e in rows];a,z=S[0],S[-1]
            endpoints[parent.name]=(a,z)
            item['delta']={k:z[k]-a[k] for k in ['starts','generation','request','pi_enables','icr_stops','rx_bytes','uart_errors','parse_errors','overflows','comm_soft','comm_resyncs','comm_hard','recoveries']}
            item['first']=select(a,'tick starts generation request icr_stops')
            item['last']=select(z,'tick command motion_state motion_reason authorized drive_permit pi_enabled_mask duty_right duty_left stby ccr1 ccr2 monitor_state monitor_reason icr_fault faults')
            active=[(i,s) for i,s in enumerate(S) if s['starts']>a['starts']]
            item['post_START_STOP_samples']=0
            if active:
                i,s=active[0];before=S[i-1]
                item['classification']='Operator mismatch RIGHT requested / LEFT performed' if parent.name==MISMATCH else 'Correct directional START; helper false negative'
                item['START']=select(s,'tick start_ms starts generation request command motion_state motion_reason target_right_millirpm target_left_millirpm authorized drive_permit pi_enabled_mask duty_right duty_left electrical_a electrical_b stby ccr1 ccr2 raw_a raw_b sample_id sample_ms feedback_valid speed_right_millirpm speed_left_millirpm monitor_state monitor_reason icr_fault faults first_valid first_tick')
                item['START']['age_ms']=s['tick']-s['start_ms']
                item['START']['last_preSTART_to_START_raw_delta']=[wrapped(before['raw_a'],s['raw_a'],32),wrapped(before['raw_b'],s['raw_b'],16)]
                item['START']['last_preSTART_spacing_ms']=s['tick']-before['tick']
                after=[q for _,q in active]
                item['post_START_STOP_samples']=sum(1 for q in after if q['icr_stops']>s['icr_stops'] and bench.policy.inhibited(q) and not q['command'] and not q['intent'])
                assert item['post_START_STOP_samples']==0 and item['delta']['icr_stops']==0
                if parent.name in MATCHED:
                    direction=result['direction'];command,right,left,_=bench.policy.DIRECTIONS[direction]
                    intent=next(e['snapshot'] for e in result['events'] if e['cue']=='direction')
                    press=next(e['snapshot'] for e in result['events'] if e['cue']=='press')
                    checks={'starts':s['starts']==a['starts']+1,'generation':s['generation']==a['generation']+1,
                            'request':s['request']==press['request']+1,'fresh_source_progress':bench.policy.progressed(s,intent),
                            'ICR_RUNNING':s['icr_state']==2,'authorized_drive':s['authorized']==s['drive_permit']==1,
                            'PI_enabled':s['pi_enabled_mask']==3,'command':s['command']==command,
                            'motion_state_hardcoded_FORWARD':s['motion_state']==2,'motion_reason_STARTED':s['motion_reason']==2,
                            'right_target':s['target_right_millirpm']==right,'left_target':s['target_left_millirpm']==left}
                    assert [k for k,v in checks.items() if not v]==['motion_state_hardcoded_FORWARD']
                    assert s['motion_state']=={'backward':3,'left':4,'right':5}[direction]
                    assert len(active)==1 and i==len(S)-1 and s['monitor_state']==1
                    item['old_START_checks']=checks
                    item['corrected_START_checks']='PASS; only expected Motion state corrected, ICR/Monitor states unchanged'
                else:
                    assert parent.name==MISMATCH and s['command']==3 and s['motion_state']==4
                    assert s['target_right_millirpm']==30000 and s['target_left_millirpm']==-30000
            first={k:z[k] for k in z if k.startswith('first_')}
            assert all({k:e['snapshot'][k] for k in first}==first for e in rows)
            item['first_fault_immutable']=True
            assert item['delta']['icr_stops']==0
        cases.append(item)
    assert len(cases)==16 and len([c for c in cases if c['case'] in MATCHED])==6
    previous=R/'docs/testing/evidence/B_LITE/powered_motion_progress_review_20261213_01/verification.json'
    forward=json.loads(previous.read_text());assert forward['manifest_sha256']==sha(M)
    forward_cases=[c for c in forward['captures'] if 'motion' in c]
    assert len(forward_cases)==4
    gaps=[]
    for earlier,later in [('first-backward_pvh5rnxx','first-backward_yqku7blz'),
                          ('first-backward_yqku7blz','first-backward_weh4j1j7'),
                          ('first-left_u2xsbxo3','first-left_wwhp83io')]:
        a=endpoints[earlier][1];z=endpoints[later][0]
        assert z['tick']>a['tick'] and z['sample_id']>a['sample_id'] and z['generation']==a['generation'] and z['session_hi']==a['session_hi']
        gaps.append({'from':earlier,'to':later,'unsampled_gap_ms':z['tick']-a['tick'],
                     'raw_encoder_delta_right_left':[wrapped(a['raw_a'],z['raw_a'],32),wrapped(a['raw_b'],z['raw_b'],16)],
                     'STOP_counter_delta':z['icr_stops']-a['icr_stops'],
                     'limitation':'Supports displacement between captures; no timed motion/Monitor/release trace, no independent Dead-man STOP PASS'})
    out={'classification':'M9.1 four-direction physical motion observed/operator-confirmed; full powered safety NOT accepted',
         'firmware_manifest':str(M.relative_to(R)),'manifest_sha256':sha(M),'snapshot_schema':'v3/88 words/352 bytes',
         'cases':cases,'previous_FORWARD':{'verification':str(previous.relative_to(R)),'sha256':sha(previous),'captures':forward_cases},
         'inter_capture_displacements':gaps,
         'physical_milestone':{'FORWARD':'Operator confirmed + four saved encoder/Monitor RUNNING proofs',
                               'BACKWARD':'Operator confirmed + correct START/targets and inter-capture displacement; sampled first-START speed0 and Monitor STARTUP only',
                               'LEFT':'Operator confirmed + correct START/targets/PWM and initial signed encoder feedback; Monitor STARTUP only',
                               'RIGHT':'Operator confirmed + correct START/targets/PWM and initial signed encoder feedback; Monitor STARTUP only'},
         'STOP':'No valid post-START Dead-man release STOP found in16 captures; no STOP counter increase or safe ending after motion',
         'active_communication_loss':'Not exercised; six other nonempty captures interrupted before a new START',
         'operator_mismatch':'RIGHT test with LEFT gesture is not a confirmed firmware defect',
         'hardware_access_by_Codex':False,'firmware_build_flash':False}
    (O/'verification.json').write_text(json.dumps(out,indent=2)+'\n')
    print(f'PASS offline:16 captures/{sum(c["samples"] for c in cases)} raw snapshots, exact hashes/readbacks, six isolated helper state failures; no valid post-START STOP.')

if __name__=='__main__':main()
