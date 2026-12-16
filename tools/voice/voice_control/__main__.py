"""One utterance; explicit confirmation; default MockSink or explicit UDP profile."""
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
    result = {"state": session.state, "error": session.error, "outputs": session.sink.events}
    if hasattr(session.sink, "client"):
        result["transport_state"] = session.sink.client.state
        result["request_trace"] = session.sink.client.request_trace
    print(json.dumps(result), flush=True)


def udp_active(session, vmoff_check=None, pulse_keeps=None):
    from .udp_transport import next_keep_at
    client = session.sink.client
    print(f"UDP {client.profile} ACTIVE: /stop or /cancel stops; EOF/Ctrl-C stops and closes. "
          "B-Lite device scope is at most 4 seconds; microphone is not listening while active.", flush=True)
    next_keep = next_keep_at(client.last_send, time.monotonic(), client.keep_period)
    if vmoff_check == "loss":
        next_keep = client.active_since + .25  # Deliberate silence, then terminal query once.
    pipeline = client.profile == "B_LITE_DEVICE"
    while client.active:
        stop_at = client.active_since + .20 if vmoff_check == "stop" else float("inf")
        if time.monotonic() >= stop_at:
            session.stop()
            break
        line = read_line(min(.005 if pipeline else .05,
                             (.005 if vmoff_check == "loss" else client.last_send+client.keep_period-time.monotonic()) if pipeline else next_keep-time.monotonic(),
                             stop_at-time.monotonic()))
        if line in ("/stop", "/cancel"):
            session.stop()
            break
        if line is not None:
            print("Active request: use /stop; a new movement requires a new confirmed session.", flush=True)
        if pipeline:
            try:
                session.sink.service(publish=vmoff_check != "loss")
                if pulse_keeps is not None and client.keep_sent >= pulse_keeps and client.active:
                    session.stop()  # supersede outstanding KEEP immediately; no ACK wait first
            except RuntimeError as exc:
                session.fail(exc)
                break
        elif client.active and time.monotonic() >= next_keep:
            try:
                session.sink.heartbeat()
                if vmoff_check == "loss" and client.state != "REVOKED":
                    client.best_effort_stop()
                    raise RuntimeError("VM-OFF silence did not return correlated REVOKED")
            except RuntimeError as exc:
                session.fail(exc)
                break
            next_keep = next_keep_at(client.last_send, time.monotonic(), client.keep_period)
    if client.state in ("COMPLETED", "LIMIT", "REVOKED", "FAULT"):
        session._state(client.state)


def acquire(args, session):
    with tempfile.TemporaryDirectory(prefix="voice-ptt-") as directory:
        path = args.wav
        if args.mic:
            print("Press Enter to start recording; /stop sends STOP to the selected sink.", flush=True)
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
        description="English direction voice — local mock or explicit B-Lite device profile",
        epilog="Say Forward, Backward, Turn left, Turn right or Stop. "
               "Forward/Backward request continuous motion; turns target 90 degrees. "
               "Movement requires confirmation; B-Lite device profile retains the 4-second bound.")
    modes = p.add_mutually_exclusive_group(required=True)
    modes.add_argument("--text")
    modes.add_argument("--wav", type=Path)
    modes.add_argument("--mic", action="store_true")
    modes.add_argument("--interactive-mic", action="store_true",
                       help="persistent actual microphone; concurrent ASR and independent UDPv2 owner")
    p.add_argument("--offline-mic",action="store_true",help="interactive MockSink only; rejects UDP, no socket/motor")
    p.add_argument("--console",choices=("human","json"),default="human",help="interactive operator display; JSON evidence always in --event-log")
    p.add_argument("--event-log",type=Path,help="new exclusive JSONL evidence file for interactive mode")
    p.add_argument("--vad-endpoint",type=float,default=.20,help="candidate endpoint silence .10.. .50 seconds")
    p.add_argument("--clip-cap",type=float,default=2.,help="candidate utterance cap1..2.5 seconds; capped movement rejected")
    p.add_argument("--model", type=Path)
    p.add_argument("--whisper-cli", default="whisper-cli")
    p.add_argument("--threads", type=int, default=4)
    p.add_argument("--device", default="default")
    p.add_argument("--asr-timeout", type=float, default=2., help="interactive worker progress budget .25..5 seconds")
    p.add_argument("--vad-rms", type=float, default=.008, help="interactive segmentation RMS .001.. .1")
    p.add_argument("--keyboard-stop-only", action="store_true",
                   help="interactive fallback: recognize only while idle; keyboard /stop during ACTIVE")
    p.add_argument("--udp", metavar="IP:PORT", help="V5.1 UDP peer, e.g. 127.0.0.1:8765; select real device profile explicitly")
    p.add_argument("--vmoff-check", choices=("stop", "loss"),
                   help="physically disconnected VM only: automatic STOP at200ms or omit heartbeats until source expiry")
    p.add_argument("--device-profile", choices=("MOCK_ONLY", "B_LITE_DEVICE"), default="MOCK_ONLY")
    p.add_argument("--pulse-keeps", type=int,
                   help="B-Lite bounded pulse: priority STOP immediately after N KEEP sends (1..60)")
    p.add_argument("--udp-timeout", type=float, default=0.15, help="response deadline in seconds (default .15)")
    args = p.parse_args()
    if args.keyboard_stop_only and not args.interactive_mic:
        p.error("--keyboard-stop-only requires --interactive-mic")
    if args.offline_mic and (not args.interactive_mic or args.udp or args.device_profile!="MOCK_ONLY"):
        p.error("--offline-mic requires --interactive-mic and MOCK_ONLY; rejects --udp before opening anything")
    if args.interactive_mic:
        if (args.model is None or args.vmoff_check or args.pulse_keeps is not None or
            (not args.offline_mic and (not args.udp or args.device_profile!="B_LITE_DEVICE"))):
            p.error("interactive mode requires English model and either offline MOCK_ONLY or explicit device UDP; no pulse flags")
        if args.event_log is None:p.error("--interactive-mic requires --event-log NEW_FILE; do not pipe evidence through tee")
        from .interactive import run
        try:return run(args)
        except (AudioError,OSError,ValueError) as exc:
            if args.console=="json":print(json.dumps({"event":"ERROR","error":str(exc)}),flush=True)
            else:print("BLOCKED: "+str(exc)+". Keep/cut VM OFF.",flush=True)
            return 2
    if args.vmoff_check and (not args.udp or args.device_profile != "B_LITE_DEVICE"):
        p.error("--vmoff-check requires --udp and --device-profile B_LITE_DEVICE; physically disconnect VM")
    if args.pulse_keeps is not None and (not args.udp or args.device_profile != "B_LITE_DEVICE" or
                                       args.vmoff_check or not 1 <= args.pulse_keeps <= 60):
        p.error("--pulse-keeps requires B_LITE_DEVICE UDP,1..60, and no --vmoff-check")
    if args.text is None and args.model is None:
        p.error("--model is required for --wav/--mic")
    client = None
    if args.udp:
        from .udp_transport import UDPClient, UDPSink
        try:
            host, port = args.udp.rsplit(":", 1)
            client = UDPClient(host, int(port), args.udp_timeout, args.device_profile)
        except ValueError as exc:
            p.error(str(exc))
        session = Session(sink=UDPSink(client))
    else:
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
        if client and client.active:
            print(f"{client.profile} STM32/transport result: " + json.dumps(client.last_response), flush=True)
            udp_active(session, args.vmoff_check, args.pulse_keeps)
        emit(session)
        return 0 if session.state in ("MOCK_OUTPUT", "DEVICE_OUTPUT", "COMPLETED", "LIMIT") else 2
    except (EOFError, KeyboardInterrupt):
        if client and client.active:
            session.stop()
        else:
            session.cancel()
        emit(session)
        return 2
    except (AudioError, OSError) as exc:
        session.fail(exc)
        emit(session)
        return 2
    finally:
        if client:
            client.close()


if __name__ == "__main__":
    raise SystemExit(main())
