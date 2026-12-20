# Một lượt VOICE Forward → spoken STOP có passive UDP capture

Operator đã duyệt đúng một lượt. Chuẩn bị offline/mock hoàn tất; **chưa chạy phần cứng**.
Session: `voice_feedback_once_20261220_01`. Giữ firmware Hand diagnostic/RF5 Bridge/
STM32 F-01, STM32_OBSTACLE=0; Voice bốn thread, ASR2s và mọi deadline hiện hữu.
Chỉ thêm trường chẩn đoán TRANSPORT_END, ghép capture/cleanup bên ngoài runtime.
Không F-01, không reset, không chọn mode bằng script, không tự xác nhận/chạy lại.

## Một terminal, một lệnh

1. **VM rời, cutoff OFF.** Kê bánh khỏi sàn, cố định chắc, không người ngồi;
   cutoff trong tầm tay. Giữ nguồn logic/wiring đã dùng thành công. Không mở thêm
   Voice client. Hand thả deadman, Neutral. Nếu chưa ở VOICE, chọn VOICE bằng thao
   tác stationary đã dùng; đây là chuẩn bị, không lặp acceptance Triple Click.
   Dùng giao diện Wi-Fi laptop nối `wheelchair-b-lite` trước khi chạy.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_feedback_once_20261220_01/run.sh
```

2. Nhấn **Enter** ở xác nhận VM rời. Nếu sudo hỏi, nhập mật khẩu laptop; chỉ dùng
   cho passive recorder và cleanup, không chạy toàn launcher bằng sudo. Chờ:
   `[2/4] VERIFIED — actual VOICE ACK +full STOP request/ACK in pcap; powersave OFF`.
   Launcher tự kiểm route/interface thực tế, SSID, profile powersave disabled
   (cả dạng `disable` lẫn `2`), runtime `Power save: off`, quyền capture, file và
   đúng STOP request/ACK hai chiều trong pcap. Capture mở **trước** connectivity
   STOP, khi VM còn rời. ACK phải actual VOICE/STOPPED/IDLE/active0/token rỗng.
   Nếu chưa hiện VERIFIED thì **không nối VM**.

3. Chờ `[3/4] ACTION — READY`. Cutoff vẫn OFF → nối dây VM → bật cutoff. Bánh
   phải đứng yên. Nếu tự quay/giật, cắt và rút VM ngay, Ctrl+C, kết thúc.
   Nói **Forward**, kiểm pending là FORWARD rồi gõ **`/confirm ID` đúng một lần**
   theo ID hiển thị (thường `/confirm 1`). Không nhấn Enter riêng tại cue READY.
   **Vừa thấy bánh quay, nói “Stop” ngay**, không chờ gần motion limit.
   Không nói/xác nhận hướng thứ hai. Nếu pending sai hoặc hết hạn: cắt VM và kết
   thúc; không thử lại movement trong session.

4. Khi `STOP confirmed`, xác nhận trực quan bánh đã dừng trong khi VM còn ON.
   **Cutoff OFF → rút VM → gõ `/quit`**. Launcher đóng capture tự động, lưu exit
   code/provenance thật, cuối cùng nhấn Enter xác nhận VM đã rời. Không cần lệnh
   cleanup terminal khác. Ghi lại hướng quay, có nói Stop lúc ACTIVE không, bánh
   dừng trước hay sau cảnh báo và có dùng keyboard fallback/cutoff không.

**ABORT:** `UNCERTAIN`, feedback silence, LIMIT, lỗi worker/capture/network hoặc
bất kỳ hành vi lạ → **cắt và rút VM ngay**, không chờ cleanup. Launcher báo ABORT
và tự ngắt Voice/recorder; nếu cần dùng Ctrl+C sau khi đã cắt VM. `/stop` chỉ là
fallback, phải ghi đúng nguồn STOP, không thay thế physical cutoff. Không
`/resume`, `/confirm 2`, re-arm hay chạy lại khi marker/ABORT đã tồn tại.

Preflight bị BLOCKED **trước** `run.once`: chưa capture/UDP/mic; có thể sửa kết nối
hoặc powersave bằng thao tác thủ công khi VM rời rồi chạy lại attempt chưa dùng.
Không tự bypass check. Sau `run.once`, bất kỳ lỗi nào cũng tiêu thụ attempt.

## Evidence và giới hạn diễn giải

Thư mục đầy đủ:
`/home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01/docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_feedback_once_20261220_01/`.

- `pins.json`: SHA256 source PC/helper/model/CLI và artifact/readback đã giữ;
  không phải readback mới, không tuyên bố thiết bị vừa được đo lại.
- `network/traffic.pcap`: full payload endpoint UDP8765, timestamp host, filter
  hai chiều riêng 192.168.4.1:8765; không monitor mode, không capture interface khác.
- `network/spec.json`, `process.json`, `tcpdump.stderr.log`, `recorder_events.jsonl`,
  `recorder_end.json`: interface/permission/PID thực, signal cleanup, exit thật,
  drops, completeness. Budget capture độc lập **120s**, tối đa20000packet/64MiB;
  đây không phải thay đổi motion/communication deadline. Timeout vẫn FAIL, exit124
  chỉ được xem intentional khi provenance signal/owned process/timing chứng minh.
- `setup/commands.jsonl`: kết nối và powersave nguyên bản. `network/udp_stop.json`
  và `connectivity_capture.json`: actual receipt + packet proof trước VM.
- `pc/voice_events.jsonl`, `pc/exit.json`: ASR/manual confirm, transport trace và
  `TRANSPORT_END.feedback_clock` (last check, last accepted, gap, report, elapsed).
  `network/clock_anchors.jsonl` kẹp UTC giữa hai monotonic readings để đối chiếu;
  không giả định clock Bridge/STM32 đồng bộ với PC.
- `result.json`, `ABORT.json` nếu có và `inventory.json`: giữ kết quả thật;
  OBSERVATION_COMPLETE vẫn cần review, không tự đồng nghĩa spoken STOP hardware PASS.

Review sau test sẽ tìm **ranh giới lỗi sớm nhất có bằng chứng**: KEEP có rời host
đúng cadence không; feedback có tới interface trước deadline H+148ms không; report/
session/token/epoch có hợp lệ không; PC nhận/admit tới report nào. Packet tới
interface chưa chứng minh userspace đã nhận/xử lý. Không thấy reply tại interface
chưa phân biệt được Bridge không gửi, UART/central hay đường Wi-Fi. Không giả vờ
pcap PC đo được PWM/encoder/central stop tick; nếu thiếu dữ liệu, ghi đúng giới hạn.
Chưa có cơ sở tăng timeout hay sửa firmware. Chưa tuyên bố XSTOP root cause resolved.

## Chuẩn bị phần mềm

10 launcher tests PASS (fake network/process/socket bị chặn), gồm normal, feedback
silence với H/T flush, sai mode/capture/powersave, idle ASR timeout, repeated START,
recorder timeout124, cleanup kill và final EOF. Hai profile tests PASS, gồm giữ
4threads/ASR2s/UDP150ms, từ chối ghi đè event log và31 stale transcript bị từ chối.
File-only pinned-input check và bash syntax PASS. Không hardware/network/mic/ASR
execution, firmware build/flash/reset, commit hoặc push trong chuẩn bị này.
