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
| M3.3C — Atomic Safety Commit | NOT STARTED | Pending |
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

## 5. Not Yet Verified

- STM32 ↔ ESP32 Bridge UART communication.
- ESP-NOW communication between the two ESP32 boards.
- Full bidirectional Grant/Epoch behavior across three boards.
- UART overrun, RX overflow, abort/recovery and worst-case interrupt latency on hardware.
- STM32 RNG initialization and real epoch generation.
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

M3.3 — STM32 Grant/Epoch Safety Runtime.

Integrate RNG, runtime scheduler, RX atomic commit gate,
timeout handling and Mock Motor safety control.

Then proceed to:

**M3.3 — STM32 Grant/Epoch Safety Runtime**, including RNG, scheduler, RX commit gate and fault handling.

ESP32 Bridge preparation may proceed in parallel when dependencies are confirmed.

## 8. Evidence Rules

- BUILD VERIFIED means successfully compiled for the actual target.
- HARDWARE VERIFIED requires observed behavior on physical hardware.
- HOST VERIFIED does not imply integration success.
- No motor or ESP-NOW tests are considered complete without actual evidence.
- Update milestone status only after verification and retain relevant logs or debugger records.