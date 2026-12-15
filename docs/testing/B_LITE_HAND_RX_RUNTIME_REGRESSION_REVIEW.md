# HAND RX37980 regression — analysis and proposed resolution,15/12/2026

**Follow-up: Option C subsequently APPROVED and implemented/host-tested/one
STM32 build PASS, NOT FLASHED.** See [current closeout](B_LITE_HAND_RX_RUNTIME_CLOSEOUT.md)
and [offline runbook](B_LITE_HAND_RX_RUNTIME_RUNBOOK.md). The proposal-only scope
below records the review before approval;37980 remains rejected powered.

**37980 is WITHDRAWN from powered admission. Functional baseline FAIL.**
Recommend **C: contained STM32 RX/runtime simplification**, described below for
approval **before implementation**. No new production edit/target build/flash/
reset/commit/push in this review. Hand/Bridge/Voice and all artifact rollback remain.

[Raw report](evidence/B_LITE/HAND_INTERACTIVE_V2/regression_review_20261215_01/review.json),
[input inventory](evidence/B_LITE/HAND_INTERACTIVE_V2/regression_review_20261215_01/input_inventory.json),
[host characterization](evidence/B_LITE/HAND_INTERACTIVE_V2/regression_review_20261215_01/host_tests.log),
[preservation](evidence/B_LITE/HAND_INTERACTIVE_V2/regression_review_20261215_01/preservation.json).

## 1. Verified physical regression and measured phases

Deployment `rx_frame_completion/deploy_stm32/flash_4da3qjas` full readback matches
37980/3868e2fb…dab505. Capture `capture_a4yi_z1m`:334 raw snapshots88 +334 companion45,
ACK/tick pairs and every CLI receipt/hash verified. Capture delivery status remains
original **CAPTURE COMPLETE**; the separate **functional acceptance gate FAILS**.
Do not rewrite the original capture status. Operator confirms VM disconnected,
released Neutral. No sampled START, authorization, motor/PI output or hard/Monitor/
FIRST_FAULT; this does not grant powered permission.

| Metric | Before→after / observed |
|---|---|
| STM span |195668→314869 =119201ms |
| comm_soft |1268→2005,+737 (~371/min over recorded STM span) |
| comm_resyncs |1268→2004,+736 |
| session_lo |71079041→71079778,+737; high constant |
| protocol/local STOP count |3→5,+2; not2 physical motion sessions |
| UART/parser/overflow delta |0/0/0 (UART37 is pre-existing) |
| accepted / rejected |3610→5908 (+2298) /4057→6507 (+2450) |
| sampled last cause |3=SERVICE in334/334 samples |
| RX slice duration maximum |21ms |
| slice bytes maximum |98 |
| tail batches / extra bytes |1916→3066 (+1150) /54813→87509 (+32696) |
| pending maximum |92→93 bytes |
| consumed-byte residence maximum |14ms |
| queue left maximum |64 bytes |
| first-residence-event fields |depth/byte timestamp/event timestamp remain0 |
| feedback duration maximum |2ms |
| publication duration maximum |1ms |
| service gap maximum |23ms already at first sample, remains23 |

Counters can advance2–4 events between snapshots;333 distinct sampled event times
do not reconstruct all737 causes. All **observed latest** causes are3. Residence
max14 covers consumed bytes, not bytes discarded wholesale by the service guard.
Phase maxima need not belong to the same iteration; do not present their sum as
an exact measured timeline. They show RX dominates the recorded work and leaves
insufficient allowance for other phases.

## 2. Causal mechanism: self-generated service failure

`last_step` is set near the start of each runtime step. The next step tests
elapsed **start-to-start** against20ms, before resetting that timestamp.37980
allows the RX portion alone to run up to the20ms extension admission boundary;
work/preemption can cross it (observed RX max21). Feedback, publication, TX and
housekeeping still follow. The observed full gap23 crosses the unchanged20ms guard.

Thus the service guard is detecting an **internal scheduling failure**, not a new
UART framing/electrical failure. It correctly inhibits/retires and discards ring/
partial parser state. Moving `last_step` to the end, skipping the guard on empty
ring, increasing20ms or filtering counters would hide the failure; not proposed.

The previous host98-byte test modeled service instants but essentially zero
processing cost. It reproduced fragmentation, not the complete real-time budget.
Its time-budget safety test also already expected a subsequent service failure
after an injected20ms RX phase. That tested **fail-closed**, not forward progress.
The37980 candidate validation missed reserving whole-cycle time; this is a
validation gap of the software candidate, not an operator error.

Production-source operation-count test, normal/sanitizer, same released input:

| Source variant | Processed bytes | full restriction calls from UART owner | PI stop calls |
|---|---:|---:|---:|
|37524 nominal64 |64|130|268|
|37980 completion |98|198|404|

The loop invokes full `inhibit` before and after nearly every byte. While idle,
that traverses B2 restriction, physical-off operations, PI-result resets, Motion
STOP and Monitor disarm repeatedly. Extension amplifies this work about1.5x.
These are actual host operation counts, **not measured MCU cycles**. The RX phase
also includes CRC/parse/diagnostic bookkeeping and IRQ time; current evidence
does not isolate exactly how many of its21ms come from each subcomponent.
Publication max1ms alone does not support blaming all regression on the larger
snapshot. Retain observability rather than remove counters to appear stable.

The capture records phase elapsed wall time, not exclusive CPU cycles. IRQs or
debugger/bus interference inside that phase cannot be apportioned from these
maxima. The earlier quiet capture proves SWD polling is not necessary for the
older incidents; it does not prove zero contribution to this37980 capture.
No quiet37980 comparison or phase-exclusive profile exists. Therefore the whole-
loop budget defect and redundant work are established; a unique quantitative
split between parser/restriction/diagnostics/interrupt/debug costs is unproven.

## 3. Recovery feedback loop and fresh packets rejected by session churn

One incident is deduplicated by `comm_incident`. A fresh matching report clears
the communication hold and increments resync; that is not motion authorization.
If another internally generated service overrun follows, it is a new incident,
not an erroneous counter increment. Repeated work failures therefore cause:

`long RX → next-step service failure → flush/revoke/session++ → stale in-flight
reports rejected → fresh context/report → resync → long RX again`.

Final exact example:

- Last accepted RX314787, beacon314731.
- Service incident314815: RX age28ms, proof age84ms; proof was not expired.
- Last decoded report received314867 echoes beacon314814 (age53ms then), sample
  age17ms, but carries session71079777 while central is already71079778.
- That packet must be rejected by existing session validation even though the
  beacon/sample themselves are recent. `accepted_live=0` at final sample is real.

The recovery path amplifies traffic/state churn after the scheduler failure;
its share of elapsed work and any contribution to later gaps are not isolated.
It is not established as the initial cause. Do not weaken generation fences
or allow held-source restart to compensate. No automatic motion occurred.

37524 quiet/live8/4 events per roughly minute and V1's41 soft events/180s already
show a pre-existing instability; reverting is not proof of stability. The repeated
per-byte heavy restriction pattern exists in V1 and37524.37980 amplified that
pattern and exhausted the global budget. The prior physical four-direction V1
checkpoint retains its scoped acceptance, not a communication-reliability claim.

## 4. Bridge console and boot anomaly

Console `console_86tf6xf6.log`:8152 bytes,189 complete `41` lines,77 exact
`rst:ets Jul29…` malformed repeated lines and one other truncated rst-prefixed
line. There is one complete application boot banner. No intact reset reason
supports counting each fragment as a physical reset. Preserve bytes unchanged.

After the successful boot, Bridge IDaf7f72575e2eb484 matches the diagnostic peer
ID and stays constant through334 samples; Hand ID also stays constant. This does
not establish the physical cause of the pre-boot anomaly, but does not support
repeated Bridge resets as cause of the steady-state service storm. No shared
cause with the STM32 RX workload is demonstrated; keep this a separate OPEN item.

Newline prelude has scoped hardware evidence: LOCAL_TX id1/11bytes followed by
actual central MODE_RESULT request1/outcome10/selected1. This is one successful
first-command transaction, not proof of why the older first inputs failed.
Do not rebuild Bridge or modify Voice merely for this anomaly in the chosen scope.

## 5. Compare A/B/C

| Option | Effort / evidence | Reliability assessment |
|---|---|---|
|A: restore exact37524 |Very low; existing artifact/readback, no new build |Removes observed amplification, but leaves demonstrated old residence/proof incidents. Temporary fallback only; not a stable-runtime solution or powered admission. Requires separate operator approval. |
|B: reserve non-RX budget/reduce current tail work |Small code change; prevents one known overrun mode |Still pays heavy control work per byte and trades slice delay against queue delay. Likely leads to more budget tuning. Not recommended as the next candidate. |
|C: separate fast RX validation from full control side effects |Contained STM32 refactor; focused semantic/timing tests and one build |Best-supported route: removes redundant O(bytes) control work while retaining protocol and all deadlines. No promise of hardware PASS before verification. **Recommended.** |

No requirement of the approved model demands per-byte PI reset/Monitor disarm or
finishing a whole frame in one main-loop step. The essential authorized functions
are valid commands, centralized source/mode permission, STOP/dead-man, real loss
STOP/no automatic restart, bounded work/memory and Motor Monitor. C simplifies
execution while preserving these, rather than treating the model as safety-
certified equipment or dropping protections to get a demonstration.

## 6. Exact C scope for approval — NOT IMPLEMENTED

**One STM32-only runtime change, no Hand/Bridge/Voice protocol redesign.**

1. Return to a fixed maximum64 received bytes per step. Remove frame-completion
   extension. Keep current256-entry ISR ring (255 usable), original byte timestamps,
   COBS/CRC/schema parser and partial-frame carry. No new heap, packet queue, DMA,
   RTOS task, clock/pin/baud/priority or timing parameter.
2. Before every byte, run a small integer/time guard: original `icr_tick`, UART
   error flag and revocation/fault transition checks. If an authority is lost or
   a new transport/fault event occurs, apply full inhibition immediately.
3. Full B2/Motion/PI/Monitor restriction occurs at step entry, each completed
   packet's state change, parser/transport faults or newly expired authority,
   and existing control/apply/export boundaries. It is not repeated solely
   because another byte of the same undecoded frame was read.
4. Justification/invariant: only main-loop packet/control/error processing changes
   authority or enables output. Between decoded packets, a raw byte can neither
   grant authority nor enable a motor; time/error transitions are still checked
   per byte. At entry, an already-unauthorized output is inhibited. The atomic
   motor apply guard stays unchanged and rechecks authority/error before CCR/STBY.
5. STOP remains immediate on validated STOP completion, before later queued
   packets or control work. Do not bypass CRC or scan unvalidated byte patterns
   for STOP. Mode/direction/Neutral/dead-man transitions retain full restriction.
6. Keep20ms service guard at its current start-to-start origin, per-byte residence
   limit20, admission120, beacon expiry160, receive timeout200, and current
   session/sequence/source/arbitration/recovery counter semantics. No retiming,
   counter suppression, implicit reauthorization or automatic START/replay.
7. Feedback/Motion/Monitor/PI stay in their existing owner/schedule (10ms acquisition,
   startup440, stationary200, settle1000, PWM20%, Hand30s/Voice4s/turn90). No RX flood
   may starve them: fixed64 work returns to the main schedule on every step.
8. Keep current45-word diagnostic observations and88-word frozen snapshot for
   comparison; tail counts naturally remain0 with extension disabled. No new
   per-byte text logging or broad diagnostic expansion. Only minimal metadata/
   tests/docs needed for the changed runtime/build identity.

The fast-guard/full-effect distinction must be validated before accepting the
refactor; this is not approval to omit an actual safety predicate. C has not yet
been coded or built, per the user's instruction to present structural scope first.

## 7. Focused verification and deployment/acceptance plan

Current review: operation-count A/current cases ×normal/san=4 executions; recovery
dedupe/progress case ×2 PASS. No C implementation tests claimed. Full raw334/334
and deployed/rollback hashes verified; no target build or hardware operation.

After C software approval, perform exactly one focused validation/build cycle:

- Compare functional decisions/output states before/after refactor: source/mode,
  fresh press, Neutral/direction, STOP, CRC/schema/sequence/stale proof, actual
  communication loss and held reconnect/no auto-resume.
- Inject nonzero RX **and** background execution time, including the measured
  RX21/non-RX phases as adverse cases. A genuine>20ms full-cycle stall must still
  increment service incident/inhibit; do not make that test pass by shifting time.
- Test expiry/error at every critical parser/packet/apply boundary, bounded RX
  flood and feedback/Monitor servicing; guard crossing during decode/apply,
  startup/settle/hard-fault persistence and original caps remain protected.
- Test enough valid bursts/partial frames to show forward progress, not merely
  fail-closed. Host timing remains modeled; real MCU metrics must follow.
- One STM32 build after those gates, immutable artifact+hash manifest. Hand771360,
  Bridge806384, current37980,37524 and V1 remain exact. No automatic flash.

**No C artifact exists yet, therefore no new flash command is released here.**
Do not reuse the37980 runbook's powered step. After a separately approved C
deployment, the concrete operator order is:

1. Home Wi-Fi, VM physically disconnected, wheels secured/raised/unloaded. Close
   old debugger/capture. Manual STM32-only flash/verify/full readback against
   the newly generated exact C manifest. No Hand/Bridge flash or extra cold boots.
2. Bridge console stays open; wait≥5s/readiness; use the observed newline prelude
   and require actual central HAND acknowledgment. Released Neutral, no direction.
3. One120s VM-OFF baseline with existing frozen88+45 capture. Require source/accepted
   progress, no new unexpected soft/resync/STOP/session churn, no UART/parser/
   overflow/hard fault, zero output. Whole-loop service must remain within the
   retained limit, and queue/phase/proof fields must corroborate real progress.
4. Any new incident: stop with that single capture; no reset/flash/powered retry
   loop. Diagnose its actual phase/age, not tune a deadline.
5. Only after baseline acceptance and powered approval: one raised-wheel natural
   held F→Neutral→B→Neutral→L→Neutral→R chain; ordinary rejection can recover after
   genuine new Neutral/direction, release and Neutral STOP work, no reversal/stale
   restart. End with release/cut VM before closing captures.
6. Genuine loss/reset/expiry/fault still needs fresh operator reauthorization;
   deferred physical safety cases/full B2/ground/standalone are not accepted by
   the baseline or natural chain. Voice hardware remains deferred.

Exact executable C deployment commands/runbook must be generated with the tested
C artifact, not a placeholder path or an unbuilt image. Current action is approval
of this software scope; deployment will remain a separate approval step.
