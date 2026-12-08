# M7.2B PI bench host integration

Run from repository root:

```sh
make -C tests/pi_bench test
make -C tests/pi_bench sanitize
```

VM0:21611 checks; fakeVM1:17319 checks per normal/sanitized target;16 offline Python
helper/decoder tests. GCC Werror; ASan,UBSan,float-cast-overflow enabled. No heap
allocation in firmware; LSan disabled for these bench targets. All fake HAL/
synthetic counts are software-only evidence, not physical actuation or PI tuning.

Real accepted PI core, estimator, wrap-safe counters, both HAL adapters and old
dual motor hardware initialization are linked. New supervisor/driver executes
against fake registers. `test_bench.c` exports deterministic536-byte frozen frames
and bounded trace fixtures into ignored `build/`; Python checks actual C wire
layout/JSON, all six commands, gates, coherent captures/trace, prior-evidence
preservation and shared lock with mocked transport. No CLI/probe/hardware access.

`check_profile.py` uses captured17 original configuration hashes and all accepted
firmware C/H/ioc hashes (including intentionally uncommitted M7.2A). It checks
power-identity mismatch rejection and isolation of both new profiles. The shared
fake HAL adds CR1/UDIS; this fixture models register writes only, not timer edges,
atomic physical updates, latency or electrical/mechanical safety.

Coverage: boot/stale mailbox, all six directions and inactive wheel, independent
effort, enable once, STBY lifecycle, global fault shutdown with no partial pair,
STOP while armed/running/disabled, no fault restart, fresh stationary rearm,
20/25/50/51ms,wrap/deadlines, both encoder/estimator paths and sample age/generation,
lease/target/duration/sequence rejection, full4s+500ms recorder/no drop, events,
publication/coasting and injected overflow without overwrite. Optional plant
simulation is not included.

[Design/ABI/results](../../docs/testing/M7_2B_PI_BENCH.md) and
[future hardware runbook](../../docs/testing/M7_2B_PI_HARDWARE_RUNBOOK.md).
