"""Focused current-candidate app integration; virtual network/audio/peripherals."""
import unittest
import test_interactive_voice as platform_tests
from voice_control.udp_transport import UDPClient, TransportError


class LaptopIntegrationTests(unittest.TestCase):
    setUp = platform_tests.InteractivePlatformTests.setUp
    speech = platform_tests.InteractivePlatformTests.speech
    confirm = platform_tests.InteractivePlatformTests.confirm
    drive = platform_tests.InteractivePlatformTests.drive

    def test_invalid_speech_retires_pending_confirmation_before_any_ARM(self):
        self.speech();old_id=self.app.session.pending_id
        self.speech('forward and backward')
        self.app.key(f'/confirm {old_id}',self.n.clock())
        self.assertIsNone(self.app.session.pending)
        self.assertEqual(self.n.sent,[])
        self.assertEqual(self.n.lib.vs_starts(),0)

    def test_missing_ARM_ACK_never_STARTs(self):
        self.n.drop_authorities={'AUTHORIZED'}
        self.speech();self.confirm();self.drive(.6)
        self.assertEqual(self.n.lib.vs_starts(),0)
        self.assertNotIn('START',[r['type'] for _,r in self.n.sent])
        self.assertTrue(self.app.blocked)

    def test_missing_START_ACK_stops_one_uncertain_execution_and_never_replays(self):
        self.n.drop_authorities={'ACCEPTED'}
        self.speech();self.confirm();self.drive(.6)
        self.assertEqual(self.n.lib.vs_starts(),1)
        self.assertFalse(self.n.lib.vs_authorized())
        self.assertTrue(self.app.blocked)
        self.assertNotIn('KEEP',[r['type'] for _,r in self.n.sent])

    def test_feedback_interrupt_and_recovery_cannot_automatically_restart(self):
        self.speech();self.confirm();self.drive(.1)
        self.n.drop_feedback=True;self.drive(.6)
        self.assertTrue(self.app.blocked)
        self.assertFalse(self.n.lib.vs_authorized())
        self.n.drop_feedback=False;before=len(self.n.sent);self.drive(.5)
        self.assertEqual(len(self.n.sent),before)
        self.speech('backward');self.confirm()
        self.assertEqual(self.n.lib.vs_starts(),1)
        self.app.key('/resume',self.n.clock());self.drive(.1)
        self.assertEqual(self.n.lib.vs_starts(),1)
        self.speech('backward');self.confirm()
        self.assertEqual(self.n.lib.vs_starts(),2)
        self.app.close()

    def test_application_exit_during_ACTIVE_stops_and_closes(self):
        self.speech();self.confirm();self.drive(.15)
        self.app.close();self.n.advance(.6)
        self.assertFalse(self.n.lib.vs_authorized())
        self.assertFalse(self.n.lib.vs_output())
        self.assertEqual(self.n.lib.vs_starts(),1)
        self.assertIsNone(self.app.client)
        self.assertIn('CLOSE',[r['type'] for _,r in self.n.sent])

    def test_mode_change_then_VOICE_return_requires_fresh_speech_and_confirmation(self):
        self.speech();self.confirm();self.drive(.1)
        self.n.lib.vs_mode(1);self.drive(.6)
        self.assertFalse(self.n.lib.vs_authorized())
        self.n.lib.vs_mode(4);self.drive(.1)
        self.assertEqual(self.n.lib.vs_starts(),1)
        self.app.key('/resume',self.n.clock());self.drive(.1)
        self.assertEqual(self.n.lib.vs_starts(),1)
        self.speech('backward');self.confirm()
        self.assertEqual(self.n.lib.vs_starts(),2)
        self.app.close()

    def test_genuine_monitor_startup_fault_remains_latched_after_resume(self):
        self.n.lib.vs_encoder_hold(1)
        self.speech();self.confirm();self.drive(.7)
        self.assertTrue(self.n.lib.vs_fault())
        self.assertTrue(self.n.lib.vs_first_fault())
        self.assertFalse(self.n.lib.vs_output())
        self.assertTrue(self.app.blocked)
        self.app.key('/resume',self.n.clock());self.speech();self.confirm();self.drive(.1)
        self.assertEqual(self.n.lib.vs_starts(),1)
        self.assertTrue(self.n.lib.vs_fault())

    def test_turn_target_completes_once_without_renewing_the_four_second_budget(self):
        self.speech('turn left');self.confirm();self.drive(4.3)
        terminals=[r for r in self.logs if r['event']=='TERMINAL']
        self.assertEqual(terminals[-1]['state'],'COMPLETED')
        self.assertEqual(self.n.lib.vs_starts(),1)
        self.assertFalse(self.n.lib.vs_authorized())
        self.assertFalse(self.n.lib.vs_fault())
        self.assertIsNone(self.app.client)

    def test_new_ARM_before_stationary_is_refused_then_requires_fresh_confirmation(self):
        self.speech();self.confirm();self.drive(.2)
        self.workers.signals.stop();self.app.poll()
        early=UDPClient(profile='B_LITE_DEVICE');early.socket=self.n
        with self.assertRaisesRegex(TransportError,'CENTRAL_REJECTED'):
            early.open()
        self.assertEqual(self.n.lib.vs_starts(),1)
        self.assertFalse(self.n.lib.vs_authorized())
        self.drive(.5);self.speech('backward');self.confirm()
        self.assertEqual(self.n.lib.vs_starts(),2)
        self.app.close()


if __name__=='__main__':
    unittest.main(verbosity=2)
