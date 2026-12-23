"""Exact Hand-only continuation, real SDK writer with mock flash and USB only."""
from pathlib import Path
import contextlib,hashlib,importlib.util,io,json,sys,tempfile,unittest
from unittest.mock import patch
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import continue_m11_mode_hand as m
spec=importlib.util.spec_from_file_location('hand_chunk_fixture',R/'tests/hand_final/test_recal_deployment.py')
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
class Chip(old.Chip):
 def read_flash(self,address,size,progress_fn=None):
  assert self.IS_STUB and size==4096 and address%4096==0
  phase=self.hw.phase;self.hw.calls.append((phase,address,size));self.hw.reads+=1
  if self.case=='before_transport' and phase=='before_span' and address==0x3000:raise RuntimeError('Corrupt data, expected 0x1000 bytes but received 0x10 bytes')
  if self.case=='after_transport' and phase=='after_span' and address==0x3000:raise RuntimeError('Corrupt data, expected 0x1000 bytes but received 0x10 bytes')
  data=bytes(self.hw.flash[address:address+size])
  if self.case=='neighbor' and phase=='after_span' and address==0:return bytes([data[0]^1])+data[1:]
  return data
class Hardware(m.Hardware):
 def __init__(self,stage,image,resume,case):
  super().__init__(stage,image,resume);self.case=case;self.trace=[];self.calls=[];self.connections=0;self.reads=0
  self.candidate=(R/image['path']).read_bytes();self.end=(0x10000+len(self.candidate)+4095)//4096*4096
  self.flash=bytearray(b'\xa5'*(self.end+4096));self.flash[0x10000:0x10000+len(self.candidate)]=self.candidate
  self.dirty=[0x10000,0x21000,self.end-4096]
  for addr in self.dirty:self.flash[addr+10]^=0x55
  self.before=bytes(self.flash)
 def preflight(self):return dict(mock_only=True,Hand_MAC=m.d.MAC['hand'])
 def connect(self):self.connections+=1;return Chip(self)
 def read_region(self,chip,address,size,path):
  self.phase=path.parent.name;return super().read_region(chip,address,size,path)
class Tests(unittest.TestCase):
 def setUp(self):
  self.td=tempfile.TemporaryDirectory(dir=R/'.m11-deps');self.addCleanup(self.td.cleanup);self.base=Path(self.td.name)
 def invoke(self,name,case='normal',resume=None,fail=False):
  p=self.base/name;made=[]
  def factory(stage,image,records):h=Hardware(stage,image,records,case);made.append(h);return h
  cmd=['deploy','--session',str(p)]+(['--resume-from',str(resume)] if resume else [])
  with patch('serial.Serial',side_effect=AssertionError('No actual hardware')),patch.object(m.mode.paired,'Hardware',side_effect=AssertionError('NO STM32/BRIDGE IO')),contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
   if fail:
    with self.assertRaises(RuntimeError):m.main(cmd,hw_factory=factory,prompt=lambda _:'')
   else:self.assertEqual(m.main(cmd,hw_factory=factory,prompt=lambda _:''),0)
  return p,made[0] if made else None
 def test_exact_complete_hand_only_full_sha_neighbors_and_no_reflash_other_boards(self):
  p,h=self.invoke('normal');self.assertTrue(m.acceptance(p,m.inputs(),True))
  self.assertEqual([x[1] for x in h.trace if x[0]=='erase'],h.dirty)
  self.assertEqual(h.flash[:0x10000]+h.flash[0x10000+len(h.candidate):],h.before[:0x10000]+h.before[0x10000+len(h.candidate):])
  self.assertIn(('app_reset',),h.trace);self.assertTrue(all(n==4096 for _,_,n in h.calls))
  with self.assertRaisesRegex(RuntimeError,'Fresh continuation'):m.main(['deploy','--session',str(p)],hw_factory=lambda *_:self.fail('No retry'))
 def test_read_transport_failure_saves_only_completed_chunks_no_writes(self):
  p,h=self.invoke('interrupted','before_transport',fail=True)
  self.assertEqual(len(list((p/'hand_stage/hand/regions/before_span').glob('*.json'))),3)
  self.assertFalse(any(t[0]=='erase' for t in h.trace));self.assertNotIn(('app_reset',),h.trace)
  self.assertFalse(m.d.load(p/'hand_stage/hand/result.json')['write_may_have_occurred']);self.assertTrue((p/'ABORT.json').exists())
  q,k=self.invoke('resumed',resume=p)
  self.assertEqual([a for phase,a,_ in k.calls if phase=='before_span'][:1],[0x3000])
  self.assertTrue(m.acceptance(q,m.inputs(),True));self.assertEqual(k.connections,2)
 def test_cache_tamper_or_geometry_rejected_before_IO(self):
  for case in ['bytes','address','candidate','mock']:
   with self.subTest(case=case):
    p,h=self.invoke('cache_'+case,'before_transport',fail=True);folder=p/'hand_stage/hand/regions/before_span';f=next(folder.glob('*.json'));v=m.d.load(f)
    if case=='bytes':f.with_suffix('.bin').write_bytes(b'wrong')
    elif case=='address':v['address']=17;m.d.save(f,v)
    elif case=='candidate':v['image_sha256']='bad';m.d.save(f,v)
    else:
     with self.assertRaisesRegex(RuntimeError,'provenance'):m.cache_records(p,m.inputs()['hand'],h.end+4096)
     continue
    with self.assertRaises(RuntimeError):m.cache_records(p,m.inputs()['hand'],h.end+4096,True)
 def test_wrong_mac_no_read_erase_or_reset(self):
  p,h=self.invoke('wrong','wrong_mac',fail=True);self.assertFalse(h.calls);self.assertFalse(any(t[0]=='erase' for t in h.trace));self.assertNotIn(('app_reset',),h.trace)
 def test_after_failure_keeps_progress_never_reuses_prewrite_flash_as_current(self):
  p,h=self.invoke('after','after_transport',fail=True);self.assertTrue(m.d.load(p/'hand_stage/hand/result.json')['write_may_have_occurred'])
  self.assertEqual(len(list((p/'hand_stage/hand/regions/after_span').glob('*.json'))),3);self.assertNotIn(('app_reset',),h.trace)
  with self.assertRaisesRegex(RuntimeError,'pre-write'):m.cache_records(p,m.inputs()['hand'],h.end+4096,True)
 def test_preservation_mismatch_or_no_authorization_never_counts_as_pass(self):
  p,h=self.invoke('neighbor','neighbor',fail=True);self.assertFalse((p/'acceptance.json').exists());self.assertNotIn(('app_reset',),h.trace)
  q=self.base/'denied'
  with contextlib.redirect_stdout(io.StringIO()),self.assertRaisesRegex(RuntimeError,'authorization'):m.main(['deploy','--session',str(q)],prompt=lambda _:'NO')
  self.assertFalse(q.exists())
 def test_plan_no_device_access_and_source_ABORТ_retained(self):
  with patch.object(m.Hardware,'preflight',side_effect=AssertionError('No USB')),patch('serial.Serial',side_effect=AssertionError('No serial')),contextlib.redirect_stdout(io.StringIO()):self.assertEqual(m.main(['plan']),0)
  self.assertTrue((m.SOURCE/'ABORT.json').exists());self.assertTrue((m.SOURCE/'hand_stage/ABORT.json').exists())
 def test_installed_parser_still_rejects_early_16byte_packet(self):
  from collections import deque
  from esptool.loader import ESPLoader
  from esptool.util import FatalError
  payload=b'A'*4096
  class Wire:
   IS_STUB=True;FLASH_SECTOR_SIZE=4096;ESP_READ_FLASH=0xd2
   def __init__(self,frames):self.frames=deque(frames);self.acks=[]
   def check_command(self,*args):pass
   def read(self):return self.frames.popleft()
   def write(self,data):self.acks.append(data)
  w=Wire([payload,hashlib.md5(payload).digest()])
  self.assertEqual(ESPLoader.read_flash(w,0,4096),payload)
  with self.assertRaises(FatalError):ESPLoader.read_flash(Wire([payload,b'X'*16]),0,8192)
  with self.assertRaises(FatalError):ESPLoader.read_flash(Wire([payload,b'X'*16]),0,4096)
if __name__=='__main__':unittest.main()
