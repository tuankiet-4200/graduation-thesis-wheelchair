"""ROM MD5 API correctness and explicit method approval; fake devices only."""
import hashlib
import importlib.util
from pathlib import Path
import struct
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import continue_bridge_md5 as z
spec=importlib.util.spec_from_file_location('MD5_stm_fixture',R/'tests/hand_final/test_deployment_preparation.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)


class Port:
    baudrate=19200;bytesize=8;parity='N';stopbits=1;xonxoff=False;rtscts=False;dsrdtr=False
    def __init__(self,trace):self.trace=trace
    def get_settings(self):return {'baudrate':19200,'bytesize':8,'parity':'N','stopbits':1}
    def close(self):self.trace.append(('close',))


class Chip:
    CHIP_NAME='ESP32';IS_STUB=False;ESP_SPI_FLASH_MD5=0x13
    def __init__(self,hw):self.hw=hw;self._port=Port(hw.trace)
    def read_mac(self):
        return bytes.fromhex('000000000001' if self.hw.case=='wrong_mac' else z.d.MAC['bridge'].replace(':',''))
    def get_chip_spi_pads(self):return (0,0,0,0,0)
    def flash_spi_attach(self,pads):self.hw.trace.append(('ROM_SPI_attach',pads))
    def flash_set_parameters(self,size):self.hw.trace.append(('ROM_geometry',size))
    def flash_md5sum(self,address,size):
        _,_,loader,_=z.d.modules()
        return loader.ESPLoader.flash_md5sum(self,address,size)
    def check_command(self,description,opcode,data,**kw):
        self.hw.trace.append(('MD5_command',opcode,struct.unpack('<IIII',data),kw['resp_data_len']))
        assert opcode==0x13 and struct.unpack('<IIII',data)==(0x10000,816880,0,0) and kw['resp_data_len']==32
        if self.hw.case=='bad_digest':return b'0'*32
        if self.hw.case=='invalid_digest':return b'not a digest'
        return self.hw.expected.encode('ascii')
    def hard_reset(self):
        assert z.d.load(self.hw.session/'method_approval.json')['approved'] is True
        self.hw.trace.append(('approved_app_reset',))
    def run_stub(self):raise AssertionError('No stub needed for ROM MD5')
    def read_flash(self,*a):raise AssertionError('No bulk flash read')
    def flash_begin(self,*a):raise AssertionError('No Bridge erase/write')
    def flash_block(self,*a):raise AssertionError('No Bridge write')


class HW(z.ROMMD5):
    def __init__(self,p,case='normal'):
        super().__init__(p);self.case=case;self.trace=[]
        self.expected=z.inputs()[2]
    def preflight(self,role):
        assert role=='bridge';self.trace.append(('preflight','bridge'));return {'resolved':'/dev/MOCK_ONLY','fuser_exit':1}
    def connect(self,role):
        assert role=='bridge';self.trace.append(('manual_ROM_connect',19200));return Chip(self)


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out=Path(tempfile.mkdtemp(prefix='mock_runs_',dir=z.PREP));z.x.sdk(True)
    def invoke(self,name,case='normal',approve=False,expected_code=0,review_answer=''):
        p=self.out/name;hw=HW(p,case);handoff=[]
        def stm_factory(q):
            assert z.d.load(p/'method_approval.json')['approved'] is True
            assert z.d.load(p/'bridge/result.json')['status']=='DEPLOYMENT_ACCEPTED_DEVICE_MD5_PLUS_PARTIAL_READBACK'
            handoff.append(True);return base.Hardware(q)
        def prompt(text):
            if text.startswith('Gõ '+z.APPROVAL):
                if review_answer is None:raise EOFError()
                return z.APPROVAL if approve else review_answer
            return ''
        with patch('serial.Serial',side_effect=AssertionError('Physical hardware forbidden')):
            code=z.main(['--session',str(p)],bridge_factory=lambda _:hw,stm_factory=stm_factory,prompt=prompt)
        self.assertEqual(code,expected_code);return p,hw,handoff
    def test_review_actual_partial_and_local_hash_only(self):
        images,exact,md5=z.inputs()
        self.assertEqual(exact['verified_bytes'],393216)
        self.assertEqual(md5,'7aa443c4158b568cdeb03ef360ccc419')
        self.assertEqual(images['bridge'][0]['sha256'],'9885f88142926d362188123d69a996db16786d651da1ef976a00ef0eb688efb7')
    def test_MD5_match_without_method_approval_never_STM(self):
        for i,answer in enumerate(('',None,'YES')):
            p,hw,handoff=self.invoke('pending_'+str(i),expected_code=2,review_answer=answer)
            self.assertFalse(handoff);self.assertFalse((p/'stm32/write.once').exists())
            self.assertFalse((p/'ABORT.json').exists());self.assertFalse(z.d.load(p/'method_approval.json')['approved'])
            state=z.d.load(p/'bridge/result.json')
            self.assertEqual(state['status'],'DEVICE_MD5_MATCH_PENDING_METHOD_APPROVAL')
            self.assertFalse(state['full_byte_readback_PASS']);self.assertFalse(state['device_SHA256_readback_PASS'])
            self.assertFalse(any(t[0]=='approved_app_reset' for t in hw.trace))
    def test_approved_method_then_STM_full_readback_no_Bridge_full_readback_claim(self):
        p,hw,handoff=self.invoke('accepted',approve=True)
        self.assertTrue(handoff)
        self.assertEqual(sum(t[0]=='MD5_command' for t in hw.trace),1)
        self.assertEqual(sum(t[0]=='approved_app_reset' for t in hw.trace),1)
        self.assertFalse((p/'bridge/application_readback.bin').exists())
        self.assertFalse((p/'bridge/write.once').exists());self.assertFalse((p/'hand/write.once').exists())
        state=z.d.load(p/'result.json')
        self.assertEqual(state['status'],'HAND_RETAINED_BRIDGE_MD5_ACCEPTED_STM32_FULL_READBACK_PASS')
        self.assertFalse(state['full_Bridge_byte_readback_PASS'])
        self.assertEqual(z.d.load(p/'stm32/result.json')['status'],'FULL_APPLICATION_IDENTITY_PASS')
        with self.assertRaisesRegex(RuntimeError,'All3 identity PASS'):z.f.deployed(p,allow_mock=True)
    def test_MD5_mismatch_bad_response_wrong_MAC_stop(self):
        for case in ('bad_digest','invalid_digest','wrong_mac'):
            p,hw,handoff=self.invoke(case,case,approve=True,expected_code=1)
            self.assertFalse(handoff);self.assertFalse((p/'stm32/write.once').exists())
            self.assertTrue((p/'ABORT.json').exists())
            self.assertFalse(any(t[0]=='approved_app_reset' for t in hw.trace))
            self.assertEqual(sum(t[0]=='MD5_command' for t in hw.trace),0 if case=='wrong_mac' else 1)
    def test_installed_ROM_and_stub_MD5_packet_range_and_return_forms(self):
        _,_,loader,_=z.d.modules();expected='7aa443c4158b568cdeb03ef360ccc419'
        for stub in (False,True):
            calls=[]
            def command(*a,**kw):
                calls.append((a,kw));return bytes.fromhex(expected) if stub else expected.encode('ascii')
            chip=SimpleNamespace(CHIP_NAME='ESP32',IS_STUB=stub,ESP_SPI_FLASH_MD5=0x13,check_command=command)
            self.assertEqual(loader.ESPLoader.flash_md5sum(chip,0x10000,816880),expected)
            args,kw=calls[0]
            self.assertEqual(args[1],0x13);self.assertEqual(struct.unpack('<IIII',args[2]),(0x10000,816880,0,0))
            self.assertEqual(kw['resp_data_len'],16 if stub else 32)
    def test_plan_and_invalid_initial_input_never_devices(self):
        with patch('serial.Serial',side_effect=AssertionError('No device')):
            self.assertEqual(z.main(['--plan']),0)
            with self.assertRaisesRegex(RuntimeError,'No operator authorization'):
                z.main(['--session',str(self.out/'no_authorization')],prompt=lambda _:'NOT ENTER')
        self.assertFalse((self.out/'no_authorization').exists())


if __name__=='__main__':unittest.main(verbosity=2)
