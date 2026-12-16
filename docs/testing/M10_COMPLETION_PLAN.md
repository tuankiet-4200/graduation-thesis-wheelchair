# M10 completion plan —17December2026

M9.2 has accepted **secured unloaded-wheel** Forward, Backward, Left, Right and
active spoken STOP functions. Keep the exact RF4 firmware and Voice indoor V3.
Raw ABORT/FAIL, incomplete campaign endings, recognition/startup and communication
limitations remain. No direction trial is repeated merely for a clean campaign.

This is a prioritized plan, **not approval to change firmware/runtime, build,
flash, reset, power sensors/motors or conduct ground tests**. VM stays physically
disconnected. Every later physical step needs its own reviewed procedure and
operator approval. No rider is part of this model's validation.

## Mandatory completion work, in order

| Priority | Work and current gap | Concrete completion evidence / gate |
|---|---|---|
| P0 — trustworthy tooling | Persistent-turn supervisor misses V3 ASR_TIMEOUT/ASR_RECOVERED names, then rejects recovered history at shutdown. Recorder124 does not distinguish requested cleanup from timeout. | Separately reviewed small **host-tool** correction; event replay proves strict first-abnormality abort and no post-error confirmation/re-arm. Track monotonic launch/deadline, stop request, signal attempt/result and actual process status; classify requested early cleanup separately without accepting every124. Characterize real expiry, failed signaling and truncated/nonzero-drop captures. Keep consumed scripts/raw verdicts immutable and all existing bounds/fail-closed behavior. |
| P1 — HAND/VOICE arbitration and transitions | Individual source functionality exists; the full source-transition/STOP/recovery matrix is not closed. | Map existing host/VM-OFF evidence first. Close only missing cases: HAND→VOICE and VOICE→HAND through output-off/stationary admission; actual mode ACK/current source proof; former-source pending/token/epoch invalidation; held Hand direction and pending Voice confirmation cannot start after switch; off-source movement refused; restrictive STOP preserved; fresh manual action required to resume. Host first, then separately approved operator procedure for genuine missing system evidence. |
| P1 — system communication/faults | Prior148ms PC feedback-silence boundary unresolved; RF4 HAND soft incidents/reliability limitations remain. Latest turn soft+2 were post-completion expiry, not active loss. | Bounded validation matrix for PC/Bridge/RF/UART feedback loss, stale/duplicate/replayed input, queue/integrity errors, process failure and recovery. Reuse existing tests/failed raw captures; add instrumentation only where needed to locate a specific missing boundary. Record reason, outputs, authorization/generation, independent STOP time and no automatic restart. Approve denominators/observation duration before collecting latency/loss statistics; correlate host pcap and MCU clocks without assuming synchronization. No timeout increases or generic retry campaign. Reset/brownout/watchdog tests remain planned until separately approved with a safe fixture. |
| P2 — obstacle integration and official scope | Sensor Measurement/Obstacle Monitor are **software-first cores**; no retained production acquisition/owner integration acceptance. Front/rear protection cannot be inferred from Motion Monitor or current motor tests. Original thesis language/distance/measurement requirements differ from current design. | Audit latest actual sensor assembly first; last retained M8 record says two GY-530 VL53L0X modules received but no powered/I2C verification. Complete M8.1 interface/pin/rail/pull-up/XSHUT audit, M8.2 real timestamped acquisition, M8.3 front/rear near/stale/invalid/disconnect/continuity behavior and coverage, then separately reviewed M8.4 restrictive Safety/Motion-owner integration. Do not fake CLEAR to permit motors. Qualification uses real stopping/coverage data; unavailable pivot coverage must inhibit rather than imply safety. Maintain R-01..R-11 traceability and obtain explicit disposition of scope differences before claiming thesis completion. |
| P3 — power/mechanics, then controlled ground verification | Motor rotation on raised wheels does not establish source protection, reliable braking/stop distance, loaded chassis behavior or physical90° accuracy. | Confirm actual fuse/type/DC rating/wiring/source/current-limit/rail-sag/thermal/cutoff arrangement, logic-power/USB dependencies, wheel fastening/caster/frame geometry/cable strain relief and secured fixture. Existing nominal3A fuse report is not measured current limiting or certification. After source/fault/obstacle gates are reviewed, approve one bounded low-energy ground procedure: no rider, clear exclusion area, independent physical cutoff, external distance/angle/time references. Measure directional/stop/turn behavior on the floor; retain signed encoder data but never use it as ground truth. Approve accuracy/timing thresholds before acceptance. |
| P4 — final evidence and release | Functional observations are not a release safety/reliability verdict. | Requirement-by-requirement matrix with PASS/FAIL/BLOCKED/DEFERRED and measured conditions; held-out intended/unrecognized speech data and confirmation/STOP outcomes; mode/fault/obstacle/power/ground evidence; exact source/artifact/model/config pins; schematics/BOM/operator instructions; explicit limitations; archive hash/member inventory and fresh restore. Review thesis report/demo against the same matrix, then separately authorize a local release checkpoint/tag. No push/release declaration is implied by this merge. |

P0 and the evidence/requirements audit can be done offline. P1 host checks can
reuse frozen engines; any newly required compilation or production correction
must be separately scoped. Physical P1/P2/P3 execution is gated; do not proceed
from a checklist entry alone. If a genuine defect is found, stop, retain evidence
and review the smallest correction rather than weakening a guard.

## Thesis scope decisions that must stay explicit

The repository retains the original requirements mapping in
[REVIEW_CHANGELOG R-01..R-11](REVIEW_CHANGELOG.md#requirements-traceability)
and [current design comparison](REVIEW_CHANGELOG.md#current-design-traceability).
This plan uses that retained mapping; it does not claim to have reopened the
external original assignment sheet.

- R-02: model/no rider and specified wireless range require measured system
  evidence, not a desk-distance or functional motor observation.
- R-03/R-04: original Vietnamese/small-model/UI and six distance commands differ
  from current English/tiny.en/continuous Forward-Backward/default90° design.
  Obtain/document the supervisor's agreed scope; do not label the original
  requirements met or silently add a language/model/mission rewrite to M10.
  Confirm the required progress display/logging and held-out/out-of-grammar
  evaluation deliverables for that agreed scope.
- R-05/R-06: wheel encoder/PI/odometry evidence is scoped; independent measuring
  wheel/AS5600 and independent slip-discrepancy detection were superseded by the
  current design. Do not reintroduce them or claim equivalent independent sensing
  without an explicit scope decision. Ground measurement uses an outside reference.
- R-07..R-10: front/rear obstacles, source arbitration, STOP/fault recovery,
  externally measured latency/accuracy and controlled validation remain mandatory
  where retained in the agreed thesis scope. No quantitative reliability or
  stopping guarantee follows from a single successful trial.
- R-11: preserve all failed and successful evidence and deliver reproducible
  source/configuration/operator documentation. A Git clone needs the matching
  local payload archives; it is not an independent backup by itself.

## Optional optimization — outside the mandatory path

VAD/model/gain tuning, broad ASR benchmarks, new recognition engine, more responsive
UI, PI/speed matching, faster transport, architecture redesign, repeated positive
direction demos and cosmetic evidence cleanup are optional. None is justified
solely to improve historical campaign verdicts. Optimize only after a documented
requirement or measured defect makes it necessary and a separate scope is approved.
Required recognition evaluation is measurement, not permission to tune on the
held-out set. Keep raw failures and the frozen V1/V2/V3/RF4 checkpoints.

References: [accepted Voice scope](M9_2_VOICE_INTEGRATION_SUMMARY.md),
[HAND RF4 limitations](B_LITE_HAND_RF4_WORKSTREAM_CLOSEOUT.md),
[M8 software-first closeout](M8_SOFTWARE_FIRST_CLOSEOUT.md),
[current power record](../hardware/POWER_PROTECTION_STATUS.md),
[M10 roadmap](../architecture/IMPLEMENTATION_ROADMAP.md#m10--system-validation),
[current validation plan](INTEGRATION_TEST_PLAN.md#current-validation-plan).
