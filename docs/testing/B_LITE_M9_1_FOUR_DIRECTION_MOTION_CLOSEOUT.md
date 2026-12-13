# M9.1 / B-Lite: physical motion observed in all four directions

13 December2026, `develop`, offline closeout. **Operator-confirmed physical motion:
FORWARD, BACKWARD, LEFT, RIGHT,4/4.** This consolidates the actual end-to-end wireless
Hand → Bridge → STM32 → PI/PWM → wheels milestone. It does not reopen legacy M9
architecture or claim full powered safety/B2 acceptance. No Codex board access,
firmware changes/build/flash/reset, Hand retest or additional hardware capture.

## Saved evidence and exact START observations

Reviewed **all16 existing first-backward/left/right captures**,1251 raw snapshots,
under `evidence/B_LITE/hardware/powered_bench/bridge_uart_recovery_retest/`.
File/log hashes, raw decoding, full retained powered STM32 readback identity,
schema v3/88 words and sampled output gates verified where available. All share
the exact pre-correction helper SHA256
`462e214796efc193eda6f2aadac5a327e2f9631bc35e2eeb4dc21622ebf4340d`.

Six matching-direction captures have exactly one new START/generation/request,
ICR RUNNING2, authorization/drive1, PI mask3 and reason STARTED2. All their
UART/parser/overflow/soft/resync/hard counters remain unchanged and faults remain0.
The helper aborts on the **first** new START sample,12–67ms after target START.
Values below are those samples, not later peaks, settled speed or a full run.
Targets/speeds are normalized right/left; duty is signed permille.

| Capture | START tick / generation | Command / Motion state | Targets RPM R/L | Duty R/L | CCR1/2 | Speed RPM R/L | Monitor |
|---|---|---|---|---|---|---|---|
| `first-backward_pvh5rnxx/capture__9p4q2sv` |5103165 /7|2 /3|−30 /−30|−126 /−126|100 /100|0 /0|STARTUP1|
| `first-backward_yqku7blz/capture_ba1i6kis` |5129536 /8|2 /3|−30 /−30|0 /0|0 /0|0 /0|STARTUP1|
| `first-backward_weh4j1j7/capture_375tdmvf` |5224885 /9|2 /3|−30 /−30|−126 /−126|100 /100|0 /0|STARTUP1|
| `first-left_u2xsbxo3/capture_57muv2qp` |5393565 /11|3 /4|+30 /−30|+136 /−130|108 /104|+0.416 /−1.664|STARTUP1|
| `first-left_wwhp83io/capture_m20tnoo1` |5448365 /12|3 /4|+30 /−30|+136 /−131|108 /104|+0.400 /−1.602|STARTUP1|
| `first-right_cwdxoy5b/capture_21r5gn38` |5481462 /13|4 /5|−30 /+30|−130 /+128|104 /102|−0.393 /+0.786|STARTUP1|

STBY1 in all listed nonzero-PWM samples. The yqku7blz sample is only12ms after
START with authority/drive/PI already enabled; its zero PWM/speed is an early
startup observation, **not STOP evidence** or proof of no subsequent movement.
Both LEFT samples show raw encoder increments R/A−1,L/B−4 from the previous
snapshot; RIGHT shows R/A+1,L/B+2. RIGHT/A is normalized once by the retained
adapter, so these agree with the reported direction signs. Feedback valid1.

BACKWARD first samples precede measured speed, but raw position changes **between
captures** corroborate the operator's movement report: pvh5rnxx end→yqku7blz start
R/A+427,L/B−467, then yqku7blz end→weh4j1j7 start +196/−250. LEFT u2xsbxo3 end→
wwhp83io start changes−130/−192. Ticks/sample counters advance, generations at
these paired endpoints are unchanged. These unsampled intervals establish no
timed speed/Monitor/STOP attribution; no interpolation or physical latency claim.

FORWARD reuses the four previously verified captures `nzoy17fl`, `xeglh_la`,
`7vv5x67l`, `t5w_l7kd`: new generations1–4, +30/+30RPM, PI/PWM, changing encoders,
Monitor RUNNING2 and operator-confirmed wheel rotation. Peak sampled duty198‰,
CCR158, both normalized speeds approaching29.6RPM. No new FORWARD proof needed.
[Previous detailed physical-motion review](B_LITE_POWERED_MOTION_PROGRESS_REVIEW.md).

**Consolidated scope:** physical movement4/4 is recognized. Signed command/target
mapping is correct. The new BACKWARD/LEFT/RIGHT files do not reach Monitor RUNNING
or record a safe powered ending; their complete procedural/safety acceptance
remains incomplete. Operator observation is distinguished from the sampled trace.

## Exact helper defect and minimal correction

`MotionControl/Inc/motion_controller.h` defines Motion states:
FORWARD2, BACKWARD3, TURN_LEFT4, TURN_RIGHT5. These are distinct from the common
**ICR RUNNING2** and **Monitor RUNNING2** codes.

The helper's START guard wrongly required `motion_state==2` for every direction.
The earlier host fixture also defaulted every simulated RUNNING direction to2,
which concealed this defect. For all six actual captures every other START guard
is true: new counters/request, same fresh intent/session/source progression,
ICR RUNNING/authorization/drive/PI, command, reason and signed targets. Only the
hardcoded FORWARD Motion state fails. This is a **confirmed tooling defect**, not
a firmware direction/START defect, source loss or insufficient motor startup.

Correction is limited to a per-direction expected Motion state in the existing
`Capture` and that one guard comparison. No new helper/class/audio or relaxed
acceptance. Correct ICR/Monitor checks, identity checks, duty cap, freshness,
firmware4s request/440ms Monitor, faults and no-auto-resume remain unchanged.

Focused helper suite **91/91 PASS**. Tests now use real directional Motion states,
compare them with the actual C enum, reject FORWARD state for other directions,
and replay all six saved traces. Old expected2 reproduces the exact recorded
exception6/6; corrected expectations accept the saved START6/6. Replay does not
invent missing later samples, Monitor confirmation, STOP or a safe ending.
No firmware/sanitizer/build campaign: firmware and shared CLI adapter unchanged.

## RIGHT/LEFT operator mismatch

`first-right_a_t1cjcw/capture_wfep8_hc` records command3, Motion TURN_LEFT4,
targets+30/−30RPM, generation10 and LEFT-signed duty+126/−126. Operator confirms
LEFT was performed during a RIGHT test. Record as **operator mismatch; RIGHT case
not accepted**, not a confirmed firmware defect. The helper's wrong-direction
guard correctly aborted. It adds LEFT START context, not another RIGHT proof.

## STOP and communication-loss coverage

**No valid post-START Dead-man release STOP exists in these16 captures.** Every
nonempty capture has STOP counter delta0. The seven with a new START end on that
first active sample; no release cue, post-release source STOP, inhibited ending or
operator STOP report was captured. A later capture starting safely cannot prove
what caused motion to end earlier. STOP counter increases between some files
are not a sampled release/Neutral/cutoff sequence and cannot be marked PASS.

Six other captures fail before a new START on a source/session interruption;
three have no snapshot because of the known native ST-LINK USB error. None is an
active communication-loss/timeout/no-auto-resume acceptance test. No new physical
USB or communication diagnosis is required to explain the six matching starts.
Original first-fault fields remain immutable in each sampled capture.

## Shortest continuation

1. **One independent release-STOP trial**, using corrected `first-backward` and
   the existing short runbook. Its purpose is STOP while moving, not another
   direction/startup proof. VM OFF/live gates first; release after brief rotation
   while holding pose and VM ON, then cut after observed safe STOP. Immediately
   cut for abnormality; never wait for a screen response. No four-direction loop,
   Hand retest, flash, cold boot, USB recovery or speculative firmware change.
2. After reviewing that STOP evidence, one bounded **active source loss → STOP →
   reconnect/held-no-auto-resume** case with a separate fresh intent. Do not label
   an ordinary unexpected-incident helper abort as completed loss acceptance;
   the loss case needs explicit expected-loss observation/reconnect evidence.
3. Close remaining essential Neutral/INVALID/reset/recovery/startup/source gates
   before controlled ground Hand motion, then Voice. Full B2/MOTOR-STARTUP-01 OPEN.

Only the next release-STOP command is currently scheduled:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b_lite_powered_bench.py first-backward --vm-off-confirmed \
  --preflight docs/testing/evidence/B_LITE/hardware/powered_bench/preflight_direction_stop_20261213_01.json \
  --manifest docs/testing/evidence/B_LITE/BRIDGE_UART_RECOVERY/software_20261213_01/final_manifest.json \
  --session docs/testing/evidence/B_LITE/hardware/powered_bench/bridge_uart_recovery_retest
```

K0 only if the existing safe VM-OFF gate cues it; no K0/automatic retry with VM ON.
The latest matching captures already pass full firmware identity; do not repeat
old ST-LINK/reset/communication campaigns. A genuinely new failure still stops.

[Verification/metrics/source provenance](evidence/B_LITE/M9_1_PHYSICAL_MOTION/software_20261213_01/).
Current combined firmware manifest is unchanged; all historical evidence remains.
No stage/commit/push. This review changes recorded status and minimal tooling only.
