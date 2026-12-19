# M10 — chuẩn bị demo chạy nền, không người ngồi

**DRAFT, CHƯA ĐƯỢC PHÉP CẤP VM/CHẠY NỀN.** Không dùng F-01 session08 hoặc các
campaign bench ABORT cho ground. File này chuẩn bị thao tác, không cấp approval.
Firmware hiện tại đã có đủ primitives cho demo: HAND/VOICE4 hướng, STOP, manual
confirmation, stationary Triple, turn COMPLETED. Chưa có defect buộc sửa code,
đổi PI, tăng PWM/timing hoặc rebuild. Ground traction/startup có thể khác bench;
ếu fault thật thì cắt VM, giữ first cause để review, không bỏ Monitor cho xe chạy.

## Điều kiện trước một session được duyệt

F-01 hardware recovery hoãn/chưa verified theo operator19December, không mở lại
campaign. [Essential system](M10_MINIMUM_SYSTEM_COVERAGE.md)/XSTOP đủ scope;
[điện/cơ](../hardware/M10_PHYSICAL_INTEGRATION_CHECKLIST_VI.md) đã kiểm; VM-off fresh
mode/telemetry admission. Sau đó xin approval riêng cho powered idle và clear-floor
riderless sequence. Chọn vùng trống đủ đường dừng/quay, không người/vật cản trong
quỹ đạo; cutoff độc lập luôn với được. Chưa có obstacle protection hoặc CPU-hang
watchdog. Không lấy tài liệu này làm ground admission PASS.

Giữ guards hiện tại; không cần flash/readback hoặc lặp unloaded directions chỉ
để lấy campaign sạch. Mọi planned START count tính từ baseline; lỗi đầu tiên dừng,
không tự retry/re-arm, không phát thêm movement để hoàn thành bảng.

## Một trình tự thực dụng đề nghị:8 movement START tối đa

| Thứ tự | Operator | Expected behavior/evidence |
|---|---|---|
| Setup | VM OFF, Hand thả/Neutral; actual HAND ACK, output-off gate; chỉ nối VM sau cue powered-idle được duyệt | Không twitch, STBY/PWM đúng trạng thái, rail/cutoff sẵn sàng;0START |
| HAND Forward | Fresh release/Neutral/press, nghiêng Forward; đi đoạn ngắn đã chọn, thả deadman | Forward đúng, release STOP; không tự chạy lại |
| HAND Backward | Sau settled, thao tác mới độc lập; dừng bằng release | Backward đúng và off tail |
| HAND Left/Right | Từng lệnh mới sau settled, giữ deadman cho turn COMPLETED rồi thả | Logical targets R+/L− cho Left, R−/L+ cho Right; actual90° được đo ngoài, không suy từ COMPLETED |
| HAND→VOICE | Hand stationary/Neutral, deadman thả; nếu PC đã mở thì /pause. Triple tự nhiên khi đủ điều kiện, chờ actual VOICE ACK +settled; /resume | Không START khi switch; không confirm một pending cũ |
| VOICE Forward/Backward | Mỗi lần nói một hướng; chỉ khi đúng pending mới `/confirm N` theo số đang hiển thị. Nói Stop ngay sau đoạn ngắn cần đo | Actual ACCEPTED/ACTIVE rồi speech-triggered STOPPED; phân biệt keyboard /stop, LIMIT, expiry, shutdown |
| VOICE Left/Right | Từng pending/confirmation riêng, chờ COMPLETED và settled trước hướng kế | Có cùng capture/ASR process; không dùng push-to-talk/text để chứng minh active spoken STOP |
| VOICE→HAND/finish | /pause, settled; Hand Neutral và Triple, chờ actual HAND ACK. Không thêm movement. /quit khi off, ngắt VM, ghi receipt rồi đóng capture | Cả hai mode đã dùng trong cùng demo;0START trong hai transition; không biến /quit cleanup thành spoken STOP |

HAND có cap30s, VOICE4s; continuous ở đây là duy trì command trong cap, không vô hạn.
Turn90° dùng odometry/COMPLETED, không dùng timer200ms để đo góc. Neutral/clearance/
mode ACK không tự cấp phép chạy: fresh input/confirm luôn cần. Không đổi mode khi
ACTIVE; active-switch verification nằm ngoài scope prototype hiện tại.

## Reuse PC V3 — không cần code mới

Dùng **persistent** `--interactive-mic`, không `--keyboard-stop-only`, không `--mic`
push-to-talk, không text thay microphone. Flag `--vmoff-check`/`--pulse-keeps` không
được dùng cho ground. Supervisor của session được duyệt phải dùng đúng planned
8START/settled gates, không copy one-START F-01 guard hoặc fixed-budget campaign cũ.
M10.1 event/recorder helpers đã corrected; không lấy recorder cũ exit124 làm PASS.
Không để typing/boot logs che cue; pause trước handing glove/đổi mode.

CLI PC đã có sẵn, template **chỉ phần PC** cho một session sau khi approved:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
source tools/voice/demo.env
# APPROVED_SESSION_DIR phải là thư mục bằng chứng mới của session đã được duyệt.
# Đây không thay thế identity/telemetry/powered-idle admission hoặc motor cutoff.
PYTHONPATH="$PWD/tools/voice" /home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u -m voice_control \
  --interactive-mic --model "$VOICE_MODEL" --whisper-cli "$VOICE_WHISPER_CLI" \
  --console human --event-log "${APPROVED_SESSION_DIR:?Cần thư mục session đã được duyệt}/voice_events.jsonl" \
  --udp 192.168.4.1:8765 --device-profile B_LITE_DEVICE --udp-timeout 0.15
```

Template không được chạy trước readiness/approval; không tự định nghĩa session rồi
cấp VM. Event log là file mới, không tee; full JSON trong file, màn hình human.
F-01 đang hoãn; không chạy launcher08 hoặc mở session mới từ template này.

## Đo gộp vào các lượt trên, không thêm campaign

Đặt marker thân xe và reference line trên sàn; chụp/video cố định có ruler/thước góc,
nhìn rõ marker ban đầu/cuối sau settling. Với Left/Right ghi góc signed thực theo
quy ước CCW+, CW−; target±90°, error=actual−target. Ghi drift tâm và điều kiện sàn.
Không dùng count encoder để làm “ground truth” cho chính odometry.

Đo đoạn thẳng bằng thước + hai frame cùng video: tốc độ trung bình `distance_m /
(t_end−t_start)`. Không chọn đoạn quá ngắn so với độ phân giải thước/video; ghi vị
trí mốc, frame/fps và uncertainty thực. Có thể dùng cùng các lượt Forward/Backward.
Ground speed không được gán bằng target30RPM;0.043m×π×30/60≈0.0675m/s chỉ danh định.

STOP: chỉ nếu video/audio cùng nguồn bắt rõ release/nóiStop và xe đứng mới tính
physical delay/stop distance. UDP RTT khác mouth-to-wheel latency; không trừ PC UTC
với STM32tick. Ghi cause actual; LIMIT/expiry/fault không phải explicit spoken STOP.
Tolerance/tiêu chí góc theo yêu cầu đề tài/decision được duyệt, không invent PASS band.
[CSV trống](templates/m10_physical/motion_measurements.csv) và
[angle sheet](templates/m10_physical/turn_measurements.csv); điền sau mỗi lượt khi off,
không bắt gõ lúc đang giữ glove. Mẫu không chứa số đo giả.

Nếu sensor/worker/transport chưa READY hoặc central từ chối: không confirm. Khi có
hành vi khác dự kiến cắt VM, release, giữ evidence; không tự chỉnh firmware hay chạy
thêm. Launcher chung cho session ground chỉ chốt sau essential-system/readiness review;
existing runtime đã đủ, không chờ một subsystem điều khiển mới.
