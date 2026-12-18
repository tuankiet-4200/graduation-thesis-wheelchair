# RF5 session06 — scoped acceptance and rejected Triple Click

18December2026 · **Offline review only. Whole campaign ABORT unchanged.**

[Immutable raw inventory](evidence/M10_RF5/remaining_20261218_07/session06_inventory.json),
[reproducible review](evidence/M10_RF5/remaining_20261218_07/review_session06.py),
[structured correlation](evidence/M10_RF5/remaining_20261218_07/actual_review.json),
[independent scope verdicts](evidence/M10_RF5/remaining_20261218_07/independent_acceptance.json).

## Integrity and timeline

All952 CLI receipts exit0/hash PASS;317 raw snapshot/companion pairs decode exactly,
including matching ACKs. Capture ending hashes, source/script pins and per-role
raw RX reconstruction match. STM32 remains selected VOICE4 throughout; zero
START/generation/authorization/output/fault in every sample. No comm_soft/resync/
hard/UART/parser/overflow delta. icr_stops increases9 while idle; no movement.
The cleanup STOP after ABORT is later than the final raw snapshot and must not
be invented as a further sampled counter increment.

Host UTC receipt times below are not equated to Hand or STM32 clocks:

| Host UTC | Event |
|---|---|
|18:13:12.733526|Actual central VOICE ACK, outcome10/selected4/state0 |
|18:15:16.648494|Connectivity STOP exit0; central STOPPED/VOICE/IDLE/active0/empty token; RTT19.089ms |
|18:15:20.758521|Actual microphone READY |
|18:15:31.895561|Fresh Forward pending confirmation |
|18:15:41.642824|Operator pause STOP confirmed, RTT27.859ms, central STOPPED/IDLE |
|18:15:41.642970|PAUSED; pending_id subsequently null, no confirmation/START |
|18:16:00.099249|Single-click gate accepted |
|18:16:19.083871|Double-click gate accepted |
|18:16:34.107837|Long-hold negative-mode gate accepted |
|18:16:38.439633|Hand log210682ms: Neutral/OK, raw low/debounced held, intent6 |
|18:16:38.772835|Hand211002ms: INVALID/FAST_MOTION/need_neutral1, intent7 |
|18:16:38.961202|Hand211202ms: returned Neutral/OK/released |
|18:16:49.653426|Supervisor ABORT: Need exactly one actual Hand CONFIRMED result |
|18:16:49.678022|Cleanup STOP confirmed, separate reason Ctrl+C/EOF, after ABORT |

## Failure diagnosis

Neither entire Hand nor Bridge raw stream contains **any hand_mode REQUEST,
RESULT or UNKNOWN**. Only the initial central VOICE MODE_RESULT exists; no HAND
ACK and no sampled HAND selection. The gate found zero matching confirmations,
not duplicated/filtered confirmations. The missing ACK is the observable result;
there is no evidence of a produced mode request whose reply was lost.

`tc_step` cancels on **any** loss of fresh Neutral. The real Hand app requires
link, valid sensor, no transition and no directional command on every observation.
The observed FAST_MOTION invalidation during the attempted gesture violates that
contract and is sufficient to reset the partial click sequence. A recognized
Triple Click would emit a REQUEST before RF submission in the reviewed source.
Evidence supports a failure of local gesture qualification, with IMU movement a
demonstrated condition; no firmware defect or ACK-forwarding defect is shown.

Press/gap timing cannot be proven correct or incorrect: CONTROL_INPUT logs occur
every500ms or state changes no faster than200ms, not on every button edge. Two
LOW observations320ms apart do **not** prove one continuous320ms press; intent6→7
also prevents treating those records as one edge trace. The fixed contract is
press60–250ms, gaps80–350ms, total≤1500ms, final release≥20ms. Source mode assembly
budget200ms/UI reply500ms remain unchanged. No timeout or threshold adjustment.

The operator's four-second estimate is not an ACK. Last reported return to Neutral
precedes the gate failure by10.692s in host receipt time, but does not timestamp
the final physical click. Waiting longer cannot manufacture a missing request.
The old runbook asked7s settling; this was not the initiating failure because no
ACK existed. Future gates explicitly require correlated ACK first, then post-ACK
settling, rather than counting seconds from the physical click.

## Independently retained functional scope

- Actual microphone startup READY and one fresh Forward recognition/pending.
  An earlier Forward transcript was safely discarded stale; no general/statistical
  recognition-reliability acceptance is inferred.
- `/pause` canceled pending and confirmed a genuine device STOP within10s of
  pending. This is keyboard pause, not live spoken STOP. No ARM/confirmation/START.
- Single, double and long-hold negative mode-selection gates: observed actions,
  no Hand mode request, no central mode change, no START, output off. STOP counter
  increases were observed; FAST_MOTION also occurred in the hold interval, so do
  not claim an independently isolated release-only STOP cause or physical latency.
- Connectivity STOP passed. Fresh ACK/current telemetry/STOP must still be repeated
  as admission for a new campaign, not to obtain a cleaner historical verdict.

Triple Click HAND, held-source transition, Triple Click VOICE/resume and F-01
remain unaccepted. PC actual exit2 and capture FAIL/INTERRUPTED remain; workers had
no first_exception/unhandled_timeout. This was supervisor abort, not a new VAD/ASR
failure. No C4 completion/disconnection timestamps or result markers are fabricated.

## Smallest continuation and host preparation

Session `m10_rf5_vmoff_20261218_07` pins the retained scoped verdicts. It skips
Forward recognition/pending and single/double/hold; the same V3 process starts,
then the operator pauses with actual STOP for safe mode coordination. No fake
pending or historical gate markers are copied. Only the remaining six gates are
recorded in this campaign, followed by the unchanged separately authorized F-01
single logical START/recovery phase.

The unchanged Hand/Bridge/central ACK validator is now combined, for this remaining
scope, with at least7 host seconds since actual central ACK **and**7s post-ACK
output-off telemetry in that selected mode. C prints WAIT until these conditions
hold, then `READY GATE /gate triple_hand` or `...triple_voice`. These are display
cues until the operator manually enters the gate; no automatic confirmation,
mode request, restart or retry. Derived cue logs are separately saved/readable by
the status command. Firmware, V3, all transport/authority/F-01/IO guards and runtime
deadlines remain unchanged.

Six focused tests PASS. Complete remaining-only P0/C0/B/A/C1/C2/A fault/C3/C4/C5
mock PASS, including both real7s settling waits, no repeated negative/pending
cases, one manual confirmation, expected Monitor raw exit2 and planned endings.
The first mock failed because its fake stdout queue expired after10s of silence;
only that test-double stream wait changed to60s to represent a blocking real pipe.
The failed mock and its original backend are retained; no production timeout
was increased. [Successful mock](evidence/M10_RF5/remaining_20261218_07/mock_02/scope.json).

Use [the remaining-only runbook](M10_RF5_VM_OFF_REMAINING_RUNBOOK.md). Keep IMU fixed
on the table for Triple Click and use the other hand to press the button gently.
Only the declared held-gesture step requires controlled tilt; return to verified
Neutral before the next Triple Click. VM physically disconnected; no hardware
execution/build/flash/readback/reset/commit/push by Codex.
