# Một diagnostic RX-only30s — không F-01 tiếp

19/12/2026. Operator đã duyệt **đúng một lượt**. F-01 hardware verification được
hoãn, vẫn INCOMPLETE/NOT VERIFIED; không tiếp tục session09 hoặc mở F-01 session mới.
Không sửa guard/runtime/firmware. VM physically disconnected suốt diagnostic.

## Một command, ba thao tác

1. Ngắt VM vật lý, giữ Hand thả deadman/Neutral trên bàn. Đóng các serial monitor/
   capture cũ. Không bấm EN/RESET/BOOT, không Triple Click, không nghiêng Hand.
2. Chạy một terminal:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/serial_observe_once_20261219_01/run.sh
```

   Nhập `VM OFF` khi được hỏi. Khi thấy **WAIT — đang nhận RX30s**, không gõ hay mở
   console/stty khác. Không cần bấm nút hoặc canh thời gian thủ công.
3. Chờ **ĐÃ THU XONG**, hai cổng đóng tự động. Giữ VM ngắt và gửi đường dẫn evidence
   để review. Nếu lỗi/Ctrl+C: dừng và giữ nguyên; **không chạy lại hoặc reopen**.

Không cần A/B/C, Wi-Fi switching, sudo, microphone hoặc ST-Link. Sai initial VM text
được nhắc lại trong hạn120s trước port access; EOF/timeout không cấp quyền mở cổng.
Normal observation thu RX30s; có worker bound35s kể cả setup/cleanup. Nếu bound,
USB/configuration hoặc close lỗi, actual exit/error được giữ, không gọi là thành công.

## Đúng những gì được thu

- Cùng opener đã review: một descriptor/port,57600→115200,8N1/no flow, DTR/RTS
  requestedfalse, HUPCL-off; không flush/reopen. Hand by-path0:4, Bridge0:2; không
  suy role từ ttyUSB number hoặc USB serial0001 trùng nhau.
- Raw Hand/Bridge .bin và timestamped rx.jsonl, kể cả bytes hỏng/boot fragments.
- Settings trên **chính descriptor đang mở**, định kỳ khoảng5s và lúc kết thúc;
  không tcsetattr giữa RX, không second-open để chạy stty. Requested Python settings,
  kernel flags và validation_error lưu riêng nếu mismatch.
- `fuser -v` chỉ đọc để ghi own PID/other PID định kỳ. Nó không mở serial, không
  kill/disable service; không chứng minh ownership liên tục hoặc actual wire levels.
- Actual exits/close errors, requested30s vs actual receive window và total elapsed,
  source/script/readback-image hash pins. Có raw file hash trong result.json.

Đây là **observation only**: bytes lỗi không bị che, nhưng diagnostic tiếp tục ghi
để so sánh; không có control admission/ready token. `OBSERVATION_COMPLETE_ONLY`/
exit0 chỉ nghĩa thu/đóng hoàn tất, **không firmware/serial/F-01 PASS**, không quyền
movement. Post-admission corruption detection của official runtime giữ nguyên.
Host TX payload=0; không MODE/START/UDP/SWD/flash/reset command. USB open vẫn có
thể đi kèm boot đã quan sát trước đây; requestfalse không phải waveform EN/IO0.
Không làm động tác reset chủ ý để “sửa” log.

## Sau review

Dù đọc sạch hay còn lỗi, không mở extended serial investigation hoặc F-01 campaign.
Ưu tiên assembly/power integration độc lập; rà existing STOP/loss/no-auto-restart,
chỉ minimum missing safety evidence, rồi readiness cho riderless ground/HAND+VOICE.
Powered ground chưa approved tới khi essential STOP/communication/electrical/
mechanical readiness được review đủ; không biến hoãn F-01 thành recovery PASS.
Watchdog/CPU-hang và physical obstacle vẫn deferred như roadmap; OBSTACLE=0.

Preparation mới chỉ có pins/wrappers, không run.once/result/ABORT.9 focused tests
PASS với fake devices/virtual clock; không có hardware execution bởi Codex.
