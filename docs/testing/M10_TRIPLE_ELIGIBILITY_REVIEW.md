**Diagnostic-only source now approved/checkpointed and built. Use [new Hand-only deployment and RF-only diagnostic commands](M10_HAND_ELIGIBILITY_DIAGNOSTIC_RUNBOOK.md); earlier root-cause uncertainty and failed evidence below remain unchanged.**

# HAND-to-VOICE eligibility cancellation — offline investigation

18December2026. **Root constituent predicate UNRESOLVED. Diagnostic-only software
candidate, HOST-VERIFIED / NOT TARGET-BUILT / NOT DEPLOYED. No new hardware campaign.**
Deployed Hand timing6293c410/app06c4e9c3…8dea37, Bridge RF5, STM32 F-01 and Voice V3
remain unchanged. No timing adjustment, logic relaxation, flash/reset/commit/push.

## Preserved evidence and exact meaning

`hardware/m10_rf5/hand_to_voice_rf_only_20261218_01/`129 files and original ABORT
remain byte-identical.29 raw STM32 snapshot/companion pairs and88 CLI receipts
hash/decode/ACK verified; Hand/Bridge BINs reconstruct exactly. HAND admission passed,
no UDP/network/Voice dependency was used. Entire capture stayed HAND, zero START/
generation/output/fault. Deltas STOP+1/resync+1,soft/hard/UART/parser/overflow0; no
HAND-to-VOICE request or ACK. Prior943ms VOICE-to-HAND scoped PASS is preserved.

| Observer event | Hand observer time | Meaning |
|---|---:|---|
| PRESS p20/count0 |14429ms|First LOW began14409;20ms stable qualified press |
| RELEASE p186/count1 |14615ms|First raw HIGH14595;20ms stable qualified release |
| REJECT p9/total358/count1 |14767ms|Aggregate eligibility became false during second LOW candidate, before debounce completed |

Second candidate LOW began14758ms. Its elapsed9ms is **not a completed9ms operator
press**. No second debounced PRESS was emitted, because debounce needs20ms. Its
candidate gap from previous raw HIGH is163ms; REJECT's g0 is an unused field, not
an observed0ms inter-click gap. Total358 is14767−14409. These are within-Hand
observer clock deductions, not host/SDK-log/STM32 clock synchronization or physical
button edge measurements beyond observations. Operator's three physical clicks
are retained as reported; supervisor cancellation interrupted the recorded sequence.

The last periodic CONTROL_INPUT says calibrated Neutral/OK/need_neutral0, but it
is not a per-loop receipt at rejection. Its button-diag age is the age of the
publisher diagnostic, **not** IMU acquisition age or Hand RF challenge age. Likewise
STM32 source_age is not the Hand's RF RX age. Last complete central pair precedes
reject. No retained record distinguishes a short IMU/mailbox/classifier event from
RF freshness/radio health loss at that exact Hand loop.

## Every eligibility predicate

The live expression remains:

```c
sensor = available && (s.ready || s.transitioning) && s.have_sample
         && (uint32_t)(now-s.acquired_ms) <= ICR_SAMPLE_MS;
valid = s.ready && sensor && s.state >= HG_NEUTRAL && s.state <= HG_RIGHT;
command = valid ? s.state-HG_NEUTRAL : 0;
link = rl_healthy() && hr_hand_fresh(&rf, now);
neutral = link && valid && !s.transitioning && !command;
```

| Predicate | Exact loss path / retained limits |
|---|---|
| `rl_healthy()` |Private radio status.ready must be true and status.fault false; integrity/owner/queue/tx faults can clear health. No rejection-time value retained. |
| `hr_hand_fresh()` |rf.have and unsigned age since last accepted challenge **<120ms**. Duplicate/reordered/retired-Bridge/invalid/stale queue frames do not refresh it. |
| `available` |`mpu6050_control_read` must return an actual mailbox snapshot. A read failure makes sensor/valid false even if old printed classifier state was Neutral. |
| `s.ready` |Required independently of transition: producer derives have_sample, initialized classifier, calibrated, no need_neutral, verified mapping and valid state range. |
| `s.have_sample` |Must be true; otherwise no sensor source proof. |
| sample age |Unsigned now−acquired_ms **≤60ms**; stale/future/regressed timestamps fail naturally under this arithmetic. |
| state range |HG_NEUTRAL…HG_RIGHT, excluding INVALID/AMBIGUOUS. |
| `!s.transitioning` |Even a calibrated transition is not eligible Neutral. In normal mailbox construction a transition also has ready=false. |
| `!command` |A valid directional state (Forward/Backward/Left/Right) cancels the click sequence; command0 alone is insufficient if valid/link is false. |

`tc_step()` emits ELIGIBILITY_LOST only when neutral is false AND a partial sequence,
held press or pending LOW exists. It resets its separate button observer/count.
It does not use minimum press duration to classify this loss. Clock reversal,
press/gap/total expiry and release bounce have their own different rejection paths.
A Bridge identity change separately reinitializes the observer; mode ACK resets
ordinary Hand credit only. Neither is evidence of the observed predicate loss.

## Ordinary Hand / mode interaction

Ordinary `icr_hand_input()` runs first with the same captured GPIO and IMU snapshot.
It mutates `hand`, not `s`, `rf` or the click observer. First HIGH revokes the active
hand intent immediately and schedules priority STOP before the observer's20ms
release qualification. A second LOW candidate has not generated a new movement
intent at9ms. `hand.active`, qualified, intent, central HAND ownership and ordinary
button state are **not direct terms in neutral**. So changing ordinary hand state
cannot by itself make this Boolean false in that loop.

HAND differs downstream: normal Hand reports can be admitted centrally; in VOICE
they are filtered while restrictive Hand STOP still passes. Release STOP can retire
central epoch/old authority and invalidate Bridge RF proof; subsequent actual
challenge reception can therefore differ between runs. This is a possible external
freshness interaction, not proof of the live culprit. Deployed Bridge continues
binding challenges in both modes and projects binding.state=IDLE/intent0; there is
no explicit mode==HAND veto on click recognition. Mode assembling/waiting/UNKNOWN
can hold ordinary movement, but control_hold is not the eligibility expression.
Before a first REQUEST there is no new mode transaction to blame for this reject.

No deterministic ordinary-deadman/HAND-mode logic defect has been established.
Suppressing ordinary Hand handling during clicks, ignoring RF/IMU loss or extending
freshness/timing would be unjustified safety changes and was not implemented.

## Actual Hand-main-loop reproductions

The tests execute actual `app_icr.c`, ordinary deadman/V2 core, RF lease, central
and mode coordinators with scripted peripherals. They include deployed mode-specific
report filtering and binding projection; they are not an RF hardware simulator.

- At first LOW100/HIGH286, release qualifies306; second LOW449. At458 the second
  candidate is9ms old, total358/count1: the same relative observed signature.
- With all predicates valid, both initial HAND→VOICE and VOICE→HAND complete, with
  actual central MODE acknowledgement, zero START and immediate release STOP.
- Holding the last accepted RF challenge at338 makes age120 at458: reproduces the
  exact reject. Making mailbox unavailable at458 gives the identical old log.
- Separate injections for radio health, ready, have_sample, stale61ms, transition,
  direction and invalid state also reproduce the same coarse reject, in both modes.
  These are explicitly forced causes, **not** a claim that the live cause is known.
- Existing normal/natural/lostACK/fault-query-recovery app flows and ordinary Hand
  normal/loss/transition retained. **54/54 final native executions PASS**, normal+
  ASan/UBSan; no C warnings. No ESP-IDF/STM32 target build or hardware operation.

Files/results are under `evidence/M10_TRIPLE_CLICK/eligibility_20261218_01/`.
The initial native compile lacked its fresh output directory; that setup failure
log is preserved. Correcting the test directory did not alter firmware behavior.

## Minimal instrumentation, no behavioral fix

Only Hand `app_icr.c` gains diagnostic capture; triple_click, ordinary deadman,
RF/protocol, Bridge, STM32 and classifier implementations/thresholds remain unchanged.
The radio predicate is sampled once as before; the Boolean gate is identical.
On ELIGIBILITY_LOST only, the existing single reject line gains:

```text
e=3fb ra=120 sa=1 st=2 db=1/1/0 a=0/0 hold=0
```

This example is a host injection, not new hardware data. `e` is a pass-bit mask,
all eligible bits=0x3ff:

| Bit | Meaning when1 |
|---:|---|
|0|Radio healthy |
|1|RF context exists |
|2|RF challenge fresh |
|3|Mailbox available |
|4|Snapshot ready |
|5|Snapshot has sample |
|6|Sample age≤60ms |
|7|State in valid range |
|8|Not transitioning |
|9|Command0/Neutral |

`ra`: Hand RF RX age; `sa`: IMU sample age at the decision; `st`: captured HG state.
`db`: click observer state / ordinary deadman before / ordinary deadman after input
(MB_NEED_RELEASE0,RELEASED1,HELD2); `a`: ordinary active before/after; `hold`: movement
hold due to mode coordinator. Values come from the rejecting loop; periodic later
state is not substituted. Producer's ready sub-reasons remain in existing classifier
logs; this mask identifies which actual main-loop Boolean failed first.

For example RF expiry gives e3fb/ra120, mailbox absence e3f7 despite the same p9,
and a transition e26f. Tests assert masks/ages/button states and no new REQUEST on
reject. No new task, queue, retry, deadline or polling log. It is emitted after
priority STOP/report; no logging is added for eligible ordinary loops. Static
host tests do not establish target UART blocking time, stack high-water or WCET.

**Stop here for review.** No build, deployment approval request or hardware test
commands are introduced in this task. The deployed diagnostic lacks these exact
predicate fields; the current source candidate is unbuilt and must not be confused
with deployed identity. Do not run another campaign or repin old scripts against
this overlay. A behavior correction should follow a demonstrated predicate/source
failure; natural timings and safety gates stay unchanged meanwhile.
