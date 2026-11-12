# GRADUATION THESIS — PROJECT STATUS

**Last updated:** 12/11/2026  
**Last confirmed schedule:** Week 10/17 (11/11/2026)  
**Current focus:** STM32 firmware integration, communication and safety testing.

## 1. Project

**Topic:** Design of a gesture- and voice-controlled wheelchair model using STM32F407, with monitoring and fault handling.

**Confirmed architecture:**

ESP32 Hand ↔ ESP-NOW ↔ ESP32 Bridge ↔ UART ↔ STM32F407.

STM32F407 retains final authority over motion permission and motor control.

**Protocol:** Bidirectional Grant/Epoch, Task 01 Revision 2.

## 2. Hardware Status

### Available and confirmed

- 1 STM32F407VET6 board (STM32_F4VE).
- 2 ESP32 boards.
- ST-LINK/V2 debugger.
- Ubuntu 26.04 development environment.
- STM32CubeIDE and STM32CubeMX installed.

### Not yet available or not confirmed

- 2 GA12-N20 motors with encoders: not yet confirmed purchased or received.
- Motor driver, power supply and independent emergency-stop circuit: final configuration not confirmed.
- Independent measuring wheel and its sensor: not confirmed.
- Front/rear obstacle sensors: not confirmed.

## 3. Milestone Progress

| Milestone | Status | Evidence |
|---|---|---|
| Task 01 — Architecture and Protocol | DRAFT Reviewed | Revision 2 specifications and test plan |
| M1 — Protocol Core | HOST VERIFIED | 17 host tests PASS, CRC/COBS/codec/parser |
| M2 — Grant/Epoch and Safety FSM | HOST VERIFIED | 24 host tests PASS |
| M3.1 — STM32 Target Integration | HARDWARE VERIFIED | Build, flash, LED PA5, debugger safe-state inspection and reset |
| M3.2A — USART2 Configuration | BUILD VERIFIED | CubeMX configuration and STM32 build |
| M3.2B — USART2 Adapter | HARDWARE LOOPBACK VERIFIED | Six valid protocol frames verified on STM32 |
| M3.2C — UART Fault/Recovery | HARDWARE VERIFIED | 13/13 fault tests PASS; peripheral ORE confirmed |
| M3.3A — RNG & Runtime Foundation | HARDWARE FUNCTIONAL VERIFIED | 4/4 startup tests PASS; UART loopback and CRC regression PASS |
| M3.3B — Grant Scheduler & UART Integration | SAFE-START HARDWARE VERIFIED / GRANT-LINK HOST VERIFIED | STM32 no-Bridge test PASS; no unauthorized GRANT or motion |
| M3.3C — Atomic Safety Commit | SOURCE/HOST VERIFIED + SAFE-START HARDWARE VERIFIED | 27 atomic RX host tests PASS; STM32 runtime safe-start PASS with PA2–PA3 loopback, no unauthorized motion |
| M4 — ESP32 Bridge | NOT STARTED | Firmware based on Revision 2 pending |
| M5 — ESP32 Hand | NOT STARTED | Firmware based on Revision 2 pending |
| M6 — Three-board Integration | NOT STARTED | Communication and safety verification pending |

## 4. Verified Results

### Baseline

- All three boards previously built and flashed experimental firmware.
- STM32F407VET6 HelloWorld LED project built, flashed and ran successfully on Ubuntu.

### M1 and M2 — Host

- M1: 17 tests PASS.
- M2: 24 tests PASS.
- Host sanitizer tests completed successfully in the tested cases.
- No claim of hardware verification for the complete Grant/Epoch runtime.

### M3.1 — STM32 Hardware

- STM32 project successfully built and flashed.
- PA5 LED continues blinking.
- Verified safe-state variables through STM32CubeIDE debugger.
- Reset test confirmed firmware restarts with safe logical outputs.
- Safety state: `SF_FAULT_LATCHED`.
- Reason: `SAFE_RNG`.
- Epoch: 0.
- Motion enable: 0.
- Left/right setpoints: 0.

### M3.2B — USART2 Hardware Loopback

**Configuration:**

- Peripheral: USART2.
- TX: PA2, AF7.
- RX: PA3, AF7.
- Baud rate: 115200, 8N1.
- Hardware test wiring: PA2 directly connected to PA3.

**User-confirmed debugger results:**

| Measurement | Result |
|---|---|
| Loopback state | `LB_PASS` |
| Loopback error | 0 |
| Verified frames | 6 |
| Verification mask | `0x3F` |
| UART TX START / TC | 6 / 6 |
| UART RX bytes | 173 |
| UART RX valid packets | 6 |
| UART RX rejected | 0 |
| HAL errors / TX failures | 0 / 0 |

Safety FSM remained unarmed with Mock Motor disabled.

These results verify normal UART loopback on STM32 hardware. They do not verify communication with ESP32 or worst-case fault timing.

### M3.2C — USART2 Fault Handling & Recovery

**Verification date:** 12/11/2026

**Status:** HARDWARE VERIFIED — Defined fault-injection scenarios.

**Hardware:** STM32F407VET6, USART2 PA2 ↔ PA3 loopback.

**User-confirmed results:**
- 13/13 fault-injection scenarios PASS.
- CRC, COBS, length and schema rejection PASS.
- Truncated frame and missing delimiter recovery PASS.
- RX ring overflow and stream fault recovery PASS.
- TX START failure, timeout and active abort PASS.
- Repeated recovery (8 cycles) PASS.
- Peripheral UART ORE test PASS.
- `delta.hal_errors >= 1`.
- `delta.last_hal_error & 0x8 != 0`.
- UART returned to ready/online/idle state.
- No observed safety invariant violations.

**Limitations:**
- Worst-case interrupt latency and PRIMASK duration not measured.
- Stack watermark not measured.
- RX atomic motion-commit gate not yet integrated.
- STM32 ↔ ESP32 UART not yet tested.
- No real motor or encoder connected.

### M3.3A — Hardware Verification

**Verification status:** HARDWARE FUNCTIONAL VERIFIED.

- STM32F407VET6 runtime firmware, mode 0.
- Hardware RNG initialized successfully.
- Epoch generated successfully and nonzero.
- Four startup runs generated four different epochs.
- No missed deadlines or time faults in those four runs.
- Safety remained unarmed; motor output and setpoints stayed zero.
- UART diagnostic regression: normal loopback PASS.
- UART diagnostic regression: CRC fault handling PASS.
- Runtime mode restored successfully.

**Known limitations:**
- Earlier firmware runs observed a 7 ms Safety interval and a latched deadline fault.
- Root cause of intermittent deadline delay not yet established.
- Worst-case timing, interrupt masking latency and stack watermark not verified.
- Grant Scheduler, RX atomic commit and ESP32 communication not yet integrated.

### M3.3B — STM32 Safe-Start Verification

**Status:** SAFE-START HARDWARE VERIFIED / GRANT-LINK HOST VERIFIED.

**Verified on STM32F407VET6:**
- Runtime mode 0.
- Hardware RNG generated a valid nonzero epoch.
- Safety FSM remained `SF_FAULT_LATCHED`.
- Fault mask remained `SF_FAULT_TRANSPORT | SF_FAULT_GUARD`.
- No Bridge HELLO was received.
- No Grant was offered or transmitted.
- Motor enable and both setpoints remained zero.
- No timing faults observed in the test.

**Not yet verified:**
- PROBE Grant transmitted after a real Bridge HELLO.
- GRANT/REPORT exchange with ESP32.
- End-to-end STOP, timeout and re-arm.
- Worst-case Safety deadline and stack watermark.
- RX atomic motion commit gate.

### M3.3C — Atomic RX Safety Commit & Hardware Safe-Start Verification

**Verification date:** 13/11/2026

**Status:** SOURCE/HOST VERIFIED + SAFE-START HARDWARE VERIFIED.

**Hardware:** STM32F407VET6, USART2 PA2/PA3, no ESP32 peer or motor connected.

**Firmware:** M3.3C Runtime Debug, `STM32_UART_DIAGNOSTIC_MODE=0`, build tag `M3.3C_ATOMIC_INHIBIT_V1`.

**Source/host verification:**
- Atomic RX commit integration implemented using M2 prepare/validate/publish/finish and UART commit gate.
- Safety state preparation is performed outside the interrupt-masked critical section.
- Commit validation checks RX integrity, generation, pending events and timing.
- Internal Safety FSM decisions remain separate from the physical motor-output inhibit.
- M1: 17 host tests PASS.
- M2: 24 host tests PASS.
- M3.1: 5 host tests PASS.
- USART2 and runtime regression tests PASS.
- Grant Link: 18 tests, 36,873 checks PASS.
- Atomic RX: 27 tests, 9,484 checks PASS.
- ASan/UBSan host tests PASS.
- STM32 Runtime/Diagnostic Debug and Release builds PASS according to Codex build report.

**Hardware test A — USART2 RX disconnected:**
- PA2 and PA3 not connected.
- UART HAL error callbacks: 50.
- UART HAL errors: 50.
- Last HAL error: 4 (`HAL_UART_ERROR_FE`).
- UART recoveries: 25.
- RX bytes: 0.
- Commit attempts: 8.
- Commit accepted: 4.
- Commit rejected: 4.
- Last commit reason: `RC_ACCEPTED`.
- No Bridge HELLO or unauthorized Grant observed.
- Safety remained fault-latched and motor outputs remained inhibited.

**Hardware test B — PA2–PA3 loopback:**
- PA2 TX connected directly to PA3 RX on the STM32 board.
- No ESP32 or motor connected.
- UART HAL error callbacks: 0.
- UART HAL errors: 0.
- Last HAL error: 0.
- UART recoveries: 0.
- RX bytes: 0.
- Commit attempts: 0.
- Commit accepted: 0.
- Bridge HELLO received: 0.
- Grant offers: 0.
- Safety state: `SF_FAULT_LATCHED`.
- Active fault mask: 36 (`SF_FAULT_TRANSPORT | SF_FAULT_GUARD`).
- Motor enabled: 0.
- Motor output inhibited: 1.
- Missed Safety deadlines: 0.
- Time faults: 0.

**Assessment:**
- STM32 safe-start invariants PASS.
- No unauthorized Grant or motion observed.
- The disappearance of UART framing errors after connecting PA2–PA3 strongly supports the hypothesis that the disconnected RX line caused the earlier errors.
- The earlier eight commit attempts did not demonstrate unauthorized motion or an atomic-commit failure.
- The exact source of every earlier commit attempt was not independently reconstructed.
- PA2–PA3 loopback is a diagnostic setup, not actual STM32–ESP32 communication.

**Remaining limitations:**
- Positive atomic commit with real ESP32 REPORT not yet verified on hardware.
- STOP, timeout, replay, fault and recovery across real peer communication not yet verified.
- ARM critical-section worst-case execution time and IRQ latency not measured.
- Runtime stack watermark not measured.
- Previously observed intermittent 7 ms Safety interval remains without a confirmed root cause.
- No motor, encoder or physical motion test performed.

## 5. Not Yet Verified

- STM32 ↔ ESP32 Bridge UART communication.
- ESP-NOW communication between the two ESP32 boards.
- Full bidirectional Grant/Epoch behavior across three boards.
- Worst-case UART interrupt latency, PRIMASK duration and critical-section timing on hardware.
- Positive RX atomic commit with a real ESP32 peer.
- ARM/re-arm, STOP, timeout and fault recovery across physical communication links.
- Physical motor PWM, encoder feedback and PI control.
- Odometry, commanded distances and 90-degree turns.
- Independent measuring-wheel mismatch detection.
- Front/rear obstacle monitoring.
- Vietnamese voice recognition, command confirmation and PC integration.
- Final integration, measurement and acceptance testing.

## 6. Technical Decisions

### Confirmed

- STM32F407VET6 is the central controller.
- Two ESP32 boards provide gesture-side and bridge-side communication.
- Bidirectional Grant/Epoch architecture selected.
- M1/M2 portable C libraries reused across firmware targets.
- USART2 PA2/PA3 selected and verified through STM32 loopback.
- Motor output remains disabled during current UART tests.

### Provisional / Awaiting Verification

- Timing thresholds: GRANT 20/80 ms, armed freshness 200 ms, Safety target 5 ms.
- UART gap, TX-drain and RX-backlog thresholds.
- USART2 interrupt priority and final pin-resource allocation.
- Hardware emergency-stop/interlock implementation.
- Motor driver suitability and encoder wiring.
- Mission commands, PC command acknowledgements and safety arbitration.

## 7. Next Task

M4 — ESP32 Bridge UART Bring-up & Protocol Integration.

Primary objectives:

Configure ESP32 Bridge firmware and UART communication with STM32F407.

Implement real Bridge HELLO exchange.

Verify STM32 PROBE Grant transmission after valid Bridge HELLO.

Implement safe Grant reception and REPORT handling according to the confirmed M1/M2 protocol.

Verify UART communication timeout, reset and recovery across physical boards.

Preserve STM32 as the final authority for motion permission.

Keep physical motor outputs inhibited during initial integration.

Hardware available:

1 STM32F407VET6 board.

2 ESP32 boards.

No motor/encoder hardware confirmed available.

Required verification:

ESP32 Bridge firmware build and flash.

ESP32 ↔ STM32 UART physical communication.

Valid protocol frames and transaction diagnostics.

Grant/Epoch matching and freshness checks.

Safe behavior under disconnect, timeout and peer reset.

No unauthorized motion or automatic re-arm.

Pending from M3.3:

Positive atomic commit verification with real peer traffic.

Worst-case Safety deadline, critical-section duration and IRQ latency measurement.

Stack watermark measurement.

Root-cause investigation of the earlier intermittent 7 ms Safety interval.

Next integration stages:

M5 — ESP32 Hand and ESP-NOW communication.

M6 — Three-board Grant/Epoch integration and safety verification.

Do not claim end-to-end communication or physical motor control until verified on real hardware.
## 8. Evidence Rules

- BUILD VERIFIED means successfully compiled for the actual target.
- HARDWARE VERIFIED requires observed behavior on physical hardware.
- HOST VERIFIED does not imply integration success.
- No motor or ESP-NOW tests are considered complete without actual evidence.
- Update milestone status only after verification and retain relevant logs or debugger records.