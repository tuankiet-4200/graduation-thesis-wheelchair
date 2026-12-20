"""Exact retained READY snapshot regression and assembled no-deployment path."""
import ast
import contextlib
from copy import deepcopy
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

R=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(R/'tools'),str(R/'tools/voice')]
import run_voice_path_diag_once as run
from test_path_diag_once import Fake as Base
FIXTURE=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_path_diag_stm32_observe_20261221_01/observation/before/sample.json'
OLD_SOURCE=R/'docs/testing/evidence/M10_VOICE_PATH_DIAG/observe_only_preparation_20261221_01/before_run_voice_path_diag_once.py'


class Fake(Base):
    def __init__(self,case='ready'):super().__init__(case)
    def deployment(self,*args):raise AssertionError('No deployment allowed')
    def stm32_only(self,*args):raise AssertionError('No STM32 programming allowed')


class Tests(unittest.TestCase):
    def test_exact_old_READY_failure_then_corrected_gate(self):
        s=run.deploy.dep.load(FIXTURE)
        fn=next(n for n in ast.parse(OLD_SOURCE.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='safe')
        context={'need':run.need}
        exec(compile(ast.Module(body=[fn],type_ignores=[]),str(OLD_SOURCE),'exec'),context)
        with self.assertRaisesRegex(RuntimeError,'Not inhibited idle/output-off'):context['safe'](s)
        run.safe(s)
        self.assertEqual(s['snapshot']['icr_state'],1)
        self.assertEqual(s['diagnostic']['state'],1)
    def test_all_output_guards_faults_and_RUNNING_still_reject(self):
        base=run.deploy.dep.load(FIXTURE)
        for name in ['authorized','stby','ccr1','ccr2','pi_enabled_mask','drive_permit','faults','icr_fault','command']:
            with self.subTest(name=name):
                sample=deepcopy(base);sample['snapshot'][name]=1
                with self.assertRaises(RuntimeError):run.safe(sample)
        for state in [2,3,4,255]:
            sample=deepcopy(base);sample['snapshot']['icr_state']=state
            with self.assertRaises(RuntimeError):run.safe(sample)
        sample=deepcopy(base);sample['snapshot']['output_inhibited']=0
        with self.assertRaises(RuntimeError):run.safe(sample)
    def test_assembled_observe_only_READY_no_programming(self):
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()),patch.object(run,'Hardware',return_value=Fake()) as factory,patch.object(run.deploy,'api_checks'),patch('builtins.input',return_value=''):
            p=Path(tmp)/'observe'
            with patch.object(sys,'argv',['run','--observe-only','--session',str(p)]),self.assertRaises(SystemExit) as code:run.main()
            self.assertEqual(code.exception.code,0);hw=factory.return_value
            self.assertEqual(hw.ops.count('OBS1'),1);self.assertNotIn('DEPLOY',hw.ops)
            self.assertFalse((p/'deployment').exists())
            result=run.deploy.dep.load(p/'observation/result.json')
            self.assertEqual(result['status'],'IDLE_OBSERVATION_COMPLETE')
            self.assertEqual(run.deploy.dep.load(p/'observation/observation_summary.json')['seconds'],30)
            before=list(hw.ops)
            with patch.object(sys,'argv',['run','--observe-only','--session',str(p)]),self.assertRaises(FileExistsError):run.main()
            self.assertEqual(before,hw.ops)
    def test_corrupt_retained_STM_inventory_rejected_before_IO(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'inventory.json').write_text('{}')
            with patch.object(run,'RETAINED_STM_SESSION',p),self.assertRaisesRegex(RuntimeError,'inventory changed'):run.retained_stm32(run.deploy.checks())
    def test_fault_during_STATUS_aborts_and_cleans_up(self):
        class Fault(Fake):
            def receive(self,sock,timeout):
                raw=super().receive(sock,timeout)
                if raw:
                    import json
                    row=json.loads(raw)
                    if 'state' in row:row['state']=3;row['fault']=1;return json.dumps(row).encode()
                return raw
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            p=Path(tmp);hw=Fault();m,b=run.check()
            with self.assertRaisesRegex(RuntimeError,'fault/command'):run.observe(p,hw,m,b)
            self.assertTrue((p/'ABORT.json').exists());self.assertIn('INT',hw.ops);self.assertEqual(hw.ops.count('OBS1'),1)


if __name__=='__main__':unittest.main(verbosity=2)
