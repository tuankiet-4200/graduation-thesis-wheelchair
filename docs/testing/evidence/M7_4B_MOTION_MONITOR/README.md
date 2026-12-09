# M7.4B compact host evidence

**CODE / HOST / REPLAY VERIFIED; not Hardware PASS.** See
[report](../../M7_4B_MOTION_MONITOR_CORE.md) for API semantics and limitations.

From the repository root:

```sh
make -C tests/motion_monitor test sanitize replay replay-sanitize
python3 tests/motion_monitor/verify_evidence.py
```

`verification.json` records actual core test counts/compiler/host ABI and commands.
`replay.json` and `replay.csv` record actual compiled C decisions and parity against
all nine approved analysis configurations on26 original traces/2861 records.
`regressions.json` records eight existing suite commands, return codes and log hashes.
`logs/` contains textual test/build output only. These are official verification logs,
not disposable acquisition logs. `manifest.json` covers new sources/tests/docs and
this compact package; it excludes itself and ignored build products.

Original input data and M7.4A analysis are referenced by path/hash, not duplicated.
`replay.py --write-results` is an explicit regeneration option for B's replay outputs;
it does not update the reviewed manifest or alter historical evidence.
