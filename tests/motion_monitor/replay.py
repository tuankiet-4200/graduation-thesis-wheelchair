#!/usr/bin/env python3
"""Actual compiled C replay; source selection/decoder and approved Python oracle remain unchanged.
No device commands. Normal/default mode compares stored results; --write-results
only writes this task's derived CSV/JSON, never original traces or A evidence.
"""
import argparse
import csv
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
A = ROOT / 'docs/testing/evidence/M7_4A_THRESHOLD_REPLAY'
E = ROOT / 'docs/testing/evidence/M7_4B_MOTION_MONITOR'
REASONS = {0: None, 1: 'STARTUP_FAILURE', 2: 'RUNNING_NO_MOTION',
           3: 'SPEED_MISMATCH', 4: 'WRONG_DIRECTION'}


def load(path):
    return json.loads(path.read_text())


def require(value, detail):
    if not value:
        raise AssertionError(detail)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--harness', type=Path, default=Path('build/replay'))
    parser.add_argument('--write-results', action='store_true')
    args = parser.parse_args()
    harness = args.harness.resolve()
    spec = importlib.util.spec_from_file_location('approved_m74a', A / 'replay.py')
    model = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(model)
    # Revalidate all A source identities/results before calling the C executable.
    source = load(A / 'sources.json')
    summary, csv_a = model.analyse(source)
    require(summary == load(A / 'verification.json'), 'A summary changed')
    require(csv_a == (A / 'results.csv').read_text(), 'A CSV changed')
    for entry in load(A / 'manifest.json')['files']:
        require(model.sha(A / entry['path']) == entry['sha256'], 'A manifest changed')
    configurations = {name: item['configuration'] for name, item in summary['sensitivity'].items()}
    rows_out, recommended = [], {}
    parity_checks = 0
    for trial in source['trials']:
        rows, end = model.observations(trial)
        require(rows[0]['t'] == 0, 'First record is not START')
        text_rows = ''.join(
            f"{r['t']} {r['sample_t']} {r['ids'][0]} {r['ids'][1]} "
            f"{r['pos'][0]} {r['pos'][1]} {r['rpm'][0]:.9g} {r['rpm'][1]:.9g} "
            f"{int(r['active'])} {int(r['valid'])}\n" for r in rows)
        for name, cfg in configurations.items():
            tr, tl = trial['command_targets_rpm']
            header = f"{cfg['startup_timeout_ms']} {cfg['mismatch_grace_ms']} {cfg['mismatch_rpm']} {tr} {tl}\n"
            proc = subprocess.run([str(harness)], input=header+text_rows, text=True,
                                  capture_output=True, check=True)
            require(not proc.stderr, proc.stderr)
            reason, mask, at, confirmed, cr, cl, consumed = map(int, proc.stdout.split())
            c_fault = None if reason == 0 else {'reason': REASONS[reason], 'wheel_mask': mask, 'at_ms': at}
            c_confirm = [None if t < 0 else t for t in (cr, cl)]
            expected = model.simulate(rows, end, trial['command_targets_rpm'], cfg)
            require(c_fault == expected['fault'], (name, trial['id'], c_fault, expected['fault']))
            require(c_confirm == expected['startup_confirmed_at_ms'],
                    (name, trial['id'], c_confirm, expected['startup_confirmed_at_ms']))
            require(confirmed == sum(1 << i for i, t in enumerate(c_confirm) if t is not None), 'C mask')
            require(c_fault is None or at < end, 'Extrapolation past termination')
            parity_checks += 4
            result = {'configuration': name, 'trial_id': trial['id'],
                      'fault': REASONS[reason] or 'NONE_OBSERVED', 'wheel_mask': mask,
                      'trip_ms': at if at >= 0 else '', 'termination_ms': end,
                      'A_confirmed_ms': cr if cr >= 0 else '',
                      'B_confirmed_ms': cl if cl >= 0 else '', 'C_rows_consumed': consumed}
            rows_out.append(result)
            if name == 'start440_grace1000':
                recommended[trial['id']] = {'fault': c_fault, 'startup_confirmed_ms': c_confirm,
                                           'termination_ms': end, 'C_rows_consumed': consumed}
    negative = [t for t in source['trials'] if 'VM0' not in t['id'] and t['id'] != 'M72-CC-G9']
    no_trip = [t['id'] for t in negative if recommended[t['id']]['fault'] is None]
    confirmed = [t['id'] for t in negative if all(
        rpm == 0 or recommended[t['id']]['startup_confirmed_ms'][i] is not None
        for i, rpm in enumerate(t['command_targets_rpm']))]
    censored = [t['id'] for t in negative if t['id'] not in confirmed]
    gen9 = recommended['M72-CC-G9']
    require(gen9['fault'] == {'reason': 'STARTUP_FAILURE', 'wheel_mask': 1, 'at_ms': 440}, 'Gen9')
    require(len(no_trip) == 21 and len(confirmed) == 19 and len(censored) == 2, 'Control result')
    result = {'classification': 'M7.4B CODE / HOST / REPLAY VERIFIED; NOT Hardware PASS',
              'HEAD': source['baseline_HEAD'], 'source_trace_count': len(source['trials']),
              'source_record_count': sum(t['records'] for t in source['trials']),
              'configurations': len(configurations), 'C_trial_config_replays': len(rows_out),
              'parity_checks': parity_checks, 'configuration': summary['recommended_provisional_configuration'],
              'Gen9': gen9, 'Gen9_deadline_margin_ms': gen9['termination_ms']-gen9['fault']['at_ms'],
              'powered_negative_controls_no_trip': len(no_trip),
              'powered_controls_startup_confirmed': len(confirmed),
              'powered_controls_startup_censored': censored,
              'recommended_C_replay': recommended,
              'parity': 'Exact fault reason/wheel/time and startup confirmation times for all234 cases. '
                        'C float mismatch intermediate values are not compared bitwise to Python doubles.',
              'limitations': 'Recorded-grid host replay only; no interpolation/extrapolation beyond termination. '
                            'No hardware detector validation, WCET, loaded threshold calibration or root-cause resolution.'}
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=list(rows_out[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows_out)
    if args.write_results:
        E.mkdir(parents=True, exist_ok=True)
        (E / 'replay.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
        (E / 'replay.csv').write_text(stream.getvalue())
    else:
        require(load(E / 'replay.json') == result, 'Stored C summary differs')
        require((E / 'replay.csv').read_text() == stream.getvalue(), 'Stored C CSV differs')
    print(f'PASS actual C replay: {len(rows_out)} trial/config cases, {parity_checks} parity checks; '
          f'26 traces/2861 records; Gen9 A440ms, margin60ms; 21 powered nontrips,19 confirmed,2 censored. '
          'HOST ONLY; NOT hardware detection.')


if __name__ == '__main__':
    main()
