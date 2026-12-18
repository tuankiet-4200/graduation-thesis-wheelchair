# RF5 console usability — session04 preservation and session05

17December2026 · **HOST DISPLAY ONLY / SOFTWARE VERIFIED / NO HARDWARE EXECUTION.**

Session04 remains ABORT at16:11:11.556609 UTC, actor B, reason
`KeyboardInterrupt: `; B ending planned=false. Actual VOICE ACK was recorded at
16:11:00.317286 (outcome10/selected4/state0). Hand calibrated/Neutral telemetry and
both real pyserial/kernel115200/8N1/no-flow receipts are retained. No A capture,
connectivity UDP client, microphone client or START phase ran in this session.
The operator reports accidentally interrupting B while copying output; no new
firmware or runtime defect is established.

[Session04 inventory](evidence/M10_RF5/console_view_20261217_05/session04_inventory.json)
and [diagnostic inventory](evidence/M10_RF5/console_view_20261217_05/diagnostic04_inventory.json)
preserve both roots byte-for-byte. [Review](evidence/M10_RF5/console_view_20261217_05/actual_review.json)
verifies role RX reconstruction (Hand20888/Bridge4899 bytes), source/script pins,
actual ACK and D2 full result/raw hashes. D2 PASS/exit0/closed/TX0 is preserved;
D1 remains INCOMPLETE. Repeated partial boot fragments occur in the first received
Hand burst before normal periodic logs; their physical origin is not established
and they are not rewritten or counted as proved physical resets.

## Display-only correction

`m10_rf5_console_view.py` suppresses repetitive MPU6050 info and unchanged
CONTROL_INPUT state **only on stdout**. Calibration readiness/state transitions,
mode requests/results, hand_mode/Triple Click, actual emitted STOP, error/fault and
recovery lines display immediately. Other nontelemetry output remains visible.
One concise RX/Hand/mode/age summary prints every5s. No control decision consumes
these presentation fields.

`HAND READY` appears on readiness transition. `READY / VOICE ACK CONFIRMED` is
printed only after the actual accepted mode result has passed the original parser
checks **and the original heartbeat record has been saved**. This is the cue to
start A. Normal B must remain running; use the separate status terminal for copy.
STOP messages are not invented from Hand pose: C output/telemetry remains the
authoritative source when Bridge USB does not emit a STOP log.

No raw BIN/JSONL, request/result parser, captured UTC/monotonic timestamp schema,
heartbeat, mode action, deadline, fault policy or close behavior changes. Existing
Ctrl+C still aborts. There is no official console reopening or automatic restart.

`terminal_status.sh` reads saved heartbeat, raw counts/latest Hand, actual modes,
important serial tail, hand_mode/PC event/STOP evidence and ABORT. It opens no
serial/network/hardware interface and writes no files/markers; it works while B
runs or after an ABORT. Tail reading tolerates an incomplete final JSONL record.
Large PC records are abbreviated with their full file path, preserving raw data.

## Verification and continuation

[Five focused tests](evidence/M10_RF5/console_view_20261217_05/view_tests.json) PASS:
2000 repetitive telemetry lines produce two readiness/state messages; important
events remain immediate; summary/ACK cues are bounded; status file hashes stay
unchanged before/during/after ABORT fixtures; AST comparison after stripping only
presentation statements proves the entire B raw/parser/deadline/heartbeat flow
and every other operator function/class unchanged.

[One full assembled mock flow](evidence/M10_RF5/console_view_20261217_05/mock_01/scope.json)
PASS: retained identities and RX qualification, P0/C0/B/A/C1/C2/A fault/C3/C4/C5,
one manual confirmation, raw expected Monitor exit2, both settled capture endings,
B planned close and consumed-marker rejection. No broad regression repeated.

D2's **existing180s freshness gate is now expired**. Do not retimestamp it, waive
the deadline, or attempt D3 in its consumed namespace. The shortest valid path
under that unchanged guard is one fresh30s RX-only window in
`serial_rx_20261217_05`, using the unchanged receiver/configuration. It is a fresh
readiness check, not another root-cause campaign. If it does not PASS, stop and
return evidence; no additional opening is part of this proposed sequence.

Then use [session05](M10_RF5_VM_OFF_RESUME_RUNBOOK.md): P0/C0/B, fresh Hand and actual
VOICE ACK, A/C1/C2, A fault/C3/C4/C5. Exactly zero STARTs in ordinary phase and one
authorized logical F-01 START. RF5/F-01/V3, seven prior identity files, motion/
communication guards, sensor/IWDG/ground limitations and historical outcomes stay
unchanged. No rebuild/flash/readback/reset, powered operation, commit or push.
