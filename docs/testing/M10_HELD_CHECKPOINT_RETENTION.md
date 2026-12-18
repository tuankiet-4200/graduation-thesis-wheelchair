# M10 held-source checkpoint — selective Git and local raw retention

Follows [EVIDENCE_RETENTION](EVIDENCE_RETENTION.md) and the established
[indexed archive policy](M9_2_VOICE_GIT_ARCHIVE.md). No new conflicting retention
rule: original paths/bytes/results stay intact, source/tests/docs and required
metadata stay reviewable, large raw/generated payload stays local and indexed.
No blanket add, clean/reset, deletion, untracking, history rewrite or push.

Before:12651 tracked files,6 modified tracked,0 staged;6642 visible untracked and
51072 already-ignored untracked files. VS Code's6648 entries are the6+6642, not6648
new source changes. The audit's categorized inventory distinguishes reusable
source/tests, docs/summaries, hardware verdicts, mock/session payload, firmware/
archive/build outputs and the75 restored historical files. Existing ignored build
caches are inventoried by path and retained, not represented as newly verified
firmware payload or rebuilt executables.

The new [archive/index](../../archives/m10_held_source_checkpoint_20261218_01/README.md)
preserves16962 files/602697521 uncompressed bytes;92198337 compressed bytes. Full
restore and SHA/mode checks PASS. All16 previous archive hashes recorded; the7
previously visible archive payloads were individually restored/rehashed before
narrow ignore rules. Previous archives, branches, tags and worktrees remain.
The75 historical files match their original merge inventory individually.

Ignore rules target generated mock case trees, copied preimages, host executables,
per-session wrappers/runtime caches, explicit local archives and exactly75 indexed
historical extract files. Real tools/tests at repository roots, live ABORT/result
records, summaries and deployment manifests remain visible. Every newly hidden
pre-task file is covered by the verified payload or a separately verified archive;
none is silently dropped. Existing tracked files are not untracked by ignore rules.
New ready operator wrappers are selectively tracked even though generated.

Logical commits separate current validated tooling/usability from hardware
closeout/docs/archive metadata. Older unreviewed reusable source/test helpers stay
visible and untracked for a later explicit review; they are preserved in the
archive, not hidden or mixed into an unrelated commit. Exact before/after counts,
remaining file list, commit identities and preservation checks are recorded in
`evidence/M10_REPOSITORY_CHECKPOINT/held_closeout_20261218_01/` and the final report.
Full raw inventories are in files, never printed as an operator checklist.

Held-source functional scope is [closed](M10_HELD_SOURCE_HARDWARE_CLOSEOUT.md).
Mandatory remaining F-01 is prepared independently with the same deployed images.
Firmware source/tree/artifacts, VoiceV3, RF4 archives and the original preservation
worktree are unchanged. Full powered/system-fault/ground/sensor/IWDG scopes remain
open or deferred; repository cleanup does not alter their verdicts.
