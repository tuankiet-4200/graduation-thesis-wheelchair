# M7.2A PI speed core — host only

```sh
make -C tests/pi_speed test
make -C tests/pi_speed sanitize
```

Pure C11 with only `SpeedControl/Inc` include path.20 cases include explicit numeric
reference values and100000 fixed-seed stress steps over independent controllers.
ASan/UBSan plus float-cast-overflow checks are enabled. Normal tests also verify
that all17 existing profile definitions, old runtime/estimator/bench C/H and `.ioc`
remain unchanged; no HAL coupling or SpeedControl entry is permitted in a runtime.

Gain values are synthetic test inputs, not tuned motor parameters. Tests do not
invoke STM32, ST-LINK, PWM or any movement authority. No optional plant simulation
or runtime integration is present. Existing fake-HAL/communication regressions
remain separate. LeakSanitizer is disabled here as in no-allocation motor suites;
existing regression leak-check settings are not changed.

[API/math/lifecycle/design/testing report](../../docs/testing/M7_2A_PI_CONTROLLER_CORE.md).
