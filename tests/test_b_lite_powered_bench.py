"""Host-only preparation tests. Physical gates are operator attestations, not proof."""
from pathlib import Path
import contextlib,io,json,sys,tempfile,unittest
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'tools'))
import b_lite_powered_bench as p

class Confirm:
    def __init__(self):self.confirmed=False;self.armed=False
    def arm(self):self.armed=True;self.confirmed=False
    def poll(self):return self.confirmed

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        v=p.policy.load(p.M);cls.image=next(x for x in v['profiles']['powered']['artifacts'] if x['path'].endswith('.bin'))
    def e(self,t,**changes):
        s=dict(version=0xB2000003,profile=2,tick=int(t*1000),sample_id=int(t*100),initialized=1,feedback_valid=1,icr_state=1,icr_fault=0,faults=0,authorized=0,intent=0,command=0,drive_permit=0,pi_enabled_mask=0,duty_right=0,duty_left=0,stby=0,ccr1=0,ccr2=0,output_inhibited=1,starts=0,generation=0,comm_hold=0,comm_soft=0,comm_hard=0,comm_resyncs=0,recoveries=0,stationary_ms=1000,request=0,start_ms=0,motion_state=0,motion_reason=0,target_right_millirpm=0,target_left_millirpm=0,speed_right_millirpm=0,speed_left_millirpm=0,rx_bytes=int(t*2900),sequence=int(t*50),session_hi=1,session_lo=2,uart_errors=0,parse_errors=0,overflows=0,monitor_state=0)
        s.update(changes);return dict(snapshot=s,host_elapsed_s=t,host_utc='HOST FIXTURE')
    def test_missing_physical_gates_stop_before_device(self):
        for args in [['baseline-vm-off'],['first-forward']]:
            with self.subTest(args=args),patch.object(sys,'argv',['bench',*args]),patch.object(p.hw,'main') as hw,contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit):p.main()
                hw.assert_not_called()
    def test_incomplete_preflight_never_opens_device(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(p.hw,'main') as hw:
            path=Path(tmp)/'preflight.json';path.write_text(json.dumps({'gates':{k:False for k in p.GATES}}))
            with patch.object(sys,'argv',['bench','first-forward','--vm-off-confirmed','--preflight',str(path)]),patch.object(sys.stdin,'isatty',return_value=True),self.assertRaisesRegex(AssertionError,'gates incomplete'):p.main()
            hw.assert_not_called()
    def test_baseline_profile2_off_and_stable_ready_gate(self):
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            c=p.Capture('baseline-vm-off',self.image)
            for t in [0,1,3]:c(self.e(t),Path(tmp),None)
            self.assertTrue(c.baseline_pass())
            self.assertFalse(c(self.e(4),Path(tmp),None))
            bad=p.Capture('baseline-vm-off',self.image)
            with self.assertRaisesRegex(RuntimeError,'Output/profile'):bad(self.e(0,stby=1),Path(tmp),None)
    def test_baseline_lost_ready_or_frozen_rx_not_pass(self):
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            c=p.Capture('baseline-vm-off',self.image)
            for t in [0,3]:c(self.e(t,rx_bytes=0,sequence=0),Path(tmp),None)
            self.assertFalse(c.baseline_pass());c(self.e(4,icr_state=0),Path(tmp),None);self.assertFalse(c.baseline_pass())
    def arm(self,c,out):
        for t in [0,2,8]:c(self.e(t,intent=int(t==8)),out,None)
        self.assertEqual(c.phase,'WAIT_GESTURE')
    def running(self,t,**changes):
        s=dict(intent=1,icr_state=2,command=1,motion_state=2,motion_reason=2,authorized=1,
               drive_permit=1,pi_enabled_mask=3,starts=1,generation=1,request=1,
               stby=1,ccr1=150,ccr2=150,duty_right=190,duty_left=190,output_inhibited=0,
               start_ms=9000,target_right_millirpm=30000,target_left_millirpm=30000)
        return self.e(t,**{**s,**changes})
    def test_first_trial_five_second_fresh_intent_then_release_cut_cue(self):
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            c=p.Capture('first-forward',self.image);out=Path(tmp)
            for t in [0,2,6.9]:c(self.e(t,intent=int(t>2)),out,None)
            self.assertNotIn('direction',c.op.done);c(self.e(8,intent=1),out,None)
            c(self.e(9,intent=1),out,None);self.assertFalse(c.release_cued)
            c(self.running(10,start_ms=10000),out,None);self.assertFalse(c.release_cued)
            c(self.running(10.3,start_ms=10000,monitor_state=2,speed_right_millirpm=10000,speed_left_millirpm=11000),out,None)
            self.assertTrue(c.release_cued);self.assertIn('release_cut_VM',c.op.done);self.assertTrue(c.feedback_proof)
            for t in [11,12.4]:result=c(self.e(t,starts=1,generation=1,request=1),out,None)
            self.assertIs(result,False);self.assertEqual(c.phase,'DONE')
    def test_first_trial_fault_never_requests_K0_or_recovery(self):
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            c=p.Capture('first-forward',self.image)
            with self.assertRaisesRegex(RuntimeError,'CUT VM'):c(self.e(0,icr_fault=4,faults=8),Path(tmp),None)
            self.assertFalse(any(e['cue'] in ['press','direction','k0'] for e in c.op.events))
    def test_soft_incident_and_multiple_starts_abort(self):
        for edit in [dict(comm_soft=1),dict(uart_errors=1),dict(starts=2)]:
            with self.subTest(edit=edit),tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
                c=p.Capture('first-forward',self.image);c(self.e(0),Path(tmp),None)
                with self.assertRaises(RuntimeError):c(self.e(1,**edit),Path(tmp),None)
    def test_no_intent_waits_up_to_thirty_seconds_then_stops(self):
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            c=p.Capture('first-forward',self.image);out=Path(tmp)
            for t in [0,2,8,25,31]:c(self.e(t),out,None)
            with self.assertRaisesRegex(RuntimeError,'window expired'):c(self.e(32.1),out,None)
            self.assertNotIn('direction',c.op.done)
    def test_mode_always_capture_powered_no_flash_or_reset(self):
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            def fake(c):
                self.assertIn('--capture',sys.argv);self.assertEqual(sys.argv[sys.argv.index('--phase')+1],'powered')
                self.assertFalse(any(x in sys.argv for x in ['--flash','-rst','--case']))
                out=Path(sys.argv[sys.argv.index('--session')+1])/'capture_mock';out.mkdir()
                for t in [0,10,25,29]:c(self.e(t),out,None)
            with patch.object(sys,'argv',['bench','baseline-vm-off','--vm-off-confirmed','--session',tmp]),patch.object(p.hw,'main',side_effect=fake),patch.object(p.policy.subprocess,'run',side_effect=AssertionError('No device')):p.main()
            rec=json.loads(next(Path(tmp).glob('baseline-vm-off_*/operator_result.json')).read_text());self.assertTrue(rec['baseline_gate_pass']);self.assertIsNone(rec['error'])
    def test_capture_failure_keeps_result_and_no_acceptance(self):
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            with patch.object(sys,'argv',['bench','baseline-vm-off','--vm-off-confirmed','--session',tmp]),patch.object(p.hw,'main',side_effect=RuntimeError('fixture failure')):
                with self.assertRaises(SystemExit):p.main()
            rec=json.loads(next(Path(tmp).glob('baseline-vm-off_*/operator_result.json')).read_text());self.assertFalse(rec['baseline_gate_pass']);self.assertIn('fixture failure',rec['error'])
    def test_preflight_validates_baseline_hashes_and_candidate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);baseline=root/'operator_result.json';evidence=root/'physical_record.txt';evidence.write_text(json.dumps({'manifest_sha256':p.hw.sha(p.M),'combined_logical_mapping':{k:'Logical direction mapping Hardware PASS' for k in p.policy.DIRECTIONS}}))
            good={'mode':'baseline-vm-off','manifest_sha256':p.hw.sha(p.M),'baseline_gate_pass':True,'error':None};baseline.write_text(json.dumps(good))
            (root/'operator_manifest.json').write_text(json.dumps({'manifest_sha256':p.hw.sha(p.M),'files':{'operator_result.json':{'bytes':baseline.stat().st_size,'sha256':p.hw.sha(baseline)}}}))
            file=root/'preflight.json';file.write_text(json.dumps({'gates':{k:True for k in p.GATES},'hand_vmoff_evidence':str(evidence),'power_protection_record':str(evidence),'powered_profile_VM_OFF_baseline':str(baseline)}))
            self.assertTrue(p.preflight(file,p.M));baseline.write_text(json.dumps({**good,'extra':'changed'}))
            with self.assertRaisesRegex(AssertionError,'Baseline evidence changed'):p.preflight(file,p.M)
            baseline.write_text(json.dumps({**good,'manifest_sha256':'wrong'}))
            with self.assertRaisesRegex(AssertionError,'not accepted'):p.preflight(file,p.M)
    def test_stuck_authority_after_release_aborts(self):
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            c=p.Capture('first-forward',self.image);out=Path(tmp);self.arm(c,out)
            c(self.running(9),out,None);c(self.running(10),out,None)
            self.assertTrue(c.release_cued)
            with self.assertRaisesRegex(RuntimeError,'remains after release'):c(self.running(12.1),out,None)
    def test_profile2_physical_gate_checks_reused(self):
        good=self.e(0)['snapshot'];self.assertIsNone(p.hw.safe_snapshot(good,'powered',0xB2000003))
        for edit in [dict(profile=1),dict(ccr1=161),dict(stby=1),dict(pi_enabled_mask=3)]:
            self.assertIsNotNone(p.hw.safe_snapshot({**good,**edit},'powered',0xB2000003))

    def test_delayed_press_and_gesture_no_absolute_timeline(self):
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            c=p.Capture('first-forward',self.image);out=Path(tmp)
            c(self.e(0),out,None);c(self.e(25),out,None)
            c(self.e(54,intent=1),out,None);self.assertIn('direction',c.op.done)
            c(self.e(67,intent=1),out,None);self.assertFalse(c.release_cued)
            c(self.running(68,start_ms=68000),out,None);self.assertTrue(c.start_proof);self.assertFalse(c.release_cued)
    def test_pulse_budget_relative_to_actual_start_not_direction_cue(self):
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            c=p.Capture('first-forward',self.image);out=Path(tmp);self.arm(c,out)
            c(self.e(20,intent=1),out,None);self.assertFalse(c.release_cued)
            c(self.running(21,start_ms=20900),out,None);self.assertAlmostEqual(c.release_at,21.9)
            c(self.running(21.9,start_ms=20900),out,None);self.assertTrue(c.release_cued)
            self.assertIsNone(c.feedback_proof)
    def test_initial_wrong_profile_or_feedback_not_accepted(self):
        for edit in [dict(profile=1),dict(feedback_valid=0),dict(duty_right=201)]:
            with self.subTest(edit=edit),tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises(RuntimeError):p.Capture('first-forward',self.image)(self.e(0,**edit),Path(tmp),None)
    def test_wrong_targets_start_or_stale_session_abort(self):
        for edit in [dict(target_right_millirpm=-30000),dict(request=0),dict(session_lo=99),dict(intent=3),dict(command=4)]:
            with self.subTest(edit=edit),tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
                c=p.Capture('first-forward',self.image);out=Path(tmp);self.arm(c,out)
                with self.assertRaises(RuntimeError):c(self.running(9,**edit),out,None)
                self.assertFalse(c.release_cued)
    def test_baseline_k0_once_vm_off_and_stable_after_session_change(self):
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            c=p.Capture('baseline-vm-off',self.image);out=Path(tmp)
            for t in [0,1,2]:c(self.e(t,icr_state=3,icr_fault=4,faults=8),out,None)
            self.assertEqual(sum(e['cue']=='k0' for e in c.op.events),1)
            c(self.e(3,session_lo=3),out,None)
            self.assertIs(c(self.e(5,session_lo=3),out,None),False);self.assertTrue(c.baseline_pass())
    def test_baseline_reset_only_fault_and_deadline_blocked(self):
        for edit in [dict(icr_fault=3,icr_state=3),dict(icr_fault=4,faults=32,icr_state=3)]:
            with self.subTest(edit=edit),tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises(RuntimeError):p.Capture('baseline-vm-off',self.image)(self.e(0,**edit),Path(tmp),None)
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            c=p.Capture('baseline-vm-off',self.image);out=Path(tmp)
            c(self.e(0,icr_state=0),out,None)
            with self.assertRaisesRegex(RuntimeError,'window expired'):c(self.e(31,icr_state=0),out,None)
    def test_before_start_window_and_held_intent_requirements(self):
        for edit in [dict(sequence=100,rx_bytes=5800),dict(session_lo=99)]:
            with self.subTest(edit=edit),tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
                c=p.Capture('first-forward',self.image);out=Path(tmp)
                c(self.e(0),out,None);c(self.e(2),out,None)
                if 'session_lo' in edit:
                    with self.assertRaises(RuntimeError):c(self.e(8,intent=1,**edit),out,None)
                else:c(self.e(8,intent=1,**edit),out,None);self.assertNotIn('direction',c.op.done)
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            c=p.Capture('first-forward',self.image);out=Path(tmp);self.arm(c,out)
            with self.assertRaisesRegex(RuntimeError,'window expired'):c(self.e(24,intent=1),out,None)
    def test_incomplete_main_cannot_claim_trial_complete(self):
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            with patch.object(sys,'argv',['bench','first-forward','--vm-off-confirmed','--preflight','MOCK','--session',tmp]),patch.object(p,'preflight',return_value={}),patch.object(sys.stdin,'isatty',return_value=True),patch.object(p.hw,'main'):
                with self.assertRaises(SystemExit):p.main()
            result=json.loads(next(Path(tmp).glob('first-forward_*/operator_result.json')).read_text())
            self.assertFalse(result['trial_sequence_complete'])
    def test_verify_preflight_never_accesses_device(self):
        with patch.object(sys,'argv',['bench','verify-preflight','--preflight','MOCK']),patch.object(p,'preflight',return_value={}) as preflight,patch.object(p.hw,'main') as device,contextlib.redirect_stdout(io.StringIO()):
            p.main();preflight.assert_called_once();device.assert_not_called()
    def test_stale_output_proof_not_sufficient_for_feedback_confirmation(self):
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            c=p.Capture('first-forward',self.image);out=Path(tmp);self.arm(c,out)
            c(self.running(9),out,None);self.assertTrue(c.output_proof)
            c(self.running(9.2,stby=0,ccr1=0,ccr2=0,output_inhibited=1,monitor_state=2,speed_right_millirpm=10000,speed_left_millirpm=10000),out,None)
            self.assertIsNone(c.feedback_proof);self.assertFalse(c.release_cued)
    def test_main_state_driven_trial_uses_powered_capture_and_never_flash_reset(self):
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            def fake(c):
                self.assertEqual(sys.argv[sys.argv.index('--phase')+1],'powered')
                self.assertEqual(sys.argv[sys.argv.index('--seconds')+1],'180')
                self.assertEqual(sys.argv[sys.argv.index('--manifest')+1],str(p.M))
                self.assertNotIn('--flash',sys.argv);self.assertNotIn('-rst',sys.argv)
                out=Path(sys.argv[sys.argv.index('--session')+1])/'capture_mock';out.mkdir()
                c(self.e(0),out,None);c(self.e(2),out,None)
                c.confirm.confirmed=True;c(self.e(3),out,None);c(self.e(5),out,None)
                c(self.e(11,intent=1),out,None);c(self.running(12,start_ms=12000),out,None)
                c(self.running(12.3,start_ms=12000,monitor_state=2,speed_right_millirpm=15000,speed_left_millirpm=16000),out,None)
                c(self.e(13,starts=1,generation=1,request=1,session_lo=3),out,None)
                self.assertIs(c(self.e(14.4,starts=1,generation=1,request=1,session_lo=3),out,None),False)
            with patch.object(sys,'argv',['bench','first-forward','--vm-off-confirmed','--preflight','MOCK','--session',tmp]),patch.object(p,'preflight',return_value={}),patch.object(sys.stdin,'isatty',return_value=True),patch.object(p,'TerminalConfirm',return_value=Confirm()),patch.object(p.hw,'main',side_effect=fake),patch.object(p.policy.subprocess,'run',side_effect=AssertionError('No device')):
                p.main()
            result=json.loads(next(Path(tmp).glob('first-forward_*/operator_result.json')).read_text())
            self.assertTrue(result['trial_sequence_complete']);self.assertIsNone(result['error'])
            self.assertIn('no automatic powered PASS',result['hardware_acceptance'])
    def test_negative_encoder_feedback_never_completes_startup_goal(self):
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            c=p.Capture('first-forward',self.image);out=Path(tmp);self.arm(c,out)
            c(self.running(9,monitor_state=2,speed_right_millirpm=-10000,speed_left_millirpm=10000),out,None)
            self.assertIsNone(c.feedback_proof);self.assertFalse(c.release_cued)
            c(self.running(10,monitor_state=2,speed_right_millirpm=-10000,speed_left_millirpm=10000),out,None)
            self.assertTrue(c.release_cued);self.assertIsNone(c.feedback_proof)
    def test_output_without_new_start_counter_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            c=p.Capture('first-forward',self.image);out=Path(tmp);self.arm(c,out)
            with self.assertRaisesRegex(RuntimeError,'without new START'):
                c(self.running(9,starts=0,generation=0,request=0),out,None)
    def test_baseline_k0_uses_fresh_proof_in_current_session_not_initial_epoch(self):
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            c=p.Capture('baseline-vm-off',self.image);out=Path(tmp)
            c(self.e(0,icr_state=3,icr_fault=2),out,None)
            c(self.e(1,icr_state=3,icr_fault=2,session_lo=3,sequence=20),out,None)
            self.assertNotIn('k0',c.op.done)
            c(self.e(2,icr_state=3,icr_fault=2,session_lo=3,sequence=21),out,None)
            self.assertIn('k0',c.op.done)
            c(self.e(3,icr_state=0,session_lo=4),out,None)
            c(self.e(4,session_lo=4),out,None)
            self.assertIs(c(self.e(6,session_lo=4),out,None),False)
            self.assertTrue(c.baseline_pass())
    def test_rx_only_frozen_sequence_never_cues_k0(self):
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            c=p.Capture('baseline-vm-off',self.image);out=Path(tmp)
            for t in [0,1,10,29]:c(self.e(t,icr_state=3,icr_fault=2,sequence=0,comm_soft=1,comm_hard=1),out,None)
            self.assertNotIn('k0',c.op.done);self.assertFalse(c.baseline_pass())
            with self.assertRaisesRegex(RuntimeError,'window expired'):c(self.e(31,icr_state=3,icr_fault=2,sequence=0,comm_soft=1,comm_hard=1),out,None)
    def test_recovery_session_change_does_not_reset_window_or_prove_freshness(self):
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            c=p.Capture('baseline-vm-off',self.image);out=Path(tmp)
            c(self.e(0,icr_state=3,icr_fault=2),out,None)
            c(self.e(29,icr_state=3,icr_fault=2,session_lo=3,sequence=900),out,None)
            self.assertNotIn('k0',c.op.done)
            c(self.e(29.5,icr_state=3,icr_fault=2,session_lo=3,sequence=900),out,None)
            self.assertNotIn('k0',c.op.done)
            with self.assertRaisesRegex(RuntimeError,'window expired'):c(self.e(31,icr_state=3,icr_fault=2,session_lo=3,sequence=901),out,None)

class CombinedTests(unittest.TestCase):
    e=Tests.e
    running=Tests.running
    @classmethod
    def setUpClass(cls):
        v=p.policy.load(p.M);cls.image=next(x for x in v['profiles']['powered']['artifacts'] if x['path'].endswith('.bin'))
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.out=Path(self.tmp.name)
        redir=contextlib.redirect_stdout(io.StringIO());redir.__enter__();self.addCleanup(redir.__exit__,None,None,None)
        self.confirm=Confirm();self.c=p.FirstForward(self.image,self.confirm)
    def send(self,t,**changes):return self.c(self.e(t,**changes),self.out,lambda _:self.fail('No reset/flash/device command allowed'))
    def live_ready(self):
        self.send(0);self.send(2);self.assertEqual(self.c.phase,'WAIT_VM_ON')
    def confirm_VM(self):
        self.live_ready();self.confirm.confirmed=True;self.send(3);self.send(5)
        self.assertEqual(self.c.trial.phase,'WAIT_PRESS')
    def test_no_press_before_explicit_vm_confirmation(self):
        self.live_ready();self.send(20)
        self.assertNotIn('press',[e['cue'] for e in self.c.op.events]);self.assertIsNone(self.c.power_confirmation)
    def test_early_terminal_input_cannot_skip_power_cue(self):
        self.confirm.confirmed=True;self.live_ready();self.assertFalse(self.confirm.confirmed)
        self.send(3);self.assertEqual(self.c.phase,'WAIT_VM_ON')
    def test_fresh_recovery_k0_only_while_VM_OFF(self):
        self.send(0,icr_fault=2,icr_state=3,sequence=0)
        self.send(1,icr_fault=2,icr_state=3,sequence=0)
        self.assertNotIn('k0',[e['cue'] for e in self.c.op.events])
        self.send(2,icr_fault=2,icr_state=3,sequence=1)
        self.assertIn('k0',[e['cue'] for e in self.c.op.events])
        self.send(3,session_lo=3,recoveries=1);self.send(5,session_lo=3,recoveries=1)
        self.assertEqual(self.c.phase,'WAIT_VM_ON');self.assertTrue(self.c.baseline.baseline_pass())
    def test_runtime_restart_after_power_cue_aborts_before_press(self):
        self.live_ready()
        with self.assertRaisesRegex(RuntimeError,'Runtime/session changed'):
            self.send(3,tick=100,sample_id=1,session_hi=44,icr_fault=2,icr_state=3,sequence=0)
        self.assertTrue(self.c.abort_context['counter_rollback']);self.assertIsNone(self.c.trial.initial)
    def test_session_change_without_reset_still_retires_power_proof(self):
        self.live_ready()
        with self.assertRaisesRegex(RuntimeError,'Runtime/session changed'):self.send(3,session_lo=3,comm_soft=1)
        self.assertFalse(self.c.abort_context['counter_rollback'])
    def test_fault_at_power_on_has_explicit_reason_and_no_K0(self):
        self.live_ready()
        with self.assertRaisesRegex(RuntimeError,'ICR=2'):self.send(3,icr_fault=2,icr_state=3,comm_hard=1)
        self.assertNotIn('k0',[e['cue'] for e in self.c.op.events])
    def test_power_confirmation_deadline_is_bounded(self):
        self.live_ready()
        with self.assertRaisesRegex(RuntimeError,'confirmation window'):self.send(33)
    def test_no_motion_intent_during_VM_switch_phase(self):
        self.live_ready()
        with self.assertRaisesRegex(RuntimeError,'unsafe state'):self.send(3,intent=1)
    def test_delayed_press_gesture_then_normal_stop_retirement_safe_end(self):
        self.confirm_VM();self.send(33,intent=1);self.send(46,intent=1)
        self.c(self.running(47,start_ms=47000),self.out,None)
        self.c(self.running(47.3,start_ms=47000,monitor_state=2,speed_right_millirpm=12000,speed_left_millirpm=12000),self.out,None)
        self.assertTrue(self.c.release_cued)
        self.send(48,starts=1,generation=1,request=1,session_lo=3,comm_hold=1)
        self.send(48.5,starts=1,generation=1,request=1,session_lo=3)
        self.assertIs(self.send(49.8,starts=1,generation=1,request=1,session_lo=3),False)
        self.assertEqual(self.c.phase,'DONE')
        saved=json.loads((self.out/'operator_events.json').read_text())
        for name in ['baseline_done','enable_VM','VM_ON_confirmed','press','direction','release_cut_VM','done']:
            self.assertIn(name,[e['cue'] for e in saved])
    def test_normal_stop_hold_does_not_clear_fault_or_allow_extra_start(self):
        self.confirm_VM();self.send(11,intent=1)
        self.c(self.running(12,start_ms=12000),self.out,None)
        self.c(self.running(13,start_ms=12000),self.out,None)
        with self.assertRaisesRegex(RuntimeError,'TRANSPORT'):
            self.send(14,starts=1,generation=1,request=1,session_lo=3,comm_hold=1,icr_fault=2,icr_state=3)
    def test_release_session_retirement_requires_inhibition_not_cached_movement(self):
        self.confirm_VM();self.send(11,intent=1)
        self.c(self.running(12,start_ms=12000),self.out,None)
        self.c(self.running(13,start_ms=12000),self.out,None)
        with self.assertRaisesRegex(RuntimeError,'Runtime/session changed'):
            self.c(self.running(14,start_ms=12000,session_lo=3),self.out,None)
    def test_cli_requires_VM_OFF_and_interactive_terminal_before_device(self):
        for extra,tty in [([],True),(['--vm-off-confirmed'],False)]:
            with self.subTest(extra=extra,tty=tty),patch.object(sys,'argv',['bench','first-forward','--preflight','MOCK',*extra]),patch.object(sys.stdin,'isatty',return_value=tty),patch.object(p.hw,'main') as device,contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit):p.main()
                device.assert_not_called()
    def test_terminal_confirmation_is_nonblocking_and_rejects_EOF(self):
        confirm=p.TerminalConfirm()
        with patch.object(p.select,'select',return_value=([],[],[])),patch.object(sys.stdin,'readline',side_effect=AssertionError('Must not block')):
            self.assertFalse(confirm.poll())
        with patch.object(p.select,'select',return_value=([sys.stdin],[],[])),patch.object(sys.stdin,'readline',return_value=''):
            with self.assertRaises(RuntimeError):confirm.poll()

class SwitchCheckTests(unittest.TestCase):
    e=Tests.e
    running=Tests.running
    send=CombinedTests.send
    live_ready=CombinedTests.live_ready
    @classmethod
    def setUpClass(cls):
        v=p.policy.load(p.M);cls.image=next(x for x in v['profiles']['powered']['artifacts'] if x['path'].endswith('.bin'))
    def setUp(self):
        CombinedTests.setUp(self);self.c=p.FirstForward(self.image,self.confirm,verify_vm_on=True,vm_on_window=60)
    def confirm_check(self):
        self.live_ready();self.confirm.confirmed=True;self.send(3)
        self.assertEqual(self.c.phase,'VM_ON_OBSERVE')
    def test_check_only_no_press_or_motion_and_normal_early_completion(self):
        self.confirm_check();self.send(12.9)
        self.assertIsNone(self.c.check_pass);self.assertIsNone(self.c.trial.initial)
        self.assertIs(self.send(13),False);self.assertEqual(self.c.phase,'DONE')
        self.assertTrue((self.out/'VM_switch_check.json').exists())
        self.assertIsNone(self.c.trial.initial)
        self.assertFalse(any(e['cue'] in ['press','direction'] for e in self.c.op.events))
        self.assertEqual(self.c.check_pass['delta']['starts'],0)
    def test_at_least_thirty_seconds_to_switch_default_sixty(self):
        self.live_ready();self.send(40);self.assertEqual(self.c.phase,'WAIT_VM_ON')
        self.confirm.confirmed=True;self.send(61.9);self.assertEqual(self.c.phase,'VM_ON_OBSERVE')
        self.assertIs(self.send(72),False)
    def test_check_window_expiration_stops_without_power_phase(self):
        self.live_ready()
        with self.assertRaisesRegex(RuntimeError,'confirmation window'):self.send(62.1)
        self.assertIsNone(self.c.power_confirmation)
    def test_previous_soft_renewal_signature_fails_check_without_press(self):
        self.confirm_check()
        with self.assertRaisesRegex(RuntimeError,'Runtime/session changed'):
            self.send(4,session_lo=3,comm_soft=1,comm_hold=1,icr_state=0)
        self.assertIsNone(self.c.check_pass);self.assertIsNone(self.c.trial.initial)
        self.assertFalse(self.c.abort_context['counter_rollback'])
    def test_any_intent_or_error_in_observation_cannot_pass(self):
        for edit in [dict(intent=1),dict(comm_hold=1),dict(uart_errors=1),dict(parse_errors=1),dict(overflows=1),dict(comm_resyncs=1),dict(icr_fault=2),dict(starts=1),dict(pi_enabled_mask=3)]:
            with self.subTest(edit=edit):
                self.confirm=Confirm();self.c=p.FirstForward(self.image,self.confirm,verify_vm_on=True,vm_on_window=60)
                self.confirm_check()
                with self.assertRaises(RuntimeError):self.send(4,**edit)
                self.assertIsNone(self.c.check_pass);self.assertIsNone(self.c.trial.initial)
    def test_stale_sequence_cannot_pass_ten_second_observation(self):
        self.confirm_check()
        with self.assertRaisesRegex(RuntimeError,'source progress'):self.send(13,sequence=150)
        self.assertIsNone(self.c.check_pass)
    def test_then_forward_requires_check_pass_then_new_press(self):
        self.c=p.FirstForward(self.image,self.confirm,verify_vm_on=True,then_forward=True,vm_on_window=60)
        self.confirm_check();self.send(13);self.assertTrue(self.c.check_pass)
        self.assertNotIn('press',[e['cue'] for e in self.c.op.events]);self.send(15)
        self.assertIn('press',[e['cue'] for e in self.c.op.events]);self.send(21,intent=1)
        self.c(self.running(22,start_ms=22000),self.out,None)
        self.c(self.running(22.3,start_ms=22000,monitor_state=2,speed_right_millirpm=15000,speed_left_millirpm=15000),self.out,None)
        self.send(23,starts=1,generation=1,request=1,session_lo=3)
        self.assertIs(self.send(24.5,starts=1,generation=1,request=1,session_lo=3),False)
        self.assertEqual(self.c.phase,'DONE');self.assertEqual(self.c.check_pass['delta']['starts'],0)
    def test_post_pass_fault_retains_independent_check_evidence(self):
        self.c=p.FirstForward(self.image,self.confirm,verify_vm_on=True,then_forward=True,vm_on_window=60)
        self.confirm_check();self.send(13)
        with self.assertRaises(RuntimeError):self.send(14,session_lo=3,icr_fault=2)
        self.assertTrue(self.c.check_pass);self.assertTrue((self.out/'VM_switch_check.json').exists())
    def test_cli_rejects_bad_window_or_wrong_mode_before_device(self):
        cases=[['vm-on-check','--vm-on-window','29'],['vm-on-check','--vm-on-window','61'],['first-forward','--then-forward']]
        for args in cases:
            with self.subTest(args=args),patch.object(sys,'argv',['bench',*args,'--vm-off-confirmed','--preflight','MOCK']),patch.object(sys.stdin,'isatty',return_value=True),patch.object(p.hw,'main') as hw,contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit):p.main()
                hw.assert_not_called()
    def test_cli_check_only_result_never_claims_motion(self):
        def capture(c):
            self.assertEqual(sys.argv[sys.argv.index('--seconds')+1],'240')
            self.assertEqual(sys.argv[sys.argv.index('--phase')+1],'powered')
            self.assertNotIn('--flash',sys.argv);self.assertNotIn('-rst',sys.argv)
            out=Path(sys.argv[sys.argv.index('--session')+1])/'capture_mock';out.mkdir()
            for t in [0,2]:c(self.e(t),out,None)
            c.confirm.confirmed=True;c(self.e(3),out,None)
            self.assertIs(c(self.e(13),out,None),False)
        with patch.object(sys,'argv',['bench','vm-on-check','--vm-off-confirmed','--preflight','MOCK','--session',str(self.out)]),patch.object(p,'preflight',return_value={}),patch.object(sys.stdin,'isatty',return_value=True),patch.object(p,'TerminalConfirm',return_value=Confirm()),patch.object(p.hw,'main',side_effect=capture):
            p.main()
        result=json.loads(next(self.out.glob('vm-on-check_*/operator_result.json')).read_text())
        self.assertIsNone(result['error']);self.assertTrue(result['VM_switch_check_pass'])
        self.assertFalse(result['trial_sequence_complete']);self.assertFalse(result['then_forward_requested'])
    def test_cli_then_forward_preserves_independent_no_motion_check_proof(self):
        def capture(c):
            out=Path(sys.argv[sys.argv.index('--session')+1])/'capture_mock';out.mkdir()
            for t in [0,2]:c(self.e(t),out,None)
            c.confirm.confirmed=True;c(self.e(3),out,None);c(self.e(13),out,None)
            self.assertTrue((out/'VM_switch_check.json').exists())
            self.assertNotIn('press',[e['cue'] for e in c.op.events])
            c(self.e(15),out,None);c(self.e(21,intent=1),out,None)
            c(self.running(22,start_ms=22000),out,None)
            c(self.running(22.3,start_ms=22000,monitor_state=2,speed_right_millirpm=12000,speed_left_millirpm=12000),out,None)
            c(self.e(23,starts=1,generation=1,request=1,session_lo=3),out,None)
            self.assertIs(c(self.e(24.5,starts=1,generation=1,request=1,session_lo=3),out,None),False)
        with patch.object(sys,'argv',['bench','vm-on-check','--vm-off-confirmed','--then-forward','--vm-on-window','60','--preflight','MOCK','--session',str(self.out)]),patch.object(p,'preflight',return_value={}),patch.object(sys.stdin,'isatty',return_value=True),patch.object(p,'TerminalConfirm',return_value=Confirm()),patch.object(p.hw,'main',side_effect=capture):
            p.main()
        result=json.loads(next(self.out.glob('vm-on-check_*/operator_result.json')).read_text())
        self.assertTrue(result['trial_sequence_complete']);self.assertTrue(result['then_forward_requested'])
        self.assertFalse(result['VM_switch_check_pass']['motion_during_check'])
        self.assertEqual(result['VM_switch_check_pass']['delta']['starts'],0)

class IdleVMOnTests(unittest.TestCase):
    e=Tests.e
    @classmethod
    def setUpClass(cls):
        v=p.policy.load(p.M);cls.image=next(x for x in v['profiles']['powered']['artifacts'] if x['path'].endswith('.bin'))
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.out=Path(self.tmp.name)
        redir=contextlib.redirect_stdout(io.StringIO());redir.__enter__();self.addCleanup(redir.__exit__,None,None,None)
        self.c=p.IdleVMOn(self.image)
    def send(self,t,**changes):
        return self.c(self.e(t,**changes),self.out,lambda _:self.fail('Observer must not issue device commands'))
    def no_motion_cues(self):
        self.assertFalse(any(e['cue'] in ['k0','press','direction','enable_VM'] for e in self.c.op.events))
    def test_ten_seconds_ready_source_and_inhibition_only(self):
        for t in [0,2,9.9]:self.send(t)
        self.assertIsNone(self.c.check_pass);self.assertIs(self.send(10),False)
        self.assertEqual(self.c.phase,'DONE');self.no_motion_cues()
        proof=json.loads((self.out/'VM_idle_check.json').read_text())
        self.assertFalse(proof['motion_during_check']);self.assertFalse(proof['VM_voltage_measured_by_helper'])
        self.assertEqual(proof['delta']['starts'],0);self.assertEqual(proof['delta']['generation'],0)
    def test_initial_idle_wait_and_late_ready_without_press(self):
        self.send(0,icr_state=0);self.send(29,icr_state=0);self.send(30)
        self.assertIs(self.send(40),False);self.no_motion_cues()
    def test_initial_communication_hold_may_resync_without_K0(self):
        self.send(0,icr_state=0,comm_hold=1)
        self.send(2,comm_resyncs=1)
        self.assertIs(self.send(12,comm_resyncs=1),False);self.no_motion_cues()
    def test_any_hard_fault_stops_without_K0_even_with_source_progress(self):
        for fault in [1,2,3,4]:
            self.c=p.IdleVMOn(self.image)
            with self.subTest(fault=fault),self.assertRaisesRegex(RuntimeError,'Idle fault'):
                self.send(0,icr_fault=fault,icr_state=3)
            self.no_motion_cues();self.assertIsNone(self.c.check_pass)
        self.c=p.IdleVMOn(self.image)
        with self.assertRaisesRegex(RuntimeError,'Idle fault'):self.send(0,faults=8)
    def test_new_incidents_or_session_change_never_retry(self):
        for edit in [dict(session_lo=3),dict(recoveries=1),dict(comm_soft=1),dict(comm_hard=1),dict(uart_errors=1),dict(parse_errors=1),dict(overflows=1)]:
            self.c=p.IdleVMOn(self.image);self.send(0)
            with self.subTest(edit=edit),self.assertRaises(RuntimeError):self.send(1,**edit)
            self.assertIsNone(self.c.check_pass);self.no_motion_cues()
    def test_unsafe_output_or_intent_never_accepted(self):
        for edit in [dict(stby=1),dict(ccr1=1),dict(ccr2=1),dict(pi_enabled_mask=3),dict(duty_right=1),dict(duty_left=1),dict(drive_permit=1),dict(authorized=1),dict(output_inhibited=0),dict(intent=1),dict(command=1),dict(starts=1),dict(generation=1)]:
            self.c=p.IdleVMOn(self.image)
            with self.subTest(edit=edit),self.assertRaises(RuntimeError):self.send(0,**edit)
            self.assertIsNone(self.c.check_pass);self.no_motion_cues()
    def test_ready_lost_no_restart_of_observation(self):
        for edit in [dict(icr_state=0),dict(comm_hold=1),dict(comm_resyncs=1),dict(stationary_ms=0)]:
            self.c=p.IdleVMOn(self.image);self.send(0)
            with self.subTest(edit=edit),self.assertRaises(RuntimeError):self.send(1,**edit)
    def test_no_source_progress_or_runtime_reset_cannot_pass(self):
        for edit in [dict(sequence=0),dict(rx_bytes=0),dict(tick=0,sample_id=0)]:
            self.c=p.IdleVMOn(self.image);self.send(1)
            with self.subTest(edit=edit),self.assertRaises(RuntimeError):self.send(11,**edit)
    def test_ready_timeout_and_bad_profile_feedback_fail(self):
        self.send(0,icr_state=0)
        with self.assertRaisesRegex(RuntimeError,'window expired'):self.send(30.1,icr_state=0)
        for edit in [dict(profile=1),dict(version=0),dict(initialized=0),dict(feedback_valid=0)]:
            self.c=p.IdleVMOn(self.image)
            with self.subTest(edit=edit),self.assertRaises(RuntimeError):self.send(0,**edit)
    def test_cli_incompatible_attestations_rejected_before_device(self):
        cases=[['idle-vm-on'],['idle-vm-on','--vm-off-confirmed'],['idle-vm-on','--vm-on-confirmed','--vm-off-confirmed'],['idle-vm-on','--vm-on-confirmed','--then-forward'],['idle-vm-on','--vm-on-confirmed','--vm-on-window','60'],['baseline-vm-off','--vm-on-confirmed']]
        for args in cases:
            with self.subTest(args=args),patch.object(sys,'argv',['bench',*args,'--preflight','MOCK']),patch.object(p.hw,'main') as device,contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit):p.main()
                device.assert_not_called()
        with patch.object(sys,'argv',['bench','idle-vm-on','--vm-on-confirmed']),patch.object(p.hw,'main') as device,contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):p.main()
            device.assert_not_called()
    def test_cli_reuses_capture_and_separates_idle_proof_from_baseline_motion(self):
        def capture(c):
            self.assertEqual(sys.argv[sys.argv.index('--seconds')+1],'50')
            self.assertEqual(sys.argv[sys.argv.index('--phase')+1],'powered')
            self.assertIn('--capture',sys.argv)
            self.assertFalse(any(x in sys.argv for x in ['--flash','-rst','-d']))
            out=Path(sys.argv[sys.argv.index('--session')+1])/'capture_mock';out.mkdir()
            for t in [0,5,10]:c(self.e(t),out,None)
        with patch.object(sys,'argv',['bench','idle-vm-on','--vm-on-confirmed','--preflight','MOCK','--session',str(self.out)]),patch.object(p,'preflight',return_value={}),patch.object(p.hw,'main',side_effect=capture):p.main()
        rec=json.loads(next(self.out.glob('idle-vm-on_*/operator_result.json')).read_text())
        self.assertIsNone(rec['error']);self.assertTrue(rec['VM_idle_check_pass'])
        self.assertIsNone(rec['VM_switch_check_pass']);self.assertFalse(rec['baseline_gate_pass']);self.assertFalse(rec['trial_sequence_complete'])
        self.assertFalse(any(e['cue'] in ['press','direction','k0'] for e in rec['events']))
    def test_incomplete_or_failed_capture_preserves_evidence_not_PASS(self):
        for side_effect in [lambda c:None,RuntimeError('mock transport failure')]:
            with self.subTest(side_effect=side_effect),patch.object(sys,'argv',['bench','idle-vm-on','--vm-on-confirmed','--preflight','MOCK','--session',str(self.out)]),patch.object(p,'preflight',return_value={}),patch.object(p.hw,'main',side_effect=side_effect):
                with self.assertRaises(SystemExit):p.main()
        for file in self.out.glob('idle-vm-on_*/operator_result.json'):
            rec=json.loads(file.read_text());self.assertIsNotNone(rec['error']);self.assertIsNone(rec['VM_idle_check_pass'])
            self.assertTrue((file.parent/'operator_manifest.json').exists())

class BridgeCandidatePreflightTests(unittest.TestCase):
    def fixture(self,root):
        parent=p.policy.load(p.M);candidate=json.loads(json.dumps(parent))
        candidate['esp_builds']['bridge']['host_fixture_updated']=True
        candidate['retained_peers']={'update':'bridge-only','parent_manifest':str(p.M),'parent_manifest_sha256':p.hw.sha(p.M)}
        manifest=root/'candidate.json';manifest.write_text(json.dumps(candidate))
        hand=root/'hand.json';hand.write_text(json.dumps({'manifest_sha256':p.hw.sha(p.M),'combined_logical_mapping':{k:'Logical direction mapping Hardware PASS' for k in p.policy.DIRECTIONS}}))
        baseline=root/'baseline.json';baseline.write_text(json.dumps({'mode':'baseline-vm-off','manifest_sha256':p.hw.sha(p.M),'baseline_gate_pass':True,'error':None}))
        (root/'operator_manifest.json').write_text(json.dumps({'manifest_sha256':p.hw.sha(p.M),'files':{'baseline.json':{'bytes':baseline.stat().st_size,'sha256':p.hw.sha(baseline)}}}))
        path=root/'preflight.json';path.write_text(json.dumps({'gates':{k:True for k in p.GATES},'hand_vmoff_evidence':str(hand),'power_protection_record':str(hand),'powered_profile_VM_OFF_baseline':str(baseline)}))
        return candidate,manifest,path,baseline
    def test_retained_Hand_and_STM32_history_without_claiming_new_Bridge_baseline(self):
        with tempfile.TemporaryDirectory() as tmp:
            _,manifest,path,_=self.fixture(Path(tmp));before=path.read_bytes()
            with patch.object(p.hw,'main',side_effect=AssertionError('No device')):record=p.preflight(path,manifest)
            self.assertIn('new Bridge still requires the live',record['candidate_provenance']['scope'])
            self.assertEqual(path.read_bytes(),before)
    def test_changed_Hand_STM32_or_parent_hash_cannot_reuse_acceptance(self):
        for target in ['Hand','STM32','parent']:
            with self.subTest(target=target),tempfile.TemporaryDirectory() as tmp:
                candidate,manifest,path,_=self.fixture(Path(tmp))
                if target=='Hand':candidate['esp_builds']['hand']['changed_fixture']=True
                elif target=='STM32':candidate['profiles']['powered']['changed_fixture']=True
                else:candidate['retained_peers']['parent_manifest_sha256']='0'*64
                manifest.write_text(json.dumps(candidate))
                with self.assertRaises(AssertionError):p.preflight(path,manifest)
    def test_no_retention_or_tampered_baseline_cannot_pass(self):
        for kind in ['missing_proof','tampered_baseline']:
            with self.subTest(kind=kind),tempfile.TemporaryDirectory() as tmp:
                candidate,manifest,path,baseline=self.fixture(Path(tmp))
                if kind=='missing_proof':candidate.pop('retained_peers');manifest.write_text(json.dumps(candidate))
                else:baseline.write_text(baseline.read_text()+' ')
                with self.assertRaises(AssertionError):p.preflight(path,manifest)

class ReleaseReport:
    def __init__(self,answer=None):self.answer=answer;self.armed=False
    def arm(self):self.armed=True
    def poll(self,report=False):return self.answer

class DirectionStopTests(unittest.TestCase):
    """Host fixtures only: no audio process, programmer or physical PASS."""
    running=Tests.running
    @classmethod
    def setUpClass(cls):Tests.setUpClass();cls.image=Tests.image
    def e(self,t,**changes):
        values=dict(icr_stops=10,first_valid=1,first_tick=1234)
        values.update(changes);return Tests.e(self,t,**values)
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.out=Path(self.tmp.name)
        redir=contextlib.redirect_stdout(io.StringIO());redir.__enter__();self.addCleanup(redir.__exit__,None,None,None)
        self.new()
    def new(self,direction='backward'):
        self.direction=direction;self.confirm=Confirm();self.report=ReleaseReport()
        self.c=p.FirstForward(self.image,self.confirm,direction=direction,release_stop=True,
                              report=self.report,vm_on_window=60)
    def send(self,t,**changes):return self.c(self.e(t,**changes),self.out,None)
    def armed(self):
        self.send(0);self.send(2);self.confirm.confirmed=True;self.send(3);self.send(5);self.send(11,intent=1)
        self.assertEqual(self.c.trial.phase,'WAIT_GESTURE')
    def moving(self,t,confirmed=False,**changes):
        command,right,left,_=p.policy.DIRECTIONS[self.direction]
        values=dict(command=command,target_right_millirpm=right,target_left_millirpm=left,start_ms=12000,
                    motion_state={'backward':3,'left':4,'right':5}[self.direction],
                    duty_right=150 if right>0 else -150,duty_left=150 if left>0 else -150)
        if confirmed:values.update(monitor_state=2,speed_right_millirpm=15000 if right>0 else -15000,
                                   speed_left_millirpm=15000 if left>0 else -15000)
        values.update(changes);return self.c(self.running(t,**values),self.out,None)
    def stopped(self,t,**changes):
        values=dict(starts=1,generation=1,request=1,session_lo=3,icr_stops=11)
        values.update(changes);return self.send(t,**values)
    def observed_stop(self):
        self.armed();self.moving(12);self.moving(12.3,confirmed=True);self.stopped(13)
    def test_three_directions_and_release_independent_evidence(self):
        for direction in ['backward','left','right']:
            with self.subTest(direction=direction):
                self.new(direction);self.observed_stop()
                self.assertTrue(self.c.trial.feedback_proof);self.assertTrue(self.c.trial.stop_proof)
                self.assertEqual(self.c.trial.stop_proof['STOP_counter_delta'],1)
                self.assertFalse(self.c.trial.stop_proof['physical_release_time_measured'])
                self.stopped(14.1);self.assertEqual(self.c.trial.phase,'WAIT_REPORT')
                self.assertTrue(self.report.armed);self.assertIsNone(self.c.trial.operator_report)
                self.report.answer=(True,True);self.assertIs(self.stopped(20),False)
                self.assertEqual(self.c.phase,'DONE');self.assertEqual(self.c.trial.ending['snapshot']['first_tick'],1234)
    def test_motion_state_values_match_the_actual_C_enum(self):
        header=(R/'firmware/stm32_controller/MotionControl/Inc/motion_controller.h').read_text()
        values=header.split('typedef enum {',1)[1].split('} motion_state_t;',1)[0]
        names=[n.strip() for n in values.split(',')]
        for direction,name in [('forward','MOTION_FORWARD'),('backward','MOTION_BACKWARD'),('left','MOTION_TURN_LEFT'),('right','MOTION_TURN_RIGHT')]:
            self.assertEqual(p.Capture('first-forward',self.image,direction=direction).motion_state,names.index(name))
    def test_FORWARD_state_cannot_stand_in_for_other_direction_states(self):
        for direction in ['backward','left','right']:
            with self.subTest(direction=direction):
                self.new(direction);self.armed()
                with self.assertRaisesRegex(RuntimeError,'START/targets proof inconsistent'):self.moving(12,motion_state=2)
                self.assertIsNone(self.c.trial.start_proof)
    def test_real_saved_direction_captures_reproduce_old_bug_and_accept_correct_state(self):
        base=R/'docs/testing/evidence/B_LITE/hardware/powered_bench/bridge_uart_recovery_retest'
        cases=[('backward','pvh5rnxx'),('backward','yqku7blz'),('backward','weh4j1j7'),
               ('left','u2xsbxo3'),('left','wwhp83io'),('right','cwdxoy5b')]
        for direction,suffix in cases:
            parent=base/('first-'+direction+'_'+suffix)
            result=json.loads((parent/'operator_result.json').read_text())
            rows=[json.loads(line) for line in next(parent.glob('capture_*/snapshots.jsonl')).read_text().splitlines()]
            confirm_tick=result['state_driven']['power_on_confirmation']['snapshot']['tick']
            for old_bug in [True,False]:
                with self.subTest(case=parent.name,old_bug=old_bug):
                    confirm=Confirm();capture=p.FirstForward(self.image,confirm,direction=direction,release_stop=True,report=ReleaseReport(),vm_on_window=60)
                    if old_bug:capture.trial.motion_state=2
                    failure=None
                    for row in rows:
                        if row['snapshot']['tick']==confirm_tick:confirm.confirmed=True
                        try:capture(row,self.out,None)
                        except RuntimeError as ex:failure=repr(ex);break
                    if old_bug:self.assertEqual(failure,result['error'])
                    else:
                        self.assertIsNone(failure);self.assertIsNotNone(capture.trial.start_proof)
                        self.assertIsNone(capture.trial.stop_proof);self.assertIsNone(capture.trial.ending)
    def test_cue_alone_is_not_release_and_active_trial_is_bounded(self):
        self.armed();self.moving(12);self.moving(12.3,confirmed=True)
        self.assertTrue(self.c.release_cued);self.assertIsNone(self.c.trial.stop_proof)
        self.moving(14.9,confirmed=True)
        with self.assertRaisesRegex(RuntimeError,'Release not observed'):self.moving(15,confirmed=True)
        self.assertIsNone(self.c.trial.stop_proof);self.assertIsNone(self.c.trial.ending)
    def test_stop_before_release_cue_is_recorded_without_auto_PASS(self):
        self.armed();self.moving(12);self.stopped(12.2,comm_hold=1)
        self.assertFalse(self.c.release_cued);self.assertTrue(self.c.trial.stop_proof)
        self.stopped(12.3);self.stopped(13.4)
        self.report.answer=(True,True)
        with self.assertRaisesRegex(RuntimeError,'Motion/Monitor proof incomplete'):self.stopped(14)
    def test_no_STOP_counter_cannot_be_attributed_to_release(self):
        self.armed();self.moving(12);self.moving(12.3,confirmed=True)
        with self.assertRaises(RuntimeError):self.stopped(13,icr_stops=10)
        self.assertIsNone(self.c.trial.stop_proof)
    def test_new_soft_error_fault_or_capacity_never_becomes_release_PASS(self):
        for edit in [dict(comm_soft=1),dict(comm_hard=1),dict(uart_errors=1),dict(parse_errors=1),dict(overflows=1),dict(icr_fault=2),dict(icr_fault=4,faults=8)]:
            with self.subTest(edit=edit):
                self.new();self.armed();self.moving(12);self.moving(12.3,confirmed=True)
                with self.assertRaises(RuntimeError):self.stopped(13,**edit)
                self.assertIsNone(self.c.trial.stop_proof)
    def test_wrong_target_command_and_signed_speed_cannot_pass(self):
        for edit in [dict(command=1),dict(target_right_millirpm=30000),dict(target_left_millirpm=30000)]:
            with self.subTest(edit=edit):
                self.new();self.armed()
                with self.assertRaises(RuntimeError):self.moving(12,**edit)
                self.assertIsNone(self.c.trial.start_proof)
        self.new();self.armed();self.moving(12)
        self.moving(12.3,confirmed=True,speed_right_millirpm=15000)
        self.assertIsNone(self.c.trial.feedback_proof)
    def test_human_preparation_windows_do_not_require_fast_switch_or_reading(self):
        self.send(0);self.send(2);self.send(50);self.assertEqual(self.c.phase,'WAIT_VM_ON')
        self.confirm.confirmed=True;self.send(60);self.send(62);self.send(86,intent=1)
        self.assertEqual(self.c.trial.phase,'WAIT_GESTURE')
        self.moving(100,start_ms=100000);self.moving(100.4,confirmed=True,start_ms=100000)
        self.assertTrue(self.c.trial.feedback_proof)
    def test_report_is_after_inhibition_and_stationary_and_cannot_autocomplete(self):
        self.observed_stop();self.stopped(14.1,stationary_ms=0)
        self.assertFalse(self.report.armed);self.assertNotIn('cut_VM',self.c.trial.op.done)
        self.stopped(15);self.stopped(16.1)
        self.assertTrue(self.report.armed);self.stopped(40)
        self.assertEqual(self.c.trial.phase,'WAIT_REPORT');self.assertIsNone(self.c.trial.ending)
        with self.assertRaisesRegex(RuntimeError,'window expired'):self.stopped(77)
    def test_physical_VM_cut_or_wrong_direction_report_remains_PARTIAL(self):
        for answer in [(True,False),(False,True),(False,False)]:
            with self.subTest(answer=answer):
                self.new();self.observed_stop();self.stopped(14.1);self.report.answer=answer
                with self.assertRaisesRegex(RuntimeError,'Operator reports PARTIAL'):self.stopped(20)
                self.assertEqual(self.c.trial.operator_report['direction_correct'],answer[0])
                self.assertEqual(self.c.trial.operator_report['button_release_stopped_before_VM_cut'],answer[1])
    def test_no_auto_resume_or_second_START_after_STOP(self):
        self.observed_stop()
        with self.assertRaises(RuntimeError):self.stopped(13.2,starts=2,generation=2)
        self.assertIsNone(self.c.trial.ending)
    def test_outputs_returning_after_stop_are_not_a_safe_ending(self):
        self.observed_stop()
        with self.assertRaises(RuntimeError):self.moving(13.2,confirmed=True,session_lo=3,icr_stops=11)
        self.assertIsNone(self.c.trial.ending)
    def test_first_fault_cannot_authorize_or_be_erased_by_host(self):
        self.observed_stop();self.stopped(14.1);self.report.answer=(True,True);self.stopped(20)
        self.assertEqual(self.c.trial.ending['snapshot']['first_valid'],1)
        self.assertEqual(self.c.trial.ending['snapshot']['first_tick'],1234)
    def test_terminal_report_rejects_missing_or_ambiguous_input(self):
        report=p.TerminalConfirm()
        with patch.object(p.select,'select',return_value=([],[],[])):self.assertIsNone(report.poll(report=True))
        for value in ['', '\n', 'yes\n', 'yes maybe\n']:
            with patch.object(p.select,'select',return_value=([sys.stdin],[],[])),patch.object(sys.stdin,'readline',return_value=value),self.assertRaises(RuntimeError):report.poll(report=True)
        with patch.object(p.select,'select',return_value=([sys.stdin],[],[])),patch.object(sys.stdin,'readline',return_value='yes no\n'):
            self.assertEqual(report.poll(report=True),(True,False))
    def test_terminal_only_has_no_audio_dependency(self):
        self.assertFalse(hasattr(p,'Speech'));self.assertFalse(hasattr(p,'CueOperator'))
        self.assertNotIn('spd-say',Path(p.__file__).read_text())
        self.assertNotIn('audible_cues_and_cutoff_plan_ready',p.GATES)
    def test_retired_audio_mode_rejected_before_device(self):
        for args in [['direction-stop'],['first-backward','--audible-cues-confirmed']]:
            with patch.object(sys,'argv',['bench',*args]),patch.object(p.hw,'main') as device,contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):p.main()
            device.assert_not_called()
    def test_new_cli_guards_before_device(self):
        for args in [['first-backward'],['first-left','--vm-off-confirmed'],['first-right','--vm-off-confirmed','--preflight','MOCK','--then-forward']]:
            with self.subTest(args=args),patch.object(sys,'argv',['bench',*args]),patch.object(sys.stdin,'isatty',return_value=True),patch.object(p.hw,'main') as device,contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit):p.main()
                device.assert_not_called()
    def test_cli_evidence_and_two_independent_observations(self):
        def capture(c):
            self.assertEqual(sys.argv[sys.argv.index('--seconds')+1],'300')
            self.assertIn('--startup-vm-off-confirmed',sys.argv)
            self.assertNotIn('--flash',sys.argv);self.c=c
            self.c.confirm=self.confirm;self.c.trial.report=self.report
            self.observed_stop();self.stopped(14.1);self.report.answer=(True,True);self.stopped(20)
        with patch.object(sys,'argv',['bench','first-backward','--vm-off-confirmed','--preflight','MOCK','--session',str(self.out)]),patch.object(p,'preflight',return_value={}),patch.object(sys.stdin,'isatty',return_value=True),patch.object(p.hw,'main',side_effect=capture):p.main()
        result=json.loads(next(self.out.glob('first-backward_*/operator_result.json')).read_text())
        self.assertIsNone(result['error']);self.assertTrue(result['trial_sequence_complete'])
        evidence=result['direction_STOP_evidence'];self.assertTrue(evidence['motion_evidence_saved'])
        self.assertTrue(evidence['release_STOP_evidence_complete_for_review']);self.assertFalse(evidence['hardware_PASS_automatic'])
        self.assertFalse(evidence['physical_STOP_latency_measured'])
    def test_cli_preserves_direction_evidence_when_release_attestation_fails(self):
        def capture(c):
            self.c=c;self.c.confirm=self.confirm;self.c.trial.report=self.report
            self.observed_stop();self.stopped(14.1);self.report.answer=(True,False);self.stopped(20)
        with patch.object(sys,'argv',['bench','first-backward','--vm-off-confirmed','--preflight','MOCK','--session',str(self.out)]),patch.object(p,'preflight',return_value={}),patch.object(sys.stdin,'isatty',return_value=True),patch.object(p.hw,'main',side_effect=capture),self.assertRaises(SystemExit):p.main()
        result=json.loads(next(self.out.glob('first-backward_*/operator_result.json')).read_text())
        self.assertIsNotNone(result['error']);self.assertFalse(result['trial_sequence_complete'])
        self.assertTrue(result['direction_STOP_evidence']['direction_evidence_complete_for_review'])
        self.assertFalse(result['direction_STOP_evidence']['release_STOP_evidence_complete_for_review'])
    def test_cli_interrupt_preserves_partial_evidence_without_acceptance(self):
        with patch.object(sys,'argv',['bench','first-right','--vm-off-confirmed','--preflight','MOCK','--session',str(self.out)]),patch.object(p,'preflight',return_value={}),patch.object(sys.stdin,'isatty',return_value=True),patch.object(p.hw,'main',side_effect=KeyboardInterrupt()),self.assertRaises(SystemExit):p.main()
        result=json.loads(next(self.out.glob('first-right_*/operator_result.json')).read_text())
        self.assertEqual(result['error'],'KeyboardInterrupt()');self.assertFalse(result['trial_sequence_complete'])
        self.assertFalse(result['direction_STOP_evidence']['motion_evidence_saved'])
        self.assertTrue(next(self.out.glob('first-right_*/operator_manifest.json')).is_file())
    def test_three_simple_modes_use_the_original_FirstForward_orchestration(self):
        for direction in ['backward','left','right']:
            def capture(c):
                self.assertIsInstance(c,p.FirstForward);self.assertIsInstance(c.trial,p.Capture)
                self.assertEqual(c.trial.direction,direction);self.assertTrue(c.trial.release_stop)
                self.assertEqual(c.vm_on_window,60)
                raise KeyboardInterrupt()
            with self.subTest(direction=direction),patch.object(sys,'argv',['bench','first-'+direction,'--vm-off-confirmed','--preflight','MOCK','--session',str(self.out)]),patch.object(p,'preflight',return_value={}),patch.object(sys.stdin,'isatty',return_value=True),patch.object(p.hw,'main',side_effect=capture),self.assertRaises(SystemExit):p.main()

if __name__=='__main__':unittest.main()
