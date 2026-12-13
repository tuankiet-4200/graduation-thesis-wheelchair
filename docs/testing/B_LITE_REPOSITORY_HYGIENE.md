# B-Lite repository hygiene — 12/12/2026

Branch develop/HEAD427a7ea2a1d909635b9d1dff4d144895f742d790 unchanged; index empty.
Initial expanded `git status --porcelain -uall` counted **8135 files**, rather than
the approximate5000 UI count:13 tracked modifications +8122 untracked,9372 tracked
paths total. Directory-collapsed short status does not measure the same population.
Initial status/diff/stat/cached-stat and SHA inventory were saved **before edits**.

| Category | Initial changed files | Initial bytes |
|---|---:|---:|
| Production source/config | 10 | 506053 |
| Host tests/reusable tooling | 52 | 285032 |
| Project/architecture docs | 22 | 378823 |
| Test summaries/verification | 118 | 2015340 |
| Manifests/hash indexes | 60 | 23623873 |
| Raw/checkpoint payload | 6014 | 49391017 |
| Firmware artifacts visible to Git | 12 | 415304 |
| Local generated build/cache | 1847 | 186786997 |

These are **status entries**, not all physical files/bytes. Most BIN/ELF payload was
already ignored. Main sources: B2 hardware4671 entries, Policy C2132, ORE918,
initial B2 software204, Motion correction92. Types included4894 text dumps,929
headers/767 C files in source/build copies,164 object/dependency files each,
160 stack/cyclomatic outputs each and45 bundled JARs. Generated clones and raw CLI
logs caused the volume; this was not thousands of new production changes.

Targeted `.gitignore` now excludes generated raw payload/work/artifact/rollback
copies, serial wrappers/locks and exact generated test executables. It leaves
production code/config, reusable test/reproduction scripts, manifests/indexes,
verification JSON and concise closeouts visible. Already tracked raw files remain
tracked. [Policy](EVIDENCE_RETENTION.md) details backup/restore requirements.

Final status counts/category table and preservation checks are recorded in
[final inventory](evidence/B_LITE/software_20261212_01/hygiene_final.json).
The summary below is completed from that snapshot; no staging or deletion is used.

**Final: 313 changed files = 18 tracked modifications +295 untracked; staged0, tracked paths9372 unchanged.** This includes the new implementation/tests/docs/manifests and this inventory.

| Category | Final changed files | Tracked modified | Untracked |
|---|---:|---:|---:|
| Production source/config | 18 | 10 | 8 |
| Host tests/reusable tools | 60 | 3 | 57 |
| Project/architecture docs | 31 | 5 | 26 |
| Test summaries/verification | 123 | 0 | 123 |
| Manifests/hash indexes | 58 | 0 | 58 |
| Retained reviewable patches/checkpoint records | 23 | 0 | 23 |
| Generated firmware payload | 0 | 0 | 0 |
| Generated local build/cache | 0 | 0 | 0 |

Generated payload still exists locally; zero visible generated-artifact rows means ignored, not deleted. Reusable reproduction code is classified as tooling; reviewable patches remain visible. Intermediate inventories remain preserved.

All historical evidence stays at original paths. Before-state inventory covers
42478 files;35328 historical evidence files were verified byte-identical, no missing
file. Only listed intentional active source/tool/docs edits differ. The local
`before/` checkpoint preserves pre-task uncommitted source/config/docs for rollback.
All tracked path names are unchanged and staged count remains0. Firmware/manifest
paths continue resolving; no archive move or silent old-manifest replacement.

**Eventual reviewed commit:** new Lite core/gateway/config selection, shared codec
version guard, actual Hand diagnostic identity, STM32 identity strings, Lite tests,
build/retest/inventory helpers, `.gitignore`, architecture/protocol/status/roadmap/
runbook/closeout/index and essential JSON/hash records. Existing B2 uncommitted
source/tool/docs changes must be reviewed as a distinct dependency group; the
initial patch/status inventory identifies them. No automatic staging is performed.

**Keep local or separately backed up:** raw captures/CLI logs/readbacks, candidate
BIN/ELF/maps/boot/partition payload, isolated SDK/IDE build trees, rollback copies
and failed/interrupted output. Ignoring does not back them up. A Git-only clone
cannot restore/verify these without copying the complete payload at original paths
and checking manifest/inventory hashes. [Index](EVIDENCE_INDEX.md) has campaign/
case/timestamp/identity/result/storage/hash/report pointers; unknowns stay unknown.

No cleanup requiring approval was executed. Any future deletion, relocation,
compression-with-removal or untracking needs explicit operator approval after
checking references and restore hashes. No such action is needed to proceed with
the B-Lite VM-OFF runbook. No OS/swap change, source discard, commit or push.
