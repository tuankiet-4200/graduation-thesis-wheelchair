"""Deterministic current-PC contract regressions; scripted replies, no sockets.

These characterize the existing single-flight client, not a pipeline fix.
The companion test_keep_contract.c exercises actual Bridge/STM32 authority.
"""
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

VOICE_ROOT = Path(os.environ.get("M92_VOICE_ROOT", str(
    Path(__file__).resolve().parents[3] / "graduation-thesis-voice")))
sys.path.insert(0, str(VOICE_ROOT / "tools/voice"))
from voice_control.core import Parser, Session
from voice_control.pc_protocol import decode_request, encode_response
from voice_control.udp_transport import UDPClient, UDPSink, TransportError, next_keep_at


class Clock:
    now = 100.0

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.now += max(0, seconds)


class ScriptedSocket:
    def __init__(self, clock, handler):
        self.clock, self.handler = clock, handler
        self.sent, self.replies = [], []
        self.timeout = 0

    def queue(self, delay, response):
        self.replies.append((self.clock.now + delay,
                             encode_response(response, "B_LITE_DEVICE")))
        self.replies.sort(key=lambda item: item[0])

    def send(self, raw):
        request = decode_request(raw)
        self.sent.append((self.clock.now, request))
        self.handler(request)
        return len(raw)

    def settimeout(self, seconds):
        self.timeout = seconds

    def recv(self, size):
        deadline = self.clock.now + self.timeout
        if not self.replies or self.replies[0][0] > deadline:
            self.clock.now = deadline
            raise TimeoutError("scripted lost reply")
        when, raw = self.replies.pop(0)
        self.clock.now = max(self.clock.now, when)
        return raw[:size]


class KeepClientContract(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.client = UDPClient(profile="B_LITE_DEVICE")
        self.sock = ScriptedSocket(self.clock, self.normal)
        self.client.socket = self.sock
        self.time_patch = patch("voice_control.udp_transport.time.monotonic", self.clock.monotonic)
        self.time_patch.start()
        self.addCleanup(self.time_patch.stop)

    def response(self, request, authority, beacon=2039615):
        active = authority in ("ACCEPTED", "CONTINUING")
        token = (f"6858755ebc473491{beacon:08x}{request['request']:08x}"
                 if active or authority == "AUTHORIZED" else "")
        return dict(v=1, kind="B_LITE_DEVICE", bridge="RECEIVED",
                    session=request["session"], request=request["request"], source="VOICE",
                    status="ACK", authority=authority,
                    reason="AUTHORITY_REVOKED" if authority == "REVOKED" else "OK",
                    mode="VOICE", state="ACTIVE" if active else "IDLE",
                    active=2 if active else 0, token=token)

    def normal(self, request):
        authority = dict(OPEN="AUTHORIZED", START="ACCEPTED", KEEP="CONTINUING",
                         STOP="STOPPED", CLOSE="CLOSED")[request["type"]]
        self.sock.queue(.01, self.response(request, authority))

    def start(self):
        self.client.start(Parser().parse("forward"))

    def test_measured_113ms_spike_blocks_cadence_and_terminal_revocation_latches(self):
        # Recorded RTTs and RESULT clocks; not a network/STM32 simulator.
        script = {1: (.111953, "AUTHORIZED", 2039415),
                  2: (.030633, "ACCEPTED", 2039516),
                  3: (.038602, "CONTINUING", 2039557),
                  4: (.113045, "CONTINUING", 2039615),
                  5: (.023591, "REVOKED", 2039728)}
        issued = {}

        def measured(request):
            delay, authority, beacon = script[request["request"]]
            response = self.response(request, authority, beacon)
            issued[request["request"]] = response["token"]
            self.sock.queue(delay, response)

        self.sock.handler = measured
        self.start()
        for _ in range(3):
            self.clock.sleep(next_keep_at(self.client.last_send, self.clock.now, .05) - self.clock.now)
            self.client.keep()
        sends = self.sock.sent
        gaps = [sends[i][0] - sends[i-1][0] for i in (2, 3, 4)]
        for actual, expected in zip(gaps, (.05, .05, .113045)):
            self.assertAlmostEqual(actual, expected, places=8)
        for _, request in sends[1:]:
            self.assertEqual(request["token"], issued[request["request"]-1])
        self.assertEqual(self.client.state, "REVOKED")
        self.assertEqual((self.client.active, self.client.token), (0, ""))
        before = len(sends)
        with self.assertRaises(TransportError):
            self.client.keep()
        with self.assertRaises(TransportError):
            self.start()
        self.assertEqual(len(sends), before)  # no replay/reopen after revoke

    def test_late_duplicate_and_wrong_session_reply_do_not_roll_token_back(self):
        self.start()
        self.client.keep()
        old = self.response(self.sock.sent[-1][1], "CONTINUING", 2039557)

        def delayed(request):
            other = self.response(request, "CONTINUING", 2039558)
            other["session"] = "b" * 32
            self.sock.queue(.001, other)
            self.sock.queue(.002, old)
            self.sock.queue(.003, old)
            self.sock.queue(.113045, self.response(request, "CONTINUING", 2039615))

        self.sock.handler = delayed
        sent_at = self.clock.now
        self.client.keep()
        self.assertAlmostEqual(self.clock.now - sent_at, .113045)
        self.assertEqual(self.client.token, "6858755ebc473491001f1f3f00000004")
        self.assertEqual(self.client.last_response["request"], 4)

    def test_timeout_cancels_authority_sends_stop_and_never_replays_start(self):
        self.start()

        def lost(request):
            if request["type"] == "KEEP":
                self.sock.queue(.2, self.response(request, "CONTINUING"))
            else:
                self.normal(request)

        self.sock.handler = lost
        with self.assertRaises(TransportError):
            self.client.keep()
        self.assertEqual(self.client.state, "UNCERTAIN")
        self.assertEqual((self.client.active, self.client.token), (0, ""))
        self.assertEqual([r["type"] for _, r in self.sock.sent], ["OPEN", "START", "KEEP", "STOP"])
        before = len(self.sock.sent)
        self.clock.sleep(.3)  # delayed KEEP reply is now queued; cannot restart sender
        for action in (self.client.keep, self.start):
            with self.assertRaises(TransportError):
                action()
        self.assertEqual(len(self.sock.sent), before)
        self.client.stop()  # ignores old KEEP/STOP IDs; explicit restrictive STOP still works
        self.assertEqual(self.client.state, "STOPPED")
        self.assertEqual((self.client.active, self.client.token), (0, ""))

    def test_explicit_stop_clears_local_authority_before_send_and_ignores_old_ack(self):
        self.start()
        self.client.keep()
        old = self.response(self.sock.sent[-1][1], "CONTINUING", 2039557)

        def stopping(request):
            self.assertEqual(request["type"], "STOP")
            self.assertNotIn("token", request)
            self.assertEqual((self.client.active, self.client.token), (0, ""))
            self.sock.queue(.001, old)
            self.sock.queue(.113045, self.response(request, "STOPPED"))

        self.sock.handler = stopping
        self.client.stop()
        self.assertEqual(self.client.state, "STOPPED")
        before = len(self.sock.sent)
        with self.assertRaises(TransportError):
            self.client.keep()
        self.assertEqual(len(self.sock.sent), before)

    def test_invalid_token_or_active_ack_is_uncertain_with_restrictive_stop(self):
        for bad in ({"token": "not-a-proof"}, {"active": 99}):
            with self.subTest(bad=bad):
                self.setUp_client_for_subcase()
                self.start()

                def corrupt(request):
                    if request["type"] == "KEEP":
                        response = self.response(request, "CONTINUING")
                        response.update(bad)
                        # Deliberately bypass encoder validation for a corrupted datagram.
                        import json
                        self.sock.replies.append((self.clock.now + .01, json.dumps(response).encode()))
                    else:
                        self.normal(request)

                self.sock.handler = corrupt
                with self.assertRaises(TransportError):
                    self.client.keep()
                self.assertEqual(self.client.state, "UNCERTAIN")
                self.assertEqual((self.client.active, self.client.token), (0, ""))
                self.assertEqual(self.sock.sent[-1][1]["type"], "STOP")

    def setUp_client_for_subcase(self):
        self.client = UDPClient(profile="B_LITE_DEVICE")
        self.sock = ScriptedSocket(self.clock, self.normal)
        self.client.socket = self.sock

    def test_confirmation_consumed_once_and_expiry_never_opens_transport(self):
        session = Session(sink=UDPSink(self.client), clock=self.clock.monotonic)
        session.recognize("forward")
        self.assertFalse(self.sock.sent)
        pending = session.pending_id
        self.assertTrue(session.confirm(pending))
        self.assertFalse(session.confirm(pending))
        self.assertEqual([r["type"] for _, r in self.sock.sent], ["OPEN", "START"])
        session.stop()
        before = len(self.sock.sent)
        session.recognize("forward")
        self.clock.sleep(10)
        self.assertFalse(session.confirm(session.pending_id))
        self.assertEqual(len(self.sock.sent), before)


if __name__ == "__main__":
    unittest.main(verbosity=2)
