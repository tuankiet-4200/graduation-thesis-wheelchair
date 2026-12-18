**Checkpoint transition:** Held-source04 is CLOSED/PASS; do not run A again.
Old F-01 session04 was never executed and is retained unchanged. Its wrappers are
historical after the reviewed tooling update; fresh F-01 preparation follows this
repository checkpoint. No firmware redeployment is needed. The final operator
commands will replace this temporary note before execution.

# M10 independent VM-OFF — session04, one terminal

**Use ONLY session04 commands below.** Held-source03 remains ABORT after successful
admission and actual held/FORWARD input; no HAND transition occurred. Old evidence
and unused F-01 session03 stay unchanged. [Review](M10_AUTOMATIC_PHYSICAL_GATE_REVIEW.md).

VM must remain physically disconnected throughout. Same Hand diagnostic5b6f6d88 /
f463b1d8…475ee56, BridgeRF5a66b6413…488c, STM32F-01d839cf56…627a/OBSTACLE0 and VoiceV3.
Seven existing full readbacks are verified as files; no device readback/flash/reset.
Hand USB by-path0:4, Bridge0:2; actual USB/free-port checks are automatic. Close old
serial/SWD/PC processes. Start released and calibrated Neutral on the table.

One launcher owns A/B/capture. Do not start other terminal scripts. Shared single-
open57600→115200 console setup and unchanged5s/5s/30s admission policy apply.
MODE ACK and calibration READY are NOT permission to press: keep released/Neutral
until the explicit action cue. No Triple Click or microphone is requested.

Physical HELD/RELEASED are now automatic: **DO NOT TYPE THOSE WORDS.** Perform the
physical action, then wait for VERIFIED. Only press ENTER at an explicit mode/K0
confirmation prompt. Do not pre-enter/paste confirmations. Each action/manual gate
retains35s; full phase240s/capture300s limits remain. Routine terminal status is
quiet during prompts, while raw serial capture, parsing and health guards continue.
Mode/fault/abort messages remain immediate. Do not Ctrl+C merely to finish/copy.

## A — Held-source, zero START

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/held_source_vmoff_20261218_04/check.sh
```

Require `OFFLINE PIN/IDENTITY PASS; no hardware accessed`. Then operator only:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/held_source_vmoff_20261218_04/run.sh
```

| Cue | Action / expected result |
|---|---|
| Initial questions | Type `VM OFF`, then `DEPLOYED RF5` (same boards and authorization for initial VOICE selection; no START) |
| MODE ACK / ADMISSION IN PROGRESS | Keep deadman released and Hand Neutral throughout7s proof |
| **ADMISSION PASS — NOW PRESS AND HOLD DEADMAN, TILT FORWARD** | Press once in Neutral, keep holding, tilt Forward. **Type nothing**. Within35s the launcher must print VERIFIED: HELD + VALID DIRECTION |
| **Press ENTER to AUTHORIZE MODE HAND** | Keep holding/tilted. Press ENTER once; this explicitly permits the sole HAND request |
| Actual HAND ACK / settled window | Continue holding until HELD GATE PASS; no START/output is allowed |
| RELEASE DEADMAN AND RETURN NEUTRAL | Release, return Neutral. **Type nothing**. Wait VERIFIED and fresh current-session released proof plus7s output-off tail |
| Final closing gate | Type exactly `VM OFF`; launcher closes A/B automatically |

A does not switch Wi-Fi or start UDP/Voice/mic/Whisper inference. Existing V3 file
hashes remain shared-helper provenance only. It checks held-source restriction,
not post-transition successful fresh motion or arbitrary packet-replay injection.

## B — F-01, exactly one manually confirmed logical START

Separate session; do not chain automatically after an A ABORT. If A reveals an
unexpected fault/START, preserve/review before B. Do not clear/reset an existing
fault to force admission.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/f01_recovery_vmoff_20261218_04/check.sh
```

After offline PASS, operator only:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/f01_recovery_vmoff_20261218_04/run.sh
```

| Cue | Action / required proof |
|---|---|
| Initial questions | `VM OFF`, `DEPLOYED RF5`, exact Home NetworkManager profile (e.g. FPT Telecom if that is its actual name) |
| VOICE admission / C1 | Keep Hand released/Neutral. Require actual VOICE ACK,7s off proof, disabled profile powersave, runtime Power save: off and UDP STOP PASS |
| Sole logical START authorization | Type `ONE MONITOR START VM OFF` |
| PENDING_CONFIRMATION | Manually type `/confirm 1` ONCE. No other movement command |
| EXPECTED MONITOR FAULT / off gate | Require exactly1 central START/ACTIVE, Forward18000/18000, Monitor startup440–460ms/origin8/stage4/reason1. Raw PC exit2 is retained as EXPECTED_MONITOR_FAULT_STIMULUS. No200ms timer STOP for this stimulus |
| RECOVERY ADMISSION PASS / hold action | Press/hold deadman and tilt Forward. **No HELD text**; wait VERIFIED |
| ENTER to AUTHORIZE MODE HAND | Keep holding; ENTER once. Actual HAND ACK selected1/state3; fault remains latched, no output,7s proof |
| K0 BLOCKED confirmation | Keep holding. Physically press/release STM32 K0 ONCE, then ENTER to confirm. Require unchanged recovery count/fault through observation |
| Release action | Release deadman, return Neutral. **No RELEASED text and no K0 yet**. Wait actual current-session fresh released proof |
| Fresh release proof PASS / RECOVERED confirmation | Only now, keep released/Neutral, physically press/release K0 ONCE, then ENTER to confirm. Require exactly1 recovery, first cause retained, no restart and7s off tail |
| ENTER to AUTHORIZE MODE VOICE | ENTER once. Require new actual VOICE ACK/settled gate |
| ARM ONLY | Type `ARM ONLY`; require AUTHORIZED→STOPPED, no second START |
| Final closing gate | Type `VM OFF`; A/B close and Home reconnection runs automatically |

K0 is the existing recovery button/PE4, NOT RESET/NRST. K0 action is operator-
attested and correlated with counters, not an independently timestamped electrical
edge. No automatic K0/recovery or Triple Click/UNKNOWN/QUERY is performed.

Fresh released proof keeps existing session/VALID-only/zero-command requirements:
source and accepted RX/Hand receipt ages≤40ms, accepted beacon≤120ms, uint32-wrap
handling. accepted_live alone never passes. STM32 independently rechecks at actual
K0 press. Keep released/Neutral so genuine current reports continue.

## Abort / evidence

Unexpected START/output/fault, missing/wrong ACK, stale/corrupt telemetry, invalid
proof, wrong Monitor cause, early recovery, gate expiry or ABORT: keep VM disconnected,
release Hand, Ctrl+C ONCE. No retry, extra K0, re-arm, reset or additional movement.
Owned PC cleanup retains priority STOP; raw exit/fault/ABORT statuses stay intact.
Home cleanup runs only after owned processes stop; its failure is preserved too.

If an external abort latch is needed, use only the active session:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/held_source_vmoff_20261218_04/abort.sh
```

For B:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/f01_recovery_vmoff_20261218_04/abort.sh
```

Evidence remains in each session: pins/provenance, console raw/RX/TX/full display
log, paired CLI/snapshots, automatic physical receipts, explicit operator_inputs,
PC/fault status, launcher_exit/offline_review and ABORT if any. Procedure completion
is not an automatic hardware verdict; review evidence before scoped acceptance.
No powered operation, firmware change, new readback, commit or push.
