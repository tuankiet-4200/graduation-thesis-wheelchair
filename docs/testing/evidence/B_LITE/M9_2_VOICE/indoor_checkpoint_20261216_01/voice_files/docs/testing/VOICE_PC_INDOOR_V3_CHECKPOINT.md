# Indoor VAD local checkpoint v3 —16December2026

Annotated local tag `demo-voice-pc-indoor-v3`, feature/voice-whisper. Resolve source
commit with `git rev-parse demo-voice-pc-indoor-v3^{commit}`. Previous
`demo-voice-pc-offline-v1`537a0c5b and `demo-voice-pc-offline-v2`3cf6a8de remain
immutable, with their archives. No push/firmware/device operation.

Classification:203/203 software cases PASS; seven retained PCM utterances recognized,
including three STOP; actual mic startup and all four directional intents observed.
Full live spoken STOP verification INCOMPLETE. No statistical reliability or physical
motion acceptance. Actual launcher exit2/90.094081s is intentional supervisor90s
budget interruption, not spontaneous runtime failure: first_exception and
unhandled_timeout null, workers exit0. Three LOCAL confirmations; Backward pending4
interrupted. Sole STOP reason Ctrl+C/EOF is shutdown, not spoken STOP. Raw artifacts
are copied byte-identical under evidence/VOICE_PC_INDOOR_V3/session_20261216_01/raw.

Implementation remains the evidence-supported bounded indoor policy: required=
max(base,2.5*upper_median), reject required>2.5*base(default.020), reject each
calibration frame>=required. No clamping/forced READY. DC/saturation/startup120
frames2.4s/app5s/reacquisition, owner/confirmation/STOP/UDP/control deadlines unchanged.
No additional VAD optimization or broad recognition rerun for checkpoint creation.

## Restore without overwriting worktrees

New source archive: `archives/voice_pc_indoor_v3_20261216/voice_pc_indoor_v3_source.tar.gz`
with adjacent.sha256 file; contains exact committed tools/voice, including ignored
PCM fixture explicitly added to Git, this checkpoint, status/handover and evidence.
The separate old V1 dependency archive is still required for Whisper binary/libs/
model: archives/voice_pc_offline_20261216/voice_pc_offline_payload.tar.gz SHA256
 af939bf3134d4e296781b93f6ef8464583a239a8e2801d361773c622c17343d9.
Do not overlay old source onto v3; restore archives to separate fresh folders.

```bash
cd /home/kietnt/Projects/graduation-thesis-voice
(
  set -eu
  sha256sum --check archives/voice_pc_indoor_v3_20261216/voice_pc_indoor_v3_source.tar.gz.sha256
  VOICE_V3_RESTORE=$(mktemp -d /tmp/voice_v3_restore_XXXXXX)
  tar -xzf archives/voice_pc_indoor_v3_20261216/voice_pc_indoor_v3_source.tar.gz -C "$VOICE_V3_RESTORE"
  PYTHONPATH="$VOICE_V3_RESTORE/tools/voice" PYTHONDONTWRITEBYTECODE=1 python3 -B -m voice_control --help
  printf 'Restored v3 source: %s\n' "$VOICE_V3_RESTORE"
)
```

Archive/source restore and CLI help are file-only checks. Git tag alone does not
carry separately installed dependencies or their ignored archive; preserve both.
No live ASR/mic/UDP execution occurs during restore verification. A new device
session must pin this checkpoint, obtain fresh actual VOICE ACK and current5s
admission, and use the existing timer STOP. Accepted text-only integration stays
closed; it is not microphone or physical motor acceptance.
