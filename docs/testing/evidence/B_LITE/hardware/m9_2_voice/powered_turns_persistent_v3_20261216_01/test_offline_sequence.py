"""Focused fake-only observer and retained V3 pause/resume tests; no worker/device start."""
from pathlib import Path
import copy,importlib.util,json,sys,tempfile,unittest
P=Path(__file__).resolve().parent;R=Path('/home/kietnt/Projects/graduation-thesis-wheelchair');V=Path('/home/kietnt/Projects/graduation-thesis-voice')
sys.path.insert(0,str(P));sys.path.insert(0,str(V/'tools/voice'))
from turn_sequence import TurnSequence
from session_support import StopSession,campaign_check

def event(name,**kw):return dict(event=name,**kw)
def prefix():
    s=TurnSequence()
    for e in [event('STARTUP'),event('READY'),event('PENDING_CONFIRMATION',command={'intent':'TURN_LEFT','angle_deg':90}),event('CONFIRM_RESULT',response={'authority':'ACCEPTED','state':'ACTIVE','mode':'VOICE','active':2}),event('TERMINAL',state='COMPLETED',response={'authority':'COMPLETED'}),event('TRANSPORT_END',request_trace=[{'type':'START','authority':'ACCEPTED'}]),event('STOP',confirmed=True,reason='operator pause before mode change'),event('PAUSED',STOP_confirmed=True)]:s.feed(e)
    return s
class ObserverTests(unittest.TestCase):
    def test_two_turn_sequence(self):
        s=prefix();s.permit_right(100.)
        for e in [event('LISTENING',at_monotonic_s=101.),event('PENDING_CONFIRMATION',command={'intent':'TURN_RIGHT','angle_deg':90}),event('CONFIRM_RESULT',response={'authority':'ACCEPTED','state':'ACTIVE','mode':'VOICE','active':2}),event('TERMINAL',state='COMPLETED',response={'authority':'COMPLETED'}),event('TRANSPORT_END',request_trace=[{'type':'START','authority':'ACCEPTED'}])]:s.feed(e)
        s.finish();self.assertEqual(len(s.starts),2)
    def test_no_right_pending_before_gate(self):
        with self.assertRaises(StopSession):prefix().feed(event('PENDING_CONFIRMATION',command={'intent':'TURN_RIGHT','angle_deg':90}))
    def test_no_resume_before_gate(self):
        with self.assertRaises(StopSession):prefix().feed(event('LISTENING',at_monotonic_s=101.))
    def test_queued_early_resume_not_promoted_by_later_gate(self):
        s=prefix();s.permit_right(100.)
        with self.assertRaises(StopSession):s.feed(event('LISTENING',at_monotonic_s=99.))
    def test_wrong_direction_and_angle(self):
        for cmd in ({'intent':'TURN_RIGHT','angle_deg':90},{'intent':'TURN_LEFT','angle_deg':45},{'intent':'BACKWARD','continuous':True}):
            with self.subTest(cmd=cmd),self.assertRaises(StopSession):
                s=TurnSequence();s.feed(event('READY'));s.feed(event('PENDING_CONFIRMATION',command=cmd))
    def test_limit_fault_stop_do_not_count_as_completed(self):
        for kind in ('LIMIT','FAULT','STOPPED'):
            with self.subTest(kind=kind),self.assertRaises(StopSession):prefix().feed(event('TERMINAL',state=kind,response={'authority':kind}))
    def test_repeated_confirmation_blocked(self):
        with self.assertRaises(StopSession):prefix().feed(event('CONFIRM_RESULT',response={'authority':'ACCEPTED'}))
    def test_extra_start_blocked(self):
        with self.assertRaises(StopSession):prefix().feed(event('TRANSPORT_END',request_trace=[{'type':'START','authority':'ACCEPTED'}]))
    def test_restart_and_ready_duplication_blocked(self):
        for name in ('STARTUP','READY'):
            with self.subTest(name=name),self.assertRaises(StopSession):prefix().feed(event(name))
    def test_failure_and_timeout_no_resume_recovery(self):
        for name in ('FAIL_CLOSED','UNCERTAIN','ASR_TIMEOUT_RECOVERABLE','ASR_TIMEOUT_RECOVERED'):
            with self.subTest(name=name),self.assertRaises(StopSession):prefix().feed(event(name))
    def test_worker_failure_preserved(self):
        with self.assertRaises(StopSession):prefix().feed(event('WORKER_DIAGNOSTICS',diagnostics={'first_exception':{'exception':'AudioError'}}))
    def test_quit_before_two_completed_is_incomplete(self):
        with self.assertRaises(StopSession):prefix().finish()
    def test_capture_rejects_repeated_start_wrong_targets_generation(self):
        row=json.loads((R/'docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_remaining_directions_v3_20261216_01/capture/snapshots.jsonl').read_text().splitlines()[0]);base=copy.deepcopy(row['snapshot'])
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'pc/left').mkdir(parents=True);(root/'pc/left/started.json').write_text('{}')
            row['snapshot'].update(command=3,starts=base['starts']+1,icr_starts=base['icr_starts']+1,generation=base['generation']+1,target_right_millirpm=30000,target_left_millirpm=-30000)
            campaign_check(root,row,base)
            for key,val in [('starts',base['starts']+2),('target_right_millirpm',-30000),('generation',base['generation']+2),('command',4),('comm_hard',1)]:
                bad=copy.deepcopy(row);bad['snapshot'][key]=val
                with self.subTest(key=key),self.assertRaises(StopSession):campaign_check(root,bad,base)
class RetainedRuntimeTests(unittest.TestCase):
    def test_actual_V3_owner_pause_settle_manual_resume_two_intents(self):
        spec=importlib.util.spec_from_file_location('retained_interactive_fakes',V/'tools/voice/tests/test_interactive.py');f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f)
        t=f.InteractiveTests();t.setUp();workers=t.w
        t.speech('turn left');self.assertFalse(t.calls);t.confirm();self.assertEqual(sum(x[0]=='START' for x in t.calls),1)
        t.clients[-1].terminal='COMPLETED';t.drive(.05)
        self.assertIsNone(t.app.client);t.app.key('/pause',t.clock());self.assertTrue(t.app.paused);self.assertFalse(t.w.signals.enabled.is_set())
        t.speech('turn right');t.drive(7.);self.assertIsNone(t.app.session.pending);self.assertEqual(sum(x[0]=='START' for x in t.calls),1)
        t.app.key('/resume',t.clock());t.drive(.1);self.assertEqual(sum(x[0]=='START' for x in t.calls),1)
        t.speech('turn right');self.assertEqual(t.app.session.pending_id,2);self.assertEqual(sum(x[0]=='START' for x in t.calls),1)
        t.confirm();self.assertEqual(sum(x[0]=='START' for x in t.calls),2)
        t.clients[-1].terminal='COMPLETED';t.drive(.05);self.assertIsNone(t.app.client)
        self.assertIs(t.app.workers,workers);self.assertEqual(sum(x[0]=='ARM' for x in t.calls),2)
        self.assertEqual([e['state'] for e in t.reports if e['event']=='TERMINAL'],['COMPLETED','COMPLETED'])
    def test_segmenter_boundary_flush_keeps_calibration(self):
        from voice_control.interactive_audio import Segmenter
        s=Segmenter(.008,.20,2.)
        for i in range(70):s._startup_frame({'ended_monotonic_s':100.+(i+1)*.02,'dc_pcm':0.,'rms_pcm':20.,'saturated_samples':0})
        self.assertTrue(s.calibrated);before=s.startup_diagnostics();s.flush(wait_for_silence=False)
        self.assertTrue(s.calibrated);self.assertEqual(s.startup_diagnostics(),before)
if __name__=='__main__':unittest.main()
