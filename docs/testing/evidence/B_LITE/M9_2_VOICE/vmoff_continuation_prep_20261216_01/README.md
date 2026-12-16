# One approved VM-OFF Voice continuation — prepared16December2026

No serial, SWD, UDP, microphone, board reset or firmware operation was executed by
Codex. Preparation only; no new hardware acceptance.

`previous_runbook.md` preserves the original procedure before this update.
`original_session_hashes.json` preserves the five original session files, including
the startup fragments, actual VOICE ACK and console closure.
`checkpoint_protection.json` records unchanged HAND and PC Voice Git references.

New operator session:
`docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_checkpoint_vmoff_continue_20261216_01/`.
Its setup/compatibility are retained preparation/reused preflight records, not a
claim of a new live ACK or hardware execution. The fresh operator attestation will
be `home_ready.json`; new console ACK, capture and PC results do not exist yet.

[Complete saved Terminal C0 / B / A / C1–C4 commands](../../../../B_LITE_VOICE_CHECKPOINT_VM_OFF_RUNBOOK.md).
Open locally on Home Wi-Fi and keep available during the single SoftAP visit.
VM physically disconnected throughout; powered testing not approved.

Per-session `session_support.py` contains only file/byte-stream checks; `run_pc.py`
supervises the unchanged checkpoint CLI with direct terminal input and SIGINT on
failed gates. These operator-side files are outside PC production/firmware. They
add no device authority, protocol or freshness extension. They retain all failures
and never automatically retry/re-arm. Raw console offsets separate pre-ACK startup
anomalies from any post-ACK reset/panic (abort). No new diagnostic campaign/trace.

21 pure/mock host tests cover nmcli representations, byte-fragmented ACK/reset,
old ACK rejection, panic/wrong image, output/fault/mode/schema, stale telemetry,
first-cause latch, existing5s gate, old raw console replay and launcher TTY/abort.
They open no device or socket and do not simulate actual hardware acceptance.
Bash/Python syntax and checkpoint/original-file integrity are checked separately
in `verification.json`. No PC regression campaign or firmware build was needed.

Original HAND baseline/rehearsal/passive failures and all Voice attempts remain
unchanged. Preserve actual capture/PC exit statuses; operator Ctrl+C closure is a
separate interpretation, never an edit of a raw FAIL/INTERRUPTED record.
