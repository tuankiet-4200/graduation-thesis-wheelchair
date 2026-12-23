"""Exact Bridge-only A/B launcher with retained fake programmer; no hardware."""
from pathlib import Path
import contextlib,importlib.util,io,json,sys,tempfile,unittest
from unittest.mock import patch
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import deploy_m11_softap_ab as m
spec=importlib.util.spec_from_file_location('retained_final_ab_mock',R/'tests/hand_final/test_deployment_preparation.py')
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)

class Tests(unittest.TestCase):
    def invoke(self,case='normal',expect_error=False):
        td=tempfile.TemporaryDirectory(dir=R/'.m11-deps');self.addCleanup(td.cleanup)
        p=Path(td.name)/'session'
        class Fake(old.Hardware):
            def preflight(self,role):
                if role!='bridge':raise AssertionError('No other board access')
                return super().preflight(role)
            def cli(self,*a,**k):raise AssertionError('No SWD/STM32 access')
            def flash(self,chip,images):
                assert chip.role=='bridge' and len(images)==1 and images[0]['bytes']==816880
                return super().flash(chip,images)
        hw=Fake(p,case)
        if case=='write_failure':
            def fail(*_):raise RuntimeError('MOCK write checksum failure')
            hw.flash=fail
        with patch('serial.Serial',side_effect=AssertionError('Actual device forbidden')),contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            if expect_error:
                with self.assertRaises(RuntimeError):m.main(['deploy','--session',str(p)],hardware_factory=lambda _:hw,prompt=lambda _:'')
            else:self.assertEqual(m.main(['deploy','--session',str(p)],hardware_factory=lambda _:hw,prompt=lambda _:''),0)
        return p,hw
    def trace(self,p):return [json.loads(x) for q in p.glob('mock_*.jsonl') for x in q.read_text().splitlines()]
    def test_plan_has_no_hardware_or_prompt(self):
        with patch.object(m,'Hardware',side_effect=AssertionError('No devices')),contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(m.main(['plan'],prompt=lambda _:self.fail('No prompt')),0)
    def test_exact_deploy_only_Bridge_M10_full_identity_then_one_reset(self):
        p,hw=self.invoke();ops=self.trace(p)
        self.assertEqual([v['role'] for v in ops if v['op']=='ROM_connect_once'],['bridge'])
        self.assertEqual(sum(v['op']=='write_flash_once' for v in ops),1)
        self.assertEqual(sum(v['op']=='supported_full_read' for v in ops),1)
        self.assertEqual(sum(v['op']=='final_app_reset' for v in ops),1)
        self.assertFalse(any(v['op']=='CubeProgrammer' or v.get('role') in ('hand','stm32') for v in ops))
        mfest=m.inputs()[0];image=R/mfest['approved_image']['path']
        self.assertEqual((p/'bridge/application_readback.bin').read_bytes(),image.read_bytes())
        result=m.d.load(p/'result.json');self.assertEqual(result['roles'],['bridge']);self.assertTrue(result['mock_only'])
        self.assertEqual(m.d.load(p/'bridge/result.json')['status'],'FULL_APPLICATION_IDENTITY_PASS')
        self.assertFalse(result['M11_restore_automatic']);self.assertEqual(m.d.load(p/'exit.json')['actual_exit'],0)
        before=self.trace(p)
        with patch.object(m,'Hardware',side_effect=AssertionError('Repeat before IO forbidden')),self.assertRaisesRegex(RuntimeError,'consumed'):
            m.main(['deploy','--session',str(p)],prompt=lambda _:'')
        self.assertEqual(self.trace(p),before)
    def test_wrong_MAC_no_stub_write_readback_or_application_reset(self):
        p,_=self.invoke('wrong_mac',True);ops=self.trace(p)
        self.assertFalse(any(v['op'] in ('RAM_stub','write_flash_once','supported_full_read','final_app_reset') for v in ops))
        self.assertTrue((p/'ABORT.json').exists());self.assertEqual(m.d.load(p/'exit.json')['actual_exit'],1)
    def test_write_or_short_read_failure_no_reset_restore_or_retry(self):
        for case in ('write_failure','short_read','corrupt_read','missing_usb'):
            with self.subTest(case=case):
                p,_=self.invoke(case,True);ops=self.trace(p)
                self.assertEqual(sum(v['op']=='ROM_connect_once' for v in ops),0 if case=='missing_usb' else 1)
                self.assertFalse(any(v['op']=='final_app_reset' for v in ops))
                self.assertTrue((p/'ABORT.json').exists());self.assertEqual(m.d.load(p/'exit.json')['actual_exit'],1)
    def test_real_adapter_rejects_other_boards_before_preflight(self):
        h=m.Hardware(Path('/tmp/MOCK_AB_ONLY'),'manual',lambda _:'',38400)
        for role in ('hand','stm32'):
            with self.subTest(role=role),self.assertRaisesRegex(RuntimeError,'Bridge-only'):h.preflight(role)
    def test_initial_EOF_does_not_create_session_or_devices(self):
        with tempfile.TemporaryDirectory(dir=R/'.m11-deps') as td:
            p=Path(td)/'session'
            def eof(_):raise EOFError
            with patch.object(m,'Hardware',side_effect=AssertionError('No device')),contextlib.redirect_stdout(io.StringIO()),self.assertRaises(EOFError):
                m.main(['deploy','--session',str(p)],prompt=eof)
            self.assertFalse(p.exists())
if __name__=='__main__':unittest.main()
