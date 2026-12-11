# D4.2A-R3-FIX2 — ESP-NOW observation isolation

Branch feature/demo-runtime. Initial FIX2 verification was source/host/build only.
Subsequent user-confirmed results are CONDITIONAL HARDWARE PASS for observation
isolation; see [R3 evidence and limitations](../esp32_components/gesture_observation/README_D4_2A_R3.md).
Codex did not flash/reset boards. Motor hardware remains outside this test.

## Confirmed reset path and remaining uncertainty

bridge_core.h defines fault3=BR_FAULT_UART_ERROR. bridge_uart_idf.c raises it on
UART_BREAK/FRAME_ERR/PARITY_ERR, unexpected driver events or failed buffer/read
APIs. br_fault clears online and epoch, discards pending control data and increments
recovery_requested once. app_main sees offline, closes UART, delays1000ms and calls
esp_restart. This is the only explicit restart/reset call in the Bridge/shared RF
application sources. Initialization hold paths do not restart. SDK panic/watchdog
resets are distinct mechanisms, not required to explain the supplied fault3 logs.

The reported online0/fault3/driver_error1/recovery_request1 and SW_CPU_RESET match
this path. The exact UART event/electrical cause is not established: a floating
disconnected RX is a hypothesis. Simply receiving no STM32 reply is not itself
the driver error; a correctly idle disconnected UART need not reset.

Original R3 ON selects RF policy and observation, but still builds the UART/control
entry point. It expects the existing UART bench environment. It was not a standalone
RF observer profile. ESP-IDF5.4.1 esp_now.h defines ESP_NOW_SEND_SUCCESS=0 and
ESP_NOW_SEND_FAIL=1. Hand cb_result1 means MAC send failure, not a schema rejection
by Bridge or STM32. MAC-failure callbacks at50/54/84ms reach/exceed the unchanged50ms
local timeout. Poll gaps2..3ms and drop/bad0 make owner queue starvation less supported
than in FIX1. Bridge restarts plausibly interrupt RF availability, but no claim that
every Hand timeout was caused by a restart is made before the isolation hardware run.

## Explicit profile

CONFIG_BRIDGE_OBSERVATION_ISOLATION defaults OFF and requires RF_POLICY_ENABLED,
RF_OBSERVATION_ENABLED, and bench echo OFF. main/CMakeLists selects one entry point:

- OFF: existing app_main.c + bridge_uart_idf.c + bridge_boot_id.c, unchanged.
- ON: app_observation_only.c only. No UART2 initialization, Bridge control core,
  local HELLO/GRANT generation, REPORT forwarding, RF application TX or restart.

Isolation calls the existing rl_init/rl_poll/rl_event/rl_observation_event and
go_receive/go_poll. Up to8 control FIFO events are drained/dropped per iteration;
at most one latest observation is validated. Callback paths, schema, CRC, queue-age,
boot/session, sequence,300ms stale handling and FIX1 diagnostics are reused unchanged.
The owner yields1 tick each loop; an existing-pattern static logger task publishes
~1Hz value snapshots through a static single-slot queue. RF integrity faults remain
latched and do not trigger an in-place reset; old observation data ages normally.

No Bridge boot ID is needed because this profile sends no application packets and
creates no control session. Wi-Fi still performs its normal MAC/ESP-NOW operation,
including peer acknowledgements; APP_TX=DISABLED does NOT disable radio MAC ACKs.
UART0 console remains usable. No UART2 pins, baud or other hardware settings change.
Hand is unchanged: real gesture observation plus NEUTRAL MOCK ONLY. In this bench
profile it receives no GRANT; locked/blocked control status is expected and does not
mean observation is authorized motion. No ACK/ARM/RUN source is introduced.

Files changed for FIX2 only:

- firmware/esp32_bridge/main/CMakeLists.txt
- firmware/esp32_bridge/main/Kconfig.projbuild
- firmware/esp32_bridge/main/app_observation_only.c (new)
- firmware/esp32_bridge/sdkconfig.d4_2a_r3_isolation (new)
- tests/bridge_isolation/{Makefile,check_sources.cmake,idf_shim.h,test_app.c} (new)
- this README (new)

## Actual software verification

```sh
for suite in bridge_isolation protocol hand bridge espnow observation_rf gesture mpu6050 control demo_runtime rx_commit grant_link; do
    make -C tests/$suite test sanitize || exit 1
done
```

All12 suites PASS normal and ASan/UBSan. New tests compile/run the actual isolation
and production app entry points with the actual RF adapter/observer and SDK/time
mocks. Production additionally uses the actual Bridge core with mock UART driver.
Isolation links no UART/control driver implementation: an accidental call would
fail the host link. Script-mode CMake checks the actual ON/OFF source selector.

```text
RESULT: Bridge isolation=ON scenario=stream PASS, 300889 checks (SDK/time mocked, no hardware)
RESULT: Bridge isolation=ON scenario=overflow PASS, 210104 checks (SDK/time mocked, no hardware)
RESULT: Bridge isolation=OFF scenario=normal PASS, 330385 checks (SDK/time mocked, no hardware)
RESULT: Bridge isolation=OFF scenario=uart_error PASS, 102 checks (SDK/time mocked, no hardware)
```

Both normal/sanitized runs produce these outputs. ON covers30 seconds of simulated
time, seven states, duplicate/reorder/CRC rejection, Hand reboot/retired session,
silence expiry, periodic log publication, control GRANT/STOP/REPORT/ARM drops, zero
application TX and zero resets. Overflow remains faulted without auto-restart.
OFF confirms normal HELLO progress and fault3 -> offline -> restart exactly1000ms
after a mock UART error. Simulated time does not measure real FreeRTOS/RF latency.

ESP-IDF5.4.1/esp32 builds PASS: Hand R3 unchanged, Bridge R3 production isolation
OFF, Bridge R3 isolation ON. App sizes0xbc2f0/0xba5c0/0xb3420 respectively. Existing
BT Kconfig visible-if warning remains. Actual logs: /tmp/d4_2a_r3_fix2/*build.log.
Isolation ELF nm check: app_main/go_receive/go_poll/rl_init and observation status
present; br_init/br_poll/br_rf_receive/br_take_grant/bridge_uart_init/
bridge_uart_rx_service/bridge_boot_id/rl_send/rl_send_observation absent. Production
ELF retains UART/control entry points. This is source/build evidence, not hardware.

## Absolute build and SDKCONFIG paths

The isolation SDKCONFIG was copied from the existing working Bridge R3 SDKCONFIG,
preserving the actual peer/channel and all unrelated settings, then only the
isolation selector was enabled. Checked-in fragments contain no private MAC.
SDKCONFIG_DEFAULTS alone does not override an existing SDKCONFIG. For first setup
only, if this ignored build configuration is absent:

```sh
python3 - <<'PY'
from pathlib import Path
base=Path('/home/kietnt/Projects/graduation-thesis-wheelchair/firmware/esp32_bridge/build/d4_2a_r3/sdkconfig')
dst=Path('/home/kietnt/Projects/graduation-thesis-wheelchair/firmware/esp32_bridge/build/d4_2a_r3_isolation/sdkconfig')
if not dst.exists():
    text=base.read_text()
    assert 'CONFIG_RF_POLICY_ENABLED=y' in text and 'CONFIG_RF_OBSERVATION_ENABLED=y' in text
    lines=[s for s in text.splitlines() if not s.startswith(('CONFIG_BRIDGE_OBSERVATION_ISOLATION=', '# CONFIG_BRIDGE_OBSERVATION_ISOLATION '))]
    dst.parent.mkdir(parents=True,exist_ok=True)
    dst.write_text('\n'.join(lines)+'\nCONFIG_BRIDGE_OBSERVATION_ISOLATION=y\n')
assert 'CONFIG_BRIDGE_OBSERVATION_ISOLATION=y' in dst.read_text()
PY
```

Build commands (already executed; no flashing):

```sh
. /home/kietnt/esp/esp-idf/export.sh
idf.py -C /home/kietnt/Projects/graduation-thesis-wheelchair/firmware/esp32_bridge -B /home/kietnt/Projects/graduation-thesis-wheelchair/firmware/esp32_bridge/build/d4_2a_r3_isolation -DSDKCONFIG=/home/kietnt/Projects/graduation-thesis-wheelchair/firmware/esp32_bridge/build/d4_2a_r3_isolation/sdkconfig -DIDF_TARGET=esp32 build
idf.py -C /home/kietnt/Projects/graduation-thesis-wheelchair/firmware/esp32_hand -B /home/kietnt/Projects/graduation-thesis-wheelchair/firmware/esp32_hand/build/d4_2a_r3 -DSDKCONFIG=/home/kietnt/Projects/graduation-thesis-wheelchair/firmware/esp32_hand/build/d4_2a_r3/sdkconfig -DIDF_TARGET=esp32 build
# Production Bridge check, isolation OFF:
idf.py -C /home/kietnt/Projects/graduation-thesis-wheelchair/firmware/esp32_bridge -B /home/kietnt/Projects/graduation-thesis-wheelchair/firmware/esp32_bridge/build/d4_2a_r3 -DSDKCONFIG=/home/kietnt/Projects/graduation-thesis-wheelchair/firmware/esp32_bridge/build/d4_2a_r3/sdkconfig -DIDF_TARGET=esp32 build
```

Isolation ELF (same basename, different absolute directory):
/home/kietnt/Projects/graduation-thesis-wheelchair/firmware/esp32_bridge/build/d4_2a_r3_isolation/wheelchair_bridge_m4_1.elf

## User-operated flash/monitor and30-second hardware criteria

Not executed by Codex. Substitute only verified serial ports. Commands keep the
absolute project/build/SDKCONFIG paths, so the monitor uses the correct ELF.

```sh
. /home/kietnt/esp/esp-idf/export.sh
BRIDGE_PORT='/dev/serial/by-id/REPLACE_WITH_VERIFIED_BRIDGE_PORT'
HAND_PORT='/dev/serial/by-id/REPLACE_WITH_VERIFIED_HAND_PORT'
idf.py -C /home/kietnt/Projects/graduation-thesis-wheelchair/firmware/esp32_bridge -B /home/kietnt/Projects/graduation-thesis-wheelchair/firmware/esp32_bridge/build/d4_2a_r3_isolation -DSDKCONFIG=/home/kietnt/Projects/graduation-thesis-wheelchair/firmware/esp32_bridge/build/d4_2a_r3_isolation/sdkconfig -p "$BRIDGE_PORT" -b 115200 flash
# Hand remains FIX1/R3; flash only if not already running that image:
idf.py -C /home/kietnt/Projects/graduation-thesis-wheelchair/firmware/esp32_hand -B /home/kietnt/Projects/graduation-thesis-wheelchair/firmware/esp32_hand/build/d4_2a_r3 -DSDKCONFIG=/home/kietnt/Projects/graduation-thesis-wheelchair/firmware/esp32_hand/build/d4_2a_r3/sdkconfig -p "$HAND_PORT" -b 115200 flash
# Two separate terminals:
idf.py -C /home/kietnt/Projects/graduation-thesis-wheelchair/firmware/esp32_bridge -B /home/kietnt/Projects/graduation-thesis-wheelchair/firmware/esp32_bridge/build/d4_2a_r3_isolation -DSDKCONFIG=/home/kietnt/Projects/graduation-thesis-wheelchair/firmware/esp32_bridge/build/d4_2a_r3_isolation/sdkconfig -p "$BRIDGE_PORT" monitor -b 115200
idf.py -C /home/kietnt/Projects/graduation-thesis-wheelchair/firmware/esp32_hand -B /home/kietnt/Projects/graduation-thesis-wheelchair/firmware/esp32_hand/build/d4_2a_r3 -DSDKCONFIG=/home/kietnt/Projects/graduation-thesis-wheelchair/firmware/esp32_hand/build/d4_2a_r3/sdkconfig -p "$HAND_PORT" monitor -b 115200
```

Leave STM32 UART disconnected and motors absent. Start Bridge first; verify
MODE=OBSERVATION_ISOLATION, UART=OFF, CONTROL=DROP, APP_TX=DISABLED. Open Hand
monitor with its existing neutral/gesture firmware. Capture both for>=30 seconds.
Expected signatures (not actual board output):

```text
bridge_obs: ISOLATION uptime_ms=... RF ready/fault=1/0 ... UART=OFF APP_TX=DISABLED NO-MOTOR
gesture_obs: BRIDGE OBS_RX accepted/malformed/stale/duplicate/reorder=... available=1 ... UART_FORWARD=0
gesture_obs: BRIDGE OBS_ONLY boot=... seq=... state=... ... UART_FORWARD=0
```

PASS requires uptime>=30000 without repeated boot/reset, periodic counters, valid
accepted packets progressing with matching Hand boot/seq/state and no new Hand RF
timeout/ownership fault. Hold each pose>=2s to see it in1Hz summaries; logs are not
lossless. Stop Hand: Bridge available must become0 after>=300ms since last accepted
packet; old packet remains historical. Restart Hand: a new observation session is
accepted without control authorization. RF application sends stay0 at Bridge.

Read g_bridge_isolation_uptime_ms, g_bridge_isolation_control_dropped,
g_bridge_observation_status, g_rf_link_status. g_bridge_status is intentionally
absent in this image. Preserve any FIRST_TIMEOUT plus live late-callback logs if
Hand still faults; isolation does not guarantee an RF latency bound below50ms.
The disconnected-UART electrical issue and three-board production stability remain
outside this isolated test; returning to production restores the original UART
fault/reset policy. No motion/control integration or STM32 telemetry forwarding
is demonstrated by an isolation PASS.
