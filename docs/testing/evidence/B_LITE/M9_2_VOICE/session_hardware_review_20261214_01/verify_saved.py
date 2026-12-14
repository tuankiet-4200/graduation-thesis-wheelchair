#!/usr/bin/env python3
"""Offline saved-evidence review only. No subprocess, serial, socket or board API."""
from pathlib import Path
import datetime
import hashlib
import json
import statistics
import sys

ROOT = Path(__file__).resolve().parents[6]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
from b2_hardware import decode, safe_snapshot  # Pure decoding/validation only.


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pc(path):
    return next(json.loads(line) for line in path.read_text().splitlines()
                if line.startswith('{"state":'))


def signed(value):
    return value if value < 2**31 else value - 2**32


hardware = ROOT / "docs/testing/evidence/B_LITE/hardware/m9_2_voice"
capture = hardware / "voice_session_once/capture_hyf2geq0"
deployment = hardware / "deploy_voice_session_bridge/flash_bridge_ruu12t6_"
manifest_path = ROOT / "docs/testing/evidence/B_LITE/M9_2_VOICE/voice_session_20261214_01/final_manifest.json"
candidate = read(manifest_path)
cm = read(capture / "manifest.json")
dm = read(deployment / "result.json")
events = [json.loads(line) for line in (capture / "snapshots.jsonl").read_text().splitlines()]
samples = [event["snapshot"] for event in events]
layout = candidate["profiles"]["powered"]["snapshot"]
assert len(samples) == cm["samples"] == 533
assert cm["status"] == "FAIL/INTERRUPTED: Unexpected fault; release Hand, keep VM OFF, preserve evidence"
assert dm["status"] == "BRIDGE MAC/FLASH/FULL READBACK PASS"
assert dm["completed_esp"] == ["bridge"] and dm["mode"] == "flash-bridge-only"
assert cm["started_manifest_sha256"] == dm["manifest_sha256"] == sha(manifest_path)
assert dm["retained_peers"]["STM32_profiles"] == candidate["profiles"]
assert dm["retained_peers"]["Hand"] == candidate["esp_builds"]["hand"]

for name, record in cm["files"].items():
    path = capture / name
    assert path.stat().st_size == record["bytes"] and sha(path) == record["sha256"], path
commands = cm["commands"]
assert len(commands) == 1068 and all(e["exit_code"] == 0 for e in commands)
for e in commands:
    assert sha(capture / e["log"]) == e["sha256"]
    assert "mode=HOTPLUG" in e["argv"]
    assert "-d" not in e["argv"] and "-rst" not in e["argv"]
raw_decoded = []
for e in commands:
    argv = e["argv"]
    if "-r32" in argv and int(argv[argv.index("-r32") + 1], 16) == layout["addresses"]["g_b2_snapshot"]:
        words = decode((capture / e["log"]).read_text(), layout["addresses"]["g_b2_snapshot"], layout["words"])
        raw_decoded.append({name: (v if kind == "uint32_t" else signed(v))
                            for (kind, name), v in zip(layout["fields"], words)})
assert raw_decoded == samples
assert all(safe_snapshot(s, "powered", layout["version"]) is None for s in samples)
assert all(s["feedback_valid"] == 1 for s in samples)
stm_bin = next(p for p in candidate["profiles"]["powered"]["artifacts"] if p["path"].endswith(".bin"))
assert (capture / "stm32_readback.bin").stat().st_size == stm_bin["bytes"] == 35556
assert sha(capture / "stm32_readback.bin") == stm_bin["sha256"]

flash_events = read(deployment / "bridge_flash.json")
assert all(e["exit_code"] == 0 and sha(deployment / e["log"]) == e["sha256"] for e in flash_events)
assert "MAC: 38:3e:51:cb:11:dc" in (deployment / "bridge_0.txt").read_text()
flash_args_record = next(p for p in candidate["esp_builds"]["bridge"]["artifacts"] if p["path"].endswith("flasher_args.json"))
flash_args = read(ROOT / flash_args_record["path"])
artifact_by_name = {Path(p["path"]).name.replace("__", "/"): p for p in candidate["esp_builds"]["bridge"]["artifacts"]}
readbacks = []
for offset, name in flash_args["flash_files"].items():
    artifact = artifact_by_name[name]
    path = deployment / f"bridge_{offset}_readback.bin"
    assert path.stat().st_size == artifact["bytes"] and sha(path) == artifact["sha256"], path
    readbacks.append({"path": str(path.relative_to(ROOT)), **artifact})
app = next(p for p in candidate["esp_builds"]["bridge"]["artifacts"] if p["path"].endswith("wheelchair_bridge_m4_1.bin"))
assert app["bytes"] == 806384
assert app["sha256"] == "c8ba16ba2745a44c7de726d1eb5151787fd882c229d00c41712599c8447872ba"

timed_out = pc(hardware / "pc/voice_session_loss_20261214_041745_2ZIWfg.log")
loss = pc(hardware / "pc/voice_session_loss_20261214_041800_juStQD.log")
power = pc(hardware / "pc/voice_session_forward18_20261214_041848_u6L6XE.log")
assert timed_out["state"] == "TIMED_OUT" and timed_out["outputs"] == timed_out["request_trace"] == []
assert [p["type"] for p in loss["request_trace"]] == ["ARM", "START"]
assert loss["state"] == loss["transport_state"] == "REVOKED"
assert loss["outputs"][0]["authority"] == "ACCEPTED"
assert loss["outputs"][-1]["reason"] == "AUTHORITY_REVOKED"
assert power["state"] == power["transport_state"] == "FAULT"
assert power["outputs"][0]["authority"] == "ACCEPTED"
assert power["outputs"][-1]["reason"] == "CENTRAL_FAULT"
for terminal in (loss["outputs"][-1], power["outputs"][-1]):
    assert terminal["state"] == "IDLE" and terminal["active"] == 0 and terminal["token"] == ""

assert {s["starts"] for s in samples[:249]} == {1}
assert [s["starts"] for s in samples if s["starts"] != 1][0] == 2
assert {s["starts"] for s in samples[249:529]} == {2}
assert {s["starts"] for s in samples[529:]} == {3}
assert samples[-1]["generation"] == samples[-1]["icr_starts"] == 3
assert {s["uart_errors"] for s in samples} == {50548}
assert {s["parse_errors"] for s in samples} == {5}
assert {s["overflows"] for s in samples} == {0}
assert {s["comm_hard"] for s in samples} == {0}

loss_end = samples[251]
loss_start = samples[249]["start_ms"]
assert loss_start == 6895899 and loss_end["stop_ms"] == 6896181
assert loss_end["stop_ms"] - loss_start == 282
assert loss_end["comm_beacon_ms"] + 160 - loss_end["stop_ms"] == 103
assert loss_end["comm_rx_ms"] + 200 - loss_end["stop_ms"] == 186
safe_tail = samples[251:529]
assert len(safe_tail) == 278
assert all(s["output_inhibited"] == 1 and s["authorized"] == s["command"] == s["stby"] == s["ccr1"] == s["ccr2"] == s["pi_enabled_mask"] == s["faults"] == s["icr_fault"] == s["first_valid"] == 0 for s in safe_tail)
assert safe_tail[-1]["tick"] - safe_tail[0]["tick"] == 47512

fault = samples[-1]
assert fault["first_tick"] == fault["monitor_trip_ms"] == 6944387
assert fault["start_ms"] == 6943947
assert fault["first_tick"] - fault["start_ms"] == 440
expected_first = {"first_origin": 8, "first_stage": 4, "first_monitor_reason": 1,
                  "first_monitor_state": 3, "first_monitor_status": 0, "first_speed_age": 0,
                  "first_computed_age": 0, "first_pi_right_reason": 0, "first_pi_left_reason": 0}
assert all(fault[k] == v for k, v in expected_first.items())
assert fault["faults"] == 8 and fault["icr_fault"] == 4
assert fault["comm_rx_ms"] == 6944371 and fault["comm_beacon_ms"] == 6944355
assert fault["comm_beacon_ms"] + 160 - fault["first_tick"] == 128
assert fault["comm_rx_ms"] + 200 - fault["first_tick"] == 184
assert all(s["comm_soft"] == 98 for s in samples[251:])
assert fault["output_inhibited"] == 1 and fault["stby"] == fault["ccr1"] == fault["ccr2"] == fault["pi_enabled_mask"] == 0
assert fault["stop_ms"] == loss_end["stop_ms"]  # Stale after hard fault, NOT powered STOP time.
assert fault["raw_a"] == 2**32 - 29 and fault["raw_b"] == 206
assert samples[528]["raw_a"] == 0 and samples[528]["raw_b"] == 56
assert samples[531]["raw_a"] == 2**32 - 2 and samples[531]["raw_b"] == 159
assert fault["refreshes"] - samples[528]["refreshes"] == 9

trace = power["request_trace"]
assert [p["type"] for p in trace] == ["ARM", "START"] + ["KEEP"] * 10
intervals = [(b["send_monotonic_s"] - a["send_monotonic_s"]) * 1000 for a, b in zip(trace[1:], trace[2:])]
assert all(49 <= dt <= 52 for dt in intervals)
last_continuing = [p for p in power["outputs"] if p["authority"] == "CONTINUING"][-1]
assert last_continuing["report"] == 6944355 and last_continuing["elapsed"] == 432

console = hardware / "console/voice_session_x7wa_jfl.log"
console_text = console.read_text(errors="replace")
assert "MODE_RESULT request=1 outcome=10 selected=4 state=0 session=ad8e473b5f4fd3c8" in console_text
assert console_text.count("MODE_RESULT") == 1
assert "ELF file SHA256:  07aae15a7" in console_text
inventory = read(OUT / "originals_before.json")
assert all((ROOT / p).stat().st_size == r["bytes"] and sha(ROOT / p) == r["sha256"] for p, r in inventory.items())

fields = ["tick", "sample_ms", "raw_a", "raw_b", "speed_right_millirpm", "speed_left_millirpm",
          "target_right_millirpm", "target_left_millirpm", "duty_right", "duty_left", "ccr1", "ccr2",
          "integral_right_milli", "integral_left_milli", "pi_enabled_mask", "stby", "controls", "refreshes"]
result = {
    "status": "OFFLINE EVIDENCE VERIFIED; source-loss scoped Hardware PASS; physical both-wheel Voice observation; FORWARD18/STOP INCOMPLETE: Motor Monitor fault",
    "reviewed_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "capture": str(capture.relative_to(ROOT)), "capture_original_status": cm["status"],
    "samples": len(samples), "CLI_records": len(commands), "all_CLI_exit0": True,
    "all_533_raw_snapshots_decoded_equal_JSONL": True, "all_sampled_output_gates_valid": True,
    "readbacks": readbacks, "STM32_readback": stm_bin,
    "loss": {"PC_session": loss["outputs"][0]["session"], "confirmation_timeout_no_requests": True,
             "start_ms": loss_start, "stop_ms": loss_end["stop_ms"], "duration_ms": 282,
             "STOP_before_beacon_expiry_ms": 103, "STOP_before_RX_expiry_ms": 186,
             "safe_tail_samples": 278, "safe_tail_tick_duration_ms": 47512,
             "classification": "Bridge source-loss restrictive STOP consistent; not STM32 beacon160/RX200 expiry; exact Bridge expiry tick not separately logged",
             "terminal": loss["outputs"][-1]},
    "powered": {"PC_session": power["outputs"][0]["session"], "start_ms": fault["start_ms"],
                "first_fault_output_off_ms": fault["first_tick"], "authority_motion_window_ms": 440,
                "stale_stop_ms_not_powered_stop": fault["stop_ms"], "FIRST_FAULT": {k:v for k,v in fault.items() if k.startswith("first_")},
                "faults": 8, "icr_fault": 4, "cause": "B2_MONITOR / B2_AT_MONITOR / MM_STARTUP_FAILURE / MM_OK",
                "fault_wheel_mask": "Not present in 88-word snapshot; cannot uniquely recover confirmed/pending wheels",
                "UART_beacon_age_at_fault_ms": 32, "UART_RX_age_at_fault_ms": 16,
                "remaining_beacon160_ms": 128, "remaining_RX200_ms": 184,
                "comm_soft_before_after": [98,98], "refreshes_added": 9, "PC_KEEP_count_before_terminal": 10,
                "KEEP_intervals_ms": intervals, "KEEP_interval_min_mean_max_ms": [min(intervals),statistics.mean(intervals),max(intervals)],
                "last_continuing": last_continuing, "terminal": power["outputs"][-1],
                "rows": [{"sample_index": i, "host_utc": events[i]["host_utc"], **{k:samples[i][k] for k in fields}} for i in range(528,533)],
                "encoder_signed_raw_delta_through_last_active_sample_A_B": [-2,103],
                "encoder_signed_raw_delta_through_postfault_sample_A_B": [-29,150],
                "encoder_scope": "Postfault sample includes coast; exact counts/RPM/PWM at first-fault tick not saved",
                "operator_observation": "Both wheels physically rotated; A RIGHT slightly slower than B LEFT. User report, not video-derived RPM.",
                "postfault_tail": "Only one inhibited snapshot; capture stopped on actual fault, not operator Ctrl+C; no long-tail no-restart claim"},
    "originals_preserved": {"files": len(inventory), "bytes": sum(r["bytes"] for r in inventory.values()), "all_unchanged": True},
    "actions": {"offline_read_only_analysis": True, "production_changes": False, "builds": 0,
                "hardware_access": False, "reset": False, "flash": False, "commit": False, "push": False},
}
(OUT / "verification.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps({"status": "PASS offline evidence validation", "samples": len(samples), "CLI": len(commands),
                  "original_files_unchanged": len(inventory), "KEEP_interval_min_mean_max_ms": result["powered"]["KEEP_interval_min_mean_max_ms"]}))
