"""Offline C ABI fixtures and synthetic SWD; NEVER contacts hardware."""
from pathlib import Path
import json,math,struct,sys,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
import m73_motion as h
class Fake(h.Probe):
    def __init__(self,folder,vm=0):
        self.folder=Path(folder);self.vm=vm;self.reads=0;self.writes=[];self.cookie=0;self.torn=self.bad_id=False;self.short_lease=False
        tag='powered'if vm else'logic';self.raw=bytearray(Path(f'build/{tag}_status.bin').read_bytes());self.tr=Path(f'build/{tag}_trace.bin').read_bytes()
        self.symbols={'g_m73_input':0x20000100,'g_m73_status':0x20000200,'g_m73_snapshot':0x20000400,'g_m73_snapshot_request':0x20000600,'g_m73_trace':0x20001000}
        geo=bytes(self.raw[128:192]);self.info={'profile_id':vm+1,'profile_vm':vm,'geometry':h.geometry(geo),'geometry_bytes_hex':geo.hex(),'elf_sha256':'a'*64}
        self.words=[1,0,3000,0,0,0];self.set_h('last_sequence',0);self.set_h('acknowledged',0);self.set_h('trace_acknowledged',0)
        self.set_r('tick_ms',1000);self.set_r('state',0);self.set_r('stationary_ms',300);self.set_r('permit_flags',16)
        self.targets=(0,0);self.state_outputs(False)
    def set_h(self,k,v):struct.pack_into('<I',self.raw,4*h.HEADER.index(k),v)
    def set_r(self,k,v):struct.pack_into('<I',self.raw,192+4*h.RECORD.index(k),v)
    def get_h(self,k):return struct.unpack_from('<I',self.raw,4*h.HEADER.index(k))[0]
    def state_outputs(self,active):
        for i,target in enumerate(self.targets):
            at=192+128+i*72;struct.pack_into('<4f',self.raw,at+16,target if active else 0,0,120 if active else 0,6 if active else 0)
            duty=(100 if target>0 else -100)if active else 0
            struct.pack_into('<2i',self.raw,at+32,duty,-duty if i==0 else duty)
            struct.pack_into('<I',self.raw,at+40,80 if active and self.vm else 0)
            struct.pack_into('<I',self.raw,at+48,31 if active else 15);struct.pack_into('<I',self.raw,at+52,0)
    def read(self,address,size):
        self.reads+=1
        if address==self.symbols['g_m73_status']:return bytes(self.raw[:size])
        if address==self.symbols['g_m73_status']+128:return bytes(self.raw[128:192])
        if address==self.symbols['g_m73_snapshot']:
            data=bytearray(self.raw);struct.pack_into('<I',data,16,0 if self.bad_id else self.cookie);return bytes(data)
        if address==self.symbols['g_m73_trace']:return self.tr[:size]
        if address==self.symbols['g_m73_input']:return struct.pack('<6I',*self.words)
        raise AssertionError((hex(address),size))
    def word(self,address):
        if address==self.symbols['g_m73_snapshot_request']:return self.cookie
        return 3 if self.torn else 2
    def write(self,address,value):
        self.writes.append((address,value));base=self.symbols['g_m73_input']
        if address==self.symbols['g_m73_snapshot_request']:self.cookie=value;return
        slot=(address-base)//4;self.words[slot]=value
        if slot==0 and value:
            self.set_r('state',6);self.set_r('permit_flags',16);self.state_outputs(False)
        if slot==5:
            assert (self.folder/'previous_trace.bin').exists()or(self.folder/'acknowledged_trace.bin').exists()
            self.set_h('trace_acknowledged',value)
        if slot==1:
            code=value&255;seq=value>>8;self.set_h('acknowledged',value);self.set_h('last_sequence',seq)
            if code==1:
                self.set_r('state',1);self.set_h('authorization_generation',seq);self.set_h('authorization_deadline_ms',1500 if self.short_lease else 6000)
            else:
                _,r,l=next(v for v in h.MOTIONS.values()if v[0]==code);self.targets=(r*30,l*30)
                self.set_r('state',code-8);self.set_r('permit_flags',1|2|4|(8 if self.vm else 0)|16)
                self.set_r('request_word',value);self.set_r('run_generation',2);self.state_outputs(True)
class Tests(unittest.TestCase):
    def test_C_wire_fixtures(self):
        for tag in ('logic','powered'):
            s=h.decode(Path(f'build/{tag}_status.bin').read_bytes());t=h.decode_trace(Path(f'build/{tag}_trace.bin').read_bytes())
            self.assertEqual(s['version'],h.VERSION);self.assertEqual(s['record']['state'],0);self.assertEqual(s['record']['reason'],4)
            self.assertGreater(s['record']['overshoot_rad'],0);self.assertTrue(t['header']['complete']);self.assertEqual(t['header']['dropped'],0)
            self.assertTrue(any(r['permit_flags']&1 and r['right_a']['target_rpm']>0 and r['left_b']['target_rpm']<0 for r in t['records']))
            self.assertTrue(all(not r['permit_flags']&8 and r['right_a']['compare']==r['left_b']['compare']==0 for r in t['records'])if tag=='logic'else any(r['right_a']['compare']for r in t['records']))
            json.dumps(s,allow_nan=False);json.dumps(t,allow_nan=False)
    def test_physical_geometry_and_feasibility(self):
        s=h.decode(Path('build/powered_status.bin').read_bytes());g=s['geometry']
        self.assertEqual((g['track_m'],g['kind'],g['confirmed'],g['measured_mask'],g['revision']),(0.120,2,1,1,2))
        self.assertEqual((g['diameter_right_m'],g['diameter_left_m'],g['cpr_right'],g['cpr_left']),(0.043,0.043,1400,1400))
        self.assertTrue(g['powered_ready']);self.assertEqual(g['minimum_turn_ms'],1896)
        travel=math.pi*g['track_m']/4;counts=travel/(math.pi*g['diameter_right_m'])*g['cpr_right']
        self.assertAlmostEqual(travel,0.09424777960769379);self.assertAlmostEqual(counts,976.7441860465116)
        self.assertAlmostEqual(counts/g['cpr_right']*2,1.3953488372093021)
        with tempfile.TemporaryDirectory()as p:
            f=Fake(p,1)
            with self.assertRaises(RuntimeError):h.operate(f,'TURN_LEFT',1895,True,True,True)
            self.assertEqual(f.reads,0);self.assertFalse(f.writes)
    def test_all_motion_sequences(self):
        for vm in (0,1):
            for name,(code,_,_)in h.MOTIONS.items():
                with tempfile.TemporaryDirectory()as p,patch('builtins.print'):
                    f=Fake(p,vm);h.operate(f,name,3000,True,True,True)
                    self.assertEqual([v for a,v in f.writes if a==f.symbols['g_m73_input']+4],[257,512|code])
                    self.assertTrue((Path(p)/'previous_trace.bin').exists());self.assertTrue((Path(p)/'observe_01.bin').exists())
    def test_gates_before_access(self):
        with tempfile.TemporaryDirectory()as p:
            for vm in (0,1):
                f=Fake(p,vm)
                with self.assertRaises(RuntimeError):h.operate(f,'FORWARD',stationary=False,source=True,dual=True)
                self.assertEqual(f.reads,0);self.assertFalse(f.writes)
            for name,value in [('kind',1),('confirmed',0),('track_m',0),('measured_mask',0)]:
                f=Fake(p,1);g=bytearray(f.raw[128:192]);at=16 if name=='track_m'else 32+4*(h.GEOMETRY.index(name)-4)
                struct.pack_into('<d'if name=='track_m'else'<I',g,at,value);f.info['geometry']=h.geometry(g)
                with self.assertRaises(RuntimeError):h.operate(f,'TURN_LEFT',stationary=True,source=True,dual=True)
                self.assertEqual(f.reads,0)
    def test_parameter_validation(self):
        with tempfile.TemporaryDirectory()as p:
            for duration in (0,4001,True):
                f=Fake(p)
                with self.assertRaises(RuntimeError):h.operate(f,'FORWARD',duration,True)
                self.assertEqual(f.reads,0)
            f=Fake(p)
            with self.assertRaises(RuntimeError):h.operate(f,'TURN_LEFT',100,True)
            self.assertEqual(f.reads,0)
            with self.assertRaises(RuntimeError):h.operate(f,'FORWARD',captures=9)
    def test_stop_no_geometry_or_stationary_gate(self):
        with tempfile.TemporaryDirectory()as p:
            f=Fake(p,1);h.operate(f,'stop');self.assertEqual(f.writes[0],(f.symbols['g_m73_input'],1))
    def test_short_lease_no_start_no_retry(self):
        with tempfile.TemporaryDirectory()as p:
            f=Fake(p);f.short_lease=True
            with self.assertRaises(RuntimeError):h.operate(f,'FORWARD',3000,True)
            self.assertEqual([v for a,v in f.writes if a==f.symbols['g_m73_input']+4],[257]);self.assertEqual(f.words[0],1)
    def test_frozen_guards(self):
        with tempfile.TemporaryDirectory()as p:
            f=Fake(p);f.cookie=0xffffffff;self.assertEqual(f.capture('wrap')['snapshot_id'],1)
            f.torn=True
            with self.assertRaises(RuntimeError):f.capture('torn')
            f.torn=False;f.bad_id=True
            with self.assertRaises(RuntimeError):f.capture('bad_cookie')
            f.bad_id=False
            with self.assertRaises(RuntimeError):f.capture('wrap') # No evidence overwrite.
    def test_bad_identity_no_writes(self):
        with tempfile.TemporaryDirectory()as p:
            f=Fake(p);f.set_h('version',0x70202)
            with self.assertRaises(RuntimeError):h.operate(f,'stop')
            self.assertFalse(f.writes)
    def test_write_allowlist(self):
        p=object.__new__(h.Probe);p.symbols={'g_m73_input':0x20000100,'g_m73_snapshot_request':0x20000200}
        with patch.object(p,'call')as call:
            for address,value in [(0x20000118,1),(0x08001000,1),(0x20000100,True),(0x20000100,-1)]:
                with self.assertRaises(RuntimeError):p.write(address,value)
            call.assert_not_called()
    def test_malformed_frames(self):
        raw=Path('build/logic_status.bin').read_bytes();tr=Path('build/logic_trace.bin').read_bytes()
        for data in (b'',raw[:-1],bytes(h.SIZE)):
            with self.assertRaises(RuntimeError):h.decode(data)
        for data in (b'',tr[:-1],bytes(208)):
            with self.assertRaises(RuntimeError):h.decode_trace(data)
        data=bytearray(raw);struct.pack_into('<I',data,12,3)
        with self.assertRaises(RuntimeError):h.decode(data)
        data=bytearray(tr);struct.pack_into('<I',data,24,0)
        with self.assertRaises(RuntimeError):h.decode_trace(data)
        self.assertFalse(h.decode_trace(data,True)['header']['complete'])
        data=bytearray(tr);struct.pack_into('<I',data,208+6*4,999)
        with self.assertRaises(RuntimeError):h.decode_trace(data)
    def test_cli_missing_confirmation_no_inspection(self):
        with patch.object(sys,'argv',['m73','TURN_LEFT','--profile','powered']),patch.object(h,'inspect')as inspect:
            with self.assertRaises(RuntimeError):h.main()
            inspect.assert_not_called()
    def test_elf_segment_parser(self):
        raw=bytearray(256);struct.pack_into('<16sHHIIIIIHHHHHH',raw,0,b'\x7fELF\x01\x01\x01'+bytes(9),2,40,1,0,52,0,0,52,32,1,0,0,0)
        struct.pack_into('<8I',raw,52,1,128,0x08001000,0x08001000,64,64,4,8);raw[128:192]=bytes(range(64))
        self.assertEqual(h.elf_bytes_at(raw,0x08001000,64),bytes(range(64)))
        for addr in (0x08000fff,0x08001040):
            with self.assertRaises(RuntimeError):h.elf_bytes_at(raw,addr,64)
        with self.assertRaises(RuntimeError):h.elf_bytes_at(b'bad',0,1)
if __name__=='__main__':unittest.main()
