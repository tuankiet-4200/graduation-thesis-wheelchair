# Triple Click natural timing — software candidate

18December2026. **SOFTWARE-VERIFIED / NOT BUILT / NOT DEPLOYED / HARDWARE PENDING.**
RF5 deployment and Voice V3 remain unchanged. No commit/push or hardware execution.

## Latest independent attempt

Reviewed `hardware/m10_rf5/m10_rf5_remaining_20261218/triple/` offline. All885 files
and original ABORT are preserved.276 raw snapshot/companion pairs and829 CLI receipts
match hashes, decoded fields and ACKs. Console raw BIN reconstruction matches RX
records. Actual initial VOICE ACK and clean-window initialization succeeded;
connectivity STOP and microphone startup succeeded; `/pause` confirmed STOP.

There is no Hand/Bridge hand_mode REQUEST/RESULT and no HAND ACK. All snapshots
remain VOICE, starts/icr_starts/generation0 and outputs off. Counter deltas:
icr_stops+5; comm_soft/resyncs/hard/UART/parser/overflows0. Original ABORT at
2026-12-17T19:11:33.272003Z is `Need exactly one actual Hand CONFIRMED result`.
No Triple, held-source or F-01 acceptance is inferred.

Unlike session06, all logged Hand input after pause is calibrated Neutral/OK/
need_neutral0; no post-calibration FAST_MOTION is recorded. The operator's three
physical presses are retained as an observation.500ms CONTROL_INPUT records show
held input at Hand63673ms and later released at64673ms, but do not record every
edge. They cannot prove individual timing or continuity, or uniquely attribute
rejection to timing. No assertion that the operator did not click three times.
New edge diagnostics fill this specific evidence gap, without a new diagnostic
campaign. See `evidence/M10_TRIPLE_CLICK/timing_20261218_01/latest_trial_review.json`.

## Candidate contract and unchanged authority

| Item | Candidate |
|---|---|
| Debounce |20ms, existing momentary_button.h unchanged |
| Each press |60–400ms inclusive, measured first observed LOW to first HIGH |
| Between presses |60–600ms inclusive, first HIGH to following first LOW |
| Whole gesture |≤2000ms, first LOW to third release qualified for20ms |
| Minimum total |None; valid320ms sequence tested |
| Request |Only after third debounced release, all samples eligible |
| Eligibility |Existing fresh link/sample/calibrated Neutral/no transition/no direction |
| Cancellation |Invalid/stale/transition input, bad press/gap, bounced release, total expiry, backward clock |
| Repeat suppression |Existing released cooldown; now600ms because tied to maximum gap |

No changes to GPIO27, calibration/classifier, shared ordinary button implementation,
HAND motion/deadman core, RF5 wire schema, Bridge, STM32, mode coordinator/replay
ledger, F-01 recovery, V3, communication/Monitor/motion deadlines. Mode assembly200ms
and UI ACK500ms are unchanged. Timeout expansion concerns only local UI gesture
qualification; it supplies no motion credit. ACK still resets Hand movement credit.
First HIGH still revokes active deadman immediately, without waiting20ms or gesture
completion; publication precedes diagnostic output in that loop.

Implementation files: common/input/triple_click.[ch] (observer used by Hand) and
esp32_hand/main/app_icr.c. The shared component compiles this observer for ESP targets,
but Bridge does not call it: only Hand firmware needs rebuilding/deployment after
approval. Do not rebuild/flash Bridge or STM32 merely because the file is common.

## Concise diagnostics

One line per qualified PRESS/RELEASE or cancellation, under existing `hand_mode` tag:

```text
CLICK PRESS t=... p=20 g=250 total=... n=1 why=OK
CLICK RELEASE t=... p=300 g=0 total=... n=2 why=OK
CLICK RELEASE t=... p=300 g=0 total=1420 n=3 why=COMPLETE
REQUEST gesture=... attempt=... query=0
```

Examples are format illustrations, not actual hardware output. `p` on PRESS is
elapsed qualification time (normally20ms), on RELEASE the complete press duration;
`g` is meaningful on PRESS, `total` ends at current observation, `n` completed clicks.
Reasons include PRESS_SHORT/LONG, GAP_SHORT/LONG/EXPIRED, TOTAL_EXPIRED,
RELEASE_BOUNCE, ELIGIBILITY_LOST, CLOCK_REVERSED. Repeated idle/held/invalid samples
do not produce periodic lines. A valid triple emits six edge lines plus existing
REQUEST/RESULT. Both edge and REQUEST logging occur after priority STOP/report
publication. No task, allocation, timer, queue or delay is added.

Native tests cannot establish UART blocking time, ESP stack high-water mark or
physical button reliability. Those remain future target review/isolated verification;
do not claim native execution is firmware build or WCET evidence.

## Verification

Fresh native GCC builds use -Wall/-Wextra/-Wpedantic/-Wconversion/-Wshadow/-Werror;
normal and ASan/UBSan variants. **34/34 final executions PASS** in `host_verified_02/`:

- Observer/mode core2 executions,64 groups/664 checks each: exact press/gap bounds,
  max2000ms versus2001ms, no minimum1s, third-release debounce, singles/doubles/hold,
  bounce/invalid IMU/clock wrap/backward clock/cooldown, replay/ACK correlation and
  restricted F-01. No Bridge production modification.
- Existing ordinary Hand12 cases ×2 variants: normal/callbacks/pressure/loss/
  lostSTOP/challenge loss/duplicate/reorder/stale sample/reset/transition/long.
- Actual Hand loop4 cases ×2: normal two selections,300ms/250ms natural triple
  (1420ms), lost ACK/query-only handling and fault/query/recovery. Checks immediate
  release STOP submission before edge output and no request before third20ms release.
  No central START in these fixtures.

An intermediate run's newly added assertion wrongly equated every UI release with
one receiver-accepted STOP while UNKNOWN had already inhibited authority. Its FAIL
log and source are retained. Correct test checks first-HIGH STOP submission for an
active deadman, not a fictitious accepted STOP requirement for inhibited input.
Production safety logic was not changed for this test correction. Final source/log
hashes are retained; no broad unrelated suite or target build executed.

Next: review this source candidate; approve Hand-only build and deployment separately.
Then perform [short isolated VM-OFF Triple test](M10_TRIPLE_CLICK_ISOLATED_VM_OFF_PLAN.md).
Only after its raw evidence is reviewed proceed to held-source/F-01; no direction,
microphone/VAD or powered retest is part of this change.
