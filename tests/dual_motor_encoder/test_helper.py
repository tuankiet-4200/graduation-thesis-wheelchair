"""Offline only. Fake transport; no CubeProgrammer/ST-LINK calls."""
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
import m64_dual as helper


def status(vm=0,**kw):
    d=dict.fromkeys(helper.FIELDS,0)
    d.update(version=helper.VERSION,profile_id=vm+1,allow_vm=vm,a_valid=1,b_valid=1,publish_seq=2)
    d.update(kw);return d


class Fake(helper.Probe):
    def __init__(self,folder,vm=0,**kw):
        self.folder=folder
        self.info={'profile_id':vm+1,'profile_vm':vm}
        self.symbols={'g_m64_input':0x20000100,'g_m64_status':0x20000200,
                      'g_m64_snapshot':0x20000300,'g_m64_snapshot_request':0x20000400}
        self.live=status(vm,**kw);self.capture_id=0;self.stop=1;self.request=0;self.writes=[]
        self.seq_mismatch=False;self.bad_first_id=False;self.reads=0

    def read(self,address,size):
        if address==self.symbols['g_m64_input']:return struct.pack('<II',self.stop,self.request)
        d=dict(self.live)
        if address==self.symbols['g_m64_snapshot']:
            self.reads+=1;d['snapshot_id']=0 if self.bad_first_id and self.reads==1 else self.capture_id
        return struct.pack(helper.FORMAT,*(d[f] for f in helper.FIELDS))

    def word(self,address):
        if address==self.symbols['g_m64_snapshot_request']:return self.capture_id
        if address==self.symbols['g_m64_input']:return self.stop
        return 4 if self.seq_mismatch else 2

    def write(self,address,value):
        self.writes.append((address,value))
        if address==self.symbols['g_m64_snapshot_request']:self.capture_id=value
        elif address==self.symbols['g_m64_input']:
            self.stop=value
            if value:self.live['reason']=2
        elif address==self.symbols['g_m64_input']+4:
            self.request=value;self.live.update(last_sequence=value>>8,acknowledged=value)
            code=value&255
            if self.stop or code==3:self.live['reason']=2
            elif code>=4:
                _,a,b=next(v for v in helper.MOTIONS.values() if v[0]==code)
                self.live.update(requested_a=a,requested_b=b,reason=3)


class HelperTests(unittest.TestCase):
    def test_abi_signed_positions(self):
        d=status(a_position=-0x100000001,b_position=0x100000005,b_delta=-10)
        raw=struct.pack(helper.FORMAT,*(d[f] for f in helper.FIELDS))
        self.assertEqual(len(raw),152);self.assertEqual(helper.decode(raw),d)
        self.assertEqual(struct.unpack('<q',raw[104:112])[0],d['b_position'])
        with self.assertRaises(RuntimeError):helper.decode(raw[:88])

    def test_cross_profile_and_old_version_reject_before_writes(self):
        with tempfile.TemporaryDirectory() as p:
            for vm,kw in [(0,{'allow_vm':1}),(1,{'allow_vm':0}),(0,{'profile_id':2}),(0,{'version':0x60301})]:
                probe=Fake(Path(p),vm,**kw)
                with self.assertRaises(RuntimeError):probe.capture('bad')
                self.assertEqual(probe.writes,[])

    def test_power_gate_before_hardware_access(self):
        with tempfile.TemporaryDirectory() as p:
            for action in helper.MOTIONS:
                probe=Fake(Path(p),1)
                with self.assertRaises(RuntimeError):helper.operate(probe,action)
                self.assertEqual(probe.writes,[])

    def test_all_single_pulses_fresh_sequences_and_stop(self):
        for vm in [0,1]:
            for action,(code,a,b) in helper.MOTIONS.items():
                with tempfile.TemporaryDirectory() as p,patch('builtins.print'),patch.object(helper.time,'sleep'):
                    probe=Fake(Path(p),vm,last_sequence=8)
                    helper.operate(probe,action,vm==1)
                    req=[v for x,v in probe.writes if x==probe.symbols['g_m64_input']+4]
                    self.assertEqual(req,[(9<<8)|1,(10<<8)|code])
                    self.assertEqual(probe.writes[-1],(probe.symbols['g_m64_input'],1))
                    self.assertTrue((Path(p)/'before.json').exists() and (Path(p)/'after.json').exists())

    def test_snapshot_consistency_retry_and_wrap(self):
        with tempfile.TemporaryDirectory() as p,patch('builtins.print'):
            probe=Fake(Path(p));probe.capture_id=0xFFFFFFFF;probe.bad_first_id=True
            self.assertEqual(probe.capture('ok')['snapshot_id'],1);self.assertEqual(probe.reads,2)
            probe.seq_mismatch=True
            with self.assertRaises(RuntimeError):probe.capture('torn')
            self.assertFalse((Path(p)/'torn.json').exists())

    def test_fault_a_or_b_never_arms_and_attempts_stop(self):
        for fault in ['a_error','b_error','faults','motor_faults']:
            with tempfile.TemporaryDirectory() as p,patch('builtins.print'):
                probe=Fake(Path(p),**{fault:1})
                with self.assertRaises(RuntimeError):helper.operate(probe,'BOTH_PP')
                self.assertFalse(any(x==probe.symbols['g_m64_input']+4 for x,v in probe.writes))
                self.assertEqual(probe.writes[-1],(probe.symbols['g_m64_input'],1))

    def test_boot_held_stop_and_disable(self):
        with tempfile.TemporaryDirectory() as p,patch('builtins.print'):
            probe=Fake(Path(p));helper.operate(probe,'boot');helper.operate(probe,'held_stop')
            self.assertEqual(probe.stop,1);self.assertEqual(probe.live['last_sequence'],1)
            helper.operate(probe,'disable');self.assertEqual(probe.request,(2<<8)|3)

    def test_after_failure_cleanup_and_no_repeat(self):
        with tempfile.TemporaryDirectory() as p,patch('builtins.print'),patch.object(helper.time,'sleep'):
            probe=Fake(Path(p));capture=probe.capture
            def cap(label):
                d=capture(label)
                if label=='after':d['b_valid']=0
                return d
            probe.capture=cap
            with self.assertRaises(RuntimeError):helper.operate(probe,'A_FORWARD')
            self.assertEqual(sum(x==probe.symbols['g_m64_input']+4 for x,v in probe.writes),2)
            self.assertEqual(probe.writes[-1],(probe.symbols['g_m64_input'],1))

    def test_write_allowlist_and_wrong_artifact(self):
        p=object.__new__(helper.Probe);p.symbols={'g_m64_input':0x20000100,'g_m64_snapshot_request':0x20000400}
        with self.assertRaises(RuntimeError):p.write(0x40000834,160)
        with self.assertRaises(RuntimeError):helper.inspect('off',Path('old.elf'))

    def test_exhausted_sequence_no_motion(self):
        with tempfile.TemporaryDirectory() as p,patch('builtins.print'):
            probe=Fake(Path(p),last_sequence=0xFFFFFE)
            with self.assertRaises(RuntimeError):helper.operate(probe,'BOTH_NP')
            self.assertFalse(any(x==probe.symbols['g_m64_input']+4 for x,v in probe.writes))


if __name__=='__main__':unittest.main()
