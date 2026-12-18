# M10.3 — phần mềm giữ lại, việc còn thiếu khi có cảm biến

**SOFTWARE-VERIFIED / PENDING PHYSICAL SENSOR VERIFICATION.** Không active trong
firmware đã deploy: STM32_OBSTACLE=0. Sensors không chặn lắp ráp/chạy cơ bản.
[Candidate checkpoint bdb5903b](M10_3_OBSTACLE_SOFTWARE_CLOSEOUT.md),
[thiết kế chi tiết](M10_OBSTACLE_INTEGRATION_PLAN.md).

## Review offline hiện tại

Bốn subtree ObstacleAcquisition/ObstacleIntegration/ObstacleMonitor/SensorMeasurement
không đổi từ bdb5903b. Retained native/sanitizer receipt log hashes đã đối chiếu;
không chạy lại mọi acquisition/platform test. Một fresh host compile/run với
current shared ICR/B2/F-01 và obstacle_owner PASS5 cases/3976 checks, IO mô hình.
Không target build, không chứng minh HAL/sensor real-time/RF5 radio hardware.
Không phát hiện defect cụ thể hoặc missing driver bắt buộc phải sửa ngay.

| Đã implement/reusable | Còn phụ thuộc vật lý/quyết định |
|---|---|
| Two-XSHUT boot,0x29→front0x30/rear0x31, identity/SPAD/tuning/VHV/phase, scheduled ranging/result/interrupt-clear | Actual module regulator/level-shift/pull-ups, board loads, chất lượng raw status/range và calibration thực |
| HAL I2C memory-IT100kHz, bounded transaction/init/range budgets; không busy-wait | Timing/IRQ/service thực và recovery sau NACK/BUSY/STOP trên bus thật |
| Measurement IDs/ages/invalid handling, hysteresis, direction mask, actual central admission/PWM restriction, STOP/revoke/no-auto-restart | Ngưỡng block/clear/stale chọn theo số đo, vị trí/góc sensor/body offset và detection/stop delay thực |
| FAIL_CLOSED default; DEMO_DEGRADED chỉ chọn explicit; healthy peer vẫn bảo vệ | Chốt policy được duyệt riêng khi build; không mặc định enable degraded vì thiếu module |
| Read error/stale không thành CLEAR; fresh valid có thể phục hồi monitoring | Mất nguồn/address: explicit qualified-off re-enumeration API đã có; **chưa có operator command binding được chọn**. Chọn invocation tối thiểu lúc bring-up, không thêm opcode/SWD-call tùy tiện bây giờ |

M8 pure validator/monitor không phải mock acquisition deployed. Candidate M10.3 đã
có physical acquisition code, nhưng **mọi range trong host tests là fixture**; chưa
có physical range dataset. Full ST sigma/DMax/cover-window calibration không nằm
trong minimal driver và không được quảng cáo đã làm.

## Checklist tương lai, giữ riêng khỏi firmware ground hiện tại

1. Có hai module mới xác định mặt PCB/IC/regulator/shifter. Kiểm pins và rail/pull-ups
   thực; không suy module cùng tên tương đương điện hoặc tăng VCC để thử.
2. Dành PB8/PB9 I2C1AF4 và PC4/PC5 XSHUT open-drain LOW/release; kiểm nRF/TFT/PEN/R17
   trên đúng board. Không xung đột UART/encoder/PWM/SWD/K0. Chưa nối GPIO1.
3. Cấp logic hợp lệ từng module riêng, đo rail/IO; một sensor tại0x29, rồi XSHUT pair
   enumerate0x30/0x31. Không gọi địa chỉ HAL shifted là địa chỉ7bit mới.
4. Review actual status/model/revision/range at known distances, hai hướng, ánh sáng/
   mặt phản xạ. Thu ít điểm đủ chọn block/clear/freshness;100/150mm/500ms cũ là fixture,
   không live defaults. Ghi vị trí bumper/chiều cao/beam, hysteresis và stale behavior.
5. Chỉ sau quyết định electrical/config +approval mới build/deploy obstacle candidate
   riêng, VM-OFF first. Check timeout/absence/failure/clear/recovery và no restart.
6. Powered obstacle STOP sau approval riêng: front restrict Forward, rear Backward;
   pivots allowed theo approved policy, **không có swept-side/corner coverage**.
   STOP latch/global output-off/stationary proof vẫn ưu tiên. Có cả hai near thì F/B
   bị chặn nhưng pivots có thể eligible; sensor không tự cấp authority/auto-avoidance.

Nếu explicit DEMO_DEGRADED được chọn, sensor unavailable vẫn UNKNOWN/FAULT, không CLEAR;
hai sensor unavailable có thể không hạn chế hướng nào. Đây là limitation giám sát
riderless, không collision safety. Không đổi deployed OBSTACLE0 trong task này.
