"""Voice-specific v2 source session; one owner/event loop, no automatic START.

Monotonic relative-rate model <=1.01 over <=5s; no absolute clock synchronization.
Bridge owns source-age validation; PC independently rejects stale feedback.
"""
import time
from .pc_protocol import MAX_PACKET, ProtocolError, decode_response
from .udp_transport import TransportError


class DeviceSession:
    def __init__(self, client):
        self.c = client
        self.reset()

    def reset(self):
        self.arm_received = self.arm_sent = self.health_received = None
        self.epoch = None
        self.report = None
        self.last_server_elapsed = 0
        self.last_now = None
        self.last_elapsed = 0
        self.due = 0.0
        self.recent = {}
        # End-of-session diagnostics only; never renew health or change admission.
        self.feedback_diagnostics = dict(accepted=0, wrong_session_or_source=0,
            unknown_request=0, context_mismatch=0, age_expired=0,
            nonadvancing_report=0, elapsed_regressed=0,
            max_accepted_age_ms=None, last_rejected_age_ms=None)

    def cancel(self):
        self.recent.clear()
        self.arm_received = None
        self.c.active = 0
        self.c.token = ""

    def clock(self):
        now = time.monotonic()
        if self.last_now is not None and now < self.last_now:
            raise ProtocolError("monotonic clock regressed")
        self.last_now = now
        return now

    def elapsed(self, now):
        if self.arm_received is None:
            raise ProtocolError("no live ARM anchor")
        elapsed = int((now-self.arm_received)*1000)
        if elapsed < self.last_elapsed or not 0 <= elapsed <= 5000:
            raise ProtocolError("relative source clock outside session")
        self.last_elapsed = elapsed
        return elapsed

    def feedback(self, reply, now):
        if reply["epoch"] != self.epoch or reply["token"] != self.c.token:
            self.feedback_diagnostics['context_mismatch'] += 1
            raise ProtocolError("feedback context changed")
        # ARM request send precedes Bridge nonce issue. Never renew age at receipt.
        lower = self.arm_sent + reply["elapsed"] / 1010 - .002
        age = now-lower
        if age < 0:
            raise ProtocolError("future feedback timestamp")
        if age >= .300:
            self.feedback_diagnostics['age_expired'] += 1
            self.feedback_diagnostics['last_rejected_age_ms'] = age*1000
            return False
        if self.report is not None:
            advance = (reply["report"]-self.report) % (1 << 32)
            if not 0 < advance < (1 << 31) or reply["elapsed"] < self.last_server_elapsed:
                key = 'nonadvancing_report' if not 0 < advance < (1 << 31) else 'elapsed_regressed'
                self.feedback_diagnostics[key] += 1
                return False
        self.report = reply["report"]
        self.last_server_elapsed = reply["elapsed"]
        self.health_received = now
        self.feedback_diagnostics['accepted'] += 1
        self.feedback_diagnostics['max_accepted_age_ms'] = max(
            self.feedback_diagnostics['max_accepted_age_ms'] or 0, age*1000)
        return True

    def open(self):
        c = self.c
        if c.request != 0:
            raise TransportError("explicit reconnect required")
        self.reset()
        reply = c._exchange(c._message("ARM"))
        now = self.clock()
        if (reply["authority"] != "AUTHORIZED" or reply["mode"] != "VOICE" or
                reply["active"] or reply["state"] != "IDLE" or not reply["token"] or
                reply["epoch"] == "0"*16):
            raise c._uncertain("ARM not centrally authorized")
        c.token = reply["token"]
        self.epoch = reply["epoch"]
        self.arm_received, self.arm_sent = now, c.last_send
        c.state = "READY"
        return reply

    def start(self, command):
        c = self.c
        command.validate()
        from .core import Intent
        if command.intent == Intent.STOP:
            return self.stop()
        if c.active:
            raise TransportError("BUSY: STOP before new motion")
        if c.request == 0:
            self.open()
        if c.state != "READY":
            raise TransportError("fresh confirmed session required")
        try:
            now = self.clock()
            if now-self.arm_received >= .5:
                raise ProtocolError("ARM expired")
            request = c._message("START", token=c.token, command=command.as_dict(), elapsed=self.elapsed(now))
            reply = c._exchange(request)
            now = self.clock()
            if (reply["authority"] != "ACCEPTED" or reply["active"] != request["request"] or
                    reply["state"] != "ACTIVE" or reply["mode"] != "VOICE" or not self.feedback(reply, now)):
                raise ProtocolError("START not centrally accepted in fresh context")
            c.active = request["request"]
            c.active_since = c.last_send
            c.state = "ACTIVE"
            c.keep_sent = 0
            self.recent[c.active] = c.request_trace[-1]
            self.due = c.last_send+c.keep_period
            return reply
        except (ProtocolError, OSError, TransportError) as exc:
            raise c._uncertain(exc) from exc

    def pump(self, publish=True):
        c = self.c
        if c.state != "ACTIVE" or not c.active:
            return []
        replies = []
        try:
            sock = c._socket()
            sock.setblocking(False)
            self.clock()
            for _ in range(16):
                try:
                    raw = sock.recv(MAX_PACKET+1)
                except (BlockingIOError, InterruptedError):
                    break
                reply = decode_response(raw, c.profile)
                if reply["session"] != c.session or reply["source"] != "VOICE":
                    self.feedback_diagnostics['wrong_session_or_source'] += 1
                    continue
                entry = self.recent.get(reply["request"])
                if entry is None:
                    self.feedback_diagnostics['unknown_request'] += 1
                    continue
                now = self.clock()
                if reply["status"] == "REJECT":
                    c.last_response = reply
                    c.state = "REJECTED"
                    raise TransportError(reply["reason"])
                if reply["authority"] in ("COMPLETED", "LIMIT", "REVOKED", "FAULT", "STOPPED", "CLOSED"):
                    if reply["active"] or reply["token"] or reply["state"] != "IDLE":
                        raise ProtocolError("inconsistent terminal result")
                    self.cancel()
                    c.state = reply["authority"]
                    c.last_response = reply
                    replies.append(reply)
                    return replies
                if (reply["authority"] != "CONTINUING" or reply["active"] != c.active or
                        reply["state"] != "ACTIVE" or reply["mode"] != "VOICE"):
                    raise ProtocolError("inconsistent observation")
                if not self.feedback(reply, now):
                    continue
                if entry["receive_monotonic_s"] is None:
                    c._trace_reply(entry, reply)
                c.last_response = reply
                replies.append(reply)
            now = self.clock()
            # 148pc-ms *1.01 <150bridge-ms; late polling cannot emit a fresh heartbeat.
            if now-self.health_received >= .148:
                raise ProtocolError("central feedback silence")
            if publish and now >= self.due:
                request = c._message("KEEP", token=c.token, active=c.active, elapsed=self.elapsed(now))
                trace = c._send(sock, request)
                self.recent[request["request"]] = trace
                while len(self.recent) > 8:
                    del self.recent[next(iter(self.recent))]
                c.keep_sent += 1
                self.due = c.last_send+c.keep_period
            return replies
        except (ProtocolError, OSError) as exc:
            raise c._uncertain(exc) from exc
        except TransportError:
            c.best_effort_stop()
            raise

    def stop(self):
        c = self.c
        self.cancel()
        c._cancel_pending()
        c.state = "STOPPING"
        reply = c._exchange(c._message("STOP"))
        if reply["authority"] != "STOPPED" or reply["state"] != "IDLE" or reply["active"] or reply["token"]:
            raise c._uncertain("STOP not confirmed")
        c.state = "STOPPED"
        return reply
