# B-Lite READY admission — focused offline review,12/12/2026

Communication recovered; READY admission remains BLOCKED. No firmware changes,
target rebuild/flash/reset/cold boot or board access. Current comm_recovery manifest
and every historical capture/readback remain unchanged. No UART/ORE/bootstrap
investigation reopened; no commit/push.

## Verified observations

All128 frozen88-word snapshots and CLI/file hashes in
`hardware/comm_recovery_retest/hand-functional_rzwyhl31/capture_krw86jiu/` verified
against the33984-byte VM-OFF readback/current manifest.16727ms,seq992→1820,
RX+48706; UART235 constant,parser/overflow0. Same session throughout,STOP count53
constant. IDLE0/fault0,comm_hold/saved_rx0,comm_soft2/resyncs2 unchanged; no intent,
authorization/START/generation. Sampled outputs remain inhibited. These observations
prove admitted current-session/freshness/sequence source progress, not gesture VALID,
successful calibration or actual button release.

## Exact IDLE→READY path

State enum:0IDLE,1READY,2RUNNING,3FAULT. K0 is hard-fault recovery, not an IDLE→READY
operation. With fault0, `b2_recover`/`icr_recover` returns false without changing the
state. Recoveries0 is expected even if K0 was physically pressed.

In `firmware/common/icr/icr_lite.c:79`, a COMMAND must first pass schema/CRC, selected
HAND source, nonzero IDs/current session, established peer identity, increasing
sequence and beacon≤120ms; sample age is bounded by schema≤40ms. Then READY requires:

```c
(p->flags & ICR_VALID) && !(p->flags & ICR_ENABLE)
&& !(p->flags & ICR_PRESS) && p->command == 0
&& !r->authorized && !r->intent && !r->fault
```

`source_released` and `released` become true and state becomes READY immediately;
no extra K0, distributed ACK, held recovery flag or stationary dwell is checked for
this transition. Actual motion still has its separate Hand/STM32/B2 safety gates.
An INVALID report clears release qualification and leaves IDLE while proving link
liveness. A held/not-debounced report cannot establish release.

Sequence/session prove source admission is progressing; comm_hold0 and saved_rx0
exclude a retained communication hold. No observed fault/reboot/STOP/session churn
explains the sustained IDLE. The remaining blocked predicate is **fresh VALID plus
flag4-clear release proof**, not a pending K0. Because packet flags are absent from
snapshotv3, this does not prove which individual bit is false, or exclude very brief
READY/INVALID alternation between sampled instants.

## Hand and Bridge semantics

Hand VALID requires an available, ready, calibrated/mapping-verified classifier
snapshot in NEUTRAL..RIGHT and sensor acquisition age≤40ms. AMBIGUOUS/INVALID,
uncalibrated, need_neutral or stale sensor samples publish without VALID. Existing
classifier config has relative Neutral **±6° on both axes**,dwell120ms; calibration
settle200ms/window1000ms/deadline3000ms. Waiting8s is not proof of calibration PASS.
The attempt starts once; terminal calibration failure has no automatic retry just
because the glove later becomes still. No restart/recalibration is authorized here.

Flag4 means raw GPIO27 LOW **or** button state not MB_RELEASED. Release needs stable
HIGH20ms. `hand_revoke` resets debounce on invalid input/context loss; persistent
INVALID can therefore keep flag4 asserted even with a physically released button.
This is qualification tied to valid input, not evidence that GPIO/operator is wrong.
Fresh valid input permits normal release debounce; no permanently latched release
flag is evident from source. Only valid actual Neutral qualifies Hand's new press.

Bridge copies flags/command/intent unchanged, stamps its boot ID and enforces queue
age; it does not fabricate validity or release. Central command0/intent0 do not
prove actual classifier Neutral: inactive Hand publishes command0 even for other
valid poses. Thus wire READY alone is not proof of Hand Neutral/new-press qualification;
the Hand still enforces that before intent/START. This is not an identified cause
of the observed IDLE and does not justify an unrelated protocol change.

The capture contains no Hand log, raw/debounced GPIO, calibration status, classifier
state or last packet flags. Continuous INVALID and valid-but-not-released reports
can both fit the observed snapshots. Distinguishing them requires the existing Hand
diagnostic fields, not new firmware: `state/reason/cal/need_neutral/pitch_rel/roll_rel`
and `btn[ok/raw/db/why/q/intent/age]`. No console should be opened/reset here to get
them; a saved or already-running log is the missing evidence.

## Premature buttons and smallest justified correction

Late Dead-man input can prevent the final release/no-intent gate, but cannot explain
IDLE present from the first snapshot. No successful qualified press is recorded;
intent stays0. K0 with fault0 is a no-op. Do not blame the entire episode on late input.

No firmware defect or operator-only cure is established. Do not repeat a blind
hand-functional/cold-boot/K0 attempt or change thresholds/debounce/VALID checks.
The smallest confirmed correction is **helper guidance only**: baseline previously
printed “READY” for fault0 even in IDLE; conditional K0 wording was also ambiguous.
`readiness_cue` now separates:

| Cue | Required action |
|---|---|
| WAIT/not READY, fault0 | K0 NOT REQUIRED. Keep Dead-man released at calibrated Neutral; do not press |
| READY, no authority/intent | No K0. Continue released/Neutral until a separate press cue |
| HARD FAULT | Only the existing bounded K0 recovery instruction; then WAIT |
| PRESS DEAD-MAN NOW | Emitted only after the existing READY/no-intent/no-authority gate passes |

Gate failure explicitly says STOP/no Dead-man/extra K0. Firmware, timing, acceptance
and fault gates are unchanged.35 focused Python helper tests PASS; no target build.
Pre-task helper/test source is preserved with hashes matching its prior32-test record.
No new operator hardware sequence is prescribed because calibration versus button
qualification is still unobserved. The next decision needs only the Hand diagnostic
fields above, not another communication diagnostic campaign. Full B2/powered safety
and MOTOR-STARTUP-01 remain OPEN.
