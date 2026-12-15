"""Offline byte validation and synthetic reader only; no serial/hardware access."""
from pathlib import Path
import contextlib
import importlib.util
import io
import json
import shutil
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import sys

R=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('resume_bridge',R/'tools/bridge_readback_resume.py')
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
M=R/'docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/bridge_trace_stackfix_20261215_01/final_manifest.json'
S=R/'docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/bridge_trace_stackfix_20261215_01/deploy_bridge/flash_bridge_853i38fg'

class Reader:
    def __init__(self,pp,mac=mod.MAC,fail=None):
        self.parts=pp;self.mac=mac;self.fail=fail;self.requests=[];self.closed=False;self._port=self
    def close(self):self.closed=True
    def read_mac(self):return tuple(int(x,16) for x in self.mac.split(':'))
    def read_flash(self,address,size):
        self.requests.append((address,size))
        if self.fail=='transport':raise RuntimeError('Corrupt data, expected0x1000 got0x10')
        p=next(p for p in self.parts if p['address']<=address and address+size<=p['address']+len(p['data']))
        data=p['data'][address-p['address']:address-p['address']+size]
        if self.fail=='short':return data[:-1]
        if self.fail=='mismatch':return bytes([data[0]^1])+data[1:]
        return data

class Resume(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.plan,cls.parts=mod.inspect(M,S)
    def test_offline_plan(self):
        p=self.plan;app=[c for c in p['reused_chunks'] if c['region']==0x10000]
        self.assertEqual(len(app),22);self.assertEqual(sum(c['bytes'] for c in app),720896)
        self.assertEqual(p['missing'],[{'address':0x8000,'bytes':3072,'region':0x8000},{'address':0xc0000,'bytes':87936,'region':0x10000}])
        self.assertEqual(len(p['requests']),23);self.assertEqual(p['requests'][-1]['address'],0xd5000)
        self.assertEqual(p['requests'][-1]['bytes'],1920)
        self.assertTrue(all(p['header_changed_offsets']==[] for p in self.parts))
    def test_full_identity_reusing_chunks(self):
        device=Reader(self.parts);connects=[]
        with tempfile.TemporaryDirectory() as folder,contextlib.redirect_stdout(io.StringIO()):
            out=Path(folder);s=mod.execute(self.plan,self.parts,out,lambda plan:connects.append(plan) or device)
            self.assertEqual(len(connects),1);self.assertEqual(device.requests,[(c['address'],c['bytes']) for c in self.plan['requests']])
            self.assertEqual(len(s['full_readbacks']),3);self.assertIn('PASS',s['status']);self.assertTrue(device.closed)
            app=out/'bridge_0x10000_readback.bin';self.assertEqual(mod.sha(app),mod.APP_SHA)
    def test_wrong_live_mac_no_reads(self):
        device=Reader(self.parts,mac='00:00:00:00:00:00')
        with tempfile.TemporaryDirectory() as folder,self.assertRaisesRegex(AssertionError,'MAC mismatch'):
            mod.execute(self.plan,self.parts,Path(folder),lambda plan:device)
        self.assertEqual(device.requests,[]);self.assertTrue(device.closed)
    def test_read_failures_stop_once(self):
        for failure in ['transport','short','mismatch']:
            with self.subTest(failure=failure),tempfile.TemporaryDirectory() as folder:
                device=Reader(self.parts,fail=failure);out=Path(folder)
                with self.assertRaises(Exception):mod.execute(self.plan,self.parts,out,lambda plan:device)
                s=json.loads((out/'readback_state.json').read_text())
                self.assertEqual(s['status'],'INCOMPLETE');self.assertEqual(len(device.requests),1)
                self.assertTrue(device.closed);self.assertFalse(s['full_readbacks'])
    def test_no_connection_fallback(self):
        calls=[]
        def connect(plan):calls.append(1);raise RuntimeError('No existing stub')
        with tempfile.TemporaryDirectory() as folder,self.assertRaisesRegex(RuntimeError,'No existing stub'):
            mod.execute(self.plan,self.parts,Path(folder),connect)
        self.assertEqual(calls,[1])
    def test_reused_chunk_modified_stops_before_connection(self):
        with tempfile.TemporaryDirectory() as folder:
            plan=json.loads(json.dumps(self.plan));bad=Path(folder)/'bad.bin';bad.write_bytes(b'x'*32768)
            plan['reused_chunks'][0]['source_file']=str(bad);calls=[]
            with self.assertRaises(AssertionError):mod.execute(plan,self.parts,Path(folder),lambda p:calls.append(p))
            self.assertFalse(calls)
    def test_failed_write_not_reusable(self):
        with tempfile.TemporaryDirectory() as folder:
            d=Path(folder);shutil.copyfile(S/'result.json',d/'result.json')
            records=json.loads((S/'bridge_flash.json').read_text());records[1]['exit_code']=2
            (d/'bridge_flash.json').write_text(json.dumps(records))
            with self.assertRaisesRegex(AssertionError,'completed write'):mod.inspect(M,d)
    def test_header_transform_model(self):
        rom,transform=mod.esp_modules();boot=next(p for p in self.parts if p['address']==0x1000)
        raw=boot['data'];qio=raw[:2]+b'\x00'+raw[3:]
        args=SimpleNamespace(chip='esp32',flash_mode='dio',flash_freq='40m',flash_size='2MB')
        with contextlib.redirect_stdout(io.StringIO()):correct=transform(rom,0x1000,args,qio)
        self.assertEqual(correct,raw)
        self.assertEqual(transform(rom,0x10000,args,qio),qio) # No app-header rewriting.
    def test_connector_existing_stub_no_reset_or_upload(self):
        calls=[]
        class Port:
            def open(self):
                self.assertions=(self.dtr is False and self.rts is False);calls.append('open')
            def close(self):calls.append('close')
        class ROM:
            def __init__(self,port,baud):
                self._port=port;self.sync_stub_detected=True;calls.append(('ROM',baud))
            def connect(self,mode,attempts):calls.append(('connect',mode,attempts))
            @staticmethod
            def STUB_CLASS(esp):calls.append('reuse_stub');return esp
        port=Port()
        with patch.dict(sys.modules,{'serial':SimpleNamespace(Serial=lambda **kwargs:port)}),patch.object(mod,'esp_modules',return_value=(ROM,None)):
            device=mod.connect_existing(self.plan)
        self.assertTrue(port.assertions);self.assertEqual(calls,['open',('ROM',38400),('connect','no_reset',1),'reuse_stub'])
        device._port.close()

if __name__=='__main__':unittest.main()
