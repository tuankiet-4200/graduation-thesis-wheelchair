# Sensor Measurement Core - offline M8 preparation

Pure C core: `firmware/stm32_controller/SensorMeasurement/{Inc,Src}`. No HAL,
I2C, GPIO, allocation, obstacle policy, motion permission or firmware profile link.
This does not complete M8.1 hardware audit or M8.2 acquisition.

## Contract

- `sm_init`: mandatory sensor ID and timeout `1..2^31-1` ms; no defaults. Explicit
  init discards history and ordering, including after a sensor counter reset.
- `sm_update`: distance in integer mm, provider VALID/INVALID status, source error,
  sample ID and acquisition timestamp. All sensor IDs and distances representable
  by their integer types are allowed; zero distance is not an invalid sentinel.
  Real range/quality certification belongs to the future provider, not this core.
- `sm_read_error`: failed read without fabricating an acquisition/ID. SM_OK means
  recording succeeded. Only `sm_result_t.valid` certifies current usable data.
- `sm_get`: ages state without new acquisitions. `last_good` is historical;
  `good_fresh` can be true while `valid` is false after invalid input/read failure.
  No-good state is always NOT_READY; `latest_event` distinguishes initial,
  invalid, stale, malformed and read-error events. With history, current error
  takes precedence over stale in `state`; `good_fresh` still reports expiry.

Valid new sample -> VALID; invalid/read error/malformed -> unusable, preserving
last_good; age >= timeout -> unusable. Recovery needs a newer valid fresh sample.
Well-formed duplicate/out-of-order input cannot recover an error or refresh time.
Invalid/stale accepted measurements advance ordering watermarks, not last_good.
Same ID with different payload is still duplicate, never a corrected acquisition.

Unsigned modulo ordering: ID delta `1..2^31-1` is newer; zero is duplicate;
delta >= 2^31 is old/ambiguous. Acquisition timestamps may share a millisecond;
otherwise their delta must be <2^31. Samples must be delivered within <2^31 ms
of acquisition using the same clock as now. Clock calls must advance by <2^31 ms;
regression/exact-half-range latches a time fault until explicit init. No automatic
resynchronization. Service during outages; saturating age prevents an old sample
becoming fresh again after a full clock wrap. Violations spanning whole unseen
counter/clock cycles cannot be inferred from uint32 values alone.

Caller serializes the context; no interrupt/task synchronization is supplied.
Config/context fields are not caller-mutable after init. Mock is test-only,
one-shot/latest pending event; all time/data is synthetic. No event ages the core.

## Verification

```sh
make -C tests/sensor_measurement test sanitize
```

C11, `-Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror`; normal `-O2`,
sanitized `-O1 -fsanitize=address,undefined -fno-sanitize-recover=all`.
ASan leak checking is disabled, matching repository convention; the core allocates
no memory. Actual new-run compiler/commands/exit codes/output/source SHA256 are
saved locally in ignored `build/verification.json`.

2026-12-10 actual host results: **14 groups / 539 checks per mode PASS**.
Cases cover no sample, invalid/read errors with/without history, delayed/stale
delivery, duplicates/reorder/ambiguous deltas, exact expiry, sequence/time wraps,
multiple serviced clock cycles, saturated age, null/malformed input, zero/max
distance, config boundaries, independent sensor contexts and explicit reset.

Related regressions executed, normal and ASan+UBSan, all PASS:

| Suite | Checks per mode |
|---|---:|
| control | 25 cases / 22132 checks |
| observation_rf | 6 cases / 254 checks |
| encoder_speed core | 15468 checks |
| motion_monitor | 16 cases / 2600 checks |

Commands: `make -C tests/control test sanitize`,
`make -C tests/observation_rf test sanitize`, and
`PYTHONDONTWRITEBYTECODE=1 make -C tests/motion_monitor test sanitize`.
Encoder core: `make -C tests/encoder_speed build/core build/core_san`, then run
those two binaries with the repository ASAN_OPTIONS/UBSAN_OPTIONS. This deliberately
does not invoke the legacy encoder profile wrapper tied to old profile counts.
M7.4 checks additionally confirmed accepted profile/source isolation.

No target build, flash, hardware operation or hardware PASS. No VL53L0X driver,
obstacle FSM, Safety integration or M9 work. Electrical validation is still pending.
