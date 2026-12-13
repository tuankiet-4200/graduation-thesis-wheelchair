# B2 — Targeted communication blocker investigation

12/12/2026, Asia/Bangkok. Option B / ICR, `develop`, HEAD
`427a7ea2a1d909635b9d1dff4d144895f742d790`. **COMMUNICATION AVAILABILITY BLOCKED;
no new firmware defect or unique hardware root cause confirmed.** Offline evidence
review and host tests only. No firmware edit, target build, board access, flash,
reset/K0/VM, powered validation, B3, commit or push.

## Evidence and independent verdicts

[Machine verification](evidence/B2_ICR/COMM_BLOCKER/investigation_20261212_01/verification.json)
contains full transition snapshots and raw-log references for all six supplied
captures. All six full readbacks match corrected VM-OFF 33228 bytes, SHA256
`489e70fc1ff6a1cf8729fe9fac43064ee1dd70527d52e33c58dd1f2e917168de`;
software manifest SHA256
`b7b106c03fe62e54371dd1c10a3bca8d1cd222d7d6b8488ee81e81adc9802639`.
Schema v2 `0xB2000002`, 78 words/312 bytes, profile1. Verified 1768 command-log
hashes, 1780 payload hashes, and decoded all **878 frozen snapshots** from raw SWD
logs against JSON/ack. Every sampled output remains inhibited, STBY/CCRs zero;
faulted samples have auth/drive/PI/duty zero. No unsafe output observed in samples.

Paths below are under `docs/testing/evidence/B2_ICR/hardware/`.

| Capture | Samples | Independent result |
|---|---:|---|
| `remaining_vmoff_recovery/capture_lr9inu15` |94|Motion fault recovery PASS: recovery1→2; first clear at1718312, READY by end; starts/generation unchanged1; first record retained |
| `remaining_vmoff_a1_backward/capture_b_s0oyle` |1|Already Source Timeout1 at1863323; no new START. Initial A1 BLOCKED, onset not captured |
| `remaining_vmoff_source_recovery/capture_vc869v2z` |145|Still latched timeout; RX+86828/sequence+1477 in29849ms, UART/parser/overflow deltas0; source reception has resumed, not an observed new timeout |
| `remaining_vmoff_a1_recovery_backward/capture_h81iq0t4` |216|K0 recovery2→3 without board reset; BACKWARD mapping PASS logical. START2199466→monitor2199906=440ms |
| `remaining_vmoff_a2_left/capture_6uw35a_t` |218|K0 recovery3→4; LEFT mapping PASS logical. START2372564→monitor2373005=441ms, at/after unchanged440ms threshold |
| `remaining_vmoff_a3_right/capture_4e93ozxh` |204|K0 recovery4→5, then new parser/Transport Fault. RIGHT BLOCKED: starts/generation remain3 |

BACKWARD RUNNING ticks2199599/2199798: command2/Motion3, targets RIGHT/LEFT
−30000/−30000 millirpm, logical duty−156/−156 then−194/−194; electrical A/B
+156/−156 then+194/−194. LEFT RUNNING2372713/2372934: command3/Motion4,
targets+30000/−30000, logical duty+162/−162 then+194/−194; electrical A/B
−162/−162 then−194/−194. Each run increments generation/starts once and enables
both PIs. Both terminate with live Monitor reason1/mask8, not B2_MOTION mask4.
No physical direction/trajectory or powered performance is claimed.

Dead-man release and Neutral STOP remain **PARTIAL**: startup monitor preempted
independent acceptance. Monitor safe-off cannot substitute for either STOP cause.
Loss/reconnect, held/reset/recovery under their active-run preconditions remain
unverified by these captures. Full B2/powered acceptance stays OPEN;
MOTOR-STARTUP-01 OPEN. Earlier targeted FORWARD correction PASS is retained.

All 20 original first_* fields remain identical across these captures (first_tick
391822/origin8/stage4/Monitor startup failure from the earlier FORWARD). K0 clears
live state, **not** this historical downstream record. It cannot identify the
new Source Timeout or A3 parser cause. Later monitor assessments above use live
start/trip and generation, not the original first record.

## A3: narrowest supported interval

All session high words remain2864272144. Within A3:

| Index / tick | Fault / parser | Session low / recovery | Other observations |
|---|---|---|---|
|0 /2512139|4 /0|1720069877 /4|Previous Monitor latch; RX6706385, starts3 |
|35 /2519402|0 /0|1720069878 /5|K0 succeeded, IDLE immediately after revoke; later READY; no new START |
|202 /2554147|0 /0|1720069878 /5|READY, RX6828425, seq1714, intent0 |
|203 /2554346|2 /1|1720069879 /5|RX6828983, seq7, intent0, starts/gen3, B2 faults0 |

Raw dumps `cli_0407.txt` and `cli_0409.txt` bracket the new event in
**(2554147,2554346] ms**, width199ms. RX+558 within that bracket. Total A3
RX+122598 (6706385→6828983); UART45→45, parser0→1, overflow0; icr_stops4
unchanged, downstream motion faults0 after recovery. Seq reset is consistent with
fault-driven session rotation followed by some accepted new-session reports;
it is not evidence of a sequence-wrap fault. No positive pending intent is sampled,
but raw Hand button/qualification is not recorded, so operator/button fault is not
inferred. No new START occurred, even between snapshots (counter unchanged).

Parser rejection is confirmed. Its STM32 handler directly requests Transport
Fault, so it is a sufficient explanation for the latch. Another Transport trigger
could precede it inside the same199ms interval: schema v2 has no first communication
cause/timestamp and cannot establish ordering. Do not claim an exact fault tick,
CRC error, partial expiry or sender from this bracket. These CLI logs contain
memory dumps, **not** UART wire bytes. No Bridge FIRST_FAULT or native RF ticket/
callback trace was supplied; absence of those logs is not proof no Bridge fault
or RF suspension happened. Continued RX also does not prove RF TX never locked.

## Exact firmware paths

Relevant source is unchanged. Constants and protocol remain20ms publication,
40ms STATUS/sample age,120ms beacon admission,160ms beacon expiry,200ms receive
watchdog,20ms queue/main gap,10ms partial-frame gap,64-byte STM32 slice.

**Only two STM32 sites increment parse_errors**, both in
[icr_stm32.c](../../firmware/stm32_controller/ICR/Src/icr_stm32.c):

1. Line105: `icr_parse(...)<0` while consuming timestamped RX bytes.
2. Line112: ring observed empty, then `icr_expire(parser,wall_clock)<0`.

Both immediately call `icr_fault(...,ICR_TRANSPORT)`. The shared
[parser/decoder](../../firmware/common/icr/icr.c) returns negative for:

- Nonempty partial frame with interbyte/service expiry>=10ms (also checked before
  each newly parsed byte); parser clears collecting/used and records rejection.
- Encoded-buffer overflow (47-byte capacity).
- At delimiter: COBS invalid/decoded capacity or length invalid; raw version not2,
  CRC16 mismatch, or schema violation (type/source, flags, command0..4, age<=40,
  enable/press/valid/nonzero-intent consistency, etc.). Empty delimiters are benign.

A complete, validly framed old-session/duplicate/out-of-order/stale-beacon COMMAND
passes the parser, then is rejected by `icr_receive`: **no parse_errors increment,
no immediate Transport latch** from those admission rejections. A schema-invalid
frame with valid CRC does increment parse_errors. This distinction matters.

Other STM32 Transport paths (can occur with parser delta0): initial/rearm RX API
failure; ISR ErrorCode/RX rearm failure; ring overflow; HAL UART error callback;
`repair()`; main service gap>20ms; RX byte residence>20ms; TX STATUS submission
failure; decoded Bridge LINK_FAULT; fatal path. Motion final-commit guard also
propagates rx_error. UART error callback alone increments uart_errors; RX API
failures and other paths need not. Thus UART delta0 does not exclude all transport
triggers, and it never excludes CRC/data corruption detectable only by the parser.
No historical backlog optimization is inferred from aggregate throughput.

Bridge can send LINK_FAULT after its first hard fault: event-queue full, non-DATA
UART event, RX query/read/residence error, UART frame/partial rejection, malformed
RF schema, RF ownership/integrity/link fault, or short/failed UART submission.
These are in [Bridge app](../../firmware/esp32_bridge/main/app_icr.c), `fail()`/
`icr_bridge_fault()`/sticky link notification. A genuine matching TX callback
interruption follows the existing STOP/hold/session-renewal policy instead; it
is not automatically LINK_FAULT. It can still prevent timely source proof.

## Source Timeout, validity, session and recovery

`icr_tick()` faults when have_rx and either now−last_rx>=200 or
now−echoed_beacon>=160, **including IDLE/READY**. Receive timestamp and sequence
advance only after valid schema, current tuple, increasing sequence and beacon
age<=120 admission. Fresh INVALID/AMBIGUOUS reports renew liveness without movement;
invalid gesture alone does not cause timeout. Active INVALID revokes intent/STOP;
valid gesture returning cannot auto-resume. Source timeout names a missing timely
source proof, not necessarily loss of every UART byte or radio power.

Hand echoes the STM32 STATUS beacon unchanged; Bridge does not replace it. A gap
in reverse STATUS delivery (STM32 UART→Bridge→RF→Hand), a Hand publisher/TX pause,
or discarded stale/session-mismatched frames can exhaust source proof while UART
HELLOs or other frames continue. Recovery/STOP increments session, clears have_rx/
have_seq/intent/release qualification; Hand revokes/reset seq and Bridge drops
pending/sequence state when the new STATUS arrives. K0 requires fresh admitted
valid disabled Neutral plus transport readiness; clears live fault, rotates once,
never STARTs. Enabled/held reports cannot rearm through recovery. These paths and
old-session rejection are covered by host checks.

The A1 timeout is already latched in its sole snapshot. Last saved healthy
recovery sample is1734725; timeout observed1863323: **128598ms unobserved**.
Traffic is already progressing in the timeout session and later continues for30s.
That demonstrates post-event communication, not uninterrupted pre-event proof.
Fault remaining1 during idle reception is expected latching, not repeated timeout
execution. Exact last_rx/beacon at the original expiry, packet validity/tuple,
accepted/rejected counts and RF state are absent. Cannot select160ms versus200ms,
identify a lost RF direction, or attribute this episode to the earlier B1 bug.

In BACKWARD capture, an additional STOP/session change at2192910 precedes START
(stops3→4, session9873→9874). Its origin is unknown; not counted as dead-man STOP
from RUNNING. This is retained rather than silently treated as a fresh K0.

## Hypotheses and host result

**No new confirmed firmware defect. No unique root cause reproduced.** Ranked
mechanisms, with scope of support:

1. **A3 frame damage/truncation or>=10ms partial gap**: highest direct support is
   one parser rejection coincident with the new latch; CRC/COBS/length/gap cannot
   be ranked further without wire/byte timestamps. Correct-CRC schema violation
   is another compatible mechanism, but no malformed publisher path found.
2. **A1 temporary missing source/beacon proof**: compatible with the watchdog and
   later recovery; uplink publisher/RF gap and reverse STATUS/beacon gap are tied,
   unranked alternatives. RF suspension is possible, not observed here.
3. **Session/status ordering or scheduling defect**: possible but currently weaker
   than the mechanisms above; no old-session/duplicate input reproduced parser
   errors, and normal K0 round-trips return READY without reset. A scheduler/RX
   API fault could coexist in A3's199ms window; no timing/error-subtype trace.

[Host results](evidence/B2_ICR/COMM_BLOCKER/investigation_20261212_01/host_results.json):
7 focused scenarios, **337834 checks per mode**, normal and ASan/UBSan/float-cast
PASS against the real STM32 UART owner + B2 integration with fake HAL, VM-OFF.
They demonstrate fresh INVALID idle stays live; stale echoed STATUS expires at160ms
while RX increases; Hand silence with Bridge HELLO traffic also expires; wrong
session/duplicate frames do not become parse errors; separate CRC/schema/partial
injections each reproduce parse+Transport with UART/overflow delta0 and later RX
progress. These are **injected host mechanisms, not synthetic hardware evidence
or reproduction of the unknown initiating hardware defect**.

Existing ICR core/actual STM32 adapter/RF policy, actual Bridge entry21 scenarios
and Hand entry10 scenarios PASS normal + ASan/UBSan (`icr*_tests.txt`). No target
build, historical full regression or RF diagnostic campaign. Existing post-flash
[B2-UART-SYNC-01](B2_ICR_UART_SESSION_SYNC_LIMITATION.md) stays separate: initial
RX0/Bridge-reset workaround is a different captured symptom; no shared cause proven.

## Smallest next action and correction boundary

Do not change parser policy, session validation, timeout values or Motion based on
these captures. A specific correction is not justified yet. **Recommend one bounded
idle/recovery diagnostic capture**, with existing firmware and passive timestamped
UART observation in both directions plus the existing Bridge first-fault/RF logs
if already readable. Preserve current evidence before any separately authorized
K0. Decode COBS/CRC/schema/session/seq/beacon on the actual wire. Read existing
STM32 runtime last_rx/beacon/accepted/rejected and parser counters via ELF symbols
alongside the existing frozen v2 data; do not redefine v2 fields or infer absent
fields as zero. First prepare/review the read-only host capture/decoder change in
a separate software task; no board operation or diagnostic firmware here.

This is the minimum missing discriminator: actual bad frame or gap versus valid
wire frames lost/rejected downstream; admitted receive expiry versus stale beacon.
Freeze the first failing window and stop, no reset loop or new gesture campaign.
If no passive UART instrument is available, explicitly report that limitation;
more copies of the same v2 polling snapshots cannot identify CRC versus gap.
Only if those observations identify a repeatable software error should a minimal
correction and its regression be implemented in a subsequent software task.

## Single-operator feasibility under440ms protection

The earlier4s gesture holds inevitably let zero-feedback startup protection win.
Do not extend it, simulate encoder input on hardware, or call fault-safe-off STOP.
For release/Neutral STOP, use separate prepared **short** cycles: qualify Neutral,
press, first direction, then promptly release (or promptly return Neutral) without
waiting for a remote RUNNING review. Accept only if a new generation/START and
independent STOP/revoke are recorded before a monitor trip, with no fault and no
held resume. A missed RUNNING poll alone need not fail if latched run/termination
fields and action evidence unambiguously establish the order. Do not count an
ambiguous START counter alone as STOP acceptance. One bounded attempt per case;
if protection wins, retain PARTIAL.

Loss/reset needs a real action **after** START and before monitor fault. With~200ms
SWD polling plus classifier dwell, a human reaction to displayed RUNNING cannot
reliably fit440ms. Place the correct USB/reset controls within the free hand's
reach and preplan the sequence, but do not promise repeatable coverage from that
alone. More practical for one operator is a separately prepared **one-shot host
trigger of a real physical disconnect/reset**, conditional on verified fresh
RUNNING and only if the actual hardware exposes a confirmed controllable reset/
power line. Preflight actual control latency must fit the remaining window;
USB serial close is not power loss, host RAM injection is not a physical reset,
and no DTR/RTS/USB-power capability is assumed available. Preserve pre-reset first
record and use independent case criteria. This fixture/helper is proposed, not
implemented or authorized to operate in this task.

If no suitable real actuator exists, use a second person or real encoder movement
under VM-OFF sufficient for both wheels' signed startup proof; manual feedback is
not the default single-operator method and still retains wrong-direction/stall,
4s/90deg limits. If none is practical, active loss/Bridge/STM32 reset gates stay
PARTIAL/NOT RUN and powered testing remains blocked. No motor protection change
is required or justified to make these tests easier.

## Preservation and stopping point

New files are under
`docs/testing/evidence/B2_ICR/COMM_BLOCKER/investigation_20261212_01/` plus this
report and short status/limitation/runbook cross-references. Before/after receipts
check all3617 pre-existing B2 evidence files and903 source/config/test/helper files.
Original failed/successful sessions, manifests, binaries and first records are
unchanged. Git index/HEAD unchanged, no stage/commit/push. Last **recorded** state is
A3 Transport2, downstream faults0, starts/gen3, outputs off; no live query now.

**Next single step:** prepare/review the bounded host-only communication diagnostic
capture described above, before resuming remaining B2 VM-OFF functional tests.
