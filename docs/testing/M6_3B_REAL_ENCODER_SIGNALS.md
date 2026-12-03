# M6.3B — Real encoder signal verification

04/12/2026 · `feature/demo-runtime` · baseline M6.3A
`21130a5d58c25291eb9312ccb6f563320ff030e5`.
**CONDITIONAL HARDWARE PASS — REAL ENCODER SIGNAL VERIFICATION**.
Nguồn bằng chứng: kết quả user xác nhận trong task; Codex không thực hiện hardware.
Không sửa firmware trong checkpoint này.

## Setup user-operated

STM32F407VET6, TB6612FNG Channel A, GA12-N20 encoder AB. Firmware
`M6_Motor_Bench` VM-enabled, LM2596≈5V motor supply. PWM20kHz, duty20%,
pulse100ms là **configured**, không waveform/duration đã đo. MotorB rời.

Encoder VCC3.29V, common GND. C1→analyzer CH1/D0 qua1kΩ series; C2→CH2/D1
qua1kΩ series. Saleae-compatible generic8ch USB analyzer, PulseView1MHz,
20M samples. **C1/C2 rời STM32 PA0/PA1**; không external encoder pull-ups.
Điện trở series không phải pull-up. Không suy ra STM32 đã đếm encoder thật.

## Results confirmed by user

| Quan sát | Kết quả / phạm vi |
|---|---|
| Motor FORWARD / REVERSE | Quay thật hai hướng đối nhau |
| C1/C2 | Nhiều HIGH/LOW transitions trong lúc motor quay, kết thúc stationary |
| Static LOW | Cả hai≈0V |
| Static HIGH | C2 đo3.28V; C1 user xác nhận≈3.3V |
| Analyzer static states | Phù hợp multimeter theo xác nhận user |
| FORWARD capture | Transitions cả hai kênh, final stationary; chưa complete automated decoding |
| REVERSE capture | Quadrature sequence10→00→01→11→10, thứ tự bit C1/C2 |
| REVERSE activity window | Encoder activity≈190ms rồi stationary; **không phải PWM pulse duration** |
| SWD FORWARD trước đó | Sequence4 ack0x00000402, terminal DISABLED/EXPIRED, enabled/running/compare0; HOLD STOP write thành công |

Các quan sát FORWARD/REVERSE sau đó do user xác nhận nhưng **complete terminal
logs chưa cung cấp**. Không gán terminal log trước đó cho mọi lần quay sau.

## Evidence availability và limitations

Đã inspect và archive nguyên bản hai screenshot PulseView từ Pictures/Screenshots:
[overview 00:16:50](evidence/M6_3B_SIGNALS/pulseview_2026-12-04_001650.png) và
[zoom 00:23:04](evidence/M6_3B_SIGNALS/pulseview_2026-12-04_002304.png).
[Manifest](evidence/M6_3B_SIGNALS/manifest.json) giữ original path và SHA256.
Ảnh hiển thị1MHz/20M samples, D0/D1 có transitions và final stationary; zoom
hiển thị sequence10→00→01→11→10 và activity khoảng190ms phù hợp user mô tả.
Ảnh không có direction label/command timestamp liên kết độc lập: quy ước REVERSE
vẫn theo user, không suy phase inversion từ cặp ảnh.

Không tìm thấy raw PulseView captures (`.sr`/`.vcd`/`.sal`) hoặc complete terminal
logs M6.3B trong repository, Downloads/Pictures/Videos/Documents và `/tmp` khi
review: **raw captures/complete terminal logs MISSING**. Không tạo sample data
từ screenshot hoặc dùng M6.3A logs thay thế. ELF hash/flash log phiên này chưa cung cấp.

Chưa xác minh: topology push-pull/open-drain, exact CPR, complete automated
quadrature validation, FORWARD-versus-REVERSE phase-order inversion, real TIM2
counts, actual PWM waveform/exact powered pulse duration, dynamic VM/current,
source overcurrent protection, active-powered STOP, independent E-stop/watchdog.
Battery→switch→LM2596 hiện **chưa có additional overcurrent protection được xác minh**.
Logic analyzer transitions không thay thế đánh giá nguồn và bảo vệ công suất.

## Next stage boundary

M6.3C được user yêu cầu triển khai profile powered motor+real encoder, giữ nguyên
VM-OFF M6.3A và safety contract. Build-time VM permission chỉ trong profile mới;
không flash/ghi hardware/kích motor bởi Codex. Thử powered sau này phải có bảo vệ
nguồn phù hợp trước, boot và stationary check khi VM tháo vật lý. Topology/CPR
vẫn chưa biết: giữ pull-up provisional, không stall detection/PI/RPM/odometry.
Giữ roadmap AS5600/I2C, hai motor và production Grant/Epoch riêng.
