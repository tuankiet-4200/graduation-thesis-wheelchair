# B-Lite Hand INVALID/POSE — physical reference mismatch

12/12/2026. Offline evidence/source resolution; **no firmware correction required
by this evidence**. No firmware/config/manifest changes or target build. No board
access/reset/flash by Codex. Current comm_recovery candidate remains unchanged.

## Exact cause supported by raw evidence

Verified every file hash, reconstructed `raw.bin` from timestamped receipt chunks,
and independently parsed all40 diagnostic plus40 accelerometer rows in
[`hand_console_20261212_123452_osa9tqnh`](evidence/B_LITE/hardware/comm_recovery_retest/hand_console_20261212_123452_osa9tqnh/).
[Offline calculation/proof](evidence/B_LITE/pose_review_20261212_01/verification.json).

The full log contains the reference omitted from the compact summary:

```text
refP=26.8 refR=-136.6 collecting=0 cal_n=51 cal_restarts=0
reject[g/a/i/o]=0/0/0/0 spread=1.44 rms=0.32 meanG=1.65 excursion=1.65
```

Current recorded acceleration is ax0.01..0.02g, ay−0.03..−0.01g, az+1.05..+1.07g.
Using the actual firmware equations, these rounded observations give:

| Quantity | Derived range, degrees unless noted |
|---|---:|
| Acceleration magnitude | 1.0501..1.0702g |
| Absolute pitch | −1.091..−0.535 |
| Absolute roll | −1.637..−0.535 |
| Wrapped pitch minus26.8 reference | −27.891..−27.335 |
| Wrapped roll minus−136.6 reference | **+134.963..+136.065** |

Relative roll therefore exceeds the existing60° envelope by a large margin.
Conservative ±0.005g rounding corners and ±0.05° reference rounding still give
+134.632..+136.384°. Raw/gesture logs are coalesced at different sample times, not
the entire20ms trace; the persistent static mismatch is nevertheless unambiguous.
The logged samples do not violate gravity magnitude, absolute pitch or relative
pitch limits. No sensor defect or operator blame is inferred. Why/when the pose
changed after reference acquisition is not recorded.

## Every POSE branch and the zero-angle trap

Production `hand_gesture.c` sets HG_POSE only at:

1. Calibration: `fabs(reference_pitch_deg) > 60` (line162).
2. Runtime: `fabs(absolute_pitch) > 60` **or**
   `fabs(wrap180(pitch-reference_pitch)) > 60` **or**
   `fabs(wrap180(roll-reference_roll)) > 60` (line215).

Exactly60 is not rejected by those comparisons. There is no absolute-roll limit;
a −136.6° roll reference is allowed. Current `cal=1`/valid reference pitch26.8 and
the recorded vectors identify the **runtime relative-roll rejection**. Other checks
have different reasons: magnitude outside0.8..1.2g→ACCEL, nonfinite→NONFINITE,
gyro>120dps or successive gravity jump>0.35g→FAST_MOTION, bad/stale samples→IO/STALE.
These checks remain intact.

`invalidate()` (line47) explicitly sets `pitch_deg=roll_deg=0`, resets filter/sample
state and sets `need_neutral=1`; the established reference and `calibrated` flag
are retained. Thus the observed0.0/0.0 is **invalid-result fallback**, not measured
Neutral or harmless formatting rounding. Each new sample violates relative roll
again, so INVALID persists with `cal=1`. Calibration succeeded for a different pose;
it does not certify that the present pose lies in its control envelope.

Calibration and runtime use the same sensor-axis geometry:
`pitch=atan2(-ax,sqrt(ay²+az²))`, `roll=atan2(ay,az)`, with wrapped relative angles.
Calibration uses a mean normalized gravity vector; runtime filters the measured
vector. Scale normalization does not change angles. There is no demonstrated
coordinate-system/sign defect, gyro integration drift or mismatch between those
frames. This is a local reference-relative estimator, not arbitrary-orientation
invariance. Do not remove its envelope to admit the changed pose.

Recovery is reachable: at the retained reference, relative angles become0, absolute
pitch26.8 remains valid, and stable Neutral dwell120ms clears `need_neutral`. A new
explicit calibration in the actual intended Neutral is the practical alternative.
No terminal software POSE latch requires K0.

## READY chain

MPU6050 decodes sensor X/Y/Z in g without axis remapping. The sampling task passes
that vector through calibration/pose/classifier and publishes its state. INVALID
makes `hc_snapshot.ready=false`; Hand sends no VALID or ENABLE. Repeated invalid
input calls `hand_revoke`, resetting debounce to MB_NEED_RELEASE. Consequently
rawHIGH1 with db0 is expected here, not evidence of a GPIO/debounce defect. It keeps
NOT_RELEASED4 asserted despite physical release. Bridge forwards these semantics;
STM32 accepts link liveness but correctly remains IDLE with no movement authority.

Once actual valid Neutral returns: HIGH20ms→MB_RELEASED, q1/why5, inactive intent0;
VALID/released current-session reports allow STM32 READY. New physical press is
still required for intent; INVALID/release continues STOP/revoke. No safety,
freshness, protocol or motor gate changes are needed.

## One physical correction and verification

The firmware does **not** require a particular board face upward or absolute roll0.
It requires |absolute pitch|≤60 and operation near the calibrated reference. For
headroom, the documented recommendation is Neutral |pitch|<30. Keep MPU X/Y
mounting relative to the glove unchanged; do not alter axis/sign configuration.
The current near-level **+Z pose is valid as a new Neutral**, if that is the pose
the operator will actually use. Do not calibrate the glove inverted on a table and
then turn it over/wear it in a different orientation.

Operator only, VM physically disconnected:

1. Put on/secure Hand in its actual intended operating Neutral **before resetting**.
   Keep the sensor/glove in that same pose afterward. For the level pose recorded
   here, X/Y are approximately horizontal and +Z acceleration is near+1g.
   Hand/K0 released; no directional gesture.
2. Press EN/RESET **once on Hand, the ESP32 connected to MPU6050/glove**. Leave
   Bridge/UART-to-STM32 and STM32 running. Do not unplug USB or flash anything.
   Existing app requests calibration once at startup; no runtime console
   recalibration command is implemented. STM32 K0 cannot replace this operation.
3. Keep exactly that Neutral still and both buttons released for8s. The unchanged
   attempt has200ms settling,≥1000ms/50sample window and3000ms deadline, followed
   by120ms Neutral dwell. Eight seconds is a hold instruction, not automatic PASS.
4. Run one existing20s capture. This verifies a **new reference**, not a repetition
   of the unchanged failed Neutral capture:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair && \
python3 -B tools/capture_b_lite_hand.py \
  --port /dev/serial/by-path/pci-0000:00:14.0-usb-0:4:1.0-port0 \
  --seconds 20 --button-check \
  --session docs/testing/evidence/B_LITE/hardware/comm_recovery_retest
```

Accept only actual `cal=1,state=NEUTRAL,reason=OK,need_neutral=0`, reference matching
the chosen pose, then `raw1/db1/q1/why5/intent0`. For the unchanged level pose, new
refP/refR should be near the recorded absolute angles (~−1°/~−1°), rather than the
old26.8/−136.6. Never hardcode those values. Follow PRESS only when emitted at10s,
hold at Neutral≤1s, release; expect intent then revocation/requalification. No K0,
tilt or other reset during this check. Reader's existing USB-open/boot-banner
limitations remain; preserve any aborted capture without retrying.

If reference/Neutral qualification still fails, stop and return the new raw+summary;
do not reset repeatedly or weaken validation. If it passes, immediately resume the
existing [hand-functional102s sequence](B_LITE_COMM_RECOVERY_RETEST_RUNBOOK.md) with
four independent release/Neutral/new-press cycles. Recheck actual direction labels
after establishing the new Neutral; do not automatically transfer historical mapping
acceptance or change signs without evidence. Mandatory STOP/loss/reset gates and
powered restrictions remain. No new physical PASS has been claimed here.

All existing Hand/Bridge/STM32 firmware hashes/configuration and current manifest
were verified unchanged. No build, firmware flash command or new candidate needed.
All historical evidence retained; no staging/commit/push. MOTOR-STARTUP-01 OPEN.
