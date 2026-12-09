"""Offline decoder/tool gate tests. Probe access is forbidden in these tests."""
from pathlib import Path
import sys,struct,unittest
from unittest.mock import patch
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import m74_motion as m
class Helper(unittest.TestCase):
    def test_decode(self):
        s=m.decode(Path('build/status.bin').read_bytes());self.assertEqual(s['version'],0x70401)
        self.assertEqual(s['snapshot_id'],77);self.assertEqual(s['record']['monitor']['injection'],1)
        t=m.decode_trace(Path('build/trace.bin').read_bytes());self.assertEqual(t['header']['record_bytes'],336)
        self.assertTrue(t['header']['complete']);self.assertTrue(any(r['turn_crossed'] for r in t['records']))
    def test_bad_version_and_size(self):
        raw=bytearray(Path('build/status.bin').read_bytes());struct.pack_into('<I',raw,0,0x70301)
        with self.assertRaises(RuntimeError):m.decode(bytes(raw))
        with self.assertRaises(RuntimeError):m.decode(bytes(raw[:464]))
    def test_no_probe_without_gates(self):
        for args in (['capture','--sn','fake'],['capture','--profile','powered','--sn','fake'],
                     ['inject','--profile','powered','--sn','fake','--scenario','1']):
            with patch.object(sys,'argv',['tool',*args]),patch.object(m,'inspect',return_value={}),patch.object(m,'Probe',side_effect=AssertionError('Unexpected device access')):
                with self.assertRaises(RuntimeError):m.main()
    def test_decode_old_and_new_separate(self):
        import m73_motion
        raw=Path('build/status.bin').read_bytes()
        with self.assertRaises(RuntimeError):m73_motion.decode(raw)
    def test_injection_requires_idle(self):
        class P:
            symbols={"g_m74_input":0}
            def capture(self,label):return {'record':{'permit_flags':1}}
        with self.assertRaises(RuntimeError):m.special(P(),'inject',1)
if __name__=='__main__':unittest.main()
