**Latest follow-up:** F-01 now has an implemented, host-verified software candidate
([closeout](M10_F01_SOFTWARE_CLOSEOUT.md)); not committed/built/deployed. The
retained deployed-source reproducer below remains valid for the unchanged image.
[Triple Click](M10_TRIPLE_CLICK_MODE_SWITCH_DESIGN.md) is separately proposed only.

**17December system follow-up supersedes the former no-demonstrated-defect
assessment for recovery:** M10.3 is checkpointed and sensor hardware deferred. New
exact-deployed-source tests close transition assertions at host level and reproduce
F-01: hard-fault recovery while selected VOICE cannot obtain its HAND release proof.
Safe-off remains effective; no production correction or hardware execution occurred.
See [current system matrix](M10_SYSTEM_VERIFICATION_MATRIX.md),
[recovery proposal](M10_VOICE_FAULT_RECOVERY_PROPOSAL.md) and
[remaining operator plan](M10_SYSTEM_REMAINING_HARDWARE_RUNBOOK.md).
The original dated assessment below is retained as history.

**17December scope reaffirmation:** user retained English Voice, continuous
Forward/Backward with existing limits,90-degree odometry turns and two drive
encoders without an independent measuring wheel. Proceed under those decisions;
retain honest original-assignment differences, not a new feature-restoration task.
M10.1 tooling is now committed as58669631916e8823651fe96f563121804d02f39d.
[Prepared obstacle implementation/hardware plan](M10_OBSTACLE_INTEGRATION_PLAN.md)
is the next bounded scope; no firmware/hardware work has run.

# M10.2 — HAND/VOICE transition gaps and mandatory completion scope

17December2026 · source/evidence review only, develop62840410 starting point.
No demonstrated arbitration defect justifies a firmware/runtime redesign. Current
RF4 and Voice V3 remain frozen. Individual unloaded-wheel functions stay accepted;
system transitions/fault safety are a different scope. No powered tests repeated.

## Source contract and evidence matrix

Current paths reviewed:

- [Central ICR](../../firmware/common/icr/icr_lite.c): `revoke`, `icr_mode`,
  `icr_voice_receive`, `icr_receive`, `icr_stop_local`.
- [STM32 UART owner](../../firmware/stm32_controller/ICR/Src/icr_stm32.c):
  restrictive MODE/STOP/CLOSE handling, actual stationary evaluation, inhibition.
- [Bridge Voice](../../firmware/esp32_bridge/main/voice_b_lite.c): `vbl_mode`,
  `vbl_result`, `vbl_receive`, `vbl_take`, reset/retirement.
- [Bridge RF4 owner](../../firmware/esp32_bridge/main/app_b_lite.c): console request/
  actual MODE_RESULT, wrong-mode Hand filtering, HR_STOP, RF state invalidation.
- [PC owner](../../tools/voice/voice_control/interactive.py): `/pause`, `/resume`,
  pending cancellation, explicit confirmation, STOP/failure/terminal retirement.

| Required behavior | Current implementation and verified scope | Remaining evidence |
|---|---|---|
| Mode selection and actual central acknowledgement | Console queues only exact hand/off/voice with fresh STATUS; does not locally grant motion. Central fresh session/beacon/mode sequence gates the request. Matching ICR_RESULT returns actual selected/state/outcome/session; Bridge updates mode from central result. Actual idle VOICE ACK is retained in current RF4 Voice sessions | Complete current-RF4 transition matrix is not established by repeated initial VOICE ACK alone |
| Exclusive authority ownership | Central HAND command requires selected HAND; Voice OPEN/START/KEEP requires selected VOICE and current session/identity. Shared authorized/command/intent state is revoked on accepted mode context. Bridge also filters Hand motion outside HAND or while mode transaction pending | Simultaneous real-source contention during a physical transition remains unverified |
| HAND command while VOICE selected | RF4 Bridge filters non-STOP reports; central rejects wrong-selected Hand command independently. Mode change invalidates RF4 state and pending Hand report. Cached RF4 mode_voice/mode_voice_held tests retain no new START | Those native tests use Neutral before selection and model stationary as true; not proof of a moving chassis or arbitrary queued non-Neutral real-glove input |
| VOICE command while HAND/OFF selected | Bridge WRONG_MODE and central selected-mode gate; current cached Python/C tests refuse ARM.13December840-snapshot VM-OFF batch has actual OFF/HAND refusal and no new START during mode windows | Historical hardware used the earlier image pair; retained contract evidence is not a complete current-RF4 powered cross-source verdict |
| Mode switch while idle | Historical actual VOICE→OFF→HAND→VOICE ACK sequence; no additional START. Current Voice initial idle admission and mode ACK repeated successfully | One current scoped transition/no-replay evidence set may close the remaining identity-specific gap; do not repeat old positive direction trials |
| Mode switch while active | `icr_voice_receive` calls revoke BEFORE stationary/no-fault selection check. Motion is restricted even when moving and selection is refused; previous selected mode may remain until a NEW explicit request after settling. UART owner prioritizes restrictive requests and inhibits outputs. Cached active Voice mode-change test proves revocation/no second START | Existing host assertion does not independently log/validate every rejected MODE_RESULT/stationary boundary; full physical active transition/stop/no-restart is missing. Do not assume an active mode request immediately selected the new source |
| Old authority/session/nonce revocation | Revoke clears command/authorization/intent/release/control and increments epoch; Bridge reset invalidates token/source cache. Stale peer/session/seq/elapsed fails or retires, never renews old authority. Current host cases cover active nonce retirement, close, replay and no automatic restart | End-to-end late old-source packet/confirmation across a real mode transition remains a targeted coverage gap |
| STOP priority across modes | Valid parsed Hand STOP bypasses movement selection; Voice STOP is handled before movement mode/session admission. Restrictive central STOP/CLOSE works independent of selected movement source; Bridge and UART keep restrictive priority. Host STOP-during-ARM/START and direct Hand STOP during active Voice pass | Actual Voice STOP under HAND was **idle** in old VM-OFF batch; direct C Hand STOP injection bypasses real RF/glove. Neither is physical active cross-source STOP acceptance |
| No automatic movement after change | Revoke/reset/Hand epoch change invalidate old context. PC active client retires on terminal/uncertain feedback; `/resume` alone sends no movement; new ARM/START needs explicit confirmation. Host mode-return test verifies no automatic second START | Current full-system idle/active return with held glove and delayed PC input still needs a scoped transition proof |
| Fresh manual authorization and PC pending coordination | `/pause` cancels pending, disables capture, sends restrictive STOP; caller must require STOPPED/IDLE/stationary + actual mode ACK. `/resume` cancels again, sets a new audio boundary, and requires new speech/confirmation | An idle pending PC command has no open device client and no subscription to out-of-band console mode changes. No automatic pending cancellation can be inferred there. The existing operator `/pause` contract is necessary; an additional automatic mode-notification feature is not currently implemented or justified as a safety fix |

The last row is a coordination limit, not evidence of automatic motion: a surviving
pending command would still need manual confirmation plus a new genuine central
ARM/START under the current mode. Require the existing coordinated pause procedure
to retire pending intent before any console mode change. If the agreed system
requirement instead demands automatic pending cancellation on every out-of-band
mode round trip, that is a separately reviewed runtime feature, not part of M10.1.

## What the retained evidence actually closes

[13December VM-OFF closeout](B_LITE_M9_2_VOICE_VM_OFF_HARDWARE_CLOSEOUT.md): actual
mode requests1..4 selected VOICE4→OFF0→HAND1→VOICE4; OFF/HAND Voice refusal,
idle Voice STOP under HAND,122 idle samples20.897s after final VOICE and no replay.
Its840 snapshots/raw interrupted capture remain scoped. Firmware/source revisions
and post-stop soft incidents remain documented; no current powered transition
acceptance is retroactively added.

[16December Voice summary](M9_2_VOICE_INTEGRATION_SUMMARY.md): current RF4/indoor V3
fresh VOICE ACK, individual F/B/L/R and active spoken STOP, manual confirmation,
settled endings and limitations. These do not exercise active HAND↔VOICE switches.
[RF4 HAND closeout](B_LITE_HAND_RF4_WORKSTREAM_CLOSEOUT.md) supports observed
functions but retains failed baselines/communication limitations and incomplete
instrumented acceptance. Do not convert those failures into a clean system pass.

This task reran only eight pertinent Python/C cases and eight cached RF4 native
scenarios: wrong-mode Voice ARM, active nonce invalidation, Hand STOP retirement,
unused nonce close, priority STOP during ARM/START, mode-return/fresh speech and
new authorization before stationary. All pass. The shared14December C fixtures
have the already-recorded two adapter-source provenance differences; no fresh
RF4 adapter build occurred. Cached RF4 mode scenarios do not substitute for
measuring actual hardware transition timing. [Receipts](evidence/M10_1_HOST_TOOLS/session_20261217_01/tests.json).

## Smallest remaining arbitration work

1. Retain the existing implementation. Write/approve a compact transition
   acceptance matrix using the precise source contracts above; fill existing
   evidence first. Strengthen a future host fixture's MODE_RESULT/stationary
   assertions only when a separately approved build/verification task permits it.
2. For any future operator procedure, mandate `/pause`→actual STOPPED/off/settled→
   explicit mode request→actual matching central ACK/selected state. Return to
   VOICE only with manual `/resume`, fresh speech and separate confirmation; HAND
   needs fresh release/Neutral/press and genuine proof. Refused active selection
   is not an ACK and must not be automatically retried or treated as queued motion.
3. Hardware evidence still missing: identity-specific idle transition/no replay,
   held/late-source behavior, active switch restriction, and active cross-source
   STOP. Scope only those missing system behaviors after M10 safety readiness and
   separate operator approval. No new runbook/hardware execution is authorized
   here, and completed directional functions are not acceptance retests.

## Mandatory thesis functionality versus optional enhancement

The original assignment XLSX is not tracked in the project; the available official
requirements are the retained R-01..R-11 transcription in
[REVIEW_CHANGELOG](REVIEW_CHANGELOG.md#requirements-traceability), with explicit
[current design differences](REVIEW_CHANGELOG.md#current-design-traceability).
No claim of reopening the external original sheet or adviser scope approval.

| Requirement | Mandatory completion/disposition before a complete thesis demonstration |
|---|---|
| R-01 roles/transports | Retain STM32 final authority; finish source-arbitration and system fault evidence, not a transport rewrite |
| R-02 physical model/wireless range | Complete chassis/caster/wiring readiness and externally observed no-rider model behavior/range; desk/unloaded observations do not measure3–5m performance |
| R-03 voice/confirmation/progress/logging | Confirmation/English command functions/logs exist. Original Vietnamese/Whisper-small/Tkinter differs from frozen English/tiny.en/console. Record adviser-approved disposition and required progress/log deliverable; do not silently classify the original language/UI requirement as optional or met |
| R-04 motion/distance/turn | Original six distances differ from current continuous F/B scope. Agree/document scope; ground distance/physical90° error measurements remain required for the retained motion objectives. Do not infer angle accuracy from unloaded COMPLETED |
| R-05 speed/heading/encoder | Retain PI/encoder work; measure actual system motion/speed/heading under agreed conditions/criteria. Broad PI tuning is optional unless those measurements expose a blocking defect |
| R-06 independent measuring wheel | Superseded by current design; does not satisfy original independent-slip detection. Obtain/document disposition, not an unapproved sensor/architecture restoration |
| R-07 front/rear obstacle protection | A genuine implementation gap: real acquisition/provider and restrictive Safety/Motion-owner integration plus front/rear stale/invalid/disconnect/coverage/recovery evidence are not completed by existing pure monitor cores |
| R-08/R-09 modes, STOP, communication/fault recovery | Close missing transition/communication/watchdog/fault matrix with output-off/no-auto-resume evidence and independent physical cutoff readiness; timing/rate claims need actual denominators/reference clocks |
| R-10 evaluation | Approve criteria then collect held-out intended/out-of-grammar recognition, stop/command latency, external physical distance/angle/speed/error and controlled-fault data. Evaluation is required, general model/VAD optimization is not |
| R-11 deliverables | Versioned code/config/pins/schematics/BOM/operator procedure, complete success/failure evidence, archived raw payload with verified restore, report/demo and scoped release checkpoint |

[M8 software-first closeout](M8_SOFTWARE_FIRST_CLOSEOUT.md) explicitly has no
production provider/queue/HAL/I2C/XSHUT/VL53L0X driver/STM32-owner integration.
Current ICR/Motion source review does not show those cores wired into the deployed
RF4 control owner. Latest retained sensor inventory must be confirmed before
assuming assembly/readiness; two received modules are not hardware acceptance.
This is the largest remaining mandatory implementation dependency, not a tuning
exercise or evidence-bookkeeping issue. No fake CLEAR may admit motors.

## Shortest credible completion path

1. Review M10.1 code/tests and record scope decisions for R-03/R-04/R-06 and UI/
   progress expectations. Prepare remaining evidence matrix and sensor interface
   audit offline. No commit is made in this task.
2. Separately scope/approve missing M8 real acquisition and restrictive owner
   integration; preserve all runtime safety invariants. In parallel resolve actual
   power/source/fuse/current-limit/cutoff/logic-supply and mechanical readiness.
3. With safe fixtures and separate approval, verify only missing arbitration,
   cross-source STOP, sensor/communication/fault behavior. Reuse accepted direction
   functions and original data instead of rerunning demonstrations for clean logs.
4. After those gates, approve bounded no-rider ground trials with external motion
   references, front/rear obstacle coverage and independent cutoff. Collect the
   required recognition/reliability/accuracy measurements against agreed thresholds.
5. Consolidate the requirement matrix, residual limits, thesis report and demo;
   verify archive restoration then seek a scoped release checkpoint approval.

New VAD/Whisper/PI optimization, faster transport, extra polish, alternate VAD,
architecture redesign and repeated positive-direction videos are optional. A
GUI/progress feature is optional only if it is outside the explicitly agreed
thesis deliverable. This review authorizes none of the future implementation,
build/deployment or physical steps. VM remains disconnected.
