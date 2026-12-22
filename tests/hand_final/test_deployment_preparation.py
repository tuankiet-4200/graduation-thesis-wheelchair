"""Exact final deployment entrypoint with fake devices only; no physical IO."""
from pathlib import Path
import importlib.util
import json
import io
import contextlib
import sys
import unittest
from unittest.mock import patch

R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import deploy_m10_hand_final as x
spec=importlib.util.spec_from_file_location('retained_rf5_mock',R/'tests/m10_rf5/deploy_mock.py')
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
O=R/'docs/testing/evidence/M10_HAND_FINAL/deployment_preparation_20261221_01/mock_runs_08'

class Device(old.Device):
    IS_STUB=False
    sync_stub_detected=False
    def run_stub(self):self.IS_STUB=True;return super().run_stub()

class Hardware(old.Hardware):
    mock_only=True
    def __init__(self,p,case='normal'):
        super().__init__(p);self.case=case;self.request=0;self.tick=1000;self.active=False;self.last_snapshot=None
    def connect(self,role):self.note('ROM_connect_once',role=role);return Device(self,role)
    def settings(self,chip):return dict(baudrate=38400,bytesize=8,parity='N',stopbits=1,xonxoff=False,rtscts=False,dsrdtr=False)
    def flash(self,chip,images):
        assert len(images)==1 and images[0]['offset']=='0x10000'
        return super().flash(chip,images)
    def read_image(self,chip,image,dest):
        self.note('supported_full_read',role=chip.role,bytes=image['bytes'])
        Path(dest).write_bytes(chip.read_flash(int(image['offset'],16),image['bytes']))
    def cli(self,args,out,index,timeout):
        layout=x.d.load(R/x.checks()[0]['builds']['powered']['verification_path'])['snapshot'];a=layout['addresses']
        if args[0]=='-w32':self.request=int(args[2],16);text='Snapshot request only\n'
        elif args[0]=='-r32' and int(args[1],16)==a['g_b2_snapshot_request']:
            text=f'0x{a["g_b2_snapshot_request"]:08X} : {self.request:08X}\n'
        elif args[0]=='-r32' and int(args[1],16)==a['g_b2_snapshot']:
            s={name:0 for _,name in layout['fields']};s.update(version=layout['version'],profile=2,initialized=1,output_inhibited=1,feedback_valid=1,stationary_ms=200,ack=self.request,tick=self.tick)
            self.tick+=1000
            if self.active:s.update(starts=1,icr_starts=1)
            self.last_snapshot=s;words=[s[name] for _,name in layout['fields']];address=a['g_b2_snapshot']
            text='\n'.join(f'0x{address+i*4:08X} : '+' '.join(f'{v:08X}' for v in words[i:i+4]) for i in range(0,len(words),4))+'\n'
        else:
            text=super().cli(args,out,index,timeout)
            if args[:2]==['-r32','0x1FFF7A10'] and self.case!='wrong_uid':
                text=text.replace('11223344 55667788 99001122','0053004F 30395119 35353239')
                (out/f'cli_{index:02}.txt').write_text(text)
            return text
        text=f'ST-LINK SN : {x.d.SN}\nDevice ID : 0x413\nNVM size : 512 KBytes\n'+text
        self.note('RAM_snapshot',args=args);(out/f'cli_{index:02}.txt').write_text(text);return text

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):O.mkdir(parents=True,exist_ok=False)
    def invoke(self,name,case='normal',expected=0,action='deploy'):
        p=O/name;hw=Hardware(p,case)
        with patch('serial.Serial',side_effect=AssertionError('Physical serial forbidden in mock')):
            rc=x.main([action,'--session',str(p)],hw_factory=lambda:hw,prompt=lambda _: 'ROLLBACK 3 BOARD VM OFF' if action=='rollback' else 'NAP 3 BOARD VM OFF')
        self.assertEqual(rc,expected);return p,hw
    def trace(self,p):return [json.loads(line) for f in p.glob('mock_*.jsonl') for line in f.read_text().splitlines()]
    def test_plan_device_free(self):
        with patch.object(x.Hardware,'preflight',side_effect=AssertionError('No USB in plan')),patch('serial.Serial',side_effect=AssertionError('No serial in plan')):self.assertEqual(x.main(['plan']),0)
    def test_complete_all_three_and_idle_counter_gate(self):
        p,hw=self.invoke('complete');tr=self.trace(p)
        self.assertEqual(sum(t['op']=='write_flash_once' for t in tr),2)
        self.assertEqual(sum(t['op']=='ROM_connect_once' for t in tr),2)
        self.assertEqual(sum(t['op']=='supported_full_read' for t in tr),2)
        self.assertEqual(sum(t['op']=='final_app_reset' for t in tr),2)
        self.assertTrue(all(t['images'][0]['offset']=='0x10000' and len(t['images'])==1 for t in tr if t['op']=='write_flash_once'))
        self.assertEqual(x.d.load(p/'result.json')['status'],'THREE_APPLICATION_IDENTITIES_PASS')
        x.idle(p,hw);self.assertEqual(hw.last_snapshot['starts'],0)
        x.idle(p,hw) # cumulative same-boot count check, no full readback
        hw.active=True
        with self.assertRaisesRegex(RuntimeError,'Unexpected logical START'):x.idle(p,hw)
        before=self.trace(p)
        with self.assertRaisesRegex(RuntimeError,'Session exists'):x.main(['deploy','--session',str(p)],hw_factory=lambda:hw)
        self.assertEqual(self.trace(p),before)
    def test_RX_partial_startup_and_intentional_closure(self):
        p,_=self.invoke('rx_only')
        class Port:
            m10_connection_setup={'opens':1,'UART_TX_bytes':0}
            def __init__(self):self.chunks=[b'\xffpartial',b' line\nI manual_cal: SUCCESS STORED\nI hand_mode: RESULT outcome=1 known=1 actual=4\n'];self.closed=False
            def read(self,n):
                if self.chunks:return self.chunks.pop(0)
                raise KeyboardInterrupt()
            def get_settings(self):return {'baudrate':115200}
            def write(self,*a):raise AssertionError('RX must never transmit')
            def close(self):self.closed=True
        with self.assertRaisesRegex(RuntimeError,'provenance'):x.main(['listen','--session',str(p)])
        port=Port()
        with patch('builtins.input',return_value=''),patch.object(x.d.Hardware,'preflight',return_value={'resolved':'/dev/MOCK_ONLY'}),patch('m10_rf5_console_init.open_console',return_value=port),contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(x.listen(p,allow_mock=True),130)
        out=next(p.glob('hand_rx_*'));self.assertTrue(port.closed)
        self.assertTrue((out/'hand.bin').read_bytes().startswith(b'\xffpartial'))
        self.assertEqual(x.d.load(out/'result.json')['application_host_TX'],0)
        self.assertEqual(x.d.load(out/'result.json')['status'],'INTENTIONAL_OPERATOR_CLOSURE')
    def test_targeted_rollback_preserves_unaffected_boards(self):
        p=O/'rollback_hand_only';hw=Hardware(p)
        self.assertEqual(x.main(['rollback','--board','hand','--session',str(p)],hw_factory=lambda:hw,prompt=lambda _:'ROLLBACK HAND VM OFF'),0)
        tr=self.trace(p)
        self.assertEqual(sum(t['op']=='write_flash_once' for t in tr),1)
        self.assertFalse(any(t['op']=='CubeProgrammer' for t in tr))
        self.assertEqual(x.d.load(p/'result.json')['roles'],['hand'])
    def test_wrong_MAC_never_stub_write_or_reset(self):
        p,_=self.invoke('wrong_mac','wrong_mac',1);ops=[t['op'] for t in self.trace(p)]
        self.assertNotIn('write_flash_once',ops);self.assertNotIn('RAM_stub',ops);self.assertNotIn('final_app_reset',ops)
        self.assertTrue((p/'ABORT.json').exists())
    def test_failures_no_retry_no_reset_and_stop_before_next_board(self):
        for case in ('write_failure','short_read','corrupt_read'):
            with self.subTest(case=case):
                p,_=self.invoke(case,case,1);tr=self.trace(p)
                self.assertEqual(sum(t['op']=='write_flash_once' for t in tr),1)
                self.assertEqual(sum(t['op']=='ROM_connect_once' for t in tr),1)
                self.assertFalse(any(t['op']=='final_app_reset' for t in tr))
                self.assertFalse((p/'stm32/write.once').exists())
    def test_stm_identity_before_write_and_incomplete_readback(self):
        for case in ('wrong_stlink','wrong_chip','wrong_uid','stm_readback_mismatch'):
            with self.subTest(case=case):
                p,_=self.invoke(case,case,1);cmd=[t for t in self.trace(p) if t['op']=='CubeProgrammer']
                self.assertEqual(len(cmd),3 if case=='stm_readback_mismatch' else 1)
                self.assertTrue((p/'ABORT.json').exists());self.assertFalse((p/'result.json').exists())
    def test_USB_missing_before_marker_and_ROM(self):
        p,_=self.invoke('missing_usb','missing_usb',1)
        self.assertFalse((p/'deployment.once').exists());self.assertFalse(any(t['op']=='ROM_connect_once' for t in self.trace(p)))
    def test_bad_attestation_or_manifest_no_IO(self):
        p=O/'bad_attestation'
        with self.assertRaisesRegex(RuntimeError,'No physical'):x.main(['deploy','--session',str(p)],hw_factory=lambda:(_ for _ in ()).throw(AssertionError('No hardware')),prompt=lambda _: '/confirm 1')
        self.assertFalse(p.exists())
        real=x.d.sha
        with patch.object(x.d,'sha',side_effect=lambda q:'0'*64 if Path(q)==x.MANIFEST else real(q)):
            with self.assertRaisesRegex(RuntimeError,'manifest changed'):x.main(['plan'])
        layout=R/x.checks()[0]['builds']['powered']['verification_path']
        with patch.object(x.d,'sha',side_effect=lambda q:'0'*64 if Path(q)==layout else real(q)):
            with self.assertRaisesRegex(RuntimeError,'layout metadata changed'):x.main(['plan'])
    def test_explicit_rollback_only_old_apps(self):
        p,_=self.invoke('rollback',action='rollback')
        self.assertTrue(x.d.load(p/'result.json')['rollback'])
        for role,items in x.checks(True)[1].items():self.assertEqual(x.d.sha(Path(x.d.load(p/role/'result.json')['readbacks'][items[0]['offset']]['path'])),items[0]['sha256'])

if __name__=='__main__':unittest.main(verbosity=2)
