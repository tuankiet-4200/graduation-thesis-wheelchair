"""Frozen V3 owner + fake clients/clocks only. No mic, UDP, model or device."""
import unittest
import test_interactive as retained

class Coordination(unittest.TestCase):
    def setUp(self):
        self.f=retained.InteractiveTests();self.f.setUp()
    def starts(self):return sum(x[0]=='START' for x in self.f.calls)
    def test_pending_pause_mode_roundtrip_resume_requires_new_speech_and_confirm(self):
        f=self.f;f.speech();old=f.app.session.pending_id
        f.app.key('/pause',f.clock());self.assertIsNone(f.app.session.pending)
        self.assertTrue(f.app.paused);self.assertFalse(f.w.signals.enabled.is_set())
        # Out-of-band central mode roundtrip cannot arm anything in this paused PC.
        f.app.key(f'/confirm {old}',f.clock());self.assertEqual(self.starts(),0)
        f.app.key('/resume',f.clock());f.app.key(f'/confirm {old}',f.clock())
        self.assertEqual(self.starts(),0);self.assertIsNone(f.app.session.pending)
        f.speech();self.assertEqual(self.starts(),0);f.confirm();self.assertEqual(self.starts(),1)
    def test_audio_acquired_before_resume_boundary_cannot_restore_pending(self):
        f=self.f;f.speech();old=f.app.session.pending_id;captured=f.clock()
        f.app.key('/pause',f.clock());f.clock.advance(.1);f.app.key('/resume',f.clock())
        f.speech('forward',started=captured-.2,ended=captured)
        self.assertIsNone(f.app.session.pending);f.app.key(f'/confirm {old}',f.clock());self.assertEqual(self.starts(),0)
    def test_mode_revocation_and_recovery_require_resume_then_new_confirmation(self):
        f=self.f;f.start();f.app.client.terminal='REVOKED';f.app.poll()
        self.assertTrue(f.app.blocked);self.assertIsNone(f.app.client)
        f.speech();f.confirm();self.assertEqual(self.starts(),1)
        f.app.key('/resume',f.clock());self.assertEqual(self.starts(),1)
        f.speech();self.assertEqual(self.starts(),1);f.confirm();self.assertEqual(self.starts(),2)
    def test_uncoordinated_idle_pending_has_no_mode_subscription_but_no_automatic_start(self):
        f=self.f;f.speech();pending=f.app.session.pending_id
        # No client or mode subscription exists for idle pending speech. This
        # characterizes a coordination limit; do not claim automatic cancellation.
        f.app.poll();self.assertEqual(f.app.session.pending_id,pending)
        self.assertIsNone(f.app.client);self.assertFalse(f.calls)
        f.app.key('/pause',f.clock());self.assertIsNone(f.app.session.pending)
        self.assertEqual(self.starts(),0)
    def test_uncertain_feedback_stop_does_not_rearm_from_resume_or_old_audio(self):
        f=self.f;f.start();f.app.client.stop_ok=False;f.w.signals.stop();f.app.poll()
        self.assertTrue(f.app.blocked);self.assertEqual(self.starts(),1)
        f.app.key('/resume',f.clock());self.assertEqual(self.starts(),1)
        self.assertIsNone(f.app.session.pending)

if __name__=='__main__':unittest.main(verbosity=2)
