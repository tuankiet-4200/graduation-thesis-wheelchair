# D4.1C — current glove mapping, LOG ONLY

Branch: feature/demo-runtime. No gesture-derived motion/RF command, ARM/RUN/ACK,
motor enable, protocol, STM32 or Bridge change. Existing hp_sample neutral mock is
unchanged. This increment adds a configuration fragment and host regressions;
the classifier, fix2 calibration, sampling task and log implementation are reused.

## Evidence and mapping

User-confirmed hardware checkpoint: D4.1A real MPU6050 readings and fix2 wearable
neutral calibration PASS. With mapping enabled, FORWARD, BACKWARD, LEFT, RIGHT and
NEUTRAL were successfully recognized on the actual ESP32 Hand + MPU6050 board.
The following are the user's real **relative angle measurements**. No raw monitor
log, repeatability count or fault-recovery measurement is invented here.

Five complete repeated cycles and full hardware fault recovery have NOT been
performed. ESP-NOW still sends NEUTRAL MOCK ONLY; no real gesture commands are
transmitted. This is basic hardware gesture recognition, not complete safety,
motion-control or gesture-to-command integration verification.

| Intended pose | pitch_rel | roll_rel | Expected label |
| --- | --- | --- | --- |
| Neutral | near0 | near0 | NEUTRAL |
| Bend wrist downward | about+1deg | about-14deg | FORWARD |
| Bend wrist upward | about+2deg | about+15..16deg | BACKWARD |
| Tilt wrist left | about-22deg | about-4deg | LEFT |
| Tilt wrist right | about+24deg | about-1deg | RIGHT |

Existing API semantics: forward_axis0=pitch,1=roll; the other axis is LEFT/RIGHT.
The two POSITIVE Kconfig booleans map to+1 when enabled and-1 when unset in
mpu6050_idf.c. Therefore f=-roll_rel and l=-pitch_rel. Positive f/l labels are
FORWARD/LEFT, negative f/l labels are BACKWARD/RIGHT. hg_state_t labels are
classifier enums, not packet command IDs; no enum is forwarded into hp_sample.

`firmware/esp32_hand/sdkconfig.d4_1c`:

```text
CONFIG_HAND_MPU6050_ENABLED=y
CONFIG_HAND_GESTURE_ENABLED=y
CONFIG_HAND_GESTURE_MAPPING_VERIFIED=y
CONFIG_HAND_GESTURE_FORWARD_AXIS=1
# CONFIG_HAND_GESTURE_FORWARD_POSITIVE is not set
# CONFIG_HAND_GESTURE_LEFT_POSITIVE is not set
CONFIG_HAND_GESTURE_ENTER_DEG=12
CONFIG_HAND_GESTURE_NEUTRAL_DEG=6
CONFIG_HAND_GESTURE_DWELL_MS=120
```

MAPPING_VERIFIED acknowledges the measured axis/sign mapping for this glove only;
it does not claim physical classification/accuracy or authorize motion. D4.1B's
original fragment remains UNVERIFIED with its original defaults. Do not change
global Kconfig defaults or the working D4.1B SDKCONFIG just to enable this test.
Calibration retains fix2 defaults:200ms settling, >=50 samples and >=1000ms window,
3000ms total attempt deadline, all existing pose/gyro/data-quality checks.

Both relative axes <=6deg: neutral candidate. Direction entry >=12deg; an already
stable same-sign direction may persist above6deg with unchanged dominance rules.
Each new candidate requires120ms dwell. Secondary axis must be <=6deg OR the
dominance gap >=10deg (existing rule); equal14/14deg diagonal is AMBIGUOUS.
INVALID/AMBIGUOUS clears the previous direction. Sensor errors require neutral
dwell before a direction can return; loss of calibration requires an explicit
calibration request/restart. Filtering adds latency beyond the120ms dwell.

## Build/configuration

The local opt-in build is `build/d4_1c`; its SDKCONFIG was made from a copy of the
working `build/d4_1b/sdkconfig`, replacing only the keys in sdkconfig.d4_1c. It keeps
the real RF peer/channel, console, RTOS and fix2 calibration settings. The disabled
baseline remains in `build/d4_1b_off`. Both directories are generated/ignored.

On a fresh checkout, copy a verified Hand SDKCONFIG into a **new** build directory
without overwriting it, then overlay the fragment's keys (including explicit
unset booleans), or set the same values in menuconfig. Merely adding a defaults
fragment does not override values already present in an SDKCONFIG. This fragment
has no peer identity; do not replace the working RF configuration with it.

From repository root:

```sh
. /home/kietnt/esp/esp-idf/export.sh
HAND="$PWD/firmware/esp32_hand"
OUT="$HAND/build/d4_1c"
idf.py -C "$HAND" -B "$OUT" -DSDKCONFIG="$OUT/sdkconfig" -DIDF_TARGET=esp32 reconfigure build
# Optional later threshold/mapping edits, same isolated configuration:
idf.py -C "$HAND" -B "$OUT" -DSDKCONFIG="$OUT/sdkconfig" menuconfig
```

Host verification command:

```sh
for suite in gesture mpu6050 hand espnow bridge protocol demo_runtime; do
    make -C tests/$suite test sanitize || exit 1
done
```

Actual results for this increment: all seven suites PASS normal and ASan/UBSan.
Gesture:16 groups/6155 checks per run, including all measured relative angles at
two synthetic neutral mounts, exact120ms dwell,12/6deg hysteresis/threshold noise,
diagonal, IO/NaN/fast/stale input, neutral recovery and loss/reacquisition of
calibration. These are host-generated gravity samples, not physical label tests.

Actual ESP-IDF5.4.1/esp32 `reconfigure build` results:

| Build | Actual config | Result | App binary |
| --- | --- | --- | --- |
| build/d4_1c | IMU/gesture ON, verified1/-1/-1 mapping,12/6deg,120ms | PASS |0xbb590 bytes,27% free |
| build/d4_1b_off | IMU/gesture OFF baseline | PASS |0xb4270 bytes,30% free |

Generated SDKCONFIG and sdkconfig.h were independently checked for the mapping;
fix2 calibration, RF peer/channel, console and RTOS settings were compared
unchanged. The ON ELF includes hg_update/imu_task; the OFF ELF has neither, while
both retain hp_sample/rl_send. Existing SDK Kconfig/CMake warnings remain.
Actual command output is under `/tmp/d4_1c/`: gesture.log and other suite logs,
build_on.log, build_off.log, build_evidence.json (ELF paths/SHA256).

## User-operated flash/monitor and remaining hardware test

No device command was executed by Codex. Use the verified Hand port, not Bridge:

```sh
. /home/kietnt/esp/esp-idf/export.sh
HAND="$PWD/firmware/esp32_hand"
OUT="$HAND/build/d4_1c"
PORT='/dev/serial/by-id/REPLACE_WITH_VERIFIED_HAND_PORT'
idf.py -C "$HAND" -B "$OUT" -DSDKCONFIG="$OUT/sdkconfig" -p "$PORT" -b 115200 flash
idf.py -C "$HAND" -B "$OUT" -DSDKCONFIG="$OUT/sdkconfig" -p "$PORT" monitor
```

Console115200; Ctrl+] exits. Keep motors disconnected. Use the exact glove
orientation measured above. Secure the sensor before startup and hold neutral
until cal=1 AND state=NEUTRAL; do not bend merely because2s elapsed. Check map=VERIFIED.

1. Hold neutral, then slowly downward, neutral, upward, neutral, left, neutral,
   right, neutral. Hold each intended pose~1s so filtering/dwell and rate-limited
   logs can settle. Repeat at least five cycles and save the full monitor output.
2. Match pitch_rel/roll_rel signs and the five label expectations in the table.
   FORWARD should appear near roll-14 with little pitch, not at the opposite sign.
   At NEUTRAL both axes should return near zero. Never calibrate in a bent pose.
3. Test held-direction hysteresis in6..12deg, neutral below6deg and jitter around
   entry. Test diagonal~14/14deg: expect AMBIGUOUS, no retained old direction.
4. Test a quick movement and sensor loss only with motors disconnected; INVALID
   must replace the direction. If the retained reference is valid, return to
   neutral and wait for dwell before testing a fresh direction. If cal=0 or a
   terminal calibration error occurred, deliberately restart/recalibrate while
   neutral. No automatic recalibration or motion restart is added.
5. If the other boards are running, verify existing neutral communication counters
   still progress. This is a separate hardware coexistence observation; build and
   host tests do not prove it. No gesture-derived REPORT/ARM/ACK should be added.

Illustrative format only, not a transcription of the user's board output:

```text
gesture: LOG_ONLY pitch_rel=1.0 roll_rel=-14.0 state=FORWARD reason=OK cal=1 need_neutral=0 map=VERIFIED ...
gesture: LOG_ONLY pitch_rel=2.0 roll_rel=16.0 state=BACKWARD reason=OK cal=1 need_neutral=0 map=VERIFIED ...
gesture: LOG_ONLY pitch_rel=-22.0 roll_rel=-4.0 state=LEFT reason=OK cal=1 need_neutral=0 map=VERIFIED ...
gesture: LOG_ONLY pitch_rel=24.0 roll_rel=-1.0 state=RIGHT reason=OK cal=1 need_neutral=0 map=VERIFIED ...
```

Limits: mapping applies only to the measured mounting. No yaw/fusion or dynamic
motion accuracy claim; absolute pitch still must remain within+/-60deg. Labels
can be INVALID during fast transitions, and the log rate can coalesce short
intermediate states.12deg entry is only~2deg below measured forward tilt, so
repeatability/noise margins must be assessed physically. No motor safety or
gesture-to-command integration PASS is claimed.
