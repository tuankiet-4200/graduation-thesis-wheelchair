# M10 F-01 — one operator terminal, VM physically disconnected

**Held-source04 is CLOSED/PASS. Do not repeat A, Triple Click or powered directions.**
This is the FIRST hardware F-01 run; session suffix06 is a fresh preparation version,
not five hardware attempts. Old unused F-01 folders/markers remain unchanged.

Repository checkpoint: tooling3fa9673c, Held-source/retention8e47d1ef, EOF guard7e228321; final operator
preparation is documented separately. Firmware remains Hand diagnostic5b6f6d88 /
f463b1d8c84b375e578729571a6225a25d3fa5d60c28329279b68e413475ee56;
BridgeRF5a66b6413…488c; STM32F-01d839cf56…627a, STM32_OBSTACLE=0; VoiceV3 unchanged.
No build, flash, reset, fresh readback, microphone or obstacle activation.

Keep motor VM PHYSICALLY DISCONNECTED for the entire run. Close old serial/SWD/PC
processes; leave USB/controller power and retained firmware unchanged. Hand starts
released, calibrated Neutral on the table. By-path Hand0:4 / Bridge0:2 and retained
ST-Link37FF71064E57343643E71443 are checked by the existing helpers. Never use ttyUSB
number alone to identify boards. The launcher rechecks exact source/artifact pins
and all seven existing full-readback files; no new device readback occurs.

## One command

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/f01_recovery_vmoff_20261218_06/run.sh
```

Expected first cue: VERIFIED — source/artifact pins PASS, with the evidence path.
The launcher owns console, telemetry, network admission, PC text transport and
cleanup. Do not open additional A/B/C consoles. Inventories/complete PC receipts
stay in files; final stdout is a concise summary. Routine display stays quiet
while an operator prompt is active; mode/fault/abort events remain immediate and
raw capture/health guards continue. No manual timer calculation is needed.

## Follow only the current cue

| Cue | Operator action | Required result before progression |
|---|---|---|
| Initial attestations | Type `VM OFF`, then `DEPLOYED RF5` (same boards and authorization for initial VOICE selection). Enter exact Home NetworkManager profile, e.g. `FPT Telecom` only if that is its actual name | No hardware command before prerequisites. Full initial identity/USB preflight |
| MODE ACK / ADMISSION IN PROGRESS = WAIT | Keep deadman RELEASED and Hand NEUTRAL | Actual VOICE ACK, fresh clean calibration and full7s output-off admission |
| Connectivity phase = WAIT | Keep released/Neutral; type nothing | AP connection, profile powersave disabled, runtime Power save: off, confirmed connectivity STOP |
| ENTER to AUTHORIZE ONE MONITOR START = ACTION REQUIRED | Press ENTER once | This authorizes the sole planned logical Forward stimulus; it does not auto-confirm the PC command |
| PENDING_CONFIRMATION = ACTION REQUIRED | Type `/confirm 1` once. Do not type Forward or any other movement | Actual ARM/START/KEEP; exactly1 central START/ACTIVE, expected Forward18000/18000 |
| PC RESULT: FAULT / telemetry check = WAIT | Keep released/Neutral; do not press K0 | Expected Monitor startup440–460ms, origin8/stage4/reason1, output inhibited. Raw PC actual exit2 retained as EXPECTED_MONITOR_FAULT_STIMULUS, not normal motion success. No200ms timer STOP for this fault stimulus |
| RECOVERY ADMISSION PASS / physical action | Press/hold deadman in Neutral, tilt Forward. **DO NOT TYPE HELD** | VERIFIED: fresh actual held/valid direction |
| ENTER to AUTHORIZE MODE HAND | Keep holding/tilted; ENTER once | Actual HAND ACK selected1/state3, fault stays latched/no output,7s proof |
| K0 BLOCKED confirmation | Keep holding. Physically press/release STM32 K0 ONCE, then ENTER to confirm | Fault remains; recovery counter unchanged through observation |
| Release physical action | Release deadman, return Neutral. **DO NOT TYPE RELEASED; do not press K0 yet** | VERIFIED physical released/Neutral plus current-session fresh accepted release proof |
| Fresh release proof PASS / RECOVERED confirmation | Only now, keep released/Neutral, physically press/release K0 ONCE, then ENTER | Exactly1 recovery; first cause retained; no restart and7s off tail |
| ENTER to AUTHORIZE MODE VOICE | ENTER once | Fresh actual VOICE ACK/new epoch and settled gate |
| ARM ONLY | Type `ARM ONLY` | Fresh AUTHORIZED→STOPPED, request trace ARM→STOP, no additional START |
| Final VM attestation | Type exactly `VM OFF` | Settled ending, normal owned-process closure and Home reconnection |

K0 is the existing recovery button/PE4, NOT RESET/NRST. K0 action is manual and
operator-attested, correlated with recovery counters; no independent electrical
edge timestamp is claimed. Mode changes each require explicit fresh input. Do not
pretype/paste answers: a queued completed line is rejected before a new command.
Each physical/manual action retains35s, full phase240s/capture300s bounds; act only
when prompted, without doing timing calculations. No automatic retry/re-arm/K0.

Fresh released proof retains40ms sample/RX/Hand-receipt and120ms beacon bounds,
uint32 wrap, VALID-only/zero-command/nonzero current-session checks. accepted_live
alone never passes. Keep released/Neutral so genuine current reports continue;
STM32 rechecks its unchanged conditions at the actual K0 press.

## Abort and evidence

Any unexpected START/output/fault, wrong/missing ACK, stale/corrupt telemetry,
wrong Monitor cause, unexpected recovery, timeout, nonzero unexpected exit or
ABORT: keep VM disconnected, release Hand, Ctrl+C ONCE. Do not press K0 again,
re-arm, reset, restart scripts or request another movement. Owned PC cleanup keeps
priority STOP; raw exits and first ABORT remain. Home cleanup runs after owned
processes stop; preserve any cleanup failure too.

If a separate emergency latch is needed:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/f01_recovery_vmoff_20261218_06/abort.sh
```

Normal completion needs NO Ctrl+C. Keep VM disconnected afterwards and return the
session path for offline review before any further powered/system tests. Expected
Monitor FAULT/PC exit2 is not itself an ABORT, but any other abnormality stops the
campaign. A cleanup failure does not erase independently supported functional
records; it must remain a separate raw failure, not an excuse for automatic repeat.

Full evidence: same session directory, including pins/provenance, console raw/RX/TX,
CLI/snapshots, automatic physical receipts, explicit operator_inputs, PC/fault
console+exit/authorization, ending/launcher_exit/offline_review and ABORT if present.
This scope does not establish UART-hard-fault recovery, CPU-hang/IWDG safety,
physical obstacle protection, powered motion or ground accuracy.
