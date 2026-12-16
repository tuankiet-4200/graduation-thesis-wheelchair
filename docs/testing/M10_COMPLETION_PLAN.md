# M10 completion plan —17December2026

**Current priority:** M10.3 SOFTWARE-VERIFIED / PENDING PHYSICAL SENSOR
VERIFICATION checkpoint approved. Both modules unavailable: physical sensor work,
electrical/wiring/acquisition/obstacle STOP and build/deployment DEFERRED. Preserve
the candidate and continue independent P1 arbitration/communication/fault evidence.
No deployed obstacle protection or thesis obstacle acceptance is claimed.

**M10.3 current:** software candidate implemented and focused host-tested; no target
build/deployment/hardware execution or commit. Revised directional policy and explicit
DEMO_DEGRADED are approved for the supervised riderless model. See the
[software closeout](M10_3_OBSTACLE_SOFTWARE_CLOSEOUT.md) and
[current integration/inspection plan](M10_OBSTACLE_INTEGRATION_PLAN.md).
Prior conservative/pivot-inhibit preparation below is superseded.

**Latest:** M10.1 software closeout committed locally as
`58669631916e8823651fe96f563121804d02f39d`;30 focused tests reverified, no push.
[Prepared obstacle integration/hardware plan](M10_OBSTACLE_INTEGRATION_PLAN.md)
is the next bounded implementation scope for review, not a completed sensor
integration or hardware approval. Old candidate notes below retain their history.


**M10.1 review candidate now implemented, uncommitted:**30 targeted tool tests
pass;8 existing arbitration host tests and8 cached RF4 scenarios pass. Frozen
Voice V3/RF4 and all historical scripts/outcomes remain unchanged. New future
campaigns must import/hash-pin the corrected helpers and mock their assembled
caller; no new hardware session is prepared.
[Tool correction](M10_1_HOST_TOOLING_CORRECTION.md),
[arbitration and official-scope review](M10_2_ARBITRATION_AND_SCOPE_REVIEW.md).


M9.2 has accepted **secured unloaded-wheel** Forward, Backward, Left, Right and
active spoken STOP functions. Keep the exact RF4 firmware and Voice indoor V3.
Raw ABORT/FAIL, incomplete campaign endings, recognition/startup and communication
limitations remain. No direction trial is repeated merely for a clean campaign.

M10.3 software implementation and focused host compilation/tests are approved
and completed as a review candidate. This roadmap is **not approval for a target
firmware build, deployment, reset, sensor/motor powering or ground tests**. VM stays
physically disconnected. Every later physical step needs its own reviewed procedure and
operator approval. No rider is part of this model's validation.

## Mandatory completion work, in order

| Priority | Work and current gap | Concrete completion evidence / gate |
|---|---|---|
| P0 — trustworthy tooling | M10.1 committed locally58669631; corrected reusable host tools handle V3 timeout events promptly and retain cleanup/deadline provenance; consumed campaign defects/outcomes remain historical. | Adopt/hash-pin the committed helpers in any NEW preparation and mock the complete caller; retained session scripts are not patched or retried.30 focused tests replay the demonstrated defects and verify strict first-abnormality latch and no post-error confirmation/re-arm. Track monotonic launch/deadline, stop request, signal attempt/result and actual process status; classify requested early cleanup separately without accepting every124. Characterize real expiry, failed signaling and truncated/nonzero-drop captures. Keep consumed scripts/raw verdicts immutable and all existing bounds/fail-closed behavior. |
| P1 — HAND/VOICE arbitration and transitions | Individual source functionality exists; the full source-transition/STOP/recovery matrix is not closed. | Map existing host/VM-OFF evidence first. Close only missing cases: HAND→VOICE and VOICE→HAND through output-off/stationary admission; actual mode ACK/current source proof; former-source pending/token/epoch invalidation; held Hand direction and pending Voice confirmation cannot start after switch; off-source movement refused; restrictive STOP preserved; fresh manual action required to resume. Host first, then separately approved operator procedure for genuine missing system evidence. |
| P1 — system communication/faults | Prior148ms PC feedback-silence boundary unresolved; RF4 HAND soft incidents/reliability limitations remain. Latest turn soft+2 were post-completion expiry, not active loss. | Bounded validation matrix for PC/Bridge/RF/UART feedback loss, stale/duplicate/replayed input, queue/integrity errors, process failure and recovery. Reuse existing tests/failed raw captures; add instrumentation only where needed to locate a specific missing boundary. Record reason, outputs, authorization/generation, independent STOP time and no automatic restart. Approve denominators/observation duration before collecting latency/loss statistics; correlate host pcap and MCU clocks without assuming synchronization. No timeout increases or generic retry campaign. Reset/brownout/watchdog tests remain planned until separately approved with a safe fixture. |
| P2 — obstacle integration and official scope — PHYSICAL WORK DEFERRED | Both physical VL53L0X modules currently unavailable. M10.3 scheduled physical-driver and actual ICR/B2 adapter candidate implemented; focused native normal/sanitized tests PASS. Not target-built/deployed/physical. Explicit DEMO_DEGRADED leaves unavailable restrictions unenforced with warnings; healthy Front blocks Forward only, Rear blocks Backward only; pivots allowed without full swept-area protection claim. | Resolve actual module/pin/rail/pull-up/XSHUT/mounting checklist; select reviewed live configuration. Separately approve one STM32 VM-OFF target build/deployment and bounded sensor/central integration session. Verify actual near/invalid/stale/disconnect/healthy-peer/recovery behavior, warnings, source admission, immediate restrictive STOP and no old-intent restart. Then only missing obstacle-stop/ground-envelope evidence under separate approval. Retain R-01..R-11 differences; no synthetic CLEAR, autonomous avoidance, timeout relaxation or repeated direction campaign. |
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
  User reaffirmed the current project scope on17December: retain English,
  continuous Forward/Backward under existing limits and90-degree odometry turns.
  Document the original-assignment differences and any formal adviser disposition;
  do not label the old requirements met or add removed language/mission features.
  Confirm the required progress display/logging and held-out/out-of-grammar
  evaluation deliverables for that agreed scope.
- R-05/R-06: wheel encoder/PI/odometry evidence is scoped; independent measuring
  wheel/AS5600 and independent slip-discrepancy detection were superseded by the
  current design. Do not reintroduce them or claim equivalent independent sensing
  without an explicit scope decision. User reaffirmed two drive-wheel encoders
  without an independent measuring wheel; keep that decision. Ground measurement
  uses an outside reference.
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


## M10.3 next completion gates

The former preparation is now an uncommitted host-tested software candidate.
Proceed in one sequence: actual module/board inspection → reviewed physical config
and source → separately approved target build/deployment → one bounded VM-OFF
sensor/central session → evidence review → separately approved missing obstacle
stopping/ground measurements. Default strict mode remains fail-closed; explicitly
selected DEMO_DEGRADED has the approved per-sensor warning/restriction behavior.
No acquisition or mock test establishes electrical compatibility, physical stopping
or pivot-side protection. New driver native tests do not close P1 system arbitration,
communication/fault reliability, P3 power/mechanics/ground or P4 final evidence.
Retain English, continuous bounded F/B,90° odometry and two drive-wheel encoders.
