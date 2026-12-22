"""Retained deployment admission and exact idle/listen commands; no device IO."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

R=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(R/'tools'))
import deploy_m10_hand_final as f
import hand_final_acceptance as a
spec=importlib.util.spec_from_file_location('final_fixture',R/'tests/hand_final/test_deployment_preparation.py')
fixture=importlib.util.module_from_spec(spec);spec.loader.exec_module(fixture)


class Hardware(fixture.Hardware):
    changes={}
    def cli(self,args,out,index,timeout):
        text=super().cli(args,out,index,timeout)
        layout=f.d.load(R/f.checks()[0]['builds']['powered']['verification_path'])['snapshot']
        address=layout['addresses']['g_b2_snapshot']
        if args[:2]==['-r32',hex(address)] and self.changes:
            self.last_snapshot.update(self.changes)
            words=[self.last_snapshot[name] for _,name in layout['fields']]
            text=f'ST-LINK SN : {f.d.SN}\nDevice ID : 0x413\nNVM size : 512 KBytes\n'
            text+='\n'.join(f'0x{address+i*4:08X} : '+' '.join(f'{v:08X}' for v in words[i:i+4])
                            for i in range(0,len(words),4))+'\n'
            (out/f'cli_{index:02}.txt').write_text(text)
        return text


class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.p=Path(self.temp.name)/'hand_final_vmoff_mock'
        self.addCleanup(patch.stopall)
        patch.object(a,'SESSION',self.p).start()
        patch('serial.Serial',side_effect=AssertionError('Physical serial forbidden')).start()
        patch('subprocess.run',side_effect=AssertionError('Physical subprocess forbidden')).start()

    def make(self):
        a.prepare_session(self.p,f.__file__,mock_only=True)
        return Hardware(self.p)

    def test_real_acceptance_file_only_and_accurate_methods(self):
        a.validate()
        record=f.d.load(a.RECORD)
        self.assertEqual(record['boards']['bridge']['device_MD5'],'7aa443c4158b568cdeb03ef360ccc419')
        self.assertEqual(record['boards']['bridge']['partial_exact_readback_bytes'],393216)
        self.assertFalse(record['boards']['bridge']['full_byte_readback_PASS'])
        self.assertFalse(record['boards']['bridge']['SHA256_readback_PASS'])
        for role in ('hand','stm32'):
            self.assertTrue(record['boards'][role]['full_byte_readback_PASS'])
            self.assertTrue(record['boards'][role]['SHA256_readback_PASS'])
        self.assertTrue((R/record['boards']['bridge']['source']/'ABORT.json').exists())

    def test_record_or_retained_evidence_change_blocks_before_IO(self):
        original=f.d.sha
        record=f.d.load(a.RECORD)
        evidence=R/record['boards']['stm32']['source']/'stm32/result.json'
        for target in (a.RECORD,evidence):
            with patch.object(f.d,'sha',side_effect=lambda q: '0'*64 if Path(q)==target else original(q)):
                with self.assertRaises(RuntimeError):
                    f.main(['idle'],hw_factory=lambda: self.fail('No IO before validation'),prompt=lambda _: '')
            self.assertFalse(self.p.exists())

    def test_exact_idle_default_and_cumulative_zero_start(self):
        hw=Hardware(self.p)
        self.assertEqual(f.main(['idle'],hw_factory=lambda:hw,prompt=lambda _:''),0)
        f.idle(self.p,hw)
        self.assertEqual(hw.last_snapshot['starts'],0)
        self.assertTrue((self.p/'zero_start_baseline.json').exists())
        with self.assertRaisesRegex(RuntimeError,'Mock/missing provenance'):f.deployed(self.p)
        self.assertTrue(all(t['op'] in ('USB_preflight','RAM_snapshot')
                            for q in self.p.glob('mock_*.jsonl') for t in map(json.loads,q.read_text().splitlines())))

    def test_output_fault_stationary_and_START_guards_preserved(self):
        hw=self.make()
        for changes in ({'stby':1},{'authorized':1},{'output_inhibited':0},{'icr_fault':1},
                        {'icr_state':2},{'feedback_valid':0},{'stationary_ms':199},
                        {'speed_left_millirpm':1},{'starts':1,'icr_starts':1}):
            hw.changes=changes
            with self.subTest(changes=changes),self.assertRaises(RuntimeError):f.idle(self.p,hw)
        self.assertFalse((self.p/'zero_start_baseline.json').exists())

    def test_idle_failure_latches_new_session_only_and_no_retry(self):
        hw=Hardware(self.p);hw.changes={'starts':1,'icr_starts':1}
        with self.assertRaisesRegex(RuntimeError,'Unexpected logical START'):
            f.main(['idle'],hw_factory=lambda:hw,prompt=lambda _: '')
        self.assertTrue((self.p/'ABORT.json').exists())
        with self.assertRaisesRegex(RuntimeError,'session ABORT'):
            f.main(['idle'],hw_factory=lambda:self.fail('No retry IO'),prompt=lambda _: '')

    def test_RX_existing_connection_raw_preserved_no_TX_or_reset_and_closes(self):
        hw=self.make();f.idle(self.p,hw)
        class Port:
            m10_connection_setup={'opens':1,'UART_TX_bytes':0,'DTR_requested':False,'RTS_requested':False}
            closed=False
            def __init__(self):self.chunks=[b'\xffpartial',b'\nmanual_cal: SUCCESS STORED\nhand_mode: RESULT outcome=1 known=1 actual=4\n']
            def read(self,n):
                if self.chunks:return self.chunks.pop(0)
                raise KeyboardInterrupt()
            def get_settings(self):return {'baudrate':115200}
            def close(self):self.closed=True
            def write(self,*args):raise AssertionError('No TX')
        port=Port()
        with patch('builtins.input',return_value=''),patch.object(f.d.Hardware,'preflight',return_value={'resolved':'MOCK'}),patch('m10_rf5_console_init.open_console',return_value=port),contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(f.main(['listen'],hw_factory=lambda:hw),130)
        out=next(self.p.glob('hand_rx_*'))
        self.assertTrue(port.closed)
        self.assertTrue((out/'hand.bin').read_bytes().startswith(b'\xffpartial'))
        self.assertEqual(f.d.load(out/'result.json')['application_host_TX'],0)
        self.assertEqual(f.d.load(out/'result.json')['status'],'INTENTIONAL_OPERATOR_CLOSURE')

    def test_wrong_order_unauthorized_input_and_old_session_not_rewritten(self):
        with self.assertRaisesRegex(RuntimeError,'before listen'):f.main(['listen'])
        with self.assertRaisesRegex(RuntimeError,'No snapshot authorization'):
            f.main(['idle'],prompt=lambda _: '/confirm 1')
        self.assertFalse(self.p.exists())
        old=f.SESSION;before=f.d.sha(old/'ABORT.json')
        with self.assertRaisesRegex(RuntimeError,'separate hand_final_vmoff_'):
            f.main(['idle','--session',str(old)],prompt=lambda _: '')
        self.assertEqual(before,f.d.sha(old/'ABORT.json'))


if __name__=='__main__':unittest.main(verbosity=2)
