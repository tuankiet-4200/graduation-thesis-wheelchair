"""Loopback UDP fake Bridge + independent fake STM32 authority. No firmware APIs."""
import argparse
from collections import OrderedDict, deque
from dataclasses import dataclass, field
import ipaddress
import json
import select
import socket
import sys
import time
import uuid
from .pc_protocol import (MAX_PACKET, ProtocolError, command_from_dict, decode_request,
                          encode_request, encode_response, validate_request)

LEASE_S = 0.5
SESSION_S = 5.0


@dataclass
class Binding:
    session: str
    seen_at: float
    token: str = ""
    issued_at: float = 0.0
    watermark: int = 0
    seen: OrderedDict = field(default_factory=OrderedDict)


class FakeSTM32:
    """Single event-loop owner; fake monotonic clock supported. Boot always OFF.

    OPEN explicitly requests fresh simulated authorization for the selected
    source. The token is NOT a real STM32 Grant/Epoch or a physical safety lease.
    """
    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.mode = "OFF"
        self.bindings = {}
        self.retired = deque(maxlen=32)
        self.active = None
        self.execution_count = 0
        self.events = deque(maxlen=100)
        self.last_revocation = "BOOT"

    def revoke(self, reason):
        if self.active:
            self.events.append({"kind": "MOCK_ONLY", "event": "STOP", "reason": reason,
                                "request": self.active["request"]})
        self.active = None
        for binding in self.bindings.values():
            binding.token = ""
        self.last_revocation = reason

    def set_mode(self, mode):
        if mode not in ("OFF", "HAND", "VOICE"):
            raise ValueError("mode must be HAND/OFF/VOICE")
        if mode != self.mode:
            self.revoke("MODE_CHANGED")
            self.mode = mode

    def poll(self):
        if self.active and self.clock() >= self.active["deadline"]:
            self.revoke("FRESHNESS_TIMEOUT")

    def reset_sessions(self, reason):
        self.revoke(reason)
        self.retired.extend(b.session for b in self.bindings.values())
        self.bindings.clear()

    def restart(self):
        self.reset_sessions("CONTROLLER_RESTART")
        self.mode = "OFF"

    def complete_turn(self):
        self.poll()
        if not self.active or self.active["command"]["intent"] not in ("TURN_LEFT", "TURN_RIGHT"):
            return False
        self.events.append({"kind": "MOCK_ONLY", "event": "TARGET_COMPLETE",
                            "request": self.active["request"]})
        self.revoke("SIMULATED_TURN_COMPLETE")
        return True

    def response(self, r, authority, reason="OK", token=""):
        return {"v": 1, "kind": "MOCK_ONLY", "bridge": "RECEIVED", "session": r["session"],
                "request": r["request"], "source": r["source"],
                "status": "REJECT" if authority == "REJECTED" else "ACK",
                "authority": authority, "reason": reason, "mode": self.mode,
                "state": "ACTIVE" if self.active else "IDLE",
                "active": self.active["request"] if self.active else 0, "token": token}

    def reject(self, r, reason):
        return self.response(r, "REJECTED", reason)

    def _token(self, binding):
        binding.token = uuid.uuid4().hex
        binding.issued_at = self.clock()
        binding.seen_at = self.clock()
        return binding.token

    def handle(self, r):
        self.poll()
        validate_request(r)
        now = self.clock()
        source, session, rid, kind = r["source"], r["session"], r["request"], r["type"]
        if kind == "STOP":
            # Restrictive exception: STOP does not require mode/token/current session.
            self.revoke("STOP")
            return self.response(r, "STOPPED")
        b = self.bindings.get(source)
        if kind == "OPEN":
            if rid != 1:
                return self.reject(r, "OPEN_REQUEST_MUST_BE_ONE")
            if session in self.retired:
                return self.reject(r, "STALE_SESSION")
            if b and session == b.session:
                return self.reject(r, "DUPLICATE")
            if b:
                self.retired.append(b.session)
                if self.active and self.active["source"] == source:
                    self.revoke("SESSION_CHANGED")
            b = Binding(session, now, watermark=rid)
            b.seen[rid] = encode_request(r)
            self.bindings[source] = b
            if self.mode != source:
                return self.response(r, "NOT_AUTHORIZED", "WRONG_MODE")
            return self.response(r, "AUTHORIZED", token=self._token(b))
        if not b or b.session != session or now - b.seen_at >= SESSION_S:
            return self.reject(r, "STALE_SESSION")
        fingerprint = encode_request(r)
        if rid in b.seen:
            return self.reject(r, "DUPLICATE" if b.seen[rid] == fingerprint else "ID_REUSE")
        if rid <= b.watermark:
            return self.reject(r, "STALE_REQUEST")
        b.watermark = rid
        b.seen[rid] = fingerprint
        if len(b.seen) > 32:
            b.seen.popitem(last=False)
        if kind == "CLOSE":
            if self.active and self.active["source"] == source:
                self.revoke("SESSION_CLOSED")
            self.retired.append(session)
            del self.bindings[source]
            return self.response(r, "CLOSED")
        if self.mode != source:
            return self.reject(r, "WRONG_MODE")
        if not b.token or r["token"] != b.token or now - b.issued_at >= LEASE_S:
            return self.reject(r, "STALE_AUTHORIZATION")
        if kind == "START":
            if self.active:
                return self.reject(r, "BUSY")
            command = command_from_dict(r["command"]).as_dict()
            self.active = {"source": source, "session": session, "request": rid,
                           "command": command, "deadline": b.issued_at + LEASE_S}
            self.execution_count += 1
            self.events.append({"kind": "MOCK_ONLY", "event": "START", "request": rid, **command})
            return self.response(r, "ACCEPTED", token=self._token(b))
        if kind == "KEEP":
            if (not self.active or self.active["source"] != source or
                    self.active["session"] != session or self.active["request"] != r["active"]):
                return self.reject(r, "NO_MATCHING_ACTIVE_REQUEST")
            # A delayed packet cannot move its old token's deadline to receive-time + lease.
            self.active["deadline"] = b.issued_at + LEASE_S
            return self.response(r, "CONTINUING", token=self._token(b))
        return self.reject(r, "BAD_TYPE")


class FakeBridge:
    def __init__(self, controller=None):
        self.controller = controller or FakeSTM32()
        self.peers = {}
        self.received = self.forwarded = self.malformed = 0

    def restart(self):
        self.controller.reset_sessions("BRIDGE_RESTART")
        self.peers.clear()

    def receive(self, data, peer):
        self.controller.poll()
        try:
            r = decode_request(data)
        except ProtocolError as exc:
            self.malformed += 1
            return encode_response(self.controller.reject(exc.request, "BAD_PACKET")) if exc.request else None
        self.received += 1
        self.controller.poll()
        if r["type"] not in ("OPEN", "STOP") and self.peers.get(r["source"]) != (r["session"], peer):
            return encode_response(self.controller.reject(r, "PEER_MISMATCH"))
        if r["type"] == "OPEN" and self.peers.get(r["source"], (None, None))[0] == r["session"]:
            if self.peers[r["source"]][1] != peer:
                return encode_response(self.controller.reject(r, "PEER_MISMATCH"))
        self.forwarded += 1
        response = self.controller.handle(r)
        if r["type"] == "OPEN" and response["status"] == "ACK":
            self.peers[r["source"]] = (r["session"], peer)
        return encode_response(response)


class UDPServer:
    def __init__(self, host="127.0.0.1", port=8765, bridge=None):
        ipaddress.IPv4Address(host)
        if type(port) is not int or not 0 <= port <= 65535:
            raise ValueError("UDP port must be 0..65535")
        self.bridge = bridge or FakeBridge()
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            self.socket.bind((host, port))
        except OSError:
            self.socket.close()
            raise
        self.address = self.socket.getsockname()
        self.drop_responses = 0  # Test fault injection only; never retransmit START.

    def serve(self, stop=None, console=False):
        while stop is None or not stop.is_set():
            self.bridge.controller.poll()
            readers = [self.socket] + ([sys.stdin] if console else [])
            ready, _, _ = select.select(readers, [], [], 0.02)
            if self.socket in ready:
                data, peer = self.socket.recvfrom(MAX_PACKET + 1)
                reply = self.bridge.receive(data, peer)
                if self.drop_responses:
                    self.drop_responses -= 1
                elif reply:
                    self.socket.sendto(reply, peer)
            if console and sys.stdin in ready:
                line = sys.stdin.readline()
                if not line:
                    console = False
                elif line.strip() == "/quit":
                    break
                elif line.strip().startswith("/mode "):
                    try:
                        self.bridge.controller.set_mode(line.strip().split()[1])
                    except ValueError as exc:
                        print(str(exc), flush=True)
                elif line.strip() == "/complete":
                    self.bridge.controller.complete_turn()
                print(json.dumps({"kind": "MOCK_ONLY", "mode": self.bridge.controller.mode,
                                  "state": "ACTIVE" if self.bridge.controller.active else "IDLE"}), flush=True)

    def close(self):
        self.bridge.controller.revoke("SERVER_SHUTDOWN")
        self.socket.close()


def main():
    p = argparse.ArgumentParser(description="V5.1 fake Bridge/STM32 — MOCK_ONLY")
    p.add_argument("--bind", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--mode", choices=("OFF", "HAND", "VOICE"), default="OFF",
                   help="explicit simulated switch operation AFTER boot OFF")
    args = p.parse_args()
    try:
        server = UDPServer(args.bind, args.port)
    except (OSError, ValueError) as exc:
        p.error(str(exc))
    print(json.dumps({"kind": "MOCK_ONLY", "boot_mode": server.bridge.controller.mode,
                      "endpoint": list(server.address)}), flush=True)
    server.bridge.controller.set_mode(args.mode)
    print(f"MOCK_ONLY mode={args.mode}; local /mode HAND|OFF|VOICE, /complete, /quit", flush=True)
    try:
        server.serve(console=True)
    except KeyboardInterrupt:
        pass
    finally:
        server.close()


if __name__ == "__main__":
    main()
