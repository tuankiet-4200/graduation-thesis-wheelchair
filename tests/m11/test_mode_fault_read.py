"""Existing RAM request/ACK reader mocked; no serial, reset, recovery or flash."""
import contextlib,io,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import read_m11_mode_fault as m

class Reader(m.Reader):
    def __init__(self,p,v,layout,case):
        super().__init__(p,v['snapshot'],v['hand_diagnostics']);self.v=v;self.raw_layout=layout;self.case=case;self.n=0;self.requested=0;self.commands=[]
    def cli(self,args):
        self.commands.append(args);op,addr,*rest=args;address=int(addr,16)
        def dump(values):return hex(address)+': '+' '.join(f'{x&0xffffffff:08X}' for x in values)+'\n'
        if op=='-w32':
            assert address==self.layout_addresses['g_b2_snapshot_request'];self.requested=int(rest[0],16);self.n+=1;return ''
        assert op=='-r32'
        if address==0x1fff7a10:return dump((0,0,0) if self.case=='uid' else m.retained.mode.f.STM_UID)
        if address==self.layout_addresses['g_b2_snapshot_request']:return dump([1])
        tick=1000+self.n*100
        if address==self.layout_addresses['g_b2_snapshot']:
            d={name:0 for _,name in self.v['snapshot']['fields']}
            d.update(version=self.v['snapshot']['version'],profile=2,tick=tick,initialized=1,icr_state=3,icr_fault=2,output_inhibited=1,comm_hard=1,ack=self.requested,session_lo=7,sequence=self.n)
            if self.case=='output':d['stby']=1
            if self.case=='start' and self.n>1:d['icr_starts']=1
            return dump([d[name] for _,name in self.v['snapshot']['fields']])
        if address==self.v['hand_diagnostics']['address']:
            d={name:0 for _,name in self.v['hand_diagnostics']['fields']}
            d.update(version=self.v['hand_diagnostics']['version'],tick=tick,selected=1,released=1,accepted_live=1,flags=9,accepted=self.n,packet_session_lo=7,accepted_rx_at=tick-10,accepted_beacon=tick-30,received_at=tick-10,ack=self.requested)
            if self.case=='ack':d['ack']+=1
            return dump([d[name] for _,name in self.v['hand_diagnostics']['fields']])
        assert address==self.raw_layout['address'];raw=bytearray(self.raw_layout['bytes'])
        for key,value in {'publication':2,'tick':tick,'runtime.input_seen':1,'runtime.input_released':1,'runtime.input_rx':tick-10,'runtime.input_beacon':tick-30,'runtime.session':7}.items():
            f=self.raw_layout['fields'][key];raw[f['offset']:f['offset']+f['bytes']]=value.to_bytes(f['bytes'],'little')
        return dump([int.from_bytes(raw[i:i+4],'little') for i in range(0,len(raw),4)])
    @property
    def layout_addresses(self):return self.v['snapshot']['addresses']

class Tests(unittest.TestCase):
    def invoke(self,case):
        v,layout=m.inputs()
        with tempfile.TemporaryDirectory(dir=R/'.m11-deps') as tmp:
            p=Path(tmp);r=Reader(p,v,layout,case)
            with patch('serial.Serial',side_effect=AssertionError('No serial')),patch('subprocess.run',side_effect=AssertionError('No actual hardware')),patch.object(m.time,'sleep'),contextlib.redirect_stdout(io.StringIO()):
                code=m.collect(p,v,layout,r,lambda:{'mock_only':True},mock_only=True)
            result=m.d.load(p/'result.json');first=(p/'first_snapshot.json').exists()
            return code,result,first,r.commands
    def test_fault_is_preserved_not_recovered_and_live_witness_decoded(self):
        code,v,first,cmd=self.invoke('normal');self.assertEqual(code,0);self.assertTrue(first)
        self.assertEqual(v['summary']['classification'],'FAULT_LATCHED');self.assertEqual(v['summary']['first_fault']['first_valid'],0)
        self.assertEqual(v['summary']['hand']['accepted_rx_age_ms'],10);self.assertEqual(v['summary']['witness_rx_age_non_atomic_ms'],10)
        self.assertEqual(v['summary']['hand_counter_deltas']['accepted'],2)
        self.assertFalse(v['mode_ARM_START_STOP_K0_sent']);self.assertFalse(v['hardware_observation'])
        self.assertTrue(all(x[0] in ('-r32','-w32') for x in cmd))
    def test_uid_or_companion_mismatch_stops_without_admission(self):
        for case in ('uid','ack'):
            code,v,first,cmd=self.invoke(case);self.assertEqual(code,1);self.assertFalse(first)
            if case=='uid':self.assertEqual(len(cmd),1)
    def test_unsafe_output_or_new_start_saves_fault_then_stops(self):
        for case in ('output','start'):
            code,v,first,cmd=self.invoke(case);self.assertEqual(code,1);self.assertTrue(first)
            self.assertFalse(v['mode_ARM_START_STOP_K0_sent'])

if __name__=='__main__':unittest.main(verbosity=2)
