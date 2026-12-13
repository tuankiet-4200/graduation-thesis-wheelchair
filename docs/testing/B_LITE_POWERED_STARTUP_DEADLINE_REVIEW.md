# Direction-STOP: initial CLI timeout, distinct from audio and firmware timeouts

**Latest evidence supersedes the unknown-CLI-error finding below:** two subsequent
reads, `direction-stop_backward_7h_kgzn6/capture_6pddrzx9` and
`direction-stop_backward_vrnjcrn1/capture_6wb558ag`, exit1 at5.022/5.016s with
`ST-LINK error (DEV_USB_COMM_ERR)`. Python has30s available and did not time out.
The old5s outer kill may have hidden the CLI's own error; its exact earlier cause
cannot be reconstructed. This establishes the current USB communication error
class, not a unique cable/host/probe cause or a Hand/Bridge firmware defect.
Current adapter surfaces the actual error, without another timeout increase or
identity bypass. User requests terminal-only FirstForward continuation; use
[first-backward/left/right](B_LITE_POWERED_DIRECTION_STOP_RUNBOOK.md). Audio classes/
sound gate/direction-stop mode are retired; past source/logs remain preserved.
Focused current verification95/95 PASS:88 orchestration and7 CLI/deadline/identity
cases. The same four original orchestration/terminal classes remain; no added
helper/class layer. Full SHA256 mismatch and native USB exit1 still stop before
any VM/press cue. [Current saved sources/results](evidence/B_LITE/POWERED_DIRECTION_STOP/simple_20261213_01/).

13 December2026, `develop`, software-only correction. Six saved failed captures
under `hardware/powered_bench/bridge_uart_recovery_retest/` were verified offline:
`direction-stop_backward_35rxd3g5`, `y1469ixs`, `c6gunbu6`, `xytznpc2`, `d666g9bd`,
`sk_cdbye`. Full prefixes apply to all six. Preserve original files/results.

## Exact observed failure and limits

All six have **0 snapshots,0 operator cues, no readback identity**. Their single
command is the same read-only HOTPLUG STM32 CLI `-u 0x08000000 34156 ...`, killed by
Python `subprocess.TimeoutExpired` at5.0076–5.0085s. Logs contain only the CLI2.23.0
banner, without a completed connection/readback. Operator did not receive ENABLE
VM or have the opportunity to start BACKWARD. These are NOT EXERCISED motion cases.

PRE-BRIEF is a plain print before `hw.main()` creates its timer. `Speech` uses
nonblocking Popen without `-w`; its first normal cue requires a snapshot. In these
six attempts it is called only for the final abort. There is no remaining-time
subtraction from audio and no evidence of blocking PRE-BRIEF speech.

The shared `b2_hardware.run()` had the same fixed5s subprocess timeout before and
after the direction helper change. The four successful FORWARD captures use the
same CLI/readback operation and complete it in0.2606–0.2719s. Thus **a new audio-
induced deadline regression is not established**. The actual host CLI now exceeds
its5s limit; why it stalls at the visible banner (host/probe/USB/backend/target)
cannot be uniquely determined from these logs. Do not label it a firmware fault,
an expired motion deadline or a confirmed repaired physical connection.

## Minimal tooling correction

- `tools/b2_hardware.py`: explicit capture-only `--startup-vm-off-confirmed`
  permits one bounded30s full identity read while VM physically OFF. New powered
  `direction-stop` supplies it only after its existing VM-OFF attestation. No
  programming/reset or automatic retry is added; full readback SHA256 is mandatory.
- Snapshot request/read CLI calls remain5s. Existing modes retain their5s identity
  default. Each command now records its actual `timeout_s` and stage; timeout text
  identifies `identity_read` versus `snapshot`. A CLI timeout remains a fail/stop.
- Separate setup and capture clocks: capture duration/host event elapsed starts
  after identity and initial request read. Slow setup must not consume the entire
  operator capture. This is a separately reproduced accounting defect, **not** the
  cause of the six initial5s subprocess exceptions. No clock is paused for audio.
  A snapshot arriving after the capture budget is saved but cannot deliver a late
  operator/VM cue; an expired host budget has its own distinct error.
- `tools/b_lite_powered_bench.py`: retain asynchronous audio and all orchestration
  gates; explain the initial read-only30s wait before WAIT/VM cues. No VM/press cue
  can precede successful identity and live READY/source/output proof.

Only a VM-OFF startup host budget changes. Snapshot waits, all firmware STOP/source
timeouts,440ms Monitor,4s request, duty cap, hard faults and no-auto-resume remain
unchanged. Firmware sources/candidates are retained; no build/flash/Codex device
access. A permanently stuck CLI can still fail at30s; no hardware success claimed.

## Focused verification

`tests/test_b2_hardware_deadlines.py`:5 PASS,23.031s. Real executable Python host
fixtures, not instant subprocess mocks, reproduce the old5s identity timeout;
perform a6s identity with the VM-OFF startup option; then collect two snapshots
while a separate audio stand-in really runs6s. A3s capture remains available
after6s setup. A separate6s snapshot operation still times out at5s. The startup
attestation cannot be used to extend flash/programming.

Late snapshot delivery also cannot issue an operator cue after the host budget.
Fixtures never execute the real programmer or sound daemon; fabricated bytes
remain under TemporaryDirectory and are not hardware evidence. Audio process
duration, concurrency and elapsed values are asserted; actual speaker sound is
not claimed.87 existing powered-helper tests and the focused hardware decoder/
output-gate check also PASS. No firmware or unrelated regression campaign.

[Verified saved evidence and tooling provenance](evidence/B_LITE/POWERED_DIRECTION_STOP/deadline_20261213_01/).
Original first-fault/motion evidence and previous tool versions remain preserved.

## One next operator action

Use the BACKWARD command in [the existing direction/STOP runbook](B_LITE_POWERED_DIRECTION_STOP_RUNBOOK.md)
once, starting VM OFF, Hand released/Neutral, wheels secured off ground and cutoff
reachable. Audio check already succeeded; no repeat Hand/boot/flash/baseline.
Allow the one startup identity check up to30s. Enable VM only on its later cue.
If startup still times out: keep VM OFF, preserve the new exact stage/budget log
and stop; do not repeat six attempts or reset boards. CLI delay remains unresolved
until that operation actually completes. Hardware BACKWARD/STOP/full B2 and
MOTOR-STARTUP-01 remain OPEN. No commit/push.
