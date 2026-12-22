"""Real installed write_flash/read_flash algorithm over fake ESP32 ROM/serial only."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import recover_hand_rom as x


class Port:
    def __init__(self,trace):
        self.trace=trace;self.baudrate=19200;self.bytesize=8;self.parity='N';self.stopbits=1
        self.xonxoff=self.rtscts=self.dsrdtr=False
    def get_settings(self):return {'baudrate':19200,'bytesize':8,'parity':'N','stopbits':1}
    def close(self):self.trace.append(('close',))


class Chip:
    CHIP_NAME='ESP32';IMAGE_CHIP_ID=0;FLASH_WRITE_SIZE=1024;FLASH_SECTOR_SIZE=4096
    BOOTLOADER_FLASH_OFFSET=0x1000;CHIP_DETECT_MAGIC_REG_ADDR=0x40001000
    secure_download_mode=False;IS_STUB=False
    def __init__(self,case,trace):self.case=case;self.trace=trace;self._port=Port(trace);self.data=bytearray();self.WRITE_FLASH_ATTEMPTS=1
    def read_mac(self):return bytes.fromhex('000000000001' if self.case=='wrong_mac' else x.d.MAC['hand'].replace(':',''))
    def read_reg(self,address):return 0 if self.case=='wrong_chip' else 0x00F01D83
    def get_chip_revision(self):return 300
    def get_major_chip_version(self):return 3
    def get_secure_boot_enabled(self):return False
    def get_encrypted_download_disabled(self):return False
    def get_chip_spi_pads(self):return (0,0,0,0,0)
    def flash_spi_attach(self,value):self.trace.append(('spi_attach',value))
    def flash_set_parameters(self,size):self.trace.append(('size',size))
    def flash_id(self):return 0x1540EF  #2MiB test flash
    def flash_begin(self,size,address,encrypted_write=False):
        assert not self.IS_STUB and size==780592 and address==0x10000 and not encrypted_write
        self.trace.append(('ROM_begin',size,address));self.size=size;return (size+1023)//1024
    def flash_block(self,data,seq,encrypted=False):
        assert not self.IS_STUB and len(data)==1024 and seq*1024==len(self.data) and not encrypted
        self.trace.append(('ROM_block',seq,len(data)))
        if self.case=='checksum' and seq==11:
            from esptool.util import FatalError
            raise FatalError.WithResult('Fake ROM bad checksum',b'\xc1\x00')
        self.data.extend(data)
    def flash_md5sum(self,address,size):
        assert not self.IS_STUB and size==780592 and address==0x10000
        self.trace.append(('ROM_MD5',size))
        if self.case=='missing_md5':
            from esptool.util import NotImplementedInROMError
            raise NotImplementedInROMError(self,self.flash_md5sum)
        return '0'*32 if self.case=='bad_md5' else hashlib.md5(self.data[:size]).hexdigest()
    def run_stub(self):
        self.trace.append(('stub_after_write',));self.IS_STUB=True;self.FLASH_WRITE_SIZE=16384;return self
    def read_flash(self,address,size,progress_fn=None):
        assert self.IS_STUB and address==0x10000 and size==780592
        self.trace.append(('read',size))
        data=bytes(self.data[:size])
        if self.case=='short_read':return data[:-1]
        if self.case=='wrong_read':return b'X'+data[1:]
        return data
    def hard_reset(self):self.trace.append(('app_reset',))
    def flash_defl_begin(self,*a,**kw):raise AssertionError('Compressed write forbidden')
    def flash_defl_block(self,*a,**kw):raise AssertionError('Compressed write forbidden')
    def flash_finish(self,*a,**kw):raise AssertionError('ROM reset/finish before identity forbidden')
    def erase_flash(self):raise AssertionError('Erase-all forbidden')


class Hardware(x.Hardware):
    def __init__(self,case='normal'):super().__init__(x.d.PORT['hand']);self.case=case;self.trace=[];self.chip=None
    def preflight(self):
        self.trace.append(('preflight',))
        if self.case=='busy':raise RuntimeError('Busy/unverifiable serial port')
        return {'actual_by_path':self.port,'resolved':'/dev/MOCK_ONLY','fuser_exit':1}
    def connect(self):self.trace.append(('connect',19200));self.chip=Chip(self.case,self.trace);return self.chip


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out=Path(tempfile.mkdtemp(prefix='mock_runs_',dir=x.PREP))
        # File/API only, no serial or sysfs.
        with patch('serial.Serial',side_effect=AssertionError('Physical IO forbidden')):
            cls.contract=x.sdk()

    def invoke(self,name,case='normal',code=0):
        p=self.out/name;hw=Hardware(case)
        with patch('serial.Serial',side_effect=AssertionError('Physical IO forbidden')):
            result=x.main(['recover','--session',str(p)],hw_factory=lambda:hw,prompt=lambda _:'ROM HAND VM OFF')
        self.assertEqual(result,code)
        (p/'mock_calls.json').write_text(json.dumps(hw.trace))
        return p,hw

    def test_actual_installed_ROM_no_compress_algorithm_and_full_read(self):
        p,hw=self.invoke('pass');ops=[t[0] for t in hw.trace]
        self.assertEqual(ops.count('connect'),1);self.assertEqual(ops.count('ROM_begin'),1)
        self.assertEqual(ops.count('ROM_block'),763)
        self.assertLess(ops.index('ROM_MD5'),ops.index('stub_after_write'))
        self.assertLess(ops.index('read'),ops.index('app_reset'))
        a=x.inputs();self.assertEqual(bytes(hw.chip.data[:a['bytes']]),(R/a['path']).read_bytes())
        self.assertTrue(all(v==255 for v in hw.chip.data[a['bytes']:]))
        self.assertEqual(x.d.sha(p/'hand/application_readback.bin'),a['sha256'])
        self.assertFalse(x.d.load(p/'result.json')['bridge_stm32_deployed'])
        with self.assertRaisesRegex(RuntimeError,'Fresh project session'):
            x.main(['recover','--session',str(p)],hw_factory=lambda:hw)

    def test_checksum_and_MD5_fail_no_stub_read_reset_or_retry(self):
        for case in ('checksum','bad_md5','missing_md5'):
            with self.subTest(case=case):
                p,hw=self.invoke(case,case,1);ops=[t[0] for t in hw.trace]
                self.assertEqual(ops.count('ROM_begin'),1)
                self.assertNotIn('stub_after_write',ops);self.assertNotIn('read',ops);self.assertNotIn('app_reset',ops)
                if case=='checksum':self.assertEqual(ops.count('ROM_block'),12)
                self.assertTrue((p/'ABORT.json').exists())

    def test_identity_and_ownership_fail_before_flash(self):
        for case in ('wrong_mac','wrong_chip','busy'):
            with self.subTest(case=case):
                p,hw=self.invoke(case,case,1);ops=[t[0] for t in hw.trace]
                self.assertNotIn('ROM_begin',ops);self.assertNotIn('stub_after_write',ops)
                self.assertFalse((p/'hand/write.once').exists())
                if case=='busy':self.assertFalse((p/'deployment.once').exists())

    def test_readback_mismatch_no_app_reset(self):
        for case in ('short_read','wrong_read'):
            p,hw=self.invoke(case,case,1)
            ops=[t[0] for t in hw.trace]
            self.assertIn('read',ops);self.assertIn('ROM_MD5',ops)
            self.assertNotIn('app_reset',ops);self.assertTrue((p/'ABORT.json').exists())
            self.assertEqual(x.d.load(p/'hand/result.json')['status'],'INCOMPLETE')

    def test_plan_never_opens_device(self):
        with patch('serial.Serial',side_effect=AssertionError('No hardware in plan')),patch.object(x.Hardware,'preflight',side_effect=AssertionError('No USB in plan')):
            self.assertEqual(x.main(['plan']),0)

    def test_unsupported_target_or_input_no_authorization(self):
        p=self.out/'no_authorization'
        with self.assertRaisesRegex(RuntimeError,'No operator authorization'):
            x.main(['recover','--session',str(p)],hw_factory=lambda:Hardware(),prompt=lambda _:'')
        self.assertFalse(p.exists())
        self.assertEqual(self.contract['block_bytes'],1024)

    def test_real_ROM_flash_block_does_not_retry_checksum(self):
        _,_,_,rom=x.d.modules();chip=object.__new__(rom);calls=[]
        def command(*a,**kw):
            calls.append(a)
            from esptool.util import FatalError
            raise FatalError('mock checksum failure')
        chip.check_command=command
        from esptool.util import FatalError
        with self.assertRaises(FatalError):chip.flash_block(b'\x55'*1024,11)
        self.assertEqual(len(calls),1)


if __name__=='__main__':unittest.main(verbosity=2)
