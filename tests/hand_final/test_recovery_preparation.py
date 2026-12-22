"""Focused offline recovery/continuation checks; all device IO is fake."""
from pathlib import Path
import contextlib
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import recover_hand_final as x
spec=importlib.util.spec_from_file_location('final_deployment_mock',R/'tests/hand_final/test_deployment_preparation.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)


class RecoveryMock(base.Hardware):
    baud=19200
    deployment_budget_s=1200
    def settings(self,chip):
        return dict(baudrate=19200,bytesize=8,parity='N',stopbits=1,xonxoff=False,rtscts=False,dsrdtr=False)


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out=Path(tempfile.mkdtemp(prefix='mock_runs_',dir=x.PREP))

    def invoke(self,name,case='normal',action='recover-hand',source=None,code=0):
        p=self.out/name;factory=RecoveryMock if action=='recover-hand' else base.Hardware
        argv=[action,'--session',str(p)]
        if source:argv+=['--hand-session',str(source)]
        phrase='RECOVER HAND VM OFF' if action=='recover-hand' else 'CONTINUE BRIDGE STM32 VM OFF'
        with patch.object(x,'sdk'),patch('serial.Serial',side_effect=AssertionError('Physical IO forbidden')):
            result=x.main(argv,hw_factory=lambda q:factory(q,case),prompt=lambda _:phrase)
        self.assertEqual(result,code);return p

    def trace(self,p):
        return [json.loads(line) for q in p.glob('mock_*.jsonl') for line in q.read_text().splitlines()]

    def test_installed_API_both_configs_no_devices(self):
        # Fresh processes ensure esptool reads each reviewed config on first import.
        for action in ('plan','plan-continue'):
            p=subprocess.run([x.d.PYTHON,'-B',str(R/'tools/recover_hand_final.py'),action],cwd=R,capture_output=True,text=True)
            (self.out/(action+'.log')).write_text(p.stdout+p.stderr)
            self.assertEqual(p.returncode,0,p.stdout+p.stderr)

    def test_recover_then_continue_without_hand_IO(self):
        source=self.invoke('hand_pass');trace=self.trace(source)
        self.assertEqual(sum(t['op']=='write_flash_once' for t in trace),1)
        self.assertFalse(any(t['op']=='CubeProgrammer' for t in trace))
        receipt=x.d.load(source/'hand/result.json')
        for key in ('settings_ROM','settings_stub','settings_after_write','settings_after_readback'):
            self.assertEqual(receipt[key]['baudrate'],19200)
        p=self.invoke('continue_pass',action='continue',source=source)
        trace=self.trace(p)
        self.assertEqual([t['role'] for t in trace if t['op']=='ROM_connect_once'],['bridge'])
        self.assertEqual([t['role'] for t in trace if t['op']=='USB_preflight'],['bridge','stm32'])
        self.assertEqual(sum(t['op']=='write_flash_once' for t in trace),1)
        self.assertEqual(sum(t['op']=='CubeProgrammer' for t in trace),3)
        self.assertFalse((p/'hand/write.once').exists())
        self.assertEqual(x.d.load(p/'result.json')['status'],'THREE_APPLICATION_IDENTITIES_PASS')
        self.assertFalse(x.d.load(p/'retained_hand_identity.json')['new_hand_IO'])
        # The existing idle/RX workflow accepts this assembled identity only in mock mode.
        x.f.deployed(p,allow_mock=True)
        with self.assertRaisesRegex(RuntimeError,'provenance'):x.f.deployed(p)

    def test_failures_stop_once_no_following_board_or_reset(self):
        for case in ('wrong_mac','write_failure','short_read','corrupt_read'):
            with self.subTest(case=case):
                p=self.invoke(case,case,code=1);trace=self.trace(p)
                self.assertEqual(sum(t['op']=='ROM_connect_once' for t in trace),1)
                self.assertEqual(sum(t['op']=='write_flash_once' for t in trace),0 if case=='wrong_mac' else 1)
                self.assertFalse(any(t['op'] in ('final_app_reset','CubeProgrammer') for t in trace))
                self.assertTrue((p/'ABORT.json').exists())
                with patch.object(x,'sdk'),patch('serial.Serial',side_effect=AssertionError('No hardware')):
                    with self.assertRaisesRegex(RuntimeError,'Fresh project session'):
                        x.main(['recover-hand','--session',str(p)],hw_factory=RecoveryMock)

    def test_continuation_requires_uncorrupted_full_readback_before_IO(self):
        source=self.invoke('corrupt_retained');path=source/'hand/application_readback.bin'
        path.write_bytes(b'not the verified application')
        with patch.object(x,'sdk'),patch('serial.Serial',side_effect=AssertionError('No hardware')):
            with self.assertRaisesRegex(RuntimeError,'Retained full Hand identity'):
                x.main(['continue','--session',str(self.out/'blocked_continue'),'--hand-session',str(source)],hw_factory=base.Hardware)
        self.assertFalse((self.out/'blocked_continue').exists())

    def test_authorization_and_wrong_settings_do_not_allow_write(self):
        with patch.object(x,'sdk'),patch('serial.Serial',side_effect=AssertionError('No hardware')):
            with self.assertRaisesRegex(RuntimeError,'No deployment authorization'):
                x.main(['recover-hand','--session',str(self.out/'no_consent')],hw_factory=RecoveryMock,prompt=lambda _:'')
        self.assertFalse((self.out/'no_consent').exists())
        from types import SimpleNamespace
        port=SimpleNamespace(baudrate=38400,bytesize=8,parity='N',stopbits=1,xonxoff=False,rtscts=False,dsrdtr=False)
        with self.assertRaisesRegex(RuntimeError,'19200'):x.Hardware().settings(SimpleNamespace(_port=port))

    def test_real_connection_adapter_keeps_19200_fresh_ROM_once(self):
        # Exercise the actual new serial/ROM constructor without USB access.
        from types import SimpleNamespace
        calls=[]
        class Port:
            def __init__(self,**kw):
                calls.append(('serial',kw));self.__dict__.update(kw)
                self.bytesize=8;self.parity='N';self.stopbits=1
                self.xonxoff=False;self.rtscts=False;self.dsrdtr=False
            def open(self):calls.append(('open',self.port,self.baudrate))
            def close(self):calls.append(('close',))
            def get_settings(self):return {'baudrate':self.baudrate}
        class ROM:
            sync_stub_detected=False
            def __init__(self,port,baud):
                self._port=port;calls.append(('ROM',baud))
            def connect(self,**kw):calls.append(('connect',kw))
        with patch('serial.Serial',Port),patch.object(x.d,'modules',return_value=(None,None,SimpleNamespace(),ROM)):
            chip=x.Hardware().connect('hand')
            self.assertEqual(x.Hardware().settings(chip)['baudrate'],19200)
            chip._port.close()
        self.assertEqual(calls[1],('open',x.d.PORT['hand'],19200))
        self.assertEqual(calls[2],('ROM',19200))
        self.assertEqual(calls[3],('connect',{'mode':'default_reset','attempts':1}))

    def test_bridge_continuation_failure_cannot_reflash_hand_or_start_stm(self):
        source=self.invoke('before_bridge_failure')
        p=self.invoke('bridge_failure','write_failure',action='continue',source=source,code=1)
        self.assertEqual([t['role'] for t in self.trace(p) if t['op']=='ROM_connect_once'],['bridge'])
        self.assertFalse((p/'stm32/write.once').exists())
        self.assertFalse((p/'hand/write.once').exists())
        self.assertTrue((p/'ABORT.json').exists())


if __name__=='__main__':unittest.main(verbosity=2)
