# M7.2C-B powered single-motor evidence

08/12/2026 · Conditional Hardware PASS(single-motor closed-loop PI,unloaded bench).
Not simultaneous/loaded/ground motion or full M7.2 Hardware PASS.

`originals/` preserves27 source directories+flash log+optional analysis helper:
827 files,4,175,066bytes.826 hardware evidence files(4,167,230bytes) plus one
7836-byte auxiliary script,not executed as audit truth. Source /tmp files remain.
`manifest.json` records exact paths,size,SHA;all copied bytes match originals.
`audit.json` contains44 coherent snapshots,13 trace acquisitions/seven unique
trials1054records,full865-update binary32 PI audit and tracking metrics.
Six prior traces are separately retained duplicate acquisitions,not extra trials.
`preservation.json` captures1509 unchanged entry files,including173 firmware build
files and accepted C-A records. `verify_archive.py` parses CLI commands as data;
it never opens a probe or executes archived commands.

```sh
python3 docs/testing/evidence/M7_2C_B_POWERED_SINGLE/verify_archive.py
python3 docs/testing/evidence/M7_2C_B_POWERED_SINGLE/verify_archive.py --originals --artifacts --preservation
```

`--artifacts` invokes local nm/objcopy on existing files only,no rebuild/device
interaction. `--originals` compares source /tmp bytes. `--preservation` checks
entry-file hashes,excluding four permitted current-status documents. Default
checks archive against derived audit;`--write-report` is initial creation only,
not silent discrepancy repair.

**Git handling:**root `*.bin` currently hides338 new original RAM BIN files.
They are present,manifested and verified. Per audit-only instruction,no ignore
rule was changed. `gitignore_proposal.txt` is an unapplied scoped exception for
later approval,not an active `.gitignore`. The eventual approved checkpoint must
include all manifest-listed originals,including those338 bins;use an approved
scoped exception or manifest-exact inclusion then. No blanket unignore/force-add.
No files have been staged,deleted,cleaned,reverted,committed or pushed.

[Hardware report](../../M7_2C_B_POWERED_SINGLE_MOTOR_VERIFICATION.md) ·
[Git hygiene/inclusion report](../../M7_2_GIT_HYGIENE_AUDIT.md).
