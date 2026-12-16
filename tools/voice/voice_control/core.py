"""Strict whole-utterance parsing and a single-owner confirmation session."""
from dataclasses import dataclass
from enum import Enum
import math
from pathlib import Path
import re
import time


class Intent(str, Enum):
    FORWARD = "FORWARD"
    BACKWARD = "BACKWARD"
    TURN_LEFT = "TURN_LEFT"
    TURN_RIGHT = "TURN_RIGHT"
    STOP = "STOP"


@dataclass(frozen=True)
class Command:
    """Application intent only. continuous=True is not a firmware authorization."""
    intent: Intent
    continuous: bool = False
    angle_deg: int | None = None

    def validate(self):
        if not isinstance(self.intent, Intent):
            raise ValueError("unknown intent")
        if type(self.continuous) is not bool:
            raise ValueError("continuous must be boolean")
        if self.intent in (Intent.FORWARD, Intent.BACKWARD):
            if not self.continuous or self.angle_deg is not None:
                raise ValueError("forward/backward require continuous=true and no angle")
        elif self.intent in (Intent.TURN_LEFT, Intent.TURN_RIGHT):
            if (type(self.angle_deg) is not int or self.angle_deg != 90 or
                    self.continuous):
                raise ValueError("invalid turn parameters")
        elif self.continuous or self.angle_deg is not None:
            raise ValueError("STOP cannot have parameters")
        return self

    def as_dict(self):
        self.validate()
        result = {"intent": self.intent.value}
        if self.continuous:
            result["continuous"] = True
        if self.angle_deg is not None:
            result["angle_deg"] = self.angle_deg
        return result


def normalize(text: str) -> str:
    if not isinstance(text, str) or len(text) > 160:
        raise ValueError("empty, non-text or oversized transcript")
    if any(ord(c) > 127 or (ord(c) < 32 and c not in "\t\r\n") for c in text):
        raise ValueError("only ASCII English transcripts supported")
    text = re.sub(r"[ \t\r\n]+", " ", text).strip().lower()
    if text.endswith((".", "!")):
        text = text[:-1].rstrip()
    if not text or not re.fullmatch(r"[a-z0-9. ]+", text):
        raise ValueError("unsupported transcript characters")
    return text


class Parser:
    def __init__(self, grammar=None):
        grammar = grammar or Path(__file__).resolve().parents[1] / "shared/grammar.tsv"
        self.commands = {}
        for line in Path(grammar).read_text(encoding="ascii").splitlines():
            if not line or line.startswith("#"):
                continue
            phrase, intent, continuous, angle = line.split("\t")
            if continuous not in ("0", "1"):
                raise ValueError("invalid continuous flag in grammar")
            command = Command(Intent(intent), continuous == "1", int(angle) or None).validate()
            if phrase != normalize(phrase) or phrase in self.commands:
                raise ValueError("duplicate or unnormalized grammar entry")
            self.commands[phrase] = command

    def parse(self, text: str) -> Command:
        key = normalize(text)
        if key not in self.commands:
            raise ValueError("utterance is not one complete supported command")
        return self.commands[key].validate()


class MockSink:
    """In-memory output only; no device, network, serialization or retry layer."""
    def __init__(self):
        self.events = []

    def emit(self, command: Command):
        self.events.append({"kind": "MOCK_ONLY", **command.as_dict()})


class Session:
    """Call only from the UI thread. ASR workers must not call this object."""
    def __init__(self, parser=None, sink=None, clock=time.monotonic, timeout=10.0):
        if not math.isfinite(timeout) or not 0 < timeout <= 60:
            raise ValueError("invalid confirmation timeout")
        self.parser = parser or Parser()
        self.sink = sink or MockSink()
        self.clock = clock
        self.timeout = timeout
        self.state = "IDLE"
        self.history = [self.state]
        self.pending = None
        self.pending_id = 0
        self.deadline = 0.0
        self.error = ""

    def _state(self, value):
        self.state = value
        self.history.append(value)

    def cancel(self, state="CANCELLED"):
        self.pending = None
        self.deadline = 0.0
        self._state(state)

    def fail(self, reason):
        self.error = str(reason)
        self.cancel("ERROR")

    def tick(self):
        if self.pending is not None and self.clock() >= self.deadline:
            self.cancel("TIMED_OUT")
        return self.state

    def recognize(self, text):
        self.cancel()
        self.error = ""
        self._state("RECOGNIZED")
        try:
            command = self.parser.parse(text)
            self._state("PARSED")
            command.validate()
            self._state("VALIDATED")
        except ValueError as exc:
            self.error = str(exc)
            self._state("REJECTED")
            return None
        if command.intent == Intent.STOP:
            self.stop()
        else:
            self.pending_id += 1
            self.pending = command
            self.deadline = self.clock() + self.timeout
            self._state("PENDING_CONFIRMATION")
        return command

    def confirm(self, pending_id):
        self.tick()
        if self.pending is None:
            return False
        if type(pending_id) is not int or pending_id != self.pending_id:
            self.cancel("REJECTED")
            return False
        command = self.pending
        self.pending = None  # consume once, also on sink failure
        self.deadline = 0.0
        try:
            command.validate()
            self._state("CONFIRMED")
            self.sink.emit(command)
            self._state(getattr(self.sink, "output_state", "MOCK_OUTPUT"))
            return True
        except Exception as exc:
            self.fail(exc)
            return False

    def stop(self):
        self.cancel()
        try:
            self.sink.emit(Command(Intent.STOP))
            self._state(getattr(self.sink, "output_state", "MOCK_OUTPUT"))
        except Exception as exc:
            self.fail(exc)
