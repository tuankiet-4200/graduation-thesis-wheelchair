# M7.3B+C — host-only implementation evidence

08/12/2026. Baseline branch feature/demo-runtime at
9294c9953d1175d6d5cd53c6bac09caa99a1455a. No target/probe/motor interaction.
Status: CODE/HOST VERIFIED and standalone Cortex-M4F COMPILE VERIFIED;
M7.3D/profile integration/hardware verification NOT STARTED.

- `test_results.json`: exact commands, exit codes, recorded attempts, latest
  normal/sanitizer results, printed check lists and flags. All three new and13
  existing suites PASS. Latest results count once; old development passes retained.
- `logs_manifest.json`, `logs/host/`: byte-preserved captured host logs.
  `logs/cortex_m4f/`: exact final compiler output, size/symbol/local-frame/layout
  inspection and toolchain version. No generated object/executable committed.
- `cortex_report.json`: four compile commands/exit0, object hashes/size,
  software-double helpers and static frames. No firmware link, runtime timing,
  WCET, measured peak stack or hardware PASS claimed.
- `source_manifest.json`: eight core files, eleven test/support/checker/README files
  and three current docs, SHA-256/size; no accepted M7.2 source/config changes.
- `artifact_manifest.json`:173 existing STM32 ELF/BIN/MAP/LIST identities unchanged.
- `preservation.json`:3158 entry files outside two authorized docs unchanged;
  IDE bytes/hash and index preservation. `M7_3A_APPROVED_BASELINE.md` is the exact
  original accepted A document, before the current implementation overlay.
- `.gitattributes`: exactly two manifested raw tool logs have individual blank-at-eol
  (objdump) or blank-at-eof (toolchain version) checks disabled. Their trailing
  whitespace/blank EOF bytes are preserved unchanged;
  no wildcard/global/source/test rule or EOL conversion is changed.
- `verification.json`: final status/policies/results/limitations. Configuration
  validation does not establish measured track, calibrated CPR or power readiness.

Read-only offline verification (does not build, test, stage or operate hardware):

```sh
python3 docs/testing/evidence/M7_3BC_MOTION_ODOMETRY_CORE/verify_archive.py --artifacts --preservation
```

Host commands are in the testing report and machine records. Sanitizers cover
compiled C; Python unittest/helper/interpreter are not ASan instrumented. Case
counts are grouped scenarios; printed checks are execution counts, not coverage.
Initial direct development compile caught misleading-indentation warnings in new
test formatting; fixed without weakening flags/assertions. Captured runs here
include subsequent passing iterations; do not claim an archived raw log of the
uncaptured initial direct invocation. No runtime/sanitizer failure in captured runs.

Default pivot contribution50% per ideal wheel travel and settling1000ms are
provisional software policies. Single-wheel/tiny-response completion is rejected,
but no full bounded startup/mismatch monitor is implemented. Synthetic Gen9-like
replay is not archived hardware evidence or diagnosis. M7.2 Gen9/root cause,
startup mismatch, Gen12 late discrepancy, source/load/ground/trajectory and
production-integration limitations remain. No ground-motion authorization.

[Implementation report](../../M7_3BC_MOTION_ODOMETRY_CORE.md).
