"""Plain bounded RX evidence handling with fake port; no firmware/hardware."""
import contextlib,io,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import listen_m11_hand_once as m
class Tests(unittest.TestCase):
    def test_partial_startup_and_mode_calibration_events_preserved_no_TX(self):
        chunks=[b'\xffpartial',b'\nI hand_mode: CLICK PRESS t=1\nI manual_cal: PREVIEW\n',b'I hand_mode: REQUEST gesture=1\nI hand_mode: RESULT outcome=1 actual=1\ntail']
        class Port:
            closed=False
            def read(self,n):return chunks.pop(0) if chunks else b''
            def close(self):self.closed=True
            def write(self,*a):raise AssertionError('RX only')
        tick=[0.]
        def clock():tick[0]+=.01;return tick[0]
        port=Port()
        with tempfile.TemporaryDirectory(dir=R/'.m11-deps') as directory:
            p=Path(directory)
            with patch('serial.Serial',side_effect=AssertionError('No hardware')),contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(m.capture(p,port,.15,clock,lambda _:None),0)
            self.assertTrue(port.closed);self.assertEqual((p/'partial_tail.bin').read_bytes(),b'tail')
            self.assertIn(b'\xffpartial\n',(p/'hand.bin').read_bytes());self.assertIn('actual=1',(p/'lines.jsonl').read_text())
            self.assertEqual(m.d.load(p/'result.json')['host_UART_TX_bytes'],0)
    def test_error_closes_without_reopening_or_false_functional_pass(self):
        class Port:
            closed=False
            def read(self,n):raise RuntimeError('Mock disconnect')
            def close(self):self.closed=True
        port=Port()
        with tempfile.TemporaryDirectory(dir=R/'.m11-deps') as directory:
            p=Path(directory)
            with contextlib.redirect_stdout(io.StringIO()):self.assertEqual(m.capture(p,port),1)
            self.assertTrue(port.closed);self.assertFalse(m.d.load(p/'result.json')['auto_reopen'])
            self.assertIn('OFFLINE_REVIEW_REQUIRED',m.d.load(p/'result.json')['functional_verdict'])
if __name__=='__main__':unittest.main(verbosity=2)
