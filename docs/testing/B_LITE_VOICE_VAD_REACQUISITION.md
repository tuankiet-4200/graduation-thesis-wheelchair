**16December latest operator verification:** third quieter session home_mic_NqJwBY
reached READY and recognized Forward/Go back→BACKWARD; both pending confirmations
expired/no START. App exit2 is operator-confirmed Ctrl+C (log Ctrl+C/EOF, workers
exit0, no first_exception/FAIL_CLOSED). LOCAL STOP is exit-related; no spoken STOP
acceptance inferred. Two preceding calibration failures preserved, first occurred
while operator reports loud conversation. Retain VAD; candidate software-verified
and offline microphone functional-observed, with environmental limitations.
[Current handover and VM-OFF integration priority](../../CODEX_HANDOVER.md).

# Bounded VAD calibration stability reacquisition —16December2026

Implemented in the real PC repository `/home/kietnt/Projects/graduation-thesis-voice`.
This is an uncommitted correction after the preserved `demo-voice-pc-offline-v1`
checkpoint, not an alteration of that tag/archive. No hardware or actual microphone
operation by Codex. All RF4 firmware unchanged; VM physically disconnected.

## Completed hardware scope, failed microphone scope

Original continuation:
`evidence/B_LITE/hardware/m9_2_voice/voice_pc_checkpoint_vmoff_continue_20261216_01/`.
All490 existing files, including `ABORT.json`, preserved/hash-indexed before edits.
Fresh actual mode ACK: request1/outcome10/selected4/state0, session
`db640a10ca96e757` at04:31:26.589168UTC. Existing output-off admission and AP
connectivity passed. Restrictive idle central UDP STOP returned STOPPED/VOICE/IDLE/
active0/empty token, PC session `d201f4914037450198e04da3cf24e20c`, request1,
RTT41.441546ms at04:34:08. This closes only idle PC-to-Bridge-to-STM32 STOP ACK/
connectivity scope; it proves no active-motion or physical STOP acceptance.

Capture:154 snapshots from04:33:49.977103 to04:34:37.053012UTC. START delta0,
ICR START0, STOP+1; soft/resync/hard/UART/parser/overflow all+0. All sampled
`authorized`, `intent`, drive permit, STBY, CCR1/2, PI, faults, ICR fault and
FIRST_FAULT valid remain0. No recognition/pending/confirmed movement was attempted.
Snapshot sampling is not a continuous physical measurement.

Microphone started04:34:35.660876UTC; capture AudioError published at monotonic
2235.010922309, FAIL_CLOSED04:34:37.002221UTC, actual app exit2. First cause is
`VAD startup signal lost stability during calibration; no READY`, not a spontaneous
ASR failure. ASR sequence0/no inference. The C wrapper latched ABORT at
04:34:37.108503UTC, followed by A/B shutdown. Raw FAIL/INTERRUPTED capture and
console closure/error remain unchanged. Full VM-OFF command/STOP integration is
incomplete; no physical motion or spoken ACTIVE STOP acceptance is inferred.

## Evidence-backed condition

Warm-up discarded50 frames/1s, with905 saturated samples in the startup history.
The first calibration frame was DC−267.425/RMS69.1863 PCM, unsaturated and within
absolute DC327.68. The updated10-frame DC range became
13.675−(−267.425)=281.1>262.144 PCM. The implementation rejected immediately,
before noise calibration could complete. This is a stability-boundary transition,
not evidence of ambient excessive noise, wrong packet timing or an ASR defect.
Underlying audio-device/driver cause and later settling time remain unmeasured.

Only frame statistics were retained for this failure. The regression fixture
`tools/voice/tests/fixtures/vad_startup/calibration_transition_stats.json` reproduces
the exact recorded DC/RMS/saturation transition through the production startup
state logic. Missing earlier/later frames are explicitly synthetic quiet statistics.
This is **not raw PCM replay**. Earlier retained raw WAV fixtures remain unchanged.

## Minimal correction and unchanged limits

Only pre-READY startup processing changes:

- A stability loss clears all partial calibration RMS/statistics/noise-floor and
  the previous stability window. The invalid frame is discarded too.
- Reacquisition requires10 entirely new stable20ms frames, then20 consecutive
  valid quiet calibration frames; the transition frame does not count as calibration.
- The absolute maximum remains120 frames/2.4s of original source sample time,
  including every discarded attempt. Original initial warm qualification by100
  frames/2s and minimum50 frames/1s remain. The deadline is fixed at the first frame;
  source-time gaps/frame count, repeated loss or `flush` cannot renew it.
- READY may complete on the final allowed frame only with full valid calibration.
  Otherwise startup failure is latched; no later quiet input revives it.
- Original app startup5s, capture stall/backlog guard, worker health/fail-closed,
  ASR watchdog, all DC/saturation/stability/energy/noise thresholds and source audio
  timestamps stay unchanged. No process restart. No startup audio reaches ASR,
  pre-roll or command production. ACTIVE behavior is unchanged.

No change to grammar/confirmation, UDP/50ms heartbeat, source freshness, device
communication deadlines or4s motion limit. Small bounded diagnostics retain the
reacquisition count, discarded-frame count, last invalid window and fixed deadline;
no high-frequency logging or raw audio capture was added.

PC changed files: `voice_control/interactive_audio.py`, `tests/test_vad_startup.py`,
the statistics JSON fixture (under `tools/voice`), `docs/MIC_RUNTIME.md` and PC
PROJECT_STATUS. Main repo adds this closeout/evidence/status and superseding notes
only. Existing checkpoints/archives preserved; no commit/push.

## Verification and limits

28 focused startup cases pass, including actual retained old PCM fixtures,
recorded-statistics transition followed by synthetic stable input, complete new
calibration, repeated loss, late qualification without enough time, elapsed-source
clock gaps, saturation, excessive noise/speech, no premature READY or startup audio
leak, and short80ms STOP-like energy after reacquisition. The obsolete immediate-
rejection expectation was updated to the explicitly approved bounded behavior;
no previous test case was removed. The full relevant PC result is recorded in
`evidence/B_LITE/M9_2_VOICE/vad_reacquisition_20261216_01/verification.json`.

For the recorded-statistics construction, successful READY is at frame81/1.62s;
that is a synthetic regression outcome, not measured settling of the failed stream.
Persistent invalid input still fails. Candidate fit to the real microphone needs
one operator offline run below. No physical/acoustic STOP latency was measured.

## One short offline microphone verification — operator only

Home Wi-Fi; VM physically disconnected; volume27%; no A/B, ESP32, UDP or mode ACK.
Stay quiet until READY. One run only; retain failure and stop, no gain/deadline
adjustment or automatic retry. The command clearly selects local MockSink.

```bash
cd /home/kietnt/Projects/graduation-thesis-voice
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools/voice
source tools/voice/demo.env
(
set -e
VOICE_STARTUP_LOG=$(mktemp -d /home/kietnt/Projects/graduation-thesis-wheelchair/docs/testing/evidence/B_LITE/M9_2_VOICE/vad_reacquisition_20261216_01/home_mic_XXXXXX)
printf 'Evidence: %s/events.jsonl\n' "$VOICE_STARTUP_LOG"
set +e
python3 -B -u -m voice_control --interactive-mic --offline-mic --device-profile MOCK_ONLY \
  --console human --event-log "$VOICE_STARTUP_LOG/events.jsonl" \
  --whisper-cli "$VOICE_WHISPER_CLI" --model "$VOICE_MODEL" --threads 2 --device default \
  --asr-timeout 2 --vad-rms .008 --vad-endpoint .20 --clip-cap 2
VOICE_STARTUP_RC=$?
printf '%s\n' "$VOICE_STARTUP_RC" > "$VOICE_STARTUP_LOG/app_exit.txt"
printf 'App exit=%s; evidence=%s\n' "$VOICE_STARTUP_RC" "$VOICE_STARTUP_LOG"
exit "$VOICE_STARTUP_RC"
)
```

Require `LOCAL MOCK — NO UDP / NO MOTOR` and READY. Stay quiet5s; say Forward,
require pending, then say a short Stop to cancel pending without confirmation.
Finish `/quit` (normal exit0). Review AUDIO_STARTUP statistics/first exception,
reacquisitions/discarded frames and thresholds. No /confirm or network test needed.
This short check validates startup/local interaction only. Do not resume the old
aborted hardware session or bypass its source-hash gate: production source is now
newer than the checkpoint preflight. Any later hardware continuation needs updated
PC hashes/new session and separate operator approval; no new firmware deployment.
