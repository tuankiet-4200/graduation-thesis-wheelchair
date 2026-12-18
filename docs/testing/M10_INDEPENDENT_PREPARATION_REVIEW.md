# M10 independent preparation — interrupted work completed

18December2026. **SOFTWARE/MOCK PASS; OPERATOR EXECUTION READY; HARDWARE PENDING.**
Local develop remains9d6f1aaa0d4e6cc38f077d24e322578b62d1fda3. No commit/push,
firmware/runtime edit, target build, reset, flash, new readback or hardware IO.
[Complete single-terminal commands/actions](M10_INDEPENDENT_VM_OFF_OPERATOR_RUNBOOK.md).

The interrupted work already contained both launchers and15 successful final mock
branches. Those records, earlier14 cases and the initial fixture trace-count
assertion failure remain unchanged. Resume reviewed the retained results, not a
restart. Only recovery-proof validation, focused tests and final session assembly
were finished. Two complete normal launchers and the stale-proof abort were rerun
against the final helper; the other failure paths reuse their existing records.

## Concrete freshness review

`ICRMotion/Src/icr_motion_hw.c` publishes diagnostic `accepted_live=r->have_rx`,
`accepted_rx_at=r->last_rx`, `accepted_beacon=r->beacon`; `received_at` is the last
observed Hand-command receipt. A have_rx bit alone says nothing about current age.
`ICRMotion/Src/icr_motion.c:b2_recover` calls `icr_recover` transactionally;
`firmware/common/icr/icr_lite.c:icr_recover` requires released/source_released,
RX≤ICR_SAMPLE_MS and beacon≤ICR_BEACON_MS. `icr.h` defines40ms/120ms;
`icr.c` also rejects encoded packet age>40ms. These source/configuration identities
were checked against the retained candidate records; no firmware change was made.

The interrupted helper used source age60ms and receipt ages120ms. Final host gate
now requires source age≤40ms, last observed Hand receipt and accepted RX age≤40ms,
accepted beacon age≤120ms, HAND/released/have_rx, VALID-only/zero command, and
matching nonzero current session. Missing, malformed or out-of-range uint32 data
is not fresh. Ages use `(tick-timestamp)&0xffffffff`, including wrap; future stamps
fail rather than masquerade as fresh. Paired ACK/host delivery freshness and actual
K0 restrictions remain separate. Button-diagnostic queue age60ms is a different
field, not the protocol command-age allowance.

This is an admission observation, not a promise of freshness at a later physical
K0 press: operator keeps released/Neutral and the genuine publisher running;
STM32 independently rechecks its unchanged limits at that press.

## Results / final preparation

-8 focused pure-host cases PASS: boundaries, stale/current context, unsigned wrap,
 missing/invalid/future data, physical held/released diagnostics and mock isolation.
-Final exact assembled normal A/B flows PASS; stale-proof flow ABORT before valid
 K0 or ARM, with raw fault/exit2 and owned-process/Home cleanup preserved.
-Prior15 branches retained: missing-USB setup policy, missing ACK, unexpected START,
 bad physical proof, stale telemetry, missing final VM receipt, STOP timeout,
 wrong fault, held K0 recovery, missing recovery, ARM failure and unexpected PC exit.
 The earlier group tested missing USB (not a new physical busy-port experiment).
-Repeated execution remains blocked before IO. Setup prerequisite failure before
 hardware action does not consume the launcher; no retry after genuine ABORT.
-Fresh real sessions contain directories/pins/scripts only: no once marker, ABORT,
 serial capture, telemetry or invented hardware result. Shared legacy helper cues
 do not require additional terminals; launcher owns A/B automatically.

All seven actual retained readback identities reverified offline, including new
Hand f463b1d8…475ee56, Bridgea66b6413…488c, STM32d839cf56…627a. Actual recorded STM32
compile commands use `-DSTM32_OBSTACLE=0`; artifact/configuration hashes retained.
Voice V3 tree894a3414220f5585ee30f1dc3450298f8e872c4b and source files unchanged.
Both scopes reuse console initialization, telemetry/authority/PWM/Monitor guards,
M10.1 first-abnormality policy where applicable and actual exit provenance. No
microphone/ASR worker or passive recorder is required for these two scopes.

## Remaining system gaps — no new campaign started

| Item | Current classification | Shortest justified next action |
|---|---|---|
| Held-source / Monitor F-01 | Existing software behavior; hardware evidence missing | Execute independent A0START and B1START procedures, then offline closeout. No Triple Click repeat or new recovery firmware |
| M10-XSTOP-ACK-01 | Actual HAND-mode UDP STOP timeout; no proven unique firmware cause | Separate idle0START direct STOP with endpoint UDP8765 payload timestamps and central correlation. Distinguish central action from missing reply. No ARM or timeout increase |
| Active HAND↔VOICE transitions, cross-source STOP both directions | Logical branches host-verified; current physical paths incomplete | After F-01 review, propose existing seven one-START system stimuli as one efficient secured unloaded-wheel campaign:2 active-mode edges,2 cross-source STOPs,3 RF/UDP/UART loss-return cases. One manual confirmation/settled gate per cause; separate powered approval. VM-OFF440ms Monitor makes manual active stimuli ambiguous; no special timeout/encoder workaround |
| RF/UDP/UART loss, restoration/no restart; feedback silence | Scoped previous hardware/host behavior retained; current end-to-end gaps and intermittent delay/loss location unresolved | Piggyback passive payload capture on those mandatory stimuli. Abort if unrelated proof expiry/Monitor/cleanup wins first; do not relabel it as the intended STOP cause. No repeat of direction acceptance or broad interference tuning |
| ELIGIBILITY_LOST | Previous exact predicate/root cause unresolved; latest diagnostic gesture succeeded | Retain limitation; use existing diagnostics only if it naturally recurs, not another Triple Click campaign |
| Independent CPU-hang protection | Actual implementation gap: STM32 IWDG/WWDG absent, not merely missing hardware evidence | Separate minimal watchdog/safe-reset review or explicit thesis fault-model exclusion; current cooperative deadlines cannot close it |
| Physical obstacle sensing | Deferred: sensors unavailable; no deployed protection (OBSTACLE0) | Resume sensor-dependent wiring/acquisition/STOP after components return |
| Power/mechanics/ground measurements/final report | Mandatory remaining physical evidence | External angle/distance/stop/latency measurements under separately approved conditions; two drive encoders are not independent ground truth |

These are proposed future scopes, not authorization or commands for another
powered campaign. Final source/pin/test and raw-preservation receipts are in
`evidence/M10_SYSTEM/independent_20261218_01/preparation_review.json`.
