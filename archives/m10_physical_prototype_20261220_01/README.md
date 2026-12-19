# Physical prototype checkpoint payload — local only

Follows docs/testing/EVIDENCE_RETENTION.md and M9_2_VOICE_GIT_ARCHIVE.md.
All original paths/bytes and PASS/FAIL/ABORT verdicts remain in place. No deletion,
move, untracking, remote backup or new hardware verification is claimed.

physical_payload.tar.gz preserves the pre-checkpoint modified/untracked files,
new physical debug/recovery/aborted HAND captures and all five standalone Voice
logs. Before-state documents in this archive are historical, not the final Git
documents. inventory.json binds every member and archive SHA256; verification.json
records full restoration to a temporary directory with the existing verifier.
A Git clone alone needs this payload and previous firmware/evidence archives.
Restore only into an empty directory, never over current source/evidence.

Restore check (offline):
```bash
python3 -B docs/testing/evidence/M9_2_VOICE_GIT_INTEGRATION/session_20261216_01/verify_archive.py --inventory archives/m10_physical_prototype_20261220_01/inventory.json --report /tmp/m10_physical_restore_new.json
```
