import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
import continue_m11_final_hand_hold as m
import test_final_regression_deploy as fixture


class HoldContinuationTest(unittest.TestCase):
    def test_prompt_only_replaced_with_hold_through_verified(self):
        seen = []
        prompt = m.operator_prompt(lambda text: seen.append(text) or '')
        self.assertEqual(prompt('Enter chỉ sau khi đã thả BOOT và EN: '), '')
        self.assertIn('VẪN GIỮ BOOT', seen[-1])
        self.assertIn('Sau VERIFIED', seen[-1])
        prompt('write sectors?')
        self.assertEqual(seen[-1], 'write sectors?')

    def test_invalid_input_and_eof_not_authorized(self):
        self.assertEqual(m.operator_prompt(lambda _: 'bad')('Enter chỉ sau khi đã thả BOOT và EN: '), 'bad')
        def eof(_):
            raise EOFError()
        with self.assertRaises(EOFError):
            m.operator_prompt(eof)('Enter chỉ sau khi đã thả BOOT và EN: ')

    def test_real_75_chunk_cache_full_hand_launcher_no_STM_or_Bridge(self):
        with tempfile.TemporaryDirectory(dir=m.R / '.m11-deps') as temp:
            root = Path(temp)
            made = []
            def factory(stage, image, records):
                self.assertEqual(len(records), 75)
                h = fixture.hand_fixture.Hardware(stage, image, records)
                h.flash[0x50010] ^= 0x55
                h.before = bytes(h.flash)
                pin = m.d.load(stage.parent / 'pins.json')
                pin['manual_connector_sha256'] = m.CONNECTOR_SHA
                m.d.save(stage.parent / 'pins.json', pin)
                made.append(h)
                return h
            out = root / 'hand'
            args = ['hand', '--session', str(out), '--stm32-session', str(m.deploy.DEFAULT),
                    '--resume-from', str(m.R / 'docs/testing/evidence/B_LITE/hardware/m11/final_regression_hand_20261224_04')]
            with patch('serial.Serial', side_effect=AssertionError('No device IO')), \
                    patch.object(m.deploy, 'STMHardware', side_effect=AssertionError('No STM IO')), \
                    contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(m.main(args, prompt=lambda _: '', hardware_factory=factory), 0)
            h = made[0]
            self.assertEqual(next(a for phase, a, n in h.calls if phase == 'before_span'), 0x4b000)
            self.assertTrue(m.d.load(out / 'hand_stage/hand/result.json')['preserved_neighbors'])
            self.assertEqual(m.d.load(out / 'acceptance.json')['stage'], 'hand')

    def test_no_STM_action_and_plan_no_IO(self):
        with self.assertRaisesRegex(RuntimeError, 'forbidden'):
            m.main(['stm32'])
        with patch('serial.Serial', side_effect=AssertionError('No IO')), \
                patch('subprocess.run', side_effect=AssertionError('No IO')), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(m.main(['plan']), 0)

    def test_release_pause_before_returning_chip_and_evidence_saved(self):
        with tempfile.TemporaryDirectory() as temp, contextlib.redirect_stdout(io.StringIO()):
            session = Path(temp)
            (session / 'hand').mkdir()
            events = []
            chip = SimpleNamespace(_port=SimpleNamespace(close=lambda: events.append('close')))
            def connect(self):
                events.append('ROM_MAC_PASS')
                return chip
            def prompt(message):
                self.assertIn('THẢ BOOT', message)
                events.append('operator_release')
                return ''
            hw = SimpleNamespace(session=session, operator_prompt=prompt)
            self.assertIs(m.with_release_confirmation(connect)(hw), chip)
            events.append('caller_can_start_IO')
            self.assertEqual(events, ['ROM_MAC_PASS', 'operator_release', 'caller_can_start_IO'])
            self.assertIn('operator_release_attested', (session / 'hand/boot_release.jsonl').read_text())

    def test_release_invalid_or_eof_closes_connection_without_return_or_retry(self):
        for value in ('wrong', EOFError()):
            with self.subTest(value=value), tempfile.TemporaryDirectory() as temp, contextlib.redirect_stdout(io.StringIO()):
                events = []
                def connect(self):
                    events.append('connect')
                    return SimpleNamespace(_port=SimpleNamespace(close=lambda: events.append('close')))
                def prompt(_):
                    if isinstance(value, Exception):
                        raise value
                    return value
                hw = SimpleNamespace(session=Path(temp), operator_prompt=prompt)
                with self.assertRaises((RuntimeError, EOFError)):
                    m.with_release_confirmation(connect)(hw)
                self.assertEqual(events, ['connect', 'close'])


if __name__ == '__main__':
    unittest.main()
