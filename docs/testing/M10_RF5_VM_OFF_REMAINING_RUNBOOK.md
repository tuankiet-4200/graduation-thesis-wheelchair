**Superseded18December: use [one-terminal independent-phase runbook](M10_RF5_SIMPLE_VM_OFF_RUNBOOK.md). Do not execute this historical combined/diagnostic workflow or retry sessions01–07.**

# RF5 VM-OFF — remaining Triple Click / held-source / F-01, session07

18December2026 · **PREPARED / FOCUSED SOFTWARE AND ASSEMBLED MOCK VERIFIED;
OPERATOR-ONLY HARDWARE EXECUTION.** VM physically disconnected throughout. Same
verified RF5 Hand/Bridge, STM32 F-01 obstacle0 and Voice indoor V3. No build, flash,
identity readback, reset, powered operation, commit or push.

[Session06 closeout](M10_RF5_SESSION06_CLOSEOUT.md) retains its raw ABORT and scoped
PASS for connectivity, microphone/Forward pending/pause and negative single/double/
hold. **Do not repeat Forward recognition or single/double/long-hold in C2.** The
new session pins their separate acceptance evidence; it does not copy execution
markers or pretend to have performed them again. Fresh ACK/telemetry/STOP and a
new coordinated pause are required admission, not repeat acceptance campaigns.

**Order:** one fresh RX qualification → P0 → C0 → B → A → C1 → C2 remaining →
A fault → C3 → C4 → C5. Zero ordinary STARTs; exactly one separately authorized
logical F-01 START. Read all commands before starting. Prepare A/B/C and a separate
read-only status terminal D. No rider; fixture secured; VM physically disconnected.

Session: `docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261218_07/`.

## 0. Required fresh serial admission, not a new investigation

Earlier RX PASS remains historical evidence, but its existing180s freshness is
expired. Keep the IMU fixed on the table in a pose actually reported as calibrated
Neutral/OK/need_neutral0; do not reset/recalibrate firmware. Dead-man released.
All old serial/debug/capture processes closed. Trace Bridge USB0:2, Hand USB0:4,
ST-Link37FF71064E57343643E71443. No ttyUSB assumptions or power-cycle.

C, return Home if currently on SoftAP:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
nmcli --wait 20 connection up id 'FPT Telecom'
```

B, one30s RX-only window:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/serial_rx_20261218_07/terminal_d1_rx.sh
```

Enter `RX ONLY VM OFF`. Once both serial settings print, immediately in C:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
nmcli --wait 20 connection up id wheelchair-b-lite
```

This stimulates readable Bridge Wi-Fi logs only, no UDP/mode/movement. Keep Hand
stationary/released, no clicks. Require PASS/TX0/both ports closed; otherwise stop
and return evidence, no further opening. Return Home with the first C command,
then P0/C0/B promptly within the unchanged180s readiness limit.

## 1. P0 — C

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261218_07/terminal_p0_offline_plan.sh
```

Require P0 OFFLINE PASS; source/identity/retained-case pins checked without hardware.

## 2. C0 — C

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261218_07/terminal_c0_retained_preflight.sh
```

Enter `VM OFF`, `DEPLOYED RF5`, `FPT Telecom` at prompts after checking the same
verified boards. Seven actual readback files are reused automatically. Require
`PREFLIGHT PASS. No device command sent.` No new flash readback.

## 3. B — B, keep open through both phases

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261218_07/terminal_b_console.sh
```

Require current Hand calibrated Neutral and `READY / VOICE ACK CONFIRMED` after
actual `MODE_RESULT ... outcome=10 selected=4 state=0`. No reset, repeat mode or
console reopening. Display filtering retains full raw serial/parsing/heartbeats.
Use D to inspect/copy; **never Ctrl+C B to copy**:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261218_07/terminal_status.sh
```

Status reads mode/Hand/PC and derived ACK/settling cue records only; no file/port
mutation. Hand Neutral is a sensor state, not acknowledgement that HAND was selected.

## 4. A — A, zero-START current admission

Have C1/C2 commands ready; do not spend the live budget reading instructions.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261218_07/terminal_a_idle.sh
```

Wait≥5s then C1. Existing300s capture and≥260s reserve mean C2 must start within40s
of A. A may be quiet; raw cli files are expected receipts. No Ctrl+C on normal flow.

## 5. C1 — C, fresh connectivity STOP

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261218_07/terminal_c1_connect_stop.sh
```

Require profile disable(2), actual Power save off, UDP STOP PASS/central STOPPED,
`C1 step: complete` and return to prompt. Symbolic `disable` is correctly accepted;
unknown/default/ignore/enable/runtime on still fails. No automatic setting changes.

## 6. C2 remaining — C, no new Forward/pending/negative-button trials

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261218_07/terminal_c2_pc_idle.sh
```

Wait microphone READY, **say nothing**, type `/pause`. Require PAUSED and confirmed
actual STOP. This establishes safe coordination; it is not another pending test.
No `/confirm` anywhere in this phase. Same140s budget and first-abnormality policy.

For every Triple Click keep IMU fixed on table; use the other hand and gentle
button force, no PCB/IMU knock. Three presses60–250ms, release gaps80–350ms, total
≤1500ms, final release≥20ms. A practical target is each press100–150ms and each
between-click release150–200ms. It is ONE series, not repeated attempts.

| Step | Physical action and exact input |
|---|---|
|1|After PAUSED/STOP cue, ONE stationary Triple Click to HAND. Look for the actual ACK chain below. Only at `READY GATE /gate triple_hand` enter `/gate triple_hand`. |
|2|Released/Neutral, enter `/gate setup_held`; B selects VOICE and requires actual central ACK. |
|3|Hold button at Neutral, then tilt gently and hold a valid direction. Only this declared step needs IMU movement. Require cal1/OK/need_neutral0 in the held pose, output off/settled≥7s. Enter `/gate held_ready`; keep held through actual HAND ACK. No release/new press. |
|4|Continue held/tilted≥7s with no START; enter `/gate held_checked`. Then release, return IMU to stationary table/verified Neutral, wait stable≥7s. |
|5|ONE stationary Triple Click to VOICE. Wait full ACK chain and `READY GATE /gate triple_voice`, then enter `/gate triple_voice`. |
|6|Type `/resume`, wait LISTENING, then `/gate resumed`; no old/new pending or movement may appear. At DONE cue type `/quit`. |

**ACK chain, not a timer from the click:** Hand REQUEST gesture=g/attempt=a/query0;
Hand RESULT same g/a/outcome1/known1/actual1 for HAND (actual4 for VOICE); Bridge
RESULT same g/a/outcome1/actual target/submitted1; central MODE_RESULT outcome10/
selected1 or4/state0. They may arrive in either order. All must correlate.

C displays WAIT until the actual chain matches, then waits **≥7s after central
ACK and≥7s post-ACK output-off telemetry in that mode** before READY GATE. Four
seconds after clicking or seeing Neutral is not this condition. Enter no gate
while WAIT is displayed. If the planned series produces no REQUEST, or INVALID/
FAST_MOTION/UNKNOWN/refusal appears, abort and preserve; do not click again or
wait for a missing request to appear. Firmware assembly200ms/reply500ms unchanged.

Expected `IDLE PHASE COMPLETE`; A idle exits normally. Keep B open. No repeated
single/double/hold/pending gate records are created in session07.

## 7. A fault — Terminal A, only after A idle exits

Only after A idle has exited:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261218_07/terminal_a_fault.sh
```

New fixed300s segment. First counters must equal the final idle counters: a START
in the segment gap aborts. All raw files/markers are separate. This solves capture
budget logistics without lengthening runtime deadlines or resetting boards.

## 8. C3 — Terminal C, sole logical START and F-01 verification

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261218_07/terminal_c3_f01.sh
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
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261218_07/terminal_c4_finish.sh
```

Type `VM OFF` to attest VM remained disconnected. B closes its owned serial ports;
C4 waits≤6s for both A endings and B's closure record. Expected closure records,
no ABORT. Do not invent a disconnection timestamp: VM was never connected.

## 10. C5 — Terminal C, Home and offline inventory

After A/B have exited:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261218_07/terminal_c5_home_review.sh
```

Expected Home connection activated; hashes and raw capture endings inventoried.
Additional read-only review, including after ABORT:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261218_07/offline_review.sh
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
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_vmoff_20261218_07/abort.sh
```

A/B observe durable ABORT and close; interrupt any still-running A/B. PC cleanup
is bounded6s then killed if stuck, preserving raw exit; controller's unchanged
communication guards remain. Do not clear faults, reset, rearm, reconnect VM,
remove markers or retry. After all processes close, C5 can return Home and review
without clearing ABORT. Never use normal C4 completion to disguise an abort.
