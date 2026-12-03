#!/usr/bin/env python3
"""User-operated M6.3A VM-OFF diagnostics. No flash, reset, halt or VM writes.

Only `inspect` is offline. Other actions contact the explicitly selected probe.
One operator, no concurrent debugger/snapshot writer. Physical VM and real C1/C2
MUST remain disconnected; this program cannot verify physical wiring.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path
import struct
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / 'firmware/stm32_controller'
ELF = PROJECT / 'M6_Motor_Encoder_Bench/STM32_GPIO_Register_M6_Motor_Encoder_Bench.elf'
PLUGINS = Path('/opt/st/stm32cubeide_2.2.0/plugins')
FIELDS = ('version', 'state', 'reason', 'acknowledged', 'last_sequence',
          'enabled', 'running', 'allow_vm', 'compare', 'tick_ms', 'raw_count',
          'delta_count', 'position_count', 'sample_count', 'sample_gap_ms',
          'encoder_error', 'position_valid', 'faults', 'snapshot_id',
          'publish_seq', 'sample_tick_ms')
SIZES = {'g_m6_me_input': 8, 'g_m6_me_status': 88,
         'g_m6_me_snapshot': 88, 'g_m6_me_snapshot_request': 4}


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def find_tool(name):
    matches = list(PLUGINS.glob('*/tools/bin/' + name))
    require(len(matches) == 1, f'Expected exactly one installed {name}: {matches}')
    return str(matches[0])


def inspect_elf(elf):
    configs = ET.parse(PROJECT / '.cproject').findall('./storageModule/cconfiguration')
    config = [c for c in configs if c.find('storageModule').get('name') == 'M6_Motor_Encoder_Bench']
    require(len(config) == 1, 'Integrated profile missing/ambiguous')
    vm = [v.get('value') for v in config[0].findall('.//listOptionValue')
          if v.get('value', '').startswith('M6_BENCH_ALLOW_VM=')]
    require(vm == ['M6_BENCH_ALLOW_VM=0'] * 3, 'Profile must remain VM=0')
    require(elf.is_file(), f'Build the working profile first: {elf}')
    output = subprocess.check_output([find_tool('arm-none-eabi-nm'), '-S',
                                      '--defined-only', str(elf)], text=True)
    symbols = {}
    for line in output.splitlines():
        words = line.split()
        if len(words) == 4 and words[3] in SIZES:
            address, size = int(words[0], 16), int(words[1], 16)
            require(size == SIZES[words[3]], f'Wrong ABI size: {line}')
            require(address % 4 == 0 and 0x20000000 <= address and
                    address + size <= 0x20020000, f'Unexpected symbol address: {line}')
            symbols[words[3]] = address
    require(set(symbols) == set(SIZES), 'Required ELF symbols missing')
    return {'elf': str(elf), 'elf_sha256': hashlib.sha256(elf.read_bytes()).hexdigest(),
            'profile_vm': 0, 'symbols': symbols,
            'symbols_hex': {name: f'0x{address:08x}' for name, address in symbols.items()}}


def decode(data):
    require(len(data) == 88, 'Incomplete 88-byte status')
    return dict(zip(FIELDS, struct.unpack('<11Iiq8I', data)))


def validate_vm(data):
    require(data['version'] == 0x00060301, 'Unexpected running firmware version')
    require(data['allow_vm'] == 0, 'Refusing diagnostics/motion writes: allow_vm is not zero')


def healthy_idle(data):
    validate_vm(data)
    require(data['faults'] == 0 and data['encoder_error'] == 0 and
            data['position_valid'] == 1, 'Encoder not initialized/valid or fault latched')
    require(data['state'] == 0 and data['enabled'] == 0 and
            data['running'] == 0 and data['compare'] == 0, 'Motor is not disabled/CCR zero')


class Probe:
    def __init__(self, serial, info, folder):
        self.cli = find_tool('STM32_Programmer_CLI')
        self.serial, self.info, self.folder = serial, info, folder
        self.symbols = info['symbols']
        self.calls = 0

    def call(self, *arguments):
        self.calls += 1
        command = [self.cli, '-c', 'port=SWD', 'sn=' + self.serial,
                   'mode=HOTPLUG', *map(str, arguments)]
        log = self.folder / f'cli_{self.calls:03}.log'
        with log.open('w') as output:
            output.write(json.dumps(command) + '\n')
            output.flush()
            result = subprocess.run(command, stdout=output, stderr=subprocess.STDOUT, timeout=30)
        require(result.returncode == 0, f'CubeProgrammer failed; see {log}')

    def read(self, address, size):
        path = self.folder / f'read_{self.calls + 1:03}.bin'
        self.call('-u', hex(address), size, path)
        require(path.is_file(), f'CubeProgrammer did not export {path}')
        data = path.read_bytes()
        require(len(data) == size, f'Unexpected upload length: {path}')
        return data

    def word(self, address):
        return struct.unpack('<I', self.read(address, 4))[0]

    def write(self, address, value):
        # Only mailbox words and the diagnostic capture ID are writable here.
        base = self.symbols['g_m6_me_input']
        require(address in (base, base + 4, self.symbols['g_m6_me_snapshot_request']),
                'Write outside allowed diagnostic/mailbox words')
        require(0 <= value <= 0xFFFFFFFF, 'Not a uint32')
        self.call('-w32', hex(address), hex(value))

    def guard(self):
        # Only invariant words are checked from this non-atomic live read.
        validate_vm(decode(self.read(self.symbols['g_m6_me_status'], 88)))

    def capture(self, label):
        self.guard()
        cap = self.symbols['g_m6_me_snapshot_request']
        snap = self.symbols['g_m6_me_snapshot']
        identifier = (self.word(cap) + 1) & 0xFFFFFFFF
        if identifier == 0:
            identifier = 1
        self.write(cap, identifier)
        for _ in range(4):
            raw = self.read(snap, 88)
            data = decode(raw)
            if data['snapshot_id'] != identifier or data['publish_seq'] % 2:
                continue
            if self.word(snap + 80) != data['publish_seq']:
                continue
            validate_vm(data)
            (self.folder / (label + '.bin')).write_bytes(raw)
            report = {**self.info, 'label': label, 'status': data,
                      'verification': 'OBSERVATION ONLY; pending user evidence review'}
            (self.folder / (label + '.json')).write_text(json.dumps(report, indent=2) + '\n')
            print(json.dumps(report, indent=2), flush=True)
            return data
        raise RuntimeError('No coherent matching frozen snapshot; keep VM OFF, inspect logs')


def operate(probe, action, label=None):
    if action in ('capture', 'boot'):
        data = probe.capture(label or action)
        if action == 'boot':
            healthy_idle(data)
            require(data['raw_count'] == 0 and data['position_count'] == 0,
                    'Boot count is not zero; inspect input/noise, do not reset to hide it')
            mailbox = struct.unpack('<II', probe.read(probe.symbols['g_m6_me_input'], 8))
            require(mailbox == (1, 0), 'Not untouched boot mailbox stop=1/request=0')
            print('Boot predicates match; this is not a hardware PASS declaration.')
        return
    base = probe.symbols['g_m6_me_input']
    if action == 'stop':
        probe.guard()
        probe.write(base, 1)
        after = probe.capture('stop_after')  # Fault status remains visible, never cleared.
        require(after['state'] in (0, 3) and after['compare'] == 0 and
                after['enabled'] == 0 and after['running'] == 0, 'STOP did not reach commanded safe state')
        return
    if action == 'held_stop':
        before = probe.capture('held_stop_before')
        healthy_idle(before)
        require(probe.word(base) == 1, 'Hold STOP first; this test never releases it')
        sequence = before['last_sequence'] + 1
        require(sequence <= 0xFFFFFF, 'Sequence exhausted')
        request = (sequence << 8) | 1
        probe.write(base + 4, request)  # ENABLE while STOP remains held.
        after = probe.capture('held_stop_after')
        healthy_idle(after)
        require(after['acknowledged'] == request and after['last_sequence'] == sequence and
                after['reason'] == 2, 'Held STOP predicates do not match')
        return
    before = probe.capture('pulse_before')
    healthy_idle(before)
    sequence = before['last_sequence'] + 1
    require(sequence + 1 <= 0xFFFFFF, 'Sequence exhausted; no wrap/replay permitted')
    direction = 2 if action == 'forward' else 3
    request = ((sequence + 1) << 8) | direction
    try:
        probe.write(base, 0)
        start = time.monotonic()
        probe.write(base + 4, (sequence << 8) | 1)  # One explicit fresh ENABLE.
        require(time.monotonic() - start < 4, 'ENABLE CLI too slow; no direction sent')
        probe.write(base + 4, request)  # Exactly ONE direction; no retry/repeat.
        time.sleep(0.15)  # Host wait only; firmware pulse remains 100ms.
        after = probe.capture('pulse_after_timeout')
        healthy_idle(after)
        require(after['last_sequence'] == sequence + 1 and after['acknowledged'] == request,
                'Request not acknowledged as expected')
        require(after['reason'] == 3, 'Not observed in EXPIRED terminal state')
        print('Requested terminal state observed; no intermediate PULSE/edge timing claim.')
        print('Position difference:', after['position_count'] - before['position_count'])
    finally:
        # End with held STOP, including on error. No auto recovery/rearm.
        probe.write(base, 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('inspect', 'boot', 'capture', 'stop', 'held_stop', 'forward', 'reverse'))
    parser.add_argument('--sn', help='Verified ST-LINK serial; required for hardware actions')
    parser.add_argument('--label', help='Evidence label for boot/capture (letters, digits, underscore)')
    parser.add_argument('--elf', type=Path, default=ELF)
    args = parser.parse_args()
    require(args.label is None or bool(re.fullmatch(r'[A-Za-z0-9_]+', args.label)), 'Invalid evidence label')
    info = inspect_elf(args.elf.resolve())
    if args.action == 'inspect':
        print(json.dumps(info, indent=2))
        return
    require(bool(args.sn) and args.sn != 'YOUR_STLINK_SERIAL', 'Supply --sn with verified serial')
    folder = Path(tempfile.mkdtemp(prefix='m63a_vmoff_' + args.action + '_'))
    (folder / 'elf_info.json').write_text(json.dumps(info, indent=2) + '\n')
    print('Evidence directory:', folder, flush=True)
    try:
        operate(Probe(args.sn, info, folder), args.action, args.label)
    finally:
        print('Evidence directory:', folder, flush=True)


if __name__ == '__main__':
    try:
        main()
    except (RuntimeError, OSError, subprocess.SubprocessError) as error:
        raise SystemExit(str(error))
