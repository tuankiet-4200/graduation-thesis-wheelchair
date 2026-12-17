Current checkpoint update17December: dedicated local commit
**eee3941dc2a6054b10a1feced100c3376dcbcc0c** retains exactly this F-01 patch/tests/
documents. SOFTWARE-VERIFIED / PENDING HARDWARE; UNBUILT/UNDEPLOYED. Subsequent
[Triple Click implementation](M10_TRIPLE_CLICK_SOFTWARE_CLOSEOUT.md) is separate
and remains uncommitted. Older next-step/design-only statements below describe
this closeout at the F-01 checkpoint; combined future configuration is in the
[VM-OFF plan](M10_TRIPLE_CLICK_VM_OFF_PLAN.md). No historical outcomes rewritten.

# F-01 recovery correction — software-verified candidate

17December2026 · **SOFTWARE-VERIFIED / PENDING HARDWARE VERIFICATION.**
Dedicated local checkpoint approved; target build/deployment remain unapproved.
HEAD remains M10.3 checkpoint bdb5903bc855f8f55eade0d1c29a154e88c2d406. No hardware,
firmware build, flash/reset/readback or push. VM stays physically disconnected.
M10.3 sensor implementation is unchanged; physical tasks remain deferred.

## Supported cause and correction

The retained [deployed-source reproducer](M10_VOICE_FAULT_RECOVERY_PROPOSAL.md)
shows that selected VOICE hard UART/Monitor fault safely inhibits but cannot reach
HAND release proof required by K0. Normal MODE blocks on fault; ordinary movement
stationary admission also excludes faulted B2/Motion. Safe-off was never the issue.

The candidate adds **recovery-only HAND selection**:

1. Actual UART owner calls the new route only for MODE HAND with an existing fault.
   Ordinary mode/Voice ARM stationary admission is unchanged.
2. Read physical STBY/CCR and driver flags, require both PI/duties off and no active
   movement/authority, current zero-speed/fresh paired feedback and the existing
   qualified stationary duration. Driver/config/sequence failures remain excluded.
3. Motion's existing feedback/stationary/fault-reset qualification runs on a COPY,
   never the live Motion/Monitor/first-cause record. Current speed is checked even
   for a duplicate acquisition; no fresh timestamp or sample is fabricated.
4. The shared core validates the original schema/session/beacon/Bridge/sequence
   rules. Only the qualified recovery route can select HAND while faulted. MODE
   result is actual HAND / FAULT; fault, PI/output inhibition and no-authority state
   remain. Failed proof/refused selection is not queued for automatic retry.
5. Genuine new released-Neutral HAND proof must still arrive. Held input/early K0
   fails. Existing explicit K0 recovery clears only eligible faults; first cause
   survives. New normal mode ACK/Voice ARM/manual confirmation or fresh Hand action
   is required for movement; no replay/resume.

This is not a general fault-mode bypass. Ordinary `icr_voice_receive` supplies no
recovery proof; OFF/VOICE targets cannot use the recovery route. No new wire opcode,
Bridge/Hand application change, Voice runtime change or deadline/PI/VAD tuning.
The shared central ICR implementation/header changes do not mean ESP firmware was
rebuilt or deployed. Exact deployed RF4 binaries remain immutable.

## Independently reviewable source scope

Seven paths in [candidate hash list](evidence/M10_F01/software_20261217_01/candidate_sources.json)
and [review patch](evidence/M10_F01/software_20261217_01/F01_review.patch):

- `firmware/common/icr/icr.h` and `icr_lite.c`: preserve normal API, add isolated
  recovery API over shared validation.
- `ICRMotion/Inc/icr_motion.h`, `Src/icr_motion.c`: read-only motor proof.
- `ICRMotion/Inc/icr_motion_hw.h`, `Src/icr_motion_hw.c`: actual off-register proof.
- `ICR/Src/icr_stm32.c`: narrowly dispatch faulted MODE HAND through that proof.

No files under ObstacleAcquisition/ObstacleIntegration/ObstacleMonitor were changed
by this correction. M10.3 hooks in the shared files remain inactive in these F-01
host profiles (`STM32_OBSTACLE=0`). A future target candidate must also keep them
disabled; do not deploy/build M10.3 implicitly when reviewing this correction.

## Verification and provenance

[Final candidate receipts](evidence/M10_F01/software_20261217_01/host_03/results.json)
and [candidate overlay](evidence/M10_F01/software_20261217_01/host_03/F01_candidate_overlay.json).

- Retained deployed-source baseline:24 acceptance executions,8 F-01 defect
  reproductions and5 PC cases from M10_SYSTEM/host_09. Not rerun or relabeled fixed.
- Candidate:9 transition/recovery cases ×normal/sanitized ×two host profiles =
  **36 fresh native executions PASS**. Includes both repaired Voice fault variants,
  ordinary HAND recovery, held/early K0 rejection, fresh proof/new authorization,
  physical STBY/CCR rejection, coasting/stale proof, STOP and old epoch behavior.
- Read-only/invalid/stale/authority proof group: **114 checks per normal/sanitized
  run**, both PASS, including byte-identical live context after proof evaluation,
  nonzero speed/duty/PI, invalid feedback, clock reversal, unfixable fault classes,
  false/stale/replayed MODE proof and prohibited target modes.
- Existing B-Lite/B2/HAND V2 core/cap-fault suites PASS normal/sanitized;19 actual
  UART/output Hand cases ×two host profiles ×two modes =76 executions PASS.
- Frozen PC pending/pause/resume/revocation:5 tests PASS with fake clients/clocks.
- Real SDK headers: **one targeted syntax-only check PASS**, no target object/link.

All binaries are new native host test executables; registers/radio/encoders are
modeled. Baseline176 C/H hashes match the deployed build receipt; the seven
candidate files are explicitly overlaid afterward and labeled UNDEPLOYED. All62
PC files still match V3. The initial candidate proof-group failure is retained:
a same-ID speed inconsistency exposed the need for an explicit current zero-speed
check, which was added without changing the existing stationary threshold. No
production parameter was tuned and no historical outcome was rewritten.

Fixed-size copy + bounded Motion checks add no I/O, busy wait or new scheduling
owner. Target code size, stack use and execution time remain unmeasured until an
approved target build/physical verification; host timing is not STM32 WCET.

## Remaining gates and separate feature

The seven-file patch and retained results were reviewed for the approved local
F-01 checkpoint; no completed suite was unnecessarily repeated. Separate approval is
needed for one STM32-only target build and operator deployment/readback as scoped
then; retain Hand/Bridge/PC artifacts and keep obstacles disabled. After deployment,
repin the actual central image and verify recovery MODE HAND/FAULT, new released
proof, failed then valid K0, preserved first cause and no automatic restart with
VM off. Do not intentionally fault selected VOICE on unchanged38092 to obtain a
new reproduction or use reset as a recovery workaround.

[Triple Click](M10_TRIPLE_CLICK_MODE_SWITCH_DESIGN.md) is **design only**, with
paired RF control protocol/application changes and no implementation. It does not
enter this F-01 patch or bypass PC pause/resume. Physical sensor, communication
reliability, independent-watchdog/fault-model, power/mechanical and ground scopes
remain in the [M10 roadmap](M10_COMPLETION_PLAN.md).

The combined M10.3+F-01 source has a syntax check, not a deployed combined runtime
verdict. Resume combined obstacle integration verification only when that work is
unblocked and approved; the committed M10.3 checkpoint remains independently
restorable and unchanged.
