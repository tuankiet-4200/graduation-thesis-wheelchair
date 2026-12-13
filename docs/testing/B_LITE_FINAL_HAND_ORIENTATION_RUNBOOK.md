# B-Lite — final Hand mounting raw orientation check

**Completed13December2026:** the successful44s capture is verified; final Hand
correction/Neutral10 host tests and one target build are complete. Use the
[Hand V2 closeout](B_LITE_HAND_MOUNT_V2_CLOSEOUT.md) and [Hand-only retest](B_LITE_HAND_MOUNT_V2_RETEST_RUNBOOK.md).
Do not repeat the measurement procedure below; it is retained as historical context.

13 December2026. **Latest mounting V2 supersedes every earlier description.**
Viewed from above the back of the hand, fingers up/wrist down: ESP32 runs along
wrist→fingers; MPU6050 is above it toward fingers, component side faces the plastic
frame, connector row faces fingers, VCC LEFT and INT RIGHT. The reported extra90°
in-plane rotation is not an axis transform. Do not reuse the preceding VCC-toward-
wrist description or assume a single sign flip. Actual mounting identity is
`final_hand_mount_20261213_v2`; no sensor-to-hand matrix is selected yet.

## Exactly one operator capture — existing firmware, no button press

VM physically disconnected. Keep the mounted Hand assembly unchanged. Start with
forearm approximately horizontal/still, fingers pointing forward away from you,
wrist in a comfortable resting Neutral. Dead-man stays **released for all44s**;
no K0, reset, recalibration, USB reconnect or other board action. Do not choose poses
from the current classifier labels: INVALID/POSE or reversed labels can be expected
with the retained reference/mapping; raw sensor measurements are still usable.

Use audible cues; no continuous terminal observation is required. If terminal bell
is unavailable, prepare a timer with the same fixed schedule below, starting at
the initial NEUTRAL cue. Missing a cue/action means return Neutral/released and
report the deviation; do not improvise extra cycles.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/capture_b_lite_hand.py \
  --orientation-check \
  --port /dev/serial/by-path/pci-0000:00:14.0-usb-0:4:1.0-port0 \
  --session docs/testing/evidence/B_LITE/hardware/comm_recovery_retest/final_hand_mount_20261213_v2
```

Do not add `--seconds44` or `--button-check`: orientation mode fixes44s and forbids
button checks. Exact historical Hand port/MAC `38:18:2b:2e:e9:d4` and115200baud8N1
are verified from existing flash/config evidence, without querying/resetting a live
chip. A changed USB assignment is a stop condition, not a reason to guess a port.

| Seconds after initial cue | Physical wrist pose; button always released |
|---|---|
| 0–6 | Comfortable resting NEUTRAL |
| 6–12 | FORWARD: lower fingertips about15–20° over~2s, then hold |
| 12–15 | Return Neutral |
| 15–21 | BACKWARD: raise fingertips about15–20° over~2s, then hold |
| 21–24 | Return Neutral |
| 24–30 | LEFT: lower the hand's left edge about15–20° over~2s, then hold |
| 30–33 | Return Neutral |
| 33–39 | RIGHT: lower the hand's right edge about15–20° over~2s, then hold |
| 39–44 | Return comfortable Neutral and wait for DONE |

Left/right are the wearer's left/right while pointing fingers forward, not mirrored
camera directions or thumb-side assumptions. Tilt the hand plane; do not sweep it
horizontally or yaw the whole forearm. Move gently, avoid translation/shaking, and
hold the final pose. These labels define intuitive intent independently of raw
sensor X/Y/Z and the old roll/pitch mapping.

Reader makes no serial writes or DTR/RTS write ioctls. As with the existing reader,
kernel/USB first-open/last-close glitches cannot be excluded. A boot banner stops
the capture and makes same-boot continuity unverified. If another console owns the
port, stop and leave it unchanged; no kill/reopen/reset loop. No raw data progression,
lost raw logging, duplicate/backward sample counters, delayed/missed host cues or
observed button press/intent also stop and preserve partial evidence.

Unique `hand_orientation_<UTC>_<random>/` contains:

- `raw.bin`: all original console bytes; `received.jsonl`: timestamped chunks.
- `summary.json`: raw IMU rows plus classifier/calibration/button diagnostics and
  actual cue timestamps. Transition gyro samples remain here and in raw bytes.
- `orientation.json`: per-pose held sample counts, accelerometer medians/ranges,
  gyro medians and gravity-magnitude ranges. First2s after each cue are excluded
  from held statistics. At least3 held rows for initial/final Neutral and all four
  directions are required for coverage; **coverage is not mapping verification**.
- `identity.json` and SHA256 `manifest.json`: existing candidate/config/port identity
  and capture-file identities. Firmware manifest is not replaced.

Return the printed directory and any physical deviation from the schedule. There
is no need to paste a long terminal dump. Keep VM OFF after capture. No repeat is
requested until the actual rows/labels have been reviewed.

## Source review and what these measurements establish

Current native MPU6050 decoder reads a14-byte block starting0x3B and preserves
sensor X/Y/Z order: accel signed raw/16384g, gyro signed raw/131dps, no mounting
transform. `mpu6050_idf.c` copies both vectors unchanged into the gesture input.
Existing INFO logging prints their sensor-frame scaled values every~500ms,
rounded0.01g/0.1dps; these are not16-bit register dumps. Existing adapter explicitly
targets ESP32/ESP-IDF5.4.1. No new firmware/diagnostic candidate is needed.

Attitude uses accelerometer tilt:
`pitch=atan2(-ax,sqrt(ay²+az²))`, `roll=atan2(ay,az)`.
Gyro is used for motion rejection and the calibration-window motion test, not a
continuous yaw/fused attitude estimate. Calibration uses normalized gravity over
a stable window: settle200ms, ≥50samples/≥1s, deadline3s, existing spread/RMS/gyro
limits. Relative angles wrap to±180°. Runtime rejects absolute pitch or relative
pitch/roll beyond60°; gravity outside0.8..1.2g, excessive motion, stale/IO/nonfinite
input also remain invalid. INVALID clears displayed relative angles to0, so those
zeros alone cannot determine physical orientation. `cal1` can retain an earlier
reference and does not prove the present resting pose is valid Neutral.

Initial/final gravity and the four opposing static tilts distinguish axis
permutations/signs; transition gyro signs corroborate the rotation. Do not infer
a complete mounting matrix from only Neutral or the PCB connector labels. A
proper sensor→hand rotation must be orthonormal with determinant+1; apply the same
rotation consistently to accel and gyro **before** attitude/calibration. Do not
introduce a reflection by arbitrarily negating one axis. If slow/rounded logs,
ambiguous actions or arbitrary mounting angles do not uniquely support a matrix,
state that remaining uncertainty instead of guessing. No high-rate gyro integration
or precise angular calibration is claimed by this44s capture.

Current wire semantics remain: invalid input never enables motion; valid released
Neutral establishes release proof, fresh press creates intent, INVALID while
running revokes/STOPs, and later valid input cannot automatically resume.
`raw1/db0/INPUT_INVALID` can follow invalid input; it is not proof of a failed GPIO.

## Neutral±10° review — decision deferred until actual measurements

Effective shipped config is **Neutral6°, enter12°, dwell120ms**, filter80ms, not
the generic core defaults10°/20°. The classifier permits a dominant-axis direction
when the other axis≤Neutral or dominant−other≥10°. A held direction persists below
enter only while dominant>Neutral; both axes≤Neutral select Neutral. Neutral and
direction qualification use the existing dwell; ambiguous/invalid transitions do
not bypass the Hand intent/STOP rules.

Changing Neutral6→10 while retaining enter12 is valid under the current config
check, but reduces entry/exit separation from6° to2°, widens the cross-axis allowance
and changes the diagonal/Neutral boundary. It can make comfortable rest easier and
also make STOP occur sooner; it must not be treated as a mapping fix. First review
measured resting scatter and independent direction separation, then retain or
adjust only thresholds justified by that evidence. No threshold changes now.

## Short route after measurement review

1. Verify the final transform from actual vectors/pose labels. Make one Hand-only
   correction at the existing sensor→gesture input boundary if justified; rotate
   both vectors consistently, preserve native raw diagnostics and re-establish the
   Neutral reference. Do not change Bridge/STM32/protocol/motor code.
2. Focused host normal+ASan/UBSan: signed/permuted vectors, valid Neutral/four
   directions, invalid pose/motion, boundary/hysteresis/diagonal/dwell, release/
   fresh press/INVALID STOP/no-auto-resume. Preserve unchanged thresholds unless
   the measured evidence justifies adjustment.
3. Build only Hand in a new directory, serial-j1. New artifact manifest records
   exact Hand binary/config/source hashes and retains exact existing STM32/Bridge
   artifacts. No build/manifest replacement before the mapping is supported.
4. Operator-only Hand flash/MAC/full readback using the new manifest; then hold
   actual mounted comfortable Neutral/released8s for calibration. Final flash
   commands depend on the resulting real candidate, not invented paths/hashes.
5. Verify Neutral/raw+debounced button/intent and four independent fresh VM-OFF
   press cycles. Old-mount4/4 evidence stays intact. New-mount PASS then rejoins the
   [powered bench runbook](B_LITE_POWERED_BENCH_RUNBOOK.md); its power/source/fixture
   gates remain required. No old active STOP or communication campaign is reopened.

Prepared/host-tested only:20/20 reader tests PASS, including existing receive-only
and boot-abort tests, raw parsing, released-only pose cues, liveness/backlog guard,
partial-evidence preservation and coverage. No measurements/hardware PASS or final
axis mapping are fabricated. Firmware, thresholds and current candidate hashes are
unchanged. No target build/flash/reset/board access/stage/commit/push by Codex.
