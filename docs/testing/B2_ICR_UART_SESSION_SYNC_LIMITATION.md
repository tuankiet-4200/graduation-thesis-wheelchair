# B2-UART-SYNC-01 — Post-flash UART/session synchronization limitation

**12/12/2026 update:** the v3 persistent RX stall is strongly corroborated as an
ORE1/RXNE0 abort/re-arm loop by the single `uart_registers_iS2SXr` bundle. A narrow
SR→DR repair correction is now host-tested/target-built, not hardware-verified;
see [closeout](B2_ICR_ORE_RECOVERY_SOFTWARE_CLOSEOUT.md). Original ORE trigger and
broader historical post-flash synchronization cause remain unresolved. Do not
generalize this correction to all earlier UART/session events. Use the current
[STM32-only retest](B2_ICR_ORE_RECOVERY_RETEST_RUNBOOK.md), not repeated Bridge resets.

12/12/2026 — **OPEN; root cause unresolved.** Separate availability issue from the
Motion age-metadata correction. Offline observation only; no code change here.

Recorded sequence with the corrected VM-OFF image/schema2:

- Initial15s/48-snapshot baseline: initialized1/profile1, IDLE, RX0 throughout,
  starts0, UART0, inhibit/STBY/CCRs safe. It is not a healthy communication baseline.
- Operator reports resetting Bridge. Next15s/48 snapshots: RX38073→80948 (+42875),
  UART45 constant during this window, parser/overflow0; ICR TRANSPORT2 remains
  latched, B2 faults0. Exact onset/cause of the45 UART errors is not captured here.
- K0 capture: first READY at tick315322, recoveries0→1, session low1720069866→
  1720069867 (same high2864272144), starts/generation0.38 recovered samples support
  the offline14-check baseline; RX progresses and UART/parser/overflow deltas0.
- Subsequent FORWARD capture: RX+86632, UART45→45, parser/overflow0; new Motion
  START/refresh worked and expected zero-feedback monitor tripped at440ms.

Bridge reset followed by valid Neutral/K0 restored this observed run. This does
not identify a unique UART, RF, reset timing or session defect, and does not show
an active-Bridge-reset safety case: this reset was before Motion START.
No claim of a general startup/synchronization fix or100% availability.

Future handling: retain pre/post-reset raw evidence and counter deltas, separate
transport recovery from Motion fault clearing, use K0 only under the current ICR
recovery contract. Do not repeatedly reset to make a case PASS or reinterpret
no-RX after reset as successful reconnect/no-auto-resume. If stable operation cannot
be restored under the planned case, stop and return evidence for a separate decision.
No new firmware candidate, timeout change or RF debugging campaign in this closeout.

[Verified retest closeout](B2_ICR_MOTION_FAULT_HARDWARE_RETEST_CLOSEOUT.md),
[remaining VM-OFF runbook](B2_ICR_VM_OFF_CONTINUATION_RUNBOOK.md).

## Subsequent communication events —12/12/2026

[Targeted investigation](B2_ICR_COMMUNICATION_BLOCKER_INVESTIGATION.md) validates
six later captures: Source Timeout already latched before A1, idle RX/sequence
progress and one K0 restores operation without board reset; later A3 adds one
parser rejection/Transport Fault with UART45 unchanged/overflow0 in a199ms bracket.
These are distinct observed symptoms from the original post-flash RX0 condition.
No shared cause or fix is proven. The prior workaround is not proposed as a
routine response to these later faults. Preserve both evidence sets; B2-UART-SYNC-01
stays OPEN. Next prepare a bounded host-only diagnostic capture, not another
unobserved reset/reflash or repeated direction attempt.
