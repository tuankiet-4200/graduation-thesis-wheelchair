# M7.2C-C powered dual-motor archive

08/12/2026 · Conditional Hardware PASS — dual unloaded PI with known intermittent
startup limitation. Gen9 dual startup FAIL is preserved;no reliability/ground claim.

`originals/`:812 files,3,303,404bytes,26 source directories plus8860-byte auxiliary
analysis helper.811 hardware files3,294,544bytes;helper preserved,not executed as
truth. `manifest.json` has exact original paths,size,SHA,all copies compared to /tmp.
No original or temporary evidence deleted. `audit.json` records all754 unique C-C
records/eight trials,41 frozen snapshots and independent PI/metrics/STOP findings.

15 acquisitions contain eight C-C unique traces plus prior C-B gen7 and six
duplicates.1458 acquired records include822 unique records of which754 are C-C.
Gen11's51records recovered as next-run `previous_trace.bin` with original JSON,
CLI header/payload/header publication files. No invented standalone acquisition.
Gen12 tailB672 versus later frozenB670 is retained with timestamps and unknown
cause. Read the report before interpreting counts or classifying a trial.

```sh
python3 docs/testing/evidence/M7_2C_C_POWERED_DUAL/verify_archive.py
python3 docs/testing/evidence/M7_2C_C_POWERED_DUAL/verify_archive.py --originals --artifacts --preservation
```

Verifier is offline;archived CLI commands are parsed only. Local nm/objcopy inspect
existing artifacts with --artifacts,no build/probe. --preservation checks2349 entry
files except five allowed current documents. --write-report is derived report
creation only,not discrepancy repair. Existing C-B math/codec helpers are imported
read-only;bytecode writes disabled in verifier. Auxiliary dual analysis is not run.

No `.gitignore` changed.330 original RAM BINs are currently hidden by root `*.bin`,
but present,manifested and verified. Combined C-B/C-C668 hidden originals must be
included by reviewed exact-path handling when a checkpoint is explicitly authorized.
The new allowlist covers failures,duplicates and all originals,not just successes.
Preserve exact tested ELF/BINs in ignored build output folders;do not clean them.

[Hardware report](../../M7_2C_C_POWERED_DUAL_MOTOR_VERIFICATION.md) ·
[Refreshed Git audit](../../M7_2_GIT_HYGIENE_AUDIT.md). No source/gain/config edits,
hardware access,delete/clean/revert/stage/commit/push. Review before M7.2D.
