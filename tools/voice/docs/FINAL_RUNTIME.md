**20December update:** current standalone candidate uses four threads, selected
by retained-PCM comparison (median1.131s vs1.607s with two). ASR2s/audio freshness2s,
VAD/decoder/confirmation/STOP/authority remain unchanged. Run
`bash tools/voice/scripts/run_device_mic.sh` from active develop. Original V3 and
two-thread results/examples below remain historical; new live/powered acceptance
is pending. [Review/procedure](../../../docs/testing/M10_VOICE_LATENCY_CORRECTION_VI.md).

**16December PC offline development closed:** actual microphone alias validation
successful; exit2 followed operator Ctrl+C with no fatal worker failure. Current
runtime and aliases are frozen for local demo-voice-pc-offline-v1. No further
recognition optimization or repeated offline campaign requested. Restoration and
closure: `docs/testing/VOICE_PC_OFFLINE_CHECKPOINT.md` at repository root. Physical
motor integration remains separate; historical next-test commands below are retained.

**16December alias follow-up:** successful real offline7m36s runtime retained as
baseline;11 exact phrases/five intents now supported, prompt remains disabled.
[Current short alias validation and baseline information](COMMAND_ALIASES.md).
Runtime/stabilization/timeout policy below remains unchanged; no additional long
stability campaign required for the vocabulary-only change.

# Final PC Voice runtime —16 December2026

The real offline mic run home_mic_4nEfZL reached READY, recognized all four intents,
processed spoken STOP and five local confirmations; later inference exceeded2s.
That FAIL remains FAIL. No actual vehicle/STM32 acceptance follows from MockSink.

A typed InferenceTimeout is eligible for exactly ONE idle utterance recovery per
application lifetime. The CLI process must be killed/reaped with recorded PID,
exitcode, argv, elapsed time and diagnostic tail. Cleanup is bounded200ms; failure
to reap is fatal. The ASR worker requests an owner decision, does not self-resume,
and keeps the existing500ms idle-health deadline while waiting. The owner checks
before consuming STOP: client must be absent (no ARM/START/active/pending transport),
not blocked/paused/failed, health valid, timeout/STOP serials consistent. Pending
is cleared, old queues/timestamps invalidated, fresh speech+confirmation required.
Existing current-PC session authority only is assessed; this does not assert
remote physical standstill, clear faults or waive STM32's independent gates.

ACTIVE/outstanding ARM/START/uncertainty, capture/process failure, unverified
cleanup, missing owner ACK or a second timeout remains fail-closed. No heartbeat
is silently renewed during unsafe recovery, no worker restart/automatic START.
After safe idle recovery, a fresh200ms quiet boundary must arrive within1s;
old utterance tails are discarded. Failure to obtain quiet is fail-closed.
There is no timeout/communication deadline increase: inference2s, health500ms/
original busy timeout+.25, audio age2s, confirmation10s, KEEP50ms and Voice4s stay.

Status uses actual capture/ASR flags, updates in place at most5Hz and logs changes.
PENDING/current confirmation ID has priority over RECORDING/RECOGNIZING and stays
readable while typing. Blank/known noise stays file-only; incomplete/unsupported/
stale feedback is a short rate-limited toast, not raw JSON scrolling. Recovery
quiet wait/STOPPED/BLOCKED are explicit. No animation or fake activity timer.
Pre-roll200ms (160ms before40ms onset), unchanged endpoint200ms/cap2s. Capped clips
and their tails cannot authorize movement; STOP keeps its restrictive bypass.
The old100ms pre-roll held only60ms before the40ms onset. More leading context is
a conservative change, not proof that previous rejection was phoneme truncation.

Whisper1.8.2/tiny.en/English/beam5/best-of5 remain unchanged. On two retained
speech clips and one quiet clip, greedy saved~60ms but covered too little input
to establish quality; no-fallback showed no clear improvement. No new model,
dependency, fuzzy grammar mapping or inference timeout increase.

## One operator offline acceptance run

Home Wi-Fi, VM physically disconnected, microphone volume27%; no Terminal A/B,
ESP32, mode ACK or Internet dependency needed. Do not pipe console through tee.
Keep quiet until startup qualification/READY; use natural short commands with a
pause afterward. Full JSON evidence is separate. Do not run old diagnostic helpers.

```bash
cd /home/kietnt/Projects/graduation-thesis-voice
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools/voice
source tools/voice/demo.env
(
  set -e
  test -x "$VOICE_WHISPER_CLI"
  printf '%s  %s\n' 921e4cf8686fdd993dcd081a5da5b6c365bfde1162e72b08d75ac75289920b1f "$VOICE_MODEL" | sha256sum --check
  VOICE_FINAL_DIR=$(mktemp -d /home/kietnt/Projects/graduation-thesis-wheelchair/docs/testing/evidence/B_LITE/M9_2_VOICE/final_pc_runtime_20261215_01/home_mic_XXXXXX)
  printf 'Evidence: %s/events.jsonl\n' "$VOICE_FINAL_DIR"
  set +e
  python3 -B -u -m voice_control --interactive-mic --offline-mic --device-profile MOCK_ONLY \
    --console human --event-log "$VOICE_FINAL_DIR/events.jsonl" \
    --whisper-cli "$VOICE_WHISPER_CLI" --model "$VOICE_MODEL" \
    --threads 2 --device default --asr-timeout 2 --vad-rms .008 --vad-endpoint .20 --clip-cap 2
  VOICE_FINAL_RC=$?
  printf '%s\n' "$VOICE_FINAL_RC" > "$VOICE_FINAL_DIR/app_exit.txt"
  printf 'App exit=%s\n' "$VOICE_FINAL_RC"
  exit "$VOICE_FINAL_RC"
)
```

Use one~6-minute run to cover the earlier4m16s failure horizon, not a statistical
reliability claim. Require LOCAL MOCK—NO UDP/NO MOTOR and READY. Repeat Forward,
Backward, Turn left, Turn right naturally, check RECORDING/RECOGNIZING/current
PENDING then confirm the correct ID only; acceptance must say LOCAL ONLY. Test
spoken Stop while pending and keyboard /stop, cancel, original10s expiry and
identical repeated command not extending its deadline. Let pending remain while
silent; noise must not cancel it. Finish /quit. Do not deliberately load CPU or
force a timeout. If one natural timeout safely recovers, require pending cleared,
a quiet pause, then new speech/ID; no old confirmation may work. Any BLOCKED,
second timeout or worker failure ends the run: preserve files, no restart loop.

Review ASR_TIMEOUT/ASR_RECOVERED/FAIL_CLOSED, LIVE_STATUS, incomplete/end_reason,
original audio timestamps, ASR/result-age fields and final worker diagnostics.
Local results are not STM32 motion/ACTIVE or physical STOP acceptance. Actual
spoken STOP remains around inference time; keyboard and physical cutoff are
independent fallbacks for future separately approved vehicle work.
