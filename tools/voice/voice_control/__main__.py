"""One utterance per invocation; explicit terminal confirmation, local output only."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import select
import sys
import tempfile
import threading
import time
from pathlib import Path
from .audio import AudioError, Recorder, Whisper
from .core import Session


def read_line(timeout):
    if not select.select([sys.stdin], [], [], max(0, timeout))[0]:
        return None
    line = sys.stdin.readline()
    if not line:
        raise EOFError
    return line.strip()


def emit(session):
    print(json.dumps({"state": session.state, "error": session.error,
                      "outputs": session.sink.events}), flush=True)


def acquire(args, session):
    with tempfile.TemporaryDirectory(prefix="voice-ptt-") as directory:
        path = args.wav
        if args.mic:
            print("Press Enter to start recording; /stop is LOCAL STOP.", flush=True)
            while True:
                line = read_line(0.1)
                if line in ("/stop", "/cancel"):
                    session.stop() if line == "/stop" else session.cancel()
                    return None
                if line == "":
                    break
            path = Path(directory) / "capture.wav"
            recorder = Recorder(path, args.device)
            print("Recording: press Enter to finish (max 8 s); /stop or /cancel aborts.", flush=True)
            try:
                while recorder.process.poll() is None:
                    line = read_line(0.05)
                    if line in ("/stop", "/cancel"):
                        session.stop() if line == "/stop" else session.cancel()
                        return None
                    if line == "":
                        break
                recorder.finish()
            finally:
                recorder.close()
        backend = Whisper(args.whisper_cli, args.model, args.threads)
        cancel = threading.Event()
        print("Transcribing English offline. /stop or /cancel discards this result.", flush=True)
        with ThreadPoolExecutor(max_workers=1) as worker:
            job = worker.submit(backend.transcribe, path, cancel)
            try:
                while not job.done():
                    line = read_line(0.05)
                    if line in ("/stop", "/cancel"):
                        cancel.set()
                        session.stop() if line == "/stop" else session.cancel()
                        return None
                    # Never queue a confirmation while recognition is running.
                result = job.result()
                print(json.dumps({"transcript": result.text, "model": result.model,
                                  "audio_s": result.audio_s, "asr_elapsed_s": round(result.elapsed_s, 3)}), flush=True)
                return result.text
            finally:
                cancel.set()


def main():
    p = argparse.ArgumentParser(
        description="English direction voice — LOCAL MOCK ONLY",
        epilog="Say Forward, Backward, Turn left, Turn right or Stop. "
               "Forward/Backward request continuous motion; turns target 90 degrees. "
               "Movement requires confirmation; no firmware authorization is issued.")
    modes = p.add_mutually_exclusive_group(required=True)
    modes.add_argument("--text")
    modes.add_argument("--wav", type=Path)
    modes.add_argument("--mic", action="store_true")
    p.add_argument("--model", type=Path)
    p.add_argument("--whisper-cli", default="whisper-cli")
    p.add_argument("--threads", type=int, default=4)
    p.add_argument("--device", default="default")
    args = p.parse_args()
    if args.text is None and args.model is None:
        p.error("--model is required for --wav/--mic")
    session = Session()
    try:
        text = args.text if args.text is not None else acquire(args, session)
        if text is not None:
            print("TRANSCRIPT: " + text, flush=True)
            command = session.recognize(text)
            if command:
                print("PARSED: " + json.dumps(command.as_dict()), flush=True)
        if session.pending:
            print(f"PENDING_CONFIRMATION: type /confirm {session.pending_id} within 10 s. "
                  "Use /stop or /cancel.", flush=True)
            while session.tick() == "PENDING_CONFIRMATION":
                line = read_line(min(0.1, session.deadline - time.monotonic()))
                if line is None:
                    continue
                if line == "/stop":
                    session.stop()
                elif line == f"/confirm {session.pending_id}":
                    session.confirm(session.pending_id)
                else:
                    session.cancel()  # no spoken/implicit confirmation
        emit(session)
        return 0 if session.state == "MOCK_OUTPUT" else 2
    except (EOFError, KeyboardInterrupt):
        session.cancel()
        emit(session)
        return 2
    except (AudioError, OSError) as exc:
        session.fail(exc)
        emit(session)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
