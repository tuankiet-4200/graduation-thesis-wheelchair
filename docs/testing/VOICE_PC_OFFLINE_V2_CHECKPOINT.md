# Voice PC offline v2 source checkpoint —16December2026

Annotated tag `demo-voice-pc-offline-v2`, branch feature/voice-whisper; local only.
Preserves the approved bounded VAD reacquisition implementation and latest actual
mic evidence. Original V1 checkpoint537a0c5b/tag/archive and HAND83314ff9/tag/archive
are unchanged. Classification: software-verified and offline microphone
functional-observed, with environmental calibration limitations. No statistical
reliability or hardware motion acceptance. See [complete handover](../../CODEX_HANDOVER.md).

196 PC cases/28 startup cases retained PASS; implementation matches the exact
retained test receipt. No repeated tests/build were necessary for this checkpoint.
Third actual session home_mic_NqJwBY reached READY, Forward/Go back pending, two
expiry events/no confirmation/START. Operator-confirmed Ctrl+C caused exit2;
LOCAL exit STOP, workers exit0/no fatal exception. Previous two failures/raw exits
are copied unchanged under evidence/VOICE_PC_OFFLINE_V2/session_20261216_01/raw.
Operator reports loud conversation in first noisy failure. No further VAD tuning.

## Restoration: source and dependencies in separate fresh folders

The new local source archive is
`archives/voice_pc_offline_v2_20261216/voice_pc_offline_v2_source.tar.gz`.
It contains the exact tag's complete tools/voice tree, checkpoint/handover/status
and retained verification/evidence. SHA256 sidecar sits beside it. This archive
contains no rebuilt/downloaded dependencies. Keep the original V1 full dependency
archive too: `archives/voice_pc_offline_20261216/voice_pc_offline_payload.tar.gz`,
85771481 bytes, SHA256af939bf3134d4e296781b93f6ef8464583a239a8e2801d361773c622c17343d9.
Git tags alone do not carry these ignored local archives. Copy both on transfer.

No checkout/reset, overwrite or device access:

```bash
cd /home/kietnt/Projects/graduation-thesis-voice
(
  set -eu
  VOICE_ORIGINAL=$PWD
  sha256sum --check archives/voice_pc_offline_v2_20261216/voice_pc_offline_v2_source.tar.gz.sha256
  VOICE_SOURCE=$(mktemp -d /tmp/voice_v2_source_XXXXXX)
  tar -xzf archives/voice_pc_offline_v2_20261216/voice_pc_offline_v2_source.tar.gz -C "$VOICE_SOURCE"
  VOICE_DEPS=$(mktemp -d /tmp/voice_v2_deps_XXXXXX)
  python3 -B "$VOICE_ORIGINAL/docs/testing/evidence/VOICE_PC_OFFLINE/session_20261216_01/verify_archive.py"     --restore "$VOICE_DEPS" --report "$VOICE_DEPS/restoration_verified.json"
  PYTHONPATH="$VOICE_SOURCE/tools/voice" python3 -B -m voice_control --help
  printf 'Source=%s\nDependencies=%s/dependencies/whisper.cpp\n' "$VOICE_SOURCE" "$VOICE_DEPS"
)
```

The base verifier restores old source into the **separate** dependency folder;
run current code only from VOICE_SOURCE. Do not overlay the old archive onto v2.
Before any later operator microphone run, set PYTHONPATH to restored tools/voice,
--whisper-cli/--model to restored dependencies/whisper.cpp paths, and library
paths as documented in V1. Do not blindly source original absolute demo.env when
using a relocated restore. System Ubuntu ABI/ALSA/Python dependencies still apply.

The source archive is verified against every selected Git blob and extracted into
a new disposable directory; current CLI --help only is executed, no microphone,
Whisper inference or UDP. Archive hash/commit/tag/restoration result are recorded
in the main wheelchair evidence directory
`docs/testing/evidence/B_LITE/M9_2_VOICE/vad_reacquisition_checkpoint_20261216_01/post_checkpoint.json`.

Next work is completion of independent Voice VM-OFF device integration with NEW
PC v2 hashes/session, actual mode ACK and existing safety gates. Do not reuse the
old aborted run or old preflight source hash. No firmware operation required.
