# M9 V5 Safety safe-points — software-only evidence

**IMPLEMENTED / HOST TESTED / BUILT; V5 NOT FLASHED / NOT HARDWARE TESTED.**
[Report A–K](../../../M9_SAFETY_TIMING_SOFTWARE_CLOSEOUT.md).

- `baseline.json`: accepted V4 identities/source hashes, immutable first-deadline
  and derived3.303ms old age +2.392ms gap =5.695ms DWT; not per-phase attribution.
- `history_runtime.txt`, `origin_default.txt`, `cadence_change.txt`:5/5 initial
  runtime target predates WB; later nominal4/max5 engineering experiment.
- `disabled_path_equivalence.json`:15 preprocessed hot paths match V4 with
  feature OFF; no historical target rebuild or execution-time claim.
- `verification.json`, `logs/`: actual commands/exit codes/hashes,7 suites normal
  and ASan/UBSan, isolated V5 build, flags/symbols/layouts, preservation checks.
- `before_after.json`:16 timing runs; normal/sanitizer results equal.
 80/300µs per consumed byte is synthetic elapsed workload, not measured MCU cost.
  Long units, sustained obstruction and slow periodic dispatch remain fail-closed.
- `isolation_and_scope.json`: unchanged Runtime Foundation, main/HAL/IRQ/D2;
  host test globals not linked into V5.
- `source/`:205 exact final inputs. `artifacts/`: V5 ELF/BIN/map copies, identical
  to `firmware/stm32_controller/build/m9_timing/software_candidate_v5/`.
- `compile_commands.txt`:39 real C commands, feature1/slice32/-Os,WB excluded.
- `stack_usage/`: per-function static frames, not total dynamic/IRQ watermark.
- `host_timing_initial.txt`: exploratory PASS before final strengthened
  main/unmasked and real-application-service assertions; final log is authoritative.
- `manifest.json` / `verify.py`: offline integrity only; no build/device access.

Native diagnostic is192 bytes with phase/byte-offset/counter and first-deadline
breadcrumbs. Observed phase is detector location, not proof of origin. V5 uses
real Runtime dispatch only when due, not a fake Safety-anchor refresh.
