Voice PC offline validated checkpoint v1 —16 December2026

Functionally validated offline with real microphone; not physical motor/STM32
acceptance, statistical recognition accuracy or bounded acoustic STOP latency.
Latest alias88.518s: READY/Forward/Go back/Left/Right/Backward,6 successful LOCAL
confirmations,2 local STOPs; exit2 follows operator Ctrl+C and Ctrl+C/EOF STOP,
both workers exit0/no fatal exception. Original exit2/evidence preserved.
Previous456.027s/7m36 session: exit0,17 pending/14 LOCAL confirms, one idle ASR
timeout killed/reaped then recovered safely,4 local STOPs/no FAIL_CLOSED.

188 PC regression cases +1228 Java shared-parser checks PASS; exact code hashes
match retained results. Frozen11 exact whole phrases/five intents, explicit
confirmation, priority STOP, stale/incomplete rejection, heartbeat/freshness,
startup stabilization,2s inference/one idle recovery/4s device cap. Prompt OFF;
English tiny.en/beam5/best5 unchanged. No further recognition optimization.

Whisper v1.8.2 revision4979e04f5dcaccb36057e059bbaed8a2f5288315 CPU Release.
Binary SHA25663b308ed0a1811c6f77671a5547648ac8f5825ec5dba42c2cd4ea7630247b35a
Tiny.en SHA256921e4cf8686fdd993dcd081a5da5b6c365bfde1162e72b08d75ac75289920b1f
Required local archive: archives/voice_pc_offline_20261216/voice_pc_offline_payload.tar.gz
85771481 bytes/3329 members; SHA256af939bf3134d4e296781b93f6ef8464583a239a8e2801d361773c622c17343d9
Full restore/hash/model/restored Whisper --help PASS. Exact source/tests/config,
raw successful/failed Voice evidence, Whisper source/binary/local libraries/model
preserved. Tag/clone alone needs the separately copied matching local archive;
compatible Linux/Python/ALSA/system libraries required, no ABI portability claim.
Restoration: docs/testing/VOICE_PC_OFFLINE_CHECKPOINT.md and tracked verifier.

Current RF4 Hand772608/Bridge811344/STM32 Option C38092 unchanged; HAND develop
83314ff9d1d7a6675589f1b7210e2d74cf1ffd78/demo-hand-rf4-observed-v2 and V1 preserved.
Next manual VM-OFF integration uses current checkpoint and prior firmware identity,
actual VOICE ACK/source/central ACCEPTED/STOP gates. Powered requires separate
review/approval. No firmware build/edit/flash/reset, real mic/physical UDP/device
operation by Codex, no push. Local Voice commit/tag only.
