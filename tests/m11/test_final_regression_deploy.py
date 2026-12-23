"""Corrective STM32/Hand workflow and phase resume with existing fake devices."""
import contextlib,importlib.util,io,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import deploy_m11_final_regression as m
from types import SimpleNamespace
def module(name,path):
    s=importlib.util.spec_from_file_location(name,R/path);v=importlib.util.module_from_spec(s);s.loader.exec_module(v);return v
stm_fixture=module('corrective_stm_fixture','tests/hand_final/test_deployment_preparation.py')
hand_fixture=module('corrective_hand_fixture','tests/m11/test_mode_hand_phase_resume.py')

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=R/'.m11-deps');self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
    def stm(self,case='normal'):
        p=self.root/('stm_'+case)
        with patch('serial.Serial',side_effect=AssertionError('No serial')),contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            if case=='normal':self.assertEqual(m.main(['stm32','--session',str(p)],prompt=lambda _:'',hardware_factory=lambda q:stm_fixture.Hardware(q,case)),0)
            else:
                with self.assertRaises(RuntimeError):m.main(['stm32','--session',str(p)],prompt=lambda _:'',hardware_factory=lambda q:stm_fixture.Hardware(q,case))
        return p
    def hand(self,stm,name,source=None,case='normal',physical=None,readonly=False,fail=False):
        p=self.root/name;made=[]
        def factory(stage,image,records):
            h=hand_fixture.Hardware(stage,image,records,case,physical,readonly);made.append(h)
            if physical is None:
                h.flash[0x10010]^=0x55;h.before=bytes(h.flash) # Real app sector, not preserved final-sector padding.
            pin=m.d.load(stage.parent/'pins.json');pin['manual_connector_sha256']=m.d.sha(m.manual.__file__);m.d.save(stage.parent/'pins.json',pin)
            return h
        args=['hand','--session',str(p),'--stm32-session',str(stm)]+(['--resume-from',str(source)] if source else [])
        with patch('serial.Serial',side_effect=AssertionError('No serial')),patch.object(m,'STMHardware',side_effect=AssertionError('No STM32 in Hand stage')),contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            if fail:
                with self.assertRaises(RuntimeError):m.main(args,prompt=lambda _:'',hardware_factory=factory)
            else:self.assertEqual(m.main(args,prompt=lambda _:'',hardware_factory=factory),0)
        return p,made[0]
    def test_exact_STM_only_then_Hand_full_bytes_and_no_Bridge(self):
        p=self.stm();m.stm_receipt(p,m.inputs(),True)
        with self.assertRaises(RuntimeError):m.stm_receipt(p,m.inputs())
        q,h=self.hand(p,'hand')
        self.assertTrue(m.d.load(q/'acceptance.json')['mock_only']);self.assertTrue(m.d.load(q/'hand_stage/hand/result.json')['preserved_neighbors'])
        trace=[json.loads(s) for f in p.glob('mock_*.jsonl') for s in f.read_text().splitlines()]
        self.assertFalse(any(x['op']=='ROM_connect_once' for x in trace));self.assertEqual(h.flash[:0x10000]+h.flash[0x10000+len(h.candidate):],h.before[:0x10000]+h.before[0x10000+len(h.candidate):])
        with self.assertRaisesRegex(RuntimeError,'consumed'):m.main(['stm32','--session',str(p)],hardware_factory=lambda _:self.fail('No retry'))
    def test_postwrite_interruption_resumes_readonly_no_repeated_sector_write(self):
        p=self.stm();q,h=self.hand(p,'after_fail',case='after_transport',fail=True)
        z,k=self.hand(p,'after_resume',source=q,physical=h.flash,readonly=True)
        self.assertFalse(any(t[0]=='erase' for t in k.trace));self.assertEqual([a for phase,a,n in k.calls if phase=='after_span'][0],0x3000)
        self.assertTrue(m.d.load(z/'pins.json')['verification_only'])
    def test_UID_or_readback_failure_stops_without_Hand(self):
        for case in ('wrong_uid','stm_readback_mismatch'):
            p=self.stm(case);self.assertTrue((p/'ABORT.json').exists());self.assertFalse((p/'hand_stage').exists())
    def test_current_fault_saved_and_blocks_STM_write_before_reset(self):
        v,_=m.deployed.deployed_inputs();rows=[json.loads(x) for x in (R/'docs/testing/evidence/B_LITE/hardware/m11/mode_k0_recovery_20261223_02/runtime_pairs.jsonl').read_text().splitlines()]
        s,h=rows[-1]['snapshot'].copy(),rows[-1]['diagnostics'];s['icr_fault']=2
        p=self.root/'before';p.mkdir();hw=m.STMHardware(p)
        uid='0x1FFF7A10: '+' '.join(f'{x:08X}' for x in m.stm.f.STM_UID)
        with patch.object(m.stm.Hardware,'cli',return_value=uid),patch.object(m.deployed.read.Reader,'sample',return_value=(s,h)),patch('subprocess.run',side_effect=AssertionError('No hardware')),contextlib.redirect_stdout(io.StringIO()),self.assertRaisesRegex(RuntimeError,'needs review'):
            hw.cli(['-r32','0x1FFF7A10','12'],p,0,5)
        self.assertEqual(m.d.load(p/'before_flash_snapshot.json')['snapshot']['icr_fault'],2)
    def test_plan_has_no_device_IO(self):
        with patch('serial.Serial',side_effect=AssertionError('No IO')),patch('subprocess.run',side_effect=AssertionError('No hardware')),contextlib.redirect_stdout(io.StringIO()):self.assertEqual(m.main(['plan']),0)
    def test_postdeploy_idle_uses_candidate_layout_and_preserves_fault(self):
        p=self.stm();q,_=self.hand(p,'hand_idle');manifest=m.inputs()
        v=m.d.load(R/manifest['builds']['cap30']['path'])
        healthy={name:0 for _,name in v['snapshot']['fields']}
        healthy.update(version=v['snapshot']['version'],profile=2,initialized=1,output_inhibited=1,
                       feedback_valid=1,stationary_ms=200,tick=1000,icr_state=1)
        class Reader:
            def __init__(self,*a):
                assert a[1]==v['snapshot'] and a[2]==v['hand_diagnostics'];self.n=0
            def cli(self,args):
                assert args==['-r32','0x1FFF7A10',12]
                return '0x1FFF7A10: '+' '.join(f'{x:08X}' for x in m.stm.f.STM_UID)
            def sample(self):self.n+=1;return {**healthy,'tick':1000+self.n*100},{'selected':1}
        with patch.object(m.deployed.read,'Reader',Reader),patch.object(m.d,'Hardware',return_value=SimpleNamespace(preflight=lambda _:dict(mock_only=True))),patch.object(m.time,'sleep'),contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(m.idle(q,p,manifest,True),0)
            healthy['icr_fault']=2;healthy['icr_state']=3
            with self.assertRaisesRegex(RuntimeError,'gate failed'):m.idle(q,p,manifest,True)
        outputs=list(q.glob('idle_*'));self.assertEqual(len(outputs),2)
        self.assertTrue(any((out/'ABORT.json').exists() for out in outputs))

if __name__=='__main__':unittest.main(verbosity=2)
