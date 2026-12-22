"""Exact paired M11 launcher with retained fake devices only; never serial/SWD."""
from pathlib import Path
import contextlib,importlib.util,io,json,sys,tempfile,unittest
from unittest.mock import patch
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import deploy_m11_candidate as m
spec=importlib.util.spec_from_file_location('retained_final_mock',R/'tests/hand_final/test_deployment_preparation.py');old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
class Tests(unittest.TestCase):
    def test_plan_never_accesses_devices(self):
        with patch.object(sys,'argv',['tool','plan']),patch.object(m,'Hardware',side_effect=AssertionError('Hardware forbidden')),contextlib.redirect_stdout(io.StringIO()):m.main()
    def run_case(self,case):
        td=tempfile.TemporaryDirectory(dir=R/'.m11-deps');self.addCleanup(td.cleanup);p=Path(td.name)/'session';hw=old.Hardware(p,case)
        with patch.object(sys,'argv',['tool','deploy','--session',str(p)]),patch.object(m,'Hardware',return_value=hw),patch('builtins.input',return_value='DEPLOY M11'),patch('serial.Serial',side_effect=AssertionError('Physical serial forbidden')),contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            if case=='normal':m.main()
            else:
                with self.assertRaises(RuntimeError):m.main()
        return p,hw
    def trace(self,p):return [json.loads(line) for f in p.glob('mock_*.jsonl') for line in f.read_text().splitlines()]
    def test_exact_bridge_then_stm_full_readback_no_hand(self):
        p,hw=self.run_case('normal');events=self.trace(p)
        self.assertEqual([e['role'] for e in events if e['op']=='ROM_connect_once'],['bridge'])
        self.assertEqual(sum(e['op']=='write_flash_once' for e in events),1)
        result=json.loads((p/'result.json').read_text());self.assertEqual(result['roles'],['bridge','stm32']);self.assertEqual(result['status'],'SELECTED_APPLICATION_IDENTITIES_PASS')
        self.assertTrue(result['mock_only']);self.assertFalse(any(e.get('role')=='hand' for e in events))
        self.assertEqual((p/'bridge/application_readback.bin').read_bytes(),(R/m.inputs()[1]['bridge'][0]['path']).read_bytes())
        before=self.trace(p)
        with patch.object(sys,'argv',['tool','deploy','--session',str(p)]),patch.object(m,'Hardware',side_effect=AssertionError('Repeated IO forbidden')):
            with self.assertRaises(RuntimeError):m.main()
        self.assertEqual(self.trace(p),before)
    def test_wrong_MAC_and_partial_readback_abort_before_STM(self):
        for case in ('wrong_mac','short_read'):
            with self.subTest(case=case):
                p,hw=self.run_case(case);events=self.trace(p);self.assertTrue((p/'ABORT.json').exists())
                self.assertFalse(any(e['op']=='CubeProgrammer' for e in events))
                self.assertEqual(sum(e['op']=='write_flash_once' for e in events),int(case=='short_read'))
