"""Synthetic frames only; never opens a hardware connection."""
import importlib.util
from pathlib import Path
import struct
import sys
import unittest
from unittest.mock import patch
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'tools'))
import m71b_speed as tool
class DecodeTests(unittest.TestCase):
    def frame(self):
        data=bytearray(240)
        struct.pack_into('<16I',data,0,tool.VERSION,1,0,1,2,7,110,1,0,0,0,10,100,1400,1400,0)
        for i in range(2):
            struct.pack_into('<Iiq6I',data,64+40*i,140,14,-140 if i==0 else 140,11,110,10,1,0,0)
            struct.pack_into('<qff8I',data,144+48*i,140,60,0.13508848,110,100,11,1,1,2,0,0)
        return data
    def test_valid(self):
        r=tool.decode(self.frame(),7)
        self.assertEqual(r['right_a']['raw_electrical']['position'],-140)
        self.assertEqual(r['left_b']['speed_normalized']['delta_counts'],140)
        self.assertAlmostEqual(r['right_a']['speed_normalized']['rpm'],60)
    def test_invalid_json(self):
        data=self.frame();struct.pack_into('<qff8I',data,144,0,float('nan'),float('nan'),110,0,11,0,0,7,101,0)
        r=tool.decode(data,7);self.assertIsNone(r['right_a']['speed_normalized']['rpm'])
    def test_publication_guards(self):
        for offset,value in ((0,0),(4,2),(8,1),(16,0),(16,3),(20,8)):
            with self.subTest(offset=offset,value=value):
                data=self.frame();struct.pack_into('<I',data,offset,value)
                with self.assertRaises(ValueError):tool.decode(data,7)
    def test_length_id(self):
        for size in (0,239,241):
            with self.assertRaises(ValueError):tool.decode(bytes(size),7)
        for i in (0,-1,0x100000000):
            with self.assertRaises(ValueError):tool.decode(self.frame(),i)
    def test_nonfinite(self):
        for value in (float('nan'),float('inf'),float('-inf')):
            data=self.frame();struct.pack_into('<f',data,152,value)
            with self.assertRaises(ValueError):tool.decode(data,7)
    def test_inconsistent_speed(self):
        for offset,value in ((172,2),(176,0),(180,1),(180,99),(164,0)):
            data=self.frame();struct.pack_into('<I',data,offset,value)
            with self.assertRaises(ValueError):tool.decode(data,7)
    def test_nm(self):
        text='\n'.join(f'{0x20000100+i*0x100:08x} {size:08x} B {name}' for i,(name,size) in enumerate(tool.SYMBOLS.items()))
        with patch.object(tool.subprocess,'check_output',return_value=text):
            self.assertEqual(len(tool.inspect('synthetic.elf','nm')),3)
    def test_nm_reject(self):
        for text in ('', '08000000 000000f0 B g_m71b_status','20000100 00000001 B g_m71b_snapshot'):
            with patch.object(tool.subprocess,'check_output',return_value=text):
                with self.assertRaises(ValueError):tool.inspect('synthetic.elf','nm')
if __name__=='__main__':unittest.main()
