#!/usr/bin/env bash
# Standalone persistent microphone; operator selects VOICE and controls motor VM.
set -euo pipefail
VOICE_REPO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../../.." && pwd)"
cd "$VOICE_REPO_ROOT"
source tools/voice/demo.env
VOICE_PYTHON="${VOICE_PYTHON:-/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python}"
test -x "$VOICE_PYTHON"
test -x "$VOICE_WHISPER_CLI"
test -f "$VOICE_MODEL"
if [[ -n "${VOICE_LOG_DIR:-}" ]]; then
  test -d "$VOICE_LOG_DIR"
  test ! -e "$VOICE_LOG_DIR/voice_events.jsonl"
else
  VOICE_LOG_DIR="$(mktemp -d "$VOICE_REPO_ROOT/docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_standalone_XXXXXX")"
fi
printf 'VOICE PC: 4 threads; ASR 2s/freshness unchanged. VM disconnected initially.\nLog: %s\n' "$VOICE_LOG_DIR/voice_events.jsonl"
printf 'READY is microphone readiness; require actual central VOICE ACK separately.\n'
PYTHONPATH="$VOICE_REPO_ROOT/tools/voice" "$VOICE_PYTHON" -B -m voice_control.network_preflight \
  --log "$VOICE_LOG_DIR/network_preflight.json"
PYTHONPATH="$VOICE_REPO_ROOT/tools/voice" exec "$VOICE_PYTHON" -B -u -m voice_control \
  --interactive-mic --whisper-cli "$VOICE_WHISPER_CLI" --model "$VOICE_MODEL" \
  --threads 4 --device default --asr-timeout 2 \
  --console human --event-log "$VOICE_LOG_DIR/voice_events.jsonl" \
  --udp 192.168.4.1:8765 --device-profile B_LITE_DEVICE --udp-timeout 0.15
