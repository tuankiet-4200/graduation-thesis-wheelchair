"""Approved M11 restore: exact launcher, retained fake transport, no hardware."""
from pathlib import Path
import contextlib,importlib.util,io,json,sys,tempfile,unittest
from unittest.mock import patch
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import restore_m11_bridge as m
spec=importlib.util.spec_from_file_location('retained_restore_mock',R/'tests/hand_final/test_deployment_preparation.py')
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)

class Tests(unittest.TestCase):
    def invoke(self,case='normal',fails=False):
        td=tempfile.TemporaryDirectory(dir=R/'.m11-deps');self.addCleanup(td.cleanup);p=Path(td.name)/'restore'
        class Fake(old.Hardware):
            def preflight(self,role):
                if role!='bridge':raise AssertionError('No Hand/STM32 access')
                return super().preflight(role)
            def cli(self,*a,**k):raise AssertionError('No SWD')
            def flash(self,device,images):
                assert device.role=='bridge' and len(images)==1 and images[0]['bytes']==818288
                assert images[0]['sha256']=='72e4c6b770b184b885d8754cb32f4e77af9023395c2ffc12d6b2fabc593e5a9f'
                return super().flash(device,images)
        h=Fake(p,case)
        with patch('serial.Serial',side_effect=AssertionError('Actual hardware forbidden')),contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            if fails:
                with self.assertRaises(RuntimeError):m.main(['deploy','--session',str(p)],hardware_factory=lambda _:h,prompt=lambda _:'')
            else:self.assertEqual(m.main(['deploy','--session',str(p)],hardware_factory=lambda _:h,prompt=lambda _:''),0)
        return p,h
    def trace(self,p):return [json.loads(x) for q in p.glob('mock_*.jsonl') for x in q.read_text().splitlines()]
    def test_exact_restore_M11_bytes_one_board_then_single_app_boot(self):
        p,h=self.invoke();events=self.trace(p);result=m.d.load(p/'result.json')
        self.assertEqual(result['roles'],['bridge']);self.assertTrue(result['mock_only']);self.assertFalse(result['STM32_Hand_changed'])
        self.assertTrue(result['Hand_must_remain_powered'])
        self.assertEqual((p/'bridge/application_readback.bin').read_bytes(),(R/m.inputs()[0]['image']['path']).read_bytes())
        self.assertEqual(sum(e['op']=='write_flash_once' for e in events),1)
        self.assertEqual(sum(e['op']=='supported_full_read' for e in events),1)
        self.assertEqual(sum(e['op']=='final_app_reset' for e in events),1)
        self.assertFalse(any(e.get('role') in ('hand','stm32') or e['op']=='CubeProgrammer' for e in events))
        self.assertEqual(m.d.load(p/'exit.json')['actual_exit'],0)
        with patch.object(m,'Hardware',side_effect=AssertionError('No repeat IO')),self.assertRaisesRegex(RuntimeError,'consumed'):
            m.main(['deploy','--session',str(p)],prompt=lambda _:'')
        self.assertEqual(self.trace(p),events)
    def test_failures_preserve_AB0RT_and_never_boot_retry_other_boards(self):
        for case in ('wrong_mac','write_failure','short_read','corrupt_read','missing_usb'):
            with self.subTest(case=case):
                p,_=self.invoke(case,True);events=self.trace(p)
                self.assertTrue((p/'ABORT.json').exists());self.assertEqual(m.d.load(p/'exit.json')['actual_exit'],1)
                self.assertFalse(any(e['op']=='final_app_reset' for e in events))
                self.assertLessEqual(sum(e['op']=='ROM_connect_once' for e in events),1)
    def test_plan_is_file_only(self):
        with patch.object(m,'Hardware',side_effect=AssertionError('No hardware')),contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(m.main(['plan'],prompt=lambda _:self.fail('No prompt')),0)
    def test_EOF_before_authorization_no_session_or_IO(self):
        with tempfile.TemporaryDirectory(dir=R/'.m11-deps') as td:
            p=Path(td)/'restore'
            def eof(_):raise EOFError
            with patch.object(m,'Hardware',side_effect=AssertionError('No hardware')),contextlib.redirect_stdout(io.StringIO()),self.assertRaises(EOFError):
                m.main(['deploy','--session',str(p)],prompt=eof)
            self.assertFalse(p.exists())
    def test_mock_or_incomplete_M10_source_cannot_authorize_restore(self):
        original=m.d.load
        def load(path):
            v=original(path)
            if str(path).endswith('softap_ab_m10_deploy_20261223_01/result.json'):v['mock_only']=True
            return v
        with patch.object(m.d,'load',side_effect=load),self.assertRaisesRegex(RuntimeError,'incomplete/mock'):m.inputs()
if __name__=='__main__':unittest.main()
