# M9.2 Voice integration — local evidence and restore policy

The approved local integration retains source, tests, current/historical docs,
campaign verdicts, manifests, per-test receipts and restore tools in Git. Large
raw success/failure payload remains at original paths and in a verified local
archive. No original was moved, deleted, overwritten or untracked. A clone alone
does not contain the local payload, model, Whisper executable or test engines.

Audit directory:
`docs/testing/evidence/M9_2_VOICE_GIT_INTEGRATION/session_20261216_01/`.

| Local payload under archives/m9_2_voice_integration_20261216_01/ | Purpose |
|---|---|
| preservation_inventory.json.gz | SHA256/mode/size inventory of206581 original tracked, untracked and ignored files across both worktrees |
| original_changes.tar.gz |739 original non-cache modified/untracked files; full member/hash verification; original generated files remain in place |
| voice_integration_evidence.tar.gz |11709 original Voice success/failure evidence members;7179060bytes compressed |
| host_regression_inputs.tar.gz |30 retained PCM/cached host-test inputs, separate from firmware; no rebuild |

Exact sizes/hashes are in `preservation_summary.json`, `archive_inventory.json`
and `host_dependencies.json`. The new Voice payload preserves pcap, raw snapshots,
companions, console/ASR events, all original ABORT/FAIL and prior failed attempts.
The tracked indoor44s WAV is an intentional regression fixture. Three older WAVs
were ignored by the V3 checkpoint; their retained README hashes are verified and
the host-input archive restores them. Git's tools/voice tree remains exactly62
pinned files, with no added runtime/fixture bytes silently substituted.

Fresh Voice payload restore verified all11709 members; cached-input restore
verified30 members. RF4 full restore verified18284 members/all22 selected artifacts.
Keep existing RF4/V1 archives and all three Voice checkpoint archives unchanged.
Their identities are recorded in `pinned_identity.json`. The original worktrees
and archives remain authoritative preserved copies; local duplication is not an
off-machine backup. Transfer matching archives with the Git repository.

From the integration checkout root, after copying the two new payload archives
to their recorded relative paths:

```bash
python3 -B docs/testing/evidence/M9_2_VOICE_GIT_INTEGRATION/session_20261216_01/verify_archive.py \
  --restore "$PWD" --report /tmp/voice_integration_restore_review_01.json
python3 -B docs/testing/evidence/M9_2_VOICE_GIT_INTEGRATION/session_20261216_01/verify_archive.py \
  --inventory docs/testing/evidence/M9_2_VOICE_GIT_INTEGRATION/session_20261216_01/host_dependencies.json \
  --restore "$PWD" --report /tmp/voice_host_inputs_restore_review_01.json
```

Use fresh report filenames. Verifier refuses symlinks, traversal, duplicate members
and differing existing files; it never overwrites evidence. It does not build,
access hardware or imply any new campaign acceptance. Restore current RF4/V1
payload using the existing [RF4 checkpoint instructions](DEMO_HAND_RF4_CHECKPOINT.md).
No hardware restoration/flashing is approved by these file-only commands.

`.gitignore` retains develop's evidence/build rules and adds only documented
integration/checkpoint archive paths, private integration-worktree directories,
Voice raw pcap/WAV payload and retained host cache paths. The full manifests show
what remains local. Old RF4 payload restored beside this branch includes some
untracked historical host executables/source extracts; these are inventoried
separately as local payload and are not extra Voice source or commit candidates.
No broad add/force-add, destructive reset/clean or hiding of unindexed evidence.

All260 selected Python tests and102 cached native executions pass. Earlier
sandbox-denied tests and the corrected legacy harness failure are retained;
they are not rewritten as PASS. New per-test JSON receipts remain reviewable in
Git, while structured process JSONL is separately indexed in the verification
payload. Original campaign endings remain immutable.
