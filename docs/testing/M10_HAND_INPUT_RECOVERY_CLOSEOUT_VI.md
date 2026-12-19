# HAND input đã phục hồi sau một lần ngắt/cắm USB

20/12/2026. **Functional input recovery PASS; chưa phải powered motor PASS.**

Evidence gốc: `evidence/B_LITE/hardware/m10_rf5/hand_usb_powercycle_20261220_01/`.
[Review máy đọc được](evidence/M10_SYSTEM/hand_input_recovery_closeout_20261220_01/review.json)
kiểm lại 26 SHA256, hai cặp snapshot/companion và bảy CLI receipts; raw Hand khớp
RX records. Giữ nguyên classification `OBSERVATION_ONLY`, result và mọi capture cũ.

| Nội dung | Kết quả thực |
|---|---|
| Hand USB | Một lần mất/nối lại đúng by-path; thời gian rời 9.024 s |
| Bridge/STM32 | Bridge epoch không đổi; STM32 tick tiến liên tục, không reset bởi helper |
| Central | HAND=1, READY=1, fault=0, accepted_live=1 |
| Hand proof | Accepted 0→372, released=1, VALID flags=1; RX age 6 ms, proof age 36 ms |
| Motor | START/ICR START/generation/STOP delta 0; output inhibited, STBY/CCR=0 |
| Communication | RX +29694 bytes, resync +1; soft/hard/UART/parser/overflow không tăng |

UART=51 và parser=1 là số lịch sử không đổi, không phải lỗi mới của recovery.
Resync +1 đi cùng trở lại source readiness; không có soft expiry mới trong cặp
quan sát. Không sửa các số này thành 0 hoặc thay verdict session trước.

Không có dòng `cal=1` đọc được trong lần này. Calibration thành công được suy từ
source đã triển khai: Hand không thể phát VALID proof khi calibration gate chưa
qua. VALID released/command0 **không tự chứng minh tư thế Neutral vật lý**; tư thế
stationary/Neutral là mô tả operator. Không suy thêm exact calibration timestamp.

Blocker trước là startup calibration đã kết thúc thất bại, không tự chạy lại;
các MPU samples muộn bình thường. Recovery này khôi phục đường Hand→Bridge→central,
không xác định nguyên nhân vật lý của transient calibration ban đầu. Vì trước
ngắt USB chưa có accepted proof, đây không phải test loss/reconnect của một source
đang hợp lệ hoặc đang chạy motor.

## Bước tiếp theo duy nhất

[Một lượt bánh nâng HAND Forward → nhả deadman](M10_ASSEMBLED_HAND_FORWARD_RELEASE_VI.md).
Không lặp calibration, Triple Click, Held-source hay F-01. Deployed Hand diagnostic,
Bridge RF5, STM32 F-01/OBSTACLE=0 và Voice V3 giữ nguyên. Ground chưa được chấp thuận.
