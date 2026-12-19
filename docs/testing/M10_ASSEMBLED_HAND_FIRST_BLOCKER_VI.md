# M10 — mô hình đã lắp: tìm đúng điều kiện đầu chặn HAND

20/12/2026. User báo hai bánh không quay khi thử HAND. **Chưa có current telemetry
hoặc motor-power measurement để gán nguyên nhân.** Không khởi động campaign cũ,
F-01/serial investigation vẫn đóng/hoãn. Không sửa firmware, build, flash/reset.

## Cấu hình hiện tại do operator xác nhận

Bridge dùng USB laptop; STM32 nhận5V/GND từ Bridge, không cắm USB riêng. Hand USB
laptop độc lập; power bank rời. Operator xác nhận LM2596 OUT+ rời hoàn toàn rail5V
logic, không ghép nguồn buck với USB. ST-Link dùng SWD hiện có, không cấp thêm
nguồn target; giữ đúng sense/VTref nếu đã xác minh, không dùng nhầm chân output.
VM vẫn rời vật lý lúc đọc. Chưa suy rail5V/3V3 ổn định từ việc có LED/boot.

## Firmware có HAND sau power-on không?

**Có trong source đúng candidate đang deployed.**
- `firmware/common/icr/icr_lite.c:icr_init` chọn `ICR_HAND`, output inhibited.
- `firmware/esp32_bridge/main/voice_b_lite.c:vbl_init` chọn `ICR_HAND`; build chọn
  app_b_lite.c qua CONFIG_ICR_LITE, không phải legacy app_icr.c.
- Hash ba source liên quan khớp manifest compiled source; bảy retained full-image
  files được kiểm offline, không live readback hoặc gọi build.
- Do đó không cần PC/serial MODE sau boot thật. Mode đã đổi trong boot hiện tại
  hoặc fault đang latched không bị xóa bởi việc không mở console. Không reset để
  phỏng đoán. `diagnostics.selected` là actual current central selection.

HAND cần calibration/Neutral, deadman released rồi fresh press **khi còn Neutral**,
sau đó mới nghiêng; RF/UART/source proof phải fresh và không fault. Nhấn khi đã
nghiêng có thể không đủ qualification. Không thử press/tilt trong lượt snapshot
VM-OFF này: START logic không có encoder có thể chốt Monitor fault. Không tự kết
luận fault4 là wiring/motor hỏng; phải đọc first cause và timeline.

## Một lệnh đọc boot hiện tại

Giữ VM rời, deadman thả, Hand Neutral. Không K0/Triple/nhấn/nghiêng. Đóng phiên
IDE debug đang halt/step MCU và những snapshot writer khác; không cần mở serial
console, Wi-Fi hoặc PC Voice. Dùng ST-Link đã verified, không nối nguồn output.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/assembled_hand_boot_20261220_01/run.sh
```

Tái dùng `m10_rf5_operator.IO.snapshot_reader`:8 paired snapshots/companion,25s
worker bound, ST-Link37FF71064E57343643E71443/HOTPLUG. Chỉ ghi diagnostic request
RAM word; không halt/reset/flash readback/MODE/START/K0/STOP. Log CLI đầy đủ và
snapshot ACK/version/tick kiểm cùng pair. Mode/fault/first cause/targets/PI/PWM/
STBY, received/accepted proof ages và UART/accept/reject deltas vào result.json.
Observation-only exit0 không phải admission/motion PASS. Lỗi giữ actual exit/CLI,
không tự reconnect/retry; không tái dùng marker. Operator gửi result.json trước
bất kỳ phép thử motor nào. Không tạo lại một F-01 hoặc UART stress campaign.

## Đọc điều kiện đầu tiên, xử lý đúng phạm vi

| Current evidence | Bước tiếp theo |
|---|---|
| Snapshot/companion không ACK/version đúng | Giữ VM off; xem chính CLI/target voltage/tick/connection failure. Không flash/readback/reset theo suy đoán |
| initialized0 | Kiểm init/backend/rail và current diagnostics; chưa gán lỗi gesture |
| ICR fault hoặc backend faults | Giữ first cause, monitor/motion origin, START/STOP timestamps. Không K0 hoặc clear fault tự động |
| selected khác1 | Xác minh actual boot/mode history; mode HAND selection chỉ làm sau khi đọc đủ và operator kiểm released/Neutral. Không đoán từ Bridge boot text |
| Không accepted current proof hoặc comm_hold | UART RX/parse/counter và received-vs-accepted ages quyết định cần xem link nào. Không dùng have_rx một mình làm freshness PASS |
| HAND/fault0 + fresh valid released/Neutral reports | End-to-end current input path có evidence; authorized0 khi đang thả là đúng. Bước tiếp theo là electrical/physical motion readiness, không VM-OFF START gây lại Monitor |

Capture này chưa trực tiếp đọc MPU/Hand debug mailbox nên thiếu receipt không phân
biệt ngay calibration với RF/UART/Bridge filtering; chỉ mở đúng evidence còn thiếu
nếu row thực sự đòi hỏi. Không coi central-valid Neutral là đã kiểm cả gesture.
Không có START trong lượt này nên targets/PWM/STBY off là đúng, chưa là actuator
failure. Paired telemetry trong accepted movement chỉ xem sau readiness.

## Sau kết quả — hướng tới chạy thật, không campaign mới

Tái dùng direction/STOP/Triple/Held-source functional closeouts. Nếu logical path
đã sẵn, chỉ kiểm số đo còn thiếu ở cấu hình power mới:5V/3V3 tại STM32 và Bridge,
TB VCC và idle STBY, motor supply polarity/rating/cutoff/common GND. Current12V
winding current/thermal adequacy không được suy từ400mA supplier6V cũ. Raised-wheel
fixture/no rider/cutoff sẵn trước nối VM được duyệt; không phát phép thử powered
chỉ vì source cho biết default HAND. Chọn đúng một thao tác HAND có telemetry nếu
cần để tìm START/output/encoder block thực, giữ STOP/fault/deadlines. Không lặp bench
4hướng chỉ để lấy campaign sạch. Ground vẫn chưa được duyệt.

Khi HAND current setup hoạt động mới chuyển sang V3 persistent microphone và
stationary Triple đã có. Không tuning VAD/PI/transport hoặc redesign arbitration.

Preparation:4 focused mocks với real existing snapshot reader +fake SWD transport
PASS (healthy/fault/mode/companion mismatch, repeated call blocked before IO).
Actual current-boot capture **chưa chạy bởi Codex**, không hardware PASS mới.
