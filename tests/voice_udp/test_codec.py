"""Actual V5.1 Python codec/transport against the firmware C UDP listener.

Host loopback only, no ESP32/Wi-Fi hardware, no protocol copy in this suite.
"""
import json
from pathlib import Path
import select
import socket
import subprocess
import sys
import unittest
import uuid

from voice_control.core import Command, Intent
from voice_control.pc_protocol import decode_response, encode_request
from voice_control.udp_transport import UDPClient, TransportError

SERVER = sys.argv.pop(1)


class FirmwareCodecTests(unittest.TestCase):
    def setUp(self):
        self.server = subprocess.Popen([SERVER], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                       stderr=subprocess.PIPE, text=True, bufsize=1)
        self.addCleanup(self.shutdown)
        self.assertTrue(select.select([self.server.stdout], [], [], 3)[0], "C server startup deadline")
        self.port = json.loads(self.server.stdout.readline())["port"]
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.connect(("127.0.0.1", self.port))
        self.sock.settimeout(.15)
        self.addCleanup(self.sock.close)
        self.session = uuid.uuid4().hex

    def shutdown(self):
        if self.server.poll() is None:
            self.server.stdin.write("q")
            self.server.stdin.flush()
        try:
            _, errors = self.server.communicate(timeout=3)
        except subprocess.TimeoutExpired:
            self.server.kill()
            self.server.communicate()
            raise
        self.assertEqual(self.server.returncode, 0, errors)

    def control(self, command):
        self.server.stdin.write(command)
        self.server.stdin.flush()
        self.assertTrue(select.select([self.server.stdout], [], [], 3)[0])
        self.assertEqual(self.server.stdout.readline().strip(), "READY " + command)

    def message(self, kind, request=1, **extra):
        return dict(v=1, type=kind, source="VOICE", session=self.session, request=request, **extra)

    def exchange(self, request, reason, authority="REJECTED", sock=None):
        sock = sock or self.sock
        sock.send(encode_request(request))
        reply = decode_response(sock.recv(513))
        self.assertEqual((reply["session"], reply["request"], reply["source"]),
                         (request["session"], request["request"], request["source"]))
        self.assertEqual((reply["reason"], reply["authority"]), (reason, authority))
        self.assertEqual((reply["mode"], reply["state"], reply["active"], reply["token"]),
                         ("OFF", "IDLE", 0, ""))
        return reply

    def open(self):
        return self.exchange(self.message("OPEN"), "INHIBITED", "NOT_AUTHORIZED")

    def start(self, request=2, intent=Intent.FORWARD):
        command = Command(intent, continuous=True) if intent in (Intent.FORWARD, Intent.BACKWARD) else Command(intent, angle_deg=90)
        return self.message("START", request, token="2" * 32, command=command.as_dict())

    def dropped(self, raw):
        self.sock.send(raw)
        with self.assertRaises(socket.timeout):
            self.sock.recv(513)

    def test_all_five_commands_inhibited_or_local_stop(self):
        for intent in (Intent.FORWARD, Intent.BACKWARD, Intent.TURN_LEFT, Intent.TURN_RIGHT):
            self.session = uuid.uuid4().hex
            self.open()
            self.exchange(self.start(intent=intent), "INHIBITED")
            self.exchange(self.message("KEEP", 3, token="2" * 32, active=2), "INHIBITED")
            self.exchange(self.message("STOP", 4), "LOCAL_ONLY", "STOPPED")

    def test_real_transport_rejects_open_never_sends_movement(self):
        client = UDPClient(port=self.port)
        self.addCleanup(client.close)
        with self.assertRaisesRegex(TransportError, "INHIBITED"):
            client.start(Command(Intent.FORWARD, continuous=True))
        self.assertEqual((client.request, client.active, client.token, client.state), (1, 0, "", "REJECTED"))
        self.assertEqual(client.stop()["reason"], "LOCAL_ONLY")

    def test_actual_pc_cli_shows_inhibited_no_success(self):
        result = subprocess.run([sys.executable, "-B", "-m", "voice_control", "--text", "Forward.",
                                 "--udp", f"127.0.0.1:{self.port}"],
                                input="/confirm 1\n", text=True, capture_output=True, timeout=5)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        outcome = json.loads(result.stdout.splitlines()[-1])
        self.assertEqual((outcome["state"], outcome["transport_state"]), ("ERROR", "REJECTED"))
        self.assertEqual(outcome["outputs"][0]["authority"], "NOT_AUTHORIZED")
        self.assertNotIn('"authority": "ACCEPTED"', result.stdout)

    def test_duplicate_id_reuse_and_old_watermark(self):
        self.open()
        request = self.start()
        self.exchange(request, "INHIBITED")
        self.exchange(request, "DUPLICATE")
        self.exchange(self.start(intent=Intent.BACKWARD), "ID_REUSE")
        for number in range(3, 37):
            self.exchange(self.message("KEEP", number, token="2" * 32, active=2), "INHIBITED")
        self.exchange(request, "STALE_REQUEST")

    def test_peer_binding_and_hand_ingress_rejection(self):
        self.open()
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as other:
            other.connect(("127.0.0.1", self.port))
            other.settimeout(.15)
            self.exchange(self.start(), "PEER_MISMATCH", sock=other)
            self.exchange(self.message("OPEN"), "PEER_MISMATCH", sock=other)
        hand = self.message("OPEN")
        hand["source"] = "HAND"
        self.exchange(hand, "WRONG_SOURCE")
        self.exchange(self.start(), "INHIBITED")

    def test_new_session_close_and_reconnect_no_replay(self):
        self.open()
        old = self.start()
        self.session = uuid.uuid4().hex
        self.open()
        self.exchange(old, "STALE_SESSION")
        self.exchange(self.message("CLOSE", 2), "OK", "CLOSED")
        self.exchange(self.start(3), "STALE_SESSION")
        self.exchange(self.message("OPEN"), "STALE_SESSION")
        self.session = uuid.uuid4().hex
        self.open()

    def test_listener_restart_and_link_reset(self):
        self.open()
        self.control("r")
        self.exchange(self.start(), "STALE_SESSION")
        self.exchange(self.message("OPEN"), "STALE_SESSION")
        self.session = uuid.uuid4().hex
        self.open()
        self.control("d")
        self.control("u")
        self.exchange(self.start(), "STALE_SESSION")
        self.session = uuid.uuid4().hex
        self.open()

    def test_invalid_version_command_and_extra_fields(self):
        for update in ({"v": 2}, {"type": "WELCOME"}, {"extra": True}):
            r = self.message("OPEN") | update
            self.sock.send(json.dumps(r).encode("ascii"))
            reply = decode_response(self.sock.recv(513))
            self.assertEqual((reply["status"], reply["reason"]), ("REJECT", "BAD_PACKET"))
        for command in ({"intent": "FORWARD", "continuous": 1}, {"intent": "TURN_LEFT", "angle_deg": 45},
                        {"intent": "STOP"}, {"intent": "FORWARD", "distance_m": 1}):
            r = self.start() | {"command": command}
            self.sock.send(json.dumps(r).encode("ascii"))
            self.assertEqual(decode_response(self.sock.recv(513))["reason"], "BAD_PACKET")

    def test_malformed_truncated_duplicate_keys_and_oversize(self):
        raw = encode_request(self.message("OPEN"))
        for bad in (b"{", raw[:-1], raw[:-1] + b',"v":1}', b"\xff", b" " * 513,
                    b'{"x":01}', b'{"x":"raw\nline"}', raw + b"junk"):
            self.dropped(bad)
        self.sock.send(raw + b" " * (512 - len(raw)))
        self.assertEqual(decode_response(self.sock.recv(513))["reason"], "INHIBITED")

    def test_documented_inhibited_probe(self):
        result = subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("probe.py")),
                                 "--host", "127.0.0.1", "--port", str(self.port), "--inhibited-test"],
                                text=True, capture_output=True, timeout=5)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("PASS: V5.2 inhibited application responses only", result.stdout)

    def test_stop_without_open_and_highest_request_id(self):
        self.exchange(self.message("STOP", 0xffffffff), "LOCAL_ONLY", "STOPPED")
        self.exchange(self.message("STOP", 0xffffffff), "LOCAL_ONLY", "STOPPED")


if __name__ == "__main__":
    unittest.main(verbosity=2)
