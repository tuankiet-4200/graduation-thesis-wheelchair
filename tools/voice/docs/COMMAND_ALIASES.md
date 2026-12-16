**16December PC offline development closed:** actual microphone alias validation
successful; exit2 followed operator Ctrl+C with no fatal worker failure. Current
runtime and aliases are frozen for local demo-voice-pc-offline-v1. No further
recognition optimization or repeated offline campaign requested. Restoration and
closure: `docs/testing/VOICE_PC_OFFLINE_CHECKPOINT.md` at repository root. Physical
motor integration remains separate; historical next-test commands below are retained.

# PC Voice exact aliases —16 December2026

Five intents,11 exact whole-utterance phrases. This is a usability vocabulary
change, not new movement semantics or a pronunciation/fuzzy-matching repair.

| Intent | Accepted whole utterances | Unchanged semantics |
|---|---|---|
| FORWARD |forward / go forward / go straight|continuous request, firmware cap4s|
| BACKWARD |backward / backwards / go back|continuous request, firmware cap4s|
| TURN_LEFT |turn left / left|target90°, existing bound|
| TURN_RIGHT |turn right / right|target90°, existing bound|
| STOP |stop|restrictive priority, no confirmation|

For non-native pronunciation, try **Forward / Go back / Left / Right / Stop**.
Each recognized movement still requires the exact current `/confirm ID` within
its original10s. Alias repeats for the same intent do not extend that deadline.
Conflicts, negation, extra words and partial/compound phrases are rejected, e.g.
`do not go back`, `left and right`, `all right`, `go back two meters`. No substring,
fuzzy matching, automatic confirmation, incomplete-audio movement or stale replay.
`Packwood`, `to left` and `Turned right` remain unsupported; do not reinterpret them.
Recognition that loses a spoken negation can still yield a valid transcript:
parser guarantees concern the full transcript, not perfect understanding of audio.
The operator must check the displayed intent before confirming.

Initial prompt is **disabled**. Installed whisper.cpp v1.8.2 supports `--prompt`,
but the candidate benchmark accepted2/2 retained Forward clips without prompt
and1/2 with prompt (`forward,` rejected by strict punctuation policy). Decoder
negative samples (quiet/silence/noise/unsupported human speech) yielded0/5 command
candidates per configuration; not a false-positive rate guarantee. Median total
CLI latency1.100s unprompted/1.194s prompted. No retained non-native Backward/Left/
Right audio exists to establish benefit. Keep tiny.en, beam5/best5/VAD/stabilization/
endpoint/cap/timeout/recovery/heartbeat/communication settings exactly unchanged.

Baseline before edits: a hash-indexed archive and empty-directory restore verifier
are retained in the main repo's recognition_usability_20261216_01/baseline. It
contains the successful functional runtime and94-transcript/7m36s offline session;
no Git commit/tag or source rollback was performed. The old session's17 pending/
14 confirmations/one recovered timeout/4 local STOP events remain local evidence,
not STM32/physical motor acceptance. All original failure evidence stays original.

## One short offline operator validation

Home Wi-Fi, volume27%, VM physically disconnected. One terminal only, no boards,
SoftAP visit or Terminal A/B. No tee. Keep quiet through existing startup/READY.

```bash
cd /home/kietnt/Projects/graduation-thesis-voice
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools/voice
source tools/voice/demo.env
(
  set -e
  test -x "$VOICE_WHISPER_CLI"
  printf '%s  %s\n' 921e4cf8686fdd993dcd081a5da5b6c365bfde1162e72b08d75ac75289920b1f "$VOICE_MODEL" | sha256sum --check
  VOICE_ALIAS_DIR=$(mktemp -d /home/kietnt/Projects/graduation-thesis-wheelchair/docs/testing/evidence/B_LITE/M9_2_VOICE/recognition_usability_20261216_01/home_mic_XXXXXX)
  printf 'Evidence: %s/events.jsonl\n' "$VOICE_ALIAS_DIR"
  set +e
  python3 -B -u -m voice_control --interactive-mic --offline-mic --device-profile MOCK_ONLY \
    --console human --event-log "$VOICE_ALIAS_DIR/events.jsonl" \
    --whisper-cli "$VOICE_WHISPER_CLI" --model "$VOICE_MODEL" \
    --threads 2 --device default --asr-timeout 2 --vad-rms .008 --vad-endpoint .20 --clip-cap 2
  VOICE_ALIAS_RC=$?
  printf '%s\n' "$VOICE_ALIAS_RC" > "$VOICE_ALIAS_DIR/app_exit.txt"
  printf 'App exit=%s\n' "$VOICE_ALIAS_RC"
  exit "$VOICE_ALIAS_RC"
)
```

One2–3min check: require LOCAL MOCK—NO UDP/NO MOTOR and READY. Speak Forward,
Go back, Left, Right with a pause after each; verify intent/current ID, confirm
only correct results (LOCAL ONLY). Try the other proposed aliases once if useful.
Say Stop while a movement is pending; also test keyboard /stop and /cancel.
Optional negative utterances only in this mock: require rejected full transcript;
if ASR changes it into a valid command, do not confirm and retain that error.
Finish /quit. On BLOCKED or second timeout preserve evidence and stop, no retry
loop. Runtime stability was already observed over7m36s; do not repeat a long
stability/diagnostic campaign merely for these exact aliases.

No microphone run by Codex, physical UDP, firmware change/build/flash/reset,
commit or push. HAND RF4 checkpoint remains preserved. After this scoped alias
review, proceed to existing Voice physical-integration preparation with fresh
current-source compatibility and its own separate readiness/approval gates.
