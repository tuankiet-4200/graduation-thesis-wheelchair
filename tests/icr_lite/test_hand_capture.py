"""Pure decoder/state hints only; no programmer, serial or hardware call."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
import hand_v2_capture as capture


class CaptureTests(unittest.TestCase):
    def test_exact_frozen_ack(self):
        layout = {'address': 0x20001000, 'words': 3, 'version': 0xB2D20001,
                  'fields': [['uint32_t', x] for x in ('version', 'tick', 'ack')]}
        text = '0x20001000 : B2D20001 00000064 00000007\n'
        self.assertEqual(capture.unpack(text, layout, 7)['tick'], 100)
        with self.assertRaises(RuntimeError):
            capture.unpack(text, layout, 8)
        with self.assertRaises(ValueError):
            capture.unpack('0x20001000 : B2D20001\n', layout, 7)

    def test_state_hints_do_not_infer_readiness_from_arrival(self):
        s = dict(icr_fault=0, faults=0, first_valid=0, drive_permit=0, authorized=0,
                 tick=100, session_lo=4, session_hi=0, comm_hold=0)
        d = dict(selected=1, received_at=90, packet_session_lo=4, packet_session_hi=0,
                 control=0, neutral=0, released=1, flags=1, command=0)
        self.assertTrue(capture.cue(s, d).startswith('READY'))
        d['control'] = 1
        self.assertTrue(capture.cue(s, d).startswith('CAN NEUTRAL'))
        d['neutral'] = 1
        self.assertTrue(capture.cue(s, d).startswith('NEUTRAL DA NHAN'))
        d['packet_session_lo'] = 3
        self.assertTrue(capture.cue(s, d).startswith('NGUON CHUA FRESH'))
        d['packet_session_lo'] = 4
        s['tick'] = 220
        self.assertTrue(capture.cue(s, d).startswith('NGUON CHUA FRESH'))
        s['first_valid'] = 1
        self.assertTrue(capture.cue(s, d).startswith('FAULT'))


if __name__ == '__main__':
    unittest.main()
