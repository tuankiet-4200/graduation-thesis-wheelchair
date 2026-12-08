"""Offline synthetic SWD + C-generated binary wire fixtures; no device calls."""
from pathlib import Path
import json
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
import m72_pi as h

def speed_tuple():return (0,0,0,1000,100,100,1,1,2,0,0)
class Fake(h.Probe):
    def __init__(self,folder,vm=0):
        self.folder=folder;self.info={'profile_id':vm+1,'profile_vm':vm,'elf_sha256':'a'*64};self.vm=vm
        self.symbols={'g_m72_input':0x20000100,'g_m72_status':0x20000200,'g_m72_snapshot':0x20000600,'g_m72_snapshot_request':0x20000900,'g_m72_trace':0x20001000}
        self.live=dict.fromkeys(h.HEADER,0);self.live.update(version=h.VERSION,profile_id=vm+1,allow_vm=vm,init_state=1,publish_seq=2,tick_ms=1000,stationary=1,stationary_ms=300)
        self.stop=1;self.request=self.capture_id=0;self.duration=100;self.target=30;self.binding=0
        self.writes=[];self.reads=0;self.torn=False;self.bad_id=False;self.short_lease=False;self.targets=[0,0];self.prior_downloaded=False
    def pack(self,snapshot=False):
        d=dict(self.live)
        if snapshot:d['snapshot_id']=0 if self.bad_id else self.capture_id
        out=bytearray(h.SIZE);struct.pack_into('<32I',out,0,*(d[k] for k in h.HEADER))
        for i in range(2):
            struct.pack_into('<Iiq6I',out,128+i*40,0,0,0,100,1000,10,1,0,0)
            struct.pack_into('<qff8I',out,208+i*48,*speed_tuple())
            enabled=int(d['state']==2 and self.targets[i]!=0)
            direction=(1 if self.targets[i]>0 else -1) if enabled else 0
            duty=direction*126
            struct.pack_into('<6f2i9I',out,304+i*68,self.targets[i] if enabled else 0,0,30 if enabled else 0,
                120 if enabled else 0,6 if enabled else 0,126 if enabled else 0,duty,direction,
                enabled,enabled,enabled,20 if enabled else 0,0,0,0,0 if enabled else 5,0)
            struct.pack_into('<i',out,440+i*4,duty);struct.pack_into('<i',out,448+i*4,(-duty if i==0 else duty))
            struct.pack_into('<f',out,456+i*4,(direction*125 if enabled and self.vm else 0))
            struct.pack_into('<I',out,464+i*4,100 if enabled and self.vm else 0)
            struct.pack_into('<2f2I',out,472+i*16,4,10,200,100);struct.pack_into('<f',out,504+i*4,self.targets[i])
        return bytes(out)
    def read(self,address,size):
        self.reads+=1
        if address==self.symbols['g_m72_status']:return self.pack()[:size]
        if address==self.symbols['g_m72_snapshot']:return self.pack(True)
        if address==self.symbols['g_m72_input']:return struct.pack('<5I',self.stop,self.request,self.duration,self.target,self.binding)
        raise AssertionError((address,size))
    def word(self,address):
        if address==self.symbols['g_m72_snapshot_request']:return self.capture_id
        return 3 if self.torn else 2
    def write(self,address,value):
        self.writes.append((address,value));base=self.symbols['g_m72_input']
        if address==self.symbols['g_m72_snapshot_request']:self.capture_id=value
        elif address==base:
            self.stop=value
            if value:self.live.update(state=0,driver_enabled=0,stby_commanded=0,run_ended=1,run_reason=3)
        elif address==base+8:self.duration=value
        elif address==base+12:self.target=value
        elif address==base+16:self.binding=value
        elif address==base+4:
            self.request=value;seq=value>>8;code=value&255;self.live.update(last_sequence=seq,acknowledged=value)
            if code==1:self.live.update(state=1,lease_deadline_ms=1001 if self.short_lease else 6000)
            else:
                if self.live['trace_generation']:assert self.prior_downloaded
                _,rd,ld=next(v for v in h.MOTIONS.values() if v[0]==code);self.targets=[rd*self.target,ld*self.target]
                self.live.update(state=2,driver_enabled=1,stby_commanded=self.vm,run_sequence=seq,command=code,duration_ms=self.duration,target_magnitude=self.target)
    def trace(self,label='trace',allow_incomplete=False):
        self.prior_downloaded=True;(self.folder/(label+'.bin')).write_bytes(b'synthetic prior saved')
        return {'header':{'generation':self.live['trace_generation']}}
class Tests(unittest.TestCase):
    def test_C_wire_fixtures(self):
        for profile in ('logic','powered'):
            s=h.decode(Path(f'build/{profile}_status.bin').read_bytes());t=h.decode_trace(Path(f'build/{profile}_trace.bin').read_bytes())
            self.assertEqual(s['version'],h.VERSION);self.assertEqual(s['run_reason'],4);self.assertEqual(s['state'],0)
            self.assertEqual(t['header']['complete'],1);self.assertEqual(t['header']['count'],31)
            self.assertEqual(json.loads(json.dumps(s,allow_nan=False)),s)
            self.assertTrue(any(r['state']==2 and r['right_a']['logical_duty']>0 and r['left_b']['logical_duty']>0 for r in t['records']))
            self.assertTrue(all(r['right_a']['compare']==r['left_b']['compare']==0 for r in t['records']) if profile=='logic' else any(r['right_a']['compare']>0 for r in t['records']))
    def test_all_commands_and_profiles(self):
        for vm in (0,1):
            for action,(code,_,_) in h.MOTIONS.items():
                with tempfile.TemporaryDirectory() as p,patch('builtins.print'):
                    f=Fake(Path(p),vm);h.operate(f,action,1000,30,True,True,True,captures=3)
                    words=[v for a,v in f.writes if a==f.symbols['g_m72_input']+4]
                    self.assertEqual(words,[257,512|code]);self.assertEqual(f.binding,words[-1])
                    self.assertTrue(all((Path(p)/f'observe_{i:02}.bin').exists() for i in (1,2,3)))
    def test_power_gates_before_access(self):
        with tempfile.TemporaryDirectory() as p:
            for action in h.MOTIONS:
                for power,stationary,dual in ((False,True,False),(True,False,False)):
                    f=Fake(Path(p),1)
                    with self.assertRaises(RuntimeError):h.operate(f,action,protection=power,stationary=stationary,dual_source=dual)
                    self.assertEqual((f.reads,f.writes),(0,[]))
            f=Fake(Path(p),1)
            with self.assertRaises(RuntimeError):h.operate(f,'BOTH_FORWARD',protection=True,stationary=True)
            self.assertEqual(f.reads,0)
    def test_invalid_params_and_pivot_no_access(self):
        with tempfile.TemporaryDirectory() as p:
            for duration,target in ((0,30),(4001,30),(100,19),(100,31),(100,True)):
                f=Fake(Path(p))
                with self.assertRaises(RuntimeError):h.operate(f,'RIGHT_FORWARD',duration,target,stationary=True)
                self.assertEqual(f.reads,0)
            with self.assertRaises(RuntimeError):h.operate(Fake(Path(p)),'BOTH_PP')
    def test_cli_missing_gate_before_inspection(self):
        with patch.object(sys,'argv',['helper','RIGHT_FORWARD','--profile','powered']),patch.object(h,'inspect') as inspect:
            with self.assertRaises(RuntimeError):h.main()
            inspect.assert_not_called()
    def test_previous_trace_download_before_enable(self):
        with tempfile.TemporaryDirectory() as p,patch('builtins.print'):
            f=Fake(Path(p));f.live.update(trace_generation=2,trace_complete=1)
            h.operate(f,'RIGHT_FORWARD',stationary=True);self.assertTrue(f.prior_downloaded);self.assertTrue((Path(p)/'previous_trace.bin').exists())
            f=Fake(Path(p));f.live.update(trace_generation=2,trace_complete=0)
            with self.assertRaises(RuntimeError):h.operate(f,'RIGHT_FORWARD',stationary=True)
            self.assertFalse(any(a==f.symbols['g_m72_input']+4 for a,v in f.writes))
    def test_stop_independent_fault(self):
        with tempfile.TemporaryDirectory() as p,patch('builtins.print'):
            f=Fake(Path(p),1);f.live.update(state=3,faults=1)
            h.operate(f,'stop');self.assertEqual(f.writes[0],(f.symbols['g_m72_input'],1))
    def test_active_stop(self):
        with tempfile.TemporaryDirectory() as p,patch('builtins.print'):
            f=Fake(Path(p),1);h.operate(f,'BOTH_FORWARD',1000,30,True,True,True,captures=2,stop_after_capture=1)
            self.assertEqual(f.stop,1);self.assertTrue((Path(p)/'active_stop_after.bin').exists())
    def test_short_lease_cleanup_no_run(self):
        with tempfile.TemporaryDirectory() as p,patch('builtins.print'):
            f=Fake(Path(p));f.short_lease=True
            with self.assertRaises(RuntimeError):h.operate(f,'RIGHT_FORWARD',4000,30,stationary=True)
            self.assertEqual(f.stop,1);self.assertEqual(len([1 for a,v in f.writes if a==f.symbols['g_m72_input']+4]),1)
    def test_coherent_capture_guards(self):
        with tempfile.TemporaryDirectory() as p,patch('builtins.print'):
            f=Fake(Path(p));f.capture_id=0xffffffff;self.assertEqual(f.capture('wrap')['snapshot_id'],1)
            f.torn=True
            with self.assertRaises(RuntimeError):f.capture('torn')
            f.torn=False;f.bad_id=True
            with self.assertRaises(RuntimeError):f.capture('bad_id')
    def test_identity_prevents_writes(self):
        with tempfile.TemporaryDirectory() as p:
            f=Fake(Path(p));f.live['version']=0x70103
            with self.assertRaises(RuntimeError):h.operate(f,'stop')
            self.assertFalse(f.writes)
    def test_decode_rejection(self):
        raw=Path('build/logic_status.bin').read_bytes();trace=Path('build/logic_trace.bin').read_bytes()
        for data in (b'',raw[:-1],bytes(536)):
            with self.assertRaises(RuntimeError):h.decode(data)
        for data in (b'',trace[:-1],bytes(96)):
            with self.assertRaises(RuntimeError):h.decode_trace(data)
        incomplete=bytearray(trace);struct.pack_into('<I',incomplete,28,0)
        with self.assertRaises(RuntimeError):h.decode_trace(incomplete)
        self.assertEqual(h.decode_trace(incomplete,True)['header']['complete'],0)
    def test_mailbox_allowlist(self):
        p=object.__new__(h.Probe);p.symbols={'g_m72_input':0x20000100,'g_m72_snapshot_request':0x20000200}
        with patch.object(p,'call') as call:
            with self.assertRaises(RuntimeError):p.write(0x20001000,1)
            with self.assertRaises(RuntimeError):p.write(0x20000100,True)
            call.assert_not_called()
    def test_trace_transport_consistency(self):
        raw=Path('build/logic_trace.bin').read_bytes()
        with tempfile.TemporaryDirectory() as folder,patch('builtins.print'):
            p=object.__new__(h.Probe);p.folder=Path(folder)
            p.info={'profile_id':1,'profile_vm':0};p.symbols={'g_m72_trace':0x20001000}
            with patch.object(p,'guard'),patch.object(p,'read',side_effect=[raw[:96],raw,raw[:96]]):
                result=p.trace();self.assertEqual(result['header']['count'],31)
                self.assertEqual((p.folder/'trace.bin').read_bytes(),raw)
            changed=bytearray(raw[:96]);struct.pack_into('<I',changed,12,100)
            with patch.object(p,'guard'),patch.object(p,'read',side_effect=[raw[:96],raw,bytes(changed)]):
                with self.assertRaises(RuntimeError):p.trace('torn_trace')
                self.assertFalse((p.folder/'torn_trace.bin').exists())
    def test_boot_observation(self):
        with tempfile.TemporaryDirectory() as folder,patch('builtins.print'):
            f=Fake(Path(folder));self.assertEqual(h.operate(f,'boot')['state'],0)
            f.stop=0
            with self.assertRaises(RuntimeError):h.operate(f,'boot')
    def test_shared_lock(self):
        with h.transport.serial_lock('0123456789ABCDEF'):
            with self.assertRaises(RuntimeError):
                with h.transport.serial_lock('0123456789ABCDEF'):pass
if __name__=='__main__':unittest.main()
