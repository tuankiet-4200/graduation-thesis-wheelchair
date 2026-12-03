"""Offline tests only: fake probe, no CubeProgrammer calls or hardware imports."""
import importlib.util
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('vmoff', ROOT / 'tools/m63a_vmoff.py')
vmoff = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vmoff)


def status(**overrides):
    data = dict.fromkeys(vmoff.FIELDS, 0)
    data.update(version=0x60301, position_valid=1, publish_seq=2)
    data.update(overrides)
    return data


class FakeProbe(vmoff.Probe):
    def __init__(self, folder, live=None):
        self.folder = folder
        self.info = {'elf': 'FAKE', 'elf_sha256': 'FAKE'}
        self.symbols = {'g_m6_me_input': 0x20000100, 'g_m6_me_status': 0x20000200,
                        'g_m6_me_snapshot': 0x20000300, 'g_m6_me_snapshot_request': 0x20000400}
        self.live = live or status()
        self.identifier, self.writes, self.frozen_reads = 0, [], 0
        self.stop = 1
        self.bad_first_id = False

    def read(self, address, size):
        if address == self.symbols['g_m6_me_input']:
            return struct.pack('<II', 1, 0)
        if address == self.symbols['g_m6_me_status']:
            return struct.pack('<11Iiq8I', *(self.live[k] for k in vmoff.FIELDS))
        self.frozen_reads += 1
        sid = self.identifier
        if self.bad_first_id and self.frozen_reads == 1:
            sid = 0
        data = {**self.live, 'snapshot_id': sid}
        return struct.pack('<11Iiq8I', *(data[k] for k in vmoff.FIELDS))

    def word(self, address):
        if address == self.symbols['g_m6_me_input']:
            return self.stop
        if address == self.symbols['g_m6_me_snapshot_request']:
            return self.identifier
        return 2

    def write(self, address, value):
        self.writes.append((address, value))
        if address == self.symbols['g_m6_me_snapshot_request']:
            self.identifier = value
        elif address == self.symbols['g_m6_me_input']:
            self.stop = value
        elif address == self.symbols['g_m6_me_input'] + 4:
            self.live.update(acknowledged=value, last_sequence=value >> 8)
            if self.stop:
                self.live['reason'] = 2
            elif value & 255 in (2, 3):
                self.live['reason'] = 3


class VMOffTests(unittest.TestCase):
    def test_decode_64bit_and_offsets(self):
        data = status(position_count=-0x100000001, raw_count=0xFFFFFFFF)
        raw = struct.pack('<11Iiq8I', *(data[k] for k in vmoff.FIELDS))
        self.assertEqual(len(raw), 88)
        self.assertEqual(vmoff.decode(raw), data)
        with self.assertRaises(RuntimeError):
            vmoff.decode(raw[:-1])

    def test_vm_or_version_refuses_before_writes(self):
        with tempfile.TemporaryDirectory() as folder:
            for overrides in ({'allow_vm': 1}, {'version': 0x60201}):
                probe = FakeProbe(Path(folder), status(**overrides))
                with self.assertRaises(RuntimeError):
                    probe.capture('rejected')
                self.assertEqual(probe.writes, [])

    def test_matching_snapshot_retry_and_id_wrap(self):
        with tempfile.TemporaryDirectory() as folder, patch('builtins.print'):
            probe = FakeProbe(Path(folder))
            probe.identifier = 0xFFFFFFFF
            probe.bad_first_id = True
            data = probe.capture('coherent')
            self.assertEqual(data['snapshot_id'], 1)
            self.assertEqual(probe.frozen_reads, 2)
            self.assertEqual(json.loads((Path(folder) / 'coherent.json').read_text())['status'], data)

    def test_boot_validity_and_mailbox(self):
        with tempfile.TemporaryDirectory() as folder, patch('builtins.print'):
            probe = FakeProbe(Path(folder))
            vmoff.operate(probe, 'boot')
            for field in ('encoder_error', 'faults', 'running', 'compare'):
                with self.assertRaises(RuntimeError):
                    vmoff.healthy_idle(status(**{field: 1}))

    def test_single_fresh_request_and_final_stop(self):
        with tempfile.TemporaryDirectory() as folder, patch('builtins.print'), patch.object(vmoff.time, 'sleep'):
            probe = FakeProbe(Path(folder), status(last_sequence=17))
            vmoff.operate(probe, 'forward')
            commands = [v for a, v in probe.writes if a == probe.symbols['g_m6_me_input'] + 4]
            self.assertEqual(commands, [(18 << 8) | 1, (19 << 8) | 2])
            self.assertEqual(probe.writes[-1], (probe.symbols['g_m6_me_input'], 1))
            self.assertEqual(probe.live['last_sequence'], 19)

    def test_fault_no_motion_and_sequence_exhaustion(self):
        with tempfile.TemporaryDirectory() as folder, patch('builtins.print'):
            for live in (status(faults=2), status(last_sequence=0xFFFFFE)):
                probe = FakeProbe(Path(folder), live)
                with self.assertRaises(RuntimeError):
                    vmoff.operate(probe, 'forward')
                self.assertTrue(all(a == probe.symbols['g_m6_me_snapshot_request'] for a, _ in probe.writes))

    def test_error_after_request_still_holds_stop(self):
        with tempfile.TemporaryDirectory() as folder, patch('builtins.print'), patch.object(vmoff.time, 'sleep'):
            probe = FakeProbe(Path(folder))
            original = probe.capture
            def capture(label):
                data = original(label)
                if label == 'pulse_after_timeout':
                    data['faults'] = 2
                return data
            probe.capture = capture
            with self.assertRaises(RuntimeError):
                vmoff.operate(probe, 'reverse')
            self.assertEqual(probe.writes[-1], (probe.symbols['g_m6_me_input'], 1))

    def test_held_stop_never_releases_or_rearms(self):
        with tempfile.TemporaryDirectory() as folder, patch('builtins.print'):
            probe = FakeProbe(Path(folder))
            vmoff.operate(probe, 'held_stop')
            self.assertEqual(probe.live['reason'], 2)
            self.assertFalse(any(a == probe.symbols['g_m6_me_input'] for a, _ in probe.writes))

    def test_changed_sequence_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder, patch('builtins.print'):
            probe = FakeProbe(Path(folder))
            original = probe.word
            probe.word = lambda address: 4 if address == probe.symbols['g_m6_me_snapshot'] + 80 else original(address)
            with self.assertRaises(RuntimeError):
                probe.capture('inconsistent')
            self.assertEqual(probe.frozen_reads, 4)
            self.assertFalse((Path(folder) / 'inconsistent.json').exists())

    def test_transport_write_allowlist(self):
        probe = object.__new__(vmoff.Probe)
        probe.symbols = {'g_m6_me_input': 0x20000100, 'g_m6_me_snapshot_request': 0x20000400}
        with self.assertRaises(RuntimeError):
            probe.write(0x40000834, 160)


if __name__ == '__main__':
    unittest.main()
