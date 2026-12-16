# Voice PC offline checkpoint —16 December2026

Tag `demo-voice-pc-offline-v1`, branch `feature/voice-whisper`.
Commit subject: `checkpoint: preserve validated offline voice runtime and command aliases`.

**Functionally validated offline with a real microphone.** No physical motor,
statistical recognition accuracy or bounded acoustic STOP latency acceptance.
Source/configuration frozen; no further recognition optimization requested.

Actual operator sessions in the wheelchair evidence repository:

- `recognition_usability_20261216_01/home_mic_F4YdWM`:88.518s, startup/READY,
  Forward/Go back/Left/Right/Backward,6 pending and6 successful LOCAL confirmations,
 2 LOCAL STOP events, no ASR_TIMEOUT or FAIL_CLOSED. Final STOP reason `Ctrl+C/EOF`
  matches operator Ctrl+C report. App exit2 is operator termination; both workers
  exit0/first_exception null. Retain original exit2, do not relabel it exit0.
- `final_pc_runtime_20261215_01/home_mic_m4fytb`:456.027s/7m36,94 transcripts,
 17 pending/14 LOCAL confirmations, one killed/reaped inference timeout safely
  recovered idle,4 LOCAL STOP events, no fatal worker failure, App exit0.

All local confirmations are offline=true/MOCK_OUTPUT/response=null; no actual
STM32 ACCEPTED. STOP recognition/keyboard/exit remain restrictive. Spoken STOP
latency is affected by segmentation+ASR; no universal acoustic stopping deadline.
The original earlier FAILs and successful/failed calibration PCM are preserved.

188/188 PC tests and1228 Java shared-parser checks passed. Exact implementation
hashes still match the retained receipt; no redundant regression/build campaign
was performed for this documentation/checkpoint task. Tests cover aliases,
negation/conflicts/incomplete/stale speech, timeout/authority/STOP/TTY/logging,
startup and localhost fake UDP/device behavior. No physical test inferred.

Current vocabulary:11 exact whole utterances/five intents:
forward/go forward/go straight; backward/backwards/go back; turn left/left;
turn right/right; stop. No fuzzy matching/implicit confirmation. Prompt disabled:
retained benchmark showed no benefit. English tiny.en, beam5/best5, pre-roll200ms,
endpoint200ms/cap2s, bounded startup stabilization, explicit confirmation10s,
audio age2s, inference2s/one strictly idle recovery, independent heartbeat50ms,
source-age300ms/clock contract and Voice4s device bound retained.

## Exact dependencies and restoration

Persistent Whisper: `/home/kietnt/Projects/voice-whisper-deps/whisper.cpp`.
Revision `4979e04f5dcaccb36057e059bbaed8a2f5288315`, v1.8.2, CPU Release.
Tiny.en SHA256 `921e4cf8686fdd993dcd081a5da5b6c365bfde1162e72b08d75ac75289920b1f`.
Binary/local library hashes, model size, CMake flags and host/system library
identities: `docs/testing/evidence/VOICE_PC_OFFLINE/session_20261216_01/dependencies.json`.

Required local archive (outside Git payload):
`archives/voice_pc_offline_20261216/voice_pc_offline_payload.tar.gz`.
Tracked inventory SHA256/member hashes and restore verifier are in the checkpoint
evidence directory. Archive contains exact current PC source/tests/fixtures/docs,
newer Voice successful/failed evidence and cross-repo references, retained host
UDP test binary, Whisper tracked source/binary/local libraries/model. No hardware
access, firmware rebuild or downloads during preservation. System libc/libstdc++/
libgomp/Python/ALSA are not bundled; compatible x86_64 Ubuntu environment required.
A tag/clone alone is insufficient: copy the matching local archive too.

Verify without changing live files:

```bash
cd /home/kietnt/Projects/graduation-thesis-voice
python3 -B docs/testing/evidence/VOICE_PC_OFFLINE/session_20261216_01/verify_archive.py
```

Restore beside ongoing work; no checkout/reset/overwrite:

```bash
cd /home/kietnt/Projects/graduation-thesis-voice
(
  set -eu
  VOICE_ORIGINAL=$PWD
  VOICE_RESTORE=$(mktemp -d /tmp/voice_pc_offline_restore_XXXXXX)
  git archive demo-voice-pc-offline-v1 | tar -x -C "$VOICE_RESTORE"
  mkdir -p "$VOICE_RESTORE/archives/voice_pc_offline_20261216"
  cp "$VOICE_ORIGINAL/archives/voice_pc_offline_20261216/voice_pc_offline_payload.tar.gz" \
    "$VOICE_RESTORE/archives/voice_pc_offline_20261216/"
  python3 -B "$VOICE_RESTORE/docs/testing/evidence/VOICE_PC_OFFLINE/session_20261216_01/verify_archive.py" \
    --restore "$VOICE_RESTORE" --report "$VOICE_RESTORE/restoration_verified.json"
  printf 'Restored PC tree: %s\n' "$VOICE_RESTORE"
)
```

Payload namespaces: `tools/voice/...` restores PC implementation; `dependencies/
whisper.cpp/...` supplies existing executable/libs/model, relocatable with the
library directories in LD_LIBRARY_PATH; `wheelchair_repository/...` restores raw
cross-repo evidence/test assets without touching the actual wheelchair worktree.
Verifier executes only saved whisper-cli --help with restored libraries, never
inference/microphone/network. To run restored PC later, set PYTHONPATH to restored
tools/voice and point --whisper-cli/--model to restored dependencies; do not reuse
absolute original demo.env unless restoring to those original paths explicitly.
Model/source CLI exact restore does not assert ABI portability or recognition rate.

## Next integration

Current RF4 firmware remains Hand772608/Bridge811344/STM Option C38092. HAND tag
`demo-hand-rf4-observed-v2`/commit83314ff9 remains unchanged on develop. This Voice
worktree shares Git objects/tags, but only its feature branch advances.

[Current VM-OFF A/B/C operator runbook](../../../graduation-thesis-wheelchair/docs/testing/B_LITE_VOICE_CHECKPOINT_VM_OFF_RUNBOOK.md)
is owned by the wheelchair repo. Reuse prior full deployment identity; no build,
flash/reset or redundant live readback. Snapshot-only capture + actual mode ACK,
UDP STOP, real idle mic STOP and one bounded confirmed VM-OFF command precede
any separately approved powered integration. Save all commands before leaving
Home Wi-Fi; one SoftAP visit then return Home for offline review. No HAND retest
or zero-incident prerequisite. VM stays physically disconnected throughout.

No push/physical operation is performed by checkpoint creation.
