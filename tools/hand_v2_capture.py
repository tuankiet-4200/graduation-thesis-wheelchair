#!/usr/bin/env python3
"""Operator-only HAND V2 capture. No command/motion injection; never run by host tests.
Reads the companion frozen diagnostics using the existing snapshot request/ACK.
"""
import argparse
import json
from pathlib import Path
import time
import b2_hardware as hw

CAUSES = {0: 'unknown', 1: 'proof expiry', 2: 'UART event',
          3: 'service gap', 4: 'RX residence', 5: 'parser event'}


def unpack(text, layout, ack):
    values = hw.decode(text, layout['address'], layout['words'])
    d = dict(zip((name for _, name in layout['fields']), values))
    if d['version'] != layout['version'] or d['ack'] != ack:
        raise RuntimeError('HAND companion version/ACK mismatch; release Hand/remove VM')
    return d


def cue(s, d):
    if s['icr_fault'] or s['faults'] or s['first_valid']:
        return 'FAULT: NHA NUT / CAT VM / GIU EVIDENCE'
    if d['selected'] != 1:
        return 'CHUA HAND: can MODE_RESULT outcome10 selected1'
    if s['drive_permit']:
        return 'MOTION: Neutral hoac nha dead-man de STOP'
    if s['authorized']:
        return 'CHO BANH DUNG: giu huong hien tai; khong co queue huong cu'
    age = (s['tick'] - d['received_at']) & 0xffffffff
    current = (d['packet_session_lo'], d['packet_session_hi']) == (s['session_lo'], s['session_hi'])
    if age > 120 or not current or s['comm_hold']:
        return 'NGUON CHUA FRESH: nha nut / Neutral; khong cho motion'
    if d['control'] and d['neutral']:
        return 'NEUTRAL DA NHAN: giu nut, co the nghieng huong tiep'
    if d['control']:
        return 'CAN NEUTRAL MOI: giu nut, ve Neutral; huong cu khong tu chay lai'
    if d['released'] and d['flags'] == 1 and not d['command']:
        return 'READY: Neutral + NHAN MOI dead-man, roi nghieng huong'
    return 'CHUA QUALIFY: nha nut, giu yen Neutral; doi released/valid'


def main():
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument('--capture', action='store_true')
    p.add_argument('--manifest', type=Path, required=True)
    p.add_argument('--seconds', type=float, default=120)
    p.add_argument('--phase', default='powered')
    a, _ = p.parse_known_args()
    if not a.capture or a.phase != 'powered' or not 10 <= a.seconds <= 300:
        p.error('Capture only: --capture --phase powered --seconds 10..300')
    v = json.loads(a.manifest.read_text())
    layout = v['profiles']['powered']['hand_diagnostics']
    previous = None
    last_incident = None
    print('Operator capture only. Keep VM OFF for baseline. Completion does NOT stop motors.', flush=True)

    def snapshot(event, out, run):
        nonlocal previous, last_incident
        begin = time.monotonic()
        s = event['snapshot']
        d = unpack(run(['-r32', hex(layout['address']), layout['words'] * 4]), layout, s['ack'])
        item = {'host_utc': event['host_utc'], 'snapshot_ack': s['ack'],
                'read_elapsed_s': time.monotonic() - begin, 'diagnostics': d}
        with (out / 'hand_diagnostics.jsonl').open('a') as f:
            f.write(json.dumps(item) + '\n')
        message = cue(s, d)
        if message != previous:
            print(f"tick{s['tick']} {message}", flush=True)
            previous = message
        incident = (s['comm_soft'], d['comm_at'])
        if s['comm_soft'] and incident != last_incident:
            print(f"COMM soft={s['comm_soft']} cause={CAUSES.get(d['comm_cause'], 'unknown')} "
                  f"at={d['comm_at']} rx_age={d['comm_rx_age']} proof_age={d['comm_beacon_age']} "
                  f"service_max={d['service_gap_max']}ms; genuine loss requires new press", flush=True)
            last_incident = incident
        # Finish before the last blocking read crosses the host capture budget.
        # Does not change MCU deadlines or rewrite any previous interrupted result.
        if event['host_elapsed_s'] >= a.seconds - 2:
            print('END: NHA dead-man / CAT VM. Capture completion is not STOP.', flush=True)
            return False
        return None

    hw.main(on_snapshot=snapshot)


if __name__ == '__main__':
    main()
