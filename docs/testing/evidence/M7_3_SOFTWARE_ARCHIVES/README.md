# Approved M7.3 software-evidence archives

The M7.3 checkpoint keeps complete original B+C/D software verification evidence in
lossless compressed bundles rather than committing repetitive logs,workspace scanner
history,pre-phase source copies or Git inventories as hundreds of expanded files.
Hardware E-A/F canonical raw/decoded evidence stays directly available separately.
No original evidence content or historical checksum was changed or removed.

```sh
python3 docs/testing/evidence/M7_3_SOFTWARE_ARCHIVES/verify_archives.py
python3 docs/testing/evidence/M7_3_SOFTWARE_ARCHIVES/verify_archives.py --local
python3 docs/testing/evidence/M7_3F_CLOSURE/verify.py --local
```

`manifest.json` records every original member path,size and SHA-256,plus compressed
identity. Verification reads all members without extracting anything. `--local`
additionally compares retained expanded originals. These expanded files remain
unchanged in the working repository and are intentionally outside the staged set.
Their full durable snapshot is therefore also available in the committed archives.
Caches/compiled artifacts and full hardware acquisitions are not included here.

Selected compact reports,commands,ABI,source/artifact manifests and test summaries
remain directly readable in the original B+C/D directories. Detailed logs and
bookkeeping referenced there are in these bundles. A missing expanded log on a new
checkout is intentional packaging,not evidence corruption. To inspect one member:

```sh
tar -xOzf docs/testing/evidence/M7_3_SOFTWARE_ARCHIVES/M7_3D_MOTION_BENCH.tar.gz logs/build_3.log
```

The original historical phase verifiers are preserved unchanged in the bundles.
They reference their phase's full file tree,source/HEAD/index state and temporary
build locations;they are historical tools,not current checkpoint gates. Later
approved geometry/docs/isolation-checker updates legitimately differ from those old
live-source manifests. Do not rewrite old hashes to make the current checkout look
like an earlier phase. Current gates are the E-A/F raw evidence verifiers,the stable
M7.2-baseline isolation checkers,and this archive-integrity verifier.

The two bundles contain65 B+C files and137 D files,including each original README,
manifest,raw software log and verifier. File contents are byte-identical;tar ownership
and timestamps are normalized solely for deterministic packaging. Operator hardware
acquisition originals remain in the ignored durable readiness archive referenced by
E-A/F,with their own unmodified integrity manifests. No staging or device action is
performed by the commands above.
