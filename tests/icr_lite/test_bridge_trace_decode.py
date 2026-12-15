"""File/decoder tests only; never imports serial or opens hardware."""
from pathlib import Path
import importlib.util
import re
import struct
import unittest
from unittest.mock import patch
import contextlib
import io
import json
import sys
import tempfile
import types

R=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('first_trace',R/'tools/bridge_first_incident.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
header=(R/'firmware/esp32_bridge/main/bridge_trace.h').read_text()
fields=re.findall(r'X\((\w+)\)',header.split('#define BT_FIELDS(X)',1)[1].split('#define BT_DECLARE',1)[0])
schema={'version':0x42540101,'fields':fields}
values=list(range(len(fields)));values[0]=schema['version']
raw=struct.pack('<'+'I'*len(values),*values)
h=2166136261
for b in raw:h=((h^b)*16777619)&0xffffffff
begin=f'BT_BEGIN version=42540101 words={len(fields)} hash={h:08x}'
data=[f'BT_DATA {i}'+''.join(f' {v:08x}' for v in values[i:i+8]) for i in range(0,len(values),8)]
end=f'BT_END hash={h:08x}'
class Decode(unittest.TestCase):
    def test_complete(self):
        c=module.Collector(schema)
        for line in [begin,*data,end]:c.line('\x1b[32mI (100) bridge_trace: '+line+'\x1b[0m')
        self.assertTrue(c.done);self.assertEqual(c.record,dict(zip(fields,values)))
    def test_reordered_chunks(self):
        c=module.Collector(schema)
        for line in [begin,*reversed(data),end]:c.line(line)
        self.assertTrue(c.done)
    def test_duplicate(self):
        c=module.Collector(schema);c.line(begin);c.line(data[0])
        with self.assertRaises(AssertionError):c.line(data[0])
    def test_missing(self):
        c=module.Collector(schema)
        for line in [begin,*data[:-1]]:c.line(line)
        with self.assertRaises(AssertionError):c.line(end)
    def test_corrupt(self):
        c=module.Collector(schema)
        for line in [begin,data[0].replace('42540101','42540100'),*data[1:]]:c.line(line)
        with self.assertRaises(AssertionError):c.line(end)
    def test_wrong_schema(self):
        c=module.Collector({**schema,'version':1})
        with self.assertRaises(AssertionError):c.line(begin)
    def test_no_begin(self):
        with self.assertRaises(AssertionError):module.Collector(schema).line(data[0])

class Startup(unittest.TestCase):
    def test_stack_panic_without_newline(self):
        c=module.StartupMonitor()
        c.feed(b'***ERROR*** A stack over')
        c.feed(b'flow in task bridge_tr')
        self.assertIsNone(c.reason)
        with self.assertRaisesRegex(RuntimeError,'FreeRTOS stack overflow task=bridge_trace'):
            c.feed(b'ace has been detected.')
    def test_two_real_resets(self):
        c=module.StartupMonitor();c.feed(b'rst:0xc (SW_CPU_RESET),boot:0x13\n')
        c.feed(b'normal application lines\n')
        with self.assertRaisesRegex(RuntimeError,'reset loop'):
            c.feed(b'rst:0xc (SW_CPU_RESET),boot:0x13\n')
    def test_malformed_fragments_not_reset_count(self):
        c=module.StartupMonitor();c.feed(b'rst:ets Jul 29 2019\n41\n'*100)
        self.assertIsNone(c.reason)
    def test_other_panics(self):
        for raw in [b'Guru Meditation Error:',b"Core0 panic'ed",b'abort() was called at PC']:
            with self.subTest(raw=raw),self.assertRaisesRegex(RuntimeError,'panic/abort'):
                module.StartupMonitor().feed(raw)
    def test_bounded(self):
        c=module.StartupMonitor();c.feed(b'x'*1000000)
        self.assertLessEqual(len(c.tail),32768)
    def test_actual_saved_panic(self):
        raw=(R/'docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/bridge_first_incident_20261215_01/console/incident_zjhfrxth/console.log').read_bytes()
        c=module.StartupMonitor();at=None
        for i in range(0,len(raw),37):
            try:c.feed(raw[i:i+37])
            except RuntimeError as e:at=i+37;self.assertIn('stack overflow task=bridge_trace',str(e));break
        self.assertIsNotNone(at);self.assertLess(at,raw.index(b'LOCAL_TX'))

    def test_operator_loop_stops_before_mode_send(self):
        raw=(R/'docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/bridge_first_incident_20261215_01/console/incident_zjhfrxth/console.log').read_bytes()
        class FakeSerial:
            def __init__(self,**kwargs):self.position=0;self.closed=False;self.commands=[]
            def open(self):pass
            def close(self):self.closed=True
            def read(self,n):
                chunk=raw[self.position:self.position+n];self.position+=len(chunk);return chunk
            def write(self,data):self.commands.append(data);raise AssertionError('No command after startup panic')
        fake=FakeSerial()
        manifest=R/'docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/bridge_first_incident_20261215_01/final_manifest.json'
        with tempfile.TemporaryDirectory() as folder:
            argv=['console','--manifest',str(manifest),'--port','FAKE','--vm-off-confirmed','--session',folder]
            with patch.dict(sys.modules,{'serial':types.SimpleNamespace(Serial=lambda **kwargs:fake)}),patch.object(sys,'argv',argv),contextlib.redirect_stdout(io.StringIO()):
                module.main()
            result=json.loads(next(Path(folder).glob('incident_*/result.json')).read_text())
            self.assertIn('stack overflow task=bridge_trace',result['startup_failure'])
            self.assertIn('Startup panic',result['status'])
            self.assertNotIn('No actual HAND ACK',result['status'])
            self.assertEqual(result['commands'],[]);self.assertEqual(fake.commands,[]);self.assertTrue(fake.closed)
if __name__=='__main__':unittest.main()
