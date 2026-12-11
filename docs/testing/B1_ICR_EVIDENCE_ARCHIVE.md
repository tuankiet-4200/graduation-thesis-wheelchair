# B1 evidence archive and restoration

11/12/2026. Local durable archive mechanism reused from the pre-ICR checkpoint.
Archives are local files outside Git object storage, on this repository's disk;
this task does not create an off-machine backup or upload. Copy the listed archive
files with their tracked inventories when relocating the checkout. A Git clone
alone does not contain the binary/raw payload.

## Archive locations

| Archive | Bytes | SHA256 |
|---|---:|---|
| `archives/m9_before_icr_20261211/m9_sources_tests_evidence_firmware.tar.gz` | 215795449 | `e9e00acdcaa6ac7147ccd496c9eec572e232d3e2b7c8c52b0b94c4be689de781` |
| `archives/b1_icr_checkpoint_20261211/b1_evidence_firmware.tar.gz` | 65400128 | `e502b6e9b41a742e60e8f0ff8144933f9930340e6cfcc57358a5e4a1766e621c` |

The existing M9 archive remains unchanged; its original11547-member inventory stays
at `docs/testing/evidence/B1_ICR/preservation/inventory.json`.28 currently untracked
historical files reuse that archive, avoiding a duplicate archive copy.
The new B1 archive contains18162 files/328961504 uncompressed bytes: raw logs and
snapshots, failed attempts, all archived B1 firmware/ELF/BIN/map/configuration sets,
and generated source copies/build logs. Total payload under the new mapping:
18190 files/338703458 bytes, including reused M9 members. No originals were moved,
deleted or removed from tracking. Every archive member uses its original repository
relative path, so historical report/manifest links still resolve in this workspace.

Git retains live source/tests/configs, architecture/protocol/status/roadmap,
closeouts/runbooks, verification summaries, selection manifests, archive inventories
and reproduction scripts. Build directories and caches remain ignored in place;
they are not required to restore the selected firmware artifacts. Existing tracked
historical evidence and commits were not removed or rewritten.

## Verify or restore from a fresh terminal

Prerequisite: Python3 standard library, this checkout, and both archive files at the
locations above. No SDK, network, firmware build or hardware access is used.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 docs/testing/evidence/B1_CONDITIONAL_CLOSEOUT/session_20261211_01/reproduction/verify_archive.py
```

This verifies both complete compressed-file hashes, all29709 archive member hashes,
and actually restores/re-hashes all18190 mapped payload files in a temporary directory.
The temporary copy is cleaned up afterward. To retain a restored tree:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 docs/testing/evidence/B1_CONDITIONAL_CLOSEOUT/session_20261211_01/reproduction/verify_archive.py --restore /tmp/b1-icr-restored
```

The retained tree contains paths such as
`/tmp/b1-icr-restored/docs/testing/evidence/B1_ICR/FRESHNESS_INTENT/software_20261211_01/hand_cqjos47a/artifacts/wheelchair_hand_m4_2a.bin`.
For a new checkout, `--restore .` restores those same paths directly there. Existing
identical files are retained; conflicting files fail rather than being overwritten.
Do not run historical hardware reproduction/capture/flash scripts just to read evidence.

Mapping and verification receipts:
[archive inventory](evidence/B1_CONDITIONAL_CLOSEOUT/session_20261211_01/archive_inventory.json),
[read/restore verification](evidence/B1_CONDITIONAL_CLOSEOUT/session_20261211_01/archive_verification.json).
Selected final set: Hand770640/SHA3ff16a3d69d0, Bridge757920/SHAe15050e386c2,
STM329872/SHA3350b11a94ee. Full selected identities remain in the accepted
[software manifest](evidence/B1_ICR/FRESHNESS_INTENT/software_20261211_01/final_manifest.json)
and [hardware closeout](B1_ICR_FRESHNESS_INTENT_HARDWARE_CLOSEOUT.md).
All19 selected artifact/config records are preserved with exact hashes in the mapping.

## Ignore policy and historical verification

Root `.gitignore` adds277 scoped rules for archive-verified files or fully inventoried
closed directories, plus the exact new archive filename. No tracked file is untracked.
Live source/tests/configuration and unpreserved evidence remain visible. Closed
raw/logs/artifacts/source-copy directories belong to finished sessions; future tests
must use a new session directory. The archive verifier rejects unlisted files in
any directory covered by these new ignore rules. Other generated caches retain
existing ignore policies. No broad `docs/testing/evidence/**` ignore is introduced.
B1-local `.gitattributes` names25 immutable snapshot files with original CRLF,
Markdown or patch formatting; no bytes are normalized. The captured ESP-NOW RST
title underline is treated as binary diff to avoid a false conflict-marker warning.
No live source/test whitespace policy changes.

Historical scripts/manifests remain byte-identical. Some old closeout checkers assert
then-current HEAD, empty index or PROJECT_STATUS hashes; after the new checkpoint,
those assertions are historical context, not current acceptance checks. Restore
original paths and use the new offline verifier for archive integrity; do not change
old verdicts or metadata to make an old checker accept a later Git state.

## Inventory before organization

Counts/bytes below concern visible changes plus ignored files, not all tracked files.
No tracked deletions. Initial22 modified/716522 bytes;18732 untracked/110432906 bytes;
71650 ignored/7128017111 bytes. Ignored files include large SDK build caches.

| Group | Visible changed files | Visible bytes | Ignored files | Ignored bytes |
|---|---:|---:|---:|---:|
| documentation | 18 | 359969 | 4 | 368272 |
| source_test_configuration | 43 | 608553 | 3390 | 57658881 |
| evidence_summaries_manifests_reproduction | 855 | 25240674 | 0 | 0 |
| raw_logs_snapshots | 17674 | 73841785 | 0 | 0 |
| historical_evidence_archive | 164 | 11098447 | 140 | 228964109 |
| build_intermediates_cache | 0 | 0 | 66392 | 6537992598 |
| firmware_artifacts | 0 | 0 | 1724 | 303033251 |

[Before inventory](evidence/B1_CONDITIONAL_CLOSEOUT/session_20261211_01/git_inventory_before.json)
records every original visible changed path with its classification; ignored files
are aggregated without auditing snapshots or reading gigabytes of build caches.
[Organized precommit inventory](evidence/B1_CONDITIONAL_CLOSEOUT/session_20261211_01/git_inventory_after.json)
records the remaining documentation/evidence changes before the final documentation
commit. The final clean Git status is checked after committing and reported separately;
its own commit hash is intentionally not embedded into a file in that same commit.
