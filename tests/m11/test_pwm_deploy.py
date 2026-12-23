from pathlib import Path
import contextlib,importlib.util,io,sys,tempfile,unittest
from unittest.mock import patch
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import deploy_m11_pwm_candidate as m
spec=importlib.util.spec_from_file_location('old_pwm_mock',R/'tests/hand_final/test_deployment_preparation.py')
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
class Tests(unittest.TestCase):
    def test_plan_no_IO(self):
        with patch.object(m,'Hardware',side_effect=AssertionError('No device')),contextlib.redirect_stdout(io.StringIO()):self.assertEqual(m.main(['plan']),0)
    def run_case(self,case='normal',fail=False):
        td=tempfile.TemporaryDirectory(dir=R/'.m11-deps');self.addCleanup(td.cleanup);p=Path(td.name)/'deploy'
        class Fake(m.Hardware):
            mock_only=True
            def __init__(self,p):super().__init__(p);self.fake=old.Hardware(p,case)
            def preflight(self,role):
                assert role=='stm32';return self.fake.preflight(role)
        h=Fake(p)
        def cli(self,args,out,index,timeout):
            if args[:2]==['-r32','0x20000df4']:
                layout=m.d.load(R/m.inputs()['source_deployed_layout']);s={name:0 for typ,name in layout['fields']}
                s.update(version=0 if case=='bad_layout' else layout['version'],first_valid=1,first_origin=8,first_monitor_reason=1,first_tick=1298798)
                words=[s[name] for typ,name in layout['fields']];addr=0x20000df4
                text=f'ST-LINK SN : {m.d.SN}\nDevice ID : 0x413\nNVM size : 512 KBytes\n'
                text+='\n'.join(f'0x{addr+i*4:08X} : '+' '.join(f'{x:08X}' for x in words[i:i+4]) for i in range(0,len(words),4))
                (out/f'cli_{index:02}.txt').write_text(text);return text
            return self.fake.cli(args,out,index,timeout)
        with patch.object(m.retained.Hardware,'cli',cli),contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            if fail:
                with self.assertRaises(RuntimeError):m.main(['deploy','--cap','30','--session',str(p)],hardware_factory=lambda _:h,prompt=lambda _:'')
            else:self.assertEqual(m.main(['deploy','--cap','30','--session',str(p)],hardware_factory=lambda _:h,prompt=lambda _:''),0)
        return p
    def test_actual_entry_saves_fault_before_flash_and_only_STM32_fullread(self):
        p=self.run_case();before=m.d.load(p/'stm32/before_flash_status.json')['status'];self.assertEqual(before['first_monitor_reason'],1)
        self.assertEqual(m.d.load(p/'result.json')['roles'],['stm32']);self.assertTrue(m.d.load(p/'result.json')['mock_only'])
        b=(p/'stm32/stm32_0x08000000_readback.bin').read_bytes();self.assertEqual(b,(R/m.inputs()['images']['30']['path']).read_bytes())
        with patch.object(m,'Hardware',side_effect=AssertionError('RepeatIO')),self.assertRaisesRegex(RuntimeError,'consumed'):m.main(['deploy','--cap','30','--session',str(p)],prompt=lambda _:'')
    def test_bad_UID_layout_or_readback_blocks_identity(self):
        for case in ['wrong_uid','bad_layout','stm_readback_mismatch']:
            with self.subTest(case=case):
                p=self.run_case(case,True);self.assertTrue((p/'ABORT.json').exists());self.assertEqual(m.d.load(p/'exit.json')['actual_exit'],1)
if __name__=='__main__':unittest.main()
