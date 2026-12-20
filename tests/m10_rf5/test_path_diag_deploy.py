"""Exact candidate deployment sequence; fake USB, esptool and SWD only."""
import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
import deploy_voice_path_diag as d


class Fake:
    IS_STUB = True
    def __init__(self, case='ok'):
        self.case = case; self.ops = []; self._port = self
    def preflight(self, role): self.ops.append('preflight:' + role); return {'MOCK_ONLY': True}
    def connect_rom(self): self.ops.append('ROM'); return self
    def settings(self, device): return {'MOCK_ONLY': True, 'baudrate': 115200}
    def read_mac(self):
        self.ops.append('MAC')
        return bytes.fromhex(('00' * 6) if self.case == 'MAC' else d.dep.MAC['bridge'].replace(':', ''))
    def run_stub(self): self.ops.append('stub'); return self
    def flash_set_parameters(self, size): assert size == 2 * 1024 * 1024
    def flash(self, device, images):
        self.ops.append('write:bridge')
        assert len(images) == 1 and images[0]['offset'] == '0x10000'
        if self.case == 'write': raise RuntimeError('MOCK write failure')
    def read_image(self, device, image, dest):
        self.ops.append('read:bridge')
        raw = (d.R / image['path']).read_bytes()
        dest.write_bytes(raw[:-1] if self.case == 'read' else raw)
    def hard_reset(self):
        self.ops.append('reset:bridge')
        if self.case == 'reset': raise RuntimeError('MOCK reset failure')
    def close(self): self.ops.append('close')
    def cli(self, args, out, index, timeout):
        text = f'ST-LINK SN : {d.dep.SN}\nDevice ID : 0x413\nNVM size : 512 KBytes\n'
        if '-r32' in args:
            self.ops.append('UID:stm32'); text += '0x1FFF7A10 : 11223344 55667788 99001122\n'
        elif '-d' in args:
            self.ops.append('write:stm32')
            if self.case == 'stm32': raise RuntimeError('MOCK STM programming failure')
            assert args[-3:] == ['0x08000000', '-v', '-rst']
            self.stm = Path(args[1]); text += 'File download complete\nDownload verified successfully\n'
        else:
            self.ops.append('read:stm32')
            Path(args[3]).write_bytes(self.stm.read_bytes() + (b'x' if self.case == 'stmread' else b''))
        return text


class DeploymentTests(unittest.TestCase):
    def execute(self, case='ok', rollback=False):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            p = Path(tmp)
            for role in ('bridge', 'stm32'): (p / role).mkdir()
            hw = Fake(case)
            if case == 'ok':
                d.run(p, d.checks(), hw, rollback)
                self.assertEqual(d.dep.load(p / 'result.json')['status'], 'TWO_APPLICATION_IDENTITIES_PASS')
                before = list(hw.ops)
                with self.assertRaisesRegex(RuntimeError, 'Already attempted'): d.run(p, d.checks(), hw, rollback)
                self.assertEqual(before, hw.ops)  # No device IO on repeated invocation.
                self.assertFalse((p / 'ABORT.json').exists())
            else:
                with self.assertRaises(RuntimeError): d.run(p, d.checks(), hw)
                self.assertTrue((p / 'ABORT.json').exists())
                if case in ('MAC', 'write', 'read'): self.assertNotIn('reset:bridge', hw.ops)
                if case in ('MAC', 'write', 'read', 'reset'): self.assertNotIn('write:stm32', hw.ops)
                if case == 'MAC': self.assertNotIn('write:bridge', hw.ops)
                before = list(hw.ops)
                with self.assertRaisesRegex(RuntimeError, 'ABORT latched'): d.run(p, d.checks(), hw)
                self.assertEqual(before, hw.ops)
            self.assertLessEqual(hw.ops.count('write:bridge'), 1)
            self.assertLessEqual(hw.ops.count('write:stm32'), 1)
    def test_candidate_complete_and_one_attempt(self): self.execute()
    def test_rollback_complete(self): self.execute(rollback=True)
    def test_wrong_MAC_before_stub_or_write(self): self.execute('MAC')
    def test_write_failure_no_read_or_reset(self): self.execute('write')
    def test_short_read_no_reset_or_STM(self): self.execute('read')
    def test_reset_failure_blocks_STM(self): self.execute('reset')
    def test_STM_failure_preserves_Bridge_PASS(self): self.execute('stm32')
    def test_STM_readback_mismatch(self): self.execute('stmread')


if __name__ == '__main__': unittest.main(verbosity=2)
