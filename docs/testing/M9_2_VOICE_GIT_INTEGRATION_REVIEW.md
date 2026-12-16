**17December current state:** reviewed integration merged locally into develop
at5757e4af644f5f14102efea3b86b8dbd51677005, no push/main merge.
[Merge/preservation/test closeout](M9_2_VOICE_DEVELOP_MERGE_CLOSEOUT.md),
[mandatory M10 work versus optional optimization](M10_COMPLETION_PLAN.md).
Pending-merge instructions below retain their historical review scope; raw
functional verdicts and limitations remain unchanged.

# M9.2 Voice integration — local branch review

Approved integration branch: `integration/m9-2-voice-v3-20261216`.
Worktree: `/home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/m9_2_voice_20261216_01`.
Develop remains83314ff9d1d7a6675589f1b7210e2d74cf1ffd78. **No develop merge or push.**

Logical commits:

1. Source/config33 files: `5bd98991288c223a68194712198764f2b99bd98c`.
2. Tests/fixtures/support24 files: `f3ef65aed96e0c969ead5bc47c350ff4edd5fd49`.
3. Documentation/evidence: the review branch tip following those two commits;
   its actual hash is in the final local execution receipt/returned review.

The final tools/voice Git tree is exactly the62 tested files from indoor
V3854c032c00259d170a1801d14dff66258f049f2e, including blob bytes and executable modes.
See the exact `import_manifest.json` and `documentation_paths.json` under
`evidence/M9_2_VOICE_GIT_INTEGRATION/session_20261216_01/`. No runtime, VAD, protocol,
firmware, deadline, watchdog or motion-limit change. RF4 source stays at develop's
tree;22 selected artifacts, retained deployment identities, Whisper/model pins,
all old branch/tag objects and archives verified unchanged. No target or host rebuild.

## Reviewed conflict resolutions and historical preservation

- `.gitignore`: retain develop's complete rules; add only indexed local archive/
  Voice payload/private worktree/cache exclusions. Feature's V1 archive exclusion
  is retained. No tracked historical evidence is untracked.
- PROJECT_STATUS: import the original dirty main version intact, prepend this
  integration result. Preserve current acceptance/failed campaigns and all prior
  history; feature's old offline status cannot replace it.
- CODEX_HANDOVER: import current untracked main handover intact, prepend this
  review state. Preserve the feature version as a historical snapshot.
- README: retain develop's content, add current integration/scope/archive links;
  frozen tools/voice docs remain byte-identical, with their older mock-only labels
  explicitly identified as historical by the current root documentation.

All four feature root files are preserved in the audit's `historical_feature_root/`.
41 checkpoint documentation/evidence files are imported from the exact feature
commit. The main original diff and all206581 original files were rehashed unchanged;
its index stays empty, feature worktree stays clean. User accepted the documented
unloaded-wheel Forward/Backward/Left/Right and active spoken STOP functions; this
does not reclassify raw campaign failures or grant whole-system safety acceptance.

## Regression results and limits

[Verified aggregate](evidence/M9_2_VOICE_GIT_INTEGRATION/session_20261216_01/verified_regressions.json):

| Group | Result |
|---|---:|
| Imported Voice V3 parser/audio/VAD/confirmation/UDP/worker suite |203/203 |
| Python client/interactive integration against retained C compatibility fixtures |48/48 |
| Persistent actual worker/owner processes, fake PCM/ASR and loopback UDP |2/2 |
| Retained supervisor/recorder classification characterizations |7/7 |
| RF4 lease/Hand/Bridge/Voice native normal+sanitized executions |72/72 |
| Protocol/UDP codec/Motion/Monitor/PI/backend cached native executions |14/14 |
| Legacy native sanitized profile0/1 compatibility scenarios |16/16 |

Python imports and subprocesses explicitly point to this integration checkout.
No microphone, device endpoint, serial, SWD, Wi-Fi switching or powered execution.
Sandbox UDP denial was retained, then the affected groups reran with localhost
permission. The legacy process harness then exposed its missing V3 required
`--event-log`/JSON-console arguments. Only the test launcher/retention was adapted;
two process tests subsequently passed. No runtime or deadline change.

Native tests reuse hash-indexed existing executables. The14December shared C
compatibility fixture has two adapter-source differences against its older
pre-build inventory (`icr_motion_hw.c`, `icr_stm32.c`); it is NOT claimed freshly
built from current RF4. Separate15December RF4 native engines, unchanged current
source/artifact identities and accepted hardware evidence supplement that scope.
A fresh joint C rebuild was deliberately not performed under the no-rebuild
constraint. This is a verification limitation, not a reason to repeat directions.
Java/Android compilation/device acceptance is outside this PC integration.

Original519-pair raw telemetry/pcap correlation replayed from restored payload in
this checkout and exactly matched the prior verification. Full archive/member
and original-file preservation receipts are retained; [restore policy](M9_2_VOICE_GIT_ARCHIVE.md).

Remaining demonstrated host defects stay open: persistent-turn supervisor uses
incorrect timeout event names and rejects a recovered count only at shutdown;
recorder124 cleanup classification lacks exact monotonic/signal provenance.
Seven tests characterize those defects, not fixes. Prior feedback-silence cause
remains unresolved. No general optimization or further powered campaign follows.

## Working trees and final develop merge strategy

The original develop worktree deliberately retains its identical dirty files and
untracked/ignored data. New paths there are the audit, local archives and isolated
worktree. This is preservation, not a claim of a clean original worktree.
Integration tracked/index state is clean after the documentation commit; restored
historical local payload remnants are explicitly listed in
`restored_payload_local.json`, with hashes and archive provenance. They are not
staged firmware/generated binaries. Private extra preparation copies are noted
in `preparation_notes.json` and retained, not silently deleted.

After reviewing this branch and results, a separately approved merge can preserve
the dirty original checkout without stash/reset/clean:

1. Recheck original diff, archive/ref hashes and branch tip. Preserve the original
   develop worktree on a new named preservation branch at the SAME83314ff9 commit,
   carrying every dirty/untracked file unchanged. This frees develop for a clean
   merge worktree. Do not switch that worktree to integrated content or overwrite it.
2. Create a fresh clean develop worktree, review the integration diff, then merge
   `--no-ff integration/m9-2-voice-v3-20261216` there. If develop has advanced, review
   those new changes and rerun affected checks before merging; no blind conflict
   resolution or force update.
3. Recheck62-file tree, firmware identity, metadata/links and archive requirements.
   Preserve the feature branch and all checkpoint tags. No push without approval.

This is a selective content integration; feature/voice-whisper is deliberately
not marked merged through an `ours` merge. Existing feature commits/tags stay
available as historical checkpoints. These merge steps have NOT been executed.

## Short M10/system-integration remainder

1. Review/approve the local integration branch and final merge plan.
2. Separately review the two small host supervisor/recorder defects and targeted
   software verification; keep fail-first-abnormality, all bounds and raw statuses.
3. Define the remaining system fault/STOP/source-handover/communication-loss and
   obstacle/safety matrix from existing evidence; scope any missing test before
   approval. Do not repeat accepted directional functions.
4. Ground/loaded behavior, traction, physical90-degree accuracy and statistical
   recognition/startup/communication reliability remain unverified. Any such
   hardware work needs a new reviewed procedure and separate operator approval.

VM stays physically disconnected. This branch grants no new hardware execution.

Historical patch/snapshot whitespace is preserved byte-for-byte. The initial
documentation whitespace check and individually hash-verified archival exceptions
are recorded in `preserved_whitespace.json`; active source/docs retain strict
whitespace checks. No raw patch, old snapshot or old test script was rewritten.
