# D4.1B — accelerometer tilt / gesture, LOG ONLY

Initial implementation was host/build verified without Codex board access.
D4.1A sensor hardware evidence is retained in the MPU6050 README. The user has
since confirmed fix2 wearable calibration and basic five-state recognition with
the D4.1C mapping; see README_D4_1C.md. Five repeated cycles and full hardware
fault recovery remain untested; no gesture-derived RF command is sent.
STM32/Bridge/M1/M2/Grant-Epoch and Hand neutral mock are unchanged.
Classifier enum labels are not protocol IDs and are never read by hp_sample.

## Implementation / assumptions

Portable C `hand_gesture.c/.h`: no SDK, allocation, gyro integration, protocol or
motor dependency. The existing MPU6050 priority1 task is the sole owner. No new
task, timer or callback work. D4.1A I2C/polling/error retry and ~50Hz sampling remain.
Raw IMU logs stay ~2Hz; gesture logs are ~2Hz plus state changes rate-limited to
one per200ms. I2C failure explicitly logs INVALID before the1s retry delay.
Normal coalesced logs need not show every short intermediate state.

Gravity-only geometry, in MPU sensor coordinates:

```text
pitch = atan2(-ax, sqrt(ay*ay + az*az)) * 180/pi
roll  = atan2(ay, az) * 180/pi
pitch_rel = wrap180(pitch - neutral_pitch)
roll_rel  = wrap180(roll  - neutral_roll)
```

Axes are low-pass filtered first: alpha=dt/(80ms+dt), approximately0.2 at20ms.
Calibration reference comes from the mean normalized gravity vector, not from
subtracting gravity from each sample. Raw magnitude/motion validation precedes filtering so
LPF cannot conceal a bad input. No accelerometer gain/offset or gyro bias calibration
is claimed. Gyro is used only for motion rejection, never integrated into angles.
There is no absolute yaw measurement. LEFT/RIGHT mean configured tilt, not heading.

The measured D4.1A resting pose is mainly +Y: these formulas handle roll near90deg
by subtracting its reference. Avoid mounting near +/-X gravity: |absolute pitch|
must be <=60deg at calibration and use, and relative angles <=60deg. Recommended
neutral |pitch|<30deg leaves room for both tilt directions. This is a limited local
two-angle estimator, not an arbitrary-orientation fusion algorithm.

## Explicit neutral calibration

Hold the sensor still in the intended neutral posture before startup and until
`cal=1 state=NEUTRAL`. The task requests calibration once, after sensor setup and
the existing100ms wake settling. fix2 adds200ms of sample-driven settling inside
that explicit attempt; it adds no delay/task or I2C work. Samples are validated
while settling but do not enter the neutral reference.

Default window: at least50 samples AND1000ms; entire attempt deadline3000ms
including settling. Count is bounded at128, storage and per-sample work are O(1).
All samples must still be finite, fresh, raw magnitude0.8..1.2g; gyro norm>120dps
or a successive raw gravity-vector jump>0.35g remains immediately invalid.

Stable-pose acceptance, evaluated on normalized raw gravity (LPF cannot hide it):

- Unit-vector component-box spread <=6 chord-equivalent degrees, checked each sample.
- RMS unit-vector dispersion <=2 chord-equivalent degrees at window completion.
- Norm of the time-weighted mean gyro vector <=5dps at window completion.
- Window-local gyro integral component-box excursion <=8deg, checked each sample.

For unit vectors u, spread = norm(max(u)-min(u))*180/pi; RMS =
sqrt(max(0,1-norm(mean(u))^2))*180/pi. These are small-angle chord-equivalent
quantities, not exact angle variance. The box spread conservatively bounds
pairwise chord distance. Gyro uses trapezoidal integration over actual dt, starting
at zero at the first accepted sample. It resets at every new window; it is only a
motion veto, never a gesture angle, fusion/yaw estimate or indefinite integration.

This accepts small oscillating tremor and isolated spikes with little total
excursion, without requiring every gyro sample to be close to zero. Sustained
net rotation fails mean-gyro/pose checks; cancelling rotation with a large excursion
fails the integral range even if its window mean is near zero. Small real motion
and gyro bias remain indistinguishable below these engineering limits.

An unstable window discards all sums/integrals and stays INVALID, then acquires a
new full window. It never extends the3000ms deadline or silently starts a new
attempt after terminal failure. No reference is changed after successful calibration
except through an explicit calibration request. These are configurable starting
thresholds, not hardware-validated wearable performance guarantees.

I2C error, nonfinite values, invalid magnitude, stale/gapped data, gross movement
or unsupported pose terminate the attempt immediately. Terminal failure stays
INVALID: deliberately restart Hand while still to retry now.
For future host/mock or verified local input, the single-owner API is
`hg_begin_calibration(&context, now_ms)`; it immediately invalidates the old
reference/output. Call it only from the existing sampling owner. No GPIO, console
command, debugger register, ARM or ACK mechanism is invented here.

After a later sensor error, the established reference is retained, but direction
output is forbidden until NEUTRAL passes dwell again. Reconnection never silently
changes the reference. This classifier behavior does not authorize motion.

## States / thresholds

| Condition | Behavior |
| --- | --- |
| Startup / failed calibration | INVALID; no direction before calibration |
| Both relative axes within10deg | NEUTRAL candidate,120ms dwell |
| Dominant mapped axis >=20deg | Direction candidate,120ms dwell |
| Already stable direction, same sign above10deg | Hold by hysteresis if still dominant |
| Secondary axis >10deg and dominance gap <10deg | AMBIGUOUS immediately; old direction cleared |
|10..20deg border without eligible prior direction | AMBIGUOUS, not a fabricated neutral |
| Direction change pending dwell | AMBIGUOUS; prior direction not held |
| Raw norm outside0.8..1.2g, nonfinite, gyro norm>120dps, sample gravity-vector jump>0.35g | INVALID immediately |
| Invalid/I2C/stale/unsupported pose | Clear filter/dwell; require NEUTRAL dwell before direction |
| No fresh data at100ms | INVALID; duplicate/reverse/future sample times rejected |

All intervals use wrapping uint32 millisecond timestamps.120ms is stable dwell,
not total detection latency: filtering and20ms sampling add delay. Call `hg_poll`
when no sample arrives; errors call `hg_invalidate` immediately. Identical fresh
I2C blocks are not automatically stale: a stationary sensor can repeat values.
A frozen chip returning plausible data cannot be detected solely by this scheme.
Magnitude/gyro gates are quasi-static heuristics, not proof of absence of linear
acceleration or all physical movement.

## Opt-in and physical axis/sign discovery

`CONFIG_HAND_GESTURE_ENABLED` depends on MPU6050 enabled; both default OFF.
`sdkconfig.d4_1b` enables log-only IMU+gesture, leaving mapping UNVERIFIED.
Configurable enter/neutral/dwell values default20deg/10deg/120ms. Invalid settings
(for example neutral>=enter) leave the classifier INVALID and RF unchanged.

**Default mapping is deliberately NOT a claim that +pitch means FORWARD.**
NEUTRAL may be reported after calibration, but non-neutral output stays INVALID /
MAPPING_UNVERIFIED until the physical mapping is explicitly confirmed.

1. Motors disconnected. Hold the actual mounted Hand neutral through startup
   calibration. Check cal=1, NEUTRAL, reference angles and stable2Hz raw logs.
2. With mapping unverified, tilt slowly in intended FORWARD/BACKWARD and record
   which raw relative angle changes and its sign; then repeat LEFT/RIGHT.
3. `HAND_GESTURE_FORWARD_AXIS`:0=pitch_rel,1=roll_rel. The other axis is left/right.
   Set `FORWARD_POSITIVE` to match intended forward sign, `LEFT_POSITIVE` for left.
   If the mounting couples both angles strongly, fix mounting/use posture first;
   do not claim a single-axis map from ambiguous data.
4. Only after that observation, enable `HAND_GESTURE_MAPPING_VERIFIED` in this
   opt-in build's menuconfig. Rebuild/manual flash and calibrate neutral again.
5. Repeat all five poses, boundary noise, diagonal tilt, quick movement, stale/
   disconnected sensor and return-to-neutral tests. No direction should survive
   INVALID/AMBIGUOUS. Mapping VERIFIED still enables labels/logs only.
6. Finally test RF coexistence separately: peer/channel unchanged, neutral REPORTs
   and three-board communication counters continue with IMU/gesture logs active.
   The later basic D4.1C hardware recognition evidence is recorded separately;
   it does not certify full RF coexistence or gesture-to-command integration.

Expected format only, not a board measurement:

```text
gesture: LOG_ONLY hold still ~1s for neutral; failed calibration needs explicit recalibration/restart
gesture: LOG_ONLY pitch_rel=0.0 roll_rel=0.0 state=NEUTRAL reason=OK cal=1 need_neutral=0 map=UNVERIFIED refP=0.0 refR=90.0
gesture: LOG_ONLY pitch_rel=25.0 roll_rel=1.0 state=INVALID reason=MAPPING_UNVERIFIED cal=1 need_neutral=0 map=UNVERIFIED refP=0.0 refR=90.0
```

## Actual host/build verification

```sh
for suite in gesture mpu6050 hand espnow bridge protocol demo_runtime; do
    make -C tests/$suite test sanitize || exit 1
done
```

The initial D4.1B run: all7 suites PASS normal and ASan/UBSan. Gesture:9 scenario groups,3164 checks/run;
synthetic gravity geometry, actual-resting-pose representative vector, stable/
rejected calibration, all axis/sign combinations, unverified-map gate, 20/10
hysteresis,120ms dwell, LPF, diagonal, invalid data,99/100ms stale boundary,
timestamp wrap, bad config and explicit recalibration. No sensor/RF board test.
Logs: `/tmp/gesture_d4_1b_4etb9aou/host_*.log`, host_summary.json.

### D4.1B-fix1: bounded calibration window acquisition

User hardware report (not a capture made by Codex): WHO_AM_I=0x68, ~50Hz,
ax0.77..0.79g, ay0.66..0.67g, az0.22..0.25g, gyro x-1.1..-0.5dps,
y0.9..1.4dps, z0..0.3dps; INVALID/CAL_MOTION persisted from~975ms to8475ms.
Those rounded ranges pass the existing0.8..1.2g,5dps and0.06g spread gates.
They do not identify the first rejected sample. Gyro bias is therefore NOT a
confirmed cause, and no thresholds were increased or movement checks disabled.

Confirmed source mechanism: one moving window called hg_invalidate, clearing
calibrating. The task's one-shot calibration_started remained set. Later stable
samples could not retry, and the2s calibration timeout no longer applied. The
old source passes the synthetic reported ranges, but FAILS the regression with
one startup motion sample followed by a full stable window.

fix1 retains the explicit attempt and replaces only its rejected stable window.
Existing logs add collecting, cal_n and cal_restarts at the existing log rate;
no additional task, I2C work, RF input or command output is added. CAL_MOTION with
collecting=1 now means a window was rejected; CAL_TIMEOUT/collecting=0 means a
terminal failure requiring the explicit API or restart. The128-sample defensive
cap remains terminal CAL_MOTION (unreachable at normal50Hz within2s).

Regression covers reported ranges/nonzero bias, gyro/each-axis accel-window
rejection, moving gravity despite low gyro, full replacement-window duration,
absolute2s deadline including tick wrap, explicit retry after timeout, invalid
magnitude, unverified direction gate and disconnect. Logs/results for this patch
are in `/tmp/d4_1b_fix1/`. The user subsequently confirmed table-stationary
calibration with fix1; wearable calibration still failed (see fix2).

Actual fix1 results: gesture11 groups/3994 checks PASS in normal and ASan/UBSan;
mpu6050, hand, espnow, bridge, protocol and demo_runtime also PASS normal and
ASan/UBSan using `make -C tests/<suite> test sanitize`. Pre-fix regression stopped
at `s.g.calibrating && !s.g.calibrated` after first passing the reported stationary
ranges test. ESP-IDF5.4.1 IMU+gesture ON build PASS with the same d4_1b SDKCONFIG;
app0xbafd0 bytes,27% partition free. Existing SDK Kconfig warning remains.
Build command: `idf.py -C firmware/esp32_hand -B firmware/esp32_hand/build/d4_1b
-DSDKCONFIG=/home/kietnt/Projects/graduation-thesis-wheelchair/firmware/esp32_hand/build/d4_1b/sdkconfig
-DIDF_TARGET=esp32 build` (after exporting ESP-IDF). No flash/board access.

Expected sequence only: collecting=1/cal=0 while gathering; after >=1s stable,
cal=1 then state=NEUTRAL/reason=OK after120ms dwell. With the reported pose,
reference pitch is about-48deg, roll about70deg. That pose is supported but leaves
only~12deg absolute-pitch headroom toward-60deg: use a less tilted neutral mount
before expecting symmetric20deg gestures. No supported-pose limit was relaxed.
Do not infer the first rejected startup sample from the later steady logs.

### D4.1B-fix2: wearable stable-pose acquisition (current)

User hardware evidence: fix1 calibrates on a stationary table. Worn on hand it
ended at CAL_TIMEOUT, cal_restarts=15, cal_n=6, cal=0 around2971ms after reset.
No raw startup trace identifies which old5dps/0.06g gate caused those15 resets.
Source does prove that each such event discarded the entire window, leaving a
strict1s stable requirement within a2s attempt. Sensor settling and natural tremor
are possible contributors, not confirmed measurements.

Current settings are in the D4.1B menu: CAL_SETTLE_MS=200, CAL_WINDOW_MS=1000,
CAL_DEADLINE_MS=3000, CAL_SPREAD_DEG=6, CAL_RMS_DEG=2,
CAL_MEAN_GYRO_DPS=5, CAL_GYRO_EXCURSION_DEG=8. The deadline must exceed settling
plus window. More settling/deadline allows acquisition opportunity, not movement
permission. Larger spread/RMS/excursion allows more tremor but also real movement;
do not raise them blindly. A higher mean gyro limit confuses bias with slow rotation.
The existing100ms sensor wake settling remains; no evidence justifies changing it.

The existing rate-limited log adds reject[g/a/i/o] and latest window spread/rms/
meanG/excursion. Counters saturate at UINT32_MAX and reset only on an explicit new
calibration request. g=gyro mean/excursion or gross gyro magnitude; a=unit-gravity
spread/RMS; i=invalid magnitude/nonfinite acceleration; o=IO, stale/time/timeout,
unsupported pose, gross raw accel jump or sample cap. These count window rejection
OR terminal abort, so their sum need not equal cal_restarts (window restarts only).
Metrics are the latest available values, not a frozen first-fault sample; counters
are authoritative for causes, and event ordering cannot be reconstructed from2Hz logs.

Standalone synthetic4Hz tremor (+/-0.8deg pitch, +/-1.2deg roll with biased gyro):
pre-fix cal=0/INVALID/restarts=68 (exit1); fix2 cal=1/NEUTRAL/restarts=0 (exit0).
This is a deterministic reproduction of the old per-sample rejection mechanism,
not a reproduction of the user's exact15 resets. Tests also cover table and
reported bias ranges, isolated40dps spike, norm changes without pose changes,
intentional wrist bend, continuous and alternating rotation, RMS-only rejection,
invalid accel/NaN/IO, deadline/wrap, explicit recalibration, counter saturation,
settling, bad config and no gesture before successful calibration.

Hardware test: wear and secure sensor before resetting Hand; keep natural neutral
and wait for cal=1 AND NEUTRAL rather than bending after a fixed2s delay. Expect
CAL_SETTLING -> CALIBRATING -> DWELL -> NEUTRAL. For a rejected attempt record the
entire gesture log including reject[g/a/i/o], metrics and collecting. CAL_TIMEOUT
with collecting=0 never automatically retries: restart while holding neutral or
use the existing owner-only hg_begin_calibration API. No GPIO/console ACK is added.
Then repeat on table, during a deliberate bend, and with sensor disconnected;
compare causes. Keep motors disconnected. Mapping UNVERIFIED still blocks all
direction labels; there are no gesture-derived RF motion/ARM/RUN/ACK events.
The user later confirmed fix2 wearable calibration PASS. Full ESP-NOW coexistence
and hardware fault recovery are not established by that calibration result.

Actual fix2 verification:13 gesture groups/5352 checks PASS normal and ASan/UBSan.
The same seven suites (gesture, mpu6050, hand, espnow, bridge, protocol,
demo_runtime) PASS normal/sanitized. ESP-IDF5.4.1 IMU+gesture ON build PASS;
app0xbb590 bytes,27% partition free. The first incremental build used stale
generated Kconfig headers and failed on missing new macros; `reconfigure build`
regenerated them and succeeded (no fallback macro defaults added). The existing
SDK Kconfig warning remains. Commands/logs and standalone before/after reproduction
are in `/tmp/d4_1b_fix2/`. Reproduce host suites using the loop above and target:

```sh
. /home/kietnt/esp/esp-idf/export.sh
HAND="$PWD/firmware/esp32_hand"
OUT="$HAND/build/d4_1b"
idf.py -C "$HAND" -B "$OUT" -DSDKCONFIG="$OUT/sdkconfig" -DIDF_TARGET=esp32 reconfigure build
```

No hardware flash or control command was executed. The communication-neutral
mock source, STM32, Bridge, protocol and PROJECT_STATUS.md were not modified.

Historical initial D4.1B ESP-IDF5.4.1 / esp32 builds from copies of working build/d4_1a/sdkconfig:

| Build | Flags | Result | App binary |
| --- | --- | --- | --- |
| build/d4_1b | IMU ON, gesture ON, mapping UNVERIFIED | PASS |0xbaf10 bytes;27% free |
| build/d4_1b_off | IMU OFF, gesture OFF | PASS |0xb4270 bytes;30% free |

RF peer/channel/options, console and RTOS tick independently compared unchanged.
ON ELF has hg_update/imu_task; OFF has neither. Both retain hp_sample/rl_send.
Existing SDK Kconfig `visible if` and mbedtls CMake deprecation warnings remain;
no application compiler error. Actual commands/logs: `/tmp/d4_1b_build_summary.json`,
`/tmp/d4_1b_build.log`, `/tmp/d4_1b_off_build.log`. Original SDKCONFIGs preserved.

## User-operated build / flash / monitor

From repo root; no device command was executed by Codex:

```sh
. /home/kietnt/esp/esp-idf/export.sh
HAND="$PWD/firmware/esp32_hand"
OUT="$HAND/build/d4_1b"
# Optional: configure angles/axis/signs; mark mapping verified only after testing.
idf.py -C "$HAND" -B "$OUT" -DSDKCONFIG="$OUT/sdkconfig" menuconfig
idf.py -C "$HAND" -B "$OUT" -DSDKCONFIG="$OUT/sdkconfig" -DIDF_TARGET=esp32 build
PORT='/dev/serial/by-id/REPLACE_WITH_VERIFIED_HAND_PORT'
idf.py -C "$HAND" -B "$OUT" -DSDKCONFIG="$OUT/sdkconfig" -p "$PORT" -b 115200 flash
idf.py -C "$HAND" -B "$OUT" -DSDKCONFIG="$OUT/sdkconfig" -p "$PORT" monitor
```

Monitor115200 baud, Ctrl+] exits. OUT=build/d4_1b_off selects the disabled baseline.
On a new checkout, first copy a verified Hand SDKCONFIG to a new build directory
without overwriting existing files, then enable the D4.1A/D4.1B menus. The fragment
sdkconfig.d4_1b contains no peer identity; preserve the actual working RF settings.
Classifier labels must not be wired into REPORT/ARM/RUN/ACK without a separate
review and hardware verification. Neutral transmission and motor inhibit remain.
