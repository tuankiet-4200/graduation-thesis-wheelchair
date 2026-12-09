# M7.4E — verified compact hardware checkpoint

**Conditional Hardware PASS: Motion Monitoring & Fault Handling; Motor Startup
Reliability Blocker Open.** [Primary closeout](../../M7_4_MOTION_MONITOR_CLOSEOUT.md).
No powered pivot completion, loaded/ground or startup reliability acceptance.

```sh
python3 docs/testing/evidence/M7_4E_CLOSEOUT/verify.py
python3 docs/testing/evidence/M7_4E_CLOSEOUT/verify.py --local
```

Default independently decodes8 unique raw traces/585 records and69 frozen frames,
compares original decoded JSON/helper CSV, checks publication/cookie proofs, global
safe-off/latches,4+1 CLEARs/three STOP-blocked clears, all ACKs and numerical results,
then reproduces all derived CSV/JSON. No hardware/build/Git commands. `--local`
also hashes all1554 files/6125712bytes in the durable original archive and checks
canonical payloads against acquisition sources. Exact paths/manifest digest in
sources.json. `--write-derived` writes only verification.json and three derived CSVs;
manifest renewal is separate and requires review. Preserve any failed/partial data.

- `traces/`: eight original BIN payloads renamed `.raw`, byte-identical original
  decoded JSON and helper CSV.21 archived trace copies deduplicated by SHA-256.
- `snapshots/`:69 unique528-byte frozen payloads. Original JSON/full CLI read data
  remain local, with identity mappings and coherent before/after counter reads.
- `logs/`: selected original acquisition logs needed for coherence, command writes
  and flash provenance. Logs are preserved verbatim, not disposable runtime output.
- `artifacts/`: exactly one tested ELF/BIN pair per profile; narrowly scoped ignore
  exceptions retain these four artifacts, not general build directories/caches.
- `artifact_verification.json`: actual offline ELF symbol/profile/geometry inspection
  and exact ELF-to-BIN extraction equality; no new flash/readback.
- `timeseries.csv`:585 original-grid rows; failed motion and post-off tails retained.
- `trial_metrics.csv`:eight trial summaries; `active_duration_ms` is time to software
  termination, not mechanical motion/stopping time.
- `snapshot_timeline.csv`:69 before/active/latch/recovery/ACK/final frames; separate
  stages/boot sessions. See closeout for six thesis plot field mappings.
- `operator_account_original.txt`: supplied task/observations, original bytes;
  physical motor observations, STBY meter reading and fuse installation are operator
  reports and are not invented from register flags.
- `regression/`, `regressions.json`: actual offline results including the obsolete
  PI21-profile wrapper failure and successful direct normal/sanitized PI units.
- `historical_checkers/`: exact pre-E M74 checker bytes, matching B/CD source
  manifests. Current checkers retain all21 accepted profiles and pin M7.3 baseline
  so checkpoint HEAD movement cannot silently change their baseline.

.gitignore/.gitattributes exceptions are package-local, limited to these approved
artifacts/original log/CSV/raw paths. Source/tests retain default whitespace checks.
No blanket log/JSON/BIN ignore and no historical evidence rewriting.
