# D4.1A — MPU6050/GY-521 bring-up, logging only

User-confirmed sensor hardware bring-up is recorded below. Codex did not access
or flash boards. STM32, Bridge, M1/M2 and PROJECT_STATUS.md are unchanged. Hand
still calls hp_sample with fresh neutral STOP and no ARM; sensor data/errors have
no path to RF commands or motor authorization.

## Measured hardware evidence — user confirmed

ESP32-WROOM-32 with GY-521 MPU6050, SDA GPIO21, SCL GPIO22, VCC3.3V and common
GND; sensor address0x68. ESP-IDF5.4.1. The driver accepted WHO_AM_I and actual
accelerometer/gyroscope readings were obtained at approximately50Hz.

Reported stationary ranges (measured values, not the illustrative logs below):

| Axis | User-confirmed range |
| --- | --- |
| ax | 0.09 to 0.11 g |
| ay | 1.00 to 1.02 g |
| az | 0.14 to 0.15 g |
| gx | -0.9 to -0.6 dps |
| gy | 0.8 to 1.5 dps |
| gz | -0.1 to 0.2 dps |

This confirms sensor bring-up and approximate sampling rate in the reported
setup, not calibration accuracy or a measured worst-case timing bound. No raw
log, capture duration or flashed ELF hash was supplied. WHO_AM_I acceptance is
reported by the user; the literal0x68 in the example section remains illustrative.
Breakout pull-up values/rise times were not measured in this evidence.

**Not hardware verified:** ESP-NOW coexistence with the IMU task. Gesture
classification is not implemented. Motor and motion commands remain disabled;
no physical ARM/RUN, motor, encoder or safety-recovery acceptance is claimed.

## Configuration and isolation

- Inspected SDK: `/home/kietnt/esp/esp-idf`, ESP-IDF 5.4.1, target esp32.
- New `driver/i2c_master.h` / `esp_driver_i2c` API; no legacy driver mixed in.
- Opt-in `CONFIG_HAND_MPU6050_ENABLED`, default OFF. Fragment: sdkconfig.d4_1a.
- GPIO21=SDA, GPIO22=SCL, 100000Hz, 7-bit addresses 0x68 then 0x69.
  No existing Hand/RF source pin conflict was found. The tested connections are
  user-confirmed above; unrelated expansion-board attachments are not covered.
- Auto-select a free controller (`i2c_port=-1`), SDK-default interrupt priority.
  Internal pull-ups enabled as assistance; verify proper external pull-ups to
  3.3V and idle SDA/SCL levels. Do not assume a GY-521 has correct pull-ups.
- Task starts only after boot entropy collection ends, priority1, static4096-byte
  stack. Existing RF owner remains priority3. No I2C in RF/Wi-Fi callbacks.
- Application scheduling is nonblocking: synchronous I2C waits occur only in the
  dedicated sensor task, with finite 10ms API timeout parameters, never -1.
  These are SDK wait timeouts, not measured end-to-end WCET guarantees.
- Approximately 50Hz polling; 2Hz compact logs; no per-sample console output.
  Overrun resets the delay anchor instead of spinning through catch-up samples.
  There is no data-ready/FIFO synchronization or claim of exactly50 unique samples/s.
- Bus and both device handles allocate once at task startup. No application
  allocation/device creation in sampling or retry. Missing/disconnected sensors
  retry discovery/configuration after1s; bus setup/task failure logs and leaves RF
  running. Bus setup resource failure itself needs restart, not automatic retries.

## Portable API

`mpu6050_configure(m,io,address)` validates WHO_AM_I(0x75)==0x68, writes:

| Register | Value | Meaning |
| --- | --- | --- |
| PWR_MGMT_1 0x6B | 0x01 | SLEEP/CYCLE clear, PLL X-gyro reference |
| PWR_MGMT_2 0x6C | 0x00 | All measurement axes enabled |
| GYRO_CONFIG 0x1B | 0x00 | Self-test off, +/-250dps |
| ACCEL_CONFIG 0x1C | 0x00 | Self-test off, +/-2g |

All four values are read back; the IDF task allows100ms settling before samples.
WHO_AM_I remains0x68 even at address0x69: AD0 is not reflected in that register.
No RESET command, INT, XDA, XCL, DMP, auxiliary bus or gesture classifier is used.

`mpu6050_read(m,out)` reads14 bytes from0x3B using one repeated-start transaction.
`mpu6050_decode()` decodes signed big-endian accel, temperature (skipped for gyro
offsets) and gyro. Accel scale=16384LSB/g; gyro=131LSB/(degree/s). No calibration,
gravity subtraction, axis remapping or motion mapping. `mpu6050_check()` repeats
configuration readback before each2Hz measurement log to detect sleep/range reset.

I/O failure sets ready=false and sample.valid=false, clearing previous output.
Wrong identity/configuration is rejected. A 14-byte all-zero block is not alone
evidence of bad wiring/sleep: transport/config checks are separate. Frozen-but-
plausible sensor data or chip authenticity cannot be established by this module.
Error enum: 1=argument,2=I/O,3=identity,4=config,5=not-ready; native SDK error and
last register/value are included in error logs. One task owns the context.

Register reference: InvenSense RM-MPU-6000A-00 rev4, sections4.18,4.20,4.30,4.31,4.34
([manufacturer document mirror](https://www.electrokit.com/upload/product/41013/41013621/RM-MPU-60xxA_rev_4.pdf)).
[ESP-IDF5.4.1 I2C API](https://docs.espressif.com/projects/esp-idf/en/v5.4.1/esp32/api-reference/peripherals/i2c.html).

## Initial software verification

```sh
make -C tests/mpu6050 test sanitize
for suite in hand espnow bridge protocol demo_runtime; do
    make -C tests/$suite test sanitize || exit 1
done
```

All6 suites PASS normal + ASan/UBSan. MPU6050:7 tests,197210 checks/run;
all65536 signed patterns, fixed physical-unit vectors, both addresses, wrong WHO,
NULL/length errors, each initialization I/O failure, burst failure/reinit, sleep,
standby/range mismatch and dropped writes. These use fake register I/O, not boards.
Logs: `/tmp/mpu_d4_1a_czfij3l5/host_*.log`, host_summary.json.

Actual ESP32 Hand target builds (ESP-IDF5.4.1, Xtensa GCC14.2.0):

| Output directory | IMU | Result | App binary |
| --- | --- | --- | --- |
| build/d4_1a | ON | PASS | 0xb9de0 bytes;27% partition free |
| build/d4_1a_off | OFF | PASS | 0xb4270 bytes;30% partition free |

Both SDKCONFIGs were copies of the actual working build/m42b/sdkconfig, preserving
RF peer/channel, target, RTOS tick and console baud. No original SDKCONFIG was
overwritten. OFF ELF excludes imu_task/mpu6050_bringup_start/mpu6050_read and
i2c_new_master_bus; both ELFs retain hp_sample/rl_send. ON contains the sensor task.
Both builds reported the existing SDK Kconfig warning about unsupported
`visible if` on BTDM_CTRL_CONTROLLER_DEBUG_MODE_1 and a CMake deprecation warning
from the SDK's mbedtls CMakeLists.txt; no application compiler error.
Build commands/logs: `/tmp/d4_1a_build_summary.json`, `/tmp/d4_1a{,_off}_build.log`.

## Hardware-evidence checkpoint re-verification

Reviewed exactly11 D4.1A files. This checkpoint changed documentation only;
the existing driver/config/tests and neutral hp_sample input were preserved.
RF policy, ESP-NOW protocol, STM32, Bridge and PROJECT_STATUS.md are unchanged.

Reran `make -C tests/mpu6050 test sanitize`:7 tests /197210 checks per run PASS,
normal and ASan/UBSan. Also reran `make -C tests/hand test sanitize`:PASS, including
the mocked ESP-NOW adapter cases; these do not establish hardware coexistence.
Rebuilt Hand IMU-ON with the existing SDKCONFIG using the build command below:
PASS, app binary0xb9de0 bytes,27% partition free; SDKCONFIG was not changed.
Actual logs/command: `/tmp/d4_1a_checkpoint_du1f90l2/host_mpu6050.log`,
`host_hand.log`, `target_imu_on.log` and `target_summary.json`.
No flash or board operation was performed by Codex.

## User-operated build / flash / monitor

The two build directories already exist in this workspace. From repo root:

```sh
. /home/kietnt/esp/esp-idf/export.sh
HAND="$PWD/firmware/esp32_hand"
OUT="$HAND/build/d4_1a"
idf.py -C "$HAND" -B "$OUT" -DSDKCONFIG="$OUT/sdkconfig" -DIDF_TARGET=esp32 build

# Inspect ports and set the REAL Hand port, never the Bridge port.
ls -l /dev/serial/by-id/
PORT='/dev/serial/by-id/REPLACE_WITH_VERIFIED_HAND_PORT'
# Only the user runs the following device-changing command:
idf.py -C "$HAND" -B "$OUT" -DSDKCONFIG="$OUT/sdkconfig" -p "$PORT" flash
idf.py -C "$HAND" -B "$OUT" -DSDKCONFIG="$OUT/sdkconfig" -p "$PORT" monitor
```

Exit monitor with Ctrl+]. Console is the existing115200 baud. Do not use erase-flash
or set-target on the working configuration. On a new checkout, first copy a verified
working Hand SDKCONFIG into a new build directory (do not overwrite an existing
file), then use `menuconfig` with the same -C/-B/-DSDKCONFIG arguments and enable
"D4.1A Hand MPU6050 bring-up". Keep RF peer/channel and neutral policy unchanged.
The fragment sdkconfig.d4_1a enables only the sensor; it supplies no RF peer.
For baseline RF without IMU, use OUT="$HAND/build/d4_1a_off" and the same commands.

## Expected observations (illustrations, NOT measurements)

```text
I (...) mpu6050: addr=0x68 WHO_AM_I=0x68 awake, accel=2g gyro=250dps
I (...) mpu6050: addr=0x68 ax=0.00g ay=0.00g az=1.00g gx=0.0dps gy=0.0dps gz=0.0dps samples=25
```

Values depend on sensor orientation/bias. Stationary gravity magnitude is roughly
1g, not necessarily +1g on Z; rotate/tilt slowly to check the corresponding axes.
The sample counter should advance approximately25 between2Hz logs. This is not a
calibration or gesture acceptance criterion. RF logs/Grant/neutral reports should
continue; IMU samples cannot produce ARM/RUN commands. Motors remain disconnected.

| Symptom | Next physical check / interpretation |
| --- | --- |
| Probe ESP_ERR_NOT_FOUND at both addresses | NACK: check3.3V/GND, header GPIO numbers, swapped wires and AD0 strapping; not proof the chip is dead |
| ESP_ERR_TIMEOUT | Bus stuck/slow: inspect shorts, SDA/SCL idle levels and pull-ups to3.3V; a timeout does not identify sleep |
| ACK but init=3 / WHO differs from0x68 | Read responder identity: wrong device/variant or unreliable bus; do not accept0x69 as WHO |
| check=4, reg0x6B value0x40 | SLEEP/config reset detected; automatic configure should wake it again; investigate power/reset if repeated |
| check=4 at0x1B/0x1C/0x6C | Range/standby mismatch; scales are not trusted; no sample log until reconfigured |
| Values zero/stuck/noisy with valid identity/config | Check actual module supply, wiring, orientation and mounting; raw pattern alone is inconclusive |

Power off before rewiring. XDA/XCL/INT remain unused; AD0 is not driven by software.
Bring-up confirms the tested wiring, not pull-up values or electrical rise times.
Approximately50Hz sampling has user-confirmed hardware evidence above; precise
timing/jitter, reconnect behavior and RF coexistence still require further tests.
No calibration, classification, fresh ARM input or motor enable is part of D4.1A.
Bridge and STM32 safety/firmware remain unchanged.
