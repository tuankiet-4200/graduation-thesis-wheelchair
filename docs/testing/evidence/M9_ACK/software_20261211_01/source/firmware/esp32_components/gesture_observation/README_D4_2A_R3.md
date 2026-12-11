# D4.2A-R3 — Hand to Bridge observation, NO-MOTOR

CONDITIONAL HARDWARE PASS: user-confirmed observation-only evidence recorded
2026-12-01; see the scope and limitations below. Codex did not flash the boards.
Branch feature/demo-runtime, based on checkpoint e0e3aa34150d. The checkpoint
includes the five previously uncommitted R2 codec/doc/test dependencies required
to build R3; their approved implementation was preserved during R3.
No STM32/M2/classifier/calibration changes. No UART observation forwarding.

## User-confirmed hardware evidence — conditional scope

The user confirmed these results for R3 observation-only with Bridge isolation
(FIX2), STM32 UART disconnected and no motor integration. No raw R3 serial monitor
capture was found in the repository during the checkpoint review. The table is a
record of user-confirmed measurements, not generated log output or a new test run
by Codex. Earlier software-only reports below remain historical verification.

| Test / measurement | User-confirmed result |
| --- | --- |
| Observation-only test duration | 60 seconds |
| Hand TX / OK | 200 / 199 |
| Bridge accepted | 214 |
| Malformed / stale / duplicate / reorder | 0 / 0 / 0 / 0 |
| Disconnect test Hand / Bridge accepted | 63 / 63 |
| Bridge availability after disconnect | 1 -> 0 |
| RF fault in disconnect test | 0 |
| UART forwarding in isolation | 0 |

Hand TX=200 and Bridge accepted=214 are retained exactly as reported. Without
aligned raw logs/boot and counter windows, they are not a packet-by-packet
delivery comparison; no delivery/loss percentage is inferred. Hand OK=199 does
not by itself establish what happened to the remaining submission.

Limitations: earlier runs experienced the unchanged50ms RF timeout; precise
hardware expiry at300ms has not been measured (only availability1->0 observed).
Long-term stability and full CONTROL-to-motor operation are unverified. This is
not a three-board observation/UART integration PASS or motion-safety approval.
FIX3 is deferred; the checkpoint makes no further runtime changes.

Checkpoint verification re-run on2026-12-01: all12 host suites (bridge_isolation,
protocol, hand, bridge, espnow, observation_rf, gesture, mpu6050, control,
demo_runtime, rx_commit, grant_link) PASS normal and ASan/UBSan using
`make -C tests/<suite> test sanitize`. ESP-IDF5.4.1/esp32 builds PASS for Hand
build/d4_2a_r3 and build/d4_1c; Bridge build/d4_2a_r3_isolation,
build/d4_2a_r3 and build/m42b. Existing SDK BT Kconfig visible-if warning remains.
Local verification output is under /tmp/d4_2a_r3_checkpoint/ and
/tmp/d4_2a_r3_checkpoint_*.log, excluded from Git. No new hardware test performed.

## Recovery and implementation

After the reported power loss the on-disk inventory was29 pending files:
19 tracked modifications +10 untracked files = R2 five + R3 twenty-four. This is
consistent with the earlier R3-only count; git diff --stat omits untracked files.
All R2 SHA256 values matched the pre-R3 manifest. Four incomplete target logs were
not counted as PASS; builds continued in the existing directories, without clean,
reset, recreation of source, or changes to peer/channel. This continuation added
an actual Hand-policy STOP-during-observation SDK-mock regression, completed
verification/documentation, and anchored the5Hz origin after driver submission
returns so preparation latency cannot compress send spacing. A failed optional
observation mailbox creation now disables only telemetry; IMU sampling still
starts, and publication checks the missing handle. This allocation-failure branch
was source-reviewed and target-compiled, not exercised by hardware fault injection.

Existing flow remains GRANT -> Hand neutral REPORT -> Bridge UART -> STM32.
The literal hp_sample neutral mock remains; IMU labels have no hp_input/motion
path. The new observation path is parallel and terminates at Bridge RAM/logs:

```text
IMU owner -> static latest snapshot -> Hand RF owner -> type05 ESP-NOW
 -> Bridge RF latest mailbox -> validated observation receiver -> logger/RAM
```

`RF_OBSERVATION_ENABLED` defaults OFF and depends on RF_POLICY_ENABLED. Only the
explicit sdkconfig.d4_2a_r3 fragments enable it. Hand rejects a build with this
flag but without real MPU6050+gesture configuration. Fragments contain no peer
identity; use copies of the working SDKCONFIG, overlay only fragment keys.

- Sampling task remains the sole owner of hand_gesture_t and calibration.
  mpu_observation_sample maps every HG enum explicitly to R2 wire values.
  xQueueOverwrite publishes a fixed snapshot; RF task xQueuePeek copies it with
  zero wait. No shared raw pointer or volatile-only cross-task synchronization.
- sample_ms is the actual acquisition timestamp immediately before the burst
  read. I2C failure publishes INVALID/no-sample/ageFFFF, never a fresh direction.
  Quality flags require calibration/mapping/neutral-ready. A stale publication
  or sample age>=100ms is dropped, not replayed. If the task sleeps during its
  existing1s I2C retry, telemetry may stop and Bridge becomes unavailable.
- Sender uses the existing Hand boot ID and a separate wrapping uint32 seq.
  It takes the latest snapshot only with a free RF slot after control selection.
  Attempts are >=200ms apart; go_attempt_end anchors the next opportunity after
  the nonblocking submission call returns. No catch-up, saved packet or retry.
- One physical RF TX remains in flight. Every TX event carries its captured
  CONTROL/OBSERVATION owner plus ticket. Owner mismatch/stale ticket fails closed.
  Only CONTROL calls hp_complete. Observation completion updates only observer
  counters. Buffer ownership lasts until the matching event or permanent fault.
- RF callback validates peer/destination/channel/length, then uses type05 only
  as a mailbox hint. It never CRC-parses or logs. Observation uses a separate
  static one-entry queue. Invalid type05 traffic cannot fill the8-event control
  FIFO. Full schema/CRC/observation ingress validation runs in the owner task.
- Bridge drains control first, starts its normal UART/control work, then takes
  at most one observation. rl_observation_event refuses service with control
  events pending. Observations never enter br_rf_receive or UART buffers.
- Receiver rejects duplicates/reordering by modular seq; it also rejects
  non-increasing source sample timestamps for present samples. Source age plus
  local RF queue residence must be<100ms; queue residence must be<20ms.
  No new accepted packet for300ms makes available=false. Invalid/no-sample may
  be a current observation but never OBS_READY. Duplicate traffic cannot refresh
  availability. Hand boot changes are separate observation sessions; four retired
  IDs reject recent old-session replay. Bridge reset clears this RAM history.

`g_bridge_observation_status` exposes packet, accepted/malformed/bad_peer/
duplicate/reordered/stale/retired/sessions, received_ms, known_age_ms, available.
known_age_ms is the estimate at reception, not a continuously refreshed sample
age. packet is historical when available=false. Logs are latest-only/best effort,
not a lossless event stream or application ACK. Hand log means RF submission;
Bridge log means a validated received observation.

## Limits and failure ownership

ESP-IDF5.4.1 send callback supplies peer MAC, not an application cookie. This
adapter relies on the SDK contract of one terminal callback for a submitted send
and permits no new send before consuming that callback. Already-tagged stale
events and duplicate callbacks with no pending send latch faults. At50ms timeout
the adapter remains faulted; no newer TX owner may start and a late callback
cannot make it reusable. There is no in-place reconnect/reset API; uncertain TX
ownership requires a board restart. MAC failure with an ordinary completion is
recorded without treating observation as a control completion. Arbitrary SDK
duplicate callbacks after a subsequent submission cannot be identified solely by
the MAC-only API; no guarantee beyond that SDK callback contract is claimed.

STOP/control selection has priority, but cannot preempt an already submitted RF
frame.50ms is a fault-detection limit, not measured RF latency or WCET. Physical
STOP/timing behavior still requires measurement. Sensor output has no motion
authority; existing physical RF/queue faults retain their fail-closed policy.
Local timestamps/age gates do not prove absolute end-to-end age on unsynchronized
clocks. CRC and the current unencrypted MAC allowlist are not cryptographic
authentication; retired-ID history is bounded and lost on reset.

## Verification and builds

Logs are local artifacts under /tmp/d4_2a_r3, not board measurements. Reproduce:

```sh
for suite in protocol hand bridge espnow observation_rf gesture mpu6050 control demo_runtime rx_commit grant_link; do
    make -C tests/$suite test sanitize || exit 1
done
```

The actual adapter is compiled with SDK mocks in tests/hand, both feature OFF
and ON. Cases include owner multiplexing, observation flood/mailbox overwrite,
control queue priority, stale owner, timeout/late callback, STOP during active
observation and original overflow/duplicate/send-error cases. tests/observation_rf
uses the real D4.1C classifier, mapper, codec and observation receiver plus the
existing Bridge core with a fake UART sink that checks type05 is never emitted.

Actual resumed results: all11 suites above PASS normal and ASan/UBSan. Protocol
legacy17/1,344,177 checks; R2 observation8/401,532; D4.1C gesture16/6155;
observation_rf6/254. Hand policy11 tests PASS plus14 actual-adapter SDK-mock
process scenarios per normal/sanitized run (five OFF, nine ON, including the new
STOP-during-observation case). control25/22132; rx_commit27/9746. Bridge forwarding,
ESP-NOW and Demo_Comm recovery/inhibit regressions also PASS. The final Hand
scenario log is hand_final.log; observation_rf_final.log includes submission-lag
cadence coverage. Other results use *_resume.log. These are software tests only.

Verified build directories (ESP-IDF5.4.1, esp32):

| Target | Observation | Build directory |
| --- | --- | --- |
| Hand | ON | firmware/esp32_hand/build/d4_2a_r3 |
| Hand baseline | OFF, D4.1C still logs | firmware/esp32_hand/build/d4_1c |
| Bridge | ON | firmware/esp32_bridge/build/d4_2a_r3 |
| Bridge baseline | OFF | firmware/esp32_bridge/build/m42b |

All four final builds PASS, with the existing SDK BT Kconfig visible-if warning.
App sizes respectively: Hand ON0xbbdd0, Hand OFF0xbb790, Bridge ON0xb9fe0,
Bridge OFF0xb9b30. Actual final command output: *_final_build.log; ELF paths and
SHA256: build_evidence.json in /tmp/d4_2a_r3. Generated SDKCONFIGs independently
confirm the feature ON/OFF selection, populated peer and unchanged peer/channel,
UART, RTOS and console configuration. No private MAC values are stored in the
fragments or this report. Target builds did not flash either ESP32.

From repository root, set APP to esp32_hand or esp32_bridge and OUT to the row:

```sh
. /home/kietnt/esp/esp-idf/export.sh
APP="$PWD/firmware/esp32_hand"
OUT="$APP/build/d4_2a_r3"
idf.py -C "$APP" -B "$OUT" -DSDKCONFIG="$OUT/sdkconfig" -DIDF_TARGET=esp32 build
```

On a fresh checkout first copy the verified SDKCONFIG to a new directory, overlay
the matching fragment's keys (including unset booleans), preserve actual peer,
channel and Bridge UART settings, then reconfigure build. Defaults fragments do
not overwrite keys already set in an existing SDKCONFIG.

## User-operated flash/monitor (not executed by Codex)

Set the two verified serial-by-id paths to the correct physical boards. Use two
terminals for monitors; Ctrl+] exits. UART console remains115200.

```sh
. /home/kietnt/esp/esp-idf/export.sh
HAND="$PWD/firmware/esp32_hand"
BRIDGE="$PWD/firmware/esp32_bridge"
HAND_PORT='/dev/serial/by-id/REPLACE_WITH_VERIFIED_HAND_PORT'
BRIDGE_PORT='/dev/serial/by-id/REPLACE_WITH_VERIFIED_BRIDGE_PORT'
idf.py -C "$HAND" -B "$HAND/build/d4_2a_r3" -DSDKCONFIG="$HAND/build/d4_2a_r3/sdkconfig" -p "$HAND_PORT" -b 115200 flash
idf.py -C "$BRIDGE" -B "$BRIDGE/build/d4_2a_r3" -DSDKCONFIG="$BRIDGE/build/d4_2a_r3/sdkconfig" -p "$BRIDGE_PORT" -b 115200 flash
# Monitor each in a separate terminal after exporting ESP-IDF:
idf.py -C "$HAND" -B "$HAND/build/d4_2a_r3" -DSDKCONFIG="$HAND/build/d4_2a_r3/sdkconfig" -p "$HAND_PORT" monitor
idf.py -C "$BRIDGE" -B "$BRIDGE/build/d4_2a_r3" -DSDKCONFIG="$BRIDGE/build/d4_2a_r3/sdkconfig" -p "$BRIDGE_PORT" monitor
```

## First hardware test, motors disconnected

Keep existing STM32 Demo_Comm firmware and hard inhibit; do not flash STM32.
Keep existing peer/channel, Bridge GPIO17 TX->PA3 RX, PA2 TX->GPIO16 RX and common
GND as previously verified. Hand MPU6050 remains GPIO21/22 with3.3V/common GND.

1. Record both new ESP32 build paths and boot logs. Hold the measured glove
   neutral until cal=1/NEUTRAL. Hand control log MUST still say NEUTRAL MOCK ONLY.
2. Hold each pose about1s: NEUTRAL, FORWARD, NEUTRAL, BACKWARD, NEUTRAL, LEFT,
   NEUTRAL, RIGHT. Match boot/seq/state/status/sample_ms across both monitors.
   Seq gaps are allowed; matched sequence data must agree. Both age estimates
   must meet their local rules, but RF delay is not measured by subtracting clocks.
3. Repeat five cycles, then diagonal/fast motion and disconnected sensor tests.
   Expect INVALID/AMBIGUOUS or loss of accepted observations; no old direction
   should remain current after300ms silence. Use available in Bridge debugger
   status if needed. No synthetic ready/calibration is generated after an error.
4. Reset Hand: new boot ID, new seq stream; Bridge records a new observation
   session. Reset Bridge: observer history clears. Loss/reconnect must never ARM
   the Hand or restore motion. A faulted RF adapter requires an explicit restart.
5. Verify original HELLO/PROBE/neutral REPORT counters still progress. On STM32
   inspect g_stm32_app_status.motor_output_inhibited=1, motor_enabled=0,
   left_setpoint=right_setpoint=0; no ARM/RUN generated. Check runtime time_faults
   and missed_deadlines. Observation is NOT expected in STM32 UART/RAM in R3.

Illustrative signatures only, not measured output:

```text
gesture_obs: HAND OBS_ONLY boot=... seq=7 state=FORWARD status=3 sample_ms=... age_ms=...
gesture_obs: BRIDGE OBS_ONLY boot=... seq=7 state=FORWARD status=3 sample_ms=... age_ms=... accepted=... dup/reorder/stale=... UART_FORWARD=0
```

R4 must explicitly design/validate STM32 observation routing and timing; R3 does
not authorize it. Motion requests, ARM/enable/ACK inputs, missions and motors are
separate future work. No three-board observation hardware PASS is asserted.

## Exact R3 changed-file inventory

R2 files are not included below and were preserved unchanged during R3.

```text
firmware/esp32_bridge/CMakeLists.txt
firmware/esp32_bridge/main/CMakeLists.txt
firmware/esp32_bridge/main/app_main.c
firmware/esp32_bridge/sdkconfig.d4_2a_r3
firmware/esp32_components/espnow_link/Kconfig
firmware/esp32_components/espnow_link/espnow_link.c
firmware/esp32_components/espnow_link/include/espnow_link.h
firmware/esp32_components/espnow_link/rf_tx.c
firmware/esp32_components/gesture_observation/CMakeLists.txt
firmware/esp32_components/gesture_observation/README_D4_2A_R3.md
firmware/esp32_components/gesture_observation/gesture_observation.c
firmware/esp32_components/gesture_observation/include/gesture_observation.h
firmware/esp32_hand/CMakeLists.txt
firmware/esp32_hand/components/mpu6050/CMakeLists.txt
firmware/esp32_hand/components/mpu6050/include/mpu_observation.h
firmware/esp32_hand/components/mpu6050/mpu6050_idf.c
firmware/esp32_hand/components/mpu6050/mpu_observation.c
firmware/esp32_hand/main/CMakeLists.txt
firmware/esp32_hand/main/app_main.c
firmware/esp32_hand/sdkconfig.d4_2a_r3
tests/hand/Makefile
tests/hand/idf_shim.h
tests/hand/test_idf.c
tests/observation_rf/Makefile
tests/observation_rf/test_observation_rf.c
```
