RF4 HAND observed physical functionality checkpoint v2 —15 December2026

Local checkpoint only, not full hardware/safety/reliability acceptance.
Classification: Physical functionality observed; instrumented motor acceptance
incomplete; communication reliability limited.

Exact deployed applications:
Hand772608 SHA256 f5dfbd47b07f862af4a60e8a2fb478f66fa37883b1618f5fa4b05d79bd468550
Bridge811344 SHA256 d17b297147e03b3f443e7e9ecb009b12225634109a205a5d295e113c61f4e1a3
STM32 Option C38092 SHA256 1bfef6812cfd4ce18af778609ea82a28e7548d3b69043e16b54783f220e5e647
Final manifest: docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/two_stage_20261215_01/final_manifest.json
Manifest SHA256 6316f535774e1f1ecbc0b3f8bf7bb224aed077706714f4eba744867434254025

Hand MAC/flash/full readback PASS: flash_hand_en_2bxux.
Bridge prior write + ROM missing-region readback FULL IDENTITY PASS:
flash_bridge_6ukaxa1o + readback_bridge_pl2mf0zk; prior failure preserved.
Original zero-incident120s baseline FAIL, both rehearsals FAIL/INTERRUPTED,
passive capture COMPLETE/admission FAIL remain unchanged.
Evidence: docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/two_stage_20261215_01/
HAND workstream closeout and raw successful/failed evidence retained.
Operator observed F/B/L/R correct wheel directions, Neutral STOP, same-hold
transitions and dead-man release STOP. Occasional unexpected STOP during active
movement remains unresolved;85–90% is informal, not statistically measured.

Exact binaries/ELF/MAP/config + raw evidence are in required local payload:
archives/demo_hand_rf4_20261215/rf4_hand_payload.tar.gz
72875659 bytes /18284 members
Archive SHA256 d905625a1c4d4bde2cf7c7885740e179cb19daa09ff19dc33c7dcf339b01a13a
Tracked inventory/restore verifier: docs/testing/evidence/DEMO_HAND_RF4/session_20261215_01/
Git tag/clone alone is insufficient: preserve/copy the matching local archive.
Existing demo-hand-interactive-v1 tag and archive preserved; no V1 redeployment.

No ongoing PC Voice/microphone/VAD changes or separate Voice-repo snapshot in
this checkpoint. Those files remain uncommitted and unmodified by this task.
No firmware edit/build, hardware access/flash/reset/test, push or safety waiver.
