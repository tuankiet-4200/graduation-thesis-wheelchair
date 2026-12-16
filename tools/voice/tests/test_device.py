"""Real PC codec/client against production Bridge C/ICR/Motion, host IO only."""
from contextlib import contextmanager
import json
import os
import re
import sys
from pathlib import Path
import subprocess
import time
import unittest
from unittest.mock import patch
from voice_control.core import Parser, Session
from voice_control.pc_protocol import encode_response, decode_response, ProtocolError
from voice_control.udp_transport import UDPClient, UDPSink, TransportError, next_keep_at

HOST = Path(os.environ.get("M92_HOST_SERVER", str(Path(__file__).resolve().parents[4] /
    "graduation-thesis-wheelchair/tests/icr_lite/build/voice_host_server")))


@contextmanager
def server(scenario="normal"):
    p = subprocess.Popen([str(HOST), scenario], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    c = None
    try:
        line = p.stdout.readline()
        if not line:
            raise AssertionError(p.stderr.read())
        c = UDPClient("127.0.0.1", json.loads(line)["port"], profile="B_LITE_DEVICE")
        yield c
    finally:
        if c:
            c.close()
        p.terminate()
        p.communicate(timeout=3)


class DeviceProfileTests(unittest.TestCase):
    def test_cli_pipeline_eighteen_keep_pulse_has_one_confirmation_and_priority_stop(self):
        with server() as c:
            p = subprocess.Popen([sys.executable, "-B", "-m", "voice_control", "--text", "forward",
                "--udp", f"127.0.0.1:{c.endpoint[1]}", "--device-profile", "B_LITE_DEVICE",
                "--pulse-keeps", "18"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, text=True)
            try:
                while True:
                    line = p.stdout.readline()
                    self.assertTrue(line, p.stderr.read() if p.poll() is not None else "missing confirmation")
                    match = re.search(r"PENDING_CONFIRMATION: type /confirm ([0-9]+)", line)
                    if match:
                        p.stdin.write(f"/confirm {match[1]}\n")
                        p.stdin.flush()
                        break
                p.wait(timeout=3)
                result = json.loads(p.stdout.read().strip().splitlines()[-1])
                self.assertEqual(p.returncode, 0, p.stderr.read()+str(result))
                self.assertEqual(result["transport_state"], "STOPPED")
                trace = result["request_trace"]
                self.assertEqual(sum(t["type"] == "START" for t in trace), 1)
                self.assertEqual(sum(t["type"] == "KEEP" for t in trace), 18)
                self.assertEqual(trace[-1]["type"], "STOP")
                self.assertEqual(trace[-1]["authority"], "STOPPED")
                self.assertEqual(result["outputs"][-1]["token"], "")
            finally:
                if p.poll() is None:
                    p.kill()
                p.communicate(timeout=2)

    def test_profile_is_explicit_and_mock_default_rejects_device(self):
        r = dict(v=2, epoch="1"*16, elapsed=0, report=1, kind="B_LITE_DEVICE", bridge="RECEIVED", session="a"*32, request=3,
                 source="VOICE", status="ACK", authority="LIMIT", reason="RUN_LIMIT", mode="VOICE",
                 state="IDLE", active=0, token="")
        raw = encode_response(r, "B_LITE_DEVICE")
        self.assertEqual(decode_response(raw, "B_LITE_DEVICE"), r)
        with self.assertRaises(ProtocolError):
            decode_response(raw)
        with self.assertRaises(ProtocolError):
            decode_response(raw, "unknown")

    def test_cadence_has_no_rtt_addition_or_catchup_queue(self):
        self.assertEqual(next_keep_at(1, 1.02, .05), 1.05)
        self.assertEqual(next_keep_at(1, 1.12, .05), 1.12)
        self.assertEqual(UDPClient(profile="B_LITE_DEVICE").keep_period, .05)
        self.assertEqual(UDPClient().keep_period, .1)

    def test_corrupt_terminal_is_uncertain_no_replay(self):
        from unittest.mock import Mock
        c = UDPClient(profile="B_LITE_DEVICE")
        c.active = 2
        c.request = 3
        c.state = "ACTIVE"
        c.device.recent[3] = {"receive_monotonic_s": None}
        response = dict(v=2, kind="B_LITE_DEVICE", bridge="RECEIVED", session=c.session,
            request=3, source="VOICE", status="ACK", authority="COMPLETED", reason="TURN_COMPLETED",
            mode="VOICE", state="ACTIVE", active=2, token="", epoch="1"*16, elapsed=1, report=1)
        sock = Mock()
        sock.recv.return_value = encode_response(response, "B_LITE_DEVICE")
        c.socket = sock
        with patch.object(c, "best_effort_stop") as stop:
            with self.assertRaises(TransportError):
                c.pump_keep()
            self.assertEqual(c.state, "UNCERTAIN")
            stop.assert_called_once()

    def test_consumed_confirmation_and_device_labels(self):
        with server() as c:
            sink = UDPSink(c)
            s = Session(sink=sink)
            s.recognize("forward")
            self.assertEqual(c.request, 0)
            self.assertTrue(s.confirm(s.pending_id))
            self.assertEqual(s.state, "DEVICE_OUTPUT")
            self.assertEqual(c.state, "ACTIVE")
            self.assertEqual(c.last_response["mode"], "VOICE")
            s.stop()
            self.assertEqual(c.state, "STOPPED")
            c.close()

    def test_turn_completes_once_with_twenty_ms_reply_delay(self):
        with server("delay") as c:
            c.start(Parser().parse("turn left"))
            deadline = time.monotonic() + 4
            while c.active and time.monotonic() < deadline:
                time.sleep(max(0, next_keep_at(c.last_send, time.monotonic(), c.keep_period)-time.monotonic()))
                c.keep()
            self.assertEqual(c.state, "COMPLETED")
            self.assertFalse(c.active)
            self.assertEqual(c.token, "")
            before = c.request
            self.assertEqual(c.pump_keep(), [])
            self.assertEqual(c.request, before)
            c.close()

    def test_forward_stops_at_limit_without_new_start(self):
        with server() as c:
            c.start(Parser().parse("forward"))
            deadline = time.monotonic()+5
            while c.active and time.monotonic() < deadline:
                time.sleep(max(0, next_keep_at(c.last_send, time.monotonic(), c.keep_period)-time.monotonic()))
                c.keep()
            self.assertEqual(c.state, "LIMIT")
            self.assertEqual(c.last_response["reason"], "RUN_LIMIT")
            self.assertFalse(c.active)
            c.close()

    def test_hand_stop_revokes_selected_voice(self):
        with server("revoke") as c:
            c.start(Parser().parse("backward"))
            for _ in range(8):
                time.sleep(.05)
                c.keep()
                if not c.active:
                    break
            self.assertEqual(c.state, "REVOKED")
            c.close()

    def test_lost_start_ack_uncertain_and_no_automatic_reopen(self):
        with server("drop-start") as c:
            with self.assertRaises(TransportError):
                c.start(Parser().parse("forward"))
            self.assertEqual(c.state, "UNCERTAIN")
            self.assertFalse(c.active)
            rid = c.request
            with self.assertRaises(TransportError):
                c.start(Parser().parse("forward"))
            self.assertEqual(c.request, rid)
            c.close()

    def test_lost_keep_result_does_not_gate_publisher_or_status(self):
        with server("drop-keep") as c:
            c.start(Parser().parse("forward"))
            end = time.monotonic()+.6
            while time.monotonic()<end:
                time.sleep(.005)
                c.pump_keep()
            self.assertEqual(c.state,"ACTIVE")
            self.assertTrue(c.active)
            c.stop()
            self.assertEqual(c.state,"STOPPED")
            c.close()

    def test_cli_vmoff_checks_require_real_confirmation_and_no_fast_reaction(self):
        for check, expected, rc in (("stop", "STOPPED", 0), ("loss", "REVOKED", 2)):
            with self.subTest(check=check), server() as c:
                p = subprocess.Popen([sys.executable, "-B", "-m", "voice_control", "--text", "forward",
                    "--udp", f"127.0.0.1:{c.endpoint[1]}", "--device-profile", "B_LITE_DEVICE",
                    "--vmoff-check", check], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE, text=True)
                try:
                    while True:
                        line = p.stdout.readline()
                        self.assertTrue(line, "CLI ended before confirmation")
                        match = re.search(r"PENDING_CONFIRMATION: type /confirm ([0-9]+)", line)
                        if match:
                            p.stdin.write(f"/confirm {match[1]}\n")
                            p.stdin.flush()
                            break
                    # Keep stdin open: EOF itself requests STOP in the production CLI.
                    p.wait(timeout=3)
                    output = p.stdout.read()
                    self.assertEqual(p.returncode, rc, p.stderr.read()+output)
                    result = json.loads(output.strip().splitlines()[-1])
                    self.assertEqual(result["transport_state"], expected)
                    self.assertEqual(result["outputs"][-1]["authority"], expected)
                finally:
                    if p.poll() is None:
                        p.terminate()
                    p.communicate(timeout=3)


if __name__ == "__main__":
    unittest.main()
