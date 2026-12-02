# GRADUATION THESIS — PROJECT STATUS

**Last updated:** 02/12/2026
**Last confirmed schedule:** Week 10/17 (11/11/2026)  
**Current focus:** Close V5.3.1 observation-only hardware evidence; prepare M6.1
STM32 one-motor bench bring-up (audit/plan complete, motor firmware not implemented).

Checkpoint sources: [V5.3.1 hardware](docs/testing/V5_3_1_DYNAMIC_AP_CHANNEL.md),
[M6 audit and test procedure](docs/hardware/M6_STM32_MOTOR_BRINGUP_AUDIT.md),
[D3.2 three-board mock evidence](tests/demo_runtime/README_D3_2.md).
Later user-confirmed evidence below supersedes older availability/progress claims
in historical architecture and milestone reports; their original measurements remain valid
within their stated scope. The last confirmed schedule above has not been advanced by inference.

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
- 2 GA12-N20 geared DC motors with encoders, nominal 6 V, approximately 300 RPM.
- 2 wheels and mechanical mounting hardware.
- 1 TB6612FNG dual motor driver module.
- LM2596 DC-DC converter.
- Temporary 2S1P Li-ion pack, purchased and received.

**Power measurement confirmed 02/12/2026:** approximately 7 V battery voltage;
6.8 mA through a 1 kΩ resistive load. Light-load measurement only: it does not
establish maximum discharge/BMS current or motor startup/stall compatibility.
Motor, encoder, driver and power path have not yet been integrated/tested together.

### Not yet available or not confirmed

- DSN6000AUD module: receipt not confirmed; do not assume available.
- Cell/BMS specifications, motor startup/stall current, LM2596 loaded output and
  TB6612FNG module current/thermal capability: not verified.
- Independent emergency-stop/interlock, current protection, wiring/accessory
  inventory and final power arrangement: not confirmed.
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
| M4.1 — STM32/Bridge UART | FUNCTIONAL HARDWARE PASS / STABILITY PENDING | HELLO/GRANT(PROBE) evidence in dated progress review; later D3.2 still records errors/recoveries |
| M4.2 / D3.2 — Hand/Bridge/STM32 mock integration | SOURCE/HOST/BUILD VERIFIED; LIMITED HARDWARE COMMUNICATION OBSERVED | Three-board snapshot at 234426 ms; inhibited zero mock outputs; full physical ACK/ARM/RUN recovery not verified |
| M5 / D4.1 — Hand gesture | HARDWARE EVIDENCE RECORDED | MPU6050/calibration and four-way mapping per Hand D4.1 reports; not motion authorization |
| D4.2A-R3 — Hand observation / Bridge isolation | CONDITIONAL HARDWARE PASS | 60-second observation and Hand-disconnect evidence; no STM32 UART forwarding or motor |
| V5.2 — PC UDP inhibited profile | HARDWARE PASS, INHIBITED SCOPE | Prior probe evidence; START/KEEP inhibited, STOP local-only |
| V5.3.1 — Dynamic AP channel + ESP-NOW + UDP | BASIC COEXISTENCE + HAND POWER-DISCONNECT/OBSERVATION RECOVERY HARDWARE PASS | Two real ESP32s on AP channel 4; counter deltas and five probes; UART_FORWARD=0 |
| Three-board full Grant/Epoch safety integration (old M6 label) | INCOMPLETE | Communication observed; complete physical authorization/recovery and motor output not demonstrated |
| M6 motor roadmap — M6.1 one / M6.2 two motors / M6.3 model motion | AUDIT/PLAN ONLY; IMPLEMENTATION PENDING | New motor-roadmap naming per 02/12 request; no physical PWM/motor/encoder result |

## 4. Verified Results

### Latest checkpoints — evidence boundaries, 02/12/2026

- **V5.3.1 built/flashed/tested by user on two real ESP32s:** Hand STA
  `38:18:2B:2E:E9:D4`, Bridge STA `38:3E:51:CB:11:DC`; common AP `FPT Telecom`,
  observed BSSID `20:BE:B4:46:11:59`, channel 4; Hand peer channel 0 follows STA,
  no fixed channel 4/7 peer setting. Bridge UDP port 8765. No Wi-Fi password stored.
- **Basic RF coexistence hardware PASS:** real Hand observation (`NEUTRAL`,
  `status=3`) accepted by Bridge. Within the same test interval, UDP rx/reply
  48/48 → 80/80 and ESP-NOW accepted 1723 → 1852; UDP bad/send errors 0/0.
  Five PC inhibited-probe sessions PASS. Counter window is not a per-probe raw capture.
- **Hand power-disconnect / observation recovery hardware PASS:** Bridge stayed
  running. Before unplug: accepted 5 → 30, available=1, NEUTRAL. Hand USB unplug:
  accepted stopped at 31, seq stayed 604, available=0. Reconnect: accepted resumed
  from 35, sequence restarted/increased in a new Hand session, available returned
  to 1 with fresh observations. No claim about STM32 Grant/Epoch or motor recovery.
- `UART_FORWARD=0` throughout; START/KEEP `INHIBITED`, STOP `LOCAL_ONLY`.
  No STM32 motion authorization or physical actuation demonstrated by V5.3.1.
- **Open RF limitations:** stale increases; available sometimes fluctuates 0/1
  while accepted increases; long-run stability, AP/router reconnect and phone
  hotspot unverified. Repeated/malformed-looking monitor output appeared briefly
  with `--no-reset`, not in the subsequent run without it; unresolved serial/
  monitor observation, not a confirmed firmware defect.
- **Earlier D3.2 hardware snapshot:** three-board UART/Grant traffic observed
  at 234426 ms, zero mock outputs and output inhibit retained. HAL errors 72,
  recoveries 349, backlog events 313: not error-free communication or complete
  physical safety recovery. See linked D3.2 evidence for exact counters/scope.
- **This documentation/audit session:** no RF/STM32 firmware edits, no device
  access/flash. Host protocol, control, stm32_app and demo_runtime suites PASS
  normal + ASan/UBSan. Existing STM32 Demo_Comm and Profile_Os built in an isolated
  copy with 0 errors / 0 warnings; these are mock-runtime builds, not motor builds.
  M6 pin/power/module proposals and all motor hardware tests remain unverified.

The dated M1–M3 sections below preserve historical measurements, not a claim that
every old limitation is still the latest communication checkpoint.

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

- Long-duration/error-free STM32 ↔ Bridge UART operation; functional communication
  has been observed in M4.1/D3.2.
- Long-duration RF stability, AP/router disconnect/reconnect and phone hotspot;
  observation ESP-NOW and basic ESP-NOW + UDP coexistence have hardware evidence.
- Full bidirectional Grant/Epoch behavior across three boards.
- Worst-case UART interrupt latency, PRIMASK duration and critical-section timing on hardware.
- Positive RX atomic commit with a real ESP32 peer.
- ARM/re-arm, STOP, timeout and fault recovery across physical communication links.
- Physical motor PWM, encoder feedback and PI control.
- Odometry, commanded distances and 90-degree turns.
- Independent measuring-wheel mismatch detection.
- Front/rear obstacle monitoring.
- End-to-end Vietnamese voice recognition/command confirmation to authorized
  STM32 motion. PC UDP inhibited-probe communication is verified in its limited scope.
- Final integration, measurement and acceptance testing.

## 6. Technical Decisions

### Confirmed

- STM32F407VET6 is the central controller.
- Two ESP32 boards provide gesture-side and bridge-side communication.
- Bidirectional Grant/Epoch architecture selected.
- M1/M2 portable C libraries reused across firmware targets.
- USART2 PA2/PA3 selected and verified through STM32 loopback.
- Motor output remains disabled during current UART tests.
- Demo-first M6 sequence: one motor forward/reverse/STOP, then two independent
  motors, then model motion. The first bench must be local STM32 and separate
  from ESP32/voice; existing Grant/Epoch and hard output inhibit remain unchanged.

### Provisional / Awaiting Verification

- Timing thresholds: GRANT 20/80 ms, armed freshness 200 ms, Safety target 5 ms.
- UART gap, TX-drain and RX-backlog thresholds.
- USART2 interrupt priority and final pin-resource allocation.
- Hardware emergency-stop/interlock implementation.
- Motor driver suitability and encoder wiring.
- Proposed M6 TIM4_CH1/PD12 PWMA, TIM4_CH2/PD13 future PWMB, PD0/PD1 AIN1/AIN2,
  PD2 STBY and PD3/PD4 future BIN1/BIN2: audit proposals only, not approved or wired.
- Battery → protected/disconnectable LM2596 → VM around 5 V initially, VCC 3.3 V
  and common GND: proposal pending loaded voltage/current and physical checks.
- Mission commands, PC command acknowledgements and safety arbitration.

## 7. Next Task

**M6.1 — Implement a separate STM32 one-motor bench profile and minimal TB6612FNG
safe-init/PWM/STOP module**, following the [M6 audit](docs/hardware/M6_STM32_MOTOR_BRINGUP_AUDIT.md).

First verify the proposed header pins and a real local operator input. Keep VM
disconnected for output validation; enable motor power only after the power/current/
protection checks pass. No automatic flash or device-state changes.

The audit proposes TIM4 at the existing 16 MHz APB1 clock, without changing SWD,
USART2 PA2/PA3, LED PA5, SysTick or M1–M4.2 authority semantics. No motor code or
new pin/timer configuration has been implemented yet. Existing Mock Motor remains
inhibited; do not release its one-way inhibit to make the bench run.

Remaining physical checks: exact board/module wiring, motor and battery/BMS current
specifications, LM2596 output under load, default STBY, current protection and a
manual VM disconnect. DSN6000AUD is not assumed available. Encoder, PI, odometry,
Bridge motor commands and full three-board authorization remain later work.

RF stale/availability/serial observations are recorded limitations; this checkpoint
does not start RF optimization or require it before signal-only M6.1 preparation.

## 8. Evidence Rules

- BUILD VERIFIED means successfully compiled for the actual target.
- HARDWARE VERIFIED requires observed behavior on physical hardware.
- HOST VERIFIED does not imply integration success.
- No motor or ESP-NOW tests are considered complete without actual evidence.
- Update milestone status only after verification and retain relevant logs or debugger records.
