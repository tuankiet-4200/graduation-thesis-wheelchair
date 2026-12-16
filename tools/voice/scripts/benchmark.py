"""Evaluate ASR -> parser only; no confirmation or command dispatch."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import statistics
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from voice_control.audio import Whisper, AudioError
from voice_control.core import Parser

p = argparse.ArgumentParser()
p.add_argument("--manifest", type=Path, required=True)
p.add_argument("--audio-dir", type=Path, required=True)
p.add_argument("--model", type=Path, required=True)
p.add_argument("--whisper-cli", required=True)
p.add_argument("--output", type=Path, required=True)
p.add_argument("--audio-kind", choices=("synthetic", "human-recorded"), required=True)
p.add_argument("--repeats", type=int, default=1)
a = p.parse_args()
if not 1 <= a.repeats <= 10:
    p.error("repeats must be 1..10")
backend, parser = Whisper(a.whisper_cli, a.model), Parser()
rows = []
for repeat in range(a.repeats):
    for line in a.manifest.read_text().splitlines():
        case = json.loads(line)
        wav = a.audio_dir / (case["id"] + ".wav")
        row = {**case, "repeat": repeat, "command": None, "error": None,
               "wav_sha256": hashlib.sha256(wav.read_bytes()).hexdigest()}
        try:
            result = backend.transcribe(wav)
            row.update(transcript=result.text, audio_s=result.audio_s, elapsed_s=result.elapsed_s)
            try:
                row["command"] = parser.parse(result.text).as_dict()
            except ValueError:
                pass
        except AudioError as exc:
            row["error"] = str(exc)
        row["match"] = row["error"] is None and row["command"] == case["expected"]
        rows.append(row)
        print(json.dumps(row), flush=True)
times = [r["elapsed_s"] for r in rows if "elapsed_s" in r]
report = {"environment": platform.platform(), "python": platform.python_version(),
          "whisper_revision": "4979e04f5dcaccb36057e059bbaed8a2f5288315",
          "decoder": "English; CPU; beam_size=5; best_of=5; default fallback; no grammar prompt",
          "audio_kind": a.audio_kind, "model": a.model.name,
          "model_sha256": hashlib.sha256(a.model.read_bytes()).hexdigest(),
          "threads": 4, "timing": "wall time per subprocess including model load; CPU only",
          "median_s": statistics.median(times) if times else None,
          "matches": sum(r["match"] for r in rows), "total": len(rows), "results": rows}
a.output.parent.mkdir(parents=True, exist_ok=True)
a.output.write_text(json.dumps(report, indent=2) + "\n")
