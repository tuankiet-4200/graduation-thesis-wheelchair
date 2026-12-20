"""Exact combined workflow: file checks real, all devices/processes fake."""
import contextlib
import io
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

R=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(R/'tools'),str(R/'tools/voice'),str(R/'tests/m10_rf5'),str(Path(__file__).parent)]
import run_voice_operational_once as op
from test_active_first_stop import Fake as ActiveFake,Port,RAM
from test_diag_bridge_recovery import Fake as FlashFake


class VoiceFake(ActiveFake):
    verified_firmware=op.Hardware.verified_firmware
    def __init__(self,p,case):
        super().__init__(p,case)
        if case=='uncertain':
            from test_feedback_once import Fake
            self.events=Fake(p,'uncertain').events
    def current_network(self):
        if self.case=='permission':raise PermissionError('MOCK capture permission denied')
        return super().current_network()
    def released_proof(self,name):
        sample,proof,matched=super().released_proof(name)
        return sample,proof,matched and self.case!='stale_proof'


class Tests(unittest.TestCase):
    def trial(self,flash_case='ok',voice_case='normal'):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);p=Path(tmp.name)
        for name in ('deployment','pc','network','setup','console','stm'):(p/name).mkdir()
        shutil.copyfile(op.SESSION/'pins.json',p/'pins.json')
        # Real ABORT/pins remain immutable; only this disposable test copy
        # admits the corrected host adapter under test.
        pins=op.base.json.loads((p/'pins.json').read_text())
        pins['files']={n:op.base.sha(R/n) for n in pins['files']}
        op.base.save(p/'pins.json',pins)
        flash=FlashFake(flash_case);voice=VoiceFake(p,voice_case);port=Port(voice)
        def opener(role):
            self.assertEqual(role,'bridge')
            self.assertTrue((p/'deployment/exit.json').exists())
            op.identity(p,op.inputs());voice.io.append('serial_open');return port
        with contextlib.redirect_stdout(io.StringIO()),patch.object(op.base.Hardware,'ask',return_value=None),patch.object(op.active,'open_console',side_effect=opener),patch.object(op.active,'serial_settings',return_value={'MOCK_ONLY':True}),patch.object(op.active.ram,'Hardware',return_value=RAM(voice)),patch.object(op.active.ram.deploy.dep.Hardware,'preflight',return_value={'MOCK_ONLY':True}),patch.object(op.base.Hardware,'close_handles',return_value=None),patch.object(op.active.time,'sleep',return_value=None),patch('subprocess.Popen',side_effect=AssertionError('Real processes forbidden')),patch('subprocess.run',side_effect=AssertionError('Real commands forbidden')),patch('socket.socket',side_effect=AssertionError('Real sockets forbidden')):
            code=op.execute(p,flash,voice)
        return code,p,flash,voice,port
    def test_exact_success_then_block_repeat_before_IO(self):
        code,p,flash,voice,port=self.trial();self.assertEqual(code,0)
        self.assertEqual(flash.ops.count('write:bridge'),1);self.assertEqual(flash.ops.count('read:bridge'),1)
        self.assertFalse(any('stm32' in x for x in flash.ops))
        self.assertEqual(port.tx,[b'\ntrace arm\n',b'\nmode voice\n'])
        self.assertLess(voice.io.index('capture'),voice.io.index('STOP'));self.assertLess(voice.io.index('STOP'),voice.io.index('voice'))
        r=op.base.json.loads((p/'result.json').read_text());self.assertEqual(r['observed_START_ACKs'],1)
        self.assertTrue(r['confirmed_STOP_after_START']);self.assertTrue((p/'console/first_incident.json').exists())
        before=(list(flash.ops),list(voice.io))
        with self.assertRaisesRegex(RuntimeError,'consumed'):op.execute(p,flash,voice)
        self.assertEqual(before,(flash.ops,voice.io))
    def test_flash_failures_never_console_capture_or_mic(self):
        for case in ('MAC','write','read','reset','interrupt'):
            with self.subTest(case=case):
                code,p,flash,voice,port=self.trial(case);self.assertNotEqual(code,0)
                self.assertEqual(port.tx,[]);self.assertFalse(voice.io)
                self.assertTrue((p/'ABORT.json').exists());self.assertIn('close',flash.ops)
                self.assertLessEqual(flash.ops.count('write:bridge'),1)
                if case=='MAC':self.assertNotIn('stub',flash.ops)
                if case in ('write','read','interrupt'):self.assertNotIn('reset:bridge',flash.ops)
    def test_postdeployment_abort_preserves_identity_and_no_second_movement(self):
        for case in ('permission','stale_proof','arm_rejected','wrong_mode','early_event','not_ready','capture_missing_reply','rf_expiry','hand_STOP','UART_line','uncertain','missing_trace'):
            with self.subTest(case=case):
                code,p,flash,voice,port=self.trial(voice_case=case);self.assertEqual(code,2)
                self.assertTrue((p/'ABORT.json').exists());op.identity(p,op.inputs())
                self.assertEqual(flash.ops.count('write:bridge'),1);self.assertLessEqual(voice.io.count('voice'),1)
                if case in ('permission','stale_proof','arm_rejected','wrong_mode','early_event','not_ready','capture_missing_reply'):self.assertNotIn('voice',voice.io)
    def test_no_reuse_of_vm_attestation_without_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            h=op.Hardware(Path(tmp))
            with self.assertRaisesRegex(RuntimeError,'attestation missing'):h.ask('initial')


if __name__=='__main__':unittest.main(verbosity=2)
