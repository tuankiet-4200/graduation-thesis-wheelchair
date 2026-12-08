# M7.2C-A VM-OFF evidence archive

08/12/2026 · M7.2C-A — **VM-OFF Hardware PASS**,limited to user-operated physical
STM32 PI logic with zero feedback and VM disconnected. Powered PI is not tested.

- `originals/`:722 original files,2,311,179bytes,from27 explicitly listed /tmp
  directories and one flash log;names/bytes preserved,temporary sources retained.
- `manifest.json`:absolute source provenance,archive paths,size and SHA-256 per file.
- `audit.json`:36 frozen frames,13 trace acquisitions,seven unique trials/522records,
  full PI arithmetic,timing,ACK/STOP and final stationary results.
- `preservation.json`:779 unchanged task-entry files,including483 firmware files
  and173 existing build artifacts. Four current-status documents may be updated.
- `verify_archive.py`:strictly offline parser/verifier. Archived CLI commands are
  data and are never executed. Default verifies archived bytes/JSON/coherency,
  source enum meanings and complete trace arithmetic against derived report.

Six auto-downloaded previous traces are kept byte-for-byte,despite duplicating
separately acquired traces.13 acquisitions/978 records include duplicates;
seven unique trials contain522 records.290 BIN files are original RAM evidence,
not firmware binaries;the local ignore exception is restricted to originals.

Reproduce from repository root:

```sh
python3 docs/testing/evidence/M7_2C_A_VM_OFF/verify_archive.py
python3 docs/testing/evidence/M7_2C_A_VM_OFF/verify_archive.py --originals --artifacts --preservation
```

`--originals` additionally compares original /tmp bytes. `--artifacts` reads existing
ELFs/BINs with local nm/objcopy only,no rebuild or hardware operation.
`--preservation` checks task-entry source,tests,metadata,historical evidence and
build hashes;it intentionally fails if a future implementation changes them.
`--write-report` is for initial derived report creation,not silent discrepancy repair.

[Verification report](../../M7_2C_A_VM_OFF_HARDWARE_VERIFICATION.md) distinguishes
logical PI,recorded state,operator static observations and untested powered control.
Next:separately reviewed M7.2C-B individual100ms powered trial;no simultaneous
powered authorization. No physical action or Git stage/commit/push in this audit.
