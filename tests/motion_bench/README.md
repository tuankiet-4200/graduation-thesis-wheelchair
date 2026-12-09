# M7.3D integration host tests

Run from repository root:

```sh
make -B -C tests/motion_bench test
make -B -C tests/motion_bench sanitize
```

Seven fake-HAL builds exercise the integrated scheduler/output adapter with unchanged
MotionControl,speed and PI cores. The actual Powered default uses operator-reported
track0.120m/kind2/confirmed1/mask1/revision2;diameter43mm/CPR1400 remain nominal.
The legacy0.172m powered fixture remains host-only;logic0.172m remains synthetic.
Missing/synthetic/unconfirmed/invalid powered configurations are still rejected.
Both valid geometry alone and ARM without START keep outputs off. These tests do
not prove physical motion,loaded geometry calibration or hardware safety.
ASan/UBSan/float-cast-overflow apply to C; Python helper tests are offline mocks.
C-produced status/trace fixtures under ignored `build/` validate the cross-language ABI.
See [integration report](../../docs/testing/M7_3D_MOTION_BENCH_INTEGRATION.md) for exact
counts, source isolation, archived raw attempts and the hardware review gate.
No hardware operations occur in these targets.
