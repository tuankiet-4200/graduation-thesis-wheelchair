# Voice V3 → develop — selective integration proposal, not executed

Integrate exact verified PC Voice indoor V3854c032c into develop through a new
integration branch/worktree based on current develop, with reviewed source/test/
documentation-evidence commits, then merge that integration branch after review.
**No stage, commit, merge, new worktree, fetch or push was performed.** Existing
feature branch, three checkpoint tags, source archives and all raw evidence stay
in place. There is no reason to repeat powered tests for Git integration.

## Repository and conflicts

Read-only audit: [topology](evidence/B_LITE/M9_2_VOICE/powered_turns_closeout_20261216_01/git_topology.json),
[working changes](evidence/B_LITE/M9_2_VOICE/powered_turns_closeout_20261216_01/working_tree_status.json).
Remote statements below describe cached local refs, without fetching.

| Worktree | Branch / HEAD | State |
|---|---|---|
| /home/kietnt/Projects/graduation-thesis-wheelchair | develop83314ff9d1d7a6675589f1b7210e2d74cf1ffd78 | PROJECT_STATUS and two host-test files modified; CODEX_HANDOVER and numerous Voice docs/evidence/tools untracked; index empty |
| /home/kietnt/Projects/graduation-thesis-voice | feature/voice-whisper854c032c00259d170a1801d14dff66258f049f2e | Clean, tag demo-voice-pc-indoor-v3 |

Both worktrees share the main `.git` object/ref/tag store, with separate indices
and working files. Feature is six commits beyond merge-base
e6c19f28896c07c3653d1c2761dc8fa119ea87ac, develop33 commits beyond it. Feature is
three commits ahead of cached origin/feature/voice-whisper; cached origin/develop
matches develop. Preserve offline-v1537a0c5b, offline-v23cf6a8de, indoor-v3854c032c,
their annotated tags and three archives (V1 payload, V2/V3 source). Do not reset/rebase the checkpoint
branch or move its tags. Archive hashes and all local ref identities are recorded
in the topology receipt.

Read-only three-way **file** preview in temporary files, using committed heads:

- `.gitignore`: one conflict hunk. Retain main safety/build/evidence exclusions;
  add only reviewed Voice-specific rules. Raw ignored evidence needs an explicit
  path allowlist, not blanket force-add.
- `PROJECT_STATUS.md`: one conflict hunk. Curate from latest main closeout;
  feature's historical offline-only status must not replace it.
- `README.md`: merges without textual conflict, but old mock-only/architecture
  descriptions still need semantic review and a link to current integration scope.
- Feature adds tracked `CODEX_HANDOVER.md`; main has an untracked current file
  at that path. A direct full merge would risk/stop on this obstruction, in
  addition to dirty PROJECT_STATUS. Keep the new main handover, not the older copy.

`tools/voice` is absent from tracked develop, so selective import has no tracked
path conflict there at this HEAD. A full feature merge also imports41 checkpoint
docs/evidence files and historical root changes. Selective content import avoids
replacing current project history with those root versions. It does not mark
feature/voice-whisper as an ancestor: merge the future integration branch into
develop and retain feature as checkpoint history. Do not use an `ours` merge to
pretend all historical feature changes were accepted.

## Concrete proposed commit boundaries

1. **PC Voice source/config:** import the exact `tools/voice` tree from854c032c,
   retaining relative paths, modes and blob bytes. Split its paths by category in
   [62-file pinned manifest](evidence/B_LITE/M9_2_VOICE/powered_turns_closeout_20261216_01/selective_source_paths.json).
   Source/config belongs in this commit; tests/fixtures in the next; internal
   historical source docs in the documentation commit. Final62-file tree must be
   byte-identical to V3, so add no runtime, VAD, deadline or cosmetic rewrite.
   Android sources are retained historical source; Android hardware acceptance
   does not follow from PC verification.
2. **Regression fixtures and host support:** include V3 Python/Java host tests and
   intentional retained `indoor44s.wav`/statistics fixtures. WAV is a test input,
   not a generated executable. Review existing main
   [host-support paths](evidence/B_LITE/M9_2_VOICE/powered_turns_closeout_20261216_01/host_support_review_paths.json):
   two tracked changes only add M92_SESSION_FIXTURE_DIR override and test-only
   encoder hold; no production firmware change. Untracked laptop bridge/test
   harness and Makefile support the already-retained fake integration evidence;
   measurement helper is historical support, never run for this integration.
   Include only dependency-reviewed support, with its own tests/receipts; no
   hidden firmware edit or generated shared-library inclusion.
3. **Documentation and necessary evidence:** current PROJECT_STATUS/HANDOVER,
   this proposal, integration summary, all relevant scoped closeouts/runbooks,
   derived verifier/host characterization scripts/receipts and original raw
   success AND failure evidence. Import the41 feature checkpoint docs/evidence
   paths from the [checkpoint manifest](evidence/B_LITE/M9_2_VOICE/powered_turns_closeout_20261216_01/checkpoint_paths.json),
   excluding its obsolete root status/handover. Keep actual exit−2/124/ABORT,
   missing-result limitations, pcap payloads, raw snapshot/companion CLI logs and
   interruption statuses intact. Operator command scripts are consumed historical
   evidence, not newly approved runnable campaigns.

Prepared manifests are proposal inputs, not staging actions:

- [Main documentation](evidence/B_LITE/M9_2_VOICE/powered_turns_closeout_20261216_01/main_documentation_paths.json).
- [Voice16December raw/derived evidence](evidence/B_LITE/M9_2_VOICE/powered_turns_closeout_20261216_01/necessary_voice_evidence_paths.json).
- [Ignored evidence requiring individually reviewed force-add](evidence/B_LITE/M9_2_VOICE/powered_turns_closeout_20261216_01/ignored_evidence_paths.json).
- [Generated artifacts retained locally, excluded from proposed new commits](evidence/B_LITE/M9_2_VOICE/powered_turns_closeout_20261216_01/generated_retention_only.json).

The evidence manifest covers16December Voice session/review roots, including
failed pre-transmission/startup/first-powered/UNCERTAIN attempts as well as
successful functions. Earlier already-tracked historical evidence remains in
develop; excluded older untracked software/build campaigns remain locally and
are visible in the working-status inventory. No delete/cleanup is proposed.
Review-directory outputs are included explicitly with this closeout, not
self-hashed recursively into their own manifests. Rehash current docs when the
approved content is copied, because these are working-tree snapshots.

Do not stage build/work/cache trees, ELF/host executables, `.so/.o/.pyc`, downloaded
models, Whisper binaries or temporary benchmark outputs. Existing deployed/old
firmware binaries and archives remain preserved under their current tracking/
retention policy; do not remove tracked artifacts. Raw `startup_through_ack.bin`
is a serial capture, so remains necessary evidence despite its `.bin` extension.
Pcap and original PCM are likewise raw evidence. Use content/path classification,
not a blanket binary-extension exclusion. No `git add .`, whole-tree force-add,
stash/reset of shared user changes, full branch cherry-pick or cleanup command.

## Dependencies and post-import verification

PC requires Python>=3.10, ALSA capture support at operator runtime, pinned
whisper.cpp v1.8.2 `whisper-cli` and tiny.en model from external
`/home/kietnt/Projects/voice-whisper-deps/whisper.cpp`. Executable/model hashes are
in retained session compatibility receipts. They are not imported as source or
built/downloaded during this work. The exact deployed RF4 artifacts and identity
receipts remain references, not a new firmware dependency update.

Host integration tests currently default to the sibling Voice worktree and cached
fixtures. In the integration checkout explicitly set
`M92_VOICE_ROOT` to THAT checkout and `PYTHONPATH` to its `tools/voice`, so tests
cannot accidentally exercise the old sibling. Set M92_SESSION_FIXTURE_DIR to
the reviewed hash-matching host fixtures; validate they match the current test
source/flags. A later approved host-only fixture compilation may be needed if
caches cannot be verified; no target firmware rebuild or hardware run is needed.
Do not modify immutable old runbooks/compatibility paths to conceal their original
worktree. Document new developer/test paths separately.

Required after approved import, before merging its integration branch:

1. Compare all62 final tools/voice hashes and modes against854c032c; prove all
   firmware/common sources/artifacts and V1/V2/V3 refs/archives unchanged.
2. Run offline Python Voice suite (`PYTHONPATH=tools/voice python3 -B -m unittest
   discover -s tools/voice/tests -v`), expecting the retained203 baseline where
   the same suite/environment applies. No live ASR recording or powered test.
3. Run targeted host UDPv2 confirmation/STOP/freshness/fail-closed tests using
   explicit in-checkout imports/verified fake fixtures. Separate tests that bind
   loopback sockets from file/fake-only checks; do not run device endpoints.
   Run grammar/Java host consistency only if those supported paths are imported
   as executable development scope; no Android device/build campaign.
4. Run seven retained host classification tests and file-only raw/pcap correlation
   in a fresh derived output directory; validate links, raw hashes and staged diff.
   These characterize tooling defects, not corrected production functionality.
5. Review commit allowlists/no generated binaries/no unexpected root or firmware
   changes, document unresolved defects, then request approval to commit/merge.
   No push is part of this proposal.

The closeout already passed the519-pair/hash/pcap correlation and seven focused
host characterization tests. Runtime source is unchanged;203 historical tests
were not relabeled as newly executed. Supervisor/recorder fixes are separate
future host-tool review items; they do not block importing the frozen V3 runtime
or require another physical direction trial. Whole-system deployment/safety and
ground acceptance remain separate from this Git operation.
