**Superseded for execution:** session06 ended ABORT at unrecognized Triple Click;
its independently completed cases are retained. Use [remaining-only session07](M10_RF5_VM_OFF_REMAINING_RUNBOOK.md),
not the full-prefix commands below. See [session06 evidence closeout](M10_RF5_SESSION06_CLOSEOUT.md).
The old procedure below is retained as historical context; do not rerun its markers.

# RF5 VM-OFF — resume from verified deployed boards, fresh session06

17December2026 · **OPERATOR-ONLY EXECUTION APPROVED; PREPARED/FULL MOCK PASS;
NOT EXECUTED.** VM physically disconnected throughout. No flash, rebuild,
identity readback, reset, powered test, firmware/Voice/VAD change or automatic retry.
Keep Hand/Bridge/STM32 powered exactly as now; no power-cycle to obtain boot logs.
The new session reads current telemetry/actual ACK, not cached startup acceptance.

**Before the official sequence:** RX05 PASS remains evidence, but its existing
180s freshness has expired. Read all instructions now, then perform the single
fresh RX window below; no deployment/reset/readback or new serial investigation.
After PASS, C0/B must still start within the existing180s limit.

Terminal C, on Home (skip if already Home):

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
nmcli --wait 20 connection up id 'FPT Telecom'
```

Terminal B, same powered boards/VM disconnected, dead-man released/Neutral:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/serial_rx_20261217_06/terminal_d1_rx.sh
```

Enter `RX ONLY VM OFF`. After both port settings print, immediately in C:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
nmcli --wait 20 connection up id wheelchair-b-lite
```

This only stimulates Bridge Wi-Fi logs, no UDP/mode/movement. Wait30s for PASS,
closed ports/TX0/exit0; if non-PASS stop and return evidence, do not open again.
Return Home using the first command, then P0 below. No D2/old diagnostic rerun
is part of this shortest sequence.

**Inspect/copy from a separate Terminal D, never by Ctrl+C in B:**

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261217_06/terminal_status.sh
```

It is read-only and safe before/during/after B. UI changes and preserved evidence
are documented in [the usability closeout](M10_RF5_CONSOLE_USABILITY_CLOSEOUT.md).

Session05's numeric-vs-symbolic powersave validation defect is corrected in this
session only; its ABORT stays unchanged. See [the focused closeout](M10_RF5_NM_POWERSAVE_CLOSEOUT.md).
No NetworkManager setting is automatically changed. B/firmware/V3 are unchanged.

**Required order: P0 → C0 → B → A → C1 → C2 → A fault → C3 → C4 → C5.**
Read the entire procedure and prepare all three terminals before starting A.
Secure fixture/no rider, do not touch motor shafts/encoders during F-01. Exactly
zero STARTs in the ordinary phase, exactly one explicitly authorized logical START
in the separate F-01 phase. No physical direction trial is being repeated.

Retained identity: Hand14c539cd… /Bridgea66b6413… /STM32d839cf56… (obstacle0),
all actual full readback PASS. Voice indoor V3 unchanged. The candidate manifest's
original BUILT/NOT DEPLOYED label is immutable build-time metadata; separate actual
records establish the deployed identities. Old sessions01/02/03/04/05 remain ABORT/FAIL.
[Session01 review](M10_RF5_VM_OFF_ABORT_REVIEW.md) and [session02 sequencing review](M10_RF5_VM_OFF_SEQUENCE_REVIEW.md) preserve their distinct causes.


Missing declared prerequisites now print **NOT STARTED**, exit3, and append
`sequence_rejections.jsonl`; this invocation performs no hardware action, consumes
no execution marker and creates no ABORT. Complete the named missing step, then
invoke the intended step while existing live budgets still permit it. This is
not permission to restart a phase: any consumed marker, existing ABORT, bad STOP
receipt, pin mismatch, stale/faulted telemetry, runtime abnormality or insufficient
budget remains fatal. Never delete markers or ABORT, or reuse sessions01/02/03/04/05.

Session06:
`docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261217_06/`

## 1. P0 — Terminal C, offline plan; return Home if still on SoftAP

All A/B/C processes from sessions01/02/03/04/05 and RX diagnostic must already have exited. Trace Bridge USB0:2,
Hand USB0:4, ST-Link37FF71064E57343643E71443; keep the same verified boards. C0
checks serial ports free; A uses the same pinned ST-Link. No ttyUSB assumption,
manual reset, new boot/calibration loop or repeated flash readback.

Run P0 first. It is repeatable and accesses no hardware/network; its pin-bound receipt is required before C0:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261217_06/terminal_p0_offline_plan.sh
```

Require `P0 OFFLINE PASS`. If still on wheelchair-b-lite, return to the previously
recorded Home profile before C0, without resetting boards:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
nmcli --wait 20 connection up id 'FPT Telecom'
```

Require connection activated. This is operator-only; Codex did not run nmcli.

## 2. C0 — Terminal C, fresh preflight using7 existing identity files

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261217_06/terminal_c0_retained_preflight.sh
```

Enter `VM OFF`, `DEPLOYED RF5`, then `FPT Telecom` (or the exact Home profile if
actually different) at their prompts. Only attest same verified boards/no intervening
reprogramming after physically checking. Wrapper rehashes original Hand3, already
verified fresh-ROM Bridge3 and STM32-resume1 files; it never reads flash. No copying
old execution/PASS markers into the new session. Require
`PREFLIGHT PASS. No device command sent.` Do not run another C0/deployment wrapper.

## 3. B — Terminal B, persistent Bridge/Hand console

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261217_06/terminal_b_console.sh
```

Keep B open across both phases. B now suppresses repetitive sensor/unchanged
CONTROL_INPUT only on display; raw capture and parsing remain complete. Important
events print immediately; a concise summary appears every5s. Do not Ctrl+C to copy.
Wait for **READY / VOICE ACK CONFIRMED** before starting A. DTR/RTS are false before opening; no reset command.
It records actual pyserial/kernel settings and labels raw RX by role. At the
unchanged5s boundary, it first requires current Hand cal=1/Neutral/OK and no
corrupted startup bytes, then sends one `mode voice`. Expect actual `MODE_RESULT … outcome=10 selected=4
state=0 …` within5s, not merely an echo. Hand must reach valid calibrated Neutral.
All raw USB bytes/monotonic receive records are saved. C sends later declared mode
requests through B's exclusive atomic request files; do not type separate mode
commands into another serial program. Fixed console budget1200s, no extension.

## 4. A — Terminal A, ordinary phase capture, START ceiling0

After B's initial actual VOICE ACK, with all C commands and gate instructions
already read and ready to paste. **Start C1 after5s; start C2 immediately after C1
PASS, within40s of A starting.** C2 requires260s remaining of the unchanged300s
capture. Do not spend this window inspecting raw receipt files.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261217_06/terminal_a_idle.sh
```

A may be quiet: increasing `cli_*.txt` files are expected raw receipts, not errors.
It must remain running; do not Ctrl+C or run `abort.sh` as a normal next step.
A uses HOTPLUG snapshot/companion reads and only diagnostic request-RAM writes,
with the **new linked addresses/schema**, no identity read/halt/reset. Fixed300s
capture budget; pair delivery≤1s, tick/schema/profile/feedback/CCR/authority/service-
gap/integrity/START guards remain. Any START in this phase aborts. Wait≥5s current
output-off/stationary telemetry before C1. VM remains physically disconnected.

## 5. C1 — Terminal C, connectivity STOP; MUST precede C2

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261217_06/terminal_c1_connect_stop.sh
```

**Do not launch C2 merely because Wi-Fi connected.** Wait for `UDP STOP PASS`,
then `C1 step: complete` and return to the shell prompt. Only then paste C2.
Expected: current5s admission; connected `wheelchair-b-lite`; retained profile
powersave disable(2), accepting numeric or symbolic output, and actual `Power save: off`; UDP STOP confirms central STOPPED/IDLE.
Expected C1 output on this machine now includes:

```text
Profile powersave: disable
PROFILE POWERSAVE PASS: disable (2); actual runtime power-save-off check still required.
C1 step: actual_powersave
Power save: off
UDP STOP PASS. Start the single persistent PC phase.
C1 step: complete
```

Unknown/default/ignore/enable profile values or runtime on still abort. The
profile check must not be mistaken for completed C1. No setting is changed to
hide a failure. Existing UDP deadline0.15s is retained.
No passive pcap recorder is needed in this minimal session. C1 prints named steps
and saves `network/c1_console.log` +timestamped `c1_steps.jsonl`. On failure,
`c1_failure.json` retains the exact failing stage/shell exit/line; first-cause ABORT
uses `C1/network`, not a fabricated operator abort. Earlier ABORT stays first cause.
No power-save setting or runtime deadline is silently changed. Failure stops;
do not continue to C2 or rerun C1.

## 6. C2 — Terminal C, microphone/button/mode; only after C1 PASS

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261217_06/terminal_c2_pc_idle.sh
```

Requires≥260s remaining A budget:140s PC bound +120s closure reserve. It uses the
unchanged V3 microphone/runtime and M10.1 first-abnormality policy. Type the following
**interactively**, only at the corresponding cue. `/gate …` is consumed by the
operator supervisor; `/pause`, `/resume`, `/quit` pass unchanged to V3. Any `/confirm`
is forbidden here. Do not prequeue commands. Wait≥7s output-off/settled after each
physical action/mode change before its gate; a premature gate fails closed.

| Order | Physical action / speech | Input / required evidence |
|---|---|---|
|1|Wait READY; say **Forward** once|At Forward pending, immediately type `/pause`, never confirm. Expect canceled pending, confirmed STOP and PAUSED. Keep quiet |
|2|One short Neutral click, then quiet released gap>350ms and settled7s|`/gate single`; no Hand mode request, no central MODE change, no START |
|3|Two short Neutral clicks, then quiet gap>350ms and settled7s|`/gate double`; same rejection |
|4|Ordinary Neutral press/hold≥1s, release; do not tilt; settled7s|`/gate hold`; central STOP counter advances, no mode request/START. This is logical release behavior, not a new physical stop-latency measurement |
|5|Three60–250ms presses with80–350ms gaps, Neutral throughout; third release HIGH≥20ms|Wait actual Hand/Bridge matching gesture+attempt CONFIRMED HAND and central MODE_RESULT; settled7s; `/gate triple_hand` |
|6|Remain released/Neutral|`/gate setup_held`; B explicitly selects VOICE once, actual ACK required |
|7|While VOICE, hold Neutral then tilt Hand; no release/new press|After settled7s, `/gate held_ready`; B requests HAND once. Keep held through actual ACK/new epoch |
|8|Keep held/tilted, observe zero START for≥7s|`/gate held_checked`; then release and return Neutral. No fresh movement press |
|9|New deliberate Triple Click from released Neutral|Actual CONFIRMED VOICE + central ACK, settled7s; `/gate triple_voice` |
|10|Keep quiet|Type `/resume`; wait LISTENING; then `/gate resumed`. No old pending/audio, ARM or START may return |
|11|No more speech/movement|At DONE cue type `/quit`. Supervisor saves7s settled tail and idle completion |

The held-source case uses an explicit console-mode transaction through B, not a
race against subsecond Triple Click acknowledgement. No stale packet is injected
on hardware; native replay/source/session tests supply that branch evidence. Live
scope is coordinated pending cancellation, held-source revocation and no restart.
Automatic idle PC mode synchronization remains unavailable; pause/resume is mandatory.

Expected: `IDLE PHASE COMPLETE`. A idle exits intentionally and preserves its ending
record. **Keep B open.** Do not switch Home or connect VM. No direction test has run.

## 7. A fault — Terminal A, only after A idle exits

Only after A idle has exited:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261217_06/terminal_a_fault.sh
```

New fixed300s segment. First counters must equal the final idle counters: a START
in the segment gap aborts. All raw files/markers are separate. This solves capture
budget logistics without lengthening runtime deadlines or resetting boards.

## 8. C3 — Terminal C, sole logical START and F-01 verification

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261217_06/terminal_c3_f01.sh
```

This is the separately declared F-01 phase, **not a powered direction rehearsal**.
The microphone process is already closed. Keep VM physically disconnected; zero
encoder feedback is intentional. Do not use the200ms timer-STOP test option here:
that would stop before the intended440ms Monitor stimulus. No runtime timer changes.

1. At prompt type `ONE MONITOR START VM OFF`. Wait text Forward
   `PENDING_CONFIRMATION`, then type **`/confirm 1` exactly once**. Expect central
   ACCEPTED/ACTIVE, +1 START/generation, signed Forward targets+18000/+18000mRPM,
   then the specific first Monitor startup fault (origin8/stage4/reason1,
   trip-start440–460ms). Source feedback must remain valid until that fault; UART/
   parser/overflow/hard counters may not increase. Missing ACTIVE sample or any
   UNCERTAIN/LIMIT/other fault is incomplete/ABORT, never an automatic retry.
2. Expected actual text exit is **2**, transport FAULT. It is retained as
   `EXPECTED_MONITOR_FAULT_STIMULUS`, not rewritten to exit0/normal runtime success.
   Require output-off/current stationary fault tail.
3. When prompted, make one Triple Click in FAULT. Actual Hand request and UNKNOWN/
   refused result must be logged, with no central MODE change or clear. Type
   `FAULT CLICK DONE`. A mere unrecognized gesture or silence does not pass.
4. Hold Hand tilted without release; type `HELD`. B requests recovery HAND once.
   Require actual HAND ACK while FAULT/first cause remain latched. Press/release
   K0/PE4 once while Hand remains held; recovery must be rejected. Type `K0 BLOCKED`.
5. Release Hand, return Neutral, wait fresh released/accepted proof; type `RELEASED`.
   Only then press/release K0 once; type `RECOVERED`. Require exactly one recovery,
   fault cleared, output-off, first cause retained, no new START.
6. Triple Click once now to **QUERY the same unknown gesture**, higher attempt;
   this must return STATUS HAND, not toggle. Type `QUERY HAND`. The corrected Hand
   permits released proof while UNKNOWN but still blocks movement until this
   reconciliation. Do not repeat the query if ACK is lost.
7. B selects VOICE once after settling. At prompt type `ARM ONLY`: one explicitly
   requested fresh central AUTHORIZED round trip followed by STOP, no START.
   Existing transport is used; nonce/trace/STOP response are saved. Require7s final
   settled off tail and still exactly one total START. No new speech confirmation.

Expected: `F-01 PHASE COMPLETE`; A fault exits intentionally. Counter/first-cause,
mode/gesture IDs, raw PC/console/STM32 data still require offline correlation.
Do not infer synchronized clocks, physical movement, obstacle protection or full
fault/reliability acceptance from this proposed logical session.

## 9. C4 — Terminal C, normal ending; VM never connected

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261217_06/terminal_c4_finish.sh
```

Type `VM OFF` to attest VM remained disconnected. B closes its owned serial ports;
C4 waits≤6s for both A endings and B's closure record. Expected closure records,
no ABORT. Do not invent a disconnection timestamp: VM was never connected.

## 10. C5 — Terminal C, Home and offline inventory

After A/B have exited:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261217_06/terminal_c5_home_review.sh
```

Expected Home connection activated; hashes and raw capture endings inventoried.
Additional read-only review, including after ABORT:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261217_06/offline_review.sh
```

This inventory is not an automatic acceptance. Review actual START/targets, Monitor
first cause, restricted/valid K0, matching mode/gesture/query records, fresh ARM and
settled outputs; retain all raw failures/interruptions. No second campaign merely
to obtain a clean historical verdict.

## Abort — ONLY on abnormality, never a normal sequence step

Keep/disconnect VM physically first if its isolation is in doubt. Press Ctrl+C in
C to invoke existing PC fail-closed STOP/cleanup. If C is available:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261217_06/abort.sh
```

A/B observe durable ABORT and close; interrupt any still-running A/B. PC cleanup
is bounded6s then killed if stuck, preserving raw exit; controller's unchanged
communication guards remain. Do not clear faults, reset, rearm, reconnect VM,
remove markers or retry. After all processes close, C5 can return Home and review
without clearing ABORT. Never use normal C4 completion to disguise an abort.
