# Final Hand mounting V2 — software closeout, 13 December2026

**Implemented / Host-tested / Hand Target-built. NOT FLASHED and corrected Hand
control NOT hardware-verified.** VM remains physically disconnected. Existing
old-mount4/4 hardware PASS and every failed/successful capture remain intact.

## Measurement result

Source capture:
`evidence/B_LITE/hardware/comm_recovery_retest/final_hand_mount_20261213_v2/hand_orientation_20261212_182425_3nw4u0yq/`.
UTC directory date is retained; capture is13December local time. Operator reports
all nine phases completed. The preceding UART failure/power-cycle/configuration
episode is separate; it is not reopened or declared uniquely explained here.

[Offline verification](evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/orientation_verification.json)
checked all capture manifest hashes, concatenated received chunks against raw.bin,
reparsed88 raw vectors against summary, and recomputed held statistics.44.001s,
88 IMU/88 HG rows; target stamps172860→216360ms, sample count8601→10776, every log
gap500ms and count increment25. All nine cues present. Held samples initial Neutral8,
F/B/L/R8 each, final Neutral6 samples; intermediate Neutral2 each. Held magnitude
0.95697..1.02201g. Logs are rounded0.01g/0.1dps at2Hz, not full-rate register dumps.

| Pose | Native accel median X/Y/Z, g | Corrected relative pitch / roll |
|---|---|---|
| Initial Neutral | +0.040 / +0.005 / −0.990 | 0 / 0° |
| FORWARD, lower fingertips | +0.375 / +0.065 / −0.940 | +3.39 / −19.44° |
| BACKWARD, raise fingertips | −0.265 / +0.075 / −0.935 | +4.12 / +18.14° |
| LEFT, lower left edge | +0.100 / −0.375 / −0.920 | −22.35 / −3.89° |
| RIGHT, lower right edge | +0.030 / +0.535 / −0.835 | +32.34 / +0.26° |
| Final Neutral | +0.050 / +0.080 / −0.990 | +4.33 / −0.58° |

Native gyro transitions corroborate the axes: forward/back predominantly +Y/−Y,
left/right +X/−X. After rotation these become roll−/roll+ and pitch−/pitch+.
Slow/rounded logs do not prove precise angular calibration or gyro bias accuracy.
No new bias estimator, sensor threshold or source-freshness change is justified.

## Exact correction and classifier decision

For **both** accelerometer and gyroscope:

```text
X_hand = −Y_sensor
Y_hand = −X_sensor
Z_hand = −Z_sensor

R = [ 0 −1  0
     −1  0  0
      0  0 −1 ]
```

`RᵀR=I`, determinant+1, `R⁻¹=R`. This is the unique signed-axis proper rotation
among24 candidates under the explicit canonical convention: Neutral gravity+Z,
existing FORWARD=roll− and LEFT=pitch−. It defines the software Hand frame; it does
not claim a precision measurement of mechanical mounting angles. The connector
description alone was never used to choose signs.

`hand_mounting.h` applies the float transform once in `mpu6050_idf.c` after native
decode and before `hg_update`, so calibration, filtering, pose checks and gyro
motion checks use one frame. Native sensor decoder/logging are unchanged. Kconfig
flag `HAND_GESTURE_FINAL_MOUNT_V2` defaults OFF for other profiles; the B-Lite Hand
config enables it. No Bridge/STM32/protocol/motor source changes.

Final effective config: **Neutral±10°, activation12°, dwell120ms, filter80ms**.
Forward axis remains roll/sign−; left axis pitch/sign−. Existing cross-axis rule
is unchanged: other axis≤Neutral or dominant−other≥10°. Existing direction persists
below12 only while dominant>10; a new direction cannot enter in the10..12 gap.
This gives2° hysteresis. It is narrower than before but compatible with measured
well-separated poses, filtering/dwell and tested boundaries. Measured final-rest
offset remains within10°. The margin's practical comfort/chatter behavior remains
part of operator revalidation, not a hardware PASS inferred from host tests.

Neutral/AMBIGUOUS/INVALID transitions still stop/revoke an already moved intent;
VALID returning cannot auto-resume. Before first movement, permitted transition
ambiguity preserves only the pending fresh intent. Raw/released proof and a new
press remain required. MAX_POSE60°, acceleration/motion/stale/IO checks, RF policy,
communication deadlines, output gate, PI and Monitor are untouched.

## Tests and build

- New measured-median/synthetic-timing integration: **9 cases/11085 checks per
  mode PASS normal + ASan/UBSan/float-cast**. Rotation/both vectors/determinant,
  decoder signed limits, actual HG calibration/four directions, threshold gap/
  dwell/cross-axis, release/Neutral STOP, invalid pose/gyro/NaN/stale, held boot,
  source loss/session renewal and no held resume. Real samples are not invented:
  held medians are repeated using explicitly synthetic host timing.
- Gesture16 cases/6155 checks per mode; MPU7 cases/197210 checks per mode; actual
  Lite Hand3/Bridge7 scenarios and Hand compatibility10 scenarios, normal+san PASS.
  These are relevant software tests, not new physical communication acceptance.
- Tooling: **50 flash/retest +22 console-reader +13 bench-wrapper tests PASS**.
  Hand-only mode requires an explicit manifest, checks exact MAC/offsets/full SHA
  readbacks and retains partial evidence on failure; neither peer is accessed.
- One Hand target build, serial-j1, PASS. No STM32/Bridge build. Effective config
  differs from the prior Hand candidate only by mount-V2 enable and Neutral6→10.
  Existing ESP-IDF5.4.1 BT Kconfig visible-if warning remains; no C compiler warning.

An initial host fixture jumped instantaneously by0.5g and correctly hit the existing
FAST_MOTION detector. The fixture was changed to a slow transition consistent with
the real capture; runtime protection was not weakened. That failed log is retained.

## Firmware and provenance

[New manifest](evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/final_manifest.json):

| Target | Bytes | SHA256 |
|---|---:|---|
| New Hand | 770784 | `de743027cc15e32ae51e738a38a8ddfbed1ac6405e46f2664eb2c43f55e62761` |
| Retained Bridge | 756784 | `fe7c2e0c7502f3dd58376ce8e0d28e28de9799e3bfcd4c8125235c3020a1a50a` |
| Retained STM32 VM-OFF | 33984 | `1cb0ccaf792c4ee4208e58b04e4a858d42d173be9fdf0001e39725b74bb98e24` |
| Retained STM32 powered | 34156 | `849f71505b561a0295e77b8e787ff938513d9ef29564fc9482f193ca294b66ff` |

Peer profile/config/artifact records equal the parent manifest exactly;436 protected
source files match pre-task hashes. Prior STM32 VM-OFF and Bridge readbacks retain
their historical identities, not new live verification. Wire3/snapshotv3/88words
unchanged. No hardware operation/stage/commit/push by Codex; all previous artifacts
and evidence preserved. Next is the single operator Hand-only flash/calibration/
VM-OFF revalidation in the [retest runbook](B_LITE_HAND_MOUNT_V2_RETEST_RUNBOOK.md).
Powered admission and MOTOR-STARTUP-01 remain OPEN.
