# Option C hardware / proof freshness review —15/12/2026

**Follow-up:** bounded Bridge first-incident trace separately approved and
implemented/host-tested/one Bridge build PASS, NOT FLASHED. See
[closeout](B_LITE_BRIDGE_FIRST_INCIDENT_CLOSEOUT.md) and
[pending deployment runbook](B_LITE_BRIDGE_FIRST_INCIDENT_RUNBOOK.md).
Historical proposal-only notes below retain the original review scope.

**38092 exact deployment/readback PASS. Communication baseline FAIL; powered
operation is NOT APPROVED. Preserve Option C; no functional firmware correction
is justified yet by the saved data.** Source/Hand/Bridge/Voice/deadlines unchanged,
no target build or device/reset/flash/commit/push in this review.

[Full raw verification](evidence/B_LITE/HAND_INTERACTIVE_V2/freshness_review_20261215_01/review.json),
[input inventory](evidence/B_LITE/HAND_INTERACTIVE_V2/freshness_review_20261215_01/input_inventory.json),
[focused characterization](evidence/B_LITE/HAND_INTERACTIVE_V2/freshness_review_20261215_01/host_tests_final_02.log).

## 1. Exact baseline gate failure

Deployment `runtime_simplification_20261215_01/deploy_stm32/flash_lc1kzbt6` and
capture `readiness_once/capture_7gk3hg5c` full readbacks match38092 bytes / SHA256
`1bfef6812cfd4ce18af778609ea82a28e7548d3b69043e16b54783f220e5e647`.
334 raw88-word snapshots +334 companion45-word records verified against all1003
capture CLI logs, their hashes and identical request ACK/tick. Original **CAPTURE
COMPLETE** status is preserved; it does not mean functional acceptance PASS.

Executing the original read-only offline gate reproduces **Python line20**:

```python
assert all(not s[k] for s in ss for k in ('starts','authorized','drive_permit','faults','icr_fault','first_valid','stby','ccr1','ccr2','pi_enabled_mask','comm_hold'))
```

First failing field: **snapshot181 / ACK181 / tick172310 / `comm_hold=1`**.
Host timestamp `2026-12-14T19:24:41.777057+00:00`, i.e.
`2026-12-15 02:24:41.777057 Asia/Bangkok`. Every other field in that predicate is0.
This is a real communication hold, not unauthorized motor output or a faulty
assertion. Do not remove `comm_hold` or weaken the gate.

That sample also has stateIDLE, released0, accepted_live0 and old accepted proof
age211ms. Latest decoded packet is fresh enough but belongs to the retired epoch.
Independent later predicates fail on qualification, proof age, counter stability
and session stability as recorded in the machine report.

Second sampled qualification failure: snapshot324/tick223871, stateIDLE/released0,
flags5 (`VALID|PRESS` without ENABLE), accepted_live1. Session-change handling
resets Hand debounce/qualification; flags5 can appear while the physical button
is released but not yet release-qualified. This does not prove a stuck button or
classifier defect. Source age is fresh and this sample does not show a new START.

## 2. Exact deltas and Option C effectiveness

STM span108031→227462 =119431 ticks/ms; host elapsed approximately118s. Keep
clock domains separate; these are not an oscillator/WCET or STOP-latency test.

| Field | First→last | Delta |
|---|---|---:|
| comm_soft |8→16|+8|
| comm_resyncs |9→17|+8|
| icr_stops |7→15|+8|
| session low |319982474→319982482|+8|
| UART errors |38→38|0|
| parse errors / overflows |0→0 /0→0|0 /0|
| RX bytes |312161→659806|+347645|
| accepted / rejected |5264→11129 /37→78|+5865 /+41|

Session high and both decoded peer IDs stay constant. Eight distinct epochs were
sampled; one additional intermediate epoch is skipped by the two-event jump at
snapshot55.332/334 samples READY,2 IDLE; sampled ratios are not exact dwell times.
All samples: no START/authorization/PWM/STBY/PI-enable/Monitor or FIRST_FAULT.

| Runtime diagnostic | Observed maximum; first and last maxima unchanged |
|---|---:|
| service gap |4ms|
| RX slice |3ms /64bytes|
| consumed-byte residence |3ms|
| queue pending / queue left |29 /1byte|
| feedback / publication |2 /1ms|
| tail batches / bytes |0 /0|

This is scoped hardware evidence that Option C removed the major scheduling
regression: no SERVICE/residence latest cause appeared, their maxima stayed4/3ms
and no UART/parser/overflow increase occurred. Preserve the runtime. It does
not establish production WCET, complete communication reliability or powered
motion/STOP acceptance. No reason to revert to37524/V1 or tune RX budgets.

## 3. Initiating expiry versus saved-proof expiry after STOP

The console's soft8 event at95607 predates the first baseline snapshot by12424ms;
it is cached history, not a baseline increment. Snapshot54→55 contains soft8→10,
STOP7→9 and session+2. **soft9's individual cause/timing/STOP provenance is not
saved**; do not reconstruct it from the later cache.

Every individually retained new event has the following ordering:

| soft | Saved beacon | Last accepted RX | Bridge STOP | Expiry | STOP→expiry |
|---:|---:|---:|---:|---:|---:|
|10|127110|127205|127214|127270|56ms|
|11|136923|137029|137058|137083|25ms|
|12|160738|160858|160875|160898|23ms|
|13|172099|172198|172226|172259|33ms|
|14|186505|186623|186635|186665|30ms|
|15|213674|213754|213778|213834|56ms|
|16|223648|223744|223783|223808|25ms|

All seven STOP source fields are2=BRIDGE; expiry equals **stored beacon+160**.
The prebaseline cached soft8 likewise follows STOP95553→expiry95607. The strong
diagnosis is saved-proof expiry after STOP retirement, consistent with previously
READY/released samples. **There is no sample between each STOP and its expiry**,
so this is not definitive proof of retirement timing for all seven. An already-
unqualified IDLE source can receive a STOP that increments the counter without
retirement, then undergo initiating expiry at the same deadline. The focused
counterexample reproduces that ambiguity; hidden INVALID input in that model is
not asserted to have occurred physically. Even `comm_saved_rx=1` after expiry
cannot distinguish the two, since initiating expiry also saves proof on revoke.
The latest STOP cache cannot identify the eighth baseline STOP or classify soft9.
Do not label all eight initiating expiries or all eight secondary ones. No
incident counters are suppressed.

Actual unchanged core semantics: STOP retires the released/active session and
`save_proof` preserves its original receipt/beacon deadline. When it later
expires, `comm_soft` records the event; the already-retired unused session is
not retired again. Fresh validated new-epoch source clears the hold/resyncs,
but cannot automatically restore movement or the control hold.

## 4. Proof lifecycle and why RX does not necessarily renew it

1. STM32 creates genuine STATUS with its own tick/session every40ms when its
   nonblocking UART slot is free;49-byte framing at115200 takes about4.25ms on
   the wire. This arithmetic is not a measured per-hop latency.
2. Bridge parses STATUS, binds its own Bridge ID and forwards its latest genuine
   context over ESP-NOW nominally40ms, gated by the single RF TX owner. `status_at`
   is a Bridge-local arrival clock; it does not replace central `beacon`.
3. Hand copies that context, samples locally and publishes nominally20ms. Its
   fresh local `age` is sensor acquisition age, not the network/proof round trip.
4. Bridge forwards the validated current Hand report without inventing a new
   beacon/session; its RF callback is not proof of STM32 acceptance. Latest report
   queue and UART ownership still apply; STOP precedes ordinary forwarding.
5. STM32 checks complete CRC/schema/source/mode, peer/session, increasing sequence
   and original beacon admission≤120ms. Only accepted Hand source updates
   `last_rx` and copies its actual beacon. HELLO/bytes/duplicate/rejected old epoch
   cannot refresh proof. Even a new sequence with the same accepted beacon
   renews receipt time only; the original beacon still expires at+160ms.

Recorded sensor age2–22ms, latest decoded beacon age at receipt19–103ms. These
show fresh samples/context in retained packets, but do not separate the RF,
publisher scheduling and UART components. Sampled accepted beacon values never
decrease; this is not a per-packet reorder trace.

At the actual first gate failure:

```
accepted RX172198 / beacon172099 / epoch319982478
Bridge STOP172226 (retirement at STOP versus later expiry is not sampled)
proof expiry172259 =172099+160, RX age61
decoded RX172298 / beacon172219 / epoch319982478 (old)
snapshot172310: accepted_live0, comm_hold1, new central epoch319982479
```

The beacon172219 was created before STOP; it is only79ms old at receipt and the
local sample is fresh. By its receipt, the old epoch has been retired either at
STOP or at expiry; **its epoch is wrong**, so it cannot restore/renew source.
The STM32 receiver is applying the intended replay/session boundary. Resync is
visible by snapshot182/tick172666. This ordering does not establish exactly when
Hand generated or Bridge forwarded that packet: neither clock-domain trace was
saved, so no fabricated cross-clock timestamps are reported.

## 5. What is missing; smallest next step

Confirmed preceding action in seven cached new chains is **Bridge-origin STOP**.
The source code has several possible paths: RF TX suspension/send-error change,
recoverable UART parse/partial error, recoverable RF decode error, UART line-event
recovery, or a queued Voice/control transaction being reset. A completed HAND
mode transaction normally leaves Voice idle; there is no saved evidence of a
new Voice session, but the STM source2 STOP alone cannot attribute the producer.

Existing console `console_9es0veoe.log` records the actual first mode ACK but no
STOP subtype or RF TX diagnostic snapshot. It has no UART_RECOVERY/FIRST_FAULT
line. There are no periodic host markers proving logging coverage through every
event, so absence of a line alone is not a universal exclusion. Hand's existing
gesture diagnostics do not export these Bridge causes. STM's UART38 is unchanged
and says nothing about errors on the opposite Bridge RX direction.

Thus the **remaining root-cause gap is Bridge STOP provenance and immediate
pre-STOP central qualification**, not proof that
STM32 must accept fresher-looking old-session traffic. No physical RF latency,
callback delay, UART/CRC failure or Hand defect is uniquely established. Do not
change deadlines, proof acceptance, recovery counters or Voice based on this gap.

Proposed shortest follow-up, **not implemented**: one Bridge-only diagnostic
candidate that freezes the first STOP producer/cause after an explicit diagnostic
arm, before clearing pending state. Bounded fixed RAM record, no protocol/safety
semantics change, no per-packet logging, nonblocking bounded export. Record:

- Bridge boot/local tick, producer and parser-origin/result, STOP queue/TX tick.
- Existing RF suspension/send-error/timeout counts plus current callback/first-
  timeout ticket, owner, start/completion/consume times and event lag.
- Last genuine STATUS session/beacon and its Bridge arrival time; latest Hand
  seq/session/beacon/flags/age and Bridge arrival time. Clocks remain labeled.
- UART recovery/event state and whether STOP came from gateway or `vbl_take`;
  inspect existing Voice state without changing its behavior.

After separate diagnostic software/deployment approval: keep exact STM38092 and
Hand771360; VM disconnected/Home Wi-Fi, current mode ACK/READY, arm once and run
one capture until the first new event, at most120s. Collect frozen trace+A+B and
stop. No powered continuation, cold-boot loops, generic baseline repetition or
analyzer campaign. With a concrete trigger, correct only its demonstrated defect;
if it is genuine transport loss, preserve STOP and assess the physical cause.
Bridge provenance will identify the STOP producer; it is not by itself a direct
measurement of central released/authorized state at the STOP instant. Do not
silently expand this into an STM32 runtime change. This is an observability
proposal, not a working-motion fix or deadline relaxation.

## 6. Focused characterization / preservation

11 core characterization cases ×normal/sanitizer =22 case evaluations PASS,
covering eight measured tuples under the explicit READY-at-STOP model (one
prebaseline), an unqualified-STOP ambiguity counterexample, distinct primary
expiry without STOP, genuine advancing proof, duplicate/HELLO rejection, current
epoch binding, released-debounce flag5 and no auto-START. Real unchanged Hand/
Bridge/central core used; synthetic clocks include explicit offsets. These tests
explain semantics, not the unknown hardware STOP trigger or physical output timing.
Initial fixture HELLO flags were corrected to valid schema; failed log retained.

No functional production files changed, no target build, no new deployment
manifest/artifact. Existing Option C manifest remains immutable and identifies
the flashed image. V1/37524/37980/38092, Hand/Bridge/Voice and all raw evidence
remain preserved. The runbook's conditional powered step is blocked by this
baseline failure until the remaining communication issue is resolved.
