**Historical diagnostic04 procedure:** D2 actually PASS; preserve its files and
consumed markers. Its180s freshness is now expired. Do not run its D1/D2 again.
Use only the fresh single RX05 window in [the current session05 runbook](M10_RF5_VM_OFF_RESUME_RUNBOOK.md).
The procedure below documents the retained earlier qualification.

# RF5 — bounded receive-only console qualification before session04

17December2026 · **PREPARED / OFFLINE MOCK VERIFIED / OPERATOR ONLY.** Motor VM
physically disconnected throughout. Same verified Hand RF5, Bridge RF5 and STM32
F-01; no firmware/V3 changes, build, flash/readback, reset, commit or push.

## Evidence verdict

Session03 remains ABORT, actor B, original empty reason, ending planned=false.
The operator reports Ctrl+C; the empty string is consistent with the old
`str(KeyboardInterrupt)` logging. It is not evidence of a firmware crash. B was
interrupted about3s after starting, before the5s initial mode send; no tx.jsonl,
MODE_RESULT, A capture or PC client exists.

| Raw port | Bytes | Unique byte values | Newlines |
|---|---:|---|---:|
|Hand USB0:4|13518|00,0c,70,7c,80,8c,f0,fc|0|
|Bridge USB0:2|14642|same8 values|0|

Both raw streams reconstruct exactly from role-labelled RX JSONL. The unlabelled
old combined terminal output obscured that **both** ports were affected. The
[30-file inventory](evidence/M10_RF5/serial_rx_20261217_04/session03_inventory.json)
and [offline review](evidence/M10_RF5/serial_rx_20261217_04/actual_review.json) preserve
the session and original source/runbook preimages without changing any ABORT.

Both reviewed compiled sdkconfigs specify console UART0/115200. The PC console
used115200 with pyserial defaults8N1/no flow, DTR/RTS false before opening and
exclusive access. C0 identified the correct by-path roles/free ports; B also
checks ownership before opening. There is no saved actual kernel framing/USB
driver/line-state receipt, so a wrong effective physical baud, driver/device
state or cold-boot/USB behavior is **not localized**. No firmware defect, crossed
port or unique serial-noise cause is established.

Installed pyserial POSIX `open()` force-applies termios, updates the requested
DTR/RTS state and discards its input buffer. Thus a quiet already-running Bridge
may supply no boot text on reopening. Never equate silence with readable output.
No arbitrary baud scan, different baud or custom transport is introduced.

## Diagnostic scope and gates

Separate namespace: `evidence/B_LITE/hardware/m10_rf5/serial_rx_20261217_04/`.
At most **two individually requested30s RX windows**, with35s outer deadline per
window. No automatic second opening. The second command is allowed only if the
first completed as INCOMPLETE with ports closed. PASS, panic/fault, transport/open
failure, Ctrl+C or a consumed second attempt blocks further opening. No third
attempt, board reset or retry of an official console phase.

Both roles use115200/8N1/no flow, exclusive open, DTR/RTS requested false. Record
`get_settings`, kernel termios input/output speed, CS8/parity/stop/flow/raw flags,
by-path/resolved device, USB-UART vendor/product/driver metadata and fuser result.
These establish software/kernel configuration, not a measured physical bit clock.
There is no serial payload write, mode/movement command, UDP, ST-Link or firmware
operation. Opening USB-UART may have driver/electrical control-line effects; the
helper sends no intentional reset and does not claim to measure such effects.

PASS requires at least3 fresh calibrated/Neutral/OK Hand CONTROL_INPUT lines over
≥1s within the final5s, a readable structured Bridge log from this same opening,
no bad ASCII/control bytes in either final5s RX window, no fatal log signature and
both ports closed. All earlier raw noise remains evidence even if later text
stabilizes. Bridge silence is INCOMPLETE. Candidate PASS is console readiness,
not firmware communication, fault-recovery or movement acceptance.

## D0 — close old processes and prepare two terminals

Keep VM disconnected, dead-man released, Hand stationary Neutral. No power-cycle.
Trace Bridge USB0:2, Hand USB0:4; do not choose ttyUSB numbers. All old A/B/debugger/
monitor processes must be closed. Read the session04 runbook **before D1**; a PASS
receipt is valid for180s on the same host boot before C0/B, with fresh live Hand
and actual central VOICE ACK still required by official B.

If currently on wheelchair-b-lite, return Home now in Terminal C:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
nmcli --wait 20 connection up id 'FPT Telecom'
```

Optional repeatable offline plan, Terminal B:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/serial_rx_20261217_04/terminal_d0_plan.sh
```

## D1 — one receive-only window, Terminal B

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/serial_rx_20261217_04/terminal_d1_rx.sh
```

Enter `RX ONLY VM OFF` after checking the physical statements. Wait until settings
for **both Hand and Bridge** are printed, then immediately run in Terminal C:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
nmcli --wait 20 connection up id wheelchair-b-lite
```

This operator Wi-Fi association stimulates ordinary Bridge Wi-Fi log output while
serial capture is open. It sends no UDP/mode/movement command. Do not run C1 or
any other serial program during the diagnostic. Keep Hand released/Neutral and
let the30s window finish; no speech/button activity or Ctrl+C to shorten it.

The diagnostic prints role-labelled first-byte hex, not a flood of corrupted
characters. Require final **PASS**, `both ports closed; TX=0`, actual exit0 and
`ready.json`. Inspect `attempt_1/result.json` for both roles ready. Do not infer
PASS solely from settings, a readable Hand or successful Wi-Fi connection.

## D2 — only if D1 finished INCOMPLETE, one manual reopen

If D1 passed, **skip D2**. If D1 is FAIL/INTERRUPTED or STOP.json exists, stop and
return evidence; D2 is forbidden. Only after INCOMPLETE and closed ports, return
Home in C using the same Home command above, then in B:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/serial_rx_20261217_04/terminal_d2_reopen.sh
```

Enter `RX ONLY VM OFF`. After both settings print, run the same SoftAP connection
command in C again. Wait for the second30s result. Its PASS requires both streams
in this opening; it cannot combine good Hand from D1 with good Bridge from D2.
The original D1 INCOMPLETE remains unchanged. If D2 does not PASS, stop: no more
opens, official session, baud changes, resets or reflash. Review these bounded
results before deciding a next action.

## PASS handoff — current deployed firmware, fresh official session04

After diagnostic closes with PASS, return Home in C, then follow the full
[numbered session04 runbook](M10_RF5_VM_OFF_RESUME_RUNBOOK.md):
**P0 → C0 → B → A → C1 → C2 → A fault → C3 → C4 → C5.** C0/B require the pinned
fresh diagnostic receipt. No reopening is permitted inside the official session.

Official B logs kernel/configuration again, labels RX by role, requires current
Hand calibrated Neutral and uncorrupted pre-send data within its unchanged5s
warm-up, then sends one mode VOICE request and requires actual ACK within the
original5s deadline. Quiet Bridge before that request is allowed only after the
separate readable-log diagnostic PASS; the actual ACK proves fresh official RX.
No stale diagnostic MODE_RESULT is used as central admission.

Evidence remains under diagnostic `attempt_1/` and `attempt_2/`: per-role BIN,
timestamped RX JSONL, USB/driver/settings, assessment, actual exit and closure in
result.json. Seven focused offline tests PASS, plus full mocked official flow,
corrupt-official-console rejection before TX and missing-readiness C0 exit3.
No hardware PASS has been produced by Codex.
