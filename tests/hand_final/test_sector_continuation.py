"""Accept retained physical Hand receipt offline; fake only Bridge/STM32 operations."""
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import recover_hand_final as x
SOURCE=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_final_sector_recover_20261221_01'
PREP=R/'docs/testing/evidence/M10_HAND_FINAL/hand_continuation_preparation_20261221_01'
spec=importlib.util.spec_from_file_location('hand_continue_mock',R/'tests/hand_final/test_deployment_preparation.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.out=Path(tempfile.mkdtemp(prefix='mock_runs_',dir=PREP))
    def invoke(self,name,case='normal',code=0):
        p=self.out/name;hw=base.Hardware(p,case)
        with patch.object(x,'sdk'),patch('serial.Serial',side_effect=AssertionError('No hardware')):
            actual=x.main(['continue','--session',str(p),'--hand-session',str(SOURCE)],hw_factory=lambda _:hw,
                prompt=lambda _:'CONTINUE BRIDGE STM32 VM OFF')
        self.assertEqual(actual,code);return p,hw
    def trace(self,p):return [json.loads(line) for q in p.glob('mock_*.jsonl') for line in q.read_text().splitlines()]
    def test_actual_sector_receipt_and_byte_preservation_offline(self):
        with patch('serial.Serial',side_effect=AssertionError('No hardware')):
            receipt,path=x.retained_hand(SOURCE)
        self.assertEqual(receipt['mismatched_sectors'],36)
        self.assertEqual(path.stat().st_size,780592)
        self.assertTrue(receipt['preserved_neighbors_verified'])
    def test_exact_continuation_no_Hand_operations_and_existing_idle_gate(self):
        p,hw=self.invoke('complete');trace=self.trace(p)
        self.assertEqual([t['role'] for t in trace if t['op']=='USB_preflight'],['bridge','stm32'])
        self.assertEqual([t['role'] for t in trace if t['op']=='ROM_connect_once'],['bridge'])
        self.assertEqual(sum(t['op']=='write_flash_once' for t in trace),1)
        self.assertEqual(sum(t['op']=='CubeProgrammer' for t in trace),3)
        self.assertFalse((p/'hand/write.once').exists())
        self.assertEqual(x.d.load(p/'result.json')['status'],'THREE_APPLICATION_IDENTITIES_PASS')
        self.assertFalse(x.d.load(p/'retained_hand_identity.json')['new_hand_IO'])
        self.assertEqual(x.f.deployed(p,allow_mock=True)['images']['hand']['bytes'],780592)
        x.f.idle(p,hw)
        with self.assertRaisesRegex(RuntimeError,'Mock/missing provenance'):x.f.deployed(p)
    def test_bridge_failure_stops_before_STM_and_never_Hand(self):
        p,_=self.invoke('bridge_failure','write_failure',1)
        self.assertTrue((p/'ABORT.json').exists())
        self.assertFalse((p/'stm32/write.once').exists());self.assertFalse((p/'hand/write.once').exists())
        self.assertEqual([t['role'] for t in self.trace(p) if t['op']=='ROM_connect_once'],['bridge'])
    def test_bad_receipts_rejected_before_device_access(self):
        for case in ('ABORT','bad_count','bad_span','wrong_producer','mock'):
            source=self.out/case;shutil.copytree(SOURCE,source)
            receipt=x.d.load(source/'hand/result.json');receipt['readbacks']['0x10000']['path']=str(source/'hand/application_readback.bin')
            if case=='bad_count':receipt['mismatched_sectors']=35
            x.d.save(source/'hand/result.json',receipt)
            if case=='ABORT':x.d.save(source/'ABORT.json',{'reason':'mock failure'})
            if case=='bad_span':
                f=source/'hand/after_span.bin';data=f.read_bytes();f.write_bytes(bytes([data[0]^1])+data[1:])
            if case in ('wrong_producer','mock'):
                pin=x.d.load(source/'pins.json')
                if case=='wrong_producer':pin['helper_sha256']='0'*64
                else:pin['mock_only']=True
                x.d.save(source/'pins.json',pin)
            with self.subTest(case=case),patch('serial.Serial',side_effect=AssertionError('No physical IO')):
                with self.assertRaises(RuntimeError):x.retained_hand(source)
    def test_installed_continuation_API_file_only(self):
        p=subprocess.run([x.d.PYTHON,'-B','tools/recover_hand_final.py','plan-continue'],cwd=R,capture_output=True,text=True)
        (self.out/'plan_continue.log').write_text(p.stdout+p.stderr)
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)


if __name__=='__main__':unittest.main(verbosity=2)
