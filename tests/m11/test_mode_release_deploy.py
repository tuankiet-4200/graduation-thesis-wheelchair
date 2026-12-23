"""Exact mode-release deployment entrypoint, fake USB/SWD/ROM only."""
from pathlib import Path
import contextlib,importlib.util,io,sys,tempfile,unittest,json
from unittest.mock import patch
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import deploy_m11_mode_release as m

def fixture(name,rel):
 s=importlib.util.spec_from_file_location(name,R/rel);v=importlib.util.module_from_spec(s);s.loader.exec_module(v);return v
old=fixture('mode_retained_deploy','tests/hand_final/test_deployment_preparation.py')
hand=fixture('mode_retained_sector','tests/hand_final/test_recal_deployment.py')
class Tests(unittest.TestCase):
 def invoke(self,case='normal',hand_case='normal'):
  td=tempfile.TemporaryDirectory(dir=R/'.m11-deps');self.addCleanup(td.cleanup);p=Path(td.name)/'deploy';called=[];h=old.Hardware(p,case)
  def runner(parent,image,prompt):
   called.append('hand');stage=parent/'hand_stage'
   with patch.object(hand.x,'inputs',return_value=({'rollback':image},image)):hw=hand.Hardware(hand_case)
   hw.image=image;hw.candidate=(R/image['path']).read_bytes();hw.end=(0x10000+len(hw.candidate)+4095)//4096*4096
   hw.flash=bytearray(b'\xa5'*(hw.end+4096));hw.flash[0x10000:0x10000+len(hw.candidate)]=hw.candidate
   hw.dirty=[0x10000,0x21000,hw.end-4096]
   for addr in hw.dirty:hw.flash[addr+10]^=0x55
   hw.before=bytes(hw.flash)
   def hardware(_):return hw
   with patch.object(m.hand_sector,'sdk',return_value={}),patch.object(m.hand_connection,'Hardware',hardware):
    code=m.main(['hand','--cap',str(m.d.load(parent/'pins.json')['cap']),'--session',str(parent)],prompt=prompt)
   called.append(hw);return code
  with patch('serial.Serial',side_effect=AssertionError('NO HARDWARE')),contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
   if case=='normal' and hand_case=='normal':self.assertEqual(m.main(['deploy','--session',str(p)],hw_factory=lambda _:h,hand_runner=runner,prompt=lambda _:''),0)
   else:
    with self.assertRaises(RuntimeError):m.main(['deploy','--session',str(p)],hw_factory=lambda _:h,hand_runner=runner,prompt=lambda _:'')
  return p,h,called
 def test_exact_order_sector_preservation_and_full_identity(self):
  p,h,c=self.invoke();a=m.accepted(p,m.inputs(),True);self.assertEqual(a['cap'],30);self.assertTrue(a['mock_only'])
  events=[json.loads(line) for f in p.glob('mock_*.jsonl') for line in f.read_text().splitlines()]
  operations=[e['op'] for e in events];self.assertLess(operations.index('CubeProgrammer'),operations.index('ROM_connect_once'))
  self.assertEqual(c[0],'hand');hw=c[1];self.assertEqual(hw.flash[:0x10000]+hw.flash[0x10000+len(hw.candidate):],hw.before[:0x10000]+hw.before[0x10000+len(hw.candidate):])
  with patch.object(m.paired,'Hardware',side_effect=AssertionError('No retry')):
   with self.assertRaisesRegex(RuntimeError,'Fresh deployment'):m.main(['deploy','--session',str(p)])
 def test_STM_UID_or_readback_failure_never_reaches_Bridge_or_Hand(self):
  for case in ['wrong_uid','stm_readback_mismatch']:
   p,h,c=self.invoke(case);self.assertFalse(c);self.assertTrue((p/'ABORT.json').exists());self.assertFalse((p/'bridge/write.once').exists())
 def test_Bridge_MAC_or_readback_failure_blocks_Hand(self):
  for case in ['wrong_mac','short_read']:
   p,h,c=self.invoke(case);self.assertFalse(c);self.assertTrue((p/'ABORT.json').exists());self.assertFalse((p/'acceptance.json').exists())
 def test_Hand_failure_does_not_reset_or_get_acceptance(self):
  p,h,c=self.invoke(hand_case='write_fail');self.assertTrue((p/'ABORT.json').exists());self.assertFalse((p/'acceptance.json').exists())
 def test_plan_file_only_and_input_rejection_before_device(self):
  with patch.object(m.paired,'Hardware',side_effect=AssertionError('No IO')),patch.object(m.subprocess,'run',return_value=type('Q',(),{'returncode':0})()),contextlib.redirect_stdout(io.StringIO()):self.assertEqual(m.main(['plan']),0)
  p=R/'.m11-deps/unused_mode_denied';self.assertFalse(p.exists())
  with patch.object(m.paired,'Hardware',side_effect=AssertionError('No IO')),contextlib.redirect_stdout(io.StringIO()),self.assertRaisesRegex(RuntimeError,'authorization'):m.main(['deploy','--session',str(p)],prompt=lambda _:'NO')
 def test_STM_only_requires_new_paired_receipt(self):
  p=R/'.m11-deps/unused_mode_stm';self.assertFalse(p.exists())
  with patch.object(m.paired,'Hardware',side_effect=AssertionError('No IO')),self.assertRaisesRegex(RuntimeError,'prior new paired'):m.main(['deploy','--boards','stm32','--cap','40','--session',str(p)])
 def test_cap40_continuation_accesses_STM32_only(self):
  prior,h,c=self.invoke();p=prior.parent/'cap40';hw=old.Hardware(p)
  with patch('serial.Serial',side_effect=AssertionError('No ESP IO')),contextlib.redirect_stdout(io.StringIO()):
   self.assertEqual(m.main(['deploy','--boards','stm32','--cap','40','--session',str(p),'--prior-session',str(prior)],hw_factory=lambda _:hw,prompt=lambda _:''),0)
  self.assertEqual(m.d.load(p/'result.json')['roles'],['stm32'])
  events=[json.loads(line) for f in p.glob('mock_*.jsonl') for line in f.read_text().splitlines()];self.assertFalse(any(e['op']=='ROM_connect_once' for e in events))
if __name__=='__main__':unittest.main()
