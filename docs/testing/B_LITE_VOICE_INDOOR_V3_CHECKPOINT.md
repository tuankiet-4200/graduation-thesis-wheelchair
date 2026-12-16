# Indoor VAD v3 local checkpoint — partial live microphone observations

Local Voice commit **854c032c00259d170a1801d14dff66258f049f2e**, annotated tag
**demo-voice-pc-indoor-v3** (object26d4f4f8f393a8b276baabdec6bda21527774f77).
Voice branch feature/voice-whisper is clean. Main develop remains83314ff9 with its
mixed work preserved/index empty. No push or hardware execution.

Classification: **203/203 software tests PASS; seven retained PCM utterances
recognized including three STOP; actual microphone startup and all four directional
intents observed. Full live spoken STOP verification INCOMPLETE.** No statistical
recognition reliability, acoustic STOP bound or physical motion acceptance.

Actual microphone evidence:
`evidence/B_LITE/M9_2_VOICE/indoor_offline_mic_verify_20261216_01/run_once/`.
Actual exit2/elapsed90.094081s/operator_budget_expired=true stay unchanged. Launcher
intentionally interrupted at its90s operator budget; no spontaneous runtime failure:
first_exception/unhandled_timeout null, both workers exit0, no FAIL_CLOSED. The
post-shutdown “worker process not alive” health text describes cleanup, not a new
first cause. Startup READY69 warm/89 total frames,1688 startup saturated samples
discarded by stabilization, noise.002408622, threshold.008, rejection ceiling.020.
Gain before/after0.19, unchanged during the run.

Correct pending intents occur in order Forward, Left, Right, Go back. Three LOCAL
MOCK confirmations completed; Backward pending4 was interrupted and unconfirmed.
The sole STOP event is reason Ctrl+C/EOF from supervisor interruption. **It is not
live spoken STOP evidence.**24 transcripts include incomplete/capped/rejected/stale
results; this is not a perfect-attempt accuracy score or complete planned mic test.

The existing indoor correction is retained byte-identical to the203-case tested
implementation; no extra VAD optimization or broad recognition rerun. Checkpoint
contains source/tests, the explicitly tracked original44s PCM fixture, exact live
raw files, software log and retained-file ASR reports. Original evidence is retained
in place and copied byte-identical into the Voice checkpoint.

## Preservation and restoration

Previous tags/commits remain unchanged:

- demo-voice-pc-offline-v1:537a0c5bf3e8c35fd71f75a58cd206f3804d1c60.
- demo-voice-pc-offline-v2:3cf6a8dec29d4907b1e7bbf901452e9f1d7c6d89.

New source archive (Voice repository):
`archives/voice_pc_indoor_v3_20261216/voice_pc_indoor_v3_source.tar.gz`,1020227 bytes,
101 members, SHA256
`cd18c6a286c800bb8c50bae0f89bc4bb04db2f45ee4617b420ad61bbdf62f6f4`.
Exact Git-blob comparison, fresh-directory extraction and restored CLI help PASS;
no inference/mic/UDP executed during restoration. Archive stays separately local
with exact-directory Git info/exclude entry; a tag alone does not carry that archive.
Original V1 dependency/model archive and V2 source archive remain unchanged.

Full source/dependency restore instructions are committed in the Voice repository
at `docs/testing/VOICE_PC_INDOOR_V3_CHECKPOINT.md`. Restore source and the retained
V1 dependency archive to separate fresh directories; do not overlay old source onto
v3 or reset either working tree. No dependencies downloaded/rebuilt in this task.

Checkpoint receipts/live closeout/inventory are in
`evidence/B_LITE/M9_2_VOICE/indoor_checkpoint_20261216_01/`.
The first checkpoint command completed commit/tag/archive/restore but caught the
new archive as untracked at its final clean-status assertion. This bookkeeping
interruption is recorded separately; an exact local exclude fixed it without
another commit/tag or any source change. Final worktree clean/restore PASS.

## Next scope

Completed [text logical VM-OFF START/STOP](B_LITE_VOICE_TEXT_VM_OFF_CLOSEOUT.md)
stays accepted; do not repeat it. [One new spoken VM-OFF session](B_LITE_VOICE_SPOKEN_V3_VM_OFF_RUNBOOK.md)
is prepared and fully dry-run with mocks, including USB metadata preflight and
one-attempt guards. No hardware execution by Codex, no powered approval. Remaining
live short spoken STOP is tested idle/pending before the single spoken confirmed
Forward+existing200ms timer STOP; do not wait for ASR STOP during active VM-OFF
with unchanged Monitor440ms. No new diagnostic campaign/reset/readback/optimization.
