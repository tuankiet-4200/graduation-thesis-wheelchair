#!/usr/bin/env python3
"""Explicit USER-OPERATED powered bench diagnostics; never flash/halt/reset.

Only inspect is offline. Hardware motion requires established source protection
and --source-protection-confirmed; the flag cannot verify physical protection.
Use boot/stationary checks with VM physically disconnected before any motion.
"""
import argparse
import json
from pathlib import Path
import tempfile
import time
import xml.etree.ElementTree as ET
import m63a_vmoff as vmoff

PROFILE = 'M6_Motor_Encoder_Powered_Bench'
ELF = vmoff.PROJECT / PROFILE / ('STM32_GPIO_Register_' + PROFILE + '.elf')


def inspect_powered(elf):
    vmoff.require(elf.name == 'STM32_GPIO_Register_' + PROFILE + '.elf',
                  'Select the explicitly named powered-profile ELF')
    # Reuse offline symbol extraction; it ALSO requires the old VM-OFF profile0.
    # No changes/overrides to the VM-OFF helper or its device guards.
    info = vmoff.inspect_elf(elf)
    configs = ET.parse(vmoff.PROJECT / '.cproject').findall('./storageModule/cconfiguration')
    found = [c for c in configs if c.find('storageModule').get('name') == PROFILE]
    vmoff.require(len(found) == 1, 'Powered profile missing/ambiguous')
    values = [v.get('value', '') for v in found[0].findall('.//listOptionValue')]
    vmoff.require([v for v in values if v.startswith('M6_BENCH_ALLOW_VM=')] ==
                  ['M6_BENCH_ALLOW_VM=1'] * 3, 'Powered profile VM definitions must be1')
    vmoff.require(values.count('STM32_M6_MOTOR_ENCODER_POWERED_BENCH=1') == 3,
                  'Missing explicit powered profile marker')
    return {**info, 'profile': PROFILE, 'profile_vm': 1}


def validate_powered(data):
    vmoff.require(data['version'] == 0x60301 and data['allow_vm'] == 1,
                  'Wrong running artifact: expected integrated ABI60301 and allow_vm1')


def healthy_idle(data):
    validate_powered(data)
    vmoff.require(data['faults'] == data['encoder_error'] == 0 and data['position_valid'] == 1,
                  'Encoder continuity/init invalid or fault latched')
    vmoff.require(data['state'] == data['enabled'] == data['running'] == data['compare'] == 0,
                  'Not disabled with zero compare')


class PoweredProbe(vmoff.Probe):
    """Reuses allowlisted RAM transport, with SEPARATE powered validation/capture."""
    def guard(self):
        validate_powered(vmoff.decode(self.read(self.symbols['g_m6_me_status'], 88)))

    def capture(self, label):
        self.guard()  # Immutable words only; live struct is not atomic.
        cap, snap = (self.symbols[n] for n in ('g_m6_me_snapshot_request', 'g_m6_me_snapshot'))
        identifier = ((self.word(cap) + 1) & 0xFFFFFFFF) or 1
        self.write(cap, identifier)
        for _ in range(4):
            raw = self.read(snap, 88)
            data = vmoff.decode(raw)
            if data['snapshot_id'] != identifier or data['publish_seq'] % 2:
                continue
            if self.word(snap + 80) != data['publish_seq']:
                continue
            validate_powered(data)
            (self.folder / (label + '.bin')).write_bytes(raw)
            report = {**self.info, 'label': label, 'status': data,
                      'verification': 'OBSERVATION ONLY; no automatic hardware PASS'}
            (self.folder / (label + '.json')).write_text(json.dumps(report, indent=2) + '\n')
            print(json.dumps(report, indent=2), flush=True)
            return data
        raise RuntimeError('No matching coherent frozen snapshot; do not retry motion')


def operate(probe, action, protection_confirmed=False):
    if action in ('forward', 'reverse'):
        vmoff.require(protection_confirmed, 'Motion blocked: source protection must be established first')
    base = probe.symbols['g_m6_me_input']
    if action in ('boot', 'capture'):
        data = probe.capture(action)
        if action == 'boot':
            healthy_idle(data)
            import struct
            vmoff.require(struct.unpack('<II', probe.read(base, 8)) == (1, 0),
                          'Not untouched boot stop1/request0')
            print('Boot predicates observed. Real encoder functionality is not inferred from validity.')
        return
    if action == 'stop':
        probe.guard()
        probe.write(base, 1)
        data = probe.capture('stop_after')
        vmoff.require(data['state'] in (0, 3) and data['enabled'] == data['running'] == data['compare'] == 0,
                      'Commanded safe state not observed; physically cut VM')
        return
    before = probe.capture('before')
    healthy_idle(before)
    seq = before['last_sequence'] + 1
    vmoff.require(seq + 1 <= 0xFFFFFF, 'Sequence exhausted; no wrap/replay')
    request = ((seq + 1) << 8) | (2 if action == 'forward' else 3)
    try:
        probe.write(base, 0)
        start = time.monotonic()
        probe.write(base + 4, (seq << 8) | 1)
        vmoff.require(time.monotonic() - start < 4, 'ENABLE CLI too slow; direction NOT sent')
        probe.write(base + 4, request)  # Exactly ONE request; no retries/reversal loop.
        time.sleep(0.15)  # Host wait only; firmware pulse remains100ms.
        after = probe.capture('after')
        healthy_idle(after)
        vmoff.require(after['acknowledged'] == request and after['last_sequence'] == seq + 1 and
                      after['reason'] == 3, 'Expected EXPIRED/ack terminal state not observed')
        print('Signed position change:', after['position_count'] - before['position_count'])
        print('Sampling:', (after['sample_count'] - before['sample_count']) & 0xFFFFFFFF,
              'attempts over', (after['sample_tick_ms'] - before['sample_tick_ms']) & 0xFFFFFFFF, 'ms')
        print('Zero change is NOT declared a stall fault; terminal state is NOT a PWM duration measurement.')
    finally:
        probe.write(base, 1)  # Hold STOP even after failure. Never clear faults/rearm.


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('inspect', 'boot', 'capture', 'stop', 'forward', 'reverse'))
    parser.add_argument('--sn', help='Verified ST-LINK serial, required for hardware actions')
    parser.add_argument('--elf', type=Path, default=ELF)
    parser.add_argument('--source-protection-confirmed', action='store_true',
                        help='User attests adequate source protection is established; not an electrical verification')
    args = parser.parse_args()
    if args.action in ('forward', 'reverse'):
        vmoff.require(args.source_protection_confirmed, 'Source protection prerequisite not confirmed; no hardware access')
    info = inspect_powered(args.elf.resolve())
    if args.action == 'inspect':
        print(json.dumps(info, indent=2))
        return
    vmoff.require(bool(args.sn) and args.sn != 'YOUR_STLINK_SERIAL', 'Select verified serial with --sn')
    folder = Path(tempfile.mkdtemp(prefix='m63c_powered_' + args.action + '_'))
    (folder / 'elf_info.json').write_text(json.dumps(info, indent=2) + '\n')
    print('Evidence directory:', folder, flush=True)
    try:
        operate(PoweredProbe(args.sn, info, folder), args.action, args.source_protection_confirmed)
    finally:
        print('Evidence directory:', folder, flush=True)


if __name__ == '__main__':
    try:
        main()
    except (RuntimeError, OSError, vmoff.subprocess.SubprocessError) as error:
        raise SystemExit(str(error))
