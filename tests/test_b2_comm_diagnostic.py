"""Host-only tests. Fake device backend/clock; synthetic waveforms are NOT hardware evidence."""
from pathlib import Path
import contextlib,ctypes,importlib.util,io,json,struct,subprocess,sys,tempfile,unittest,zipfile
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'tools'))
import b2_comm_diagnostic as d
import b2_uart_observer as u

class Clock:
 def __init__(self):self.t=0
 def monotonic(self):self.t+=.01;return self.t
 def sleep(self,n):self.t+=n

class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.profile,cls.layout=d.load_local()
  p=R/'docs/testing/evidence/B2_ICR/hardware/remaining_vmoff_a3_right/capture_4e93ozxh/snapshots.jsonl'
  cls.initial=json.loads(p.read_text().splitlines()[-1])['snapshot']
 def test_local_no_device(self):
  with patch.object(subprocess,'run',side_effect=AssertionError('Device/subprocess forbidden')):self.assertTrue(d.load_local())
 def test_operation_guard(self):
  out=Path('/tmp/x');p,l=self.profile,self.layout
  for args in [['-rst'],['-halt'],['-d','foo'],['-w32','0x20000000','1'],['-w32',hex(p['snapshot']['addresses']['g_b2_snapshot_request']),'0'],['-r32','0x20000000',168],['-u','0x08000000',999,out/'stm32_readback.bin']]:
   with self.assertRaises(ValueError):d.validate_operation(args,p,l,out)
  d.validate_operation(['-w32',hex(p['snapshot']['addresses']['g_b2_snapshot_request']),'0x10'],p,l,out)
 def test_live_offsets(self):
  l=self.layout['g_icr_stm32'];b=bytearray(l['size'])
  for n,f in l['fields'].items():b[f['offset']:f['offset']+f['size']]=(1).to_bytes(f['size'],'little')
  out=d.unpack_live(struct.unpack('<'+'I'*(len(b)//4),b),l)
  self.assertTrue(all(v==1 for v in out.values()));self.assertEqual(l['size'],168)
 def test_transition_and_historical_first(self):
  s=dict(self.initial);s.update(icr_fault=0,parse_errors=1)
  e={'snapshot':s,'live':{},'parser':{}}
  self.assertIsNone(d.transition({'snapshot':{**s,'icr_fault':2,'tick':s['tick']-1}},e)) # K0 clear keeps old first_valid1.
  for changed in [{'parse_errors':2},{'icr_fault':1},{'first_tick':0},{'starts':4},{'stby':1}]:
   self.assertTrue(d.transition(e,{'snapshot':{**s,**changed}}))
 def campaign(self,fault=False,initial_fault=True):
  clock=Clock();initial=self.initial;profile=self.profile;layout=self.layout
  class Fake:
   def __init__(self,out,serial,deadline,p,l):self.out=out;self.commands=[];self.req=100;self.s=None
   def run(self,args):
    d.validate_operation(args,profile,layout,self.out)
    self.commands.append({'argv':list(map(str,args)),'FAKE':True})
    if args[0]=='-u':Path(args[3]).write_bytes((R/next(x for x in profile['artifacts'] if x['path'].endswith('.bin'))['path']).read_bytes())
    if args[0]=='-w32':self.req=int(args[2],16)
    return ''
   def read(self,addr,size):
    clock.t+=.08
    if addr==profile['snapshot']['addresses']['g_b2_snapshot_request']:return [self.req]
    if addr==profile['snapshot']['addresses']['g_b2_snapshot']:
     self.s=dict(initial);self.s.update(tick=2600000+int(clock.t*1000),ack=self.req,icr_state=3 if initial_fault and clock.t<17 else 1,icr_fault=2 if initial_fault and clock.t<17 else 0,recoveries=5 if not initial_fault or clock.t<17 else 6,rx_bytes=7000000+int(clock.t*2900),sequence=int(clock.t*50),session_lo=1720069879 if clock.t<17 else 1720069880)
     if fault and clock.t>40:self.s.update(icr_fault=2,parse_errors=2,icr_state=3,session_lo=1720069881)
     return [self.s[name]&0xffffffff for typ,name in profile['snapshot']['fields']]
    name='g_icr_stm32' if size==168 else 'parser';spec=layout[name];b=bytearray(size)
    for n,f in spec['fields'].items():
     value=0
     if name=='g_icr_stm32':value={'tick':self.s['tick'],'runtime.session':self.s['session_hi']<<32|self.s['session_lo'],'runtime.last_rx':self.s['tick']-5,'runtime.beacon':self.s['tick']-40,'runtime.accepted':int(clock.t*50)}.get(n,0)
     b[f['offset']:f['offset']+f['size']]=value.to_bytes(f['size'],'little')
    return list(struct.unpack('<'+'I'*(size//4),b))
  with tempfile.TemporaryDirectory() as tmp:
   args=['tool','--capture','--campaign',tmp,'--attempt','1','--stlink','FAKE']
   with patch.object(d,'Capture',Fake),patch.object(d,'time',clock),patch.object(sys,'argv',args),contextlib.redirect_stdout(io.StringIO()) as buf:
    result=d.main()
   summary=json.loads((Path(tmp)/'attempt_1/summary.json').read_text())
   self.assertEqual(result,2 if fault else 0);self.assertEqual(summary['availability_window_observed'],not fault)
   self.assertTrue(summary['first_record_preserved']);self.assertEqual(buf.getvalue().count('ACTION: K0 ONCE'),1 if initial_fault else 0)
   self.assertLess(clock.t,95)
   with patch.object(sys,'argv',args),contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):d.main()
   if fault:
    with patch.object(sys,'argv',[*args[:-4],'--attempt','2','--stlink','FAKE']),contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):d.main()
 def test_error_cannot_be_clean(self):
  s={**self.initial,'icr_state':1,'icr_fault':0};a={'snapshot':s,'live':{},'parser':{}}
  b={'snapshot':{**s,'tick':s['tick']+40000,'rx_bytes':s['rx_bytes']+100},'live':{},'parser':{}}
  self.assertFalse(d.summarize([a,b],'STOP: CLI failure')['availability_window_observed'])
 def test_clean_campaign_bounded(self):self.campaign(False)
 def test_ready_needs_no_K0(self):self.campaign(False,False)
 def test_new_parser_fault_stops_no_retry(self):self.campaign(True)
 def test_uart_C_groundtruth(self):
  # Compile codec on HOST, use its actual framing as independent decoder input.
  class Packet(ctypes.Structure):
   _fields_=[('session',ctypes.c_uint64),('bridge',ctypes.c_uint64),('hand',ctypes.c_uint64),('seq',ctypes.c_uint32),('intent',ctypes.c_uint32),('beacon',ctypes.c_uint32),('age',ctypes.c_uint16),('type',ctypes.c_uint8),('source',ctypes.c_uint8),('flags',ctypes.c_uint8),('command',ctypes.c_uint8),('state',ctypes.c_uint8)]
  self.assertEqual(u.crc16(b'123456789'),0x29b1)
  with tempfile.TemporaryDirectory() as tmp:
   tmp=Path(tmp);lib=tmp/'codec.so'
   cmd=['gcc','-shared','-fPIC','-std=c11','-O1',*[str(R/x) for x in ['firmware/common/icr/icr.c','firmware/common/protocol/protocol.c','firmware/common/protocol/cobs.c']],*[v for x in ['icr','input','protocol'] for v in ['-I',str(R/'firmware/common'/x)]],'-o',str(lib)]
   subprocess.run(cmd,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
   codec=ctypes.CDLL(str(lib));codec.icr_frame.argtypes=[ctypes.POINTER(Packet),ctypes.POINTER(ctypes.c_uint8)];codec.icr_frame.restype=ctypes.c_size_t
   p=Packet(session=123,bridge=33,hand=44,seq=18,intent=1,beacon=1000,age=2,type=2,source=1,flags=7,command=3)
   wire=(ctypes.c_uint8*49)();self.assertEqual(codec.icr_frame(ctypes.byref(p),wire),49);wire=bytes(wire)
   decoded=u.packet(wire[1:-1]);self.assertEqual(decoded['command'],3);self.assertEqual(decoded['session'],123)
   rows,counts=u.decode_stream(((i*.00009,b,True) for i,b in enumerate(wire)),'BR_TX');self.assertEqual(counts['VALID'],1)
   bad=bytearray(wire[1:-1]);bad[-1]^=1
   with self.assertRaises(ValueError):u.packet(bad)
   rows,counts=u.decode_stream([(0,0,True),(.001,2,True),(.012,0,True)],'x');self.assertEqual(counts['PARTIAL_GAP'],1)
   # Two real UART bit streams represented by SYNTHETIC host samples.
   rate=2000000;levels=bytearray([3]*int(.008*rate));start=100
   for value in wire:
    bits=[0,*[(value>>i)&1 for i in range(8)],1]
    for i,bit in enumerate(bits):
     a=round(start+i*rate/115200);b=round(start+(i+1)*rate/115200)
     for j in range(a,b):levels[j]=(levels[j]&1)|(bit<<1)
    start+=round(10*rate/115200)
   path=tmp/'fixture.sr'
   with zipfile.ZipFile(path,'w') as z:
    z.writestr('metadata','[global]\nsigrok version=0.5.2\n[device 1]\nunitsize=1\ntotal probes=8\nsamplerate=2 MHz\nprobe1=STM_TX\nprobe2=BR_TX\ncapturefile=logic-1\n');z.writestr('logic-1-1',levels)
   summary=u.summarize_sr(path,tmp/'decoded');self.assertEqual(summary['channels']['BR_TX']['VALID'],1)
 def test_bad_sr_rejected(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'bad.sr';p.write_bytes(b'bad')
   with self.assertRaises(zipfile.BadZipFile):u.summarize_sr(p,Path(t)/'out')

if __name__=='__main__':unittest.main(verbosity=2)
