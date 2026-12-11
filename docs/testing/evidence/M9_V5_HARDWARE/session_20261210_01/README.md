# V5 hardware-only evidence — 10–11/12/2026

**Test A FAIL: DWT Safety over-max; no TIMEBASE observed. Test B NOT RUN.**
[Closeout](../../../M9_V5_HARDWARE_CLOSEOUT.md).

- `preparation.json`: identities, operator authorization/safety, source baseline.
- `flash_stm32_v5.*`, `stm32_V5_readback.bin`, `readback_verification.json`:
  one verified flash/readback, exact accepted BIN SHA256.
- `boot_snapshot.*`, `test_A_01`…`07.*`, `final_stop_snapshot.*`: raw/decoded
  live HOTPLUG reads, actual commands, UTC and non-atomic observation limits.
- `test_A_result.json`: automatic stop on first observed DWT over-max; not TIMEBASE.
- `serial/`: full raw/text/UTC JSONL and closed-capture metadata for Hand/Bridge.
- `timeline.csv`, `timing_assessment.json`, `serial_analysis.json`, `summary.json`:
  derived comparisons, transient INVALID/ACCEL and Bridge programming-time reset.
- `preserve_*.txt`/`.command.json`, `preservation.json`: offline old-archive and
  current205-source/2029-protected-file hash checks.
- `reproduction/`: exact scripts used; includes hardware commands. **Do not replay
  those scripts without separate authorization.** No source edits/builds here.
- `git_status_before.txt`, `git_status_after.txt`: working tree provenance; empty index.

Only the following command is offline and does not access devices:

```sh
python3 docs/testing/evidence/M9_V5_HARDWARE/session_20261210_01/verify.py
```

Manifest seals every session file except itself. Session folder retains start date;
UTC17:00 on10/12 is local00:00 on11/12. Firmware tick and host timestamps are
different clock domains. No continuous MCU/electrical trace or causal IRQ attribution.
