# F-01 simplification local payload

Existing EVIDENCE_RETENTION/M9_2_VOICE_GIT_ARCHIVE policy applies. Original raw
06/07 ABORTs, final08 prepared directories, retained failure reproducers, exact
mock records and pinned software/artifact dependencies remain in place.
Full temporary restore, bytes/SHA/mode and empty-directory checks PASS.

Read inventory.json and manifest.json before restoring into a NEW empty folder;
never overwrite live evidence/current code with older source preimages. Copy this
archive plus the historical archive chain when transferring the repository.
A Git clone alone lacks archived test/raw payload. No remote backup claimed.
No previous archive, tag, branch or payload is removed or replaced.

Source/tests checkpoint7cf2afed is followed by selective documentation/preparation
metadata. Git source/docs at the final checkpoint are authoritative; archive source
preimages/document snapshots retain the state captured before those local commits.
