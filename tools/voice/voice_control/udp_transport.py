"""Opt-in PC client for the V5.1 MOCK_ONLY UDP endpoint; no automatic replay."""
import ipaddress
import math
import socket
import time
import uuid
from .core import Intent
from .pc_protocol import (MAX_PACKET, MAX_REQUEST, ProtocolError, decode_response, encode_request)

KEEP_PERIOD_S = 0.1


class TransportError(RuntimeError):
    pass


class UDPClient:
    """Single caller/event loop. OPEN and START only when explicitly invoked.

    A response timeout is UNCERTAIN, never motion success. No retransmission.
    START is a low-level protocol operation; the CLI only calls it via Session's
    confirmed sink. The wire protocol cannot attest a human confirmation.
    """
    def __init__(self, host="127.0.0.1", port=8765, timeout=0.15):
        ipaddress.IPv4Address(host)
        if type(port) is not int or not 1 <= port <= 65535:
            raise ValueError("UDP port must be 1..65535")
        if not math.isfinite(timeout) or not 0 < timeout <= 1:
            raise ValueError("UDP timeout must be 0..1 seconds")
        self.endpoint = (host, port)
        self.timeout = timeout
        self.socket = None
        self.session = uuid.uuid4().hex
        self.request = 0
        self.token = ""
        self.active = 0
        self.state = "IDLE"
        self.last_response = None

    def _message(self, kind, **fields):
        if kind != "STOP" and self.request >= MAX_REQUEST - 1:
            self.state = "FAILED"
            self.active = 0
            self.token = ""
            raise TransportError("request counter exhausted; explicit reconnect required")
        self.request = min(self.request + 1, MAX_REQUEST)  # STOP remains available at exhaustion.
        return {"v": 1, "type": kind, "source": "VOICE", "session": self.session,
                "request": self.request, **fields}

    def _socket(self):
        if self.socket is None:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                self.socket.connect(self.endpoint)
            except OSError:
                self.socket.close()
                self.socket = None
                raise
        return self.socket

    def _exchange(self, r):
        self.last_response = None
        try:
            sock = self._socket()
            sock.send(encode_request(r))
            deadline = time.monotonic() + self.timeout
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError("UDP response deadline")
                sock.settimeout(remaining)
                data = sock.recv(MAX_PACKET + 1)
                reply = decode_response(data)
                if (reply["session"], reply["request"], reply["source"]) != (self.session, r["request"], "VOICE"):
                    continue
                self.last_response = reply
                if reply["status"] == "REJECT":
                    self.state = "REJECTED"
                    self.active = 0
                    self.token = ""
                    raise TransportError(reply["reason"])
                return reply
        except (OSError, ProtocolError) as exc:
            self.state = "UNCERTAIN"
            self.active = 0
            self.token = ""
            raise TransportError(f"UNCERTAIN: {exc}") from exc

    def open(self):
        if self.request != 0:
            raise TransportError("explicit reconnect required")
        reply = self._exchange(self._message("OPEN"))
        if reply["authority"] != "AUTHORIZED" or not reply["token"]:
            self.state = "REJECTED"
            raise TransportError(reply["reason"])
        self.token = reply["token"]
        self.state = "READY"
        return reply

    def start(self, command):
        command.validate()
        if command.intent == Intent.STOP:
            return self.stop()
        if self.active:
            raise TransportError("BUSY: STOP before a new movement")
        if self.request == 0:
            self.open()
        if self.state != "READY":
            raise TransportError("fresh session authorization required")
        r = self._message("START", token=self.token, command=command.as_dict())
        try:
            reply = self._exchange(r)
            if reply["authority"] != "ACCEPTED" or reply["active"] != r["request"] or not reply["token"]:
                raise ProtocolError("inconsistent START acknowledgment")
            self.token = reply["token"]
            self.active = r["request"]
            self.state = "ACTIVE"
            return reply
        except (TransportError, ProtocolError) as exc:
            if isinstance(exc, ProtocolError):
                self.state = "UNCERTAIN"
            self.best_effort_stop()
            raise TransportError(str(exc)) from exc

    def keep(self):
        if self.state != "ACTIVE" or not self.active:
            raise TransportError("KEEP requires an active request")
        active = self.active
        try:
            reply = self._exchange(self._message("KEEP", token=self.token, active=active))
            if reply["authority"] != "CONTINUING" or reply["active"] != active or not reply["token"]:
                raise ProtocolError("inconsistent KEEP acknowledgment")
            self.token = reply["token"]
            return reply
        except (TransportError, ProtocolError) as exc:
            if isinstance(exc, ProtocolError):
                self.state = "UNCERTAIN"
            self.best_effort_stop()
            raise TransportError(str(exc)) from exc

    def stop(self):
        self.active = 0
        self.token = ""
        reply = self._exchange(self._message("STOP"))
        if reply["authority"] != "STOPPED" or reply["state"] != "IDLE":
            self.state = "UNCERTAIN"
            raise TransportError("STOP not confirmed")
        self.state = "STOPPED"
        return reply

    def best_effort_stop(self):
        # Deliberately no success claim or ACK wait on an uncertain path.
        self.active = 0
        self.token = ""
        try:
            self._socket().send(encode_request(self._message("STOP")))
        except (OSError, ProtocolError, TransportError):
            pass

    def close(self):
        if self.active:
            try:
                self.stop()
            except TransportError:
                self.best_effort_stop()
        if self.socket:
            try:
                # CLOSE is restrictive; never reopen or resend a cached START.
                if self.request < MAX_REQUEST - 1:
                    self.socket.send(encode_request(self._message("CLOSE")))
            except (OSError, ProtocolError, TransportError):
                pass
            self.socket.close()
            self.socket = None
        if self.state not in ("UNCERTAIN", "REJECTED", "FAILED"):
            self.state = "CLOSED"

    def reconnect(self):
        self.close()
        self.session = uuid.uuid4().hex
        self.request = self.active = 0
        self.token = ""
        self.state = "IDLE"
        self.last_response = None
        return self.open()  # Authorizes only; has no cached command to replay.


class UDPSink:
    """Session invokes emit only after confirmation (STOP bypasses it)."""
    def __init__(self, client):
        self.client = client
        self.events = []

    def _failure(self, exc):
        self.events.append({"kind": "MOCK_ONLY", "status": self.client.state,
                            "reason": str(exc), "authority": "NOT_CONFIRMED"})

    def emit(self, command):
        try:
            reply = self.client.stop() if command.intent == Intent.STOP else self.client.start(command)
            self.events.append(reply)
        except TransportError as exc:
            if self.client.last_response and (self.client.last_response["status"] == "REJECT" or
                    self.client.last_response["authority"] == "NOT_AUTHORIZED"):
                self.events.append(self.client.last_response)
            self._failure(exc)
            raise

    def heartbeat(self):
        try:
            return self.client.keep()
        except TransportError as exc:
            self._failure(exc)
            raise
