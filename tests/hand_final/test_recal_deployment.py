"""Actual installed esptool writer, fake ROM/flash; assembled VM-OFF observer mocks."""
from pathlib import Path
import contextlib
import hashlib
import importlib.util
import io
import json
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import deploy_hand_recalibration as x
spec=importlib.util.spec_from_file_location('retained_rom_fixture',R/'tests/hand_final/test_rom_recovery.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)


class Chip(base.Chip):
    def __init__(self,hw):super().__init__(hw.case,hw.trace);self.hw=hw
    def get_erase_size(self,address,size):return size*2 if self.case=='overerase' else size
    def flash_begin(self,size,address,encrypted_write=False):
        assert not self.IS_STUB and size==4096 and address%4096==0 and x.BASE<=address<self.hw.end
        self.trace.append(('erase',address,size));self.address=address;self.hw.flash[address:address+size]=b'\xff'*size;return 4
    def flash_block(self,data,seq,encrypted=False):
        assert not self.IS_STUB and len(data)==1024 and 0<=seq<4
        if self.case=='write_fail' and seq==1:raise RuntimeError('Mock transport failure')
        self.trace.append(('block',self.address,seq));self.hw.flash[self.address+seq*1024:self.address+(seq+1)*1024]=data
    def flash_md5sum(self,address,size):
        assert not self.IS_STUB and size==4096;return hashlib.md5(self.hw.flash[address:address+size]).hexdigest()
    def run_stub(self):self.IS_STUB=True;self.FLASH_WRITE_SIZE=16384;return self
    def read_flash(self,address,size,progress_fn=None):
        assert self.IS_STUB and address==0 and size==len(self.hw.flash)
        self.hw.reads+=1;data=bytes(self.hw.flash)
        if self.case=='short_read':return data[:-1]
        if self.case=='neighbor' and self.hw.reads==2:return bytes([data[0]^1])+data[1:]
        return data


class Hardware(x.Hardware):
    def __init__(self,case='normal'):
        super().__init__(x.d.PORT['hand']);self.case=case;self.trace=[];self.reads=0;self.connections=0
        self.image=x.inputs()[0]['rollback'] if case=='rollback' else x.inputs()[1];self.candidate=(R/self.image['path']).read_bytes()
        self.end=(x.BASE+len(self.candidate)+4095)//4096*4096
        self.flash=bytearray(b'\xa5'*(self.end+4096));self.flash[x.BASE:x.BASE+len(self.candidate)]=self.candidate
        self.dirty=[] if case=='already_matches' else [x.BASE,x.BASE+17*4096,self.end-4096]
        for address in self.dirty:self.flash[address+10]^=0x55
        self.before=bytes(self.flash)
    def preflight(self):return dict(mock_only=True)
    def connect(self):
        self.connections+=1;chip=Chip(self)
        if self.case=='wrong_second_mac' and self.connections==2:chip.case='wrong_mac'
        return chip


class Tests(unittest.TestCase):
    def invoke(self,case='normal',allow='',action='deploy'):
        tmp=tempfile.TemporaryDirectory(prefix='mock_only_',dir=x.BUILD);self.addCleanup(tmp.cleanup)
        p=Path(tmp.name)/'deploy';hw=Hardware(case)
        prompt=lambda s:'ROLLBACK HAND VM OFF' if 'Gõ ROLLBACK' in s else 'HAND RECAL VM OFF' if 'Gõ HAND' in s else allow
        with patch('serial.Serial',side_effect=AssertionError('No hardware')),contextlib.redirect_stdout(io.StringIO()):
            result=x.main([action,'--session',str(p)],hw_factory=lambda:hw,prompt=prompt)
        return p,hw,result
    def test_actual_sdk_partial_write_preserves_all_neighbor_bytes(self):
        p,hw,code=self.invoke();self.assertEqual(code,0)
        self.assertEqual([t[1] for t in hw.trace if t[0]=='erase'],hw.dirty)
        self.assertEqual(sum(t[0]=='block' for t in hw.trace),12)
        self.assertEqual(hw.flash[:x.BASE]+hw.flash[x.BASE+len(hw.candidate):],hw.before[:x.BASE]+hw.before[x.BASE+len(hw.candidate):])
        self.assertEqual(hw.flash[x.BASE:x.BASE+len(hw.candidate)],hw.candidate)
        self.assertEqual(hw.reads,2);self.assertEqual(hw.connections,2)
        self.assertIn(('app_reset',),hw.trace)
        receipt=x.d.load(p/'hand/result.json');self.assertTrue(receipt['preserved_neighbors'])
        with self.assertRaisesRegex(RuntimeError,'Fresh project session'):x.main(['deploy','--session',str(p)])
    def test_already_matching_no_write_and_no_second_connection(self):
        p,hw,code=self.invoke('already_matches');self.assertEqual(code,0)
        self.assertFalse(any(t[0]=='erase' for t in hw.trace));self.assertEqual(hw.reads,1);self.assertEqual(hw.connections,1)
    def test_rollback_uses_retained_image_and_cannot_admit_new_candidate_validation(self):
        p,hw,code=self.invoke('rollback',action='rollback');self.assertEqual(code,0)
        self.assertTrue(x.d.load(p/'pins.json')['rollback'])
        self.assertEqual(x.d.load(p/'hand/result.json')['readback']['sha256'],x.inputs()[0]['rollback']['sha256'])
        with self.assertRaisesRegex(RuntimeError,'Candidate deployment not accepted'):x.deployed(p)
    def test_failures_never_reset_or_retry(self):
        for case in ('wrong_mac','wrong_second_mac','short_read','write_fail','overerase','neighbor'):
            with self.subTest(case=case):
                p,hw,code=self.invoke(case);self.assertEqual(code,1);self.assertTrue((p/'ABORT.json').exists())
                self.assertNotIn(('app_reset',),hw.trace)
                if case in ('wrong_mac','wrong_second_mac','short_read','overerase'):self.assertFalse(any(t[0]=='erase' for t in hw.trace))
    def test_declined_write_preserves_flash_and_plan(self):
        p,hw,code=self.invoke(allow='NO');self.assertEqual(code,1);self.assertEqual(bytes(hw.flash),hw.before)
        self.assertTrue((p/'hand/sector_plan.json').exists());self.assertEqual(hw.connections,1)
    def test_plan_no_serial_or_target_IO_and_input_rejection_before_IO(self):
        with patch('serial.Serial',side_effect=AssertionError('No devices')),patch.object(x.Hardware,'preflight',side_effect=AssertionError('No sysfs')),contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(x.main(['plan']),0)
            with self.assertRaisesRegex(RuntimeError,'No deployment authorization'):x.main(['deploy','--session',str(R/'unused_recal_mock_session')],prompt=lambda _: 'NO')
        self.assertFalse((R/'unused_recal_mock_session').exists())
    def test_installed_ROM_exact_sector_erase_and_no_image_transform(self):
        x.sdk();_,cmds,_,rom=x.d.modules();device=object.__new__(rom);wire=[]
        device.check_command=lambda *args,**kw:wire.append((args,kw))
        for address in (0x10000,0xcf000):
            self.assertEqual(device.get_erase_size(address,4096),4096)
            self.assertEqual(device.flash_begin(4096,address,logging=False),4)
            self.assertEqual(struct.unpack('<IIII',wire[-1][0][2][:16]),(4096,4,1024,address))
        _,image=x.inputs();raw=(R/image['path']).read_bytes()
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cmds._update_image_flash_params(rom,0x10000,x.d.args_for([],[]),raw),raw)
    def test_exact_observer_with_fake_serial_RAM_and_new_START_failure(self):
        import observe_hand_final_powered as o
        spec=importlib.util.spec_from_file_location('observer_fixture',R/'tests/hand_final/test_powered_observer.py')
        fixture=importlib.util.module_from_spec(spec);spec.loader.exec_module(fixture)
        class Port:
            m10_connection_setup={'mock_only':True}
            closed=False
            def read(self,n):return b'I manual_cal: SUCCESS STORED refP=15.0 refR=5.0\n'
            def get_settings(self):return dict(baudrate=115200)
            def close(self):self.closed=True
        for case,expected in (('closure',130),('START',1),('transport',1),('cross_phase_START',1)):
            with self.subTest(case=case),tempfile.TemporaryDirectory() as directory:
                p=Path(directory);s,h=fixture.pair(1000,active=False);next_s,next_h=fixture.pair(1300,active=False)
                if case=='START':next_s['starts']+=1
                if case=='cross_phase_START':x.d.save(p/'vmoff_baseline.json',{**s,'tick':900,'starts':0})
                samples=[(s,h),KeyboardInterrupt()] if case=='closure' else [(s,h),RuntimeError('Mock transport')] if case=='transport' else [(s,h),(next_s,next_h)]
                port=Port()
                with patch.object(x,'deployed'),patch('builtins.input',return_value=''),patch.object(x.d.Hardware,'preflight',return_value={'mock_only':True}),\
                     patch('m10_rf5_console_init.open_console',return_value=port),patch.object(o.Reader,'sample',side_effect=samples),\
                     patch.object(x.time,'sleep'),patch('subprocess.run',side_effect=AssertionError('No real hardware')),contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(x.observe(p,30),expected)
                out=next(q for q in p.glob('vmoff_*') if q.is_dir());self.assertTrue(port.closed)
                self.assertEqual((out/'ABORT.json').exists(),expected==1);self.assertTrue((out/'hand.bin').exists())


if __name__=='__main__':unittest.main(verbosity=2)
