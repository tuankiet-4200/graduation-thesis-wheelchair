#!/usr/bin/env python3
"""Offline scoped STOP closeout. Reads saved evidence; never executes a CLI."""
from pathlib import Path
import hashlib
import json
import sys

R=next(p for p in Path(__file__).resolve().parents if (p/'PROJECT_STATUS.md').is_file())
sys.path.insert(0,str(R/'tools'))
import b2_hardware as hw
import b_lite_powered_bench as bench

O=Path(__file__).resolve().parent
P=R/'docs/testing/evidence/B_LITE/hardware/powered_bench/bridge_uart_recovery_retest/first-backward_bib2ze16'
C=P/'capture_armf7ans'
M=R/'docs/testing/evidence/B_LITE/BRIDGE_UART_RECOVERY/software_20261213_01/final_manifest.json'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def select(s,keys):return {k:s[k] for k in keys.split()}
def wrapped(a,z,bits):return ((z-a+(1<<(bits-1)))%(1<<bits))-(1<<(bits-1))

def main():
    manifest=bench.policy.load(M);layout=manifest['profiles']['powered']['snapshot']
    image=next(a for a in manifest['profiles']['powered']['artifacts'] if a['path'].endswith('.bin'))
    raw=json.loads((C/'manifest.json').read_text());result=json.loads((P/'operator_result.json').read_text())
    outer=json.loads((P/'operator_manifest.json').read_text())
    originals={p:sha(p) for p in P.rglob('*') if p.is_file()}
    assert outer['manifest_sha256']==raw['started_manifest_sha256']==result['manifest_sha256']==sha(M)
    for parent,records in [(P,outer['files']),(C,raw['files'])]:
        for name,record in records.items():
            p=parent/name;assert p.stat().st_size==record['bytes'] and sha(p)==record['sha256'],p
    assert raw['firmware_identity']=={'bytes':image['bytes'],'sha256':image['sha256']}
    assert sha(C/'stm32_readback.bin')==image['sha256']
    decoded=[]
    for command in raw['commands']:
        args=command['argv'];log=C/command['log']
        assert command['exit_code']==0 and sha(log)==command['sha256'] and 'mode=HOTPLUG' in args
        assert not any(op in args for op in ['-d','-rst','-halt','-e','-w8','-w16'])
        if '-w32' in args:assert int(args[args.index('-w32')+1],0)==layout['addresses']['g_b2_snapshot_request']
        if '-r32' in args and int(args[args.index('-r32')+1],0)==layout['addresses']['g_b2_snapshot']:
            words=hw.decode(log.read_text(),layout['addresses']['g_b2_snapshot'],layout['words'])
            decoded.append({name:x if kind=='uint32_t' or x<0x80000000 else x-0x100000000
                            for (kind,name),x in zip(layout['fields'],words)})
    E=[json.loads(s) for s in (C/'snapshots.jsonl').read_text().splitlines()]
    assert len(E)==raw['samples']==246;S=[e['snapshot'] for e in E];cursor=0
    for s in S:
        while cursor<len(decoded) and decoded[cursor]!=s:cursor+=1
        assert cursor<len(decoded),'Saved snapshot must match an ordered raw dump';cursor+=1
        assert hw.safe_snapshot(s,'powered',layout['version']) is None
        assert all(abs(s[k])<=200 for k in ['duty_right','duty_left'])
    for event in result['events']:assert event['snapshot'] in S
    trial=result['state_driven']['powered_trial']
    start=trial['start_proof']['snapshot'];moving=trial['feedback_proof']['snapshot']
    before=trial['stop_proof']['before']['snapshot'];stop=trial['stop_proof']['inhibited']['snapshot']
    cut=next(e['snapshot'] for e in result['events'] if e['cue']=='cut_VM');late=S[-1]
    assert all(s in S for s in [start,moving,before,stop,cut])
    assert start['starts']==start['generation']==14 and start['starts']==S[0]['starts']+1
    assert start['command']==2 and start['motion_state']==3
    assert start['target_right_millirpm']==start['target_left_millirpm']==-30000
    assert moving['monitor_state']==2 and moving['pi_enabled_mask']==3 and moving['authorized']==moving['drive_permit']==moving['stby']==1
    assert moving['speed_right_millirpm']<0 and moving['speed_left_millirpm']<0
    assert moving['duty_right']<0 and moving['duty_left']<0 and moving['ccr1']>0 and moving['ccr2']>0
    assert stop['icr_stops']==before['icr_stops']+1 and stop['session_lo']==before['session_lo']+1
    assert stop['comm_soft']==before['comm_soft'] and not stop['icr_fault'] and not stop['faults']
    post=[s for s in S if s['tick']>=stop['tick']]
    assert len(post)==132
    assert all(bench.policy.inhibited(s) and s['output_inhibited'] and not s['command'] and not s['intent'] for s in post)
    assert all(s['starts']==s['generation']==14 and not s['icr_fault'] and not s['faults'] for s in post)
    assert cut['stationary_ms']>=200 and cut['speed_right_millirpm']==cut['speed_left_millirpm']==0
    assert cut['icr_state']==1 and not cut['comm_hold'] and bench.policy.progressed(cut,stop)
    assert all((s['raw_a'],s['raw_b'])==(stop['raw_a'],stop['raw_b']) for s in post)
    assert late['tick']>cut['tick'] and late['comm_soft']==cut['comm_soft']+1 and late['comm_hold']==1
    assert late['session_lo']==cut['session_lo']+1 and late['comm_hard']==0
    assert all(s[k]==S[0][k] for s in S for k in ['uart_errors','parse_errors','overflows','comm_hard'])
    first_fields={k:S[0][k] for k in S[0] if k.startswith('first_')}
    assert all({k:s[k] for k in first_fields}==first_fields for s in S)
    assert result['error']=="RuntimeError('New communication incident: RELEASE and CUT VM; no retry')"
    assert result['state_driven']['powered_trial']['phase']=='WAIT_REPORT'
    assert not result['trial_sequence_complete'] and trial['operator_report'] is None and trial['ending'] is None
    confirmation=json.loads((O/'operator_confirmation.json').read_text())
    assert confirmation['original_operator_result_sha256']==sha(P/'operator_result.json')
    assert confirmation['original_capture_manifest_sha256']==sha(C/'manifest.json')
    assert confirmation['confirmation']=='YES YES' and all(confirmation['observations'].values())
    assert all(sha(p)==digest for p,digest in originals.items()),'Original evidence cannot change'
    keys='tick command intent authorized drive_permit pi_enabled_mask duty_right duty_left stby ccr1 ccr2 output_inhibited stationary_ms monitor_state monitor_reason starts generation icr_stops session_lo comm_hold comm_soft comm_resyncs comm_hard uart_errors parse_errors overflows icr_fault faults sequence rx_bytes raw_a raw_b speed_right_millirpm speed_left_millirpm'
    out={'scope':'Independent BACKWARD physical motion and Dead-man release STOP; raw overall FAIL retained',
         'Dead_man_release_STOP':'Hardware PASS within secured unloaded bench scope: saved evidence + explicit post-capture operator confirmation',
         'BACKWARD_motion':'Hardware observed: operator confirmation + signed targets/PWM/encoder/Monitor RUNNING',
         'original_overall_error':result['error'],'original_raw_evidence_modified':False,
         'original_operator_report_remains':None,'post_capture_confirmation':'operator_confirmation.json',
         'capture':str(C.relative_to(R)),'samples':len(S),'powered_firmware_sha256':image['sha256'],
         'manifest_sha256':sha(M),'schema':'v3 /88words /352bytes',
         'start':select(start,keys),'confirmed_motion':select(moving,keys),
         'before_STOP':select(before,keys),'inhibited_STOP':select(stop,keys),'stationary_cut_cue':select(cut,keys),
         'late_incident':select(late,keys),
         'timing_ms':{'target_start':start['start_ms'],'Monitor_confirmation_first_seen':moving['tick']-start['start_ms'],
                      'active_to_inhibit_snapshot_spacing':stop['tick']-before['tick'],
                      'late_incident_after_inhibit':late['tick']-stop['tick'],
                      'late_incident_after_cut_cue':late['tick']-cut['tick']},
         'raw_encoder_delta_start_to_inhibit':[wrapped(start['raw_a'],stop['raw_a'],32),wrapped(start['raw_b'],stop['raw_b'],16)],
         'post_STOP_inhibited_samples':len(post),'no_new_START_after_STOP':True,'first_fault_record_unchanged':True,
         'late_incident_classification':'Separate recoverable idle communication incident during WAIT_REPORT; no hard latch/output enable/restart; unique cause unresolved',
         'latency_limit':'No physical GPIO/VM edge timestamp.122ms is SWD snapshot spacing, not physical STOP latency.',
         'active_communication_loss':'PENDING / DEFERRED by latest operator decision; late idle incident is not active-loss acceptance',
         'future_loss_window':'Requested actual5–10s bench action window. Current request bound4s and host active guard3s cannot supply it just by extending a helper wait; design separately without relaxing link/STOP/Monitor protection.',
         'ground_full_B2_MOTOR_STARTUP_01':'Still OPEN; deferral is not a safety PASS',
         'hardware_access_build_flash_by_Codex':False,
         'original_file_hashes':{str(p.relative_to(P)):digest for p,digest in originals.items()}}
    (O/'verification.json').write_text(json.dumps(out,indent=2)+'\n')
    print('PASS offline:246 original snapshots/hashes/readback; source STOP and132 inhibited samples; independent Dead-man STOP accepted with separate operator YES YES. Overall FAIL unchanged.')

if __name__=='__main__':main()
