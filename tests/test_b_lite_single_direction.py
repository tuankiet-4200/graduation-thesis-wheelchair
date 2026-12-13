"""Device-free tests of state-driven single-direction operator orchestration."""
from pathlib import Path
import contextlib,io,json,subprocess,sys,tempfile,unittest
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'tools'))
import b2_policy_retest as p
import b2_hardware as hw
M=R/'docs/testing/evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/final_manifest.json'

class Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.out=Path(self.tmp.name)
  self.stdout=contextlib.redirect_stdout(io.StringIO());self.stdout.__enter__();self.addCleanup(self.stdout.__exit__,None,None,None)
  self.h=p.SingleDirection('right',{})
 def ev(self,t,**kw):
  s=dict(version=0xB2000003,profile=1,initialized=1,feedback_valid=1,tick=int(t*1000)+1000,
   start_ms=0,authorized=0,drive_permit=0,pi_enabled_mask=0,icr_fault=0,faults=0,command=0,
   motion_state=0,motion_reason=0,stby=0,ccr1=0,ccr2=0,output_inhibited=1,icr_state=1,
   starts=0,generation=0,request=0,intent=0,comm_soft=0,comm_hold=0,comm_resyncs=0,comm_hard=0,
   sequence=int(t*50),rx_bytes=int(t*2900),session_hi=1,session_lo=2,stationary_ms=1000,
   duty_right=0,duty_left=0,target_right_millirpm=0,target_left_millirpm=0,monitor_reason=0)
  return dict(snapshot={**s,**kw},host_elapsed_s=t,host_utc='HOST TEST ONLY')
 def send(self,t,**kw):return self.h(self.ev(t,**kw),self.out,lambda _:self.fail('No device command allowed'))
 def ready(self):self.send(0);self.send(1)
 def armed(self):self.ready();self.send(7,intent=9)
 def running(self,t=20,**kw):
  return self.send(t,**dict(intent=9,command=4,motion_state=5,motion_reason=2,authorized=1,
   drive_permit=1,pi_enabled_mask=3,starts=1,generation=1,request=1,icr_state=2,
   target_right_millirpm=-30000,target_left_millirpm=30000,start_ms=20000,**kw))
 def test_delayed_operator_press_and_tilt_no_early_release(self):
  self.ready();self.send(6);self.send(29,intent=9)
  self.assertEqual(self.h.phase,'WAIT_GESTURE')
  self.send(30,intent=9);self.send(42,intent=9)
  self.assertFalse(any('release' in e['cue'] for e in self.h.events))
  self.running(43);self.assertEqual(self.h.phase,'WAIT_END')
  self.assertIn('RELEASE',self.h.events[-1]['text'])
 def test_five_second_neutral_preparation_then_actual_intent(self):
  self.ready();self.send(2,intent=9);self.assertEqual(self.h.phase,'WAIT_PRESS')
  self.send(6,intent=9);self.assertEqual(self.h.phase,'WAIT_GESTURE')
 def test_no_fixed_five_second_failure(self):
  self.ready();self.send(7);self.send(25);self.assertEqual(self.h.phase,'WAIT_PRESS')
 def test_operator_window_deadlines(self):
  for phase,t in [('ready',31),('press',32),('gesture',23)]:
   with self.subTest(phase=phase):
    self.h=p.SingleDirection('right',{})
    if phase=='ready':self.send(0,icr_state=0)
    elif phase=='press':self.ready()
    else:self.armed()
    with self.assertRaisesRegex(RuntimeError,'expired'):self.send(t,intent=9 if phase=='gesture' else 0,icr_state=0 if phase=='ready' else 1)
 def test_intent_requires_rx_sequence_and_same_session(self):
  for edits in [dict(rx_bytes=2900),dict(sequence=50),dict(session_lo=99)]:
   with self.subTest(edits=edits):
    self.h=p.SingleDirection('right',{});self.ready()
    if 'session_lo' in edits:
     with self.assertRaisesRegex(RuntimeError,'Session changed'):self.send(7,intent=9,**edits)
    else:self.send(7,intent=9,**edits);self.assertEqual(self.h.phase,'WAIT_PRESS')
 def test_initial_cached_intent_running_or_wrong_profile_rejected(self):
  for edits in [dict(intent=9),dict(authorized=1,drive_permit=1,pi_enabled_mask=3),dict(profile=2),dict(stby=1)]:
   with self.subTest(edits=edits),self.assertRaises(RuntimeError):p.SingleDirection('right',{})(self.ev(0,**edits),self.out,None)
 def test_k0_only_once_for_existing_recoverable_hardfault(self):
  self.send(0,icr_state=3,icr_fault=4,faults=8)
  self.send(1,icr_state=3,icr_fault=4,faults=8)
  self.send(2,icr_state=3,icr_fault=4,faults=8)
  self.assertEqual(sum('K0 ONCE' in e['text'] for e in self.h.events),1)
  self.send(3,session_lo=3);self.send(4,session_lo=3)
  self.assertEqual(self.h.phase,'WAIT_PRESS')
 def test_ready_never_requests_k0(self):
  self.ready();self.assertFalse(any('K0 ONCE' in e['text'] for e in self.h.events))
 def test_reset_only_fault_or_new_hardfault_no_retry(self):
  for edits in [dict(icr_fault=3),dict(icr_fault=4,faults=1),dict(icr_fault=4,faults=32),dict(icr_fault=4,faults=64)]:
   with self.subTest(edits=edits),self.assertRaises(RuntimeError):p.SingleDirection('right',{})(self.ev(0,**edits),self.out,None)
  self.armed()
  with self.assertRaises(RuntimeError):self.send(8,icr_fault=2)
 def test_two_soft_retries_same_direction_fresh_cycle(self):
  self.armed()
  self.send(8,comm_soft=1,comm_hold=1,session_lo=3)
  self.send(9,comm_soft=1,comm_hold=1,session_lo=3)
  self.assertEqual(self.h.retries,1);self.assertIsNone(self.h.intent_ref)
  self.send(10,comm_soft=1,session_lo=3);self.send(16,comm_soft=1,session_lo=3,intent=10)
  self.assertEqual(self.h.phase,'WAIT_GESTURE')
  self.send(17,comm_soft=2,comm_hold=1,session_lo=4)
  self.assertEqual(self.h.retries,2)
  with self.assertRaisesRegex(RuntimeError,'exhausted'):self.send(18,comm_soft=3,comm_hold=1,session_lo=5)
  self.assertFalse(any('K0 ONCE' in e['text'] for e in self.h.events))
 def test_soft_requires_actual_revocation_and_no_start(self):
  for edits in [dict(authorized=1,drive_permit=1,pi_enabled_mask=3),dict(starts=1,generation=1)]:
   with self.subTest(edits=edits):
    self.h=p.SingleDirection('right',{});self.armed()
    with self.assertRaises(RuntimeError):self.send(8,comm_soft=1,comm_hold=1,**edits)
 def test_each_direction_correct_coherent_start_targets(self):
  for name,(cmd,right,left,label) in p.DIRECTIONS.items():
   with self.subTest(name=name):
    self.h=p.SingleDirection(name,{});self.armed()
    self.send(8,intent=9,command=cmd,motion_state=cmd+1,motion_reason=2,authorized=1,drive_permit=1,
     pi_enabled_mask=3,starts=1,generation=1,request=1,icr_state=2,target_right_millirpm=right,target_left_millirpm=left)
    self.assertTrue(self.h.proof);self.assertEqual(self.h.case,name)
 def test_start_or_cue_alone_not_pass_wrong_target_generation_reason(self):
  base=dict(intent=9,command=4,motion_state=5,motion_reason=2,authorized=1,drive_permit=1,
   pi_enabled_mask=3,starts=1,generation=1,request=1,icr_state=2,target_right_millirpm=-30000,target_left_millirpm=30000)
  for edit in [dict(command=1),dict(target_right_millirpm=30000),dict(generation=2),dict(request=0),dict(motion_reason=0),dict(motion_state=4),dict(intent=10)]:
   with self.subTest(edit=edit):
    self.h=p.SingleDirection('right',{});self.armed()
    with self.assertRaises(RuntimeError):self.send(8,**{**base,**edit})
    self.assertIsNone(self.h.proof)
 def test_expected_startup_monitor_ending_is_mapping_only_no_k0(self):
  self.armed();self.running()
  end=dict(starts=1,generation=1,request=1,start_ms=20000,icr_state=3,icr_fault=4,faults=8,monitor_reason=1)
  self.send(21,**end);self.assertIs(self.send(22,**end),False)
  self.assertEqual(self.h.phase,'DONE');self.assertIsNotNone(self.h.ending)
  self.assertIn('not a STOP test',self.h.events[-1]['text'])
  self.assertFalse(any('K0 ONCE' in e['text'] for e in self.h.events))
 def test_unsafe_ending_new_start_unexpected_fault_or_reset_stops(self):
  for edits in [dict(starts=2,generation=2),dict(starts=1,generation=1,icr_fault=2),dict(starts=0,generation=0)]:
   with self.subTest(edits=edits):
    self.h=p.SingleDirection('right',{});self.armed();self.running()
    with self.assertRaises(RuntimeError):self.send(21,**edits)
 def test_retired_timeline_rejected_without_process(self):
  with patch.object(sys,'argv',['helper','--case','hand-functional']),patch.object(p,'load',side_effect=AssertionError('No artifact/device operation')),contextlib.redirect_stderr(io.StringIO()):
   with self.assertRaises(SystemExit):p.main()
 def test_cli_selects_bounded_single_handler_and_preserves_manifest(self):
  v=p.load(M)
  def capture(h):
   self.assertIsInstance(h,p.SingleDirection);self.assertEqual(h.case,'right')
   self.assertEqual(sys.argv[sys.argv.index('--seconds')+1],'270')
   self.assertEqual(sys.argv[sys.argv.index('--manifest')+1],str(M))
   self.assertNotIn('-rst',sys.argv);h.phase='DONE'
  with patch.object(sys,'argv',['helper','--case','right','--manifest',str(M),'--session',str(self.out)]),patch.object(hw,'main',side_effect=capture),patch.object(subprocess,'run',side_effect=AssertionError('No hardware')):
   p.main()
  a=json.loads(next(self.out.glob('right_*/assessment.json')).read_text())
  self.assertEqual(a['single_direction']['phase'],'DONE');self.assertEqual(a['minimum_neutral_press_s'],5)
 def test_incomplete_capture_not_success(self):
  with patch.object(sys,'argv',['helper','--case','right','--manifest',str(M),'--session',str(self.out)]),patch.object(hw,'main',return_value=None),patch.object(subprocess,'run',side_effect=AssertionError('No hardware')):
   with self.assertRaises(SystemExit):p.main()

class CaptureCompletionTests(unittest.TestCase):
 def test_false_handler_completes_after_saved_snapshot_no_reset(self):
  v=p.load(M);rec=v['profiles']['vmoff'];layout=rec['snapshot'];addr=layout['addresses'];request=0;calls=[]
  def dump(address,words):return (hex(address)+': '+' '.join(f'{w:08X}' for w in words)+'\n').encode()
  with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
   def fake_run(argv,**kwargs):
    nonlocal request
    calls.append(argv);self.assertNotIn('-rst',argv);self.assertNotIn('-d',argv)
    if '-u' in argv:
     i=argv.index('-u');Path(argv[i+3]).write_bytes((R/next(x['path'] for x in rec['artifacts'] if x['path'].endswith('.bin'))).read_bytes());data=b'OK'
    elif '-w32' in argv:request=int(argv[-1],16);data=b'OK'
    elif int(argv[-2],16)==addr['g_b2_snapshot_request']:data=dump(addr['g_b2_snapshot_request'],[request])
    else:
     s=dict(version=0xB2000003,profile=1,output_inhibited=1,ack=request)
     data=dump(addr['g_b2_snapshot'],[s.get(name,0) for kind,name in layout['fields']])
    return subprocess.CompletedProcess(argv,0,data)
   with patch.object(sys,'argv',['hardware','--capture','--phase','vmoff','--manifest',str(M),'--session',tmp,'--stlink','MOCK ONLY','--seconds','10','--quiet']),patch.object(hw.subprocess,'run',side_effect=fake_run):
    hw.main(lambda *args:False)
   manifest=json.loads(next(Path(tmp).glob('capture_*/manifest.json')).read_text())
   self.assertEqual(manifest['samples'],1);self.assertTrue(manifest['status'].startswith('CAPTURE COMPLETE'))
   self.assertEqual(len(calls),4)
if __name__=='__main__':unittest.main(verbosity=2)
