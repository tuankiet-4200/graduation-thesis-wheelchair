"""Installed SDK/ROM sector algorithm over fake devices; no physical USB/SWD."""
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import recover_hand_sectors as x
spec=importlib.util.spec_from_file_location('rom_test_fixture',R/'tests/hand_final/test_rom_recovery.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)


class Chip(base.Chip):
    def __init__(self,hw):
        super().__init__(hw.case,hw.trace);self.hw=hw
    def get_erase_size(self,address,size):return size*2 if self.case=='overerase' else size
    def flash_begin(self,size,address,encrypted_write=False):
        assert not self.IS_STUB and self.FLASH_WRITE_SIZE==1024
        assert size==4096 and address%4096==0 and x.BASE<=address<x.END
        self.trace.append(('erase_sector',address,size));self.address=address
        self.hw.flash[address:address+size]=b'\xff'*size
        return 4
    def flash_block(self,data,seq,encrypted=False):
        assert not self.IS_STUB and len(data)==1024 and 0<=seq<4
        self.trace.append(('write_block',self.address,seq))
        if self.case=='write_failure' and seq==1:
            from esptool.util import FatalError
            raise FatalError.WithResult('Fake ROM checksum',b'\x01\x07')
        self.hw.flash[self.address+seq*1024:self.address+(seq+1)*1024]=data
    def flash_md5sum(self,address,size):
        assert not self.IS_STUB and size==4096
        self.trace.append(('ROM_MD5',address,size))
        return hashlib.md5(self.hw.flash[address:address+size]).hexdigest()
    def read_flash(self,address,size,progress_fn=None):
        assert self.IS_STUB and address==0 and size==x.SPAN_END
        self.trace.append(('span_read',self.hw.reads));self.hw.reads+=1
        data=bytes(self.hw.flash)
        if self.case=='short_before' and self.hw.reads==1:return data[:-1]
        if self.hw.reads==2:
            if self.case=='collateral':return bytes([data[0]^1])+data[1:]
            if self.case=='wrong_after':return data[:x.BASE]+bytes([data[x.BASE]^1])+data[x.BASE+1:]
        return data
    def run_stub(self):
        self.trace.append(('stub',));self.IS_STUB=True;self.FLASH_WRITE_SIZE=16384;return self


class Hardware(x.Hardware):
    def __init__(self,case='normal'):
        super().__init__(x.d.PORT['hand']);self.case=case;self.trace=[];self.reads=0
        self.candidate=(R/x.inputs()['path']).read_bytes()
        self.flash=bytearray(b'\xa5'*x.SPAN_END);self.flash[x.BASE:x.BASE+x.SIZE]=self.candidate
        self.dirty=[x.BASE,x.BASE+17*4096,x.END-4096]
        if case=='all_differ':
            self.dirty=list(range(x.BASE,x.END,4096))
        if case=='already_matches':self.dirty=[]
        for address in self.dirty:self.flash[address+15]^=0x55
        self.before=bytes(self.flash)
    def preflight(self):self.trace.append(('preflight',));return {'resolved':'/dev/MOCK_ONLY','fuser_exit':1}
    def connect(self):self.trace.append(('connect_ROM',));return Chip(self)


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out=Path(tempfile.mkdtemp(prefix='mock_runs_',dir=x.PREP))
        with patch('serial.Serial',side_effect=AssertionError('No hardware')):x.previous.sdk()

    def invoke(self,name,case='normal',expected=0,authorize=''):
        p=self.out/name;hw=Hardware(case)
        def prompt(text):return 'SECTOR HAND VM OFF' if 'Gõ SECTOR' in text else authorize
        with patch('serial.Serial',side_effect=AssertionError('No physical devices')):
            code=x.main(['recover','--session',str(p)],hw_factory=lambda:hw,prompt=prompt)
        self.assertEqual(code,expected)
        (p/'mock_calls.json').write_text(json.dumps(hw.trace));return p,hw

    def test_noncontiguous_dirty_only_and_partial_tail_preserved(self):
        p,hw=self.invoke('noncontiguous');erases=[t for t in hw.trace if t[0]=='erase_sector']
        self.assertEqual([t[1] for t in erases],hw.dirty)
        self.assertTrue(all(t[2]==4096 for t in erases))
        self.assertEqual(sum(t[0]=='write_block' for t in hw.trace),12)
        self.assertEqual(sum(t[0]=='connect_ROM' for t in hw.trace),2)
        self.assertEqual(sum(t[0]=='span_read' for t in hw.trace),2)
        self.assertEqual(hw.flash[x.BASE:x.BASE+x.SIZE],hw.candidate)
        self.assertEqual(hw.flash[:x.BASE]+hw.flash[x.BASE+x.SIZE:],hw.before[:x.BASE]+hw.before[x.BASE+x.SIZE:])
        last=(p/f'hand/sectors/{x.END-4096:08x}.bin').read_bytes()
        self.assertEqual(last[x.SIZE%4096:],b'\xa5'*1744)
        self.assertEqual(x.d.sha(p/'hand/application_readback.bin'),x.inputs()['sha256'])
        receipt=x.d.load(p/'hand/result.json');self.assertTrue(receipt['preserved_neighbors_verified'])
        self.assertTrue(receipt['application_reset_requested'])
        with self.assertRaisesRegex(RuntimeError,'Fresh project session'):
            x.main(['recover','--session',str(p)],hw_factory=lambda:hw)

    def test_complete_read_required_and_no_full_rewrite_fallback(self):
        for case in ('short_before','all_differ'):
            p,hw=self.invoke(case,case,1)
            self.assertFalse(any(t[0] in ('erase_sector','write_block','app_reset') for t in hw.trace))
            self.assertTrue((p/'ABORT.json').exists())

    def test_no_write_without_second_authorization(self):
        p,hw=self.invoke('declined',expected=1,authorize='NO')
        self.assertFalse(any(t[0]=='erase_sector' for t in hw.trace))
        self.assertEqual(hw.flash,hw.before)

    def test_sector_write_failure_once_no_next_sector_or_reset(self):
        p,hw=self.invoke('write_failure','write_failure',1)
        self.assertEqual(sum(t[0]=='erase_sector' for t in hw.trace),1)
        self.assertEqual(sum(t[0]=='write_block' for t in hw.trace),2)
        self.assertEqual(sum(t[0]=='span_read' for t in hw.trace),1)
        self.assertFalse(any(t[0]=='app_reset' for t in hw.trace))

    def test_overerase_contract_rejected_before_flash_begin(self):
        p,hw=self.invoke('overerase','overerase',1)
        self.assertFalse(any(t[0] in ('erase_sector','write_block','app_reset') for t in hw.trace))

    def test_second_ROM_identity_mismatch_before_write(self):
        p=self.out/'second_mac';hw=Hardware();connect=hw.connect
        def wrong_second():
            device=connect()
            if sum(t[0]=='connect_ROM' for t in hw.trace)==2:device.case='wrong_mac'
            return device
        hw.connect=wrong_second
        with patch('serial.Serial',side_effect=AssertionError('No hardware')):
            code=x.main(['recover','--session',str(p)],hw_factory=lambda:hw,
                prompt=lambda text:'SECTOR HAND VM OFF' if 'Gõ SECTOR' in text else '')
        self.assertEqual(code,1)
        self.assertFalse(any(t[0] in ('erase_sector','write_block','app_reset') for t in hw.trace))

    def test_final_app_and_collateral_fail_closed(self):
        for case in ('collateral','wrong_after'):
            p,hw=self.invoke(case,case,1)
            self.assertFalse(any(t[0]=='app_reset' for t in hw.trace))
            self.assertTrue((p/'hand/final_mismatches.json').exists())

    def test_already_good_read_only_no_programming_reset_until_identity(self):
        p,hw=self.invoke('already_matches','already_matches')
        self.assertFalse(any(t[0] in ('erase_sector','write_block') for t in hw.trace))
        self.assertEqual(sum(t[0]=='connect_ROM' for t in hw.trace),1)
        self.assertEqual(sum(t[0]=='span_read' for t in hw.trace),1)

    def test_real_ROM_erase_packet_exact_sector_and_transform_nop(self):
        _,cmds,_,rom=x.d.modules();device=object.__new__(rom);commands=[]
        device.check_command=lambda *args,**kw:commands.append((args,kw))
        count=device.flash_begin(4096,0xAB000,logging=False)
        self.assertEqual(count,4)
        self.assertEqual(struct.unpack('<IIII',commands[0][0][2][:16]),(4096,4,1024,0xAB000))
        hw=Hardware();before=bytes(hw.flash);desired,records=x.plan_sectors(before,hw.candidate)
        for address in hw.dirty:
            raw=desired[address:address+4096]
            self.assertEqual(cmds._update_image_flash_params(rom,address,x.d.args_for([],[]),raw),raw)

    def test_plan_no_hardware_or_initial_authorization(self):
        with patch('serial.Serial',side_effect=AssertionError('No devices')),patch.object(x.Hardware,'preflight',side_effect=AssertionError('No USB')):
            self.assertEqual(x.main(['plan']),0)
            with self.assertRaisesRegex(RuntimeError,'No operator authorization'):
                x.main(['recover','--session',str(self.out/'no_auth')],prompt=lambda _:'')
        self.assertFalse((self.out/'no_auth').exists())


if __name__=='__main__':unittest.main(verbosity=2)
