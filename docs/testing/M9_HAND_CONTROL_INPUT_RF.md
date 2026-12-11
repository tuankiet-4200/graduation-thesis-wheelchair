# M9 — Hand control input và RF profiles

**Follow-up:** physical GPIO27 input và K0/PE4 ACK đã được triển khai trong các
profile/build riêng; xem [M9 Physical Input / ACK](M9_PHYSICAL_INPUT_ACK.md).
Nội dung bên dưới giữ phạm vi checkpoint input/RF ban đầu, khi operator chưa
chốt binding. Evidence và artifacts của checkpoint đó không bị ghi đè.

10/12/2026 · nhánh `feature/demo-runtime`, base
`9cb448cf9207a9c22be73265051849882dacc8c2`.
**IMPLEMENTED / HOST TESTED / BUILT. NOT FLASHED / NOT HARDWARE TESTED.**

## A. Phạm vi và nguồn hiện hành

M9 vẫn là **Full System Integration** theo
[roadmap](../architecture/IMPLEMENTATION_ROADMAP.md#m9--full-system-integration).
“Hand control input and RF path” là working task nội bộ, không thêm số milestone.
Task này nối gesture thật vào Hand Policy và tạo cặp control profiles; không nối
STM32 communication runtime sang M7 Motion/Motor, không Voice/obstacle integration.

Đối chiếu AGENTS, PROJECT_STATUS, roadmap, SYSTEM_ARCHITECTURE, REVIEW_CHANGELOG,
[protocol](../protocols/PROTOCOL_DESIGN.md),
[Safety FSM](../architecture/SAFETY_STATE_MACHINE.md), Hand D4.1A/B/C,
Bridge M4.1/M4.2B, D3.2, D4.2A-R3/FIX1/FIX2,
[V5.3.1](V5_3_1_DYNAMIC_AP_CHANNEL.md),
[M7.4 closeout](M7_4_MOTION_MONITOR_CLOSEOUT.md),
[M8 closeout](M8_SOFTWARE_FIRST_CLOSEOUT.md) và source/config tương ứng.
Các bảng M7.3/M7.4 PLANNED trong architecture cập nhật08/12 là cũ hơn status và
closeout09–10/12; không dùng chúng để phủ nhận conditional bench checkpoints.
Tương tự, observation recovery V5.3.1 không chứng minh control recovery.

## B–C. Implementation thực tế

| File/module | Thay đổi |
|---|---|
| `esp32_hand/components/hand_control_input/` | Adapter C thuần, typed snapshot, sample/Grant/generation barriers, mapping tường minh, input operator tách riêng |
| `esp32_hand/components/mpu6050/{mpu6050_idf.c,CMakeLists.txt}` | Mailbox static riêng cho control, publisher cùng task sở hữu classifier, consumer nonblocking; invalid publish trước log |
| `esp32_hand/main/{app_main.c,CMakeLists.txt,Kconfig.projbuild}` | Flag opt-in `HAND_CONTROL_GESTURE_INPUT`, hook sau Grant hợp lệ, thay neutral mock chỉ khi flag ON, diagnostics |
| Hand/Bridge `sdkconfig.m9_hand_control` | Cặp profile RF/UART control thống nhất, không AP/UDP/observation |
| `tests/hand_control_input/` | Classifier→adapter→policy và Bridge roundtrip host tests |
| `tools/verify_m9_hand_control.py` | Lệnh tái tạo tests/build, kiểm resolved config/symbols, lưu exit codes, hashes và preservation |

Không sửa codec/parser/CRC/COBS, Hand Policy, Bridge Core, RF callbacks/transport,
STM32, GPIO/clock/interrupt, M7 gains/duty/monitor, M8 cores hoặc observation
profiles. Dependencies được link theo component ESP-IDF; code control chỉ được
gọi trong profile opt-in. Observation baseline vẫn dùng entry points cũ.

## D. Luồng dữ liệu và freshness

```mermaid
flowchart LR
    S[STM32 Grant authority] -->|UART COBS GRANT| B[Bridge Core]
    B -->|ESP-NOW raw GRANT| H[Hand Policy]
    M[MPU6050 sampling task] --> G[Existing gesture classifier]
    G -->|typed local snapshot| A[Control input adapter]
    H -->|accepted Grant barrier| A
    A -->|fresh hp_input| H
    H -->|REPORT / STOP_REQUEST| B
    B -->|UART COBS| S
```

MPU6050 vẫn GPIO21 SDA/GPIO22 SCL,100kHz,50Hz task; calibrated wearable mapping
D4.1C: forward=`-roll_rel`, left=`-pitch_rel`, enter12°/neutral6°/dwell120ms,
filter80ms và stale100ms. Calibration200ms settle +≥50 samples/≥1000ms window,
deadline3000ms, không tự retry terminal failure. Không thay orientation/timing.

Publisher chỉ đọc classifier trong sampling task rồi copy `hc_snapshot_t` qua
single-slot FreeRTOS queue. Policy task peek giá trị; không truy cập trực tiếp
classifier đang cập nhật. Snapshot không có wire type/status/observation packet.
HG enums được switch thành PROTO command IDs, không cast hoặc dùng packet0x05.

Sau **mỗi accepted Grant**, adapter lưu clock owner lúc đã nhận. Mẫu phải acquired
**strictly later**; same-ms giữa hai task chưa chứng minh thứ tự nên bị bỏ. Chỉ
timestamp acquisition mới được dùng một lần; peek/publish không làm mới tuổi.
Mẫu future/reverse/invalid/ambiguous/mất calibration/mapping hoặc tuổi≥100ms không
tạo neutral hay direction REPORT. Invalid có thể tiêu thụ opportunity của Grant;
không giữ input rồi gửi trễ. Hand Policy vẫn một REPORT/Grant, queue<20ms,
watchdog80ms; STM32 vẫn kiểm issued_at/TC/TTL80ms/freshness200ms bằng clock của nó.

Đổi epoch/Bridge boot ID hoặc local generation xóa neutral qualification; giữ
sample watermark và yêu cầu mẫu neutral mới sau Grant. Direction giữ qua reset
không tự ARM. Invalid/stale hoặc enable release khi đã tạo direction gọi đường
STOP hiện có, bỏ pending REPORT, khóa hướng đến recovery/rearm; explicit operator
STOP không đợi sample hay Grant. Không retry token/packet cũ, callback cũ vẫn bị
Hand Policy generation chặn. Repeated REPORT là snapshot theo Grant, không có
logic biến chúng thành repeated START trong task này.

## E. Operator semantics và dependency

Operator xác nhận trong phiên10/12: **chưa chốt input, giữ ARM/enable chưa cấp**.
Binding firmware truyền `hc_operator_t{0}`: không GPIO mới, nút/gesture ARM mới,
ACK hay ARM tự động. Vì vậy **firmware hiện chỉ có thể REPORT neutral thật**;
direction được classify/map nhưng chưa đủ quyền phát direction REPORT.
Các operator inputs trong host tests là synthetic, không phải hardware source.

| Input/quyền | Contract và tình trạng |
|---|---|
| Neutral | Mẫu calibrated/ready mới, command STOP, enable nhả; neutral qualification mới mỗi session |
| `ENABLE_HELD` | Chỉ direction valid, enable thật đang giữ, RUN đã ARM và chưa blocked; binding hiện false |
| `ARM_EDGE` | ARM_GATE, neutral + enable nhả, đã thấy ARM nhả trong gate rồi cạnh nhấn mới; binding hiện false |
| STOP | STOP_REQUEST độc lập Grant/epoch, thắng pending REPORT; neutral/release/invalid khi đang direction và watchdog cũng dùng interlock có sẵn; thao tác STOP vật lý chưa có binding |
| Local ACK STM32 | `stm32_app_demo_ack_input(bool)` là main-only host/mock API, không producer GPIO/UART/debugger mailbox; chưa thể nghiệm thu physical fault recovery |
| RF MAC ACK | Chỉ completion tầng MAC, không chứng minh STM32 nhận/chạy, không mở RUN |

Nguồn ARM/enable/STOP và local ACK phải được operator chốt trước hardware ARM/RUN.
Không bypass latch để demo. HAND/VOICE ownership vẫn exclusive; Voice English,
forward/back continuous, left/right90°, STOP immediate, confirmation10s giữ nguyên.

## F. Cặp control profiles

| Cấu hình | Hand | Bridge |
|---|---|---|
| Fragment | `firmware/esp32_hand/sdkconfig.m9_hand_control` | `firmware/esp32_bridge/sdkconfig.m9_hand_control` |
| SDK/target | ESP-IDF5.4.1 / esp32 | ESP-IDF5.4.1 / esp32 |
| Build/SDKCONFIG | `firmware/esp32_hand/build/m9_hand_control/` | `firmware/esp32_bridge/build/m9_hand_control/` |
| RF | RF_POLICY_ENABLED, channel6, STA unicast | RF_POLICY_ENABLED, channel6, STA unicast |
| Local STA đã xác nhận V5.3.1 | `38:18:2B:2E:E9:D4` | `38:3E:51:CB:11:DC` |
| Peer | Bridge MAC trên | Hand MAC trên |
| Entry point | app_main + real input opt-in | app_main + UART/control forwarding |
| UART control | — | UART2 TX17/RX16,115200 8N1, consoleUART0 riêng |
| AP/UDP/observation/bench echo | OFF | OFF |

Channel6 là reuse fixed-channel RF policy/R3, không phải hardcode channel4 đo ở
AP V5.3.1. Không gọi AP manager hoặc init Wi-Fi hai lần; `rl_init()` vẫn sole
Wi-Fi/ESP-NOW callback owner. Boot entropy hoàn tất trước Wi-Fi. Peer identity
không phải authentication; RF unencrypted chỉ cho bench VM-OFF hiện tại.
Bridge chuyển Grant từ STM32, không tự tạo Grant khi test hai ESP32 độc lập.

Giữ RF timeout50ms/queue ownership fail-closed: Hand RF fault HOLD đến reset;
Bridge RF/driver fault đóng UART và full reset theo app có sẵn, boot ID mới.
Không thêm in-place reconnect để tái dùng callback. AP/channel-switch integration
và Voice concurrent owner là công việc sau, không ghép entry points trong task này.

## G–H. Verification và firmware identity

Lệnh tái tạo từ repository root, chỉ host/build:

```sh
python3 tools/verify_m9_hand_control.py
```

Tool dùng `~/esp/esp-idf/export.sh`, nhận `--idf PATH` nếu SDK ở vị trí khác.
SDKCONFIG mới tạo từ defaults + fragment trong **build directory riêng**, không
ghi đè working config cũ. Chạy lại sẽ kiểm profile hiện có trước khi build.
Không dùng defaults để âm thầm override một SDKCONFIG đã tồn tại.

11 suites: hand_control_input, gesture, mpu6050, hand, bridge, espnow, protocol,
grant_link, control, bridge_isolation, observation_rf; normal + ASan/UBSan PASS.
New adapter8groups/808checks mỗi mode; gesture16/6155, MPU7/197210,
Control25/22132 và observation6/254 mỗi mode. Các executable/subcases RF/UART/
Grant khác có kết quả nguyên văn trong logs. Không chạy lại toàn historical
regression hoặc23 STM32 builds. Fixtures/time/IO/SDK mocks không là RF hardware.

Tests mới gồm strict post-Grant acquisition/same-ms rejection, one report/token,
queue19/20ms, sensor99/100ms độc lập watchdog, uint32 wrap, held ARM, unbound
operator không ARM, invalid/future/reverse/ambiguous, enable release/STOP priority,
session/Bridge reset, old callback, measured-angle synthetic classifier mapping,
và Grant→Bridge→Hand→REPORT→Bridge UART roundtrip. REPORT vòng cuối bị STOP loại
trước UART selection. Không coi repeated REPORT là bằng chứng Motion START.

Hai ESP-IDF control profiles BUILT, exit0; ELF kiểm có control/gesture/UART symbols
đúng profile, không observation sender/AP owner. SDK Kconfig warning BT
`visible if` có sẵn vẫn còn; không nâng SDK hoặc tuyên bố zero warnings.
Compiler versions, exact commands/cwd/exit codes, resolved profile, ELF/BIN/
bootloader/partition sizes và SHA256, source/test hashes nằm tại
[verification.json](evidence/M9_HAND_CONTROL/verification.json); raw actual logs
ở thư mục `logs/` cùng evidence. Tên app ELF/BIN vẫn kế thừa tên project M4,
**phải nhận diện bằng build path/profile/hashes**, không bằng basename.

269 ESP32 artifact/config files ngoài M9 build dirs được hash/check giữ nguyên:
[preservation manifest](evidence/M9_HAND_CONTROL/preserved_esp32_artifacts.json).
Source/profiles trong manifest không đổi qua lần verification cuối. Binaries mới
được giữ trong ignored build dirs; không ghi đè accepted artifacts hoặc chép vào
historical archives. Full identity không phải hardware flashed/readback identity.

## I. Git và giới hạn còn mở

HEAD/branch không đổi; index trống; source/tests/profiles/docs/evidence mới hoặc
đã sửa để review, chưa stage/commit/push. Không sửa IDE-generated metadata.
M7/M8 evidence và STM32 production/bench sources giữ nguyên.

- D2: source hiện `ut_request_recovery()` vẫn đặt `recovering=false` trên request
  mới khi không generation-fault; nhánh BUSY có thể bắt đầu lại `recovery_at_ms`.
  [Báo cáo lịch sử](../M4_1_PROGRESS_REVIEW_2026-11-16.md) đã ghi defect này.
  Task hiện chỉ đối chiếu source, không tái dựng phép reproduce hoặc sửa STM32;
  chưa có evidence fix để đóng D2. Không nghiệm thu bounded recovery dựa vào
  host regression hiện có. RX_BACKLOG/HAL errors trong D3.2 vẫn có evidence
  lịch sử, không tự quy mọi sự kiện cho D2 và không tăng timeout để che lỗi.
- Full ACK/ARM/RUN và production Motion/Motor integration chưa hardware verified;
  Demo_Comm vẫn output-inhibited, bench Motion M7 là đường khác.
- Sampling20ms và local queue<20ms, cùng conservative same-ms rejection có thể
  làm bỏ opportunity; cần đo counters/timing thật. Không giữ mẫu cũ để tăng tỷ lệ
  REPORT và không tuyên bố worst-case scheduling/RF latency từ host tests.
- RF timeout/callback lỗi vẫn HOLD/reset theo baseline; observation RF PASS không
  đóng control stability/recovery. Không có long-run/control radio evidence mới.
- MOTOR-STARTUP-01 OPEN; cap200‰/timeout440ms/Kp4/Ki10 giữ nguyên. VM ngắt vật lý,
  không ground/powered integration. M8 sensor hardware/Safety integration pending;
  không mock CLEAR cấp quyền motor thật.

## J. Runbook hardware kế tiếp — chưa thực hiện

**Đúng một bước tiếp theo:** operator kiểm thử neutral/RF communication với hai
ESP32 control builds này, motor VM ngắt vật lý, dùng STM32 inhibited hiện hữu
làm nguồn Grant. Không chuyển sang motion integration.

1. Sau review và cho phép hardware riêng, xác minh board/USB port và hash artifacts
   với verification.json. Không trộn Hand AP hoặc Bridge observation-isolation
   image. Giữ motor VM tháo vật lý; không thay gain/cap/threshold.
2. Dùng UART bench đã xác nhận: STM32 PA2→BridgeGPIO16,
   BridgeGPIO17→STM32PA3 và commonGND, STM32 Demo_Comm output-inhibited.
   Không cần flash/sửa STM32 trong lượt này. Nếu chỉ có hai ESP32 không STM32,
   chỉ kiểm RF init/peer/channel; không được hứa Grant/REPORT hoặc giả Grant tại Bridge.
3. Operator flash riêng hai ESP32 đúng `build/m9_hand_control`/SDKCONFIG và port
   đã nhận diện bằng quy trình ESP-IDF hiện có; lưu toàn bộ flash/boot/monitor logs
   và hashes. Flash/monitor có thể reset board, không được chạy tự động trong
   implementation task này. Đưa Bridge lên trước Hand.
4. Giữ đúng glove mounting/neutral đến `cal=1`, `NEUTRAL`, mapVERIFIED.
   Kiểm channel6 và peer đúng, RF ready1/fault0; STM32 HELLO/PROBE Grant roundtrip
   rồi Hand neutral REPORT tăng và Bridge UART REPORT completion tăng. Ghi counter
   deltas/boot IDs/epoch/seq ít nhất60s. Tilt bốn hướng rồi về neutral: classifier
   đúng, không có ARM_EDGE/ENABLE_HELD hoặc motion outputs vì operator unbound.
   Không có Grant thì dừng kết luận ở init/RF readiness, không gọi đó là control PASS.
5. Trong VM-OFF bench, thực hiện một mất Grant có kiểm soát theo wiring đã review;
   Hand watchdog phải block/STOP, Bridge ưu tiên STOP nếu RF/UART còn hoạt động.
   Khôi phục đường dây/nguồn có kiểm soát, kiểm session và mẫu neutral mới;
   RF fault HOLD có thể cần reset Hand như baseline. Không auto rearm/ACK/resume.
   Nếu có UART reset/backlog/RF timeout, lưu đầy đủ first-fault diagnostics và
   dừng để phân tích, không xóa counters hoặc tuyên bố recovery PASS.

Expected behaviors trên là **tiêu chí chờ kiểm**, không phải log/measurement.
Operator STOP/physical ACK/ARM/RUN tests vẫn chờ binding được chốt; không dùng
debugger function call hoặc auto input để đi qua gate đó.
