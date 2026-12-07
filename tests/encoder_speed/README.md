# M7.1B portable speed estimator and VM-OFF observation tests

```sh
make -C tests/encoder_speed test
make -C tests/encoder_speed sanitize
```

`test_speed.c`: independent numerical reference cases, analytic constant-rate
streams, jitter/rollover/reversal, configuration, timestamp wrap/order, invalid
producer/fault data, gap/stale/recovery, bounded capacity and int64/float limits.
`test_bench.c`: existing fake HAL, actual existing A32/B16 adapters/counter core,
10ms acquisition, RIGHT/A vs LEFT/B signs, frozen frames, init/fault/gap latches,
STBY-first disable, compares zero, no output release. No hardware access.
`test_decode.py`: 8 synthetic-frame/ELF-parser tests, no probe. `check_profile.py`:
unchanged old configurations/C/H/ioc, new source isolation and VM1 compile failure.

Actual results and design contracts:
[testing report](../../docs/testing/M7_1B_DUAL_WHEEL_SPEED_ESTIMATION.md).
All sanitizer targets retain AddressSanitizer/UndefinedBehaviorSanitizer; LeakSanitizer
is disabled in this focused suite as in existing motor tests. This does not change
leak-check settings in existing regression suites. Tests do not validate real RPM,
physical STOP, power safety or motor movement.
