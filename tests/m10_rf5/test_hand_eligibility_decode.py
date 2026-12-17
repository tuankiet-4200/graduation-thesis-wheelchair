"""Pure decoder checks using actual retained native Hand-loop diagnostic output."""
from pathlib import Path
import json,sys,unittest
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
from m10_hand_eligibility_decode import decode,summary
E=R/'docs/testing/evidence/M10_TRIPLE_CLICK/eligibility_20261218_01/host_01'
O=R/'docs/testing/evidence/M10_TRIPLE_CLICK/hand_diag_build_20261218_01'
class Tests(unittest.TestCase):
 def line(self,cause,mode='hand'):
  return next(l for l in (E/('hand_gesture_elig_'+mode+'_'+cause+'.log')).read_text().splitlines() if 'CLICK REJECT' in l)
 def test_each_actual_main_loop_mask_decodes_to_failed_predicates(self):
  expected=dict(rf=['RF_challenge_fresh_lt120ms'],radio=['radio_healthy'],available=['mailbox_available'],ready=['IMU_snapshot_ready'],sample=['IMU_have_sample'],stale=['IMU_sample_age_le60ms'],transition=['IMU_snapshot_ready','gesture_state_valid','not_transitioning'],direction=['neutral_command_zero'],state=['gesture_state_valid'])
  for mode in ('hand','voice'):
   for cause,failed in expected.items():
    with self.subTest(mode=mode,cause=cause):
     r=decode(self.line(cause,mode));self.assertEqual(r['diagnostic_status'],'COMPLETE');self.assertEqual(r['failed_predicates'],failed);self.assertEqual(r['observer_press_elapsed_ms'],9);self.assertEqual(r['completed_clicks'],1)
 def test_ages_debounce_and_state_are_from_current_snapshot(self):
  r=decode(self.line('rf'));self.assertEqual((r['RF_challenge_age_ms'],r['IMU_sample_age_ms']),(120,1));self.assertEqual(r['gesture_state'],'NEUTRAL');self.assertEqual(r['debounce'],dict(click_observer='RELEASED',ordinary_before='RELEASED',ordinary_after='NEED_RELEASE'));self.assertFalse(r['ordinary_active_before']);self.assertFalse(r['mode_control_hold'])
 def test_failed_mailbox_does_not_prove_true_IMU_state(self):
  r=decode(self.line('available'));self.assertFalse(r['mailbox_available']);self.assertFalse(r['snapshot_fields_are_from_successful_mailbox_read']);self.assertIn('untrusted/default',summary(r))
 def test_old_missing_or_malformed_snapshot_does_not_invent_predicates(self):
  old='CLICK REJECT t=14767 p=9 g=0 total=358 n=1 why=ELIGIBILITY_LOST'
  r=decode(old);self.assertEqual(r['diagnostic_status'],'INCOMPLETE');self.assertIsNone(r['failed_predicates']);self.assertIn('unavailable',summary(r))
  r=decode(self.line('rf').replace('e=3fb','e=ffff'));self.assertEqual(r['diagnostic_status'],'MALFORMED')
 def test_all_pass_mask_on_rejection_is_flagged_inconsistent(self):
  r=decode(self.line('rf').replace('e=3fb','e=3ff'));self.assertEqual(r['diagnostic_status'],'INCONSISTENT_ALL_PASS_ON_REJECT');self.assertIn('unresolved',summary(r));self.assertIn('previous failure cause is not inferred',summary(r))
if __name__=='__main__':
 r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests));(O/'decoder_tests.json').write_text(json.dumps(dict(tests=r.testsRun,failures=len(r.failures),errors=len(r.errors),hardware_execution=False),indent=2)+'\n');sys.exit(not r.wasSuccessful())
