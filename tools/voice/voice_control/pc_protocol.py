"""V5.1 bounded PC JSON/UDP profiles, distinct from the STM32 UART protocol."""
import json
import re
from .core import Command, Intent

VERSION = 1
MAX_PACKET = 512
MAX_REQUEST = 0xffffffff
BASE = {"v", "type", "source", "session", "request"}
TYPES = {"OPEN": set(), "START": {"token", "command"},
         "KEEP": {"token", "active"}, "STOP": set(), "CLOSE": set()}


class ProtocolError(ValueError):
    def __init__(self, message, request=None):
        super().__init__(message)
        self.request = request


def valid_id(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{32}", value) is not None and value != "0" * 32


def integer(value, minimum=1):
    return type(value) is int and minimum <= value <= MAX_REQUEST


def command_from_dict(value):
    if not isinstance(value, dict) or "intent" not in value:
        raise ProtocolError("invalid command object")
    try:
        intent = Intent(value["intent"])
        keys = {"intent", "continuous"} if intent in (Intent.FORWARD, Intent.BACKWARD) else (
            {"intent"} if intent == Intent.STOP else {"intent", "angle_deg"})
        if set(value) != keys:
            raise ValueError("unexpected or missing command fields")
        return Command(intent, value.get("continuous", False), value.get("angle_deg")).validate()
    except (ValueError, TypeError) as exc:
        raise ProtocolError(str(exc)) from exc


def validate_request(r):
    if not isinstance(r, dict) or not BASE <= set(r):
        raise ProtocolError("missing request header")
    if not valid_id(r["session"]) or not integer(r["request"]) or r["source"] not in ("VOICE", "HAND"):
        raise ProtocolError("invalid identity")
    # Only a validated identity can be echoed in an error response.
    if type(r["v"]) is not int or r["v"] not in (1, 2):
        raise ProtocolError("unsupported version", r)
    types = TYPES if r["v"] == 1 else {"ARM": set(), **{k: v for k, v in TYPES.items() if k != "OPEN"}}
    fields = types.get(r["type"]) if isinstance(r["type"], str) else None
    if fields is not None and r["v"] == 2 and r["type"] in ("START", "KEEP"):
        fields = fields | {"elapsed"}
        if not integer(r.get("elapsed"), 0) or r["elapsed"] > 5000:
            raise ProtocolError("invalid relative generation timestamp", r)
    if fields is None or set(r) != BASE | fields:
        raise ProtocolError("unknown type or fields", r)
    if r["type"] in ("START", "KEEP") and not valid_id(r["token"]):
        raise ProtocolError("invalid token", r)
    if r["type"] == "KEEP" and not integer(r["active"]):
        raise ProtocolError("invalid active request", r)
    if r["type"] == "START":
        try:
            c = command_from_dict(r["command"])
            if c.intent == Intent.STOP:
                raise ProtocolError("use STOP message")
        except ProtocolError as exc:
            raise ProtocolError(str(exc), r) from exc
    return r


def _pairs(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ProtocolError("duplicate JSON key")
        out[key] = value
    return out


def _load(data):
    if not isinstance(data, bytes) or not 1 <= len(data) <= MAX_PACKET:
        raise ProtocolError("packet length must be 1..512 bytes")
    try:
        return json.loads(data.decode("ascii"), object_pairs_hook=_pairs,
                          parse_constant=lambda _: (_ for _ in ()).throw(ProtocolError("non-finite number")))
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise ProtocolError(str(exc)) from exc


def _dump(value):
    try:
        data = json.dumps(value, separators=(",", ":"), sort_keys=True, allow_nan=False).encode("ascii")
    except (ValueError, TypeError, UnicodeError) as exc:
        raise ProtocolError(str(exc)) from exc
    if len(data) > MAX_PACKET:
        raise ProtocolError("oversized packet")
    return data


def encode_request(r):
    return _dump(validate_request(r))


def decode_request(data):
    return validate_request(_load(data))


RESPONSE_KEYS = {"v", "kind", "bridge", "session", "request", "source", "status",
                 "authority", "reason", "mode", "state", "active", "token"}


def validate_response(r, profile="MOCK_ONLY"):
    if profile not in ("MOCK_ONLY", "B_LITE_DEVICE"):
        raise ProtocolError("unknown response profile")
    expected = RESPONSE_KEYS | ({"epoch", "elapsed", "report"} if profile == "B_LITE_DEVICE" else set())
    if not isinstance(r, dict) or set(r) != expected:
        raise ProtocolError("invalid response fields")
    if profile == "B_LITE_DEVICE" and (
            not isinstance(r["epoch"], str) or re.fullmatch(r"[0-9a-f]{16}", r["epoch"]) is None or
            not integer(r["elapsed"], 0) or r["elapsed"] > 5500 or not integer(r["report"], 0)):
        raise ProtocolError("invalid session context")
    authorities = ("AUTHORIZED", "NOT_AUTHORIZED", "ACCEPTED", "CONTINUING", "STOPPED", "CLOSED", "REJECTED")
    if profile == "B_LITE_DEVICE":
        authorities += ("COMPLETED", "LIMIT", "REVOKED", "FAULT")
    if (type(r["v"]) is not int or r["v"] != (2 if profile == "B_LITE_DEVICE" else VERSION) or r["kind"] != profile or
            r["bridge"] != "RECEIVED" or not valid_id(r["session"]) or
            not integer(r["request"]) or r["source"] not in ("VOICE", "HAND") or
            r["status"] not in ("ACK", "REJECT") or r["authority"] not in authorities or
            r["mode"] not in ("OFF", "HAND", "VOICE") or r["state"] not in ("IDLE", "ACTIVE") or
            not integer(r["active"], 0) or (r["token"] != "" and not valid_id(r["token"])) or
            not isinstance(r["reason"], str) or re.fullmatch(r"[A-Z_]{1,40}", r["reason"]) is None):
        raise ProtocolError("invalid response values")
    if ((r["status"] == "REJECT") != (r["authority"] == "REJECTED") or
            (r["state"] == "IDLE") != (r["active"] == 0)):
        raise ProtocolError("inconsistent response")
    return r


def encode_response(r, profile="MOCK_ONLY"):
    return _dump(validate_response(r, profile))


def decode_response(data, profile="MOCK_ONLY"):
    return validate_response(_load(data), profile)
