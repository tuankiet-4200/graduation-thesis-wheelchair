# Held-source02 — early press during admission; display correction

18December2026. Original session02 remains ABORT; intended held-source scope is
NOT EXERCISED. No firmware modification/build/flash/reset/readback or hardware IO.
Current serial connection procedure remains unchanged from that successful startup.

Actual timeline (PC receipt clock, UTC):

| Event | Evidence |
|---|---|
|07:56:19.760046 | actual central VOICE ACK, request1/outcome10/selected4/state0; epoch08a5b35c6e02c396 |
|07:56:25.217130 | Hand CLICK PRESS, t10558/p20;5.457049s after ACK |
|07:56:25.383099 | Hand still calibrated Neutral, but button raw0/debounced2 (held), intent1 |
|07:56:25.399716 | ABORT: Need actual released/calibrated Neutral telemetry |

Only16 STM32 snapshot/companion pairs, spanning4882ms, were available. No new
START/generation or transport-integrity counter change. No HELD operator prompt,
held_before receipt or completed-admission record was reached. The guard correctly
rejected a held pin before its required7s released/Neutral proof. A click PRESS
record alone is not a mode-switch REQUEST or a completed Triple Click.

Hand calibration, readable console initialization and actual VOICE ACK passed.
That is scoped startup evidence, not general resolution of the previous serial
root cause. The mode ACK is not complete admission. The old READY wording plausibly
encouraged an early action; the operator's interpretation is not proven by logs.
All original raw/binary/CLI/snapshot/ABORT files remain immutable and inventoried.

Minimal display correction:

- Independent console ACK says MODE ACK CONFIRMED / ADMISSION NOT COMPLETE, with
  KEEP DEADMAN RELEASED AND HAND NEUTRAL / DO NOT PRESS OR TILT.
- Calibration-ready display explicitly says it is not a press cue.
- Launcher prints ADMISSION IN PROGRESS while the unchanged7s gate collects proof.
- Only after that gate returns does it save initial_admission.json and print:
  **ADMISSION PASS — NOW PRESS AND HOLD DEADMAN, TILT FORWARD**.
- F-01 initial/text-fault admissions explicitly keep deadman released/Neutral;
  its press cue appears only after the intended latched Monitor fault/off gate.

No settling predicate, source/mode authority, START count, timer, serial policy,
STOP/fault/recovery logic or deadline changed. Four focused display/AST tests verify
this; exact early Hand RX replay must still ABORT before initial admission/GO.
Both assembled positive workflows use the new cues. Historical negative cases
are reused rather than rerun broadly.

Fresh held_source_vmoff_20261218_03 and f01_recovery_vmoff_20261218_03 are separately
pinned. Old held02 ABORT and unexecuted F-01 session02 stay intact; do not repin or
rerun them. Same Hand diagnosticf463b1d8…, BridgeRF5a66b6413…, STM32F-01d839cf56…,
OBSTACLE0 and VoiceV3. No stationary Triple/direction reacceptance.

[Current one-terminal commands](M10_INDEPENDENT_VM_OFF_OPERATOR_RUNBOOK.md).
VM remains physically disconnected. Procedure completion still requires offline
review; no hardware held-source or F-01 PASS is invented by this preparation.
