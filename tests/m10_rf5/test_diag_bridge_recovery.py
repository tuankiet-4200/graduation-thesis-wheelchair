"""Focused fake-device recovery checks; no serial/SWD/flash calls."""
import contextlib
import io
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
import recover_voice_diag_bridge as recovery
from test_path_diag_deploy import Fake as Base


class Fake(Base):
    def settings(self,device):return dict(baudrate=38400,MOCK_ONLY=True)
    def preflight(self,role):
        assert role=='bridge';return super().preflight(role)
    def cli(self,*args):raise AssertionError('STM32 must not be touched')
    def read_image(self,*args):
        if self.case=='interrupt':raise KeyboardInterrupt('MOCK only')
        return super().read_image(*args)


class Tests(unittest.TestCase):
    def trial(self,case='ok'):
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            p=Path(tmp);m=recovery.checks();hw=Fake(case)
            if case=='ok':
                recovery.run(p,m,hw)
                result=recovery.d.dep.load(p/'result.json')
                self.assertEqual(result['status'],'BRIDGE_DIAGNOSTIC_APPLICATION_IDENTITY_PASS')
                self.assertEqual(result['stub_serial_settings']['baudrate'],38400)
                self.assertEqual(result['readbacks']['0x10000']['sha256'],m['images']['bridge'][0]['sha256'])
                self.assertTrue(result['application_reset_requested'])
                self.assertEqual(hw.ops.count('write:bridge'),1)
            else:
                with self.assertRaises(BaseException):recovery.run(p,m,hw)
                self.assertTrue((p/'ABORT.json').exists())
                self.assertEqual(recovery.d.dep.load(p/'result.json')['status'],'INCOMPLETE')
                if case in ('MAC','write','read','interrupt'):self.assertNotIn('reset:bridge',hw.ops)
                if case=='MAC':self.assertNotIn('stub',hw.ops)
            self.assertIn('close',hw.ops)
            before=list(hw.ops)
            with self.assertRaisesRegex(RuntimeError,'already attempted/ABORT'):recovery.run(p,m,hw)
            self.assertEqual(before,hw.ops)
            self.assertLessEqual(hw.ops.count('write:bridge'),1)
    def test_success_and_repeated_invocation(self):self.trial()
    def test_wrong_MAC_no_stub_write(self):self.trial('MAC')
    def test_failed_write_no_read_or_reset(self):self.trial('write')
    def test_partial_readback_no_reset(self):self.trial('read')
    def test_reset_failure_keeps_identity_evidence(self):self.trial('reset')
    def test_interrupt_preserves_ABOUT_and_closes(self):self.trial('interrupt')
    def test_serial_settings_reject115200(self):
        p=SimpleNamespace(baudrate=115200,bytesize=8,parity='N',stopbits=1,xonxoff=False,rtscts=False,dsrdtr=False)
        with self.assertRaisesRegex(RuntimeError,'serial settings'):recovery.Hardware().settings(SimpleNamespace(_port=p))
    def test_serial_settings38400_and_framing(self):
        p=SimpleNamespace(baudrate=38400,bytesize=8,parity='N',stopbits=1,xonxoff=False,rtscts=False,dsrdtr=False,get_settings=lambda:{'baudrate':38400})
        self.assertEqual(recovery.Hardware().settings(SimpleNamespace(_port=p))['baudrate'],38400)
        p.rtscts=True
        with self.assertRaises(RuntimeError):recovery.Hardware().settings(SimpleNamespace(_port=p))


if __name__=='__main__':unittest.main(verbosity=2)
