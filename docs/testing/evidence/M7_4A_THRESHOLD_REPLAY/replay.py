"""Hypothetical design replay on existing recorded samples;NOT firmware/host PASS.
No resampling/extrapolation/device operations. STOP/deadline/completion preempt.
Acquisition timestamps govern persistence; wall clock governs startup deadline.
Duplicates earn no persistence. Qualification is checked before timeout at equality.
Tie priority: wrong-direction, startup, running no-motion, mismatch. Default checks stored results;
--write-results regenerates only this analysis's JSON/CSV after source validation.
"""
from pathlib import Path
import argparse, csv, hashlib, io, json, math, sys
D = Path(__file__).resolve().parent
R = D.parents[3]
sys.path.insert(0, str(R / 'tools'))
import m72_pi, m73_motion
KEYS = ('right_a', 'left_b')

def load(p):
    return json.loads(p.read_text())

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def need(ok, message):
    if not ok:
        raise ValueError(message)

def observations(trial):
    raw = R / trial['raw']
    doc = R / trial['JSON']
    need(sha(raw) == trial['raw_sha256'] and sha(doc) == trial['JSON_sha256'], 'Original trace changed')
    decoded = (m72_pi if trial['format'] == 'M72' else m73_motion).decode_trace(raw.read_bytes())
    j = load(doc)
    need(decoded['header'] == j['header'] and decoded['records'] == j['records'], 'Raw/JSON mismatch')
    h = decoded['header']
    out = []
    need(len(decoded['records']) == trial['records'], 'Record count mismatch')
    for rec in decoded['records']:
        active = rec['state'] == 2 if trial['format'] == 'M72' else bool(rec['permit_flags'] & 1)
        if rec['tick_ms'] >= h['termination_ms']:
            active = False
        if trial['format'] == 'M72':
            pos = [(-1 if i == 0 else 1) * rec[k]['position'] for i, k in enumerate(KEYS)]
            rpm = [rec[k]['measured'] for k in KEYS]
            valid = all((rec[k]['feedback_flags'] & 7 == 7 and rec[k]['age_ms'] <= 20 for k in KEYS))
        else:
            pos = [rec[k]['normalized_position'] for k in KEYS]
            rpm = [rec[k]['measured_rpm'] for k in KEYS]
            valid = all((rec[k]['flags'] & 15 == 15 and rec[k]['error'] == 0 and (rec[k]['age_ms'] <= 20) for k in KEYS))
        valid = valid and rec['right_a']['sample_count'] == rec['left_b']['sample_count'] and (rec['right_a']['age_ms'] == rec['left_b']['age_ms'])
        target_key = 'target' if trial['format'] == 'M72' else 'target_rpm'
        need(not active or [rec[k][target_key] for k in KEYS] == trial['command_targets_rpm'], 'Active targets changed within trace')
        out.append({'t': rec['tick_ms'] - h['start_ms'], 'sample_t': rec['tick_ms'] - h['start_ms'] - max((rec[k]['age_ms'] for k in KEYS)), 'ids': tuple((rec[k]['sample_count'] for k in KEYS)), 'pos': pos, 'rpm': rpm, 'active': active, 'valid': valid and all((v is not None and math.isfinite(v) for v in rpm))})
    return (out, h['termination_ms'] - h['start_ms'])

def simulate(rows, end, targets, cfg):
    direction = [1 if t > 0 else -1 if t < 0 else 0 for t in targets]
    commanded = [i for i in range(2) if direction[i]]
    established = [False, False]
    confirmation = [None, None]
    start_since = [None, None]
    start_pos = [0, 0]
    low_since = [None, None]
    wrong_since = [None, None]
    wrong_pos = [0, 0]
    last_ids = None
    last_t = None
    mismatch_since = None
    fault = None
    gapmax = 0
    duplicates = 0
    coverage = {'running_low': 0, 'mismatch': 0, 'wrong_direction': 0}
    max_mismatch = 0.0
    max_bad = {'running_low_ms': 0, 'mismatch_ms': 0, 'wrong_direction_ms': 0}
    candidate = False
    available = [r['t'] for r in rows if r['active']]
    first5 = [None, None]
    for row in rows:
        now = row['t']
        if not row['active']:
            break
        if not row['valid']:
            fault = {'reason': 'UPSTREAM_FEEDBACK_INVALID', 'wheel_mask': 3, 'at_ms': now}
            break
        if last_t is not None:
            gapmax = max(gapmax, now - last_t)
            if now - last_t > 50:
                fault = {'reason': 'OBSERVATION_GAP_UNSUPPORTED', 'wheel_mask': 3, 'at_ms': now}
                break
        last_t = now
        events = []
        fresh = row['ids'] != last_ids
        if not fresh:
            duplicates += 1
        q = [direction[i] * row['rpm'][i] for i in range(2)]
        if fresh:
            last_ids = row['ids']
            sample = max(0, row['sample_t'])
            for i in commanded:
                if first5[i] is None and q[i] >= 5:
                    first5[i] = now
                if not established[i]:
                    if q[i] >= cfg['startup_rpm']:
                        if start_since[i] is None:
                            start_since[i] = sample
                            start_pos[i] = row['pos'][i]
                        if sample - start_since[i] >= cfg['startup_confirm_ms'] and direction[i] * (row['pos'][i] - start_pos[i]) >= cfg['startup_confirm_counts'] and (now <= cfg['startup_timeout_ms']):
                            established[i] = True
                            confirmation[i] = now
                    else:
                        start_since[i] = None
            coverage['wrong_direction'] += 1
            for i in commanded:
                if q[i] < -cfg['wrong_rpm']:
                    if wrong_since[i] is None:
                        wrong_since[i] = sample
                        wrong_pos[i] = row['pos'][i]
                    span = sample - wrong_since[i]
                    max_bad['wrong_direction_ms'] = max(max_bad['wrong_direction_ms'], span)
                    if span >= cfg['wrong_persist_ms'] and -direction[i] * (row['pos'][i] - wrong_pos[i]) >= cfg['wrong_counts']:
                        events.append(('WRONG_DIRECTION', 1 << i))
                else:
                    wrong_since[i] = None
            for i in commanded:
                if established[i]:
                    coverage['running_low'] += 1
                    if q[i] < cfg['running_min_rpm']:
                        if low_since[i] is None:
                            low_since[i] = sample
                        span = sample - low_since[i]
                        max_bad['running_low_ms'] = max(max_bad['running_low_ms'], span)
                        if span >= cfg['running_persist_ms']:
                            events.append(('RUNNING_NO_MOTION', 1 << i))
                    else:
                        low_since[i] = None
            if len(commanded) == 2 and all(established) and (now >= cfg['mismatch_grace_ms']):
                coverage['mismatch'] += 1
                u = [abs(v) for v in targets]
                mismatch = abs(q[0] * u[1] - q[1] * u[0]) / max(u)
                max_mismatch = max(max_mismatch, mismatch)
                if mismatch > cfg['mismatch_rpm']:
                    if mismatch_since is None:
                        mismatch_since = max(sample, cfg['mismatch_grace_ms'])
                    span = sample - mismatch_since
                    max_bad['mismatch_ms'] = max(max_bad['mismatch_ms'], span)
                    if span >= cfg['mismatch_persist_ms']:
                        events.append(('SPEED_MISMATCH', 3))
                else:
                    mismatch_since = None
        pending = [i for i in commanded if not established[i]]
        if pending and now >= cfg['startup_timeout_ms']:
            events.append(('STARTUP_FAILURE', sum((1 << i for i in pending))))
        if events:
            priority = {'WRONG_DIRECTION': 0, 'STARTUP_FAILURE': 1, 'RUNNING_NO_MOTION': 2, 'SPEED_MISMATCH': 3}
            reason = min(events, key=lambda event: priority[event[0]])[0]
            mask = 0
            for why, which in events:
                if why == reason:
                    mask |= which
            fault = {'reason': reason, 'wheel_mask': mask, 'at_ms': now}
            break
    return {'fault': fault, 'startup_confirmed_at_ms': confirmation, 'unestablished_wheels': [i for i in commanded if not established[i]], 'first_observed_signed5rpm_ms': first5, 'original_termination_ms': end, 'latest_available_active_record_ms': max(available) if available else None, 'fault_precedes_original_termination': bool(fault and fault['at_ms'] < end), 'startup_timeout_preempted_or_unobserved': not fault and any((not established[i] for i in commanded)), 'detector_observation_counts': coverage, 'maximum_eligible_pair_mismatch_rpm': max_mismatch, 'maximum_bad_spans': max_bad, 'max_record_gap_ms': gapmax, 'duplicate_observations_ignored': duplicates}

def analyse(source):
    for item in source['reviewed_source_files'] + source['decoder_files']:
        need(sha(R / item['path']) == item['sha256'], 'Reviewed source changed:' + item['path'])
    need(len({t['raw_sha256'] for t in source['trials']}) == len(source['trials']), 'Duplicate source trace')
    base = {'monitor_nominal_period_ms': 20, 'max_accepted_owner_gap_ms': 50, 'startup_rpm': 5, 'startup_timeout_ms': 440, 'startup_confirm_ms': 60, 'startup_confirm_counts': 6, 'running_min_rpm': 2, 'running_persist_ms': 200, 'mismatch_rpm': 8, 'mismatch_persist_ms': 300, 'mismatch_grace_ms': 1000, 'wrong_rpm': 2, 'wrong_persist_ms': 100, 'wrong_counts': 4, 'recovery_stationary_ms': 200}
    configs = {}
    for t in [400, 420, 440, 450, 500]:
        configs[f'start{t}_grace1000'] = {**base, 'startup_timeout_ms': t}
    for grace in [0, 500]:
        configs[f'start440_grace{grace}'] = {**base, 'mismatch_grace_ms': grace}
    for threshold in [6, 10]:
        configs[f'start440_mismatch{threshold}'] = {**base, 'mismatch_rpm': threshold}
    simulations = {}
    grid = []
    input_stats = []
    for trial in source['trials']:
        rows, end = observations(trial)
        input_stats.append({'id': trial['id'], 'records': trial['records'], 'termination_ms': end, 'VM_OFF': 'VM0' in trial['id']})
        for name, cfg in configs.items():
            result = simulate(rows, end, trial['command_targets_rpm'], cfg)
            simulations[name, trial['id']] = result
            fault = result['fault']
            grid.append({'configuration': name, 'trial_id': trial['id'], 'original_outcome_reason': trial['original_outcome_reason'], 'counterfactual_fault': fault['reason'] if fault else 'NONE_OBSERVED', 'fault_wheel_mask': fault['wheel_mask'] if fault else 0, 'fault_at_ms': fault['at_ms'] if fault else '', 'reference_termination_ms': end, 'startup_A_ms': result['startup_confirmed_at_ms'][0], 'startup_B_ms': result['startup_confirmed_at_ms'][1], 'unestablished_wheels': json.dumps(result['unestablished_wheels']), 'startup_censored': int(result['startup_timeout_preempted_or_unobserved']), 'mismatch_observations': result['detector_observation_counts']['mismatch'], 'max_mismatch_rpm': result['maximum_eligible_pair_mismatch_rpm']})
    recommended = {t['id']: simulations['start440_grace1000', t['id']] for t in source['trials']}
    need(recommended['M72-CC-G9']['fault'] == {'reason': 'STARTUP_FAILURE', 'wheel_mask': 1, 'at_ms': 440}, 'Gen9 recommended replay differs')
    need(simulations['start500_grace1000', 'M72-CC-G9']['fault'] is None, '500ms must not be claimed before original deadline')
    negative = [t['id'] for t in source['trials'] if 'VM0' not in t['id'] and t['id'] != 'M72-CC-G9']
    need(len(negative) == 21 and all((recommended[uid]['fault'] is None for uid in negative)), 'Recommended design trips a legitimate control')
    sensitivity = {}
    for name, cfg in configs.items():
        false = [uid for uid in negative if simulations[name, uid]['fault']]
        sensitivity[name] = {'configuration': cfg, 'negative_controls_with_hypothetical_fault': [{'trial': uid, **simulations[name, uid]['fault']} for uid in false], 'negative_controls_startup_confirmed': sum((not simulations[name, uid]['unestablished_wheels'] for uid in negative)), 'negative_controls_startup_censored': [uid for uid in negative if simulations[name, uid]['startup_timeout_preempted_or_unobserved']], 'Gen9': simulations[name, 'M72-CC-G9']['fault']}
    confirm = [v for uid in negative for v in recommended[uid]['startup_confirmed_at_ms'] if v is not None]
    summary = {'scope': 'M7.4A DESIGN/OFFLINE REPLAY ONLY;not hardware detection,firmware implementation or approved thresholds', 'baseline_HEAD': source['baseline_HEAD'], 'source_trial_count': len(source['trials']), 'source_record_count': sum((t['records'] for t in source['trials'])), 'unique_powered_trials': 22, 'VM_OFF_logic_fixtures': 4, 'negative_powered_controls': 21, 'recommended_provisional_configuration': base, 'recommended_replay': recommended, 'sensitivity': sensitivity, 'healthy_latest_observed_startup_confirmation_ms': max(confirm), 'Gen9_500ms_conclusion': 'No early detection. All records at/after original500ms termination are ineligible;latest active record480ms. Proposed500ms threshold cannot be claimed to detect before an equal motion deadline.', 'latency_note': '440ms gives observed Gen9 trip440ms,60ms before original500ms. Conditional owner gap<=50ms gives startup deadline evaluation by490ms;normal20ms cadence gives<460ms. This is a software scheduling assumption,not target WCET or measured physical latency.', 'negative_control_note': 'No hypothetical trip in21 legitimate powered controls under recommended semantics. Two100ms trials end before startup confirmation and are censored,not successful startup validation. Only four long dual-wheel trials reach mismatch grace+300ms persistence.', 'positive_evidence_coverage': 'Gen9 supports startup-failure replay only. Running-stall,persistent mismatch and meaningful wrong-direction positive hardware examples are absent;no sensitivity/recall claim. VM0 zero-input trips are intentional counterfactual injection fixtures,not false positives or firmware detections.', 'sampling_limitations': 'Recorded20ms points cannot establish truth at missing10ms samples or continuous real behavior. No resampling/interpolation. Confirmation uses sample timestamps(tick-age),clock deadlines use record tick. STOP/deadline/completion preempt. Replay stops at first hypothetical fault;later original behavior is not a predicted monitored trajectory.', 'input_stats': input_stats, 'source_configuration_conflict': 'M72C-C reports3A fuse/main switch;M73 closure prose says no external fuse. Current source configuration needs operator reconciliation before future powered/ground approval;do not infer either from trace.'}
    text = io.StringIO(newline='')
    writer = csv.DictWriter(text, fieldnames=list(grid[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(grid)
    return (summary, text.getvalue())

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--write-results', action='store_true')
    args = p.parse_args()
    summary, csv_text = analyse(load(D / 'sources.json'))
    if args.write_results:
        (D / 'verification.json').write_text(json.dumps(summary, indent=2, ensure_ascii=False, allow_nan=False) + '\n')
        (D / 'results.csv').write_text(csv_text)
    else:
        need(load(D / 'verification.json') == summary, 'Replay summary mismatch')
        need((D / 'results.csv').read_text() == csv_text, 'Replay CSV mismatch')
        if (D / 'manifest.json').exists():
            for item in load(D / 'manifest.json')['files']:
                need(sha(D / item['path']) == item['sha256'], 'Analysis manifest changed')
    print('PASS reproducible M7.4A design replay:26 unique traces/2861 records,9 candidate configurations;Gen9 startup440ms hypothetical,500ms censored;no recommended trip in21 legitimate powered controls. NOT firmware/hardware verification.')
if __name__ == '__main__':
    main()
