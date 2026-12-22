"""Actual SDK ClassicReset over fake serial, plus exact mocked continuation."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import recover_hand_final as x
PREP=R/'docs/testing/evidence/M10_HAND_FINAL/bridge_connect_preparation_20261221_02'
spec=importlib.util.spec_from_file_location('bridge_boot_flow_mock',R/'tests/hand_final/test_deployment_preparation.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out=Path(tempfile.mkdtemp(prefix='mock_runs_',dir=PREP))
        x.sdk(False)  # File/API only; SDK10s before first import.
    def adapter(self,name,method='classic',case='normal'):
        p=self.out/name;(p/'bridge').mkdir(parents=True);calls=[]
        class Port:
            def __init__(self,**kw):
                self.__dict__.update(kw);self.bytesize=8;self.parity='N';self.stopbits=1
                self.xonxoff=self.dsrdtr=self.rtscts=False;self.dtr=False;self.rts=False
                calls.append(('serial',kw))
            def open(self):calls.append(('open',self.port,self.baudrate))
            def close(self):calls.append(('close',))
            def setDTR(self,value):self.dtr=value;calls.append(('DTR',value))
            def setRTS(self,value):self.rts=value;calls.append(('RTS',value))
            def get_settings(self):return {'baudrate':self.baudrate,'bytesize':8,'parity':'N','stopbits':1}
        class ROM:
            sync_stub_detected=case=='stale_stub'
            def __init__(self,port,baud):self._port=port;calls.append(('ROM',baud))
            def connect(self,**kw):
                calls.append(('connect',kw))
                if case=='no_data':raise RuntimeError('No serial data received')
        def prompt(text):
            self.assertTrue(any(t[0]=='open' for t in calls));calls.append(('operator_BOOT_EN',))
            return 'NO' if case=='decline' else ''
        hw=x.BridgeBootHardware(p,method,prompt)
        with patch('serial.Serial',Port),patch.object(x.d,'modules',return_value=(None,None,None,ROM)),patch('esptool.reset.time.sleep'):
            if case!='normal':
                with self.assertRaises(RuntimeError):hw.connect('bridge')
            else:chip=hw.connect('bridge');chip._port.close()
        (p/'mock_calls.json').write_text(json.dumps(calls));return p,calls
    def test_classic_once_then_no_reset_sync_at38400(self):
        p,calls=self.adapter('classic')
        self.assertEqual([t[1] for t in calls if t[0]=='RTS'],[True,False])
        self.assertEqual([t[1] for t in calls if t[0]=='connect'],[{'mode':'no_reset','attempts':1}])
        self.assertEqual(x.d.load(p/'bridge/connection.json')['reset_sequences'],1)
        self.assertEqual([t[2] for t in calls if t[0]=='open'],[38400])
    def test_manual_after_open_no_control_line_reset(self):
        p,calls=self.adapter('manual','manual')
        self.assertFalse(any(t[0] in ('DTR','RTS') for t in calls))
        self.assertEqual(sum(t[0]=='operator_BOOT_EN' for t in calls),1)
        self.assertEqual(x.d.load(p/'bridge/connection.json')['reset_sequences'],0)
        self.assertEqual([t[1] for t in calls if t[0]=='connect'],[{'mode':'no_reset','attempts':1}])
    def test_sync_failure_stale_stub_and_decline_stop_no_fallback(self):
        for case in ('no_data','stale_stub','decline'):
            p,calls=self.adapter(case,'manual' if case=='decline' else 'classic',case)
            self.assertEqual(sum(t[0]=='connect' for t in calls),0 if case=='decline' else 1)
            self.assertEqual(sum(t[0]=='close' for t in calls),1)
            self.assertIn('error',x.d.load(p/'bridge/connection.json'))
    def test_adapter_cannot_touch_Hand(self):
        with patch('serial.Serial',side_effect=AssertionError('No device')):
            with self.assertRaisesRegex(RuntimeError,'Bridge-only'):x.BridgeBootHardware(self.out).connect('hand')
    def test_exact_assembled_continuation_and_connect_failure_no_program(self):
        for case in ('normal','no_data'):
            p=self.out/('assembled_'+case)
            class HW(base.Hardware):
                def connect(self,role):
                    if case=='no_data':
                        self.note('ROM_connect_once',role=role);raise RuntimeError('No serial data received')
                    return super().connect(role)
            hw=HW(p)
            with patch('serial.Serial',side_effect=AssertionError('No real devices')):
                code=x.main(['continue','--session',str(p)],hw_factory=lambda _:hw,
                    prompt=lambda _:'CONTINUE BRIDGE STM32 VM OFF')
            self.assertEqual(code,0 if case=='normal' else 1)
            trace=[json.loads(line) for q in p.glob('mock_*.jsonl') for line in q.read_text().splitlines()]
            self.assertEqual([t['role'] for t in trace if t['op']=='USB_preflight'],['bridge','stm32'])
            self.assertEqual([t['role'] for t in trace if t['op']=='ROM_connect_once'],['bridge'])
            self.assertFalse((p/'hand/write.once').exists())
            if case=='no_data':
                self.assertFalse(any(t['op'] in ('write_flash_once','RAM_stub','CubeProgrammer') for t in trace))
                self.assertFalse(x.d.load(p/'bridge/result.json')['write_may_have_occurred'])
                self.assertTrue((p/'ABORT.json').exists())
            else:self.assertEqual(x.d.load(p/'result.json')['status'],'THREE_APPLICATION_IDENTITIES_PASS')


if __name__=='__main__':unittest.main(verbosity=2)
