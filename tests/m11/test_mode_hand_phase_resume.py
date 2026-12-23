"""Real phase orchestration/SDK writer, synthetic Hand flash; no hardware."""
import contextlib,hashlib,importlib.util,io,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import resume_m11_hand_phase as m
spec=importlib.util.spec_from_file_location('phase_hand_fixture',R/'tests/m11/test_mode_hand_continuation.py');f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f)
class Chip(f.Chip):
 def read_flash(self,address,size,progress_fn=None):
  if self.case=='after_second_error' and self.hw.phase=='after_span' and address==0x14000:raise RuntimeError('Read more than expected')
  return super().read_flash(address,size,progress_fn)
class Hardware(m.Hardware):
 def __init__(self,stage,image,resume,case='normal',physical=None,readonly=False):
  super().__init__(stage,image,resume);self.case=case;self.readonly=readonly;self.trace=[];self.calls=[];self.connections=0;self.reads=0
  self.candidate=(R/image['path']).read_bytes();self.end=(0x10000+len(self.candidate)+4095)//4096*4096
  self.flash=bytearray(physical) if physical else bytearray(b'\xa5'*(self.end+4096))
  if physical is None:
   self.flash[0x10000:0x10000+len(self.candidate)]=self.candidate
   for a,(p,v) in resume.items():self.flash[a:a+4096]=p.read_bytes()
   self.flash[self.end-10]^=0x55
  self.before=bytes(self.flash)
 def preflight(self):return dict(mock_only=True)
 def fresh_rom(self):self.connections+=1;return Chip(self)
 def write_sector(self,*a,**k):
  if self.readonly:raise AssertionError('POST MUST NEVER WRITE')
  return super().write_sector(*a,**k)
class Tests(unittest.TestCase):
 def setUp(self):
  self.td=tempfile.TemporaryDirectory(dir=R/'.m11-deps');self.addCleanup(self.td.cleanup);self.root=Path(self.td.name)
 def invoke(self,name,source=None,case='normal',physical=None,readonly=False,fail=False):
  p=self.root/name;made=[]
  def factory(stage,image,records):h=Hardware(stage,image,records,case,physical,readonly);made.append(h);return h
  args=['deploy','--session',str(p)]+(['--resume-from',str(source)] if source else [])
  with patch('serial.Serial',side_effect=AssertionError('No hardware')),patch.object(m.old.mode.paired,'Hardware',side_effect=AssertionError('NO STM32/BRIDGE')),contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
   if fail:
    with self.assertRaises(RuntimeError):m.main(args,hw_factory=factory,prompt=lambda _:'')
   else:self.assertEqual(m.main(args,hw_factory=factory,prompt=lambda _:''),0)
  return p,made[0] if made else None
 def test_110_union_prewrite_skipped_both_phases_group16_and_full_identity(self):
  p,h=self.invoke('complete');before=[a for phase,a,n in h.calls if phase=='before_span']
  self.assertEqual(before[0],0x6e000);self.assertEqual(len(before),99);self.assertTrue(all(a>=0x6e000 for a in before));self.assertEqual(h.group_reconnects,19)
  self.assertTrue(m.old.acceptance(p,m.old.inputs(),True));self.assertEqual(h.flash[:0x10000]+h.flash[0x10000+len(h.candidate):],h.before[:0x10000]+h.before[0x10000+len(h.candidate):])
 def test_postwrite_failure_then_two_verification_resumes_never_write_again(self):
  source,h=self.invoke('after_error',case='after_transport',fail=True);self.assertTrue(m.d.load(source/'hand_stage/hand/result.json')['write_may_have_occurred'])
  p,k=self.invoke('readonly_error',source,case='after_second_error',physical=h.flash,readonly=True,fail=True)
  self.assertFalse(any(x[0]=='erase' for x in k.trace));self.assertNotIn(('app_reset',),k.trace)
  self.assertEqual([a for phase,a,n in k.calls if phase=='after_span'][0],0x3000)
  q,j=self.invoke('readonly_done',p,physical=h.flash,readonly=True)
  self.assertTrue(m.old.acceptance(q,m.old.inputs(),True));self.assertFalse(any(x[0]=='erase' for x in j.trace));self.assertIn(('app_reset',),j.trace)
  reads=[a for phase,a,n in j.calls if phase=='after_span'];self.assertEqual(reads[0],0x14000);self.assertFalse(any(phase=='before_span' for phase,a,n in j.calls))
 def test_incomplete_sector_proofs_block_post_resume_before_IO(self):
  p,h=self.invoke('badproof',case='after_transport',fail=True);state=m.d.load(p/'hand_stage/hand/result.json');state['written_sectors'].pop();m.d.save(p/'hand_stage/hand/result.json',state)
  with self.assertRaisesRegex(RuntimeError,'Incomplete/duplicate'):m.load_resume(p,m.old.inputs()['hand'],856064,True)
 def test_known_postwrite_byte_mismatch_blocks_no_repair(self):
  p,h=self.invoke('badbytes',case='after_transport',fail=True);folder=p/'hand_stage/hand/regions/after_span';q=next(folder.glob('*.json'));v=m.d.load(q);data=bytearray(q.with_suffix('.bin').read_bytes());data[0]^=1;q.with_suffix('.bin').write_bytes(data);v['sha256']=hashlib.sha256(data).hexdigest();m.d.save(q,v)
  with self.assertRaisesRegex(RuntimeError,'byte mismatch'):m.load_resume(p,m.old.inputs()['hand'],856064,True)
 def test_source110_and_parser_contract_no_devices(self):
  m.history();image=m.old.inputs()['hand'];ctx=m.load_resume(m.SOURCE,image,856064);self.assertEqual(len(ctx['records']),110);self.assertEqual(sorted(ctx['records']),list(range(0,0x6e000,4096)))
  with patch('serial.Serial',side_effect=AssertionError('No hardware')),contextlib.redirect_stdout(io.StringIO()):self.assertEqual(m.main(['plan']),0)
  m.old.mode.hand_sector.sdk()
  from esptool.loader import ESPLoader
  from esptool.util import FatalError
  class Wire:
   IS_STUB=True;FLASH_SECTOR_SIZE=4096;ESP_READ_FLASH=0xd2
   def check_command(self,*args):pass
   def read(self):return b'A'*8192
   def write(self,*args):pass
  with self.assertRaisesRegex(FatalError,'Read more than expected'):ESPLoader.read_flash(Wire(),0,4096)
if __name__=='__main__':unittest.main()
