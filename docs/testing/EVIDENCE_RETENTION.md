**17December M9.2 Voice controlled integration approved, local review branch only.**
Selective exact V3 source/tests/docs and indexed acceptance/failure metadata enter
local commits. Full raw success/failure payload is preserved in a newly hash-indexed,
restore-verified local archive; originals and prior checkpoints stay unchanged.
No develop merge or push until reviewed. Clone alone requires matching local
payload and retained test fixtures; no firmware/hardware action follows.
[Current Voice archive policy](M9_2_VOICE_GIT_ARCHIVE.md),
[branch/regression review](M9_2_VOICE_GIT_INTEGRATION_REVIEW.md).
Older no-commit/no-archive restrictions below retain their historical scopes.

**15December RF4 HAND local checkpoint exception:** explicit local commit and
annotated demo-hand-rf4-observed-v2 authorized; no push. Reuse V1 hash-indexed
archive/restore verification for exact RF4 images and successful/failed HAND raw
evidence; originals retained. No current PC Voice snapshots/runtime/microphone/
VAD evidence included. A tag/clone alone requires the separately copied matching
local RF4 archive; V1 archive and tag remain intact. See
[RF4 scope/restore](DEMO_HAND_RF4_CHECKPOINT.md). No hardware action authorized.

**14December demo HAND checkpoint exception:** operator authorizes local commit
and annotated `demo-hand-interactive-v1`, no push. Existing M9.2 software/test/docs
and current scoped HAND rehearsal metadata are included. Raw captures, readbacks,
artifacts and previous-source copies stay at original paths and in a new ignored
hash-indexed local archive; no deletion/move/untracking. Exact external Voice
source snapshot is archived without a separate Voice commit. A Git clone/tag
alone lacks payload/model; copy the matching archive. See
[HAND rehearsal closeout](B_LITE_HAND_INTERACTIVE_REHEARSAL_CLOSEOUT.md).
Older no-commit rules below are historical for their stated task scope.

# Evidence retention and Git policy — 12/12/2026

**13December M9.1 exception authorized by operator:** local checkpoint commit and
annotated tag are now explicitly permitted. Preserve source/tests/config/docs and
essential metadata in Git; preserve successful/failed B2/B-Lite raw payload and
firmware in a new local archive with tracked SHA256/member inventory and an actual
restore verifier, reusing the B1 mechanism. Originals stay at their paths; build
caches remain local and outside Git/archive payload unless a required artifact is
explicitly preserved. No deletion/move/untracking, push or firmware/hardware action.
The archive remains outside Git object storage, so a Git clone alone is insufficient;
copy the matching archive during transfer. [Current checkpoint](M9_1_HAND_BENCH_CHECKPOINT.md).
Older no-commit/no-archive statements below describe their original task scope.

Keep source, reusable tests/tools, build configurations, architecture/status,
concise verification/acceptance JSON or Markdown, final manifests and evidence
indexes reviewable in Git. A manifest identifies local payload; it does not mean
the payload has been committed or backed up remotely. No staging/commit/push in
this task. Existing tracked files remain tracked, including historical raw files.

`.gitignore` now targets only generated evidence payload: raw text/log/jsonl/CSV/
waveform data, work/build clones, artifact directories, source rollback copies
and exact generated SR/DR model executables. Summary JSON, manifests, reproduction
Python, tests, build configs and closeout documents remain visible. `closeout_check`
and `final_check` text exceptions remain reviewable. Ignoring a file leaves its
bytes and original path intact; no file was moved, compressed, deleted or untracked.

Existing M1–M8/B1/B2 campaigns retain their original names, timestamps, outcomes,
raw evidence, image readbacks and report links. FAIL/interrupted records remain
FAIL/interrupted. The B-Lite preservation inventory hashes existing source/evidence
before edits, and a local `before/` checkpoint preserves the uncommitted source
state for rollback. The final check verifies historical evidence unchanged and the
tracked path set/index unchanged. See [hygiene report](B_LITE_REPOSITORY_HYGIENE.md)
and [evidence index](EVIDENCE_INDEX.md).

Future software campaigns use `evidence/<milestone>/<campaign>/` with a unique
session/date suffix. Store `final_manifest.json`, per-stage `verification.json`
and short closeout separately from ignored `work/`, `artifacts/` and raw logs.
Build one stage at a time with `tools/build_b_lite.py`; resource gates, job1 and
durable command checkpoints avoid losing the entire run to OOM. Re-entry preserves
failed logs/checkpoints. Use a new session when source changes after preparation.
Operator hardware helpers use unique `mkdtemp` sessions and preserve partial
failure logs/readbacks. They never stage data or silently retry failed hardware.

Before transferring this repository, copy the **complete local evidence directory**
to an operator-controlled backup and verify manifests/inventory hashes. A fresh
Git clone alone cannot run artifact verification or roll back uncommitted historical
firmware until those local payload paths have been restored. No external archive
or backup was created/claimed here. Candidate manifests continue pointing to the
current unchanged paths; no duplicate archive is required for this task.

An eventual reviewed commit should include B-Lite production changes, Lite configs,
tests/tooling, docs/status/roadmap, `.gitignore`, concise verification records,
manifests/indexes and preservation hashes. Review pre-existing B2 uncommitted work
as its own dependency group; do not mix it silently into a new change. Raw captures,
CLI dumps, readback binaries, work clones, ELFs/maps and rollback copies remain local
or in a separately verified evidence backup. Any future moving/compressing-and-
removing/deleting/untracking of existing files needs explicit operator approval
after checking references and restore hashes. None is needed or performed now.

Read-only inventory command (choose a new output filename each time):

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/evidence_inventory.py --out /tmp/wheelchair_inventory_01.json
```
