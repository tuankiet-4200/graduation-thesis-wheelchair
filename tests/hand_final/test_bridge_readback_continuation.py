"""Bridge read-only SDK path and STM handoff with fake serial/flash/SWD only."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import continue_bridge_readback as z
spec=importlib.util.spec_from_file_location('readback_stm_mock',R/'tests/hand_final/test_deployment_preparation.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)


class Port:
    baudrate=19200;bytesize=8;parity='N';stopbits=1;xonxoff=False;rtscts=False;dsrdtr=False
    def __init__(self,trace):self.trace=trace
    def get_settings(self):return {'baudrate':19200,'bytesize':8,'parity':'N','stopbits':1}
    def close(self):self.trace.append(('close',))


class Chip:
    IS_STUB=False
    def __init__(self,hw):self.hw=hw;self._port=Port(hw.trace)
    def read_mac(self):
        return bytes.fromhex('000000000001' if self.hw.case=='wrong_mac' else z.d.MAC['bridge'].replace(':',''))
    def run_stub(self):self.hw.trace.append(('stub',));self.IS_STUB=True;return self
    def flash_set_parameters(self,size):self.hw.trace.append(('RAM_parameters',size))
    def read_flash(self,address,size,progress_fn=None):
        assert self.IS_STUB and size<=65536 and address>=0x10000
        index=len([t for t in self.hw.trace if t[0]=='read'])
        self.hw.trace.append(('read',address,size))
        if self.hw.case=='read_error' and index==2:
            raise RuntimeError('Corrupt data, expected0x1000 but received0x10')
        offset=address-0x10000;raw=self.hw.image[offset:offset+size]
        if self.hw.case=='mismatch' and index==1:return raw[:4119]+bytes([raw[4119]^1])+raw[4120:]
        if self.hw.case=='short' and index==1:return raw[:-1]
        return raw
    def hard_reset(self):self.hw.trace.append(('app_reset',))
    def flash_begin(self,*a,**kw):raise AssertionError('Bridge erase/write forbidden')
    def flash_block(self,*a,**kw):raise AssertionError('Bridge write forbidden')
    def erase_flash(self,*a):raise AssertionError('Erase-all forbidden')


class Bridge(z.ReadOnlyBridge):
    def __init__(self,p,case='normal'):
        super().__init__(p);self.case=case;self.trace=[];self.image=(R/z.inputs()['bridge'][0]['path']).read_bytes()
    def preflight(self,role):
        assert role=='bridge';self.trace.append(('preflight',role));return {'resolved':'/dev/MOCK_ONLY','fuser_exit':1}
    def connect(self,role):
        assert role=='bridge';self.trace.append(('manual_connect',19200));return Chip(self)


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out=Path(tempfile.mkdtemp(prefix='mock_runs_',dir=z.PREP))
        z.x.sdk(True)
    def invoke(self,name,case='normal',expected=0):
        p=self.out/name;b=Bridge(p,case);handoff=[]
        def stm_factory(q):
            self.assertEqual(len([t for t in b.trace if t[0]=='read']),13)
            self.assertEqual(sum(t[0]=='app_reset' for t in b.trace),1)
            handoff.append('STM_after_Bridge_full_PASS');return base.Hardware(q)
        with patch('serial.Serial',side_effect=AssertionError('No physical serial')):
            code=z.main(['--session',str(p)],bridge_factory=lambda _:b,stm_factory=stm_factory,
                prompt=lambda _:'READ BRIDGE THEN STM32 VM OFF')
        self.assertEqual(code,expected);(p/'mock_bridge_calls.json').write_text(json.dumps(b.trace));return p,b,handoff
    def test_full_13_fresh_regions_then_STM_no_Bridge_write_or_Hand_IO(self):
        p,b,handoff=self.invoke('complete')
        self.assertEqual(len(handoff),1)
        reads=[t for t in b.trace if t[0]=='read']
        self.assertEqual([t[1] for t in reads],[0x10000+i*65536 for i in range(13)])
        self.assertEqual([t[2] for t in reads],[65536]*12+[30448])
        self.assertEqual(z.d.sha(p/'bridge/application_readback.bin'),z.inputs()['bridge'][0]['sha256'])
        result=z.d.load(p/'bridge/result.json');self.assertFalse(result['write_performed']);self.assertFalse(result['erase_performed'])
        self.assertFalse((p/'bridge/write.once').exists());self.assertFalse((p/'hand/write.once').exists())
        trace=[json.loads(line) for q in p.glob('mock_*.jsonl') for line in q.read_text().splitlines()]
        self.assertEqual([t['role'] for t in trace if t['op']=='USB_preflight'],['stm32'])
        self.assertEqual(sum(t['op']=='CubeProgrammer' for t in trace),3)
        self.assertFalse(any(t['op'] in ('write_flash_once','ROM_connect_once') for t in trace))
        z.f.deployed(p,allow_mock=True)
        self.assertEqual(z.d.load(p/'result.json')['status'],'THREE_APPLICATION_IDENTITIES_PASS')
        with self.assertRaisesRegex(RuntimeError,'Fresh project session'):z.main(['--session',str(p)])
    def test_read_error_and_short_read_stop_without_retry_or_STM(self):
        for case,count in (('read_error',3),('short',2)):
            p,b,handoff=self.invoke(case,case,1)
            self.assertFalse(handoff);self.assertEqual(sum(t[0]=='read' for t in b.trace),count)
            self.assertFalse(any(t[0]=='app_reset' for t in b.trace));self.assertFalse((p/'stm32/write.once').exists())
            self.assertTrue((p/'ABORT.json').exists())
    def test_mismatch_reports_actual_region_no_STM_reset_or_recovery_write(self):
        p,b,handoff=self.invoke('mismatch','mismatch',1)
        report=z.d.load(p/'bridge/mismatch_regions.json')
        self.assertEqual(report['affected_sectors'][0]['sector'],'0x21000')
        self.assertFalse(report['recovery_write_performed']);self.assertFalse(handoff)
        self.assertFalse(any(t[0]=='app_reset' for t in b.trace))
    def test_wrong_MAC_before_stub_read_or_STM(self):
        p,b,handoff=self.invoke('wrong_mac','wrong_mac',1)
        self.assertFalse(any(t[0] in ('stub','read','app_reset') for t in b.trace));self.assertFalse(handoff)
    def test_readonly_adapter_explicitly_rejects_flash(self):
        with self.assertRaisesRegex(RuntimeError,'forbidden'):z.ReadOnlyBridge(self.out).flash(None,[])
    def test_manual_connect_19200_uses_existing_buttons_no_auto_reset(self):
        p=self.out/'manual_adapter';(p/'bridge').mkdir(parents=True);calls=[]
        class FakePort(Port):
            def __init__(self,**kw):super().__init__(calls);self.__dict__.update(kw)
            def open(self):calls.append(('open',self.baudrate))
            def setDTR(self,*a):raise AssertionError('No manual-phase reset')
            def setRTS(self,*a):raise AssertionError('No manual-phase reset')
        class ROM:
            sync_stub_detected=False
            def __init__(self,port,baud):self._port=port;calls.append(('ROM',baud))
            def connect(self,**kw):calls.append(('connect',kw))
        with patch('serial.Serial',FakePort),patch.object(z.d,'modules',return_value=(None,None,None,ROM)):
            chip=z.ReadOnlyBridge(p,prompt=lambda _:'').connect('bridge');chip._port.close()
        self.assertEqual(calls[0],('open',19200))
        self.assertIn(('connect',{'mode':'no_reset','attempts':1}),calls)
    def test_file_plan_and_invalid_input_no_hardware(self):
        with patch('serial.Serial',side_effect=AssertionError('No devices')):
            self.assertEqual(z.main(['--plan']),0)
            with self.assertRaisesRegex(RuntimeError,'No operator authorization'):
                z.main(['--session',str(self.out/'no_auth')],prompt=lambda _:'')
        self.assertFalse((self.out/'no_auth').exists())


if __name__=='__main__':unittest.main(verbosity=2)
