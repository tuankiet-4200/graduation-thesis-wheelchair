"""Session04 durable prefix +actual sector driver; only mock Hand transport."""
import contextlib,hashlib,importlib.util,io,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import resume_m11_mode_hand as m
spec=importlib.util.spec_from_file_location('retained_hand_regions',R/'tests/m11/test_mode_hand_continuation.py')
f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f)
class Hardware(m.Hardware):
 def __init__(self,stage,image,resume,case):
  super().__init__(stage,image,resume);self.case=case;self.trace=[];self.calls=[];self.connections=0;self.reads=0
  self.candidate=(R/image['path']).read_bytes();self.end=(0x10000+len(self.candidate)+4095)//4096*4096
  self.flash=bytearray(b'\xa5'*(self.end+4096));self.flash[0x10000:0x10000+len(self.candidate)]=self.candidate
  for address,(p,v) in resume.items():self.flash[address:address+v['bytes']]=p.read_bytes()
  self.flash[self.end-10]^=0x55;self.before=bytes(self.flash)
 def preflight(self):return dict(mock_only=True)
 def fresh_rom(self):
  self.connections+=1;c=f.Chip(self)
  if self.case=='wrong_group_mac' and self.connections==2:c.case='wrong_mac'
  return c
class Tests(unittest.TestCase):
 def setUp(self):
  self.td=tempfile.TemporaryDirectory(dir=R/'.m11-deps');self.addCleanup(self.td.cleanup);self.base=Path(self.td.name)
 def invoke(self,case='normal',fail=False):
  p=self.base/case;made=[]
  def factory(stage,image,records):h=Hardware(stage,image,records,case);made.append(h);return h
  with patch('serial.Serial',side_effect=AssertionError('No hardware')),patch.object(m.old.mode.paired,'Hardware',side_effect=AssertionError('NO STM/BRIDGE')),contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
   if fail:
    with self.assertRaises(RuntimeError):m.main(['deploy','--session',str(p)],hw_factory=factory,prompt=lambda _:'')
   else:self.assertEqual(m.main(['deploy','--session',str(p)],hw_factory=factory,prompt=lambda _:''),0)
  return p,made[0]
 def test_exact_resume_skips83_regions_planned_groups_full_SHA_and_neighbors(self):
  p,h=self.invoke();before=[a for phase,a,n in h.calls if phase=='before_span'];self.assertEqual(before[0],0x53000)
  self.assertEqual(len(before),126);self.assertTrue(all(a>=0x53000 for a in before));self.assertEqual(h.group_reconnects,4)
  self.assertTrue(m.old.acceptance(p,m.old.inputs(),True));self.assertEqual(h.flash[:0x10000]+h.flash[0x10000+len(h.candidate):],h.before[:0x10000]+h.before[0x10000+len(h.candidate):])
  self.assertIn(('app_reset',),h.trace);self.assertIsNot(m.old.Hardware,m.Hardware) # real class restored
  with self.assertRaisesRegex(RuntimeError,'Fresh continuation'):m.main(['deploy','--session',str(p)],hw_factory=lambda *_:self.fail('No repeated IO'))
 def test_group_MAC_failure_stops_before_next_region_without_writes_or_retry(self):
  p,h=self.invoke('wrong_group_mac',True);before=[a for phase,a,n in h.calls if phase=='before_span'];self.assertEqual(len(before),64)
  self.assertEqual(h.connections,2);self.assertFalse(any(x[0]=='erase' for x in h.trace));self.assertNotIn(('app_reset',),h.trace)
  self.assertTrue((p/'ABORT.json').exists());self.assertEqual(len(list((p/'hand_stage/hand/regions/before_span').glob('*.json'))),83+64)
 def test_sdk_oversized_packet_is_still_an_error(self):
  m.old.mode.hand_sector.sdk()
  from esptool.loader import ESPLoader
  from esptool.util import FatalError
  class Wire:
   IS_STUB=True;FLASH_SECTOR_SIZE=4096;ESP_READ_FLASH=0xd2
   def check_command(self,*args):pass
   def read(self):return b'A'*8192
   def write(self,data):pass
  with self.assertRaisesRegex(FatalError,'Read more than expected'):ESPLoader.read_flash(Wire(),0,4096)
 def test_actual83_receipts_and_plan_device_free(self):
  image=m.old.inputs()['hand'];records=m.validate_resume(m.SOURCE,image,856064)
  self.assertEqual(len(records),83);self.assertEqual(sorted(records),list(range(0,0x53000,4096)))
  with patch('serial.Serial',side_effect=AssertionError('No IO')),patch.object(m.Hardware,'preflight',side_effect=AssertionError('No USB')),contextlib.redirect_stdout(io.StringIO()):self.assertEqual(m.main(['plan']),0)
if __name__=='__main__':unittest.main()
