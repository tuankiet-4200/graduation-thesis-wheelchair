# M7.1C-B powered speed bench — host only

```sh
make -C tests/powered_speed test sanitize
python3 docs/testing/evidence/M7_1C_A_STATIONARY/verify.py
```

The fake-HAL integration executes the unchanged M7.1A calibration engine with the
unchanged M7.1B estimator: four individual electrical directions, normalized RPM
signs, inactive wheel, stationary input, continued counts/coasting after STOP,
window settling, gap/fault invalidity, deadlines/lease/duty bounds, frozen frames,
trace recording/completion/capacity/drop semantics and no startup/restart motion.
Direct estimator stale handling is also checked. No motor, encoder or ST-LINK is
accessed. `test_helper.py` uses synthetic SWD/file data; transport is never invoked.
`check_profile.py` compares all16 pre-existing configuration nodes and source hashes
with `baseline.json` captured before this task, including uncommitted M7.1B code.
ASan/UBSan uses the same leak-check policy as existing motor tests.

Actual results, ABI, helper usage, artifacts and future physical procedure:
[bench report](../../docs/testing/M7_1C_B_POWERED_WHEEL_SPEED_BENCH.md).
