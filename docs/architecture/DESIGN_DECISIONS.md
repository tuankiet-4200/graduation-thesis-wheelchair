# Quyết định thiết kế hiện hành

Ngày cập nhật: 04/12/2026. Phạm vi: mô hình xe lăn, không chở người.

## DR-2026-12-04 — Hai encoder dẫn động và Motion Fault Monitor

**Trạng thái: CURRENT.** Đây là kiến trúc triển khai hiện hành.

Phương án triển khai được điều chỉnh theo hướng sử dụng hai encoder tích hợp
trên động cơ dẫn động để điều khiển tốc độ, ước lượng chuyển động và giám sát
lỗi. Bánh đo độc lập được chuyển thành bánh đỡ thụ động nhằm giảm độ phức tạp
cơ khí, đơn giản hóa quá trình hiệu chuẩn và nâng cao tính khả thi khi triển
khai mô hình.

- Bỏ chức năng đo độc lập, AS5600, nam châm, gá cảm biến, cơ cấu ép/tiếp xúc và
  phụ kiện I2C chỉ phục vụ nhánh đó. Không thêm cảm biến thay thế phép đo độc lập.
- Giữ hai GA12-N20/encoder, TB6612FNG, TIM4 PWM, TIM2 A, TIM3 B, passive caster,
  giám sát vật cản trước/sau và hệ thống truyền thông hiện có.
- Phản hồi encoder phục vụ calibration → speed estimation → hai PI → differential
  drive và wheel odometry; Motion Fault Monitor báo lỗi vào Safety FSM hiện có.
- Giữ authority STM32, Grant/Epoch hai chiều, Command Manager, Grant Engine,
  HAND/VOICE exclusive mode, STOP priority, timeout, safe boot, inhibit và fault
  recovery không tự chạy lại. Không thay đổi protocol hoặc source-protection gate.
- Giữ Voice English only, tiến/lùi continuous, không tham số mét; quay trái/phải
  theo góc mặc định90°, xác nhận chuyển động trong10s, STOP ngay không xác nhận.

Lý do kỹ thuật: giảm cơ cấu tiếp xúc mặt đường, tải tích hợp cảm biến và hiệu
chuẩn; sử dụng acquisition dual encoder đã có, ưu tiên hoàn thiện mô hình và
kiểm thử hệ thống theo chiến lược demo-first, optimize later.

Giới hạn: wheel odometry chỉ ước lượng từ bánh dẫn động. Hai encoder không tạo
phép đo thân xe độc lập và không bảo đảm phát hiện wheel slip. Zero counts không
phân biệt chắc chắn motor kẹt, thiếu nguồn hay encoder mất tín hiệu. Ngưỡng Motion
Fault Monitor cần dữ liệu thực nghiệm; tên fault dự kiến chưa phải enum firmware.
M7–M10 là kế hoạch, chưa triển khai hoặc kiểm chứng.

## Quyết định bị thay thế và nguồn tài liệu

| Nội dung | Trạng thái hiện hành |
|---|---|
| Bánh đo/AS5600, nhánh I2C riêng và independent measuring-wheel discrepancy detection | **SUPERSEDED** bởi DR-2026-12-04; chức năng loại khỏi thiết kế hiện hành |
| I2C cho IMU hoặc cảm biến khác | Giữ; không xóa bus hoặc đổi GPIO trong lần cập nhật này |
| Voice tiếng Việt và sáu khoảng cách trong bản yêu cầu dẫn lại ở Task01 | Lưu nguyên mô tả yêu cầu gốc; thiết kế Voice hiện hành dùng English/continuous/angle, đối chiếu phạm vi riêng |
| M1–M6.4B và archive kiểm thử | Giữ nguyên kết quả, hash, acceptance và giới hạn tại thời điểm checkpoint |
| Nhãn M6 cũ trong Task01 / audit02–03/12 | Nhãn lịch sử; roadmap kỹ thuật hiện hành dùng M6.4C→M7.1–M7.4→M8→M9→M10, không quy đổi thành tuần |

Nguồn cho thiết kế hiện hành:

- [PROJECT_STATUS](../../PROJECT_STATUS.md): trạng thái, checkpoint và blockers.
- [SYSTEM_ARCHITECTURE](SYSTEM_ARCHITECTURE.md): phần kiến trúc hiện hành đầu tài liệu.
- [Roadmap](IMPLEMENTATION_ROADMAP.md): mốc kỹ thuật và đầu ra kiểm chứng.
- [Hardware/BOM/purchase list](../hardware/CURRENT_HARDWARE_BOM.md).
- [Traceability](../testing/REVIEW_CHANGELOG.md#current-design-traceability): khác biệt
  chức năng so với bảng yêu cầu Task01; không sửa Phiếu gốc.
- [Protocol](../protocols/PROTOCOL_DESIGN.md), [Voice UDP](../protocols/VOICE_UDP_V5_2.md)
  và [Safety FSM](SAFETY_STATE_MACHINE.md): giữ hợp đồng và kiến trúc tương ứng.

Phần lịch sử Task01 trong architecture/test plan/changelog và các báo cáo M6
vẫn giữ nội dung nguyên gốc. Mọi chỉ dẫn giữ bánh đo/AS5600 tại các checkpoint
trước đây là lịch sử, không phải yêu cầu mua hoặc triển khai hiện hành.
