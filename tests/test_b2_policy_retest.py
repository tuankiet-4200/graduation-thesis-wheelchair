"""Host-only operator tooling tests. No serial/ST-LINK commands executed."""
from pathlib import Path
import contextlib,io,json,subprocess,sys,tempfile,unittest
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'tools'))
import b2_policy_retest as p
import b2_hardware as hw
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.v=p.load()
  cls.image=next(x for x in cls.v['profiles']['vmoff']['artifacts'] if x['path'].endswith('.bin'))
 def snap(self,**kw):
  a=dict(version=0xB2000003,profile=1,tick=1000,start_ms=900,authorized=0,drive_permit=0,pi_enabled_mask=0,icr_fault=0,faults=0,command=0,motion_state=0,stby=0,ccr1=0,ccr2=0,output_inhibited=1,icr_state=1,starts=0,intent=0,comm_soft=0,monitor_state=0,comm_hold=0,sequence=0,rx_bytes=0,session_hi=1,session_lo=2,generation=0)
  return {**a,**kw}
 def ev(self,t,**kw):return dict(snapshot=self.snap(**{'sequence':int(t*50),'rx_bytes':int(t*2900),**kw}),host_elapsed_s=t,host_utc='HOST FIXTURE',sample_delay_bound_s=.05)
 def test_local_hashes_no_device(self):
  with patch.object(p.subprocess,'run',side_effect=AssertionError('No process')):self.assertTrue(p.load())
 def test_reset_guard(self):
  a=self.snap(authorized=1,drive_permit=1,pi_enabled_mask=3,command=1,motion_state=2)
  self.assertTrue(p.eligible_reset(a))
  for edit in [dict(tick=1100),dict(stby=1),dict(ccr1=1),dict(profile=2),dict(icr_fault=2),dict(drive_permit=0),dict(command=4)]:self.assertFalse(p.eligible_reset({**a,**edit}))
 def test_schema_mismatch_rejected(self):
  with tempfile.TemporaryDirectory() as tmp:
   v=json.loads(json.dumps(self.v));v['profiles']['vmoff']['snapshot']['words']=87
   path=Path(tmp)/'bad.json';path.write_text(json.dumps(v))
   with self.assertRaises(AssertionError):p.load(path)
 def test_explicit_manifest_forwarded_to_capture_and_evidence(self):
  with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
   root=Path(tmp);manifest=root/'candidate.json';manifest.write_text('{}\n');session=root/'session'
   def capture(handler):
    self.assertEqual(sys.argv[sys.argv.index('--manifest')+1],str(manifest))
   with patch.object(sys,'argv',['b2_policy_retest','--case','baseline','--manifest',str(manifest),'--session',str(session)]),patch.object(p,'load',return_value=self.v) as load,patch.object(p.hw,'main',side_effect=capture),patch.object(p.subprocess,'run',side_effect=AssertionError('No device')):
    p.main();load.assert_called_once_with(manifest)
   saved=json.loads(next(session.glob('baseline_*/operator_manifest.json')).read_text());self.assertEqual(saved['manifest_sha256'],hw.sha(manifest))
 def test_old_running_or_stale_sample_cannot_reset(self):
  with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
   out=Path(tmp);ops=[];h=p.Operator('stm32-reset',self.image)
   h(self.ev(0,authorized=1,drive_permit=1,pi_enabled_mask=3,command=1,motion_state=2),out,ops.append)
   self.assertFalse(ops)
   h=p.Operator('stm32-reset',self.image)
   for e in [self.ev(0),self.ev(5),self.ev(10,intent=1)]:h(e,out,ops.append)
   stale=self.ev(10.2,intent=1,authorized=1,drive_permit=1,pi_enabled_mask=3,command=1,motion_state=2,starts=1)
   stale['sample_delay_bound_s']=.5;h(stale,out,ops.append);self.assertFalse(ops)
 def test_stm_reset_once_only_explicit_case(self):
  with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
   out=Path(tmp);ops=[]
   def run(args):
    ops.append(args)
    if args[0]=='-u':Path(args[3]).write_bytes((R/self.image['path']).read_bytes())
   h=p.Operator('stm32-reset',self.image)
   for e in [self.ev(0),self.ev(2),self.ev(5),self.ev(10,intent=1),self.ev(10.2,intent=1,authorized=1,drive_permit=1,pi_enabled_mask=3,command=1,motion_state=2,starts=1),self.ev(11)]:h(e,out,run)
   self.assertEqual(sum(a==['-rst'] for a in ops),1);self.assertTrue((out/'pre_reset.json').exists())
 def test_no_fixture_no_manual_action(self):
  with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
   h=p.Operator('loss',self.image,False);out=Path(tmp)
   h(self.ev(0),out,None);h(self.ev(5),out,None)
   with self.assertRaises(RuntimeError):h(self.ev(12,intent=1,authorized=1,drive_permit=1,monitor_state=2),out,None)
   self.assertFalse(h.action)
 def test_release_before_K0_after_held_observation(self):
  for case in ['loss','bridge-reset','stm32-reset']:
   with self.subTest(case=case),tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
    h=p.Operator(case,self.image,True);h.initial=self.snap();h.previous=self.snap(icr_fault=1);h.action=True;h.reset_done=case=='stm32-reset';h.done.update(['press','direction'])
    h(self.ev(28 if case!='stm32-reset' else 23,icr_fault=1),Path(tmp),None)
    self.assertIn('Release/Neutral2s, then K0',h.events[-1]['text'])
 def test_no_reset_for_other_cases(self):
  with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
   out=Path(tmp);ops=[];h=p.Operator('right',self.image)
   for e in [self.ev(0),self.ev(5),self.ev(10,intent=1),self.ev(11,intent=1,authorized=1,drive_permit=1,pi_enabled_mask=3,command=4,motion_state=5)]:h(e,out,ops.append)
   self.assertFalse(ops)
 def test_all_direction_cues_independent_no_reset(self):
  for case,label in [('forward','FORWARD roll−'),('backward','BACKWARD roll+'),('left','LEFT pitch−'),('right','RIGHT pitch+')]:
   with self.subTest(case=case),tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
    h=p.Operator(case,self.image);ops=[]
    for t in [0,2,5,10]:h(self.ev(t,intent=int(t==10)),Path(tmp),ops.append)
    self.assertIn(label,h.events[-1]['text']);self.assertFalse(ops)
 def test_new_hard_fault_stops(self):
  with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
   h=p.Operator('baseline',self.image);h(self.ev(0),Path(tmp),None)
   with self.assertRaises(RuntimeError):h(self.ev(3,icr_fault=2),Path(tmp),None)
 def test_ready_no_K0_soft_no_abort(self):
  with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
   h=p.Operator('baseline',self.image);out=Path(tmp)
   h(self.ev(0),out,None);h(self.ev(10,comm_soft=1),out,None)
   self.assertIn('no K0',h.events[-1]['text']);self.assertEqual(len([e for e in h.events if e['cue']=='recovery']),1)
 def test_readiness_cues_separate_idle_ready_hard_fault(self):
  idle=p.readiness_cue(self.snap(icr_state=0));self.assertTrue(idle.startswith('WAIT:'));self.assertIn('No K0 required',idle);self.assertIn('Do not press',idle)
  ready=p.readiness_cue(self.snap());self.assertTrue(ready.startswith('READY:'));self.assertIn('no K0 required',ready)
  fault=p.readiness_cue(self.snap(icr_state=3,icr_fault=2));self.assertTrue(fault.startswith('HARD FAULT 2:'));self.assertIn('K0 ONCE',fault)
  for edit in [dict(intent=1),dict(authorized=1)]:self.assertTrue(p.readiness_cue(self.snap(**edit)).startswith('WAIT:'))
 def test_baseline_idle_never_claims_ready_or_requests_K0(self):
  with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
   h=p.Operator('baseline',self.image);out=Path(tmp)
   for t in [0,10]:h(self.ev(t,icr_state=0),out,None)
   self.assertTrue(h.events[-1]['text'].startswith('WAIT:'));self.assertNotIn('K0 ONCE',h.events[-1]['text']);self.assertNotIn('press',h.done)
 def test_premature_press_does_not_count_as_ready_gate(self):
  with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
   h=p.Operator('hand-functional',self.image);out=Path(tmp)
   h(self.ev(0,rx_bytes=1),out,None)
   with self.assertRaisesRegex(RuntimeError,'do not press Dead-man'):h(self.ev(17,rx_bytes=10,intent=1),out,None)
   self.assertNotIn('press_0',h.done)
 def test_saved_timeout_transition_not_inferred_as_parser_fault(self):
  path=R/'docs/testing/evidence/B_LITE/hardware/baseline_l3qxp6mw/capture_f8przi3f/snapshots.jsonl'
  rows=[json.loads(x) for x in path.read_text().splitlines()];event=p.fault_transition(rows[-2]['snapshot'],rows[-1]['snapshot'])
  self.assertEqual(event['name'],'LINK_TIMEOUT');self.assertEqual(event['last_parse_reason'],2)
  for k in ['parse_errors','uart_errors','comm_soft','comm_resyncs','comm_hard']:self.assertEqual(event['delta'][k],0)
  with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
   h=p.Operator('baseline',self.image);h.previous=rows[-2]['snapshot']
   with self.assertRaisesRegex(RuntimeError,'LINK_TIMEOUT.*parser cause not established'):h(rows[-1],Path(tmp),None)
   self.assertEqual(json.loads((Path(tmp)/'fault_transition.json').read_text())['name'],'LINK_TIMEOUT')
 def test_true_transport_fault_not_ignored_after_planned_action(self):
  with tempfile.TemporaryDirectory() as tmp:
   h=p.Operator('loss',self.image,True);h.action=True;h.previous=self.snap()
   with self.assertRaisesRegex(RuntimeError,'TRANSPORT'):h(self.ev(8,icr_fault=2),Path(tmp),None)
 def test_fifteen_second_recovery_window_before_press(self):
  with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
   h=p.Operator('forward',self.image,recovery_window=15);out=Path(tmp)
   for t in [0,2,6,16]:h(self.ev(t,icr_fault=2,icr_state=3),out,None)
   self.assertNotIn('press',h.done);h(self.ev(17),out,None);self.assertIn('press',h.done)
   h(self.ev(21.9,intent=1),out,None);self.assertNotIn('direction',h.done)
   h(self.ev(22,intent=1),out,None);self.assertIn('direction',h.done)
 def test_combined_directions_independent_cues_no_resets(self):
  with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
   h=p.Operator('hand-functional',self.image);out=Path(tmp);calls=[]
   h(self.ev(0,rx_bytes=0),out,calls.append)
   for i,label in enumerate(['FORWARD','BACKWARD','LEFT','RIGHT']):
    for at in [2,17,22,25]:h(self.ev(i*28+at,intent=int(at==22)),out,calls.append)
    self.assertTrue(any(e['cue']=='direction_'+str(i) and label in e['text'] for e in h.events))
   self.assertFalse(calls);self.assertEqual(len([e for e in h.events if e['cue'].startswith('press_')]),4)
 def test_combined_gate_waits_then_stops_if_fault_persists(self):
  with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
   h=p.Operator('hand-functional',self.image);out=Path(tmp)
   for t in [0,2,16]:h(self.ev(t,rx_bytes=20,icr_fault=2,icr_state=3),out,None)
   with self.assertRaisesRegex(RuntimeError,'READY/released gate'):h(self.ev(17,rx_bytes=30,icr_fault=2,icr_state=3),out,None)
 def test_only_expected_startup_monitor_can_continue_direction_group(self):
  with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
   h=p.Operator('hand-functional',self.image);out=Path(tmp);h(self.ev(0,rx_bytes=0),out,None);h(self.ev(17,rx_bytes=80),out,None);h(self.ev(22,rx_bytes=90,intent=1),out,None)
   h(self.ev(23,rx_bytes=100,icr_state=3,icr_fault=4,faults=8,monitor_reason=1,starts=1),out,None)
   h=p.Operator('hand-functional',self.image);h(self.ev(0,rx_bytes=0),out,None)
   with self.assertRaisesRegex(RuntimeError,'MOTION'):h(self.ev(23,rx_bytes=100,icr_state=3,icr_fault=4,faults=32,monitor_reason=1,starts=1),out,None)

class PreparationTests(unittest.TestCase):
 setUpClass=classmethod(Tests.setUpClass.__func__)
 snap=Tests.snap
 ev=Tests.ev
 def test_direction_waits_at_least_five_seconds_and_saves_proof(self):
  with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
   h=p.Operator('forward',self.image);out=Path(tmp)
   h(self.ev(0),out,None);h(self.ev(5.2),out,None)
   h(self.ev(10,intent=7),out,None);self.assertNotIn('direction',h.done)
   h(self.ev(10.21,intent=7),out,None);self.assertIn('direction',h.done)
   proof=json.loads((out/'operator_events.json').read_text())[-1]
   self.assertEqual(proof['snapshot']['intent'],7);self.assertIn('VERIFIED',proof['text'])
 def test_missing_stale_or_wrong_session_intent_blocks_direction(self):
  for edit in [dict(intent=0),dict(intent=1,sequence=250),dict(intent=1,sequence=249),dict(intent=1,rx_bytes=14500),dict(intent=1,session_lo=3),dict(intent=1,comm_hold=1),dict(intent=1,icr_state=0),dict(intent=1,authorized=1),dict(intent=1,command=1),dict(intent=1,starts=1)]:
   with self.subTest(edit=edit),tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
    h=p.Operator('forward',self.image);out=Path(tmp);h(self.ev(0),out,None);h(self.ev(5),out,None)
    with self.assertRaisesRegex(RuntimeError,'Fresh Neutral intent'):h(self.ev(10,**edit),out,None)
    self.assertNotIn('direction',h.done)
 def test_held_input_at_press_gate_is_rejected(self):
  with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
   h=p.Operator('forward',self.image);out=Path(tmp);h(self.ev(0),out,None)
   with self.assertRaisesRegex(RuntimeError,'READY/released'):h(self.ev(5,intent=9),out,None)
   self.assertNotIn('press',h.done)
 def test_second_stop_press_also_requires_five_seconds(self):
  with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
   h=p.Operator('stops',self.image,True);out=Path(tmp)
   h.press('press2',self.ev(21),out)
   h.direction('direction2','press2','FORWARD',self.ev(25.9,intent=3),out);self.assertNotIn('direction2',h.done)
   h.direction('direction2','press2','FORWARD',self.ev(26,intent=3),out);self.assertIn('direction2',h.done)
 def test_stops_without_real_feedback_confirmation_never_cues_press(self):
  with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
   h=p.Operator('stops',self.image)
   with self.assertRaisesRegex(RuntimeError,'real-feedback arrangement'):h(self.ev(0),Path(tmp),None)
   self.assertFalse(h.events)
 def test_cli_blocks_stops_before_device_or_capture(self):
  with patch.object(sys,'argv',['b2_policy_retest','--case','stops']),patch.object(p,'load',return_value=self.v),patch.object(p.hw,'main') as capture,patch.object(p.subprocess,'run',side_effect=AssertionError('No device')),contextlib.redirect_stderr(io.StringIO()):
   with self.assertRaises(SystemExit) as ex:p.main()
   self.assertEqual(ex.exception.code,2);capture.assert_not_called()
 def test_stop_action_needs_actual_monitor_running(self):
  for monitor in [0,1,3]:
   with self.subTest(monitor=monitor),tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
    h=p.Operator('stops',self.image,True);out=Path(tmp);h(self.ev(0),out,None);h(self.ev(5),out,None);h(self.ev(10,intent=1),out,None)
    with self.assertRaisesRegex(RuntimeError,'No sustained real-feedback'):h(self.ev(12,intent=1,starts=1,generation=1,authorized=1,drive_permit=1,monitor_state=monitor),out,None)
    self.assertNotIn('release_stop',h.done)
 def test_stop_preemption_aborts_without_second_attempt(self):
  with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
   h=p.Operator('stops',self.image,True);out=Path(tmp);h(self.ev(0),out,None);h(self.ev(5),out,None);h(self.ev(10,intent=1),out,None)
   with self.assertRaisesRegex(RuntimeError,'Monitor/fault preempted'):h(self.ev(10.5,icr_state=3,icr_fault=4,faults=8,monitor_reason=1,starts=1),out,None)
   self.assertNotIn('release_stop',h.done);self.assertNotIn('press2',h.done)
 def test_independent_stop_cycles_and_saved_preconditions_no_reset(self):
  with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
   h=p.Operator('stops',self.image,True);out=Path(tmp);ops=[]
   for t in [0,5,10]:h(self.ev(t,intent=int(t==10)),out,ops.append)
   running=dict(intent=1,authorized=1,drive_permit=1,pi_enabled_mask=3,icr_state=2,command=1,motion_state=2,monitor_state=2,starts=1,generation=1)
   for t in [11.5,12]:h(self.ev(t,**running),out,ops.append)
   for t in [14,21]:h(self.ev(t,starts=1,generation=1),out,ops.append)
   h(self.ev(26,intent=2,starts=1,generation=1),out,ops.append)
   running.update(intent=2,starts=2,generation=2)
   for t in [27.5,28]:h(self.ev(t,**running),out,ops.append)
   h(self.ev(30,starts=2,generation=2),out,ops.append)
   self.assertFalse(ops);self.assertIn('release_stop',h.done);self.assertIn('neutral_stop',h.done)
   events=json.loads((out/'operator_events.json').read_text());proofs=[e for e in events if e['cue'] in ['release_stop','neutral_stop']]
   self.assertEqual([e['snapshot']['generation'] for e in proofs],[1,2]);self.assertTrue(all(e['snapshot']['monitor_state']==2 for e in proofs))
 def test_recovery_fresh_press_uses_five_second_gate(self):
  for case in ['loss','bridge-reset','stm32-reset']:
   with self.subTest(case=case),tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
    h=p.Operator(case,self.image,True);h.initial=self.snap();h.previous=self.snap();h.action=True;h.reset_done=case=='stm32-reset';h.done.update(['press','direction'])
    out=Path(tmp);at=33 if case=='stm32-reset' else 38;key='reset_fresh_direction' if case=='stm32-reset' else 'fresh_direction'
    h(self.ev(at),out,None);h(self.ev(at+4.9,intent=2),out,None);self.assertNotIn(key,h.done)
    h(self.ev(at+5,intent=2),out,None);self.assertIn(key,h.done)
 def test_missing_intent_main_preserves_failure_evidence_and_never_cues_direction(self):
  with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
   def capture(handler):
    self.assertEqual(sys.argv[sys.argv.index('--seconds')+1],'55')
    out=Path(sys.argv[sys.argv.index('--session')+1])/'capture_fixture';out.mkdir()
    for t in [0,2,17,22]:handler(self.ev(t),out,None)
   with patch.object(sys,'argv',['b2_policy_retest','--case','stops','--active-fixture-confirmed','--session',tmp]),patch.object(p,'load',return_value=self.v),patch.object(p.hw,'main',side_effect=capture),patch.object(p.subprocess,'run',side_effect=AssertionError('No device')):
    with self.assertRaises(SystemExit) as ex:p.main()
   self.assertEqual(ex.exception.code,2)
   saved=json.loads(next(Path(tmp).glob('stops_*/assessment.json')).read_text())
   self.assertIn('Fresh Neutral intent',saved['error']);self.assertEqual(saved['minimum_neutral_press_s'],5);self.assertTrue(saved['real_feedback_arrangement_attested'])
   self.assertFalse(any(e['cue']=='direction' for e in saved['events']))
   self.assertTrue(list(Path(tmp).glob('stops_*/operator_manifest.json')))

class FlashTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.v=p.load()
 def fake_esptool(self,calls,fail=None):
  def run(cmd,**kwargs):
   calls.append((cmd,kwargs));board=next(b for b in p.PORTS if p.PORTS[b] in cmd)
   if fail:
    outcome=fail(board,cmd)
    if outcome is not None:return outcome
   if 'read_mac' in cmd:data=('MAC: '+p.MACS[board]+'\n').encode()
   else:data=b'fixture success\n'
   if 'read_flash' in cmd:
    offset=int(cmd[cmd.index('read_flash')+1],0);length=int(cmd[cmd.index('read_flash')+2]);files={Path(x['path']).name:x for x in self.v['esp_builds'][board]['artifacts']}
    args=json.loads((R/files['flasher_args.json']['path']).read_text())
    base,name=next((int(base,0),name) for base,name in args['flash_files'].items() if int(base,0)<=offset<int(base,0)+files[name.replace('/','__')]['bytes'])
    source=R/files[name.replace('/','__')]['path']
    Path(cmd[-1]).write_bytes(source.read_bytes()[offset-base:offset-base+length])
   return subprocess.CompletedProcess(cmd,0,data)
  return run
 def invoke(self,session,args,runner):
  with patch.object(sys,'argv',['b2_policy_retest','--session',str(session),*args]),patch.object(p,'load',return_value=self.v),patch.object(p.subprocess,'run',side_effect=runner),patch.object(p.hw,'main',side_effect=AssertionError('No STM32 access')),contextlib.redirect_stdout(io.StringIO()):p.main()
 def result(self,session):return json.loads(next(session.glob('flash*/result.json')).read_text())
 def test_hand_only_explicit_manifest_no_STM32_or_Bridge(self):
  with tempfile.TemporaryDirectory() as tmp:
   calls=[];self.invoke(Path(tmp),['--flash-hand-only','--manifest',str(p.M),'--esp-baud','57600','--esp-timeout','300'],self.fake_esptool(calls))
   self.assertEqual(len(calls),5);self.assertTrue(all(p.PORTS['hand'] in cmd and p.PORTS['bridge'] not in cmd for cmd,_ in calls))
   saved=self.result(Path(tmp));self.assertEqual(saved['mode'],'flash-hand-only');self.assertEqual(saved['completed_esp'],['hand']);self.assertIsNone(saved['previous_stm32_flash']);self.assertIn('not a new live verification',saved['retained_peers']['scope'])
   self.assertFalse(list(Path(tmp).rglob('bridge_*')));self.assertFalse(list(Path(tmp).rglob('stm32*')))
 def bridge_only_fixture(self):
  self.v=json.loads(json.dumps(type(self).v))
  self.v['retained_peers']={'update':'bridge-only','parent_manifest':str(p.M),'parent_manifest_sha256':hw.sha(p.M)}
 def test_bridge_only_MAC_write_and_chunked_full_readback_no_peers(self):
  self.bridge_only_fixture()
  with tempfile.TemporaryDirectory() as tmp:
   calls=[];self.invoke(Path(tmp),['--flash-bridge-only','--manifest',str(p.M),'--esp-baud','38400','--esp-timeout','300','--esp-read-chunk','32768'],self.fake_esptool(calls))
   self.assertTrue(all(p.PORTS['bridge'] in cmd and p.PORTS['hand'] not in cmd for cmd,_ in calls))
   self.assertTrue(all(cmd[cmd.index('--baud')+1]=='38400' and kw['timeout']==300 for cmd,kw in calls))
   self.assertEqual(sum('write_flash' in cmd for cmd,_ in calls),1)
   self.assertTrue(all(int(cmd[cmd.index('read_flash')+2])<=32768 for cmd,_ in calls if 'read_flash' in cmd))
   saved=self.result(Path(tmp));self.assertEqual(saved['mode'],'flash-bridge-only');self.assertEqual(saved['completed_esp'],['bridge'])
   self.assertIn('FULL READBACK PASS',saved['status']);self.assertIn('Hand',saved['retained_peers']);self.assertNotIn('Bridge',saved['retained_peers'])
   self.assertFalse(list(Path(tmp).rglob('hand_*')));self.assertFalse(list(Path(tmp).rglob('stm32*')))
   self.assertEqual(len(list(Path(tmp).rglob('*_readback.bin'))),3)
 def test_bridge_only_requires_explicit_manifest_and_retention(self):
  for args in [['--flash-bridge-only'],['--flash-bridge-only','--manifest',str(p.M)]]:
   with self.subTest(args=args),patch.object(sys,'argv',['helper',*args]),patch.object(p.subprocess,'run',side_effect=AssertionError('No device')),contextlib.redirect_stderr(io.StringIO()):
    with self.assertRaises(SystemExit):p.main()
 def test_bridge_only_wrong_MAC_or_partial_failure_preserves_evidence(self):
  self.bridge_only_fixture()
  for failure in ['MAC','readback']:
   with self.subTest(failure=failure),tempfile.TemporaryDirectory() as tmp:
    calls=[]
    def fail(board,cmd):
     if failure=='MAC' and 'read_mac' in cmd:return subprocess.CompletedProcess(cmd,0,b'MAC: 00:00:00:00:00:01\n')
     if failure=='readback' and 'read_flash' in cmd:return subprocess.CompletedProcess(cmd,2,b'HOST FIXTURE readback failure')
    with self.assertRaises((AssertionError,RuntimeError)):self.invoke(Path(tmp),['--flash-bridge-only','--manifest',str(p.M)],self.fake_esptool(calls,fail))
    self.assertEqual(self.result(Path(tmp))['completed_esp'],[]);self.assertIn('FAIL',self.result(Path(tmp))['status'])
    self.assertTrue(all(p.PORTS['bridge'] in cmd for cmd,_ in calls))
    if failure=='MAC':self.assertFalse(any('write_flash' in cmd for cmd,_ in calls))
 def test_bridge_only_parent_rejects_Hand_or_STM32_change(self):
  for peer in ['Hand','STM32']:
   v=json.loads(json.dumps(type(self).v));v['retained_peers']={'update':'bridge-only','parent_manifest':str(p.M),'parent_manifest_sha256':hw.sha(p.M)}
   if peer=='Hand':v['esp_builds']['hand']['changed_fixture']=True
   else:v['profiles']['powered']['changed_fixture']=True
   with self.subTest(peer=peer),self.assertRaisesRegex(AssertionError,peer+' candidate'):p.retained_peers(v)
 def test_hand_only_requires_manifest_before_device(self):
  with patch.object(sys,'argv',['helper','--flash-hand-only']),patch.object(p,'load',side_effect=AssertionError('No load')),patch.object(p.subprocess,'run',side_effect=AssertionError('No device')),contextlib.redirect_stderr(io.StringIO()):
   with self.assertRaises(SystemExit) as ex:p.main()
   self.assertEqual(ex.exception.code,2)
 def test_retained_parent_peer_changes_rejected(self):
  for peer in ['STM32','Bridge']:
   v=json.loads(json.dumps(self.v));v['retained_peers']={'parent_manifest':str(p.M),'parent_manifest_sha256':hw.sha(p.M)}
   if peer=='STM32':v['profiles']['vmoff']['changed_fixture']=True
   else:v['esp_builds']['bridge']['changed_fixture']=True
   with self.subTest(peer=peer),patch.object(p.subprocess,'run',side_effect=AssertionError('No device')):
    with self.assertRaisesRegex(AssertionError,peer+' candidate'):p.retained_peers(v)
 def test_hand_only_partial_failure_preserves_evidence(self):
  with tempfile.TemporaryDirectory() as tmp:
   calls=[]
   def fail(board,cmd):
    if 'write_flash' in cmd:return subprocess.CompletedProcess(cmd,2,b'HOST FIXTURE failure')
   with self.assertRaisesRegex(RuntimeError,'hand command failed'):self.invoke(Path(tmp),['--flash-hand-only','--manifest',str(p.M)],self.fake_esptool(calls,fail))
   self.assertEqual(len(calls),2);self.assertEqual(self.result(Path(tmp))['completed_esp'],[]);self.assertTrue(list(Path(tmp).rglob('hand_1.txt')))
 def test_exact_esp_only_low_baud_command_no_stm32(self):
  with tempfile.TemporaryDirectory() as tmp:
   session=Path(tmp);calls=[];self.invoke(session,['--flash-esp-only','--esp-baud','57600','--esp-timeout','300'],self.fake_esptool(calls))
   self.assertEqual(len(calls),10)
   for cmd,kw in calls:self.assertEqual(cmd[cmd.index('--baud')+1],'57600');self.assertEqual(kw['timeout'],300)
   result=self.result(session);self.assertEqual(result['completed_esp'],['hand','bridge']);self.assertEqual(result['mode'],'flash-esp-only');self.assertIn('PASS',result['status'])
   self.assertEqual(result['previous_stm32_flash']['sha256'],hw.sha(p.STM32_FLASH/'manifest.json'))
   self.assertFalse(list(session.rglob('stm32_readback.bin')))
   self.assertEqual(len(list(session.rglob('*_readback.bin'))),6)
   for cmd,_ in calls:
    if 'write_flash' in cmd:
     board=next(b for b in p.PORTS if p.PORTS[b] in cmd);files={Path(x['path']).name:x for x in self.v['esp_builds'][board]['artifacts']};args=json.loads((R/files['flasher_args.json']['path']).read_text())
     expected=['write_flash',*args['write_flash_args']]
     for offset,file in sorted(args['flash_files'].items(),key=lambda x:int(x[0],16)):expected += [offset,str(R/files[file.replace('/','__')]['path'])]
     self.assertEqual(cmd[cmd.index('write_flash'):],expected)
 def test_flash_all_keeps_stm32_step_and_defaults(self):
  with tempfile.TemporaryDirectory() as tmp,patch.object(p.hw,'main') as stm,patch.object(p.subprocess,'run',side_effect=self.fake_esptool(calls:=[])),patch.object(p,'load',return_value=self.v),patch.object(sys,'argv',['b2_policy_retest','--session',tmp,'--flash-all']),contextlib.redirect_stdout(io.StringIO()):
   p.main();stm.assert_called_once();self.assertEqual(self.result(Path(tmp))['mode'],'flash-all')
   for cmd,kw in calls:self.assertEqual(cmd[cmd.index('--baud')+1],'460800');self.assertEqual(kw['timeout'],120)
 def test_wrong_mac_stops_before_write(self):
  with tempfile.TemporaryDirectory() as tmp:
   calls=[]
   def wrong(board,cmd):return subprocess.CompletedProcess(cmd,0,b'MAC: 00:00:00:00:00:00\n')
   with self.assertRaisesRegex(AssertionError,'Wrong ESP board'):self.invoke(Path(tmp),['--flash-esp-only'],self.fake_esptool(calls,wrong))
   self.assertEqual(len(calls),1);self.assertEqual(self.result(Path(tmp))['completed_esp'],[]);self.assertTrue(list(Path(tmp).rglob('hand_0.txt')))
 def test_timeout_preserves_partial_stdout_and_stops(self):
  with tempfile.TemporaryDirectory() as tmp:
   calls=[]
   def timeout(board,cmd):raise subprocess.TimeoutExpired(cmd,300,output=b'partial serial output')
   with self.assertRaisesRegex(RuntimeError,'124'):self.invoke(Path(tmp),['--flash-esp-only','--esp-timeout','300'],self.fake_esptool(calls,timeout))
   self.assertEqual(len(calls),1);self.assertEqual(next(Path(tmp).rglob('hand_0.txt')).read_bytes(),b'partial serial output')
   rec=json.loads(next(Path(tmp).rglob('hand_flash.json')).read_text())[0];self.assertEqual(rec['exit_code'],124);self.assertEqual(rec['timeout_s'],300);self.assertIn('FAIL',self.result(Path(tmp))['status'])
 def test_partial_bridge_failure_retains_hand_readbacks(self):
  with tempfile.TemporaryDirectory() as tmp:
   calls=[]
   def fail(board,cmd):
    if board=='bridge' and 'write_flash' in cmd:return subprocess.CompletedProcess(cmd,2,b'chip stopped responding')
   with self.assertRaisesRegex(RuntimeError,'bridge command failed'):self.invoke(Path(tmp),['--flash-esp-only'],self.fake_esptool(calls,fail))
   self.assertEqual(len(calls),7);self.assertEqual(self.result(Path(tmp))['completed_esp'],['hand']);self.assertEqual(len(list(Path(tmp).rglob('hand_*_readback.bin'))),3);self.assertTrue(list(Path(tmp).rglob('bridge_1.txt')))
 def test_readback_mismatch_stops_before_bridge(self):
  with tempfile.TemporaryDirectory() as tmp:
   calls=[]
   def corrupt(board,cmd):
    if 'read_flash' in cmd:
     Path(cmd[-1]).write_bytes(b'corrupt');return subprocess.CompletedProcess(cmd,0,b'read done')
   with self.assertRaisesRegex(AssertionError,'Readback mismatch'):self.invoke(Path(tmp),['--flash-esp-only'],self.fake_esptool(calls,corrupt))
   self.assertEqual(len(calls),3);self.assertEqual(next(Path(tmp).rglob('*_readback.bin')).read_bytes(),b'corrupt');self.assertEqual(self.result(Path(tmp))['completed_esp'],[])
 def test_launch_error_or_interrupt_logs_and_stops(self):
  for error,code in [(OSError('fixture launch failure'),127),(KeyboardInterrupt(),130)]:
   with self.subTest(code=code),tempfile.TemporaryDirectory() as tmp:
    calls=[]
    def fail(board,cmd):raise error
    with self.assertRaisesRegex(RuntimeError,str(code)):self.invoke(Path(tmp),['--flash-esp-only'],self.fake_esptool(calls,fail))
    self.assertEqual(len(calls),1);self.assertEqual(json.loads(next(Path(tmp).rglob('hand_flash.json')).read_text())[0]['exit_code'],code);self.assertIn('FAIL',self.result(Path(tmp))['status'])
 def test_invalid_arguments_and_exclusive_modes_no_device(self):
  for args in [['--flash-esp-only','--esp-baud','0'],['--flash-esp-only','--esp-timeout','-1'],['--flash-esp-only','--esp-timeout','nan'],['--flash-esp-only','--flash-all']]:
   with self.subTest(args=args),patch.object(sys,'argv',['b2_policy_retest',*args]),patch.object(p,'load',side_effect=AssertionError('No load after invalid args')),patch.object(p.subprocess,'run',side_effect=AssertionError('No device')),contextlib.redirect_stderr(io.StringIO()):
    with self.assertRaises(SystemExit) as ex:p.main()
    self.assertEqual(ex.exception.code,2)
 def test_candidate_validation_precedes_flash(self):
  with patch.object(sys,'argv',['b2_policy_retest','--flash-esp-only']),patch.object(p,'load',side_effect=AssertionError('hash mismatch')),patch.object(p.subprocess,'run') as run:
   with self.assertRaisesRegex(AssertionError,'hash mismatch'):p.main()
   run.assert_not_called()
 def test_prior_stm32_evidence_verified_offline(self):
  with patch.object(p.subprocess,'run',side_effect=AssertionError('No device')):ref=p.previous_stm32_flash(self.v)
  self.assertEqual(ref['firmware_identity']['bytes'],33636)
 def test_prior_candidate_mismatch_stops_without_esp(self):
  with tempfile.TemporaryDirectory() as tmp:
   session=Path(tmp)/'session';prior=Path(tmp)/'prior';prior.mkdir();saved=json.loads((p.STM32_FLASH/'manifest.json').read_text());saved['started_manifest_sha256']='wrong';(prior/'manifest.json').write_text(json.dumps(saved));calls=[]
   with patch.object(p,'STM32_FLASH',prior),self.assertRaisesRegex(AssertionError,'Prior STM32 candidate differs'):self.invoke(session,['--flash-esp-only'],self.fake_esptool(calls))
   self.assertFalse(calls);self.assertIn('FAIL',self.result(session)['status'])
 def test_explicit_stm32_evidence_reference(self):
  with tempfile.TemporaryDirectory() as tmp:
   import shutil
   prior=Path(tmp)/'prior';shutil.copytree(p.STM32_FLASH,prior);calls=[]
   self.invoke(Path(tmp)/'session',['--flash-esp-only','--stm32-flash-evidence',str(prior)],self.fake_esptool(calls))
   ref=self.result(Path(tmp)/'session')['previous_stm32_flash'];self.assertEqual(ref['sha256'],hw.sha(prior/'manifest.json'))
 def test_chunked_full_hash_and_offsets(self):
  with tempfile.TemporaryDirectory() as tmp:
   calls=[];out=Path(tmp)
   def run(cmd,**kwargs):
    calls.append(cmd)
    if 'read_mac' in cmd:data=('MAC: '+p.MACS['bridge']).encode()
    else:data=b'ok'
    if 'read_flash' in cmd:
     i=cmd.index('read_flash');address=int(cmd[i+1],16);length=int(cmd[i+2]);parts={Path(x['path']).name:x for x in self.v['esp_builds']['bridge']['artifacts']}
     args=json.loads((R/parts['flasher_args.json']['path']).read_text());found=False
     for offset,name in args['flash_files'].items():
      src=(R/parts[name.replace('/','__')]['path']).read_bytes();at=address-int(offset,16)
      if 0<=at<len(src) and at+length<=len(src):Path(cmd[-1]).write_bytes(src[at:at+length]);found=True;break
     self.assertTrue(found)
    return subprocess.CompletedProcess(cmd,0,data)
   with patch.object(p.subprocess,'run',side_effect=run),contextlib.redirect_stdout(io.StringIO()):p.flash_esp('bridge',p.PORTS['bridge'],self.v,out,57600,300,131072)
   self.assertEqual(len(list(out.glob('*_readback.bin'))),3)
   self.assertTrue(all(int(c[c.index('read_flash')+2])<=131072 for c in calls if 'read_flash'in c))
 def test_short_chunk_stops_before_next_read(self):
  with tempfile.TemporaryDirectory() as tmp:
   calls=[]
   def run(cmd,**kwargs):
    calls.append(cmd)
    if 'read_flash'in cmd:Path(cmd[-1]).write_bytes(b'short')
    return subprocess.CompletedProcess(cmd,0,('MAC: '+p.MACS['hand']).encode())
   with patch.object(p.subprocess,'run',side_effect=run),self.assertRaisesRegex(AssertionError,'Short chunk'):p.flash_esp('hand',p.PORTS['hand'],self.v,Path(tmp),57600,300,131072)
   self.assertEqual(len(calls),3);self.assertTrue(list(Path(tmp).glob('*chunk*.bin')))
if __name__=='__main__':unittest.main(verbosity=2)
