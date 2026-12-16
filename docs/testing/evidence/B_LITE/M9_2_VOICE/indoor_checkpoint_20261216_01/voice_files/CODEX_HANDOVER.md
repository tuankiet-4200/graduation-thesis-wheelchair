**16December indoor VAD checkpoint — partial live microphone observations retained.**
Local tag `demo-voice-pc-indoor-v3` resolves the source checkpoint; V1/V2 tags and
archives remain unchanged.203/203 software tests and seven retained PCM utterances
(including3 STOP) PASS. Actual offline mic: READY69 warm/89 total frames,1688 startup
rail samples handled, noise.002408622/threshold.008/ceiling.020. Forward/Left/Right/
Go back each produced a correct pending intent;3 LOCAL MOCK confirmations. Backward
pending4 remained unconfirmed when launcher90s operator budget expired. Actual exit2
and90.094081s preserved; first_exception/unhandled_timeout null, workers exit0.
Only STOP event is shutdown Ctrl+C/EOF, not spoken STOP. Full live spoken STOP
verification INCOMPLETE. Capped/rejected/stale transcripts retained; no statistical
recognition reliability or physical motion acceptance. Retain implementation; no
further VAD optimization/broad recognition rerun. Next is a separate spoken VM-OFF
session with fresh checkpoint hashes/actual ACK/current telemetry and existing
200ms timer STOP, never reuse old ACK/ABORT. See root main-repository handover and
`docs/testing/VOICE_PC_INDOOR_V3_CHECKPOINT.md`. Older states below are historical.

# CODEX HANDOVER —16December2026 — Voice integration next

## First action and scope

Read this file and PROJECT_STATUS before doing anything. **Stop microphone/VAD
optimization. Prioritize completing Voice VM-OFF integration.** Current VAD
reacquisition stays. No firmware build/flash/reset, HAND retest, repeated baseline,
new diagnostic campaign or automatic hardware operation. VM physically disconnected.
Operator alone uses one Wi-Fi interface: Home has Internet, wheelchair-b-lite
SoftAP does not. Provide complete A/B/C commands before switching; minimize visits.
Hardware commands are operator-only and require reviewed scope/approval.

Wheelchair repository: `/home/kietnt/Projects/graduation-thesis-wheelchair`, develop.
Voice repository: `/home/kietnt/Projects/graduation-thesis-voice`, feature/voice-whisper.
They share Git objects/tags but have separate worktrees/indexes. Do not accidentally
stage wheelchair mixed/untracked Voice evidence or unrelated test fixtures.
Only the Voice source checkpoint is authorized in this handover task; no push.

## Current candidate and checkpoints

Classification: **software-verified and offline microphone functional-observed,
with environmental calibration limitations**. No statistical reliability,
bounded acoustic STOP latency, physical Voice motion or full safety acceptance.

Current source checkpoint: annotated `demo-voice-pc-offline-v2`, derived from
`demo-voice-pc-offline-v1` commit537a0c5bf3e8c35fd71f75a58cd206f3804d1c60.
Resolve current commit with `git rev-parse demo-voice-pc-offline-v2^{commit}`.
HAND retained: `demo-hand-rf4-observed-v2`, develop83314ff9d1d7a6675589f1b7210e2d74cf1ffd78.
Do not move old tags. V1 Voice archive and HAND archive remain unchanged; source
v2 archive and exact restoration instructions are in
`docs/testing/VOICE_PC_OFFLINE_V2_CHECKPOINT.md` in the Voice repository.

PC verification retained: **196/196 tests PASS**, including28 startup cases/eight
new cases. Implementation hashes still match the retained test receipt; no rerun
was needed for documentation/checkpoint. Pending/barrier, STOP priority, health,
human console/full JSON, mock isolation and fake localhost device tests retained.
No firmware or actual microphone/network operation by Codex in checkpoint creation.

## Actual microphone outcomes; do not relabel failures

Cross-repository evidence root in wheelchair:
`docs/testing/evidence/B_LITE/M9_2_VOICE/vad_reacquisition_20261216_01/`.

- `home_mic_iUe0OZ`: startup FAIL, required noise threshold.0200704463>.016;
  one reacquisition, no READY, exit2. Operator confirms talking relatively loudly
  with another person during this first noisy attempt. This is operator context,
  not measured acoustic causation; genuine noise rejection stays enabled.
- `home_mic_pE59XL`: startup FAIL, calibration not quiet (speech/transient),
  no READY, exit2. Retain separately; do not infer a unique hardware cause.
- `home_mic_NqJwBY`: quieter third session,37.836s. READY, LOCAL MOCK—NO UDP/
  NO MOTOR; warmup67/source startup87 frames(1.74s sample time), zero reacquisitions.
  Forward and complete Go back→BACKWARD each produced one pending. Both expired
  after~10s; no CONFIRM_RESULT/automatic confirmation/START. Incomplete or stale
  Go back results were discarded; they did not grant pending authority.
  LOCAL STOP reason `Ctrl+C/EOF`, App exit2. **Operator explicitly confirms Ctrl+C**;
  both workers exit0, first_exception/unhandled_timeout null, no FAIL_CLOSED.
  Post-shutdown health text “worker process not alive” is cleanup context, not
  evidence of spontaneous worker failure. Operator reports `/cancle` typo;
  HELP events do not prove `/cancel` execution. This run proves no spoken STOP.

The third run observes quiet-environment startup/recognition, not statistically
measured reliability or successful live reacquisition (count0). The earlier first
attempt did reacquire once then correctly rejected noisy calibration. Automated
coverage establishes bounded logic, not universal microphone startup success.

## Frozen PC behavior

English Whisper tiny.en, v1.8.2 CPU Release, beam5/best5, initial prompt OFF.
Persistent dependency root `/home/kietnt/Projects/voice-whisper-deps/whisper.cpp`.
Model SHA256921e4cf8686fdd993dcd081a5da5b6c365bfde1162e72b08d75ac75289920b1f.
Five intents/11 whole phrases: forward/go forward/go straight; backward/backwards/
go back; turn left/left; turn right/right; stop. No fuzzy/substring/implicit confirm.

Startup: minimum50 warm frames, initial stability by100;10 stable frames then20
quiet calibration frames. Calibration stability loss discards partial calibration
and window, reacquires10 entirely new stable frames then20 new calibration frames.
Fixed absolute120-frame/2.4s source budget, unchanged5s app watchdog; no restart,
renewal or startup audio reaching ASR. All DC/saturation/noise thresholds unchanged.
Quiet until READY; retain volume27%. No more tuning requested.

Preserve explicit10s confirmation, STOP priority,2s original audio age,
independent50ms heartbeat/UDPv2 source-age contract, fail-closed uncertainty,
ASR2s watchdog and only existing bounded idle timeout recovery, Voice4s cap.
Keep human console separate from detailed JSON; no tee for persistent mic.
`--offline-mic --device-profile MOCK_ONLY` creates no UDP authority.

## Firmware and HAND limits (retain exact deployed images)

Final RF4 manifest (wheelchair):
`docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/two_stage_20261215_01/final_manifest.json`
SHA2566316f535774e1f1ecbc0b3f8bf7bb224aed077706714f4eba744867434254025.

| Board | Bytes | Application SHA256 |
|---|---:|---|
| Hand |772608|f5dfbd47b07f862af4a60e8a2fb478f66fa37883b1618f5fa4b05d79bd468550|
| Bridge |811344|d17b297147e03b3f443e7e9ecb009b12225634109a205a5d295e113c61f4e1a3|
| STM32 Option C |38092|1bfef6812cfd4ce18af778609ea82a28e7548d3b69043e16b54783f220e5e647|

Prior full deployment identity PASS is retained/reused, no redundant readback.
STM32 remains final authority. UART120/160/200ms, queue20ms, Monitor startup440ms,
PWM20%, source exclusion, STOP, fault handling and no stale restart remain.
HAND: operator observed correct F/B/L/R, same-hold Neutral/direction transitions,
dead-man STOP; intermittent unexpected STOP persists. Instrumented motor acceptance
incomplete/communication reliability limited. Zero-incident baseline FAIL, both
rehearsal FAIL/INTERRUPTED and passive admission FAIL remain;85–90% informal estimate
is not measured. No rollback, HAND optimization or zero-incident prerequisite.

## Completed VM-OFF Voice scope and next work

Latest hardware session (wheelchair):
`docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_checkpoint_vmoff_continue_20261216_01/`.
Fresh actual VOICE ACK outcome10/selected4/state0, output-off admission/AP PASS.
Actual idle central UDP STOPPED/VOICE/IDLE/active0/empty token, RTT41.441546ms.
154 snapshots: no START/authority/output/hard fault, STOP+1, soft/resync/hard/UART/
parser/overflow unchanged. Microphone then failed startup before READY/ASR;
ABORT.json and capture FAIL/INTERRUPTED remain immutable. No VM-OFF Forward yet.
Pre-ACK startup fragments were retained separately; do not count fragments as
independent physical resets. Unexpected reset/panic after fresh ACK aborts.

Next conversation should prepare ONE short new VM-OFF continuation, not rerun
microphone optimization or the HAND baseline:

1. Offline compatibility/preflight pins v2 commit/source hashes and reuses RF4
   identity. Existing session/preflight hashes reference537a0c5b and MUST NOT be
   rewritten or bypassed. New unique evidence folder; preserve old ABORT/failures.
2. Supply complete Terminal B/A/C commands while on Home Wi-Fi. Open console once,
   fresh actual VOICE ACK; reuse snapshot-only88+45 schema/current5s output-off
   admission. Abort post-ACK reset/panic, mode loss, fault, telemetry/output failure.
3. One AP visit, power save off (`nmcli` accepts disable/2). Reuse completed idle
   UDP STOP result; no redundant campaign. Any necessary new restrictive STOP is
   recorded as a new connectivity action, not a repeated acceptance requirement.
4. Persistent real mic over device UDP: pending then exact `/cancel`, idle spoken
   STOP must receive actual central confirmation, `/quit`. No movement confirm in
   this persistent VM-OFF step; no offline MockSink acceptance substitute.
5. Fresh existing safe gate; one push-to-talk Forward with explicit confirmation
   and existing `--vmoff-check stop` timer200ms. Verify actual central ACCEPTED then
   STOPPED, correlate central start/stop/proof/counters and inhibited settled tail.
   Timer is not measured/guaranteed STOP latency. VM absent, Monitor440ms still
   applies: do not wait for spoken ASR STOP after START, clear faults or bypass it.
6. Return Home, offline/raw closeout. Powered testing needs separate approval.

Main existing runbook `docs/testing/B_LITE_VOICE_CHECKPOINT_VM_OFF_RUNBOOK.md` is
historical/ABORTED; adapt only approved next scope and update hashes into a NEW
session. No stale ACK/authorization reuse. Other references in main repository:
`B_LITE_VOICE_VAD_REACQUISITION.md`, `B_LITE_VOICE_PC_OFFLINE_CLOSEOUT.md`,
`B_LITE_VOICE_PHYSICAL_INTEGRATION_RUNBOOK.md` under docs/testing.

## Resume constraints

Do not run hardware commands automatically. No further firmware/source changes,
rebuild/flash/reset, broad diagnostic campaign, microphone tuning or push is
approved by this checkpoint task. A subsequent task must follow operator approval.
Main worktree has unrelated/mixed uncommitted docs/evidence/test fixtures; preserve
all and never `git add -A`, reset/clean/stash/discard to simplify checkpointing.
