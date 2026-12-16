"""Bounded local PCM capture and whisper.cpp subprocess adapter."""
from array import array
from dataclasses import dataclass
from pathlib import Path
import math
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import wave


class AudioError(RuntimeError):
    pass


class InferenceTimeout(AudioError):
    """Recoverable only after confirmed cleanup AND an authority-free owner ACK."""
    def __init__(self):
        super().__init__('inference timed out')
        self.details = {}


def check_wav(path):
    try:
        with wave.open(str(path), "rb") as wav:
            n = wav.getnframes()
            if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate(), wav.getcomptype()) != (1, 2, 16000, "NONE"):
                raise AudioError("WAV must be mono PCM16 at 16000 Hz")
            if not 4000 <= n <= 128000:
                raise AudioError("audio must be 0.25 to 8 seconds")
            raw = wav.readframes(n)
            if len(raw) != n * 2:
                raise AudioError("truncated WAV")
    except (OSError, EOFError, wave.Error) as exc:
        raise AudioError(f"cannot read WAV: {exc}") from exc
    samples = array("h", raw)
    if sys.byteorder != "little":
        samples.byteswap()
    # Only a silence floor; not a speech detector or proof of intended speech.
    rms = math.sqrt(sum(x * x for x in samples) / n) / 32768.0
    if rms < 0.001:
        raise AudioError("audio is silent or below the RMS floor")
    return n / 16000


@dataclass(frozen=True)
class Transcription:
    text: str
    elapsed_s: float
    audio_s: float
    model: str


class Whisper:
    def __init__(self, executable, model, threads=4, timeout=60):
        self.executable = shutil.which(str(executable))
        self.model = Path(model).expanduser().resolve()
        if not self.executable or not self.model.is_file():
            raise AudioError("whisper-cli executable or model is missing")
        if type(threads) is not int or not 1 <= threads <= 16:
            raise AudioError("threads must be 1..16")
        if not math.isfinite(timeout) or not 0 < timeout <= 120:
            raise AudioError("inference timeout must be 0..120 seconds")
        self.threads, self.timeout = threads, timeout

    def transcribe(self, path, cancel=None, *, allow_empty=False):
        cancel = cancel or threading.Event()
        duration = check_wav(path)
        if cancel.is_set():
            raise AudioError("inference cancelled")
        with tempfile.TemporaryDirectory(prefix="voice-asr-") as directory:
            output = Path(directory) / "result"
            args = [self.executable, "-m", str(self.model), "-f", str(Path(path).resolve()),
                    "-l", "en", "-t", str(self.threads), "-bs", "5", "-bo", "5",
                    "-ng", "-nt", "-otxt", "-of", str(output)]
            started = time.monotonic()
            try:
                # Files avoid pipe deadlocks while allowing cancellation polling.
                with tempfile.TemporaryFile() as log:
                    process = subprocess.Popen(args, stdout=log, stderr=log)
                    failure = None
                    try:
                        while process.poll() is None:
                            if cancel.wait(0.05):
                                raise AudioError("inference cancelled")
                            if time.monotonic() - started >= self.timeout:
                                failure = InferenceTimeout()
                                raise failure
                        if cancel.is_set():
                            raise AudioError("inference cancelled")
                        if process.returncode:
                            log.seek(0)
                            raise AudioError("whisper-cli failed: " + log.read(2000).decode(errors="replace"))
                    finally:
                        if process.poll() is None:
                            process.kill()
                        try:
                            process.wait(timeout=.2)
                        except subprocess.TimeoutExpired as exc:
                            raise AudioError('whisper cleanup did not reap within200ms; unsafe to recover') from exc
                        if failure is not None:
                            log.seek(0,2);size=log.tell();log.seek(max(0,size-2000))
                            failure.details = dict(pid=process.pid, exitcode=process.returncode,
                                reaped=True, elapsed_s=time.monotonic()-started,
                                timeout_s=self.timeout, argv=args,
                                diagnostic_tail=log.read(2000).decode(errors='replace'))
                result = output.with_suffix(".txt")
                if not result.is_file() or result.stat().st_size > 4096:
                    raise AudioError("missing or oversized transcription output")
                text = result.read_text(encoding="utf-8").strip()
                if (not text and not allow_empty) or len(text) > 160:
                    raise AudioError("empty or oversized transcript")
            except (OSError, UnicodeError) as exc:
                raise AudioError(str(exc)) from exc
        return Transcription(text, time.monotonic() - started, duration, self.model.name)


class Recorder:
    """Start on explicit UI action, finish on release/Enter; hard cap is 8s."""
    def __init__(self, path, device="default"):
        self.path = Path(path)
        self.log = tempfile.TemporaryFile()
        try:
            self.process = subprocess.Popen(
                ["arecord", "-q", "-D", device, "-t", "wav", "-f", "S16_LE", "-r", "16000",
                 "-c", "1", "-d", "8", str(self.path)], stdout=subprocess.DEVNULL, stderr=self.log)
        except OSError as exc:
            self.log.close()
            raise AudioError(f"microphone unavailable: {exc}") from exc

    def finish(self):
        manual = self.process.poll() is None
        if manual:
            self.process.send_signal(signal.SIGINT)
        try:
            code = self.process.wait(timeout=2)
            # arecord may report a signal exit after finalizing the WAV header.
            if code not in (0, 1, -signal.SIGINT) or (code != 0 and not manual):
                self.log.seek(0)
                raise AudioError("microphone capture failed: " + self.log.read(2000).decode(errors="replace"))
            check_wav(self.path)
        except subprocess.TimeoutExpired as exc:
            raise AudioError("microphone failed to stop") from exc
        finally:
            self.close()

    def close(self):
        if self.process.poll() is None:
            self.process.kill()
        self.process.wait()
        self.log.close()
