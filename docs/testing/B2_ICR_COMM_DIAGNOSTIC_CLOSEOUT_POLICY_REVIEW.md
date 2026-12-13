# B2 — Communication diagnostic closeout and minimal policy review

12/12/2026, Asia/Bangkok. `develop`, HEAD427a7ea2. **Recommend C: propose a narrow
recoverable frame-error policy; NOT IMPLEMENTED.** Current conservative policy
remains in firmware until a separate software task. No confirmed parser defect,
unique physical cause, firmware modification, target build, board access, flash,
reset/K0, powered validation, B3, commit or push in this review.

**Bounded campaign CLOSED after Attempt1. No Attempt2 or further capture.**
[Raw attempt](evidence/B2_ICR/hardware/bounded_comm_20261212_01/attempt_1/),
[offline verification](evidence/B2_ICR/COMM_DIAG/closeout_20261212_01/verification.json).
The existing helper also rejects Attempt2 because Attempt1 has no clean READY window.
Do not rename the campaign or reset boards to bypass this result.

## Confirmed observations and event interval

All15 frozen/live/parser triples were decoded again from62 raw CLI logs;66 payload
hashes and full33228B readback match the existing corrected image
SHA489e70fc1ff6a1cf8729fe9fac43064ee1dd70527d52e33c58dd1f2e917168de.
Manifest/layout identities match preparation; no passive UART was requested.
Frozen ticks4699414→4703861:4447ms, RX13063400→13076336 (+12936).
UART45 unchanged, overflow0, parser7→8, recoveries5 unchanged, starts/gen3 unchanged,
downstream faults0, ICR Transport2 already latched throughout. Operator reports no
K0, gesture or intentional reset. Every frozen output remains inhibited/auth0/
drive0/PI0/duty0/STBY0/CCRs0. Original first_* retains FORWARD391822/origin8/stage4.

| Observation | Frozen tick / parser | Live tick / parser | Parser block rejected / packets / used / last_ms |
|---|---|---|---|
|2|4700086 /7|4700233 /7|7 /266646 /0 /4700297 |
|3|4700429 /7|4700602 /8|8 /266666 /32 /4700681 |
|4|4700807 /8|4700959 /8|8 /266688 /28 /4701044 |

Index4 is **frozen-counter detection**, not the exact event time: observation3
already contains a live increment. Coherent frozen samples bracket it in
**(4700429,4700807]ms**, width378ms (`cli_0015.txt`→`cli_0019.txt`). Earlier live
visibility is `cli_0016.txt`, confirmed by parser block `cli_0017.txt`.
Live reads are not atomic;4700602 is a reported status tick, not a latched failure
timestamp or a rigorously tighter bound. All15 rows and raw references are in the
machine verification. Parser last_ms later than the same row's live tick reflects
sequential later reads, not evidence of a future timestamp/underflow defect.

Across live observations: accepted+219, seq+220, runtime.rejected stays204;
parser.rejected+1 and parser.packets+264. Sampled receive ages1..17ms and beacon
ages38..102ms are plausible fresh context, not proof no gap occurred between polls.
All tuples agree with frozen session12301955187043872504
(high2864272144/low1720069880). Most last_packet samples are valid disabled Hand
COMMAND/flags1/age17; some are Bridge HELLO overwriting last_packet. Seq+18 versus
accepted+17 near the event is compatible with a missing Hand report, but does not
identify its loss location or the malformed frame's type.

A partial parser used22/23/32/28 or collecting1 alone is normal mid-frame state.
Rejected7→8 proves one rejection, but state/last_ms has already advanced to later
traffic. No failed encoded bytes, CRC result, rejection subtype or expiry clock
was latched. COBS/CRC/length/schema rejection versus10ms partial expiry cannot be
selected. No new Source Timeout was recorded here; source-expiry root cause remains
unresolved. SWD observation may itself perturb timing; no control trace was taken.

Earlier A3 ended at2554346/parser1/session low9879/stops4. Attempt1 starts after
an **unobserved2145068ms gap**, parser7/session low9880/stops5. Six additional parser
increments and a STOP/session transition occurred outside this capture; their
causes/timing are unknown. Do not attribute all seven increments to this attempt,
operator actions or the K0 that was never performed.

New rejection did not rotate session: `icr_fault()` only revokes on the first fault
when fault==0. Existing Transport2 remains latched; counters and accepted traffic
continue. This is **not a new fault latch or a failed K0 recovery**. K0 was not tried.
The diagnostic stopped before its10s recovery cue by its new-counter termination rule.

## Current policy and engineering decision

[STM32 parser sites](../../firmware/stm32_controller/ICR/Src/icr_stm32.c)105/112
increment parse_errors and call `icr_fault(TRANSPORT)` for every negative parse/
expiry result. Thus one parser rejection from a healthy state immediately latches
Transport, inhibits/revokes and requires valid local recovery. An already-latched
fault is never auto-cleared by later good traffic.

[Common parser](../../firmware/common/icr/icr.c) aggregates partial>=10ms,
COBS/length/version/CRC/schema and encoded-buffer overflow into negative returns.
In contrast, decoded old-session/duplicate/stale-beacon admission rejection increments
runtime.rejected, not parse_errors, and does not directly latch Transport. These
counters must not be conflated. Bridge's UART parser also hard-latches its own
failure and can notify LINK_FAULT; RF ownership/FIFO/integrity paths remain distinct.

**A is safe but availability-expensive:** a discarded bounded frame can force K0
while idle even when the stream immediately resynchronizes. These observations
support questioning that design cost, not proof that every rejection is harmless.
**B is unsupported:** no specific defect was reproduced with valid input.
**C is justified as a proposed policy change:** stop and require fresh user action
without requiring K0 for narrowly classified isolated frame loss, while retaining
hard faults for stronger integrity/transport failures. This changes the approved
conservative B1 transport policy; it is not described as fixing a proven hardware
root cause and does not resolve recurring corruption/availability by declaration.

## Proposed smallest scope and safety semantics (not code)

First apply only to **STM32 UART frame validation** implicated by the evidence.
Do not change RF policy, Bridge hard-fault handling, Hand classifier/GPIO, wire
format, motor/PI/encoder or timing parameters. A Bridge LINK_FAULT still hard-latches;
STM32-only adjustment does not claim to fix reverse-link availability.

| Error class | Proposed handling |
|---|---|
|Isolated bounded COBS format, CRC, delimited-length error or partial gap10ms; no queue/driver/integrity loss|Reject frame; immediate inhibit and revoke authorization/intent, one session renewal, bounded resynchronization; no K0 solely for this isolated incident |
|Encoded/decoded capacity violation, parser internal/impossible state, unknown negative classification; valid-CRC unsupported version/schema|Keep hard Transport latch (conservative scope) |
|Ring/FIFO overflow, UART error/rearm failure, queue residence/main-service gap, TX submission failure, Bridge LINK_FAULT, RF ownership/ticket/FIFO-integrity faults|Keep existing hard latches and recovery contract |
|Source receive/beacon expiry|Keep latched Source Timeout and existing120/160/200/40ms bounds |
|Old session/duplicate/out-of-order/stale beacon with otherwise valid frame|Keep admission rejection; cannot renew liveness or authority; existing watchdog remains active |

Frame classification must be explicit; **do not replace every result<0 by a soft
ignore**. CRC must distinguish corrupted header bits from a valid-CRC schema breach;
unknown classifications default hard. Existing rejected/parse counters are retained;
record subtype/time in existing diagnostics, preserving earlier first_* evidence.
No diagnostic-only firmware series is proposed.

A recoverable incident has these bounded semantics:

1. Drop the whole failed frame. It never reaches command admission or renews
   last_rx, beacon, sequence or motion. Inhibit synchronously before subsequent
   queued movement or PI/output work; STOP priority remains intact. Even an
   undecodable corrupted STOP causes immediate safe-off through this path.
2. Reuse STOP/revocation/session-renewal semantics once per incident, invalidate
   even pending never-started intent, and discard old-session/cached authority.
   New valid direction alone or continued held button cannot restart. Require
   fresh current-session disabled VALID Neutral/release, then a new qualified press.
3. Separate transport resynchronization from human requalification: a complete,
   admitted current-session source COMMAND (including fresh VALID=0) can establish
   new link proof and finish the transport incident, but cannot restore motion.
   HELLO alone is insufficient. No repeated soft-error session churn or indefinite
   retry. A second frame error before admitted new-session source proof hard-latches
   Transport. The operator is not required to release/press within160/200ms.
4. **Preserve watchdog deadlines across revocation.** Existing `revoke()` clears
   have_rx, so simply calling `icr_stop_local()` is insufficient: retain pre-error
   last admitted receive/beacon proof for the incident. Unrecovered expiry still
   faults at min(last_rx+200,beacon+160), never extended by HELLO, corrupted, stale
   or wrong-session traffic, nor repeated session changes. If no prior admitted
   proof exists, resynchronization itself is bounded by the existing200ms watchdog
   from the first error. A newly admitted current-tuple/increasing-sequence/bounded-
   beacon report renews liveness under existing rules and may finish transport
   resynchronization. INVALID still cannot qualify Neutral/release or restore
   motion. Keeping a healthy stream while held can wait for the operator
   indefinitely; genuine absence of source proof still times out normally.
5. Completion clears only the recoverable hold. A pre-existing Source/Transport/
   Motion fault **stays latched**, keeps its first cause and still needs K0 under
   its original contract. No fault downgrade/auto-clear and no automatic Motion/PI
   resume. Continued errors after successful resynchronization remain counted;
   frequent disruptions can still block demo availability even if individually safe.

Minimal implementation scope would therefore include typed parser reasons, a
small transient communication state with retained deadlines, and the
two STM32 error handlers. This is not merely deleting a fault call. No legacy
Grant/Epoch/Atomic Closure design, backlog campaign, arbitrary timeout or new RF
recovery mechanism is required.

## Regression acceptance before implementing hardware use

Normal and ASan/UBSan tests must cover real adapter/core paths, including fake
powered-output assertions (host only), with unchanged Motion/transport bounds:

- Each allowed isolated error in READY, pending-intent and RUNNING: frame rejected,
  zero auth/drive/PI/duty immediately; session rotates once; no K0-only latch;
  good traffic alone, old queued movement, held button and valid direction return
  cannot START. Fresh release/VALID Neutral/new press allows exactly one START.
- Bad STOP, valid STOP, error+movement/STOP in one UART slice, release/Neutral/
  INVALID STOP: STOP wins; no later cached command restores authority.
- Genuine source silence, stale/replayed beacon with increasing seq/RX, stale
  session and duplicates: unchanged deadlines, no invalid-packet renewal. Test
  errors/session changes immediately before deadlines to catch timer-reset bypass.
- Repeated error before admitted new-session proof and no valid resync by deadline:
  latch; no unbounded soft loop. Fresh INVALID may finish transport resync while
  never qualifying motion; HELLO alone cannot. Hold the button>1s with healthy new-
  session reports: no auto-START and no artificial human reaction-time deadline;
  later release/Neutral/new press must still be required.
- Every hard class, valid-CRC schema/version violation, capacity and unknown reason:
  immediate hard latch. Pre-existing fault+soft error cannot clear/downgrade it;
  K0 still needs fresh disabled Neutral and never STARTs.
- Boot/reset/held/reconnect and existing RF interruption regressions unchanged;
  counters/subtype timestamps retained, first_* stable through K0, no samplerate,
  timeout, classifier, GPIO, motor, PI or encoder parameter change.

These are **future acceptance criteria**, not results of an implemented policy.
This task runs offline evidence validation only; no firmware suites/build needed
for unchanged code. Targeted Motion correction and BACKWARD/LEFT mapping PASS stay;
RIGHT, independent dead-man/Neutral STOP, loss/reconnect and active reset/recovery
remain pending. MOTOR-STARTUP-01 OPEN; powered gate closed.

## Shortest continuation and preservation

**One next step:** a separate SOFTWARE-ONLY task implements/tests/builds the narrow
C proposal above, preserving old images/evidence and existing hard latches. After
accepted software closeout, operator retests the production candidate VM-OFF and
resumes remaining functional cases; no further diagnostic campaign is requested.
If errors remain frequent enough to prevent fresh-action control, retain that
availability blocker rather than claiming the underlying corruption fixed.

All original Attempt1 files and historical evidence are unchanged. Offline receipts
under `COMM_DIAG/closeout_20261212_01/` preserve firmware/tools/tests/index/HEAD;
only documentation, closure metadata and offline verification are new. Last recorded
state tick4703861 is Transport2, auth/output off; no live board query or clearing.
