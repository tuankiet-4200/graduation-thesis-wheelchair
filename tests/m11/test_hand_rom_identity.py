import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
import probe_m11_hand_boot_once as p


class ROM:
    CHIP_NAME = 'ESP32'
    USES_MAGIC_VALUE = True
    MAGIC_VALUE = 0x00f01d83
    sync_stub_detected = False

    def __init__(self, mac=p.d.MAC['hand'], error=None):
        self.mac = mac
        self.error = error
        self.calls = []

    def connect(self, **kwargs):
        self.calls.append(('connect', kwargs))
        if self.error:
            raise RuntimeError(self.error)

    def read_reg(self, address):
        self.calls.append(('read_reg', address))
        return self.MAGIC_VALUE

    def _post_connect(self):
        self.calls.append(('_post_connect',))

    def read_mac(self):
        self.calls.append(('read_mac',))
        return bytes.fromhex(self.mac.replace(':', ''))


class HandROMProbeTest(unittest.TestCase):
    def run_probe(self, rom, folder, prompt=lambda _: ''):
        loader = SimpleNamespace(ESPLoader=SimpleNamespace(CHIP_DETECT_MAGIC_REG_ADDR=0x40001000))
        with patch.object(p, 'capture_boot', return_value={'bytes': 12}), contextlib.redirect_stdout(io.StringIO()):
            return p.probe(SimpleNamespace(baudrate=115200), lambda *a, **k: rom, loader, folder, prompt)

    def test_single_identity_connection_without_flash_or_stub(self):
        with tempfile.TemporaryDirectory() as temp:
            rom = ROM()
            result = self.run_probe(rom, Path(temp))
            self.assertFalse(result['flash_IO'])
            self.assertFalse(result['stub_uploaded'])
            self.assertEqual(rom.calls[0], ('connect', dict(mode='no_reset', attempts=1, detecting=True)))
            self.assertEqual([c[0] for c in rom.calls], ['connect', 'read_reg', '_post_connect', 'read_mac'])

    def test_sync_error_not_retried_boot_evidence_retained(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            rom = ROM(error='Invalid head of packet (0x0A)')
            with self.assertRaisesRegex(RuntimeError, '0x0A'):
                self.run_probe(rom, out)
            self.assertEqual(len(rom.calls), 1)
            self.assertEqual(json.loads((out / 'boot_summary.json').read_text())['bytes'], 12)

    def test_wrong_mac_rejected_and_observed_identity_preserved(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            with self.assertRaisesRegex(RuntimeError, 'Wrong Hand MAC'):
                self.run_probe(ROM(mac=p.d.MAC['bridge']), out)
            self.assertEqual(json.loads((out / 'observed_identity.json').read_text())['MAC'], p.d.MAC['bridge'])

    def test_nonempty_input_and_eof_never_authorize_sync(self):
        for value in ('anything', EOFError()):
            with self.subTest(value=value), tempfile.TemporaryDirectory() as temp:
                rom = ROM()
                def prompt(_):
                    if isinstance(value, Exception):
                        raise value
                    return value
                with self.assertRaises((RuntimeError, EOFError)):
                    self.run_probe(rom, Path(temp), prompt)
                self.assertEqual(rom.calls, [])

    def test_raw_boot_and_application_banners_preserved_without_inferred_cause(self):
        for raw, expected in [(b'boot:0x3 (DOWNLOAD_BOOT)\r\nwaiting for download\r\n', True),
                              (b'boot:0x13 (SPI_FAST_FLASH_BOOT)\r\n', False)]:
            with self.subTest(raw=raw), tempfile.TemporaryDirectory() as temp:
                out = Path(temp)
                clock = iter([0, 0, 3]).__next__
                result = p.capture_boot(SimpleNamespace(read=lambda n: raw), out, clock=clock)
                self.assertEqual((out / 'boot_rx.bin').read_bytes(), raw)
                self.assertEqual(result['download_banner'], expected)

    def test_capture_budget_stops_capture_without_weakening_identity_check(self):
        # Reproduce the retained LF flood that formerly aborted before SYNC.
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            port = SimpleNamespace(read=lambda n: b'\n' * n)
            result = p.capture_boot(port, out, clock=lambda: 0)
            self.assertEqual(result['capture_end'], 'byte_budget')
            self.assertEqual(result['bytes'], 65536)
            self.assertEqual((out / 'boot_rx.bin').stat().st_size, 65536)

    def test_retained_failure_pattern_reaches_single_strict_sync(self):
        fixture = Path(__file__).resolve().parents[2] / 'docs/testing/evidence/B_LITE/hardware/m11/hand_rom_identity_smuq37ch/boot_rx.bin'
        raw = fixture.read_bytes()
        self.assertEqual(len(raw), 69632)
        self.assertIn(b'waiting for download', raw)
        with tempfile.TemporaryDirectory() as temp, contextlib.redirect_stdout(io.StringIO()):
            out = Path(temp)
            stream = io.BytesIO(raw)
            port = SimpleNamespace(read=stream.read, baudrate=115200)
            rom = ROM()
            loader = SimpleNamespace(ESPLoader=SimpleNamespace(CHIP_DETECT_MAGIC_REG_ADDR=0x40001000))
            result = p.probe(port, lambda *a, **k: rom, loader, out, lambda _: '')
            self.assertEqual(result['status'], 'HAND_ROM_IDENTITY_PASS')
            self.assertEqual(result['boot']['capture_end'], 'download_banner')
            self.assertEqual(sum(c[0] == 'connect' for c in rom.calls), 1)
            self.assertFalse(result['flash_IO'])


if __name__ == '__main__':
    unittest.main()
