# M9.2 Voice — reviewed local develop merge

17December2026. Merge **5757e4af644f5f14102efea3b86b8dbd51677005** integrates
the approved branch `integration/m9-2-voice-v3-20261216` into local `develop`.
No conflict, branch divergence, push or merge into main. The subsequent selective
documentation commit records this closeout and the M10 plan; it changes no code.

Merge parents, in order:

1. Reviewed develop base83314ff9d1d7a6675589f1b7210e2d74cf1ffd78.
2. Reviewed integration0188691477fc012f37ae15492c3de85a290fd09c.

The merge tree is exactly the reviewed integration tree
72e5dafbf77e6c3fe4c59dbfeb029a9292e8a3f2. tools/voice tree
894a3414220f5585ee30f1dc3450298f8e872c4b contains exactly62 files with the same
blobs/modes as indoor V3854c032c. Firmware tree has no diff from the reviewed
RF4 develop base. RF4 deployment artifacts/receipts and all22 selected firmware
artifacts remain hash-identical; full local RF4 payload restore verifies18284
members. No firmware/runtime/VAD/deadline/limit change, compilation, hardware
execution, flash or reset occurred. VM stays physically disconnected.

## Preservation and working directories

Recommended primary development checkout:

```text
/home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
```

It owns branch develop. The original path
`/home/kietnt/Projects/graduation-thesis-wheelchair` now owns
`preservation/pre-m9-2-voice-20261217` at the SAME83314ff9 commit. A normal
same-base branch switch preserved its modified files and empty staged index;
no reset, clean, forced checkout, stash or indiscriminate staging. Do not run
future development in that preserved dirty checkout or delete it: it also holds
the shared `.git` store and original raw evidence/archives.

The feature worktree remains clean at854c032c; integration stays at01886914.
All historical branches/tags and archive hashes are unchanged. Rechecked the
old206581-file baseline, then inventoried/rehashed247298 original/feature/
integration tracked, untracked and ignored files around this merge: no changed
bytes/modes, missing files, staged-content changes or overwritten evidence.
New merge audit/archive and nested private worktrees were explicitly excluded
from recursive self-inventory. Original diff/index are byte-identical.

The75 historical payload files in the integration checkout remain intact and
individually hash-verified. Restoring the same RF4/Voice payload into develop
creates the same75 documented untracked local files; these are historical
executables/source extracts, not new source candidates. Tracked/index state is
clean after the documentation commit; the untracked75 are listed in the new
merge audit `local_payload.json` and the prior inventory. No local exclude file
was changed to conceal them. Keep all these payloads in place.

Large raw evidence remains at original paths and in the unchanged verified local
Voice archive11709 members; cached host/PCM inputs30 members. A clone alone is
insufficient: copy matching local archives and use the documented restore
verifiers. New post-merge process traces and full preservation inventory are
separately hash-indexed under `archives/m9_2_voice_merge_20261217_01/`.
Copies are local retention, not an off-machine backup or a rewritten verdict.

Audit: `evidence/M9_2_VOICE_MERGE/session_20261217_01/` contains original heads,
topology, commit range, archive pins, merge parent/tree proof, before/after SHA
inventories, restore receipts, per-command regression output and doc allowlist.

## Post-merge host verification

The existing approved method was reused unchanged, rebinding only its output
directory to a new exclusive audit session. All Python imports/subprocesses
point to merged develop, not the sibling Voice worktree. Fake PCM/ASR and
loopback UDP only; localhost socket permission was explicitly granted.

| Group | Actual post-merge result |
|---|---:|
| Voice V3 parser/audio/VAD/confirmation/UDP/worker suite |203/203 PASS |
| Python + retained C compatibility fixtures |48/48 PASS |
| Persistent worker/owner subprocesses, fake audio and loopback |2/2 PASS |
| Existing supervisor/recorder defect characterizations |7/7 PASS |
| Cached RF4 lease/Hand/Bridge/Voice normal+sanitized scenarios |72/72 PASS |
| Cached protocol/UDP codec/Motion/Monitor/PI/backend scenarios |14/14 PASS |
| Cached legacy native profile0/1 sanitized compatibility scenarios |16/16 PASS |

Total260 Python tests and102 **cached native executions**, zero newly compiled
executables. The older14December shared C compatibility engine has two recorded
adapter-source differences (`icr_motion_hw.c`, `icr_stm32.c`) against its older
pre-build snapshot; it is not newly built RF4 joint-platform verification.
Separate15December RF4 engines and unchanged deployed-source/artifact identities
supplement that known limitation. Java/Android compilation/device acceptance is
not part of this PC merge. No extra regression campaign was run after these pass
results; later work is documentation/integrity checking only.

## Scope retained and next work

Accepted secured unloaded-wheel Forward/Backward/Left/Right and active spoken STOP
functional evidence remains accepted. All raw campaign ABORT/FAIL, PC−2/recorder124,
incomplete C4/disconnection timestamps and earlier failed attempts stay unchanged.
No direction trial is repeated. Prior feedback-silence root cause, recognition/
startup reliability, full-system faults, independent interlock, sensor coverage,
ground/loaded motion and physical90deg accuracy remain unverified/limited.

Supervisor event-contract/late recovered-timeout rejection and recorder cleanup
classification are **not fixed by merging**. The seven tests characterize those
defects. [Prioritized M10 plan](M10_COMPLETION_PLAN.md) puts small separately
reviewed host-tool corrections first, then arbitration and system reliability/
fault gaps, front/rear obstacles and official-requirement traceability, physical
power/mechanical gates and ground measurements, then final evidence/release.
Optional tuning is separate. No future hardware action or new release tag is
authorized by this documentation.

[Functional summary](M9_2_VOICE_INTEGRATION_SUMMARY.md),
[original integration review](M9_2_VOICE_GIT_INTEGRATION_REVIEW.md),
[archive restore policy](M9_2_VOICE_GIT_ARCHIVE.md),
[post-merge regression receipts](evidence/M9_2_VOICE_MERGE/session_20261217_01/regression_summary.json),
[preservation receipt](evidence/M9_2_VOICE_MERGE/session_20261217_01/preservation_after.json).
