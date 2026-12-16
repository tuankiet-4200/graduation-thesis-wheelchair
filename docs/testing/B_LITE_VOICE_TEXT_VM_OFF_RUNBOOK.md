# Separate text-only Voice VM-OFF START/STOP — approved, not executed

Operator explicitly approved ONE session and retained the software-tested indoor
VAD candidate without further optimization. Approval is recorded in the session's
`operator_authorization.json`; `approved_preparation_review.json` verifies source,
directories, paths/environment, markers and unchanged dry-run script hashes offline.
No hardware execution by Codex. All prior checkpoints/evidence remain unchanged.

Session: `evidence/B_LITE/hardware/m9_2_voice/text_vmoff_20261216_01/`.
Use this NEW directory; do not resume prior ABORT sessions. This single session
is operator-approved; no powered operation is approved.
PC baseline3cf6a8de plus the exact uncommitted indoor fix is hash-pinned, including
the WAV fixture; no clean-worktree claim or obsolete V2-only source gate is used.
RF4 identities reused only after the operator confirms no reprogramming.

VM physically disconnected throughout; Hand released/Neutral, no rider. No reset,
flash/readback/build, mic acquisition, VAD calibration or spoken STOP is required.
All scripts set cwd/environment; C0 can run on Home or the existing SoftAP. Save
all commands before a switch. C1 keeps the existing AP connection or makes one
AP visit from Home; C4 returns Home after closing A/B. Capture budget remains300s.

Run each block separately. Any failure/ABORT ends the session; preserve evidence,
close PC/A/B and return Home. No retry/clear/reset/re-arm. No automatic /confirm.

## Terminal C — C0 offline identity/source/physical readiness

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/text_vmoff_20261216_01/terminal_c0.sh
```

Enter PREPARED only after physical conditions match. Source status/hash checks allow
only the reviewed uncommitted PC patch; all firmware receipts/artifacts still match.
Parent pc exists empty; kind directories, ACKs/capture/once markers must be fresh.

## Terminal B — one console open and fresh actual VOICE ACK

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/text_vmoff_20261216_01/terminal_b.sh
```

Wait FRESH ACTUAL VOICE ACK PASS, then1s heartbeat update. Keep B open. Pre-ACK
startup fragments retained separately; post-ACK reset/panic or mode loss aborts.

## Terminal A — existing snapshot-only capture

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/text_vmoff_20261216_01/terminal_a.sh
```

No halt/reset/flash readback, only existing HOTPLUG diagnostic request RAM writes.
Keep A/B running; allow at least5s current output-off/settled samples.

## Terminal C — C1 current admission and restrictive UDP STOP

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/text_vmoff_20261216_01/terminal_c1.sh
```

Requires actual STOPPED/VOICE/IDLE/active0/token empty/exit0. Enter PASS only for
that result. Existing5s admission/live telemetry/console/once guards unchanged.
Powersave disabled/profile and actual off checked; no unnecessary AP reconnect.

## Terminal C — C2 exactly one text Forward, explicit confirmation, timer STOP

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/text_vmoff_20261216_01/terminal_c2_forward.sh
```

No microphone step/Whisper model required. Script uses the existing CLI
`--text Forward --vmoff-check stop`, same UDPv2/device profile and.15s timeout.
It rechecks current5s admission, requires C1 PASS and creates pc/forward exclusively.
Require parsed FORWARD and manually type the exact `/confirm ID` within10s.
Expired/wrong pending means cancel/end, not another attempt. No automatic START.

Require actual STM32 ACCEPTED followed by STOPPED/IDLE/active0/token empty/exit0;
only then enter PASS. Existing200ms timer starts at START send, not measured
STOP latency. Do not wait for human/ASR STOP in this active VM-OFF step. Monitor440ms,
PI/PWM cap, UART120/160/200/queue20, heartbeat/source guards and Voice4s remain.
If Monitor/fault/communication uncertainty occurs: preserve first cause, no clear.

## Terminal C — C3 further5s settled output-off tail

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/text_vmoff_20261216_01/terminal_c3_tail.sh
```

After Fresh settled output-off tail, Ctrl+C A, then Ctrl+C B. Do not mark completed
with this script if any prior step failed. Keep VM disconnected even after success.

## Terminal C — C4 Home, only after A/B closed (also for abort cleanup)

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/text_vmoff_20261216_01/terminal_c4_home.sh
```

## Terminal C — offline file inventory/review

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/text_vmoff_20261216_01/offline_review.sh
```

Raw interruption statuses/ABORT remain immutable. Inventory is not an automatic
PASS. Correlate actual console ACK, PC request trace,88+45 STM32 raw pairs, exactly
one START with intended targets, actual ACCEPTED and STOPPED, start_ms/stop_ms,
genuine proof/counter timing, final inhibited/settled output-off tail. If STOP
coincides with proof expiry, do not claim an independent active STOP cause without
enough evidence. Sampling can miss the short active interval; missing correlation
stays incomplete. No acceptance from operator PASS prompts alone.

Full C0/B/A/C1–C4/review script sequence was dry-run with mocked hardware/clients
in temporary directories; missing-parent repair, duplicate-kind guards and closed
telemetry rejection passed. No real microphone/controller/network operation in
that dry-run. The production existing text CLI/timer transport path is also covered
by the203 PC regression suite on localhost simulation.

Possible scope: **text→transport→central logical START/STOP, VM-OFF only**.
This is not microphone recognition/short spoken STOP/physical motor/full safety
acceptance. Powered rehearsal still requires separate approval.
