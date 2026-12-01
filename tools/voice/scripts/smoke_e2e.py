"""Automated terminal confirmation for a known forward-500 WAV, MOCK ONLY.

This is test input, not evidence of a human confirmation or microphone test.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import threading

p = argparse.ArgumentParser()
p.add_argument("--wav", required=True)
p.add_argument("--model", required=True)
p.add_argument("--whisper-cli", required=True)
a = p.parse_args()
env = {**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1])}
for action in ("confirm", "stop-during-asr"):
    proc = subprocess.Popen([sys.executable, "-m", "voice_control", "--wav", a.wav,
                             "--model", a.model, "--whisper-cli", a.whisper_cli],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, env=env)
    timer = threading.Timer(70, proc.kill)
    timer.start()
    lines = []
    try:
        for line in proc.stdout:
            print(line, end="", flush=True)
            lines.append(line)
            if action == "confirm" and line.startswith("PENDING_CONFIRMATION:"):
                proc.stdin.write("/confirm 1\n"); proc.stdin.flush()
            if action == "stop-during-asr" and line.startswith("Transcribing English offline."):
                proc.stdin.write("/stop\n"); proc.stdin.flush()
        if proc.wait() != 0:
            raise SystemExit(f"{action}: CLI failed")
        result = json.loads(lines[-1])
        expected = {"kind": "MOCK_ONLY", "intent": "FORWARD", "distance_mm": 500} if action == "confirm" else {"kind": "MOCK_ONLY", "intent": "STOP"}
        if result["outputs"] != [expected]:
            raise SystemExit(f"unexpected outputs: {result}")
        print(f"E2E {action}: PASS (automated test input, local mock)")
    finally:
        timer.cancel()
        if proc.poll() is None:
            proc.kill()
        proc.wait()
        proc.stdin.close(); proc.stdout.close()
