"""Synthetic SWD only; no ST-LINK/device process invocation."""
from pathlib import Path
import json
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
import m71c_powered_speed as h

def speed(valid=1,rpm=0):
    return (0,rpm if valid else float('nan'),0 if valid else float('nan'),1000,100 if valid else 0,100,valid,valid,2 if valid else 7,0,0)
def status(**kw):
    d=dict.fromkeys(h.execution.FIELDS,0)
    d.update(version=h.VERSION,profile_id=3,allow_vm=1,a_valid=1,b_valid=1,tick_ms=1000,publish_seq=2,duration_ms=100,requested_duty=200)
    d.update(kw);return d
class Fake(h.Probe):
    def __init__(self,folder,**kw):
        self.folder=folder;self.info={'elf_sha256':'a'*64,'profile_id':3,'profile_vm':1}
        self.symbols={'g_m71c_input':0x20000100,'g_m71c_status':0x20000200,'g_m71c_snapshot':0x20000400,
                      'g_m71c_snapshot_request':0x20000600,'g_m71c_trace':0x20001000}
        self.live=status(**kw);self.capture_id=0;self.stop=1;self.request=0;self.duration=100;self.duty=200;self.binding=0
        self.writes=[];self.reads=0;self.short_lease=False;self.torn=False;self.bad_id=False;self.trace_data=None
        self.changing_seq=False;self.sequence_reads=0
    def pack(self,snapshot=False):
        d=dict(self.live)
        if snapshot:d['snapshot_id']=0 if self.bad_id else self.capture_id
        raw=struct.pack(h.execution.FORMAT,*(d[f] for f in h.execution.FIELDS))
        return raw+struct.pack('<qff8I',*speed())*2+struct.pack('<8I',1,0,0,0,232,20,0,0)
    def read(self,address,size):
        self.reads+=1
        if address==self.symbols['g_m71c_input']:return struct.pack('<5I',self.stop,self.request,self.duration,self.duty,self.binding)
        if address==self.symbols['g_m71c_status']:return self.pack()[:size]
        if address==self.symbols['g_m71c_snapshot']:return self.pack(True)
        if address==self.symbols['g_m71c_trace']:return self.trace_data[:size]
        raise AssertionError((address,size))
    def word(self,address):
        self.reads+=1
        if address==self.symbols['g_m71c_snapshot_request']:return self.capture_id
        self.sequence_reads+=1
        if self.changing_seq:return 2 if self.sequence_reads%2 else 4
        return 3 if self.torn else 2
    def write(self,address,value):
        self.writes.append((address,value));base=self.symbols['g_m71c_input']
        if address==self.symbols['g_m71c_snapshot_request']:self.capture_id=value
        elif address==base:
            self.stop=value
            if value:self.live.update(state=0,enabled=0,running=0,compare_a=0,compare_b=0,active_motor=0,run_ended=1,run_end_ms=self.live['tick_ms'])
        elif address==base+8:self.duration=value
        elif address==base+12:self.duty=value
        elif address==base+16:self.binding=value
        elif address==base+4:
            self.request=value;seq=value>>8;code=value&255;self.live.update(last_sequence=seq,acknowledged=value)
            if code==1:self.live.update(state=1,enabled=1,enable_deadline_ms=self.live['tick_ms']+(1 if self.short_lease else 5000))
            else:
                _,a,b=next(v for v in h.execution.MOTIONS.values() if v[0]==code)
                self.live.update(state=2,enabled=1,running=1,requested_a=a,requested_b=b,active_motor=1 if a else 2,
                  requested_motor=1 if a else 2,requested_direction=a or b,requested_duty=self.duty,duration_ms=self.duration,
                  compare_a=800*self.duty//1000 if a else 0,compare_b=800*self.duty//1000 if b else 0,
                  run_started=1,run_sequence=seq,run_start_ms=self.live['tick_ms'])

def trace(complete=1):
    header=struct.pack('<16I',h.VERSION,3,1,2,1,2,1,complete,232,20,1000,1100,1100,3,0,0)
    record=struct.pack('<8I2q',1000,2,1,2,0,0,160,0,-140,0)+struct.pack('<qff8I',*speed(rpm=60))+struct.pack('<qff8I',*speed())
    return header+record
class Tests(unittest.TestCase):
    def test_decode_size_sign_invalid_nan(self):
        with tempfile.TemporaryDirectory() as p:
            f=Fake(Path(p));raw=bytearray(f.pack());self.assertEqual(h.decode(raw)['profile_id'],3)
            struct.pack_into('<qff8I',raw,208,*speed(0));self.assertIsNone(h.decode(raw)['right_a']['rpm'])
            for size in (0,208,335):
                with self.assertRaises(RuntimeError):h.decode(raw[:size])
            struct.pack_into('<I',raw,0,0x70101)
            with self.assertRaises(RuntimeError):h.decode(raw)
    def test_gates_before_access(self):
        for action in h.execution.MOTIONS:
            with tempfile.TemporaryDirectory() as p:
                f=Fake(Path(p))
                for protection,stationary in ((False,False),(True,False),(False,True)):
                    with self.assertRaises(RuntimeError):h.operate(f,action,protection=protection,stationary=stationary)
                    self.assertEqual(f.reads,0);self.assertEqual(f.writes,[])
        with patch.object(sys,'argv',['helper','A_FORWARD']),patch.object(h,'inspect') as inspect:
            with self.assertRaises(RuntimeError):h.main()
            inspect.assert_not_called()
    def test_rejected_parameters_no_access(self):
        for duration,duty in ((0,200),(4001,200),(100,201),(100,1)):
            with tempfile.TemporaryDirectory() as p:
                f=Fake(Path(p))
                with self.assertRaises(RuntimeError):h.operate(f,'A_FORWARD',duration,duty,True,True)
                self.assertEqual(f.reads,0)
        with tempfile.TemporaryDirectory() as p:
            with self.assertRaises(RuntimeError):h.operate(Fake(Path(p)),'BOTH_PP')
    def test_single_run_series_all_electrical_commands(self):
        for action,(code,a,b) in h.execution.MOTIONS.items():
            with tempfile.TemporaryDirectory() as p,patch('builtins.print'):
                f=Fake(Path(p));h.operate(f,action,4000,200,True,True,captures=3)
                requests=[v for addr,v in f.writes if addr==f.symbols['g_m71c_input']+4]
                self.assertEqual(requests,[(1<<8)|1,(2<<8)|code]);self.assertEqual(f.binding,requests[-1])
                for i in (1,2,3):
                    report=json.loads((Path(p)/f'observe_{i:02}.json').read_text())
                    self.assertEqual(report['phase'],'RUNNING');self.assertFalse(report['human_stationary_confirmed'])
    def test_active_stop_within_serialized_series(self):
        with tempfile.TemporaryDirectory() as p,patch('builtins.print'):
            f=Fake(Path(p));h.operate(f,'A_FORWARD',4000,200,True,True,captures=3,stop_after_capture=1)
            self.assertEqual(f.stop,1);self.assertEqual(f.live['compare_a'],0)
            self.assertTrue((Path(p)/'active_stop_after.json').exists())
            self.assertEqual(json.loads((Path(p)/'observe_02.json').read_text())['phase'],'POST_TERMINATION_LT_WINDOW')
    def test_stop_independent_of_source_health(self):
        with tempfile.TemporaryDirectory() as p,patch('builtins.print'):
            f=Fake(Path(p),state=3,faults=2,a_valid=0,a_error=4);h.operate(f,'stop')
            self.assertEqual(f.writes[0],(f.symbols['g_m71c_input'],1))
    def test_wrong_identity_no_write(self):
        for kw in ({'version':0x70101},{'profile_id':2},{'allow_vm':0}):
            with tempfile.TemporaryDirectory() as p:
                f=Fake(Path(p),**kw)
                with self.assertRaises(RuntimeError):h.operate(f,'stop')
                self.assertEqual(f.writes,[])
    def test_boot_capture_torn_and_id_wrap(self):
        with tempfile.TemporaryDirectory() as p,patch('builtins.print'):
            f=Fake(Path(p));h.operate(f,'boot');f.capture_id=0xffffffff
            self.assertEqual(f.capture('wrap')['snapshot_id'],1)
            f.torn=True
            with self.assertRaises(RuntimeError):f.capture('torn')
            self.assertFalse((Path(p)/'torn.json').exists())
            f.torn=False;f.bad_id=True
            with self.assertRaises(RuntimeError):f.capture('bad_id')
    def test_short_lease_stops_no_run(self):
        with tempfile.TemporaryDirectory() as p,patch('builtins.print'):
            f=Fake(Path(p));f.short_lease=True
            with self.assertRaises(RuntimeError):h.operate(f,'A_FORWARD',4000,200,True,True)
            self.assertEqual(f.stop,1)
            self.assertEqual(len([v for addr,v in f.writes if addr==f.symbols['g_m71c_input']+4]),1)
    def test_sequence_changes_during_snapshot_rejected(self):
        with tempfile.TemporaryDirectory() as p:
            f=Fake(Path(p));f.changing_seq=True
            with self.assertRaises(RuntimeError):f.capture('changed')
            self.assertFalse((Path(p)/'changed.json').exists())
    def test_phase_no_stationary_claim(self):
        for d,expected in [(status(state=1),'ARMED'),(status(state=2,running=1),'RUNNING'),
                           (status(run_ended=1,run_end_ms=950),'POST_TERMINATION_LT_WINDOW'),
                           (status(run_ended=1,run_end_ms=900),'POST_TERMINATION_WINDOW_ELAPSED')]:
            self.assertEqual(h.phase(d),expected)
    def test_trace_and_header_guards(self):
        r=h.decode_trace(trace());self.assertEqual(r['records'][0]['position_a'],-140)
        self.assertEqual(r['records'][0]['right_a']['rpm'],60)
        for raw in (trace()[:-1],trace(0),b'',bytes(64)):
            with self.assertRaises(RuntimeError):h.decode_trace(raw)
        self.assertFalse(h.decode_trace(trace(0),True)['header']['complete'])
    def test_trace_upload_read_only(self):
        with tempfile.TemporaryDirectory() as p,patch('builtins.print'):
            f=Fake(Path(p));f.trace_data=trace();h.operate(f,'trace');self.assertEqual(f.writes,[])
            self.assertEqual((Path(p)/'trace.bin').read_bytes(),trace())
    def test_allowlist(self):
        p=object.__new__(h.Probe);p.symbols={'g_m71c_input':0x20000100,'g_m71c_snapshot_request':0x20000200}
        with patch.object(p,'call') as call:
            with self.assertRaises(RuntimeError):p.write(0x20000400,1)
            with self.assertRaises(RuntimeError):p.write(0x20000100,True)
            call.assert_not_called()
    def test_shared_lock(self):
        with h.execution.serial_lock('0123456789ABCDEF'):
            with self.assertRaises(RuntimeError):
                with h.execution.serial_lock('0123456789ABCDEF'):pass
if __name__=='__main__':unittest.main()
