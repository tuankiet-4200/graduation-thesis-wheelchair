# Powered Forward and active spoken STOP — scoped functional closeout

16 December 2026. Original session: `evidence/B_LITE/hardware/m9_2_voice/powered_spoken_stop_v3_20261216_01/`.
Original verdict remains **ABORT/FAIL**: fixed 300-second capture budget expired.
C4 normal disconnection procedure is incomplete. Separately, **powered Forward
and active spoken STOP functional observations are supported** on the secured,
raised, unloaded-wheel bench. No further Forward trial is needed merely to repair
that procedural incompleteness. No demonstrated firmware/runtime/VAD blocking defect.

Reproducible offline correlation and full original-file hash inventory:
[evidence review](evidence/B_LITE/M9_2_VOICE/powered_spoken_stop_closeout_20261216_01/verification.json),
[read-only analyzer](evidence/B_LITE/M9_2_VOICE/powered_spoken_stop_closeout_20261216_01/review.py),
[original artifact hashes](evidence/B_LITE/M9_2_VOICE/powered_spoken_stop_closeout_20261216_01/original_artifact_hashes.json).
The analyzer writes derived records exclusively; do not rerun into existing records.

## Identity and raw records

All 2,957 files indexed by the operator's offline inventory match their retained
size/SHA256; all 2,909 capture files match the manifest. All 2,908 recorded CLI
commands exited zero. Decoded all 969 raw 88-word snapshots and 45-word companions
and compared every field to JSONL, including matching ACK/tick. No sample violation.
Only HOTPLUG reads and diagnostic request-RAM writes occurred in this capture.
All 62 pinned PC source files match indoor V3 commit
`854c032c00259d170a1801d14dff66258f049f2e`; worktree clean. Session script hashes,
RF4 Hand772608/Bridge811344/STM32 Option C38092 artifact hashes and retained full
identity receipts match. This reuses verified deployment identity, not a new live
firmware readback. All prior checkpoints and failures remain unchanged.

## Single intended Forward and actual output

One `forward.` transcript → pending `/confirm 1` → one manual confirmation → ARM
AUTHORIZED → one START ACCEPTED (report tick11325022, RTT20.542ms). Exactly one
increment in starts/icr_starts, generation4→5, intent3, command1. Motion's actual
start11325026 and stop11327697 give **2,671ms** logical motion duration; result
report timestamps are separate from the Motion timestamps and physical inertia.

Eight ACTIVE samples have authorized1/drive_permit1/STBY1/PI mask3, targets
RIGHT/A +30000 and LEFT/B +30000 millirpm. Sampled CCR1 64–156, CCR2 79–123 stay
within160. Encoders from pre-start to first settled sample change raw A−1413,
B+1568 modulo32; A's negative raw sign is normalized by the existing RIGHT/A
mapping. Positive normalized measured speeds and progression support real feedback.
Operator explicitly reports both motors rotated Forward and stopped after speaking.
Neither PWM nor encoder counts alone establish ground travel or calibrated speed.

## Active spoken STOP, not shutdown or expiry

Persistent microphone READY reports keyboard_stop_only=false. Sequence2 contains
`Stop.` acquired wholly after START ACCEPTED: audio monotonic19068.133552–
19068.793552, 13 voiced frames, complete endpoint, ASR completed19070.058802658.
PC STOP request53 sends19070.058956888, about0.154ms after ASR completion, at
09:21:28.584352Z. Actual STOPPED/VOICE/IDLE/active0/empty token report11327703;
RTT28.913ms. No preceding LIMIT/UNCERTAIN, worker exception or unhandled timeout.

Pinned `interactive_audio.py` publishes the priority STOP serial **before** queueing
the transcript. The owner consumes STOP first and installs a new audio barrier;
only then does it log `Stop.` and DISCARDED_STALE_AUDIO/before_barrier=true. That
later discard prevents replay of already-consumed audio; it does not undo the
speech-triggered STOP. Operator independently confirms saying Stop while both
motors rotated and seeing both stop. The common mailbox event says speech/keyboard
and has no per-input origin enum or raw keystroke audit: source/timing/operator
correlation supports speech; the event name alone cannot exclude an unlogged
simultaneous key. Do not invent such input or claim origin telemetry stronger than
recorded. Existing runtime need not be changed to close this observed function.

The later `/quit` cleanup sends a distinct idle STOP at09:21:43.454626Z,
report11342712, roughly14.87s after the active STOP send, with a new transport
session. It cannot explain the earlier Motion stop. No automatic timer STOP mode
was used; KEEP request52 has no reply because priority STOP retires it, not because
of an initiating communication-loss event.

Last accepted RX11327674/proof beacon11327638. Saved proof expires at11327798
(beacon+160); diagnostic cause1 at that exact tick, RX age124. Motion STOP is
**101ms before proof expiry**, and STOPPED report is95ms before it. Central4s
RUN_LIMIT would be11329026, **1,329ms after actual STOP**. Thus an independently
accepted active STOP ended this movement; neither freshness expiry nor RUN_LIMIT
initiated it. No physical speech-to-stop latency bound is inferred from one run.

## Counters and safe ending

| Counter | Delta | Correlation |
|---|---:|---|
| starts / icr_starts | +1 / +1 | Only one confirmed Forward/generation5 |
| icr_stops | +4 | C1 idle STOP +1; active V_STOP close plus accompanying Bridge ICR_STOP +2 at row247; later idle /quit V_STOP +1 at row295 |
| comm_resyncs | +1 | Fresh ARM/source session at sole START |
| comm_soft | +1 | Saved proof expiry11327798 after active STOP11327697; not the stop origin |
| comm_hard/UART/parser/overflows | 0 | No new incident |

V_STOP and ICR_STOP both call icr_stop_local, whose counter counts restrictive
requests, not distinct motor runs. Source2/stop_at11327697 companion supports the
Bridge STOP alongside the Voice result. Already-retired proof expiry does not add
another stop count. No reset, automatic movement restart or further START sampled.

722 consecutive output-off samples tick11327717–11551594 span223.877s: command,
authorization, intent, drive permit, targets, STBY, CCR and PI mask all zero,
output inhibited. First fully settled IDLE sample11328334; 720 settled samples
span223.260s. End stationary_ms223666, all fault/FIRST_FAULT fields clear. This is
ample telemetry for output-off settling despite the incomplete final procedure.

ABORT09:25:10.642362Z explicitly says
`FAIL/INTERRUPTED: StopSession: Fixed300s capture budget ended; no extension/retry`.
This is not an intentional Ctrl+C classification. Raw status/ABORT remain intact.
The operator reports VM physically disconnected before C4, but vm_disconnected.json
and operator_finished.json are absent. Observation entry time09:25:05.462532Z is
not a power-disconnection timestamp. The manifest's generic final-VM wording is
not measurement. Do not reconstruct a cutoff time or call C4 complete. C5/offline
inventory completed; PC application exited0 without guard error long before A's
budget expiry.

## Scope and next proposal

Accept only the evidenced voice→manual confirmation→central Forward→physical
Forward and ACTIVE speech-supported STOP on this unloaded secured bench. Keep
whole-session ABORT and disconnection-procedure incompleteness distinct. No
statistical recognition, STOP latency guarantee, loaded/ground operation, calibrated
turn angle, communication reliability or full safety acceptance.

No defect justifies firmware/runtime/VAD change, build, flash, reset or repeated
Forward. Prepare one separate three-direction campaign, **not yet powered approved**:
[remaining-direction runbook](B_LITE_VOICE_REMAINING_DIRECTIONS_RUNBOOK.md).
VM remains physically disconnected pending separate operator approval. No hardware
execution, commit or push by Codex.
