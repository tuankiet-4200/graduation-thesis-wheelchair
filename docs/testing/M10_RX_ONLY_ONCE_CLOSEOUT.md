# M10 — đóng lượt RX-only duy nhất, chuyển sang lắp ráp

19/12/2026. Offline review, không device access, không test lại. Raw session giữ
nguyên tại `evidence/B_LITE/hardware/m10_rf5/serial_observe_once_20261219_01/`.
[Hash inventory và phân tích](evidence/M10_SYSTEM/rx_observation_closeout_20261219_01/review.json).

## Kết quả thực

Raw verdict **OBSERVATION_COMPLETE_ONLY**, exit0,30.010613s RX,30.197085s tổng;
hai cổng close thành công, hostTX=0, mỗi port mở một lần, không readiness/F-01.
Cả10 hash trong result.json khớp; raw tái dựng từ rx.jsonl khớp cả hai .bin.
Inventory mới giữ cả SHA256 của result.json, không chỉnh receipts gốc.

| Port | Dữ liệu | Kết luận có bằng chứng |
|---|---|---|
| Hand, by-path0:4→ttyUSB0 |28002bytes,121nontext trong đúng chunk đầu191bytes, receipt≈1.17ms sau open; sau đó text đọc được |59 complete CONTROL_INPUT samples,56 calibrated Neutral/OK/need_neutral0; first receipt≈2.212s, last≈29.708s sau open. Initial bad-prefix có tái diễn; không tái diễn dạng hỏng kéo dài sau5s như session09 |
| Bridge, by-path0:2→ttyUSB1 |4805bytes,0nontext; readable boot/RF ready/SoftAP/UDP listener log |Không thấy corruption. RX chỉ đến≈0.774s sau open rồi im lặng; không suy thành30s feedback/link/central health PASS |

Mỗi role có một readable `POWERON_RESET`/ROM boot record; không thấy boot marker
thứ hai trong capture. Không có waveform EN/IO0 hoặc power measurement nên không
gán nguyên nhân reset hay coi receive timestamp là thời điểm reset vật lý.
Boot MAC Hand38:18:2b:2e:e9:d4/Bridge38:3e:51:cb:11:dc đúng role đã retained;
không làm lại deployment/readback hoặc suy flash SHA256 từ log boot.

## Settings / ownership

-7 snapshots/port tại khoảng0/5/10/15/20/25/30s: Python và kernel nhất quán115200,
  8N1/no flow, không validation error hoặc thay đổi kernel flags; DTR/RTS requested
  false, exclusive true. Connection record đúng single descriptor57600→115200,
 0flush/0TX. Không có evidence midstream đổi baud/framing trong các mẫu.
-14 fuser snapshots chỉ thấy ownPID14012, không otherPID; pre-open fuser exit1
  (không process theo preflight). Không thấy competing owner tại các thời điểm đo.
  Sampling không chứng minh exclusivity liên tục hoặc loại trừ tác động USB/driver.
-Requested DTR/RTS và termios không đo đường EN/IO0, actual wire baud hoặc USB noise.
  Không xác định được root cause session09; không gọi opener hiện tại là đã sửa
  recurring corruption. Không có căn cứ đổi firmware hoặc tăng timeout.

## Đóng scope, không campaign tiếp

Lượt observation hoàn tất; không serial reliability/control admission PASS.
Không lặp diagnostic, không kéo dài điều tra serial, không resume F-01. F-01
hardware recovery vẫn **DEFERRED / INCOMPLETE / NOT VERIFIED**; mọi ABORT lịch sử
và functional PASS đã accepted giữ nguyên. Không có central telemetry/MODE/STOP
transaction ở lượt RX để đóng arbitration hoặc communication-loss safety.

## Chuyển việc ngay

Operator xác nhận19December: **STM32, Bridge, Hand vẫn dùng USB laptop**. Chưa xác
nhận standalone logic supply, wiring motor mới, rail dưới tải hoặc cơ khí hiện tại.
Dùng [checklist lắp ráp](../hardware/M10_PHYSICAL_INTEGRATION_CHECKLIST_VI.md),
không mua/thêm buck hoặc thay GPIO theo BOM cũ. Bước hiện tại chỉ đối chiếu đường
battery/fuse/LM2596/cutoff/VM đang có khi không cấp nguồn; chưa nối VM/chạy motor.

Tái dùng deadman STOP/active spoken STOP và loss evidence có scope cũ; chỉ review
thiếu hụt thiết yếu tại [minimum coverage](M10_MINIMUM_SYSTEM_COVERAGE.md).
M10-XSTOP-ACK-01 và current-path loss/no-restart evidence còn open, không suy từ RX.
Không mở matrix/campaign mới trong review này. Powered ground chưa được duyệt;
chỉ xem xét sau readiness điện/cơ và essential STOP/loss/no-restart đủ bằng chứng.
Obstacle0 và CPU-hang watchdog deferred vẫn là giới hạn, không protection PASS.
