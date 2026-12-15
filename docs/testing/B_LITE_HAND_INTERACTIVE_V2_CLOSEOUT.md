**Hardware addendum14December:** rehearsal failed with zero authorization/START.
STM32 readback PASS, Hand write PASS/partial readback only; current Hand identity
UNVERIFIED after operator withdrew second-PASS statement. No speculative fix.
[Evidence/coverage review](B_LITE_HAND_INTERACTIVE_V2_HARDWARE_REVIEW.md),
[full-live identity/cold boot/V1 fallback](B_LITE_HAND_INTERACTIVE_V2_HARDWARE_RECOVERY_RUNBOOK.md).
Original software/build closeout below remains historical, not hardware acceptance.

# HAND Interactive V2 — software closeout14December2026

**Implemented / focused host tests PASS / one Hand build + one STM32 powered
build PASS. NOT FLASHED / hardware NOT VERIFIED.** No board/microphone access,
reset, flash, commit or push by Codex. Separate deployment approval required.

[Final manifest](evidence/B_LITE/HAND_INTERACTIVE_V2/software_20261214_01/final_manifest.json),
[tests](evidence/B_LITE/HAND_INTERACTIVE_V2/software_20261214_01/tests.json),
[paired deployment/rehearsal/rollback runbook](B_LITE_HAND_INTERACTIVE_V2_RUNBOOK.md),
[wire/state contract](../protocols/B_LITE_HAND_INTERACTIVE_V2.md).

## State changes and operator action

Initial valid released Neutral + debounced new press establishes a continuous
HAND control hold. It is separate from any directional intent or output permit.
Control hold can persist through ordinary valid Neutral. Neutral retires the old
intent, synchronously restricts central output when received and prepares a new
single-use intent. No global STOP/session rotation for this ordinary transition.
Fresh classifier ambiguity restricts output too, without pretending it is valid
Neutral. A true invalid sensor sample still globally revokes.

| Input/event | Control hold | Individual intent/output |
|---|---|---|
| Released Neutral, fresh press in Neutral | Qualified | Prepared; no motion |
| Fresh valid direction | Retained | Current direction selected; output waits for actual stationary200ms and all gates |
| Classifier transition/dwell/diagonal | Retained if fresh | Output off; consumed gesture cannot resume automatically |
| Fresh valid Neutral after direction | Retained | Previous retired; newer intent prepared |
| Direction selected while settling | Retained | Only current fresh state; no queue; execute after actual stationary gate |
| Neutral/release while waiting | Retained for Neutral; revoked for release | Pending direction canceled, output off |
| Direct different direction without valid Neutral | Revoked | No bypass/replay |
| Genuine90deg turn crossing/completion | Retained | Consumed intent; held gesture cannot repeat turn; new Neutral/direction required |
| Duration30s / source loss / STOP / mode / reset / fault | Revoked | Session retired; release + valid Neutral + fresh press required |

No new command queue, delayed START, automatic session renewal or motion replay.
Central requires actual fresh Neutral for a newer intent; lost/reordered Neutral
can safely reject the next direction. A new-sequence packet with an old intent
restricts, rather than renewing a cached direction. Expiry wins over a Neutral/
new-intent packet serviced at an already-expired active cap. Existing fault
priority at normal expiry is retained. After normal loss/fault/mode/expiry the
operator must reauthorize as V1; continuously held input never restores control.

## Exact timing and observed~2s delay

- Genuine Hand samples20ms; mounted mapping12deg enter/10deg Neutral, low-pass
  tau80ms and120ms acquisition-based recognition dwell unchanged. This dwell
  applies to recognizing Neutral and each direction, not a new500ms holding rule.
- Stable released button20ms qualifies release, fresh press20ms; first raw HIGH
  removes Hand control immediately. Real serial/radio/service/physical coast
  latency is not measured by software tests.
- Initial press-in-Neutral, valid Neutral-after-motion and onset of ambiguity are
  sent urgently; ordinary latest-state reports20ms. Hand sample freshness40ms, Bridge residence20ms and central
  beacon admission120ms/expiry160ms/RX200ms constraints unchanged. No fresh proof is synthesized from local receipt time.
- Stationary200ms starts from actual validated zero-speed/unchanged-count feedback.
  Estimator100ms window/coasting and service can add time. A new direction can be
  selected during this wait; it must still be fresh/valid when the gate passes.
  There is no500ms Neutral timer or need to wait in Neutral for motor settling.
- Motor startup440ms/settle1000ms, PI/PWM20percent, HAND30 per actual motion
  generation, VOICE4 and90deg turn targets are unchanged. Each deliberate new
  Neutral/direction may get a new HAND budget; KEEP cannot extend a running one.

**Found software race:** the qualified initial press-in-Neutral report could miss
its20ms publication slot before the classifier transitioned toward a direction.
V2 publishes that genuine Neutral report urgently. Removing only this change
reproduces failure in the actual core/20-slot-phase test; corrected core passes.
This removes a supported timing defect without reducing any deadline.

**The physical~2s cause remains OPEN.** No2s dead-man/Neutral authorization timer
exists in the active path. Boot wake100ms, calibration settle200ms/window1000ms,
filter/Neutral recognition, handshake/recovery and measured stationary are actual
dependencies, not a proved explanation. V1 evidence has41 soft incidents but no
synchronized raw Hand button/gesture/calibration timestamps. Do not claim that
this fix removes a measured2s delay. No calibration/filter/safety timer was tuned.

## Changed files and preserved modules

Production changes: `firmware/common/icr/icr.h`, `icr_lite.c` (separate control/
intent and urgent restrictive publication), `firmware/stm32_controller/ICRMotion/
Src/icr_motion.c` (qualified Hand completion and expiry boundary), shared ESP ICR
`CMakeLists.txt` (explicit opt-in build definition). Builder adds
`--hand-interactive-v2`; isolated STM32 also selects `--hand-demo-ms 30000`.
Default `ICR_HAND_INTERACTIVE_V2=0` preserves V1 source behavior/configuration.
No raw codec/schema/version/UDPv2/Voice app, PI/odometry/Monitor/encoder/GPIO/clock
change. Snapshot v3/88 words retained with actual linked addresses in manifest.
Tests add actual core, classifier, portable cap/fault and coupled Hand→Bridge→
STM32 UART/output fixtures, plus Makefile targets and focused regression receipts.

**Boards requiring update: Hand + STM32, as a pair with VM physically off.**
Bridge retains exact806384-byte c8ba16ba…47872ba image; no Bridge build/flash.
PC Voice and persistent whisper/tiny.en installation remain unchanged.

## Validation and artifacts

- V2 actual wire/core10 cases/2723 checks each normal+ASan/UBSan, including20
  publisher phases, stale/duplicate/reordered intent, loss/STOP/mode/exhaustion.
- 16 coupled actual Hand/Bridge/STM32 UART/output cases × profiles0/1 × normal/san
  =64 executions: rapid Neutral, early direction selection/cancellation, direct
  rejection, loss/held reconnect, reset/mode/STOP,30s expiry and Neutral-at-cap,
  actual90deg/no repeat, startup/encoder/settle/hard fault while waiting.
- Actual classifier+hc_capture296 checks each normal/san, four held successive
  directions. Modeled filtered Neutral recognition170–171ms; no physical bound.
- Portable real Motion/Monitor/PI cap/fault6 cases/54166 checks each normal/san:
  concurrent Monitor/feedback fault wins, actual expiry/settle/loss retained.
- Final actual PC/Bridge/STM32 Voice33 tests +6 interactive PC cases PASS. Retained
  native UART/loss/replay/wrap32 normal/san executions and startup assist13 cases/
  3031 checks each PASS; actual entry-point Hand/Bridge safety cases PASS.
- Default V1 core13/5328, Hand688, backend13/2764 checks each normal/san PASS.
  No broad PI tuning/audit/full hardware regression. Early fixture compile/timing/
  stale-export mistakes and corrected half-range encoder fault injection retained;
  no actual safety gate was weakened to satisfy a fixture.

One final build per affected board; no repeated target build. Expected BINs:

| Board | Bytes | SHA256 |
|---|---:|---|
| STM32 powered V2 | 36588 | `858589ebef985d290510c9c7be19abeb829fe9381bac1c466689f1bde7ffdb0d` |
| Hand V2 | 771232 | `83bc0586e6bab4e8704c50142abbe3184322c05b9b551c5d9d111d0c4bfe1425` |
| Bridge retained |806384| `c8ba16ba2745a44c7de726d1eb5151787fd882c229d00c41712599c8447872ba` |

Build receipts include full ELF/map/bootloader/partition/config hashes. V2 flag
is confirmed in both actual compile invocations, root .cproject unchanged, existing
Hand SDK/mount/filter values retained. This is software/build validation, not
hardware or physical-safety acceptance.

## V1 rollback and open limits

Verified bench-demo rollback is **V1 tag `demo-hand-interactive-v1`, commit
31c3c96371dd50e0e099d04f2bbbbb7df6796c57**: STM3236308-byte20640400…9640607 plus
Hand770784-byte de743027…e62761, existing Bridge unchanged. Its exact final
manifest remains immutable. Prior raw evidence/local archive remain intact.
Do not confuse it with the older unflashed35820-byte startup-assist candidate.
The runbook restores missing artifacts in a separate V1 checkout using the
existing hash-indexed local archive, without discarding V2 source or rebuilding.

V2 natural transitions/first press latency, physical STOP/coast, Hand30 expiry,
90deg accuracy and new Voice startup-assist/microphone efficacy remain hardware-
unverified. Existing V1 scoped evidence/limitations are retained; source availability,
Motor A startup, active loss/reset, ground/standalone/full B2/full safety remain
OPEN/deferred within their existing scopes. No new hardware test occurred here.
