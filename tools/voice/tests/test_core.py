import random
import unittest
from pathlib import Path
from voice_control.core import Command, Intent, Parser, Session, MockSink, normalize

ROOT = Path(__file__).resolve().parents[1]


class ParserTests(unittest.TestCase):
    def setUp(self):
        self.parser = Parser()

    def test_entire_shared_grammar(self):
        self.assertEqual(len(self.parser.commands), 70)
        for phrase, expected in self.parser.commands.items():
            with self.subTest(phrase=phrase):
                self.assertEqual(self.parser.parse(phrase), expected)
                self.assertEqual(self.parser.parse(" \t" + phrase.upper() + ".\n"), expected)
                self.assertEqual(self.parser.parse(phrase + "!"), expected)

    def test_required_examples(self):
        for text, expected in [
            ("Move forward half a meter.", Command(Intent.FORWARD, 500)),
            ("Go backward two meters.", Command(Intent.BACKWARD, 2000)),
            ("Turn left ninety degrees.", Command(Intent.TURN_LEFT, angle_deg=90)),
            ("Turn right ninety degrees.", Command(Intent.TURN_RIGHT, angle_deg=90)),
            ("Stop the wheelchair.", Command(Intent.STOP)),
        ]:
            self.assertEqual(self.parser.parse(text), expected)

    def test_shared_rejections_cannot_dispatch(self):
        lines = (ROOT / "shared/rejected.txt").read_text().splitlines()
        for text in ["", " \t\n", None, "x" * 161, "stop\x00", "ſtop", *lines]:
            if isinstance(text, str) and text.startswith("#"):
                continue
            with self.subTest(text=text):
                session = Session(self.parser)
                self.assertIsNone(session.recognize(text))
                self.assertFalse(session.confirm(session.pending_id))
                self.assertEqual(session.sink.events, [])

    def test_conflicts_and_negations_never_match_substrings(self):
        for phrase in self.parser.commands:
            for other in self.parser.commands:
                for text in (phrase + " and " + other, phrase + ". " + other):
                    with self.assertRaises(ValueError):
                        self.parser.parse(text)
            for prefix in ("do not ", "never ", "I said "):
                with self.assertRaises(ValueError):
                    self.parser.parse(prefix + phrase)

    def test_random_noise_does_not_dispatch(self):
        rng = random.Random(407)
        for _ in range(1000):
            text = "".join(rng.choice("abcdef012345 +-?!\x00") for _ in range(rng.randrange(200)))
            s = Session(self.parser)
            s.recognize(text)
            s.confirm(s.pending_id)
            self.assertEqual(s.sink.events, [])

    def test_schema_revalidates(self):
        for c in [Command("FORWARD", 500), Command(Intent.FORWARD, 0),
                  Command(Intent.FORWARD, 500.0), Command(Intent.FORWARD, True),
                  Command(Intent.STOP, 500), Command(Intent.TURN_LEFT, 500, 90),
                  Command(Intent.TURN_RIGHT, angle_deg=89), Command(Intent.BACKWARD, 4000)]:
            with self.assertRaises(ValueError):
                c.validate()


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.now = 100.0
        self.s = Session(clock=lambda: self.now)

    def pending(self):
        self.s.recognize("move forward half a meter")
        self.assertEqual(self.s.state, "PENDING_CONFIRMATION")
        self.assertEqual(self.s.sink.events, [])
        return self.s.pending_id

    def test_confirm_exactly_once(self):
        token = self.pending()
        self.assertTrue(self.s.confirm(token))
        self.assertFalse(self.s.confirm(token))
        self.assertEqual(self.s.sink.events, [{"kind": "MOCK_ONLY", "intent": "FORWARD", "distance_mm": 500}])
        self.assertEqual(self.s.history[-6:], ["RECOGNIZED", "PARSED", "VALIDATED", "PENDING_CONFIRMATION", "CONFIRMED", "MOCK_OUTPUT"])

    def test_timeout_boundary(self):
        token = self.pending()
        self.now += 10
        self.assertFalse(self.s.confirm(token))
        self.assertEqual(self.s.state, "TIMED_OUT")
        self.assertEqual(self.s.sink.events, [])

    def test_confirm_before_deadline(self):
        token = self.pending()
        self.now += 9.999
        self.assertTrue(self.s.confirm(token))

    def test_cancellation(self):
        token = self.pending()
        self.s.cancel()
        self.assertFalse(self.s.confirm(token))

    def test_invalid_replaces_pending(self):
        token = self.pending()
        self.s.recognize("garbage")
        self.assertFalse(self.s.confirm(token))
        self.assertEqual(self.s.sink.events, [])

    def test_stale_confirmation_rejects_new_pending(self):
        token = self.pending()
        self.s.recognize("go backward two meters")
        self.assertFalse(self.s.confirm(token))
        self.assertFalse(self.s.confirm(self.s.pending_id))
        self.assertEqual(self.s.sink.events, [])

    def test_stop_revokes_pending(self):
        token = self.pending()
        self.s.stop()
        self.assertFalse(self.s.confirm(token))
        self.assertEqual(self.s.sink.events, [{"kind": "MOCK_ONLY", "intent": "STOP"}])

    def test_recognized_stop_is_immediate(self):
        self.pending()
        self.s.recognize("Stop.")
        self.assertIsNone(self.s.pending)
        self.assertEqual(self.s.sink.events[-1]["intent"], "STOP")

    def test_failure_clears_pending(self):
        token = self.pending()
        self.s.fail("microphone error")
        self.assertFalse(self.s.confirm(token))
        self.assertEqual(self.s.state, "ERROR")

    def test_sink_failure_not_retried(self):
        class Broken(MockSink):
            def emit(self, command):
                raise OSError("failed")
        self.s.sink = Broken()
        token = self.pending()
        self.assertFalse(self.s.confirm(token))
        self.assertEqual(self.s.state, "ERROR")
        self.assertFalse(self.s.confirm(token))

    def test_invalid_timeout(self):
        for timeout in (0, -1, float("nan"), float("inf"), 61):
            with self.assertRaises(ValueError):
                Session(timeout=timeout)


if __name__ == "__main__":
    unittest.main()
