"""Real WAV -> CLI -> local mock checks; all confirmations are AUTOMATED TEST INPUT.

Use --audio-dir with shared/smoke.jsonl fixtures, or --wav for a Forward clip.
Never use this script as evidence of manual user confirmation/microphone PASS.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import threading

ROOT = Path(__file__).resolve().parents[1]
p = argparse.ArgumentParser(description=__doc__)
source = p.add_mutually_exclusive_group(required=True)
source.add_argument("--wav", type=Path)
source.add_argument("--audio-dir", type=Path)
p.add_argument("--model", required=True)
p.add_argument("--whisper-cli", required=True)
a = p.parse_args()
env = {**os.environ, "PYTHONPATH": str(ROOT), "PYTHONDONTWRITEBYTECODE": "1"}


def run_case(name, wav, action, state, outputs, parsed=None):
    proc = subprocess.Popen([sys.executable, "-m", "voice_control", "--wav", str(wav),
                             "--model", a.model, "--whisper-cli", a.whisper_cli],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, env=env)
    timer = threading.Timer(75, proc.kill)
    timer.start()
    lines = []
    try:
        for line in proc.stdout:
            print(line, end="", flush=True)
            lines.append(line)
            if line.startswith("PENDING_CONFIRMATION:"):
                if action == "confirm":
                    proc.stdin.write("/confirm 1\n"); proc.stdin.flush()
                elif action == "cancel":
                    proc.stdin.write("/cancel\n"); proc.stdin.flush()
                # 'expire' and 'reject' never send any confirmation.
            if action == "stop-during-asr" and line.startswith("Transcribing English offline."):
                proc.stdin.write("/stop\n"); proc.stdin.flush()
        code = proc.wait()
        result = json.loads(lines[-1])
        expected_code = 0 if state == "MOCK_OUTPUT" else 2
        if code != expected_code or result["state"] != state or result["outputs"] != outputs:
            raise AssertionError(f"{name}: exit={code}, result={result}")
        if parsed is not None:
            objects = [json.loads(line[len("PARSED: "):]) for line in lines if line.startswith("PARSED: ")]
            if objects != [parsed]:
                raise AssertionError(f"{name}: unexpected parsed object {objects}")
        print(f"E2E {name}: PASS (automated test input; MOCK_ONLY; not manual confirmation)", flush=True)
    finally:
        timer.cancel()
        if proc.poll() is None:
            proc.kill()
        proc.wait()
        proc.stdin.close(); proc.stdout.close()


if a.audio_dir:
    for line in (ROOT / "shared/smoke.jsonl").read_text().splitlines():
        case = json.loads(line)
        command = case["expected"]
        run_case(case["id"], a.audio_dir / (case["id"] + ".wav"),
                 "confirm" if command else "reject",
                 "MOCK_OUTPUT" if command else "REJECTED",
                 [{"kind": "MOCK_ONLY", **command}] if command else [], command)
    forward = a.audio_dir / "00.wav"
else:
    forward = a.wav
    run_case("forward", forward, "confirm", "MOCK_OUTPUT",
             [{"kind": "MOCK_ONLY", "intent": "FORWARD", "continuous": True}])
run_case("cancel", forward, "cancel", "CANCELLED", [])
run_case("expired-confirmation", forward, "expire", "TIMED_OUT", [])
run_case("stop-during-asr", forward, "stop-during-asr", "MOCK_OUTPUT",
         [{"kind": "MOCK_ONLY", "intent": "STOP"}])
