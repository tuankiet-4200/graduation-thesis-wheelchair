# Graduation Thesis — STM32F407 Wheelchair Model

## Project

Thiết kế mô hình xe lăn điều khiển bằng cử chỉ tay và
giọng nói trên STM32F407, tích hợp giám sát và xử lý lỗi.

## Hardware

- STM32F407VET6: central controller, motion authority cuối cùng.
- ESP32 Hand ↔ ESP-NOW ↔ ESP32 Bridge ↔ UART ↔ STM32; PC Voice qua Wi-Fi/UDP.
- Hai GA12-N20 có encoder, TB6612FNG, TIM4 dual PWM, TIM2 encoder A/TIM3 encoder B.
- Passive caster/support wheel, giám sát vật cản trước/sau trong kiến trúc đích.

Thiết kế hiện hành04/12/2026 sử dụng hai encoder dẫn động cho điều khiển tốc độ,
ước lượng chuyển động và Motion Fault Monitor. Bỏ bánh đo độc lập, AS5600 và
nhánh I2C/phụ kiện riêng; giữ I2C cho IMU/cảm biến khác. Wheel odometry không là
phép đo thân xe độc lập hoặc independent wheel-slip detection.

Giữ Grant/Epoch, Command Manager, Safety FSM, STOP priority, timeout, safe boot,
motor inhibition và HAND/VOICE exclusive mode. Voice giữ English only, tiến/lùi
continuous, không tham số mét, quay theo góc mặc định90°, xác nhận chuyển động
trong10s; STOP ngay không xác nhận. Không thay đổi module/protocol Voice hiện có.

## Firmware

- firmware/stm32_controller
- firmware/esp32_hand
- firmware/esp32_bridge

## Current Status

M6.4B hoàn thành với **CONDITIONAL HARDWARE PASS — VM-OFF Dual Motor Commands +
Independent Simulated Quadrature Encoders**, commit
`fc871e9711a0fcc9b247953cded885fa5541fed0`.
M6.4C **Conditional Hardware PASS**07/12: powered dual bench và real encoder
feedback theo các phase; A-only trước khi B nối TIM3, sáu tổ hợp sau dùng cả hai
encoder. Không phải active-motion STOP hoặc full chassis acceptance. Next planned:
M7.1 Encoder Calibration & Speed Estimation; không triển khai trong checkpoint.
M7.1A **Conditional Hardware PASS**: single-motor bench, A active STOP và visual
CPR corroboration; nominal1400 A/B, chưa precision calibration. A RIGHT/B LEFT,
normalization command/encoder−1/+1 được ghi cho tích hợp sau, không đổi electrical
semantics. Next planned M7.1B Encoder Speed Estimation; chưa triển khai, chưa
full vehicle motion/speed-control acceptance.

- [Project status và checkpoint](PROJECT_STATUS.md).
- [Kiến trúc hiện hành](docs/architecture/SYSTEM_ARCHITECTURE.md).
- [Design decisions / superseded scope](docs/architecture/DESIGN_DECISIONS.md).
- [Roadmap M6.4C–M10](docs/architecture/IMPLEMENTATION_ROADMAP.md).
- [Hardware, BOM và purchase list](docs/hardware/CURRENT_HARDWARE_BOM.md).
- [M7.1A calibration bench](docs/testing/M7_1A_ENCODER_CALIBRATION_BENCH.md).
- [M6.4C checkpoint/evidence](docs/testing/M6_4C_DUAL_MOTOR_ENCODER_POWERED.md).
- [M6.4C dated progress](docs/testing/M6_4C_POWERED_DUAL_PROGRESS.md).
- [Requirements comparison](docs/testing/REVIEW_CHANGELOG.md#current-design-traceability).

Tài liệu Task01 và báo cáo M6 cũ giữ làm lịch sử. Các tham chiếu bánh đo/AS5600
trong đó đã superseded đối với triển khai hiện hành; yêu cầu gốc/evidence giữ nguyên.

## Development Tools

- Ubuntu Linux
- STM32CubeIDE
- ESP-IDF
- VS Code + Codex
- Git
