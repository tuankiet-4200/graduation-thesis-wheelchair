"""Offline fake-probe tests; no ST-LINK, CLI or real motor access."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
import m63c_powered as powered
from test_vmoff_tool import FakeProbe, status


class FakePoweredProbe(powered.PoweredProbe):
    read, word, write = FakeProbe.read, FakeProbe.word, FakeProbe.write

    def __init__(self, folder, live=None):
        FakeProbe.__init__(self, folder, live or status(allow_vm=1))
        self.info['profile_vm'] = 1


class PoweredToolTests(unittest.TestCase):
    def test_motion_protection_required_before_access(self):
        with tempfile.TemporaryDirectory() as folder:
            probe = FakePoweredProbe(Path(folder))
            for direction in ('forward', 'reverse'):
                with self.assertRaises(RuntimeError):
                    powered.operate(probe, direction)
            self.assertEqual(probe.writes, [])

    def test_vm_off_artifact_refused_and_old_guard_unchanged(self):
        with tempfile.TemporaryDirectory() as folder:
            for data in (status(allow_vm=0), status(allow_vm=1, version=0x60201)):
                probe = FakePoweredProbe(Path(folder), data)
                with self.assertRaises(RuntimeError):
                    probe.capture('wrong')
                self.assertEqual(probe.writes, [])
            with self.assertRaises(RuntimeError):
                powered.vmoff.validate_vm(status(allow_vm=1))

    def test_offline_inspect_refuses_wrong_artifact_name(self):
        with self.assertRaises(RuntimeError):
            powered.inspect_powered(Path('STM32_GPIO_Register_M6_Motor_Encoder_Bench.elf'))

    def test_safe_boot_and_snapshots(self):
        with tempfile.TemporaryDirectory() as folder, patch('builtins.print'):
            probe = FakePoweredProbe(Path(folder))
            powered.operate(probe, 'boot')
            self.assertTrue((Path(folder) / 'boot.json').exists())
            self.assertEqual(probe.frozen_reads, 1)

    def test_each_direction_single_request_and_final_stop(self):
        for direction, code in [('forward', 2), ('reverse', 3)]:
            with tempfile.TemporaryDirectory() as folder, patch('builtins.print'), patch.object(powered.time, 'sleep'):
                probe = FakePoweredProbe(Path(folder), status(allow_vm=1, last_sequence=5))
                powered.operate(probe, direction, True)
                writes = [v for a,v in probe.writes if a == probe.symbols['g_m6_me_input'] + 4]
                self.assertEqual(writes, [(6 << 8)|1, (7 << 8)|code])
                self.assertEqual(probe.writes[-1], (probe.symbols['g_m6_me_input'], 1))

    def test_fault_blocks_motion(self):
        with tempfile.TemporaryDirectory() as folder, patch('builtins.print'):
            probe = FakePoweredProbe(Path(folder), status(allow_vm=1, faults=2))
            with self.assertRaises(RuntimeError):
                powered.operate(probe, 'forward', True)
            self.assertTrue(all(a == probe.symbols['g_m6_me_snapshot_request'] for a,v in probe.writes))

    def test_sequence_readback_mismatch_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            probe = FakePoweredProbe(Path(folder))
            word = probe.word
            probe.word = lambda a: 4 if a == probe.symbols['g_m6_me_snapshot'] + 80 else word(a)
            with self.assertRaises(RuntimeError):
                probe.capture('torn')
            self.assertFalse((Path(folder) / 'torn.json').exists())

    def test_after_fault_still_holds_stop(self):
        with tempfile.TemporaryDirectory() as folder, patch('builtins.print'), patch.object(powered.time, 'sleep'):
            probe = FakePoweredProbe(Path(folder))
            capture = probe.capture
            def wrapped(label):
                data = capture(label)
                if label == 'after': data['position_valid'] = 0
                return data
            probe.capture = wrapped
            with self.assertRaises(RuntimeError):
                powered.operate(probe, 'reverse', True)
            self.assertEqual(probe.writes[-1], (probe.symbols['g_m6_me_input'], 1))


if __name__ == '__main__':
    unittest.main()
