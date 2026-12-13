# Simple powered directions using FirstForward

**Latest schedule supersedes motion/STOP commands below:** bib2ze16 now has scoped
release STOP Hardware PASS from saved evidence + separate operator YES YES. Keep
its original overall FAIL for the later idle communication incident. Do not repeat
four-direction motion or STOP. Active loss/reconnect remains PENDING / DEFERRED;
no hardware run is scheduled. Next is PC Voice preparation/software dry-run and
model completion. [Current closeout](B_LITE_DEADMAN_STOP_HARDWARE_CLOSEOUT.md).
All commands below are retained historical procedures, not the next action.

**Current M9.1 checkpoint:** physical motion4/4 observed/operator-confirmed. Do not
repeat the three direction commands as another mapping campaign. The START guard
now correctly checks Motion states FORWARD2/BACKWARD3/LEFT4/RIGHT5; the old common
state2 caused six false failures.91 focused tests and six raw-trace replays PASS.
Next is **one first-backward release-STOP case**, then a separate active-loss case
after review. Existing captures do not contain post-START STOP evidence. See
[current milestone/next command](B_LITE_M9_1_FOUR_DIRECTION_MOTION_CLOSEOUT.md).
Latest matching captures pass identity; USB recovery instructions below are
historical prerequisites only if that specific error recurs, not the next action.

13 December2026. Terminal-only continuation: **first-backward**, **first-left**,
**first-right**, all using the existing FirstForward orchestration. No audio,
spd-say, sound gate, new helper, firmware change, build or flash. Four real FORWARD
starts are retained; do not repeat FORWARD startup proof. New hardware acceptance
remains pending.

## Current prerequisite: restore the ST-LINK USB path once

The two latest identity reads exit1 with **ST-LINK error (DEV_USB_COMM_ERR)** after
5.022/5.016s, while the Python budget remains30s. Both have0 snapshots/0 cues.
This is the CLI's USB communication failure, not an audio/capture timeout or a
reported Hand/Bridge UART fault. Which USB cable/port/probe/host condition caused
it is not uniquely known. Do not increase timeout or bypass identity.

VM OFF, Hand released/Neutral: close CubeIDE debug/CubeProgrammer sessions using
this probe, then reconnect **only the ST-LINK USB once**. Leave Hand/Bridge USB
unchanged. If STM32 logic is powered through that connection it can reboot;
keep VM OFF and let the existing live gate check the new runtime. This is not an
instruction to reset all boards or repeat cold boots. If the USB error persists,
stop; do not run the other direction commands or start a retry loop.

## Same short action sequence for each direction

Chassis secured, both wheels off ground, no rider/load; free hand at independent
VM cutoff. Start each command VM OFF, Hand released at accepted Neutral.

1. WAIT READY/source/inhibition; K0 once **only if cued and VM OFF**.
2. On ENABLE VM, enable motor VM then Enter when comfortable:60s. No rapid action.
3. On PRESS, press/hold at Neutral; at least5s preparation,30s window. Wait for
   fresh-intent direction cue, then tilt naturally within15s.
4. After about1s actual wheel rotation, **release only Dead-man**, retaining the
   direction pose and VM ON. This complete action is known before activation;
   do not wait to read RUNNING. If anything is abnormal or motion continues after
   release, cut VM immediately; the independent STOP test then remains partial.
5. On STOP SAVED/CUT VM, cut VM then Neutral. With VM OFF type two yes/no words:
   first, both physical wheel directions correct? second, button released while
   pose was held and VM left ON until wheels stopped, before cutoff? `yes yes`
   only if both true; uncertain means `no`.60s report window.

The helper requires START, correct signed targets/real feedback/Monitor, STOP
counter progress and full output inhibition/stationary source proof. A release
cue is not a release edge. STOP before the cue is retained; errors/faults or a
new START fail the case without auto-resume/retry.3s host active observation bound,
firmware4s request/440ms Monitor, all freshness/STOP/fault/duty protections remain
unchanged. Full readback SHA256 remains mandatory; no further timeout increase.
Snapshot spacing and operator reports do not measure physical STOP latency.

## Commands: independently started, no shell loop

BACKWARD: raise fingertips; right/left wheels both backward (−30/−30RPM).

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b_lite_powered_bench.py first-backward --vm-off-confirmed \
  --preflight docs/testing/evidence/B_LITE/hardware/powered_bench/preflight_direction_stop_20261213_01.json \
  --manifest docs/testing/evidence/B_LITE/BRIDGE_UART_RECOVERY/software_20261213_01/final_manifest.json \
  --session docs/testing/evidence/B_LITE/hardware/powered_bench/bridge_uart_recovery_retest
```

Only after normal CASE EVIDENCE SAVED/no abnormality and VM OFF, LEFT: lower left
hand edge; right forward/left backward (+30/−30RPM).

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b_lite_powered_bench.py first-left --vm-off-confirmed \
  --preflight docs/testing/evidence/B_LITE/hardware/powered_bench/preflight_direction_stop_20261213_01.json \
  --manifest docs/testing/evidence/B_LITE/BRIDGE_UART_RECOVERY/software_20261213_01/final_manifest.json \
  --session docs/testing/evidence/B_LITE/hardware/powered_bench/bridge_uart_recovery_retest
```

Under the same conditions, RIGHT: lower right hand edge; right backward/left
forward (−30/+30RPM).

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b_lite_powered_bench.py first-right --vm-off-confirmed \
  --preflight docs/testing/evidence/B_LITE/hardware/powered_bench/preflight_direction_stop_20261213_01.json \
  --manifest docs/testing/evidence/B_LITE/BRIDGE_UART_RECOVERY/software_20261213_01/final_manifest.json \
  --session docs/testing/evidence/B_LITE/hardware/powered_bench/bridge_uart_recovery_retest
```

Each unique first-<direction> directory retains raw CLI/snapshots/full readback,
source STOP and output proofs, separate physical observations and original first
fault records. No automatic hardware PASS. Current continuation preflight remains
scoped to the unloaded secured model; source/fuse uncertainties are not reclassified
as measured protection. Essential remaining bench safety/startup/source gates must
pass before controlled ground Hand motion, then Voice. Full B2/MOTOR-STARTUP-01 OPEN.
Old direction-stop/audio commands are retired; their code, runbook and raw evidence
are preserved in the earlier software and current simple-continuation evidence.
