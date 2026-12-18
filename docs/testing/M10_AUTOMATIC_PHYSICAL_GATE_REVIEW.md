# Held-source03 — remove redundant typed physical attestations

18December2026. Original session03 remains ABORT. Seven-second admission and local
held/FORWARD observations are independently evidenced; mode-transition functional
scope remains INCOMPLETE because no HAND command/ACK occurred.

Offline reconstruction verified133 snapshot/companion pairs and400 CLI receipts,
including raw hashes and companion ACKs. All sampled authorization/STBY/CCR/PI/
drive fields were off. New START/icr_starts/generation0; comm_soft/resync/hard,
UART/parser/overflow deltas0.40 valid FORWARD records are retained. Hand CLICK
REJECT/ELIGIBILITY_LOST while intentionally leaving Neutral is click-candidate
cancellation, not evidence of Triple Click firmware failure. No mode gesture
REQUEST occurred. No new firmware diagnosis or direction acceptance is needed.

Admission receipt08:07:19.424135Z proves7148ms (23 samples). At08:07:54.441355Z,
35.017s later, the launcher aborted waiting for the full HELD input line. No complete
operator input exists. Partial canonical-terminal keystrokes cannot be reconstructed
from these logs. The host unnecessarily waited for text before inspecting already
available held/directional telemetry. Original raw ABORT/capture status is unchanged.

## Minimal usability correction

- Remove typed HELD/RELEASED. The launcher automatically verifies fresh calibrated
  actual button/gesture telemetry using existing physical predicates. Save the
  same physical receipts; no automatic button operation or movement is introduced.
- Use the former35s manual-action budget for this one bounded physical observation.
  It replaces35s typing plus a later8s check, rather than extending a control limit.
  No START/deadline/serial/telemetry/authority/Monitor/PWM guard was weakened.
- AFTER verified held input, explicitly ask ENTER to AUTHORIZE MODE HAND. Recheck
  held input before sending. No automatic mode selection from telemetry alone.
  A queued completed line before a new prompt is rejected, not reused as permission.
- While any physical/manual prompt is active, routine status/state console display
  is quiet. All console stdout/raw/RX/parsing/heartbeats continue in their files;
  MODE/fault/abort/corruption messages remain immediately visible. No deferred dump
  redraws over typing. Prompts use a separate visible confirmation block.
- F-01 also observes held/released automatically. MODE HAND/VOICE each needs explicit
  ENTER authorization. K0 still requires manual physical press and explicit ENTER
  confirmation; no automatic recovery. ONE MONITOR START VM OFF, /confirm1 and
  ARM ONLY remain manual. Final VM OFF attestation remains explicit.

Expected A interaction after admission: hold/tilt (automatic) → ENTER for HAND →
keep holding through actual ACK+7s gate → release/Neutral (automatic) →7s tail →
type VM OFF. No HELD, RELEASED or SELECT HAND strings.

[Current session04 runbook](M10_INDEPENDENT_VM_OFF_OPERATOR_RUNBOOK.md). Both fresh
scopes use the same deployed diagnostic Hand/RF5 Bridge/F-01 STM32/OBSTACLE0/V3.
Session03 and unused F-01 session03 pins remain intact. No build, flash, reset,
readback, hardware execution, commit or push. VM stays physically disconnected.
