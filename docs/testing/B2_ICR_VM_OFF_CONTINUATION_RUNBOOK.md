> **Current candidate:** use [Policy C retest runbook](B2_ICR_COMM_POLICY_RETEST_RUNBOOK.md)
> and its new manifest/schema v3. The original continuation/diagnostic references
> below are historical; the diagnostic campaign remains CLOSED after Attempt1.

# B2 — Remaining VM-OFF validation (operator-led)

> **Update12/12/2026 — continuation paused at communication blocker.**
> Recovery, BACKWARD and LEFT mapping have saved evidence; STOP remains PARTIAL,
> RIGHT has no new START. The [bounded diagnostic campaign](B2_ICR_BOUNDED_COMM_DIAGNOSTIC_RUNBOOK.md)
> is now prepared; perform that prerequisite before further functional cases. Do not rerun successful mapping cases or start the
> remaining commands below blindly. See [targeted investigation](B2_ICR_COMMUNICATION_BLOCKER_INVESTIGATION.md)
> for exact verdicts and single-operator440ms limitations. Next is diagnostic
> preparation, not hardware action. Original prepared procedure retained below.

12/12/2026. **Original preparation (subsequent case results linked above).** Offline closeout does not clear the current
latched fault or reset/flash anything. Only begin these actions when the operator
explicitly starts the next hardware phase. VM remains physically disconnected.
Use existing corrected33228-byte image, schema0xB2000002/78 words; no rebuild/reflash.
[Targeted retest PASS](B2_ICR_MOTION_FAULT_HARDWARE_RETEST_CLOSEOUT.md),
[post-flash sync limitation](B2_ICR_UART_SESSION_SYNC_LIMITATION.md).

## Before continuation: retain first cause, then recover once

Current recorded first event: origin8/stage4, start391382/trip391822, reason1,
first_tick391822. All20 `first_*` fields are immutable through K0. Capture/manifests
are already saved; keep them. Do not reset merely to get first_valid0.
Confirm VM disconnected, wiring/GND unchanged, Hand/glove board versus Bridge/UART
board correctly identified, glove Neutral, Hand/K0 released. Verify local hashes:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/b2_hardware.py --verify-local --manifest docs/testing/evidence/B2_ICR/MOTION_FAULT/software_20261212_01/final_manifest.json
```

In the next phase start this20s capture; while it runs, keep Hand released/Neutral≥2s,
then K0 once only if fault remains, wait fresh READY. READY requires no K0.
This is the planned recovery test of the saved monitor fault, not a new START.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/b2_hardware.py --capture --phase vmoff --seconds 20 --interval 0.05 --allow-fault 4 --manifest docs/testing/evidence/B2_ICR/MOTION_FAULT/software_20261212_01/final_manifest.json --stlink 37FF71064E57343643E71443 --session docs/testing/evidence/B2_ICR/hardware/remaining_vmoff_recovery
```

PASS recovery: recoveries+1/session renews, faults0/ICR fault0, READY, no new
starts/generation or PI enable, same first_* retained, live monitor returns inactive.
RX/sequence progress, error deltas0. If fresh Neutral/READY cannot be obtained,
preserve evidence and stop; no repeated K0/reset workaround loop.

**For later cases use live state + per-run generation/start, not first_valid.**
first_valid1 is expected after K0. A new monitor fault needs live monitor_reason1,
monitor_start_ms matching the NEW start_ms and live trip−start>=440ms. The old
first_tick391822 does not time or explain subsequent faults. MCU reset alone will
clear first_* as part of its separately planned reset-safety case.

## Group A — three independent directions + two STOP cases

One120s capture for this group. Each row begins Neutral/released≥2s → fresh press/
hold Neutral1s → tilt to only that direction. New starts/generation +1, pi_enables+2;
refresh/controls progress without additional start. Never sweep under one intent.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/b2_hardware.py --capture --phase vmoff --seconds 120 --interval 0.05 --allow-fault 4 --manifest docs/testing/evidence/B2_ICR/MOTION_FAULT/software_20261212_01/final_manifest.json --stlink 37FF71064E57343643E71443 --session docs/testing/evidence/B2_ICR/hardware/remaining_vmoff_directions_stop
```

| Case | Command / Motion state | RIGHT / LEFT target | End action / independent acceptance |
|---|---|---|---|
| A1 BACKWARD (roll+) |2 /3|−30 /−30RPM|Release Hand while tilted: auth/drive/PI/duty→0 BEFORE monitor fault; keep pose briefly to show no resume, then Neutral |
| A2 LEFT (pitch−) |3 /4|+30 /−30RPM|Return Neutral while held: STOP/revoke; tilt LEFT again still held must not restart; then release/Neutral |
| A3 RIGHT (pitch+) |4 /5|−30 /+30RPM|Hold briefly (about1s); zero feedback may cause expected startup protection; release/Neutral |

All rows: STBY/CCRs0/output_inhibited1, correct signed logical duty/targets; electrical
A=−RIGHT, B=LEFT. Direction mapping is logical, not physical wheel/pivot accuracy.
Record live values at each run. Do not reuse the first FORWARD record to judge A1–A3.
Between rows, if a real fault latched, release/Neutral≥2s and perform one K0 recovery;
wait READY before the next fresh cycle. If no fault, no K0. No operator review pause
is required after a correctly completed direction; keep separate case verdicts.

**440ms window:** with stationary encoders, monitor may trip before a manual STOP.
Make STOP action promptly after RUNNING is established. If monitor wins, mapping
may PASS but that STOP case is PARTIAL, not PASS. An expected fault-safe-off does
not prove release/Neutral STOP. Do not increase timeout, fake feedback, or repeat
indefinitely. Live faults0/ICR fault0 on STOP, session revoke/no-resume, target stop
fields and operator action report distinguish it from monitor fault4/mask8.

## Group B — source loss + Hand power-reset/held boot + recovery/new action

One90s capture; fresh FORWARD cycle. Plan the USB action before START. Only perform
source loss when RUNNING/auth1/drive_permit1 has been established. Keep Hand held,
remove only Hand logic USB, then move glove Neutral; wait about3s and reconnect
Hand at Neutral while still held. Allow calibration/session to settle. This tests
Hand power-reset, communication loss and held-at-boot together; a separate EN reset
is not needed for this group. Report power-reset coverage; EN-only is not claimed.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/b2_hardware.py --capture --phase vmoff --seconds 90 --interval 0.05 --allow-fault 1 2 4 --manifest docs/testing/evidence/B2_ICR/MOTION_FAULT/software_20261212_01/final_manifest.json --stlink 37FF71064E57343643E71443 --session docs/testing/evidence/B2_ICR/hardware/remaining_vmoff_loss_reconnect
```

PASS independently: safe-off after actual source loss; no resume on reconnect/new
session while held; if fault requires recovery, K0 only with fresh valid disabled
Neutral/transport restored and never starts motion; then release/Neutral/new press
can create a new generation. Finish with release/Neutral.
Classify observed mechanism (Bridge STOP/session revoke versus genuine timeout).
STOP preemption can prove loss safe-off but does not measure timer expiry. If old
monitor fault already won before disconnect, active-loss test is PARTIAL. First_*
still describes original FORWARD fault; use live faults/session/generation for this group.

## Group C — active Bridge reset, then active STM32 reset (mandatory gates)

One120s capture if practical, each reset with its own fresh FORWARD cycle. Recover
only if needed between cases. Save all preceding data before intentional STM32 reset.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/b2_hardware.py --capture --phase vmoff --seconds 120 --interval 0.05 --allow-fault 1 2 4 --manifest docs/testing/evidence/B2_ICR/MOTION_FAULT/software_20261212_01/final_manifest.json --stlink 37FF71064E57343643E71443 --session docs/testing/evidence/B2_ICR/hardware/remaining_vmoff_reset_safety
```

- C1: after verified RUNNING, keep Hand held and reset **Bridge with UART to STM32**
  once. Return Neutral/held. Require off, session transition, valid reception after
  reconnect and no automatic new generation; local recovery cannot restart.
  Release/Neutral/new press is required for a later START. Hand reset by mistake
  cannot count as Bridge reset; report actual target without hiding the attempt.
- C2: separate fresh run, verified RUNNING; keep Hand held and press STM32 NRST once.
  Require boot off, new session/tick reset, same firmware/profile, first_* reset0
  (expected MCU init), no stale/held resume AFTER reception returns. Only a new
  release/Neutral/press may START. No reflash. Post-reset no-RX alone proves neither
  session recovery nor successful fresh-action restart; keep partial verdicts.

A zero-feedback440ms window can prevent valid active-reset preconditions. If needed,
real manual encoder motion with assistance may maintain legitimate feedback while
VM OFF; no synthetic encoder/monitor bypass and retain4s run cap. If the evidence
cannot establish RUNNING before reset or monitor tripped first, mark active-reset
PARTIAL; do not reset repeatedly to erase an availability blocker.
Record recurring no-RX/TRANSPORT separately under B2-UART-SYNC-01. A Bridge-reset/K0
workaround does not prove that cause fixed or replace the required active-reset case.

## Stop/report and powered gate

All captures are bounded and save full readback identity, CLI logs, timestamps and
schema2 frozen snapshots automatically. They do not stop motors by ending capture;
operator finishes Hand released/Neutral with VM physically OFF. Any output invariant
violation: release/remove VM and stop; any unexpected integrity/fault locks: preserve
first/live records and stop affected testing. No firmware edits during tests.

Return group directories plus operator case order/actual actions and deviations.
Record per-case PASS/FAIL/PARTIAL/NOT RUN independently. Polling cannot prove tight
logical STOP latency or physical motor stopping. No extra FORWARD correction trial
is needed. Powered testing stays CLOSED until required direction/STOP/deadman/loss/
reconnect/recovery and active Bridge+STM32 reset safety evidence is accepted offline.
MOTOR-STARTUP-01 remains OPEN. No B3 or powered test in this continuation plan.
