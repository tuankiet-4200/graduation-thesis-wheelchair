
# Codex Instructions — Graduation Thesis

Latest13December operator checkpoint: M9.1 B-Lite physical Hand motor motion4/4
and independent Dead-man release STOP are accepted only for the secured unloaded
bench. Current manifest is B_LITE/BRIDGE_UART_RECOVERY/software_20261213_01.
Read PROJECT_STATUS and docs/testing/M9_1_HAND_BENCH_CHECKPOINT.md first. Active
communication loss remains PENDING/DEFERRED; ground, standalone, full B2 and
MOTOR-STARTUP-01 are not accepted. User authorizes this local checkpoint commit
and annotated m9.1-hand-bench-verified tag only, no push. Stop before M9.2 Voice
implementation. Older pending-hardware/next-action statements below are historical
where superseded by this checkpoint and the latest operator-confirmed evidence.

## 1. Project Context

Project: STM32F407-based wheelchair model controlled by
hand gestures and voice commands, with monitoring and
fault handling.

Main components:
- STM32F407: central controller, command processing,
  state machine, motor control and safety.
- ESP32 #1: hand gesture transmitter using ESP-NOW.
- ESP32 #2: ESP-NOW receiver and UART bridge.
- PC: future voice recognition using Whisper/whisper.cpp.

B1 has operator-accepted Conditional Hardware PASS — Core Hand Control (VM-OFF).
B2 targeted Motion Fault Correction has Hardware Retest PASS for bounded FORWARD/
VM-OFF: expected zero-feedback startup440ms, first cause preserved, no unexpected
B2_MOTION reproduced. Full B2 hardware acceptance/powered safety remain OPEN.
Read docs/testing/B2_ICR_MOTION_FAULT_HARDWARE_RETEST_CLOSEOUT.md for historical scope.
The approved B-Lite pivot supersedes its next-action schedule; follow
docs/testing/B_LITE_COMM_RECOVERY_RETEST_RUNBOOK.md for the new candidate. Preserve
historical latched-fault/first-record evidence. Recurring
post-flash UART/session synchronization limitation B2-UART-SYNC-01 remains OPEN.
B1 motor output remains permanently inhibited; no full B1/powered safety PASS. Historical motor/encoder bench
results remain valid only within their recorded scope.

Read PROJECT_STATUS.md for the latest confirmed status.
Do not assume that planned features are implemented.

## Current approved architecture — 12/12/2026

Latest approved implementation13December supersedes the review-only next action:
Bridge FRAME/PARITY/BREAK/DATA_BREAK recovery Implemented/Host-tested/Bridge-built
757728 bytes SHA212efe88…7c2.35 Bridge cases × normal/sanitizer,8 unchanged STM32
gate executions and122 tooling tests PASS. Exact Hand/STM32 retained; no source/
protocol/deadline/Monitor/PI changes there. Read B_LITE_BRIDGE_UART_RECOVERY_CLOSEOUT
and B_LITE_BRIDGE_UART_RECOVERY_RETEST_RUNBOOK in docs/testing. Next: operator VM
OFF flash-bridge-only/MAC/full readback, then one live recovery→VM ON→FORWARD capture.
No Hand/milestone retest, additional helper/reset campaign or Codex board access.
New Bridge not flashed/Hardware-verified; original physical trigger unresolved;
hard latches/fresh press remain mandatory. Full B2/MOTOR-STARTUP-01 OPEN.

Latest13December overrides the idle-test next action below: stable-VM idle FAILED
at first snapshot, TRANSPORT2/seq0 with STM32 UART/parser/overflow0. Stop helper/
power/reset loops. Read docs/testing/B_LITE_VM_STABLE_BOOT_FAILURE_REVIEW.md.
Existing host tests reproduce one UART_FRAME_ERR→Bridge hard latch/report blockade;
unique physical cause remains unconfirmed. Next proposed action is software-only
Bridge recoverable line-event handling with STOP/discard/fresh resync; retain true
hard latches, all deadlines/guards and release/Neutral/new press. Not implemented
or built in this review; no new hardware command, helper or firmware deployment.
Preserve Hand4/4/evidence; powered motion/full B2/MOTOR-STARTUP-01 remain BLOCKED/OPEN.

Current13December next action supersedes the switch-check paragraph below:
OUT+ checks j6vuk1qt/zlpwh9aw failed (soft session renewal, fault0, no observed
STM32 reset). Follow docs/testing/B_LITE_VM_STABLE_BOOT_IDLE_RUNBOOK.md only:
retain all USB/TB VCC before VM, restart Bridge EN once then STM32 RESET/NRST once
after VM settles, run idle-vm-on --vm-on-confirmed. No K0/motion.
65 focused tooling tests PASS; hardware pending; no firmware/manifest change.
No old OFF→ON/--then-forward retry, Hand retest, build/flash or Codex device access.
Review idle evidence before any direct stable-VM first pulse; full B2 remains OPEN.

Latest13December: operator moved VM switch IN+→OUT+ of LM2596; fuse3A near battery
positive and GND/caps retained. Post-change voltage checks reported satisfactory,
no new numeric readings given. Record updated; communication outcome pending.
Run only docs/testing/B_LITE_VM_OUTPUT_SWITCH_CHECK_RUNBOOK.md: vm-on-check starts
VM OFF,60s switch/Enter window,10s released/no-motion observation; explicit
--then-forward permits immediate fresh-press FORWARD only after CHECK PASS in SAME
capture. No Hand/milestone retests, extra baseline, manual resets, build/reflash.
53 focused host tooling tests PASS; no new hardware PASS. Runtime limits and scoped
source acceptance/unknowns unchanged. Failed check: cut VM/stop, no retry loop.
No Codex board access/reset/commit/push; full B2/MOTOR-STARTUP-01 remain OPEN.

13December final Hand V2 update: raw44s/88-row capture verified. Proper mounting
rotation Xh=-Ys,Yh=-Xs,Zh=-Zs applies to both accel and gyro before HG calibration;
Neutral10/enter12/dwell120, all runtime protections intact. Hand-only software
closeout and one-j1 target build PASS; original NOT FLASHED status is historical.
Read docs/testing/B_LITE_HAND_MOUNT_V2_CLOSEOUT.md and its retest runbook. New
manifest docs/testing/evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/final_manifest.json
retains exact STM32/Bridge candidates. Latest acceptance and next action are above. Do not repeat raw orientation capture or old communication/active STOP
campaign. Preserve previous mounting4/4 PASS; no Codex board access/flash/commit/push.

Latest operator execution update: conditional secured wheels-off-ground powered
bench may precede incomplete active VM-OFF STOP/loss/reset cases. Stop the solo
manual-encoder/assistant arrangement. Read docs/testing/B_LITE_POWERED_BENCH_RUNBOOK.md.
Final Hand mounting correction is built; corrected-image control must first be
revalidated VM-OFF before powered admission. Physical fuse/source/current limit/cutoff,
fixture/decoupling/STBY and powered-profile VM-OFF safe baseline are essential.
Powered motion is NOT admitted until these pass. Deferred tests remain OPEN and
must pass on bench before ground/full acceptance; MOTOR-STARTUP-01 OPEN. This
changes execution order only, with all runtime protections and old evidence intact.

Operator approved B-Lite (Simplified ICR) on develop. Read docs/architecture/B_LITE.md,
docs/protocols/B_LITE.md and PROJECT_STATUS.md. Hand publishes current state without
binding/motor permission; Bridge is a latest-report gateway; STM32 retains final
authority, freshness, boot/session proof and fresh release/Neutral/press. Wire3
uses the retained codec/layout with explicit incompatible-version rejection;
legacy wire2 remains selectable with ICR_LITE=0. Snapshot v3 remains 88 words.
Current policy: recoverable framing/source expiry/peer interruption and successfully
repaired PE/NE/FE/ORE revoke motion and automatically restore communication only
after fresh validated source. No K0 solely for transient communication; release/
VALID Neutral/new press remains mandatory. Hard motor/encoder/startup/capacity/
schema/integrity/unrecoverable driver/LINK_FAULT never auto-clear. Failed UART
abort/re-arm is bounded to one attempt and needs explicit repair/reset. Retain the
already-verified Bridge image; the final Hand V2 manifest supersedes the older
Hand image for its operator deployment. Retain the historical policy candidate. Read
docs/testing/B_LITE_COMM_RECOVERY_CLOSEOUT.md; no old hard-fault downgrade.
Stop the old bootstrap/RF-hold diagnostic campaign: no analyzer, extra measurement
wiring, controlled Bridge reset or repeated baseline investigation. Hardware is
operator-led after software closeout. Physical UART cause is unresolved, not fixed
by an architecture claim. All mandatory VM-OFF/powered gates remain in force.
Preserve all M1–M8/B1/B2 work, candidates and failures; follow
docs/testing/EVIDENCE_RETENTION.md. No deletion/move/untracking/commit/push without
explicit approval. No timeout/pin/gain/monitor changes. MOTOR-STARTUP-01 OPEN.

### Retained ICR transition context — 11/12/2026

Integrated Control Runtime (ICR), Option B, is the active architecture on
`develop`. `feature/demo-runtime` preserves the pre-transition M9 checkpoint;
`main` retains development history. Read docs/architecture/ICR_B1.md and
PROJECT_STATUS.md. Grant per REPORT, Atomic Closure, RX Clean Barrier and
Work Budget are not constraints on the ICR path; preserve their historical
source/evidence/profiles. Do not resume M2-D1 diagnostics or flash M2-D1.
B1 is communication/Safety only, HAND only, no real motion or mock sensor
CLEAR authorizing motors. Protocol v2 implementation was authorized for B1;
further incompatible protocol changes still need operator approval.
Operator authorizes a local B1 checkpoint; no remote push. Read
docs/testing/B1_ICR_CONDITIONAL_ACCEPTANCE.md for scope and known limitations.
MOTOR-STARTUP-01 remains OPEN; essential missing active Bridge/STM32 reset-safety
tests must be completed in B2 VM-OFF before powered testing.

## 2. Source of Truth

Priority:
1. Latest hardware and test results confirmed by the user.
2. Official graduation thesis requirements.
3. Approved technical decisions in the repository.
4. Existing firmware and configuration files.
5. Initial design documents.
6. AI-generated suggestions.

If sources conflict, explain the conflict.
Do not silently change an approved design.

## 3. Repository Structure

- firmware/stm32_controller/
- firmware/esp32_hand/
- firmware/esp32_bridge/
- docs/architecture/
- docs/hardware/
- docs/protocols/
- docs/testing/
- tools/

Keep changes within the relevant module whenever possible.

## 4. Development Environment

Target platforms:
- STM32F407 with STM32CubeIDE, STM32 HAL and C.
- ESP32 with ESP-IDF and C.
- Ubuntu Linux development environment.

Before writing platform-specific code:
- Inspect existing project files.
- Verify the actual MCU variant.
- Verify framework and SDK versions.
- Verify peripheral and pin configuration.
- Check API compatibility with the installed SDK.

Never invent GPIO assignments, UART instances,
timer channels, clock settings or electrical parameters.

Do not switch frameworks without explicit approval.

## 5. Embedded C Rules

- Prefer C for firmware.
- Use clear module boundaries and responsibilities.
- Keep interfaces small and testable.
- Avoid unnecessary dynamic memory allocation.
- Avoid blocking delays in time-critical paths.
- Handle timeout, invalid packets and buffer overflow.
- Consider interrupt/main-loop concurrency.
- Use volatile where appropriate, but do not assume
  volatile alone guarantees synchronization.
- Keep interrupt handlers short.
- Use explicit integer types for communication protocols.
- Validate lengths, ranges and packet integrity.
- Avoid undefined behavior and unsafe buffer operations.

Explain important hardware assumptions and tradeoffs.

## 6. STM32 Rules

- Prefer STM32 HAL for peripheral integration.
- Preserve STM32CubeMX-generated configuration.
- Keep custom logic in separate C/H modules where possible.
- If modifying generated files, respect USER CODE sections.
- Do not modify clock, interrupt priority or pin
  assignments without explaining the reason.
- Use non-blocking communication where practical.
- Separate parser, command management, safety logic
  and motor control.

Do not introduce FreeRTOS unless explicitly approved.

## 7. ESP32 Rules

- Use ESP-IDF APIs compatible with the installed version.
- Keep ESP-NOW callbacks short and non-blocking.
- Validate received packet length and contents.
- Handle communication loss and reset scenarios.
- Avoid heavy processing inside Wi-Fi callbacks.
- Use appropriate synchronization between callbacks
  and application tasks.

Do not assume that ESP-NOW transmission success means
the STM32 has received or executed a command.

## 8. Protocol Rules

The communication protocol must be documented in
docs/protocols/ before integration.

Requirements:
- Explicit packet format.
- Defined command IDs.
- Sequence number handling.
- Length validation.
- Integrity checking where specified.
- Timeout behavior.
- Defined STOP and fault behavior.

Do not invent a final packet format without approval.

## 9. Safety Rules

STM32 is the final authority for motion control.

Safety requirements:
- Startup and reset must default to a safe state.
- Invalid packets must not trigger motion.
- Communication timeout must stop commanded motion.
- STOP must receive priority handling.
- Recovery after communication faults must not
  automatically restart motion.
- Unexpected states must be handled explicitly.

Do not claim physical safety based only on simulation.

## 10. Current Hardware Limitations

Motor/encoder hardware has historical bench integration results documented
in PROJECT_STATUS.md. It is not integrated into the ICR B1 execution path; B1 does not activate PWM/STBY.
B2 now has a software integration adapter and distinct VM-OFF/powered build profiles,
with a targeted corrected FORWARD VM-OFF retest PASS; other B2 cases remain pending.
VM-OFF holds STBY LOW/CCR0. Do not generalize
bench or host results to the model.

Allowed:
- Mock commands.
- Mock motor interfaces.
- Parser tests.
- Protocol tests.
- State machine tests.
- Communication tests on available boards.

Not allowed:
- Claiming ICR motor control is hardware-tested.
- Claiming encoder verification beyond the recorded historical bench scope.
- Claiming PI tuning is complete.
- Inventing experimental measurements.

Check PROJECT_STATUS.md for updates before each task.

## 11. Implementation Workflow

For every development task:

1. Inspect relevant existing files.
2. Summarize the intended change.
3. Identify missing hardware or configuration details.
4. Implement the smallest reasonable change.
5. Run available build or software tests.
6. Report results and remaining limitations.

Avoid unrelated refactoring.

Do not overwrite working configurations without approval.
Do not commit or push unless explicitly requested.

Do not flash hardware automatically.
Ask before commands that can change device state.

## 12. Verification Levels

Always distinguish:

- Code written.
- Build successful.
- Firmware flashed.
- Software test passed.
- Hardware test passed.
- Integration test passed.

A successful build does not prove hardware functionality.

Never invent log output, test results or measurements.

When tools or hardware are unavailable, clearly state
what was not verified.

## 13. Response Format

Respond to the user in Vietnamese.

For implementation tasks, include:

1. Objective.
2. Files changed.
3. Important design decisions.
4. Build and test results.
5. Hardware verification instructions.
6. Known issues and next steps.

Be concise but technically precise.

For debugging:
Symptom -> Hypothesis -> Check -> Result ->
Conclusion -> Fix.

Do not report a hypothesis as a confirmed root cause.

## 14. Operator-led hardware workflow — B2 onward

Default workflow is SOFTWARE-ONLY implementation/relevant host tests/firmware build/
bounded hardware scripts and runbook, then STOP. Commands must work from a fresh
terminal with exact cwd/environment/parameters, expected results and stop conditions.
Operator + ChatGPT run hardware tests; scripts save raw evidence, identities,
timestamps/results without continuous agent monitoring. Codex does not coordinate
realtime hardware captures by default. No firmware correction during hardware tests.
Codex receives the report/evidence for offline verification/status closeout; any
correction is a separate software task. Explicit future operator instructions may
change this default. See docs/testing/OPERATOR_LED_HARDWARE_WORKFLOW.md.
