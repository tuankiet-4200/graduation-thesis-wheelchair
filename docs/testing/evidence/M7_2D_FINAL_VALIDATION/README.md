# M7.2D final validation evidence

08/12/2026 · M7.2 Conditional Hardware PASS(single/dual unloaded PI only),checkpoint
pending commit at staged review. Known startup failure and ground gate retained.

- `host_results.json`,128 exact `logs/` files and `logs_manifest.json`:30 suites,
  normal+ASan/UBSan targets;PI also float-cast-overflow. Environment failures and
  successful unchanged reruns are retained.55 accepted M7.2A logs resolve58 references.
- `build_report.json`,`build_command.json`,`build_exit.json`:19 isolated builds,
  17 old+2 tested M7.2 loadable image comparisons,PI symbol isolation,sizes/hashes.
- `protected_artifact_manifest.json`,`prior_hardware_identity.json`:72 byte-identical
  ELF/BIN backup/source records,including known M6/M7.1/M7.2 tested artifacts.
  Actual protected copies remain outside Git at listed local paths;do not delete them.
- `evidence_integrity.json`:M7.1 and A/B/C-A/C-B/C-C verifier results,including
  unavailable M7.1A /tmp duplicate comparison versus intact862-original archive.
- `preservation.json`,`historical_reports_manifest.json`:3174 unchanged entry files
  except five current docs;six historical phase/runbook reports unchanged.
- `ignore_policy.json`:two new scoped668-path exceptions and negative-control proof.
- `checkpoint_include_paths.txt`,`checkpoint_exclude_paths.txt`,`staged_review.json`:
  exact controlled-stage proposal/results,no IDE or generic build output included.
- `verification.json`:machine-readable milestone/checkpoint status.
- `whitespace_policy.json` and `whitespace_check.initial.txt`: initial cached check
  reported 1434 blank-at-eol/EOF warnings in 1083 original evidence files. Exact
  manifest-hashed paths plus this byte-exact diagnostic output have scoped attributes; source/tests/authored docs retain
  default checks. Raw evidence bytes are unchanged. This additional check output
  is separate from the 128 files under `logs/`.

Offline proof(no hardware/build operations):

```sh
python3 docs/testing/evidence/M7_2D_FINAL_VALIDATION/verify_final.py --protected
python3 docs/testing/evidence/M7_2D_FINAL_VALIDATION/verify_final.py --protected --staged
```

`--protected` checks backup files at local paths as well as working artifacts.
`--staged` independently compares exact allowlist to index paths and every staged
blob byte to worktree,then runs cached/working whitespace checks. It never stages
or commits. Python assertion/check totals are reported as printed executions,not
unique coverage;Python code is not claimed ASan-instrumented.

[Final report](../../M7_2D_FINAL_VALIDATION.md). No new hardware acquisition,flash,
commands,tuning,production change,M7.3/M7.4,commit or push. Gen9 failure andgen12
late B672→670 remain original evidence and pending limitations.
