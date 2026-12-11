#!/usr/bin/env python3
"""Offline integrity only. No device or build commands."""
from pathlib import Path
import hashlib,json
root=Path(__file__).resolve().parent
manifest=json.loads((root/"manifest.json").read_text())
for name,entry in manifest["files"].items():
 p=root/name
 assert p.is_file(),name
 assert p.stat().st_size==entry["bytes"],name
 assert hashlib.sha256(p.read_bytes()).hexdigest()==entry["sha256"],name
summary=json.loads((root/"summary.json").read_text())
assert summary["observed_output_invariants"]["sample_count"]==1060
assert summary["observed_output_invariants"]["all_sampled_outputs_inhibited_and_zero"]
print("PASS",len(manifest["files"]),"evidence files; no hardware/build access")
