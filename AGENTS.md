
# Codex Instructions — Graduation Thesis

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
Next is B2 Hand Motor Integration — SOFTWARE-ONLY; not implemented by closeout.
B1 motor output remains permanently inhibited; no full B1/powered safety PASS. Historical motor/encoder bench
results remain valid only within their recorded scope.

Read PROJECT_STATUS.md for the latest confirmed status.
Do not assume that planned features are implemented.

## Current approved architecture — 11/12/2026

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
in PROJECT_STATUS.md. It is not integrated into the ICR B1 execution path;
B1 does not activate PWM/STBY. Do not generalize bench results to the model.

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
