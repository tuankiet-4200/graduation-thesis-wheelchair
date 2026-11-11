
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

The current focus is firmware development and testing
without physical motors.

Read PROJECT_STATUS.md for the latest confirmed status.
Do not assume that planned features are implemented.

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

Motor and encoder hardware has not yet been integrated.

Allowed:
- Mock commands.
- Mock motor interfaces.
- Parser tests.
- Protocol tests.
- State machine tests.
- Communication tests on available boards.

Not allowed:
- Claiming motor control is hardware-tested.
- Claiming encoder readings are verified.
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
