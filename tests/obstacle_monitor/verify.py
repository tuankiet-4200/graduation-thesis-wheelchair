"""Reproducible host-only evidence; no STM32 build or device operation."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(argv):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    p = subprocess.run(argv, cwd=ROOT, env=env, text=True, capture_output=True, check=False)
    return dict(command=argv, exit_code=p.returncode, stdout=p.stdout, stderr=p.stderr)


def digest(files):
    h = hashlib.sha256()
    for name in sorted(files):
        h.update(name.encode() + b"\0" + bytes.fromhex(files[name]))
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--output", type=Path, default=HERE / "build/verification.json")
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if not args.output.exists():
        args.output.touch()  # Include the new evidence path in the status audit.
    commands = [
        ["make", "-B", "-C", "tests/obstacle_monitor", "test", "sanitize"],
        ["make", "-B", "-C", "tests/sensor_measurement", "test", "sanitize"],
        ["make", "-B", "-C", "tests/motion_monitor", "test", "sanitize"],
        ["make", "-B", "-C", "tests/control", "test", "sanitize"],
        ["make", "-C", "tests/obstacle_monitor", "isolation"],
        ["git", "diff", "--check"],
    ]
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(run, commands))
    sources = list((ROOT / "firmware/stm32_controller/ObstacleMonitor").rglob("*.[ch]"))
    sources += [p for p in HERE.iterdir() if p.is_file()]
    sources += list((ROOT / "firmware/stm32_controller/SensorMeasurement").rglob("*.[ch]"))
    sources += [ROOT / p for p in (
        "firmware/stm32_controller/MotionControl/Inc/differential_drive.h",
        "firmware/stm32_controller/.cproject", "firmware/stm32_controller/STM32_GPIO_Register.ioc",
        "docs/design/M8_OBSTACLE_MONITOR_CONTRACT_REVISION_2_2.md")]
    whitespace = []
    for p in sources:
        if p.is_relative_to(HERE) or "ObstacleMonitor" in p.parts:
            content = p.read_bytes()
            if not content.endswith(b"\n") or any(line.rstrip(b" \t\r") != line for line in content.split(b"\n")):
                whitespace.append(str(p.relative_to(ROOT)))
    data = dict(
        verification_level="CODE WRITTEN / HOST TESTED; no target build/device/hardware",
        recorded_utc=datetime.now(timezone.utc).isoformat(), platform=platform.platform(),
        head=run(["git", "rev-parse", "HEAD"])["stdout"].strip(),
        branch=run(["git", "branch", "--show-current"])["stdout"].strip(),
        compiler=run(["gcc", "--version"]), commands=results,
        source_sha256={str(p.relative_to(ROOT)): sha(p) for p in sorted(sources)},
        binaries_sha256={str(p.relative_to(ROOT)): sha(p) for p in (HERE / "build").iterdir() if p.is_file() and p.name in ("test", "sanitize")},
        new_source_whitespace_errors=whitespace,
    )
    preserved = True
    if args.baseline:
        b = json.loads(args.baseline.read_text())
        changed = [n for n, expected in b["files"].items() if not (ROOT / n).is_file() or sha(ROOT / n) != expected]
        artifacts = {n: sha(ROOT / n) for n in b["artifacts"] if (ROOT / n).is_file()}
        artifact_changes = [n for n, expected in b["artifacts"].items() if artifacts.get(n) != expected]
        index = subprocess.check_output(["git", "ls-files", "--stage", "-z"], cwd=ROOT)
        unchanged_index = hashlib.sha256(index).hexdigest() == b["index"]
        status = run(["git", "status", "--porcelain=v1", "--untracked-files=all"])["stdout"]
        before = b["status"].splitlines()
        after = status.splitlines()
        data["preservation"] = dict(
            preexisting_files=len(b["files"]), preexisting_changed_or_missing=changed,
            preexisting_digest=digest(b["files"]),
            accepted_artifact_count=len(b["artifacts"]), accepted_artifacts_changed_or_missing=artifact_changes,
            artifacts_digest_before=digest(b["artifacts"]), artifacts_digest_after=digest(artifacts),
            index_unchanged=unchanged_index, head_unchanged=data["head"] == b["head"],
            branch_unchanged=data["branch"] == b["branch"],
            status_removed=[s for s in before if s not in after], status_added=[s for s in after if s not in before],
            tracked_before=sum(not s.startswith("??") for s in before),
            tracked_after=sum(not s.startswith("??") for s in after),
            untracked_before=sum(s.startswith("??") for s in before),
            untracked_after=sum(s.startswith("??") for s in after),
        )
        p = data["preservation"]
        preserved = not changed and not artifact_changes and unchanged_index and p["head_unchanged"] and p["branch_unchanged"] and not p["status_removed"]
    data["passed"] = preserved and not whitespace and all(r["exit_code"] == 0 for r in results)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    for r in results:
        tail = [s for s in r["stdout"].splitlines() if "PASS obstacle_monitor:" in s or "PASS sensor_measurement:" in s or "PASS motion_monitor:" in s or "RESULT:" in s]
        print(json.dumps(dict(command=r["command"], exit_code=r["exit_code"], results=tail)))
        if r["exit_code"]:
            print(r["stderr"])
    print(json.dumps(dict(passed=data["passed"], evidence=str(args.output), whitespace_errors=whitespace)))
    return 0 if data["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
