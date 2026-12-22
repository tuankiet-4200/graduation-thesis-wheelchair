"""Probe selection and STM-only continuation; all hardware IO mocked."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import continue_stm32_final as z
spec=importlib.util.spec_from_file_location('retained_stm_fixture',R/'tests/hand_final/test_deployment_preparation.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)


class HW(base.Hardware):
    def preflight(self,role):
        assert role=='stm32'
        result=super().preflight(role)
        text='No ST-LINK detected' if self.case=='no_probe' else 'ST-LINK SN : '+z.d.SN+'\n'
        z.listed_expected_probe(text);self.note('CLI_probe_list',SN=z.d.SN)
        return result
    def connect(self,*a):raise AssertionError('No ESP access')


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out=Path(tempfile.mkdtemp(prefix='mock_runs_',dir=z.PREP))
    def invoke(self,name,case='normal',expected=0):
        p=self.out/name;hw=HW(p,case)
        with patch('serial.Serial',side_effect=AssertionError('Physical serial forbidden')):
            rc=z.main(['--session',str(p)],hw_factory=lambda _:hw,prompt=lambda _:'STM32 ONLY VM OFF')
        self.assertEqual(rc,expected);return p,hw
    def trace(self,p):
        return [json.loads(line) for q in p.glob('mock_*.jsonl') for line in q.read_text().splitlines()]
    def test_actual_retained_approved_MD5_and_prewrite_error_offline(self):
        images,hand,path,bridge=z.inputs()
        self.assertEqual(images['stm32'][0]['bytes'],39316)
        self.assertEqual(bridge['status'],'DEPLOYMENT_ACCEPTED_DEVICE_MD5_PLUS_PARTIAL_READBACK')
        self.assertFalse(bridge['full_byte_readback_PASS'])
        self.assertEqual(hand['status'],'FULL_APPLICATION_IDENTITY_PASS')
    def test_list_parser_preserves_unique_exact_identity(self):
        for text in ('ST-LINK SN : '+z.d.SN,'STLink SN : '+z.d.SN.lower(),'Serial number : '+z.d.SN):
            self.assertEqual(z.listed_expected_probe(text),[z.d.SN])
        for text in ('No ST-LINK detected','ST-LINK SN : '+'0'*24,'ST-LINK SN : '+z.d.SN+'\nST-LINK SN : '+z.d.SN,'ST-LINK SN : MALFORMED'):
            with self.subTest(text=text),self.assertRaises(RuntimeError):z.listed_expected_probe(text)
    def test_real_adapter_preflight_only_STM_and_list_before_UID(self):
        p=self.out/'adapter';(p/'stm32').mkdir(parents=True)
        hw=z.Hardware(p)
        with patch.object(z.f.Hardware,'preflight',return_value={'STLink_SN':z.d.SN}) as usb,patch.object(hw,'list_probe',return_value='ST-LINK SN : '+z.d.SN):
            hw.preflight('stm32');usb.assert_called_once_with('stm32')
            with self.assertRaisesRegex(RuntimeError,'STM32-only'):hw.preflight('hand')
        self.assertTrue(z.d.load(p/'stm32/probe_list_validation.json')['unique_match'])
        with self.assertRaisesRegex(RuntimeError,'forbidden'):hw.connect('bridge')
    def test_complete_UID_program_full_readback_and_ESP_untouched(self):
        p,_=self.invoke('complete');trace=self.trace(p)
        self.assertEqual([t['role'] for t in trace if t['op']=='USB_preflight'],['stm32'])
        commands=[t['args'] for t in trace if t['op']=='CubeProgrammer']
        self.assertEqual(len(commands),3);self.assertEqual(commands[0],['-r32','0x1FFF7A10','12'])
        self.assertEqual(commands[1][0],'-d');self.assertEqual(commands[2][:2],['-u','0x08000000'])
        self.assertFalse(any(t['op'] in ('ROM_connect_once','write_flash_once','read_flash') for t in trace))
        result=z.d.load(p/'stm32/result.json')
        self.assertEqual(result['status'],'FULL_APPLICATION_IDENTITY_PASS')
        self.assertEqual(z.d.sha(Path(result['readbacks']['0x08000000']['path'])),z.inputs()[0]['stm32'][0]['sha256'])
        self.assertFalse((p/'bridge/write.once').exists());self.assertFalse((p/'hand/write.once').exists())
        self.assertFalse(z.d.load(p/'result.json')['new_ESP_IO'])
    def test_missing_probe_wrong_UID_or_readback_stop_no_retry(self):
        for case,count in (('no_probe',0),('wrong_uid',1),('wrong_stlink',1),('stm_readback_mismatch',3)):
            p,_=self.invoke(case,case,1);trace=self.trace(p)
            commands=[t for t in trace if t['op']=='CubeProgrammer']
            self.assertEqual(len(commands),count);self.assertTrue((p/'ABORT.json').exists())
            if count<=1:self.assertFalse(any('-d' in t['args'] for t in commands))
    def test_plan_invalid_input_and_consumed_directory_no_hardware(self):
        with patch('serial.Serial',side_effect=AssertionError('No device')):
            self.assertEqual(z.main(['--plan']),0)
            with self.assertRaisesRegex(RuntimeError,'No STM32 authorization'):
                z.main(['--session',str(self.out/'invalid_input')],prompt=lambda _:'')
        self.assertFalse((self.out/'invalid_input').exists())
        p,hw=self.invoke('consumed','wrong_uid',1);before=self.trace(p)
        with self.assertRaisesRegex(RuntimeError,'Fresh project session'):
            z.main(['--session',str(p)],hw_factory=lambda _:hw)
        self.assertEqual(self.trace(p),before)


if __name__=='__main__':unittest.main(verbosity=2)
