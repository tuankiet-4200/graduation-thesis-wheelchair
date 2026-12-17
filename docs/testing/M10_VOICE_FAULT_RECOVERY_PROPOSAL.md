**Follow-up —17December:** the user approved the narrow correction. It is now
implemented and host-verified, uncommitted/unbuilt/undeployed; see
[F-01 software closeout](M10_F01_SOFTWARE_CLOSEOUT.md). The deployed38092 image
and original reproductions remain unchanged. The proposal below is preserved
as the original cause/design record, not current deployment status.

# F-01 — Voice-selected hard-fault recovery deadlock

17December2026 · **Reproduced on exact deployed-source host fixtures. Correction
PROPOSED ONLY; no firmware/runtime changes or target build/deployment.** Existing
safe-off/fault latching remains effective. Not an obstacle/VAD/PI/transport-timeout
regression and not a reason to invalidate accepted powered direction/spoken STOP.

## Trigger and deterministic reconstruction

[Host cases](../../tests/m10_system/test_transitions.c):
`voice_fault_recovery_blocked` and `voice_monitor_recovery_blocked`.
[Final receipt](evidence/M10_SYSTEM/session_20261217_01/host_09/results.json).
Both normal/sanitized and both modeled output profiles reproduce the same issue.
Source is temporary git58669631, matching the actual RF4 Option C build receipt;
the unbuilt M10.3 source is not used.

1. Actual modeled MODE VOICE ACK, ARM AUTHORIZED, one START ACCEPTED.
2. Inject a hard UART driver error, or preserve KEEP while zero encoder response
   reaches the unchanged startup Monitor440ms fault. Outputs/PI off, authority
   revoked, fault latched; no additional START.
3. Restore communication; supply released Neutral Hand input and zero/fresh
   encoder samples for500ms. Fault remains; no automatic recovery (correct).
4. A valid current MODE HAND request is REJECTED and selected stays VOICE.
   Voice OPEN returns FAULT. Voice STOP returns STOPPED but preserves the fault.
5. An explicit modeled K0 press produces no recovery. `released/source_released`
   remain false; no new START. This is a **successful reproduction of a defect**,
   not fault-recovery acceptance.

Hard-UART case already has `icr_motion_hw_stationary()==true`, so absence of a
qualified stationary sample alone cannot explain refusal. Monitor case remains
false because that movement-admission helper excludes B2/Motion faults even when
physical outputs and sampled velocities are zero. Both are deliberately covered.

## Supported root cause

- `icr_voice_receive` MODE always revokes, then selects only when stationary AND
  `!r->fault`; a fault-selected Voice system cannot select HAND through the actual
  console/UART path.
- Voice OPEN is behind `!r->fault`; STOP is restrictive but `revoke` clears release
  and receive qualification, so STOP does not create the missing recovery proof.
- Central `icr_receive` admits Hand COMMAND only under selected HAND. RF4 Bridge
  independently filters non-STOP Hand reports outside HAND. Therefore genuine
  released-Neutral Hand proof cannot reach the central recovery prerequisites.
- `icr_recover` requires `released`, `source_released`, fresh RX/beacon and explicit
  K0. No current path satisfies those inputs while fault-selected VOICE persists.
- For a Motion/Monitor fault, ordinary `icr_motion_hw_stationary` also rejects
  faulted B2/Motion, so simply removing `!r->fault` from MODE would be insufficient.

Radio/Wi-Fi latency and physical sensor availability are not involved in this
software reproduction. No root cause is assigned to the older feedback-silence
incident, which is a separate unresolved communication observation.

## Smallest correction to review

Permit **recovery-only selection of HAND** from a latched fault, retaining every
fault and output restriction. This reuses the existing verified Hand proof/K0
contract rather than inventing a Voice recovery protocol or weakening K0.

1. Add a separate restrictive owner proof for MODE→HAND during fault: actual
   STBY/CCR/driver/PI off, no active/queued authority, valid fresh paired encoders
   and qualified stationary. It may inspect faulted Motion feedback for recovery;
   it must never become the ordinary movement/ARM stationary permit.
2. Under that proof, a valid fresh current-session/Bridge/monotonic-sequence MODE
   HAND may update selected HAND while the original ICR/B2/Monitor fault and first
   cause remain latched. Return actual MODE_RESULT selected HAND/state FAULT.
   Moving/coasting/stale/invalid/unqualified requests remain refused; no queued
   selection or retry. Do not allow unrestricted mode switching under fault.
3. The unchanged RF4 binding path then carries genuine released-Neutral Hand
   reports under selected HAND. Original K0 and B2 stationary/reset-fault checks
   perform explicit recovery; no auto-clear. Return to VOICE still requires a NEW
   explicit mode ACK, fresh ARM and manual confirmation.

Scope should be STM32 central MODE gating + narrowly named hardware recovery
proof/header + focused tests. Keep Hand, Bridge and PC binaries/runtime unchanged;
no new protocol, timeout, PI, sensor, VAD or automatic reset. A future approved
STM32-only candidate must keep obstacles disabled and retain RF4 artifacts.
No correction is implemented by this review; source semantics and deployment
remain unchanged pending approval.

Required correction tests: UART and Monitor fault variants; no mode grant before
stationary; physical-register/PI/encoder-age rejection; stale MODE/session/seq;
fault/first-cause preservation through HAND selection; release-only versus held
input; failed K0 then valid K0; no queued command, old Voice token or auto-restart;
new explicit Voice selection/authorization only. Re-run the new transition cases
and relevant communication/motor regression, then separately review build and
VM-OFF operator recovery verification. No powered Voice fault campaign until this
blocker has a reviewed disposition. Do not substitute an automatic reset workaround.
