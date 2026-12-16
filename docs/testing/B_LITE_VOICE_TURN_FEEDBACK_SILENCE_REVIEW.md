# Voice Turn Left — active feedback-silence review

16 December2026. Original session:
`evidence/B_LITE/hardware/m9_2_voice/powered_turns_persistent_v3_20261216_01/`.
**ABORT/FAIL remains unchanged. Left completion/physical acceptance is OPEN; Right
was not tested. No operator-confirmed wheel movement occurred.** Prior Forward,
Backward and active spoken STOP functional closeouts remain valid in their scopes.
No firmware/Voice/VAD change, build, flash, reset, hardware operation, commit or push.
VM remains physically disconnected.

[Derived reconstruction](evidence/B_LITE/M9_2_VOICE/turn_feedback_review_20261216_01/verification.json),
[read-only analyzer](evidence/B_LITE/M9_2_VOICE/turn_feedback_review_20261216_01/review.py),
[original file hashes](evidence/B_LITE/M9_2_VOICE/turn_feedback_review_20261216_01/original_artifact_hashes.json),
[focused fake-only tests](evidence/B_LITE/M9_2_VOICE/turn_feedback_review_20261216_01/test_feedback.py).
Derived outputs are exclusive. Original evidence is not edited or reclassified PASS.

## Raw verification and clock domains

336 raw88-word snapshots/45-word companions decoded and compared field-for-field,
including tick/ACK, to JSONL. All1009 CLI commands exit0;1010 capture hashes and
1064 inventoried files verified. All62 pinned indoor V3854c032c sources, session
scripts and RF4 artifact/retained identity receipt hashes match; Voice worktree
clean. No new live firmware readback. Only HOTPLUG snapshot reads/request-RAM
writes in capture. No sample violation.

PC monotonic timestamps measure sends, first traced reply handling and event-log
publication; they are not radio transmit/kernel arrival timestamps. STM beacons
in RESULT/STATUS and snapshot tick/start/stop share the STM time domain. Bridge
`elapsed` is relative to Bridge ARM; it is not absolute PC or STM time. No absolute
clock alignment is assumed. JSONL host_utc is completion of snapshot/companion
reads, not the earlier central snapshot acquisition instant.

## Exact retained timeline

| Event | PC monotonic seconds | PC UTC | STM tick/report when present |
|---|---:|---|---:|
| Initial connectivity STOP send |24455.048533068|15:10:07.959751Z| STOPPED report131109 |
| Mic READY |24533.473124443|15:11:26.384352Z| — |
| `Turn left.` / pending1 |24536.950070942|15:11:29.861295Z| — |
| ARM send → first reply |24541.637125880 →24541.659570448|15:11:34.548347Z send| AUTHORIZED218481 |
| START send → first reply |24541.659656875 →24541.678237404|15:11:34.570873Z send| ACCEPTED218501 |
| Motion START |not mapped to PC clock|not reconstructed|218505 |
| KEEP3 send |24541.710686258|15:11:34.621905Z| no first traced response |
| KEEP4 send |24541.763728690|15:11:34.674945Z| no first traced response |
| KEEP5 send |24541.816759977|15:11:34.727982Z| no first traced response |
| Last retained ACTIVE snapshot |acquisition not mapped|read finished15:11:34.831675Z|218674 |
| UNCERTAIN event |24541.848086106|15:11:34.759307Z| — |
| Supervisor ABORT |not separately logged|15:11:34.800070Z| — |
| Fresh cleanup STOP send → reply |24541.889119653 →24541.918115233|15:11:34.800341Z send| STOPPED218737 |
| PC exit2 saved |not separately logged|15:11:34.964344Z| — |

ARM RTT22.445ms; START RTT18.581ms; cleanup STOP RTT28.996ms. KEEP send spacings
53.042ms/53.031ms show independent publication, not synchronous per-KEEP RTT waits.
UDPv2 KEEP is one-way source heartbeat; central STATUS observations are asynchronous.
It does not require one ACK per KEEP. No claim of per-KEEP response time can be
made from null trace response fields.

## Output, encoders and completion

Exactly one new START/icr_start/generation, command3=TURN_LEFT, generation1/intent3.
Only row335 captures ACTIVE: Motion state4=TURN_LEFT, reason2=STARTED, tick218674,
169ms after Motion start218505. Targets RIGHT/A+30000/LEFT/B−30000 millirpm,
authorized/drive_permit/STBY1, PI mask3, CCR1=131/CCR2=78 (cap160), normalized duty
+164/−98permille, electrical A/B−164/−98. Monitor state1/startup, reason0,
FIRST_FAULT/faults clear, feedback valid. This proves sampled permitted output,
not operator-observed motor rotation or final off/settled behavior.

Before start both raw encoders0. Last rawA4294967295 is −1 modulo32; rawB65495 is
**−41 modulo16**, not +65495 forward counts. Hardware config uses A32/B16 and
negates A exactly once. Normalized endpoints therefore A+1/B−41. Measured normalized
speeds A0/B−16714millirpm. B supports reverse encoder rotation, consistent with the
expected left-turn B direction. A one count and speed0 do not establish sustained
A forward rotation. Operator explicitly did not observe rotation; do not infer
both physical motors rotated or call Left physical PASS.

Actual heading/progress is not in the retained88+45 schema. No COMPLETED/TERMINAL
appears in PC logs; last central sample is still turning. Small encoder progress
is not90deg completion. There is no settled/off tail after active STOP in capture,
and no measured physical stop/disconnection timestamp. Right was never permitted
or launched; pc/right is absent. Do not count an intended/started PC marker as
another central START.

## Last accepted feedback and exact guard limits

The last PC-admitted response is CONTINUING/CENTRAL_STATUS, request2 (the START
ID), report218512, Bridge elapsed31, same active2/token/epoch as START. It is newer
than ACCEPTED report218501. **Its PC receive/health timestamp is not retained.**
DeviceSession.feedback updates report/health_received for this advancing response,
but pump only calls `_trace_reply` if that request's receive timestamp is None.
Request2 already contains ACCEPTED's first reply timestamp, so that timestamp is
not overwritten and there is no second trace entry. This is an observability
limitation, not evidence that no feedback was received after START.

Exact production condition, `device_session.py:158–161`:
`now - self.health_received >= .148` raises ProtocolError(`central feedback silence`).
This invokes UDPClient._uncertain and restrictive STOP, then Interactive.poll
reports UNCERTAIN and retires the client. The180s supervisor budget,4s motion cap
and150ms synchronous RPC timeout did not trigger this failure.

Let H be last admitted feedback's PC health timestamp; T the unlogged silence
check clock; E=24541.848086106 the UNCERTAIN event after restrictive-send attempts.
Conservative same-PC bounds:

- H lies in[24541.678237404,24541.700086106].
- Exact deadline H+0.148 lies in[24541.826237404,24541.848086106].
- T−H is at least148ms and no more than169.848702ms.
-169.848702ms is the elapsed time from START's first reply to the UNCERTAIN event,
  **not** a recovered exact last-feedback gap.

Exact H/T/gap cannot be recovered from retained artifacts. A point timestamp or
claim of exactly150/170ms since the last CONTINUING would be invented. Eight
focused fake-socket/clock tests exercise the exact retained production code,
including the hidden advancing START-id observation and148ms fail-closed boundary;
the synthetic receipt inside these bounds is clearly labeled, never live evidence.

## What still worked and where uncertainty remains

Last companion has accepted_beacon218632/accepted_RX218668, accepted_live1,
refreshes3. Under retained `vbl_take`, that beacon came from actual central STATUS
received by Bridge, then used in its autonomous50ms publisher back to STM. Thus
newer central STATUS/Bridge UART reception existed120 central-ms after the last
PC-admitted report218512. A complete central STATUS-production outage is inconsistent
with this observation. Full STATUS cadence and individual UDP send events remain
unlogged. Autonomous publisher refreshes do **not** prove PC KEEP3–5 arrived: START
source cache can remain valid for300ms without another PC KEEP.

| Candidate | Supported assessment |
|---|---|
| Central feedback production | Later STATUS218632 reached Bridge; whole cessation not supported. Exact cadence unmeasured. |
| UART/Bridge forwarding | UART parser/errors unchanged and fresher proof arrived; individual feedback send timing/send_errors not captured. UDP-forwarding delays/failure still possible. |
| UDP loss/latency | Compatible; no packet-arrival capture to place loss on uplink/downlink or Bridge send. |
| PC scheduling/read processing | Compatible; periodic KEEP sends do not provide a complete receive/scheduler trace. No worker exception/unhandled ASR timeout. |
| Filtering | START/CONTINUING context matched. Only request IDs2–5 within8-entry history, so eviction cannot explain this incident.300ms source-age rejection impossible within this <213ms maximum-age window. Wrong session/request or duplicate/nonadvancing reports may be silently ignored, but no raw received payload record proves them. Token/epoch mismatch would raise a different error. |
| Turn-specific logic | Feedback pump has no direction-specific watchdog. Last sample STARTED/startup/no fault; no demonstrated turn completion or motor fault causing the silence. |

No specific production defect or unique physical/network root cause is established.
Do not enlarge timeouts, alter protocol/history, rework firmware/architecture,
optimize VAD, add startup assist or tune motors from this short interrupted sample.

## STOP causality and limits of capture

PC's first148ms failure path calls best_effort_stop; Interactive's exception path
calls it again, then retire/close attempts CLOSE. These direct socket.send calls
bypass `_send` trace, so their exact times/request deliveries are not in the trace.
Supervisor subsequently detects UNCERTAIN, latches ABORT and sends SIGINT; existing
Ctrl+C/EOF handling creates a fresh session and sends the separately traced STOP.
Actual central STOPPED/VOICE/IDLE/active0/empty token report218737 confirms central
stop acceptance. Which early STOP/CLOSE/Bridge restrictive packet first stopped
Motion cannot be distinguished. Bridge stop_pending may accompany PC cancellation;
there is no independent retained Bridge-retirement cause record.

Last snapshot stop_ms=0 while ACTIVE; actual new Motion stop_ms was not captured.
Retained firmware applies inhibit/Motion restriction before sending RESULT, so
central stop time is bounded by ticks218674–218737 (169–232ms since start), subject
to millisecond granularity/source assumptions. This is not an exact duration or
physical motor-stop measurement. Last known proof could not expire before
218632+160=218792,55ms after STOPPED report; RX200ms deadline218868 is later.
Motion4s limit222505 is3768ms later. Therefore central proof expiry/RUN_LIMIT did
not initiate the evidenced stop. PC fail-closed restrictive chain is the supported
initiator; no exact UART STOP origin/timestamp or final motor output sample is saved.

The JSONL host finish15:11:34.831675Z is after PC STOP confirmation, but its latched
snapshot tick218674 is before STOPPED218737. It does not show motion continuing
after the STOP ACK. Original A exits on global ABORT after this row, so counters
and final tail stop before active cancellation is sampled.

Counter deltas: starts+1/icr_starts+1 (Left), resync+1 (ARM). icr_stops+1 is C1
idle STOP at row51; active cancellation increments are outside capture. soft0/
hard0/UART0/parser0/overflow0 are consistent with a PC-facing feedback outage while
central/Bridge remain fresh, not proof of end-to-end reliability or later counters.

## Elevated initial STOP RTT and comparison

| Session | Initial STOP RTT ms | START RTT ms | KEEP sent / first traced responses | First traced KEEP RTT min/median/max ms |
|---|---:|---:|---:|---|
| Successful powered Forward |21.031|20.542|50/49|10.722 /31.562 /75.551 |
| Successful powered Backward |40.360|23.109|44/43|10.353 /31.825 /73.704 |
| Failed Left |114.730|18.581|3/0|not available |

First-response trace statistics are not a full feedback-arrival/gap distribution.
The exact initial RTT114.729653ms is within150ms RPC budget by35.270347ms; it
includes host send/receive processing, networking, Bridge/UART/central scheduling.
There are no independent hop timestamps to split it. Later ARM/START/cleanup RTTs
are about22/19/29ms. An isolated initial spike flags variability but cannot establish
Wi-Fi interference, powersave regression or the cause of later feedback silence.
Preflight/current powersave checks passed. No additional channel/power/reset or
cold-boot diagnostic campaign is justified. Pre-ACK console boot fragments remain
historical startup evidence; no post-ACK reset/panic is shown as this failure cause.

## Recommended shortest next step — proposal only

[Targeted remaining-turn proposal](B_LITE_VOICE_TURN_FEEDBACK_NEXT_PROPOSAL.md).
No production correction is justified yet. One new **separately approved** Left→
Right attempt with the same single-mic/manual confirmations/COMPLETED/paused-settled-
manual-resume gates, adding one bounded passive PC UDP capture, fills the missing
arrival/payload boundary during the still-unaccepted movements. It is not another
general diagnostic series and includes no Forward/Backward/spoken-STOP repeat.
Stop at first unexpected behavior; no automatic retry, time extension or recovery.
