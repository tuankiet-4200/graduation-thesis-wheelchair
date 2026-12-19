# HAND chưa có COMMAND — ordinary debug, không serial admission

20/12/2026. [Raw review giữ nguyên](evidence/M10_SYSTEM/assembled_hand_debug_review_20261220_01/failed_capture_review.json).
Lượt `assembled_hand_input_20261220_01` vẫn INCOMPLETE/exit1 với lỗi Unterminated
Hand line. Không sửa marker, receipt hoặc script đã chạy.

## Raw nói gì?

16442bytes/993chunks trong0.185382s, không CR/LF, chỉ8giá trị00/0c/70/7c/80/8c/f0/fc;
không CONTROL_INPUT/MPU/boot token đọc được. Không phải chỉ một dòng ASCII bị cắt.
Tốc độ drain vượt lượng1152008N1 có thể truyền trong0.185s, nên backlog/buffering
có đóng góp. Chưa có observation đủ dài để gọi sustained live corruption. Không
suy lỗi firmware, MPU hoặc ESP-NOW từ lỗi USB console này. Modem state6→6 và
kernel115200 ghi nhận, không phải phép đo actual EN/IO0/wire baud.

Helper đã sai ở việc biến parser buffer>16KiB thành abort cho debug không tác
động điều khiển. Lượt mới không có clean-window/line-length acceptance gate:
parser giữ đuôi1024 sau buffer4096 để resync, raw không bỏ byte nào; capture10s
hoàn tất kể cả partial/no-LF/corrupt bytes. EOF/host IO/budget vẫn giữ lỗi thật.
Đây không phải sửa official runtime corruption/admission policy hay motor guard.

## Lệnh một terminal

VM rời vật lý; Hand yên/Neutral, thả deadman. Giữ cấu hình USB Bridge→STM32 và
LM OUT+ rời logic rail như đã xác nhận. Không nhấn/nghiêng/Triple/K0, không mở
console khác hoặc phiên debug đang halt/step MCU.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/assembled_hand_debug_20261220_01/run.sh
```

Một Hand RX10s; existing frozen central snapshots trước/sau. Không console Bridge,
serial TX, mode, START, reset, live flash readback, build hoặc power action. Một
open/close O_RDONLY/1152008N1, không DTR/RTS write/flush/baud-edge. Không bảo đảm
kernel first-open không gây line transition: boot text giữ và không tự gọi là
recovery/root-cause fix. Không reopen/retry loop hoặc serial investigation kéo dài.

## Thêm read-only runtime instrumentation, không phụ thuộc console Hand

Đọc544byte RAM qua HOTPLUG trước/sau: `status_at`, `tx_busy`, `huart2.gState`,
TxXferCount/Size/ErrorCode, `g_icr_stm32.last_packet`, tick/publication và tx_frame.
Offset/size lấy **offline từ đúng ELF đang deployed**, SHA256 đã khớp; không GDB
connect target, không compile. [Layout/provenance](evidence/M10_SYSTEM/assembled_hand_debug_review_20261220_01/ram_layout.json).
Thêm RAM reads chỉ -r32, không peripheral DR hoặc thanh ghi thay đổi khi đọc.
Existing snapshot protocol vẫn chỉ ghi diagnostic request word.

| Kết quả | Ý nghĩa hợp lệ |
|---|---|
| status_at không tiến, tick tiến và TX busy/HALBUSY_TX không kết thúc | STM32 STATUS TX path là blocker cụ thể cần xem tiếp; không đổ cho calibration |
| status_at tiến, HALREADY/remaining0 được thấy | Scheduler/HAL TX có progress; chưa chứng minh tín hiệu vật lý PA2 hoặc Bridge RX |
| last_packet type1/source2 | Frame cuối đọc được là HELLO từ Bridge; cùng last_hand0 hỗ trợ chưa có forward Hand COMMAND, không khẳng định mọi frame đều HELLO |
| Hand cal0/input invalid | Input/calibration là first visible blocker; không đổi firmware/timing trước khi xem reason/sample progression |
| Hand cal1/Neutral/raw1 nhưng whyRF_HOLD | Radio health hoặc challenge chưa fresh. Kiểm tiếp đúng STM32 PA2→BridgeGPIO16/STATUS/RF path theo RAM; UART RX tại STM32 không chứng minh chiều ngược |
| Hand WAIT_PRESS/q1 nhưng central vẫn last_hand0 | Input qualification đã có; còn reverseRF/Bridge report admission/forwarding, không phải PWM |
| Late nontext vẫn có sau2s đến cuối capture | Console không chỉ có initial partial line; không tự suy communication-control failure từ console |
| Late log đọc được hoặc không có thêm RX | Phân biệt clean live stream với initial backlog; không gán nguyên nhân trước đó đã được sửa |

Live RAM không freeze cùng snapshot; dùng progress giữa hai lần làm chứng cứ,
không trừ clock PC với tick hoặc gọi một busy sample là stalled. Raw/runtime logs
và full result/inventory ở session mới. Nếu Hand vẫn unreadable, không thêm một
serial campaign khác: dùng kết quả STM32 TX và check vật lý đúng nhánh còn thiếu.
Hiện vẫn chưa đủ chứng cứ cho một root cause duy nhất của missing Hand COMMAND.
Không VM-ON để thử vận may; không F-01 hoặc thay firmware khi chưa có defect.

4 focused fake-device checks PASS: partial→readable, replay đúng16442bytes lỗi→
readable, sustained patterned nontext vẫn thu đủ10s/raw nguyên, RAM decoder đúng
ELF unaligned byte/halfword offsets. Không device execution bởi Codex. Chưa có
hardware/current input/ground PASS mới.
