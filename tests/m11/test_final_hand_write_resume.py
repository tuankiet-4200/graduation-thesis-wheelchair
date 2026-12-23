import contextlib
import hashlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
import resume_m11_final_hand_write as m
import test_final_regression_deploy as fixture


class Chip(fixture.hand_fixture.Chip):
    def flash_block(self, data, seq, encrypted=False):
        if self.case == 'checksum_0107' and self.address == 0x5b000 and seq == 3:
            from esptool.util import FatalError
            self.hw.trace.append(('checksum_error', self.address, seq))
            raise FatalError.WithResult('Failed to write to target Flash after seq 3', b'\x01\x07')
        return super().flash_block(data, seq, encrypted)


class Hardware(fixture.hand_fixture.Hardware):
    def fresh_rom(self):
        self.connections += 1
        return Chip(self)


class WriteResumeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest, cls.desired, cls.plan = m.baseline()
        cls.original = m.d.load(m.BASE / 'hand_stage/hand/result.json')

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=m.R / '.m11-deps')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def physical(self):
        data = bytearray((m.BASE / 'hand_stage/hand/before_span.bin').read_bytes())
        for row in self.original['written_sectors']:
            a = int(row['offset'], 16)
            data[a:a + 4096] = self.desired[a:a + 4096]
        data[0x5b000:0x5c000] = b'\xff' * 4096
        data[0x5b000:0x5bc00] = self.desired[0x5b000:0x5bc00]
        return data

    def invoke(self, name, physical=None, source=None, case='normal', fail=False, readonly=False, prompt=lambda _: ''):
        p = self.root / name
        made = []
        physical = self.physical() if physical is None else physical
        def factory(stage, image, records):
            hw = Hardware(stage, image, records, case=case, physical=physical, readonly=readonly)
            made.append(hw)
            return hw
        args = ['deploy', '--session', str(p), '--source', str(source or m.BASE)]
        with patch('serial.Serial', side_effect=AssertionError('No serial IO')), \
                patch.object(m.f, 'STMHardware', side_effect=AssertionError('No STM32 IO')), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            if fail:
                with self.assertRaises(RuntimeError):
                    m.main(args, prompt=prompt, hardware_factory=factory)
            else:
                self.assertEqual(m.main(args, prompt=prompt, hardware_factory=factory), 0)
        return p, made[0]

    def test_real_73_proofs_then_117_writes_full_bytes_and_preserved_neighbors(self):
        p, hw = self.invoke('complete')
        erased = [t[1] for t in hw.trace if t[0] == 'erase']
        self.assertEqual(erased, list(self.plan)[73:])
        self.assertEqual(hw.flash, self.desired)
        self.assertTrue(m.d.load(p / 'hand_stage/hand/result.json')['preserved_neighbors'])
        self.assertIn(('app_reset',), hw.trace)
        self.assertTrue(m.d.load(p / 'acceptance.json')['full_byte_SHA256'])

    def test_ambiguous_sector_already_complete_is_not_erased(self):
        physical = self.physical()
        physical[0x5b000:0x5c000] = self.desired[0x5b000:0x5c000]
        _, hw = self.invoke('ambiguous_matched', physical)
        self.assertNotIn(0x5b000, [t[1] for t in hw.trace if t[0] == 'erase'])
        self.assertEqual(len([t for t in hw.trace if t[0] == 'erase']), 116)

    def test_exact_checksum_error_resume_does_not_rewrite_73_confirmed_sectors(self):
        from esptool.util import FatalError
        # FatalError is RuntimeError in this installed SDK; retain exact code/message.
        p, hw = self.invoke('checksum', case='checksum_0107', fail=True)
        self.assertEqual([t for t in hw.trace if t[0] == 'checksum_error'], [('checksum_error', 0x5b000, 3)])
        self.assertIn('0107', m.d.load(p / 'ABORT.json')['error'])
        self.assertNotIn(('app_reset',), hw.trace)
        q, resumed = self.invoke('checksum_resume', physical=hw.flash, source=p)
        self.assertEqual([t[1] for t in resumed.trace if t[0] == 'erase'], list(self.plan)[73:])
        self.assertEqual(resumed.flash, self.desired)

    def test_after_read_interruption_resumes_readonly_and_skips_verified_chunks(self):
        p, hw = self.invoke('after_read', case='after_transport', fail=True)
        q, resumed = self.invoke('after_resume', physical=hw.flash, source=p, readonly=True)
        self.assertFalse(any(t[0] == 'erase' for t in resumed.trace))
        self.assertEqual(next(a for phase, a, n in resumed.calls if phase == 'after_span'), 0x3000)
        self.assertTrue(m.d.load(q / 'pins.json')['verification_only'])

    def test_previously_confirmed_sector_changed_stops_before_any_erase(self):
        physical = self.physical()
        physical[0x10010] ^= 1
        p, hw = self.invoke('changed_confirmed', physical, fail=True)
        self.assertFalse(any(t[0] == 'erase' for t in hw.trace))
        self.assertIn('Previously confirmed sector changed', m.d.load(p / 'ABORT.json')['error'])

    def test_wrong_mac_and_neighbor_change_cannot_pass_or_reset(self):
        p, hw = self.invoke('wrong_mac', case='wrong_mac', fail=True)
        self.assertFalse(any(t[0] == 'erase' for t in hw.trace))
        physical = self.physical()
        physical[0] ^= 1
        q, changed = self.invoke('neighbor_changed', physical, fail=True)
        self.assertFalse((q / 'acceptance.json').exists())
        self.assertNotIn(('app_reset',), changed.trace)
        with self.assertRaisesRegex(RuntimeError, 'readback mismatch'):
            m.source_context(q, self.manifest, self.desired, self.plan, True)

    def test_no_write_authorization_and_plan_has_no_IO(self):
        count = 0
        def prompt(message):
            return 'NO' if 'sector còn khác' in message else ''
        p, hw = self.invoke('denied', fail=True, prompt=prompt)
        self.assertFalse(any(t[0] == 'erase' for t in hw.trace))
        with patch('serial.Serial', side_effect=AssertionError('No IO')), \
                patch('subprocess.run', side_effect=AssertionError('No IO')), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(m.main(['plan']), 0)


if __name__ == '__main__':
    unittest.main()
