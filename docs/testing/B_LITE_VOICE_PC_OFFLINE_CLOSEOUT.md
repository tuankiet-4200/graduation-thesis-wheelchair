**16December latest operator verification:** third quieter session home_mic_NqJwBY
reached READY and recognized Forward/Go back→BACKWARD; both pending confirmations
expired/no START. App exit2 is operator-confirmed Ctrl+C (log Ctrl+C/EOF, workers
exit0, no first_exception/FAIL_CLOSED). LOCAL STOP is exit-related; no spoken STOP
acceptance inferred. Two preceding calibration failures preserved, first occurred
while operator reports loud conversation. Retain VAD; candidate software-verified
and offline microphone functional-observed, with environmental limitations.
[Current handover and VM-OFF integration priority](../../CODEX_HANDOVER.md).

**16December post-checkpoint correction:** frozen checkpoint/tag/archive below
remain unchanged and recoverable. Current PC worktree has the approved bounded
startup-calibration reacquisition fix (196 PC tests PASS), awaiting one offline
operator microphone check. The RF4 continuation passed idle central UDP STOP ACK
but failed closed before READY/ASR; no command/motor acceptance follows.
[Current correction and evidence](B_LITE_VOICE_VAD_REACQUISITION.md).

# Voice PC development CLOSED —16 December2026

**Functionally validated offline with a real microphone.** Retain exact current
runtime/aliases; no further recognition optimization requested. Physical motor
acceptance, statistical recognition accuracy and bounded acoustic STOP latency
remain unverified. New vehicle integration has independent mode/authority/STOP
gates; local MockSink confirmations are never actual STM32 ACCEPTED.

Latest `recognition_usability_20261216_01/home_mic_F4YdWM`:88.518s, startup/READY,
Forward/Go back/Left/Right/Backward,6 pending/6 LOCAL confirmations within original
10s,2 LOCAL STOP events. Final explicit STOP reason `Ctrl+C/EOF` and operator report
confirm operator interruption; App exit2 remains recorded as2. Both workers exit0,
first_exception/unhandled_timeout null, no ASR timeout/FAIL_CLOSED. A `Stop.`
transcript seq22 correlates with the priority STOP; its later stale-audio record
is due to the already-executed STOP barrier, not lost STOP handling. Improved
usability is operator-observed, not measured as a rate.

Previous `final_pc_runtime_20261215_01/home_mic_m4fytb`:456.027s/7m36,94 transcripts,
17 pending/14 LOCAL confirmations, one verified killed/reaped ASR timeout recovered
in idle,4 LOCAL STOP events, exit0/no fatal worker error. No blanket indefinite
uptime or active-motion timeout recovery claim. All original FAILs/exit codes,
PCM and both successful operator sessions are preserved byte-for-byte.

188 PC tests/1228 shared Java checks passed; actual source hashes still match
that retained receipt. No redundant build/regression campaign in this closeout.
The frozen code retains English tiny.en/beam5/best5/promptOFF,11 exact phrases/
five intents, startup stabilization, VAD/200ms pre-roll/endpoint/cap2s,2s inference,
exactly one owner-verified idle timeout recovery, explicit10s confirmation,
STOP priority/2s audio age/50ms independent heartbeat and UDPv2 safety contract.

## Local checkpoint and recoverability

Voice repo: `/home/kietnt/Projects/graduation-thesis-voice`, branch
`feature/voice-whisper`, local tag `demo-voice-pc-offline-v1`.
Commit `537a0c5bf3e8c35fd71f75a58cd206f3804d1c60` (annotated tag object `34e1fcfc973c404c49027cb1330bfd10ced3dd7a`).
Commit subject: `checkpoint: preserve validated offline voice runtime and command aliases`.
Exact commit/tag object and remaining work status are recorded after creation in
`evidence/B_LITE/M9_2_VOICE/pc_offline_checkpoint_20261216_01/post_checkpoint.json`.
The Voice worktree shares Git objects/tags with wheelchair; only Voice branch
advances. HAND develop83314ff9/demo-hand-rf4-observed-v2/V1 remain unchanged.

Preservation uses the existing local archive strategy. Archive:
`/home/kietnt/Projects/graduation-thesis-voice/archives/voice_pc_offline_20261216/voice_pc_offline_payload.tar.gz`.
85771481 bytes/3329 members, SHA256
`af939bf3134d4e296781b93f6ef8464583a239a8e2801d361773c622c17343d9`.
Full independent extraction/member/model hashes and restored Whisper --help PASS.

Contains complete current PC implementation/test/config/docs/fixtures, newer Voice
success/failure evidence and benchmarks, cross-repo assets/references, exact
Whisper source/executable/local libraries and tiny.en model. No dependency download
or build required to restore those bytes. System Linux/Python/ALSA/standard ABI
libs are recorded, not bundled; no arbitrary-platform portability claim. A Git
tag/clone alone does not carry the local archive; preserve/copy it together.
Tracked restoration commands/inventory/verifier live in the Voice repo:
`docs/testing/VOICE_PC_OFFLINE_CHECKPOINT.md` and
`docs/testing/evidence/VOICE_PC_OFFLINE/session_20261216_01/`.
Restoration exports to a fresh separate folder and refuses conflicting existing
bytes; no checkout/reset/overwrite of either working repo.

## Next manual hardware procedure, VM physically disconnected

[Updated complete A/B/C instructions](B_LITE_VOICE_CHECKPOINT_VM_OFF_RUNBOOK.md).
All commands are prepared before the single AP visit. C Home preflight pins the
new PC checkpoint/current hashes and reused RF4 identity, B opens once/waits5s/
requires actual VOICE ACK, A snapshot-only capture without another firmware
readback. C switches to wheelchair-b-lite with power save off, verifies central
UDP STOP, short real mic pending/cancel/idle STOP without movement confirmation,
then one fresh safe telemetry gate and an existing short spoken Forward/timer
STOP VM-OFF check. Return Home for offline/raw review before separate powered
approval. No HAND retest/zero-soft prerequisite, new firmware/build/flash/reset,
new architecture/helper campaign or automatic execution.

Current firmware: Hand772608/f5dfbd47…, corrected Bridge811344/d17b2971…,
STM Option C38092/1bfef681…. Final manifest6316f535… retained; prior complete
application/bootloader/partition identity evidence verified offline. No redundant
live reflash/readback. Snapshot schema/profile/live output state is checked,
with explicit reused prior identity—not falsely called a new live image readback.

Persistent spoken ACTIVE STOP is not admitted with VM OFF waiting for~1s ASR:
Monitor440ms can correctly fault for absent motor feedback. Existing CLI timer
STOP200ms is used only for logical VM-OFF START/STOP and cannot guarantee packet
or physical stopping latency. Any fault preserves FIRST_FAULT/terminates; no clear,
deadline relaxation or retry to force PASS. Powered testing needs separate review.

No actual microphone/physical UDP/hardware, firmware edit/build/flash/reset or
push by Codex. Local Voice commit/tag only are authorized in this task.
