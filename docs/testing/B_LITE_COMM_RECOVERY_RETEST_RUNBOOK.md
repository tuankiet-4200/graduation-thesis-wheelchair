# B-Lite communication recovery — operator retest

**Latest execution decision —12 December2026:** use the conditional
[powered bench runbook](B_LITE_POWERED_BENCH_RUNBOOK.md); stop the manual encoder
arrangement. Final new Hand mounting/calibration/mapping must first pass VM-OFF.
No powered motion is admitted until physical power/fixture/cutoff and powered-
profile VM-OFF baseline gates pass. Earlier instructions below retain history.

**Active continuation —12 December2026:** four-direction logical mapping is
Hardware PASS4/4. Both STOP attempts were Monitor-preempted; do not repeat the old
solo0.3s sequence below. [Independent review](B_LITE_STOP_HARDWARE_LIMITATION_REVIEW.md)
and [current guarded STOP/safety runbook](B_LITE_STOP_SAFETY_CONTINUATION_RUNBOOK.md)
supersede all timing/next-action instructions below. Next action is to arrange
feasible actual encoder feedback/assistance with VM disconnected; no capture/reset
now. Helper preparation is at least5s with verified fresh intent before direction.
No firmware change/rebuild/flash; preserve all existing mapping/evidence/gates.

<details>
<summary>Historical preparation and earlier operator steps — retained, not current execution instructions</summary>


**Current next gate:** [one Hand recalibration at the actual intended Neutral](B_LITE_HAND_POSE_RESOLUTION.md),
then verify actual Hand Neutral/release qualification. Raw console identified a
~135° reference-relative roll mismatch, not a communication gate. Firmware unchanged;
no new flash/cold boot/Bridge reset. Resume the existing102s hand-functional sequence
below only after the new reference/Neutral check passes. Historical diagnostic
instructions below are retained as context, not repeat-loop authorization.

**Previous gate: READY admission; the bounded Hand-console diagnostic below was approved.** The
single cold boot below was completed: source sequence/RX now progresses with no
new communication errors, but IDLE0/fault0 persists. K0 is not required in IDLE.
Premature press cannot explain the initial IDLE. Follow
[focused findings/cue meanings](B_LITE_READY_ADMISSION_REVIEW.md); existing Hand
calibration/classifier/raw+debounced-button diagnostics are missing. Do not repeat
cold boot, flash or hand-functional capture to guess this condition. Historical
instructions below are retained; further hardware work needs the narrowed decision.

Operator subsequently approved one bounded existing
[Hand-console diagnostic](B_LITE_HAND_CONSOLE_DIAGNOSTIC.md). Use its20s command
and conditional Neutral-only button cues, not another hand-functional/reset run.
No firmware/candidate changes. Observe its explicit USB-open limitation.

**Latest operator-authorized action: exactly one controlled cold boot after the
initial READY failure. Do not repeat the flash steps below.** The saved129-snapshot
capture/readback was verified offline;735B/s matches Bridge HELLO+LINK_FAULT traffic
under a retained hard flag, but frame types/FIRST_FAULT were not captured directly.

1. Keep VM physically disconnected, Hand/K0 released, glove Neutral; close serial
   consoles. Prepare the command below before powering down.
2. Remove all logic supplies to all3boards, including USB/ST-LINK if supplying
   STM32; ensure no other logic supply keeps a board powered. Leave UART/GND wiring
   unchanged. Wait10s with all boards off.
3. Power STM32 first; wait1s. Power Bridge, then Hand immediately (within~1s),
   avoiding a long powered-radio/absent-peer interval. This establishes STM32 UART
   idle/STATUS before Bridge startup; it does not guarantee glitch-free startup.
4. Hold glove still at Neutral, Hand/K0 released for8s from Hand power-up for
   calibration. Then immediately run:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_policy_retest.py --case hand-functional \
  --manifest docs/testing/evidence/B_LITE/software_20261212_02_comm_recovery/final_manifest.json \
  --session docs/testing/evidence/B_LITE/hardware/comm_recovery_retest
```

The helper creates a new unique session; preserve the failed session unchanged.
Follow its existing fixed cues below. READY needs advancing source sequence and
fresh released Neutral; RX byte rate alone is not acceptance. K0 only at existing
hard-fault cues, never as additional recovery attempts. If the first17s READY gate
fails, or a new unexpected hard/safety fault stops capture: release/Neutral, leave
VM OFF, preserve evidence and STOP. No second cold boot/reset/reflash/K0 loop.
Cold boot clears volatile peer/driver flags; a PASS would show startup availability,
not prove the physical cause fixed or active-reset/full B2/powered safety accepted.

---

The original candidate preparation/flash instructions below are historical for
this one-attempt continuation; do not reflash an already-verified candidate.

PREPARED, NOT EXECUTED. New policy is host-tested/STM32-built only. VM remains
physically disconnected. Wire3 and snapshotv3/88words unchanged. Keep Hand/Bridge
images and [full readback evidence](evidence/B_LITE/hardware/flash_xd5hjzyn/).
No ESP flash/reset/readback repetition, analyzer, extra wiring or baseline/K0 loop.

**1. First command: offline identity check.**

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_policy_retest.py --verify-local --manifest docs/testing/evidence/B_LITE/software_20261212_02_comm_recovery/final_manifest.json
```

**2. Operator flashes only STM32 VM-OFF and verifies full readback.** Confirm once:
VM physically OFF, existing logic/UART/common-GND wiring unchanged, Hand/K0 released,
glove Neutral. Close competing monitors. Do not touch Hand/Bridge USB/reset.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_hardware.py --flash --phase vmoff \
  --manifest docs/testing/evidence/B_LITE/software_20261212_02_comm_recovery/final_manifest.json \
  --session docs/testing/evidence/B_LITE/hardware/comm_recovery_retest \
  --stlink 37FF71064E57343643E71443
```

Expected STM32 FLASH/VERIFY/READBACK PASS:33984bytes/SHA1cb0ccaf792c….
Any mismatch/CLI failure: preserve the session and stop. No automatic retry.
Hold Neutral/released2s for the new STM32 session; Hand calibration need not restart.
If Hand actually rebooted, keep still/released6s and record that event separately.

**3. Immediately run baseline plus independent four directions in one102s capture.**

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_policy_retest.py --case hand-functional \
  --manifest docs/testing/evidence/B_LITE/software_20261212_02_comm_recovery/final_manifest.json \
  --session docs/testing/evidence/B_LITE/hardware/comm_recovery_retest
```

Read this fixed schedule first; terminal bell/phone timer suffices. No reaction to
a RUNNING screen within440ms is required. Each direction has its own release/press.

| Seconds | Action |
|---|---|
| 2,27,52,77 | Neutral/released. K0 once within next12s **only for a hard fault**; otherwise no K0 |
| 17,42,67,92 | At press cue, press/hold Hand at Neutral; stay Neutral until direction cue |
| 20 | FORWARD roll−, hold~1s, then release/Neutral |
| 45 | BACKWARD roll+, hold~1s, then release/Neutral |
| 70 | LEFT pitch−, hold~1s, then release/Neutral |
| 95 | RIGHT pitch+, hold~1s, then release/Neutral |
| DONE~102 | Keep released/Neutral; retain evidence |

The first17s is the baseline gate: no intent/START, RX/sequence progresses, fresh
released Neutral→READY and physical output inhibit. Subsequent press gates also
require READY/no existing authority. No READY after the15s recovery window: stop,
do not gesture. Capture completion is not hardware PASS. Compare counter **deltas**.
Recoverable incident: reject/STOP/revoke, one incident/session retirement, fresh
source resync without K0, held input cannot restart. If none occurs naturally, mark
hardware incident behavior NOT OBSERVED. Do not inject corrupt traffic.

Expected target pairs LEFT/RIGHT: FORWARD+30/+30, BACKWARD−30/−30,
LEFT−30/+30, RIGHT+30/−30RPM. Require actual new START/generation and correct target.
Stationary VM-OFF startup trip at440ms remains a hard fault; K0 at the next fixed
recovery cue is appropriate. Any other new hard motor/driver/integrity fault stops
the case. `parse_reason/ms` is historical; helper records actual fault ID and delta
context without assuming parser causality. First downstream record persists through
K0: use current faults and each generation's timestamps, not an old first reason.

**4. Mandatory STOP/safety continuation, only after the above baseline/mapping gate.**

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_policy_retest.py --case stops \
  --manifest docs/testing/evidence/B_LITE/software_20261212_02_comm_recovery/final_manifest.json \
  --session docs/testing/evidence/B_LITE/hardware/comm_recovery_retest
```

52s fixed sequence:2s recovery cue →17s Neutral press →19s brief FORWARD~0.3s then
physical release/Neutral. At29s Neutral/released2s →new press/Neutral1s;33s brief
FORWARD~0.3s→Neutral while held;37s tilt again while held (must not resume), then
release/Neutral. Accept release STOP and Neutral STOP independently only if actual
RUNNING preceded that cause. Monitor/INVALID/timeout preemption means PARTIAL.
No repeat loop or protection bypass. INVALID→STOP and active loss/reset still need
their independent preconditions; direction mapping is not equivalent safety evidence.

For active loss/Bridge reset, existing helpers provide fixed cues with a **real
sustained-feedback arrangement**; a single operator cannot reliably rotate both
wheels, hold the glove and unplug/reset simultaneously. Physical wheel rotation is
legitimate feedback; synthetic counts and monitor bypass are prohibited. Without
a practical arrangement/assistant, record these active cases BLOCKED, not PASS.
Only with that arrangement confirmed, run the applicable case once:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_policy_retest.py --case loss --active-fixture-confirmed \
  --manifest docs/testing/evidence/B_LITE/software_20261212_02_comm_recovery/final_manifest.json \
  --session docs/testing/evidence/B_LITE/hardware/comm_recovery_retest
```

At19s FORWARD;21s action cue only if sustained RUNNING exists: unplug Hand, then
Neutral/held.24s reconnect Neutral/held6s+;37s release/Neutral2s, K0 only if a hard
fault remains;47s fresh release/Neutral/press/FORWARD cycle. Temporary source loss
must recover link without K0; held boot/reconnect must not START. Replace case
`loss` with `bridge-reset` for one EN reset of the UART-to-STM32 Bridge at21s;
no unplug/reconnect. Never reset Hand by mistake. Both cases stop if their active
precondition is absent; no human RUNNING reaction window is imposed.

For STM32 reset use the same command with `--case stm32-reset` and omit
`--active-fixture-confirmed`: it explicitly requests **one real automated reset**
only from a fresh early RUNNING snapshot, saves timing/first record and verifies
readback. If completion cannot be proven before440ms, coverage is PARTIAL; no retry.
Held recovery cue is32s (release/Neutral2s, K0 only if hard-faulted), fresh cycle42s.
Hand EN reset and INVALID can use the bounded manual capture below with a predefined
timer sequence **only after** the same sustained real-feedback arrangement is
established: release/Neutral2s→new press/Neutral1s→FORWARD4s→one Hand EN reset,
immediately Neutral/held6s (or diagonal INVALID then return direction still held),
observe no resume, finally release/Neutral. Verify actual RUNNING before the event
from raw evidence; otherwise PARTIAL. Record the exact physical action/board.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_hardware.py --capture --phase vmoff \
  --manifest docs/testing/evidence/B_LITE/software_20261212_02_comm_recovery/final_manifest.json \
  --session docs/testing/evidence/B_LITE/hardware/comm_recovery_retest/manual_safety \
  --stlink 37FF71064E57343643E71443 --seconds 30 --interval 0.05 --allow-fault 1 2 4 --quiet
```

Every case remains PASS/FAIL/PARTIAL/NOT RUN pending offline review and actual
operator action. Absent RX, failed resync/driver repair, unsafe output or auto-resume:
release/Neutral, preserve evidence and stop. No powered/ground validation until all
mandatory VM-OFF safety gates and physical power prerequisites pass.
MOTOR-STARTUP-01 remains OPEN. No software edits during the hardware phase.

</details>
