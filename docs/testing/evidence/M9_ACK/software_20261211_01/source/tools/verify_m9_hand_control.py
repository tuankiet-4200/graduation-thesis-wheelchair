#!/usr/bin/env python3
"""Focused host/build evidence. Never opens a device or runs flash/monitor."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
SUITES = ("hand_control_input", "gesture", "mpu6050", "hand", "bridge", "espnow",
          "protocol", "grant_link", "control", "bridge_isolation", "observation_rf")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def config_values(path):
    result = {}
    for line in path.read_text().splitlines():
        if line.startswith("CONFIG_") and "=" in line:
            key, value = line.split("=", 1)
            result[key] = value
        elif line.startswith("# CONFIG_") and line.endswith(" is not set"):
            result[line[2:-11]] = "n"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--idf", type=Path, default=Path.home()/"esp/esp-idf")
    parser.add_argument("--host-only", action="store_true")
    args = parser.parse_args()
    evidence = ROOT/"docs/testing/evidence/M9_HAND_CONTROL"
    logs = evidence/"logs"
    logs.mkdir(parents=True, exist_ok=True)
    result = {"base_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "branch": subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True).strip(),
              "host": [], "builds": [], "commands": [], "hardware_access": False}

    def run(label, argv, idf=False):
        command = list(map(str, argv))
        if idf:
            command = ["bash", "-c", 'source "$1/export.sh" >/dev/null && shift && exec "$@"',
                       "m9-idf", str(args.idf.resolve())] + command
        start = time.monotonic()
        log = logs/(label+".txt")
        with log.open("w") as stream:
            completed = subprocess.run(command, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT,
                                       env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        record = {"command": command, "cwd": str(ROOT), "exit_code": completed.returncode,
                  "seconds": round(time.monotonic()-start, 3), "log": str(log.relative_to(ROOT)),
                  "log_sha256": digest(log)}
        result["commands"].append(record)
        (evidence/"verification.json").write_text(json.dumps(result, indent=2)+"\n")
        print(f"{label}: exit={completed.returncode}", flush=True)
        if completed.returncode:
            raise SystemExit(f"Failed {label}; see {log}")
        return record

    run("host_compiler", ["gcc", "--version"])
    run("idf_version", ["idf.py", "--version"], idf=True)
    run("target_compiler", ["xtensa-esp32-elf-gcc", "--version"], idf=True)
    # Pin the relevant existing implementations/profiles before tests/builds.
    source_roots = ["firmware/esp32_hand", "firmware/esp32_bridge", "firmware/esp32_components",
                    "firmware/common/protocol", "firmware/common/control",
                    "tools/verify_m9_hand_control.py"] + ["tests/"+s for s in SUITES]
    paths = subprocess.check_output(["git", "ls-files", "-co", "--exclude-standard", "--"]+source_roots,
                                    cwd=ROOT, text=True).splitlines()
    before = {p: digest(ROOT/p) for p in sorted(set(paths)) if (ROOT/p).is_file()}
    result["source_and_profile_sha256"] = before
    for suite in SUITES:
        record = run("host_"+suite, ["make", "-C", "tests/"+suite, "test", "sanitize"])
        result["host"].append({"suite": suite, **record})
    if not args.host_only:
        for board in ("hand", "bridge"):
            app = ROOT/("firmware/esp32_"+board)
            out = app/"build/m9_hand_control"
            out.mkdir(parents=True, exist_ok=True)
            config = out/"sdkconfig"
            fragment = app/"sdkconfig.m9_hand_control"
            expected = config_values(app/"sdkconfig.defaults") | config_values(fragment)
            if not config.exists():
                config.write_text("\n".join(f"# {k} is not set" if v=="n" else f"{k}={v}"
                                            for k, v in expected.items())+"\n")
            else:
                actual = config_values(config)
                assert all(actual.get(k, "n")==v for k,v in expected.items()), "Existing M9 config differs"
            record = run("build_"+board, ["idf.py", "-C", app, "-B", out,
                         "-DSDKCONFIG="+str(config), "-DIDF_TARGET=esp32", "reconfigure", "build"], idf=True)
            actual = config_values(config)
            assert all(actual.get(k, "n")==v for k,v in expected.items()), "Resolved profile differs"
            selected = {k:v for k,v in actual.items() if k.startswith(("CONFIG_RF_", "CONFIG_HAND_", "CONFIG_BRIDGE_"))
                        or k in ("CONFIG_IDF_TARGET", "CONFIG_FREERTOS_HZ", "CONFIG_ESP_CONSOLE_UART_BAUDRATE")}
            artifacts = {}
            for p in sorted(out.glob("*.elf")) + sorted(out.glob("*.bin")) + [out/"bootloader/bootloader.bin", out/"partition_table/partition-table.bin"]:
                artifacts[str(p.relative_to(ROOT))] = {"bytes": p.stat().st_size, "sha256": digest(p)}
            nm = run("symbols_"+board, ["xtensa-esp32-elf-nm", str(next(out.glob("*.elf")))], idf=True)
            symbols = (ROOT/nm["log"]).read_text()
            required = ("hc_step", "hc_capture", "mpu6050_control_read", "hp_grant", "hp_sample", "rl_init", "rl_send") if board=="hand" else (
                        "br_init", "br_rf_receive", "br_take_grant", "bridge_uart_init", "rl_init", "rl_send")
            assert all(" "+symbol+"\n" in symbols for symbol in required), "Required path missing from ELF"
            assert " go_prepare\n" not in symbols and " ap_sta_start\n" not in symbols
            result["builds"].append({"board":board, **record, "sdkconfig_sha256":digest(config),
                                     "profile":selected, "artifacts":artifacts, "required_symbols":list(required)})
    result["sources_unchanged_during_verification"] = all(digest(ROOT/p)==h for p,h in before.items())
    assert result["sources_unchanged_during_verification"]
    preservation = evidence/"preserved_esp32_artifacts.json"
    if preservation.exists():
        old = json.loads(preservation.read_text())["sha256"]
        assert all(digest(ROOT/p)==h for p,h in old.items()), "Prior ESP32 artifact changed"
        result["preserved_esp32_artifact_and_config_count"] = len(old)
    run("diff_check", ["git", "diff", "--check"])
    result["status"] = "HOST TESTED" if args.host_only else "HOST TESTED / BUILT; NOT FLASHED / NOT HARDWARE TESTED"
    (evidence/"verification.json").write_text(json.dumps(result, indent=2)+"\n")
    print(result["status"], flush=True)


if __name__ == "__main__":
    main()
