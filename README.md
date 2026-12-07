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
M7.1 **Conditional Hardware PASS**, audit08/12/2026: M7.1A retained, M7.1B host/build,
C-A stationary VM-OFF PASS;12 trial C-B từng motor, active STOP/coasting và final
stationary được kiểm chứng offline từ evidence.1474 originals/85 snapshots được
bảo toàn,28 suites normal/sanitized và17 builds PASS;17 ảnh loadable cũ và4 ELF đã
kiểm thử giữ nguyên. CPR1400/43mm vẫn nominal; chưa độc lập xác minh RPM, power/
latency, PI hoặc ground motion. Trial bị loại/VM-off mâu thuẫn, initialization và
post-termination count reversals chưa rõ nguyên nhân được giữ trong report.
**Next implementation: M7.2 — Dual Motor PI Speed Control**, chưa triển khai.

- [Project status và checkpoint](PROJECT_STATUS.md).
- [Kiến trúc hiện hành](docs/architecture/SYSTEM_ARCHITECTURE.md).
- [Design decisions / superseded scope](docs/architecture/DESIGN_DECISIONS.md).
- [Roadmap M6.4C–M10](docs/architecture/IMPLEMENTATION_ROADMAP.md).
- [Hardware, BOM và purchase list](docs/hardware/CURRENT_HARDWARE_BOM.md).
- [M7.1A calibration bench](docs/testing/M7_1A_ENCODER_CALIBRATION_BENCH.md).
- [M7.1B dual-wheel speed estimation](docs/testing/M7_1B_DUAL_WHEEL_SPEED_ESTIMATION.md).
- [M7.1C-B powered speed bench /C-A evidence](docs/testing/M7_1C_B_POWERED_WHEEL_SPEED_BENCH.md).
- [M7.1 final audit/checkpoint](docs/testing/M7_1_FINAL_AUDIT.md).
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
