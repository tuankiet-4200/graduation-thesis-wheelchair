"""Retained physical regions and new16KiB reads; fake Bridge/STM hardware only."""
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import struct
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import continue_bridge_readback as z
spec=importlib.util.spec_from_file_location('previous_readonly_mock',R/'tests/hand_final/test_bridge_readback_continuation.py')
prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
PREP=R/'docs/testing/evidence/M10_HAND_FINAL/bridge_resume_preparation_20261221_05'


class Bridge(prior.Bridge):
    mock_only=True
    def connect(self,role):
        chip=super().connect(role)
        z.d.save(self.session/'bridge/connection.json',dict(method='manual',sync='FRESH_ROM_PASS',
            by_path=z.d.PORT['bridge'],settings={'baudrate':19200}))
        return chip


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out=Path(tempfile.mkdtemp(prefix='mock_runs_',dir=PREP));z.x.sdk(True)
    def invoke(self,name,source=None,case='normal',code=0):
        source=source or z.RESUME_SOURCE;p=self.out/name;b=Bridge(p,case);handoff=[]
        resume=z.load_resume(source,z.inputs()['bridge'][0],allow_mock=True)
        expected_reads=(816880-resume['verified_bytes']+16383)//16384
        def stm(q):
            self.assertEqual(sum(t[0]=='read' for t in b.trace),expected_reads)
            self.assertEqual(sum(t[0]=='app_reset' for t in b.trace),1)
            handoff.append(True);return prior.base.Hardware(q)
        with patch('serial.Serial',side_effect=AssertionError('No physical serial')):
            rc=z.main(['--session',str(p),'--resume-from',str(source)],bridge_factory=lambda _:b,stm_factory=stm,
                prompt=lambda _:'READ BRIDGE THEN STM32 VM OFF')
        self.assertEqual(rc,code);return p,b,handoff
    def test_actual_five_regions_validated_from_bytes_no_device(self):
        with patch('serial.Serial',side_effect=AssertionError('No device')):
            r=z.load_resume(z.RESUME_SOURCE,z.inputs()['bridge'][0])
        self.assertEqual(r['verified_bytes'],327680);self.assertEqual(len(r['records']),5)
    def test_exact_resume_60000_thirty_reads_then_STM(self):
        p,b,handoff=self.invoke('complete')
        reads=[t for t in b.trace if t[0]=='read']
        self.assertEqual(len(reads),30);self.assertEqual(reads[0][1],0x60000)
        self.assertEqual(reads[-1][1:],(0xD4000,14064));self.assertTrue(all(t[1]>=0x60000 and t[2]<=16384 for t in reads))
        self.assertTrue(handoff);self.assertEqual(z.d.sha(p/'bridge/application_readback.bin'),z.inputs()['bridge'][0]['sha256'])
        state=z.d.load(p/'bridge/result.json');self.assertEqual(len(state['regions']),35)
        self.assertTrue(all(r.get('reused_from') for r in state['regions'][:5]))
        self.assertFalse(state['write_performed']);self.assertFalse((p/'hand/write.once').exists())
        z.f.deployed(p,allow_mock=True)
    def test_interruption_preserves_each_region_and_next_resume_skips_it(self):
        first,b,handoff=self.invoke('interrupted',case='read_error',code=1)
        self.assertFalse(handoff)
        r=z.load_resume(first,z.inputs()['bridge'][0],allow_mock=True)
        self.assertEqual(len(r['records']),7);self.assertEqual(r['verified_bytes'],360448)
        second,b,handoff=self.invoke('next_after_interruption',source=first)
        self.assertEqual([t[1] for t in b.trace if t[0]=='read'][0],0x68000)
        self.assertEqual(sum(t[0]=='read' for t in b.trace),28);self.assertTrue(handoff)
    def test_tampered_region_and_wrong_provenance_rejected_before_IO(self):
        for case in ('bytes','address','mock'):
            source=self.out/('invalid_'+case);shutil.copytree(z.RESUME_SOURCE,source)
            state=z.d.load(source/'bridge/result.json')
            for r in state['regions']:r['path']=str(source/'bridge'/Path(r['path']).name)
            if case=='bytes':
                f=Path(state['regions'][0]['path']);data=f.read_bytes();f.write_bytes(bytes([data[0]^1])+data[1:])
            if case=='address':state['regions'][1]['address']+=4096
            z.d.save(source/'bridge/result.json',state)
            if case=='mock':
                pin=z.d.load(source/'pins.json');pin['mock_only']=True;z.d.save(source/'pins.json',pin)
            with self.subTest(case=case),patch('serial.Serial',side_effect=AssertionError('No hardware')):
                with self.assertRaises(RuntimeError):z.load_resume(source,z.inputs()['bridge'][0])
    def test_real_SDK_short16_frame_stops_but_terminal16_digest_succeeds(self):
        from esptool.util import FatalError
        _,_,loader,_=z.d.modules();data=bytes([0x55])*16384;writes=[]
        frames=iter([data[:4096],bytes([0x11])*16])
        fake=SimpleNamespace(IS_STUB=True,FLASH_SECTOR_SIZE=4096,ESP_READ_FLASH=0xD2,
            check_command=lambda *a,**kw:None,read=lambda:next(frames),write=lambda b:writes.append(b))
        with self.assertRaisesRegex(FatalError,'received 0x10'):loader.ESPLoader.read_flash(fake,0x60000,16384)
        self.assertEqual(writes,[struct.pack('<I',4096)])
        frames=iter([data[i:i+4096] for i in range(0,len(data),4096)]+[hashlib.md5(data).digest()])
        writes.clear()
        self.assertEqual(loader.ESPLoader.read_flash(fake,0x60000,16384),data)
        self.assertEqual(len(writes),4)
    def test_wrong_MAC_and_actual_mismatch_do_not_start_STM(self):
        for case in ('wrong_mac','mismatch'):
            p,b,handoff=self.invoke(case,case=case,code=1)
            self.assertFalse(handoff);self.assertFalse(any(t[0]=='app_reset' for t in b.trace))
            self.assertFalse((p/'stm32/write.once').exists())
    def test_file_plan_and_same_session_cannot_retry(self):
        with patch('serial.Serial',side_effect=AssertionError('No physical IO')):
            self.assertEqual(z.main(['--plan']),0)
        p,b,_=self.invoke('consumed',case='read_error',code=1)
        before=list(b.trace)
        with self.assertRaisesRegex(RuntimeError,'Fresh project session'):z.main(['--session',str(p)])
        self.assertEqual(b.trace,before)


if __name__=='__main__':unittest.main(verbosity=2)
