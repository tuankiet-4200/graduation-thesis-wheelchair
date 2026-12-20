"""Focused STM-only continuation with the existing exact observation fake."""
import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path[:0]=[str(Path(__file__).resolve().parents[2]/'tools'),str(Path(__file__).resolve().parents[2]/'tools/voice')]
import run_voice_path_diag_once as run
from test_path_diag_once import Fake as Observer
from test_path_diag_deploy import Fake as Programmer
REAL=run.Hardware


class STM(Programmer):
    def preflight(self,role):
        assert role=='stm32';return super().preflight(role)
    def connect_rom(self):raise AssertionError('No Bridge connection allowed')
    def flash(self,*args):raise AssertionError('No Bridge flash allowed')


class Fake(Observer):
    def __init__(self,case='ok'):
        super().__init__();self.programmer=STM(case)
    def deployment(self,p):raise AssertionError('Full deployment must never be called')
    def stm32_only(self,p,manifest,bridge):
        self.ops.append('STM32_ONLY')
        with patch.object(run.deploy.dep,'Hardware',return_value=self.programmer):
            REAL.stm32_only(self,p,manifest,bridge)


class Tests(unittest.TestCase):
    def execute(self,case='ok'):
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()),patch.object(run,'Hardware',return_value=Fake(case)) as factory,patch.object(run.deploy,'api_checks'),patch('builtins.input',return_value=''):
            p=Path(tmp)/'continuation'
            with patch.object(sys,'argv',['run','--resume-stm32','--session',str(p)]),self.assertRaises(SystemExit) as code:run.main()
            hw=factory.return_value
            self.assertNotIn('DEPLOY',hw.ops);self.assertEqual(hw.ops.count('STM32_ONLY'),1)
            self.assertEqual(hw.programmer.ops.count('write:stm32'),1)
            self.assertFalse((p/'deployment/bridge').exists())
            if case=='ok':
                self.assertEqual(code.exception.code,0)
                self.assertEqual(hw.programmer.ops.count('read:stm32'),1)
                self.assertEqual(hw.ops.count('OBS1'),1)
                self.assertEqual(run.deploy.dep.load(p/'observation/result.json')['status'],'IDLE_OBSERVATION_COMPLETE')
                before=list(hw.ops)
                with patch.object(sys,'argv',['run','--resume-stm32','--session',str(p)]),self.assertRaises(FileExistsError):run.main()
                self.assertEqual(before,hw.ops)
            else:
                self.assertEqual(code.exception.code,1);self.assertNotIn('OBS1',hw.ops)
                self.assertTrue((p/'ABORT.json').exists());self.assertFalse((p/'observation').exists())
    def test_exact_STM_then_existing30s_observation(self):self.execute()
    def test_STM_write_failure_no_observation(self):self.execute('stm32')
    def test_STM_full_readback_mismatch_no_observation(self):self.execute('stmread')
    def test_corrupted_recovery_inventory_rejected_before_IO(self):
        manifest=run.deploy.checks()
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'inventory.json').write_text('{}')
            with patch.object(run,'RETAINED_BRIDGE',p),self.assertRaisesRegex(RuntimeError,'inventory changed'):run.retained_bridge(manifest)


if __name__=='__main__':unittest.main(verbosity=2)
