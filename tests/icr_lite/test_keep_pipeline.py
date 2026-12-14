"""Real PC + production Bridge/STM32 C codec/core over a virtual delayed network.

No authority mock, sockets, HAL, hardware or wall-clock sleeps. UART is immediate
here; native contract tests separately cover its bounded wait/queue/STOP handling.
"""
import ctypes
import heapq
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
VOICE = Path(os.environ.get("M92_VOICE_ROOT", str(ROOT.parent / "graduation-thesis-voice")))
sys.path.insert(0, str(VOICE / "tools/voice"))
from voice_control.core import Parser, Session
from voice_control.udp_transport import UDPClient, UDPSink, TransportError, next_keep_at


class Network:
    def __init__(self):
        self.lib = ctypes.CDLL(str(ROOT / "tests/icr_lite/build/keep_pipeline.so"))
        self.lib.kp_receive.argtypes = (ctypes.c_char_p, ctypes.c_size_t, ctypes.c_uint32,
                                       ctypes.c_char_p, ctypes.c_size_t)
        self.lib.kp_receive.restype = ctypes.c_size_t
        self.now, self.base, self.next_id = 100.0, 100.0, 0
        self.events, self.inbox, self.sent, self.results = [], [], [], []
        self.lib.kp_init(self.ms())
        self.timeout, self.blocking = .15, True
        self.delays = {1: .111953, 2: .030633, 3: .038602, 4: .113045, 5: .023591}
        # One admissible split consistent with measured central gaps101/41/58ms;
        # this is a fixture, not an attribution of the real network latency.
        self.up = {1: .027, 2: .016, 3: .007, 4: .015}
        self.drop, self.duplicates = set(), set()
        self.mutate = lambda reply: reply
        self.before_send = lambda request: None

    def ms(self):
        return 2000000 + int(round((self.now-self.base)*1000))

    def monotonic(self):
        return self.now

    def schedule(self, delay, action):
        self.next_id += 1
        heapq.heappush(self.events, (self.now+delay, self.next_id, action))

    def advance(self, seconds):
        end = self.now+max(0, seconds)
        while self.now < end-1e-10:
            step = min(end, self.now+.001, self.events[0][0] if self.events else end)
            self.now = max(self.now, step)
            self.lib.kp_tick(self.ms())
            while self.events and self.events[0][0] <= self.now+1e-10:
                _, _, action = heapq.heappop(self.events)
                action()
        self.now = end

    def send(self, raw):
        request = json.loads(raw)
        self.before_send(request)
        self.sent.append((self.now, request))
        up = self.up.get(request["request"], .005)
        rtt = self.delays.get(request["request"], .020)

        def receive():
            out = ctypes.create_string_buffer(513)
            length = self.lib.kp_receive(raw, len(raw), self.ms(), out, len(out))
            if not length:
                return
            reply = json.loads(out.raw[:length])
            self.results.append(reply)
            if request["request"] in self.drop:
                return
            reply = self.mutate(reply)
            data = json.dumps(reply).encode()
            self.schedule(max(0, rtt-up), lambda: self.inbox.append(data))
            if request["request"] in self.duplicates:
                self.schedule(max(0, rtt-up)+.010, lambda: self.inbox.append(data))

        self.schedule(up, receive)
        return len(raw)

    def settimeout(self, timeout):
        self.timeout, self.blocking = timeout, True

    def setblocking(self, value):
        self.blocking = value

    def recv(self, size):
        if self.blocking:
            deadline = self.now+self.timeout
            while not self.inbox and self.now < deadline-1e-10:
                next_at = min(deadline, self.events[0][0] if self.events else deadline)
                self.advance(next_at-self.now)
            if not self.inbox:
                raise TimeoutError("virtual network timeout")
        elif not self.inbox:
            raise BlockingIOError
        return self.inbox.pop(0)[:size]


class KeepPipelineTests(unittest.TestCase):
    def setUp(self):
        self.net = Network()
        self.client = UDPClient(profile="B_LITE_DEVICE")
        self.client.socket = self.net
        patcher = patch("voice_control.udp_transport.time.monotonic", self.net.monotonic)
        patcher.start()
        self.addCleanup(patcher.stop)

    def start(self):
        sink = UDPSink(self.client)
        session = Session(sink=sink, clock=self.net.monotonic)
        session.recognize("forward")
        self.assertFalse(self.net.sent)  # confirmation still gates OPEN/START
        self.assertTrue(session.confirm(session.pending_id), session.error)
        self.assertFalse(session.confirm(session.pending_id))
        return session

    def drive(self, seconds):
        end = self.net.now+seconds
        while self.net.now < end and self.client.active:
            self.net.advance(.001)
            self.client.pump_keep()

    def assert_stopped_no_replay(self):
        before = len(self.net.sent)
        self.net.advance(.3)
        for _ in range(3):
            self.assertEqual(self.client.pump_keep(), [])
        with self.assertRaises(TransportError):
            self.client.start(Parser().parse("forward"))
        self.assertEqual(len(self.net.sent), before)
        self.assertFalse(self.client.active)
        self.assertEqual(self.client.token, "")
        self.assertFalse(self.client.pending)
        self.assertFalse(self.net.lib.kp_authorized())

    def test_measured_113ms_downlink_spike_preserves_50ms_sends_and_authority(self):
        self.start()
        self.drive(.8)
        self.assertEqual(self.client.state, "ACTIVE")
        self.assertTrue(self.net.lib.kp_authorized())
        self.assertEqual(self.net.lib.kp_starts(), 1)
        self.assertEqual(self.net.lib.kp_soft(), 0)
        sends = [t for t, r in self.net.sent if r["type"] in ("START", "KEEP")]
        for first, second in zip(sends, sends[1:]):
            self.assertLess(second-first, .052)
            self.assertGreaterEqual(second-first, .0499)
        self.assertTrue(any(t["request"] == 4 and t["rtt_ms"] >= 113
                            for t in self.client.request_trace if t["rtt_ms"] is not None))
        self.client.stop()
        self.assertEqual(self.client.state, "STOPPED")
        self.assert_stopped_no_replay()

    def test_synchronous_control_revokes_with_the_same_real_c_and_network_fixture(self):
        self.start()
        for _ in range(3):
            self.net.advance(next_keep_at(self.client.last_send, self.net.now, .05)-self.net.now)
            self.client.keep()
        self.assertEqual(self.client.state, "REVOKED")
        self.assertEqual(self.net.lib.kp_soft(), 1)
        self.assertEqual(self.net.lib.kp_starts(), 1)
        self.assert_stopped_no_replay()

    def test_reordered_duplicate_ack_does_not_roll_proof_or_last_response_back(self):
        self.net.duplicates = {3, 4, 5}
        self.start()
        self.drive(.2)
        # ACK5 (23ms) overtakes ACK4 (113ms); latest proof remains ACK5.
        self.assertGreaterEqual(self.client.last_response["request"], 5)
        newest = self.client._proof_request
        self.drive(.04)  # ACK4 arrives late but below its original150ms deadline
        self.assertGreaterEqual(self.client._proof_request, newest)
        self.assertEqual(self.client.last_response["token"], self.client.token)
        self.assertEqual(self.client.state, "ACTIVE")
        self.client.stop()

    def test_stop_with_multiple_outstanding_cancels_before_send(self):
        self.start()
        self.drive(.14)
        self.assertTrue(self.client.pending)

        def before(request):
            if request["type"] == "STOP":
                self.assertEqual(self.client.state, "STOPPING")
                self.assertFalse(self.client.pending)
                self.assertFalse(self.client.active)
                self.assertEqual(self.client.token, "")
        self.net.before_send = before
        self.client.stop()
        self.assertEqual(self.client.state, "STOPPED")
        self.assert_stopped_no_replay()

    def test_hand_stop_retires_session_and_delayed_active_ack_cannot_restore_it(self):
        self.start()
        self.drive(.12)
        self.net.lib.kp_hand_stop(self.net.ms())
        try:
            self.drive(.2)
        except TransportError:
            pass  # STATUS epoch invalidation may precede correlated terminal RESULT
        self.assertIn(self.client.state, ("REVOKED", "REJECTED", "UNCERTAIN"))
        self.assert_stopped_no_replay()

    def test_central_reboot_cancels_context_no_automatic_reopen(self):
        self.start()
        self.drive(.12)
        self.net.lib.kp_reboot(self.net.ms())
        with self.assertRaises(TransportError):
            self.drive(.2)
        self.assert_stopped_no_replay()
        self.assertEqual(sum(r["type"] == "OPEN" for _, r in self.net.sent), 1)

    def test_lost_old_ack_times_out_even_when_newer_keeps_succeed(self):
        self.net.drop = {4}
        self.start()
        with self.assertRaises(TransportError):
            self.drive(.4)
        self.assertEqual(self.client.state, "UNCERTAIN")
        self.assert_stopped_no_replay()

    def test_all_acks_lost_stops_when_no_received_proof_is_fresh(self):
        self.net.drop = set(range(3, 20))
        self.start()
        with self.assertRaisesRegex(TransportError, "proof"):
            self.drive(.4)
        self.assert_stopped_no_replay()
        self.assertLessEqual(self.client.keep_sent, 2)

    def test_uplink_113ms_reordering_stops_safely_instead_of_replaying(self):
        self.net.up[4] = .113045
        self.start()
        with self.assertRaises(TransportError):
            self.drive(.4)
        self.assert_stopped_no_replay()
        ids = [r["request"] for _, r in self.net.sent if r["type"] == "KEEP"]
        self.assertEqual(len(ids), len(set(ids)))

    def test_unissued_or_expired_token_cannot_keep_authority(self):
        for token in ("a"*32, "6858755ebc473491001f1edc00000002"):
            with self.subTest(token=token):
                self.client.token = token
                self.client.state = "ACTIVE"
                self.client.active = 2
                self.client._proof_origin = self.net.now-.121
                with self.assertRaisesRegex(TransportError, "proof"):
                    self.client.pump_keep()
                self.assertFalse(any(r["type"] == "KEEP" for _, r in self.net.sent))
                self.assertFalse(self.client.active)

    def test_context_or_token_serial_mutation_is_uncertain_and_cancels(self):
        self.start()
        self.net.mutate = lambda reply: {**reply, "token": "b"*32} if reply["authority"] == "CONTINUING" else reply
        with self.assertRaises(TransportError):
            self.drive(.2)
        self.assertEqual(self.client.state, "UNCERTAIN")
        self.assert_stopped_no_replay()

    def test_150ms_ack_boundary_is_uncertain(self):
        self.net.delays[4] = .150
        self.start()
        with self.assertRaises(TransportError):
            self.drive(.4)
        self.assert_stopped_no_replay()

    def test_late_poll_never_catches_up_or_exceeds_four_pending(self):
        self.start()
        self.net.advance(.070)
        self.client.pump_keep()
        before = self.client.keep_sent
        self.client.pump_keep()
        self.client.pump_keep()
        self.assertEqual(self.client.keep_sent, before)
        self.assertLessEqual(len(self.client.pending), 4)
        self.client.stop()

    def test_exhausted_pending_capacity_stops_without_an_extra_keep(self):
        self.start()
        self.drive(.04)
        trace = dict(send_monotonic_s=self.net.now, cancelled=False)
        self.client.pending = {i: ({"active": 2}, dict(trace)) for i in range(100, 104)}
        self.client._keep_due = self.net.now
        with self.assertRaisesRegex(TransportError, "capacity"):
            self.client.pump_keep()
        self.assert_stopped_no_replay()

    def test_request_exhaustion_cancels_pipeline_and_keeps_stop_available(self):
        self.start()
        self.drive(.04)
        self.client.request = 0xfffffffe
        self.client._keep_due = self.net.now
        with self.assertRaisesRegex(TransportError, "exhausted"):
            self.client.pump_keep()
        self.assertEqual(self.client.state, "FAILED")
        self.assertEqual(self.net.sent[-1][1]["type"], "STOP")
        self.assertEqual(self.net.sent[-1][1]["request"], 0xffffffff)
        self.assert_stopped_no_replay()

    def test_pulse_eighteen_sends_then_priority_stop_and_confirmation_not_reused(self):
        session = self.start()
        while self.client.active and self.client.keep_sent < 18:
            self.net.advance(.001)
            session.sink.service()
        self.assertEqual(self.client.keep_sent, 18)
        session.stop()
        self.assertEqual(self.client.state, "STOPPED")
        self.assertEqual(self.net.lib.kp_starts(), 1)
        self.assertEqual(self.net.lib.kp_soft(), 0)
        self.assert_stopped_no_replay()


if __name__ == "__main__":
    unittest.main(verbosity=2)
