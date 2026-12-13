#!/usr/bin/env python3
"""Offline saved-evidence verification; never connects to a board or runs a CLI."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'PROJECT_STATUS.md').is_file())
sys.path.insert(0, str(ROOT / 'tools'))
import b2_hardware as hw
import b_lite_powered_bench as bench

OUT = Path(__file__).resolve().parent
BASE = ROOT / 'docs/testing/evidence/B_LITE/hardware/powered_bench/bridge_uart_recovery_retest'
MANIFEST = ROOT / 'docs/testing/evidence/B_LITE/BRIDGE_UART_RECOVERY/software_20261213_01/final_manifest.json'
MOTION = ['nzoy17fl', 'xeglh_la', '7vv5x67l', 't5w_l7kd']
FAULT = 'bnanngu6'
CONTEXT = ['xppqluip', '3yk5h5gz', 'tqc5cpn0', 'dniq7vcz', '1ndpa_oj', 'r70y3xlm']

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def check_files(parent, records):
    for name, record in records.items():
        p = parent / name
        assert p.stat().st_size == record['bytes'] and sha(p) == record['sha256'], p

def select(s, keys):
    return {k: s[k] for k in keys.split()}

def delta(a, z, keys):
    return {k: z[k] - a[k] for k in keys.split()}

def wrapped(a, z, bits):
    return ((z - a + (1 << (bits - 1))) % (1 << bits)) - (1 << (bits - 1))

def main():
    candidate = bench.policy.load(MANIFEST)  # Local hashes/configurations only.
    image = next(a for a in candidate['profiles']['powered']['artifacts'] if a['path'].endswith('.bin'))
    layout = candidate['profiles']['powered']['snapshot']
    addr = layout['addresses']
    verified = []
    for suffix in MOTION + [FAULT] + CONTEXT:
        parent = BASE / ('first-forward_' + suffix)
        capture, = parent.glob('capture_*')
        outer = json.loads((parent / 'operator_manifest.json').read_text())
        record = json.loads((capture / 'manifest.json').read_text())
        result = json.loads((parent / 'operator_result.json').read_text())
        assert outer['manifest_sha256'] == record['started_manifest_sha256'] == result['manifest_sha256'] == sha(MANIFEST)
        check_files(parent, outer['files'])
        check_files(capture, record['files'])
        assert sha(capture / 'stm32_readback.bin') == image['sha256']
        assert record['firmware_identity'] == {'bytes': image['bytes'], 'sha256': image['sha256']}
        rows = [json.loads(line) for line in (capture / 'snapshots.jsonl').read_text().splitlines()]
        assert len(rows) == record['samples']
        decoded = []
        for command in record['commands']:
            argv = command['argv']
            assert 'mode=HOTPLUG' in argv and command['exit_code'] == 0
            assert not any(op in argv for op in ['-d', '-rst', '-halt', '-e', '-w8', '-w16'])
            log = capture / command['log']
            assert sha(log) == command['sha256']
            if '-w32' in argv:
                i = argv.index('-w32')
                assert int(argv[i + 1], 0) == addr['g_b2_snapshot_request']
            if '-r32' in argv:
                i = argv.index('-r32')
                if int(argv[i + 1], 0) == addr['g_b2_snapshot']:
                    words = hw.decode(log.read_text(), addr['g_b2_snapshot'], layout['words'])
                    decoded.append({name: x if kind == 'uint32_t' or x < 0x80000000 else x - 0x100000000
                                    for (kind, name), x in zip(layout['fields'], words)})
        cursor = 0
        for row in rows:
            while cursor < len(decoded) and decoded[cursor] != row['snapshot']:
                cursor += 1
            assert cursor < len(decoded), (suffix, 'Saved snapshot does not match ordered raw dump')
            cursor += 1
            assert hw.safe_snapshot(row['snapshot'], 'powered', layout['version']) is None
            assert all(abs(row['snapshot'][k]) <= 200 for k in ['duty_right', 'duty_left'])
        for event in result['events']:
            assert any(event['snapshot'] == row['snapshot'] for row in rows)
        a, z = rows[0]['snapshot'], rows[-1]['snapshot']
        item = dict(case=parent.name, path=str(capture.relative_to(ROOT)), samples=len(rows),
                    target_span_ms=z['tick'] - a['tick'], error=result['error'],
                    files_and_raw_snapshots='PASS', powered_readback_sha256=image['sha256'],
                    first=select(a, 'tick session_lo session_hi starts generation icr_stops comm_soft comm_resyncs comm_hard'),
                    last=select(z, 'tick session_lo session_hi starts generation icr_stops comm_soft comm_resyncs comm_hard icr_fault faults motion_state motion_reason monitor_state monitor_reason intent command authorized drive_permit pi_enabled_mask duty_right duty_left stby ccr1 ccr2 output_inhibited'),
                    delta=delta(a, z, 'rx_bytes uart_errors parse_errors overflows icr_stops comm_soft comm_resyncs comm_hard recoveries starts generation pi_enables'),
                    cues=[dict(cue=e['cue'], tick=e['snapshot']['tick'], host_utc=e['host_utc']) for e in result['events']])
        if suffix in MOTION:
            trial = result['state_driven']['powered_trial']
            start, feedback = trial['start_proof']['snapshot'], trial['feedback_proof']['snapshot']
            cue = next(e for e in result['events'] if e['cue'] == 'release_cut_VM')
            cue_row = next(e for e in rows if e['snapshot'] == cue['snapshot'])
            running = [r['snapshot'] for r in rows if r['snapshot']['authorized'] and r['snapshot']['motion_state'] == 2]
            assert z['starts'] == a['starts'] + 1 and z['generation'] == a['generation'] + 1
            assert all(s['target_right_millirpm'] == s['target_left_millirpm'] == 30000 for s in running)
            assert feedback['monitor_state'] == 2 and feedback['stby'] == 1 and feedback['pi_enabled_mask'] == 3
            assert feedback['speed_right_millirpm'] > 0 and feedback['speed_left_millirpm'] > 0
            assert all(r['snapshot']['first_valid'] == 0 for r in rows)
            assert len({(r['snapshot']['session_hi'], r['snapshot']['session_lo']) for r in rows}) == 1
            assert all(item['delta'][k] == 0 for k in ['uart_errors', 'parse_errors', 'overflows', 'icr_stops', 'comm_soft', 'comm_resyncs', 'comm_hard', 'recoveries'])
            direction = next(e['snapshot'] for e in result['events'] if e['cue'] == 'direction')
            assert direction['intent'] and not direction['authorized'] and direction['sequence'] > a['sequence']
            replay = bench.Capture('first-forward', image)
            replay.cue = lambda *args: None
            begin = next(e['snapshot']['tick'] for e in result['events'] if e['cue'] == 'VM_ON_confirmed')
            replay_error = None
            for row in rows:
                if row['snapshot']['tick'] < begin:
                    continue
                try:
                    replay(row, OUT, None)
                except RuntimeError as ex:
                    replay_error = repr(ex)
                    break
            assert replay_error == result['error'], (suffix, replay_error)
            post = [r['snapshot'] for r in rows if r['snapshot']['tick'] >= cue['snapshot']['tick']]
            assert all(s['intent'] == start['intent'] and s['command'] == 1 and s['authorized'] == 1 for s in post)
            item['motion'] = dict(start_tick=start['start_ms'], generation=start['generation'],
                fresh_intent_cue=select(direction, 'tick intent sequence command authorized'),
                monitor_feedback_after_start_ms=feedback['tick'] - start['start_ms'],
                feedback_rpm=[feedback['speed_right_millirpm'] / 1000, feedback['speed_left_millirpm'] / 1000],
                raw_encoder_delta_right=wrapped(start['raw_a'], z['raw_a'], 32),
                raw_encoder_delta_left=wrapped(start['raw_b'], z['raw_b'], 16),
                running_samples=len(running),
                ranges={k: [min(s[k] for s in running), max(s[k] for s in running)] for k in
                        ['duty_right', 'duty_left', 'ccr1', 'ccr2', 'speed_right_millirpm', 'speed_left_millirpm', 'integral_right_milli', 'integral_left_milli']},
                running_control_delta=running[-1]['controls'] - running[0]['controls'],
                running_refresh_delta=running[-1]['refreshes'] - running[0]['refreshes'],
                after_release_cue_ms=z['tick'] - cue['snapshot']['tick'],
                host_after_release_cue_s=rows[-1]['host_elapsed_s'] - cue_row['host_elapsed_s'],
                start_to_last_ms=z['tick'] - start['start_ms'],
                post_cue_sequence_delta=z['sequence'] - cue['snapshot']['sequence'],
                existing_helper_saved_snapshot_replay='PASS: exact recorded error reproduced',
                acceptance='Physical motion/encoder/Monitor milestone observed; release STOP NOT VERIFIED; complete trial FAIL',
                physical_VM_timing='Unknown per attempt; operator reports some began with VM already ON')
        if suffix == FAULT:
            first = {k: z[k] for k in z if k.startswith('first_')}
            assert all({k: r['snapshot'][k] for k in first} == first for r in rows)
            assert z['faults'] == 8 and z['icr_fault'] == 4 and z['monitor_reason'] == 1
            assert first['first_monitor_trip_ms'] - first['first_monitor_start_ms'] == 440
            assert a['tick'] - first['first_tick'] == 12325
            assert all(r['snapshot']['starts'] == r['snapshot']['generation'] == 6 and
                       r['snapshot']['start_ms'] == first['first_monitor_start_ms'] for r in rows)
            assert all(bench.policy.inhibited(r['snapshot']) for r in rows)
            item['immutable_first_fault'] = first
            item['fault_precedes_first_snapshot_ms'] = a['tick'] - first['first_tick']
            item['operator_outside_capture_action'] = 'Operator confirms Dead-man/FORWARD was attempted directly before starting the PC helper. The pre-existing startup fault is consistent with that unrecorded attempt; physical VM/feedback conditions at the trip remain unknown.'
            item['K0_recovery'] = 'Not observed; one K0 cue then KeyboardInterrupt, recoveries delta0'
        if suffix in CONTEXT:
            context = result['state_driven'].get('abort_context') or {}
            item['abort_context'] = context
            assert context.get('counter_rollback') is False
        verified.append(item)
    sources = ['tools/b_lite_powered_bench.py', 'firmware/common/icr/icr_lite.c',
               'firmware/stm32_controller/ICRMotion/Src/icr_motion.c',
               'firmware/stm32_controller/ICRMotion/Src/icr_motion_hw.c',
               'firmware/stm32_controller/MotionMonitor/Src/motion_monitor.c']
    for source in sources:
        assert sha(ROOT / source) == candidate['source_sha256'][source], source
    output = dict(status='PASS offline evidence verification; hardware trials retain failures/limitations',
                  candidate_manifest=str(MANIFEST.relative_to(ROOT)), manifest_sha256=sha(MANIFEST),
                  snapshot_schema='v3 /88 words /352 bytes', captures=verified,
                  main_five_snapshots=sum(x['samples'] for x in verified[:5]),
                  source_sha256={p: sha(ROOT / p) for p in sources},
                  operator_followup='Operator confirms Dead-man was not released during the four motion trials and release cues were missed. This corroborates continued FORWARD; no released-input STOP defect established.',
                  operator_final_capture_followup='Before first-forward_bnanngu6 the operator pressed Dead-man and gestured FORWARD without running a PC test. FIRST_FAULT precedes the first saved snapshot by12325ms. The helper later observed the latch and cued K0; no evidence attributes this startup trip to the helper or Bridge.',
                  limitations=['No GPIO/last_packet flags in v3 snapshot; no physical release latency measurement.',
                               'No per-attempt physical VM timing reconstructed.',
                               'Monitor first cause for generation6 predates final capture; its physical trigger/wheel mask not recorded.',
                               'comm_rx_ms/comm_beacon_ms are retained proof timestamps, not necessarily latest RX/beacon.'])
    (OUT / 'verification.json').write_text(json.dumps(output, indent=2) + '\n')
    print('PASS: local candidate/full readback/file hashes, ordered raw snapshots and output invariants;')
    print(f'{len(verified)} captures; main five={output["main_five_snapshots"]} snapshots; four exact helper replays; immutable Monitor record.')
    print('No hardware accessed; no hardware acceptance upgraded by this verification.')

if __name__ == '__main__':
    main()
