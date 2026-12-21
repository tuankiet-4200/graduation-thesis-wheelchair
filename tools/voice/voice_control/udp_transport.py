"""V5.1 PC client with explicit MOCK_ONLY/B_LITE_DEVICE profile; no automatic replay."""
import ipaddress
import math
import socket
import time
import uuid
from datetime import datetime, timezone
from .core import Intent
from .pc_protocol import (MAX_PACKET, MAX_REQUEST, ProtocolError, decode_response, encode_request)

KEEP_PERIOD_S = 0.1


def next_keep_at(last_send, now, period=KEEP_PERIOD_S):
    """Send-based cadence; a missed slot never creates a replay/burst queue."""
    return max(last_send + period, now)


class TransportError(RuntimeError):
    pass


class UDPClient:
    """Single caller/event loop. OPEN and START only when explicitly invoked.

    A response timeout is UNCERTAIN, never motion success. No retransmission.
    START is a low-level protocol operation; the CLI only calls it via Session's
    confirmed sink. The wire protocol cannot attest a human confirmation.
    """
    def __init__(self, host="127.0.0.1", port=8765, timeout=0.15, profile="MOCK_ONLY"):
        ipaddress.IPv4Address(host)
        if type(port) is not int or not 1 <= port <= 65535:
            raise ValueError("UDP port must be 1..65535")
        if not math.isfinite(timeout) or not 0 < timeout <= 1:
            raise ValueError("UDP timeout must be 0..1 seconds")
        if profile not in ("MOCK_ONLY", "B_LITE_DEVICE"):
            raise ValueError("unknown device profile")
        self.profile = profile
        self.keep_period = 0.05 if profile == "B_LITE_DEVICE" else KEEP_PERIOD_S
        self.last_send = 0.0
        self.active_since = 0.0
        self.endpoint = (host, port)
        self.timeout = timeout
        self.socket = None
        self.session = uuid.uuid4().hex
        self.request = 0
        self.token = ""
        self.active = 0
        self.state = "IDLE"
        self.last_response = None
        self.pending = {}  # KEEP only; one owner, at most four in flight.
        self.request_trace = []
        self.trace_dropped = 0
        self.keep_sent = 0
        self._keep_due = 0.0
        self._proof_origin = 0.0
        self._proof_request = 0
        self._epoch = None
        self._beacon = None
        self.device = None
        if self.profile == "B_LITE_DEVICE":
            from .device_session import DeviceSession
            self.device = DeviceSession(self)

    def _send(self, sock, request):
        trace = dict(request=request["request"], type=request["type"],
                     sent_token=request.get("token", ""), active=request.get("active", 0),
                     send_utc=datetime.now(timezone.utc).isoformat(),
                     send_monotonic_s=time.monotonic(), receive_monotonic_s=None,
                     rtt_ms=None, authority=None, central_beacon_ms=None)
        self.last_send = trace["send_monotonic_s"]
        if len(self.request_trace) < 256:
            self.request_trace.append(trace)
        else:
            self.trace_dropped += 1
        data = encode_request(request)
        if sock.send(data) != len(data):
            raise OSError("short UDP send")
        return trace

    @staticmethod
    def _trace_reply(trace, reply):
        trace["receive_monotonic_s"] = time.monotonic()
        trace["rtt_ms"] = (trace["receive_monotonic_s"] - trace["send_monotonic_s"]) * 1000
        trace["authority"] = reply["authority"]
        trace["reason"] = reply["reason"]
        trace["received_token"] = reply["token"]
        trace["central_beacon_ms"] = reply.get("report") if reply["v"] == 2 else (int(reply["token"][16:24], 16) if reply["token"] else None)

    def _cancel_pending(self):
        for _, trace in self.pending.values():
            trace["cancelled"] = True
        self.pending.clear()

    def _proof(self, reply, origin):
        self.token = reply["token"]  # MOCK_ONLY opaque authorization.
        return True

    def _uncertain(self, exc):
        self.state = "UNCERTAIN"
        self.best_effort_stop()
        return TransportError(f"UNCERTAIN: {exc}")

    def _message(self, kind, **fields):
        if kind != "STOP" and self.request >= MAX_REQUEST - 1:
            self.state = "FAILED"
            self.active = 0
            self.token = ""
            raise TransportError("request counter exhausted; explicit reconnect required")
        self.request = min(self.request + 1, MAX_REQUEST)  # STOP remains available at exhaustion.
        return {"v": 2 if self.device else 1, "type": kind, "source": "VOICE", "session": self.session,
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
            trace = self._send(sock, r)
            deadline = self.last_send + self.timeout
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError("UDP response deadline")
                sock.settimeout(remaining)
                data = sock.recv(MAX_PACKET + 1)
                reply = decode_response(data, self.profile)
                if (reply["session"], reply["request"], reply["source"]) != (self.session, r["request"], "VOICE"):
                    continue
                if self.device and r["type"] == "START" and reply["authority"] == "CONTINUING":
                    continue  # Observation can overtake ACCEPTED; never substitute for START ACK.
                self.last_response = reply
                self._trace_reply(trace, reply)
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
        if self.device:
            return self.device.open()
        if self.request != 0:
            raise TransportError("explicit reconnect required")
        reply = self._exchange(self._message("OPEN"))
        if (reply["authority"] != "AUTHORIZED" or not reply["token"] or
                (self.profile == "B_LITE_DEVICE" and reply["mode"] != "VOICE")):
            self.state = "REJECTED"
            raise TransportError(reply["reason"])
        try:
            self._proof(reply, self.last_send)
        except ProtocolError as exc:
            raise self._uncertain(exc) from exc
        self.state = "READY"
        return reply

    def start(self, command):
        if self.device:
            return self.device.start(command)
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
            self._proof(reply, self.last_send)
            self.active = r["request"]
            self.active_since = self.last_send
            self.state = "ACTIVE"
            self.keep_sent = 0
            self._keep_due = self.last_send + self.keep_period
            return reply
        except (TransportError, ProtocolError) as exc:
            if isinstance(exc, ProtocolError):
                self.state = "UNCERTAIN"
            self.best_effort_stop()
            raise TransportError(str(exc)) from exc

    def keep(self):
        if self.device:
            return self.device.pump()
        if self.state != "ACTIVE" or not self.active:
            raise TransportError("KEEP requires an active request")
        if self.pending:
            raise self._uncertain("cannot mix synchronous KEEP with pending pipeline")
        active = self.active
        try:
            reply = self._exchange(self._message("KEEP", token=self.token, active=active))
            if (self.profile == "B_LITE_DEVICE" and reply["authority"] in
                    ("COMPLETED", "LIMIT", "REVOKED", "FAULT", "STOPPED", "CLOSED")):
                if reply["active"] or reply["token"] or reply["state"] != "IDLE":
                    raise ProtocolError("inconsistent terminal result")
                self.active = 0
                self.token = ""
                self.state = reply["authority"]
                return reply
            if reply["authority"] != "CONTINUING" or reply["active"] != active or not reply["token"]:
                raise ProtocolError("inconsistent KEEP acknowledgment")
            self._proof(reply, self.last_send)
            return reply
        except (TransportError, ProtocolError) as exc:
            if isinstance(exc, ProtocolError):
                self.state = "UNCERTAIN"
            self.best_effort_stop()
            raise TransportError(str(exc)) from exc

    def pump_keep(self, publish=True):
        if not self.device:
            raise TransportError("publisher requires B_LITE_DEVICE")
        return self.device.pump(publish)

    def stop(self):
        if self.device:
            return self.device.stop()
        self._cancel_pending()
        self.active = 0
        self.token = ""
        self.state = "STOPPING"
        reply = self._exchange(self._message("STOP"))
        if reply["authority"] != "STOPPED" or reply["state"] != "IDLE":
            self.state = "UNCERTAIN"
            raise TransportError("STOP not confirmed")
        self.state = "STOPPED"
        return reply

    def best_effort_stop(self):
        # Deliberately no success claim or ACK wait on an uncertain path.
        if self.device:
            self.device.cancel()
        self._cancel_pending()
        if self.state == "ACTIVE":
            self.state = "UNCERTAIN"
        self.active = 0
        self.token = ""
        try:
            self._socket().send(encode_request(self._message("STOP")))
        except (OSError, ProtocolError, TransportError):
            pass

    def rejected_hand_arm(self):
        """A correlated refusal before any authority or START, never uncertainty."""
        r = self.last_response or {}
        if (self.profile != 'B_LITE_DEVICE' or not self.device or
                self.state != 'REJECTED' or self.request != 1 or self.active or self.token or
                self.pending or self.trace_dropped or len(self.request_trace) != 1 or
                self.device.arm_received is not None or self.device.epoch is not None):
            return False
        t = self.request_trace[0]
        return (t.get('type') == 'ARM' and t.get('request') == 1 and
                t.get('sent_token') == '' and t.get('active') == 0 and
                t.get('receive_monotonic_s') is not None and
                t.get('authority') == 'REJECTED' and t.get('reason') == 'WRONG_MODE' and
                r.get('v') == 2 and r.get('session') == self.session and
                r.get('request') == 1 and r.get('source') == 'VOICE' and
                r.get('status') == 'REJECT' and r.get('authority') == 'REJECTED' and
                r.get('reason') == 'WRONG_MODE' and r.get('mode') == 'HAND' and
                r.get('state') == 'IDLE' and r.get('active') == 0 and r.get('token') == '')

    def close(self):
        # A refused, unbound ARM acquired no authority. Its socket can close
        # locally; sending global CLOSE here would needlessly stop HAND control.
        unbound_refusal = self.rejected_hand_arm()
        if self.active:
            try:
                self.stop()
            except TransportError:
                self.best_effort_stop()
        if self.device:
            self.device.cancel()
        if self.socket:
            try:
                # CLOSE is restrictive; never reopen or resend a cached START.
                if not unbound_refusal and self.request < MAX_REQUEST - 1:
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
        self._epoch = self._beacon = None
        self._proof_request = 0
        if self.device:
            self.device.reset()
        return self.open()  # Authorizes only; has no cached command to replay.


class UDPSink:
    """Session invokes emit only after confirmation (STOP bypasses it)."""
    def __init__(self, client):
        self.client = client
        self.events = []
        self.output_state = "DEVICE_OUTPUT" if client.profile == "B_LITE_DEVICE" else "MOCK_OUTPUT"

    def _failure(self, exc):
        self.events.append({"kind": self.client.profile, "status": self.client.state,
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
        if self.client.device:
            return self.service()
        try:
            reply = self.client.keep()
            self.events.append(reply)
            return reply
        except TransportError as exc:
            self._failure(exc)
            raise

    def service(self, publish=True):
        try:
            replies = self.client.pump_keep(publish)
            self.events.extend(replies)
            return replies
        except TransportError as exc:
            self._failure(exc)
            raise
