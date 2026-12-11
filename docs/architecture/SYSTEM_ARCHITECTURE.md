# Current system architecture — 11/12/2026

**Integrated Control Runtime (ICR), Option B, operator-approved.**
[Current architecture and implemented B1 path](ICR_B1.md) replaces the previous
Grant/Epoch communication and authorization design. STM32 remains final authority;
Hand publishes periodic valid state through ESP-NOW/Bridge/UART; STM32 validates
session/sequence/freshness and runs one Safety owner. B1 has only an inhibited
logical sink. B2/B4 integrate preserved motor/feedback/obstacle cores later; Voice
ownership/confirmation is B3. No Grant per REPORT, Atomic Closure, RX Clean Barrier
or Work Budget in the new active path. Existing pins/clocks/HAL/SDK and motor
parameters remain unchanged. Transition reduces coupling and integration/test
complexity to finish the thesis model without dropping its retained functions.

---
## Architecture snapshot before ICR (historical)

# Kiến trúc hệ thống hiện hành

**Cập nhật08/12/2026 — DR-2026-12-04 CURRENT.**
[Design decisions](DESIGN_DECISIONS.md), [roadmap](IMPLEMENTATION_ROADMAP.md),
[status/evidence](../../PROJECT_STATUS.md), [hardware/BOM](../hardware/CURRENT_HARDWARE_BOM.md).
Phần Task01 Revision2 bên dưới là lịch sử; các mô tả bánh đo/AS5600 và Voice
khác hiện hành tại phần đó đã được thay thế theo bảng đối chiếu thiết kế.

M7.2D (08/12/2026): 30 host suites normal/sanitized and 19 isolated builds PASS;
17 previous + 2 M7.2 loadable images match baselines. Exact tested artifacts,
historical evidence and production runtime remain unchanged. This validates the
bench checkpoint, not startup reliability or physical ground-motion safety.
[Final validation and staged checkpoint](../testing/M7_2D_FINAL_VALIDATION.md).
M7.3/M7.4 remain planned; their motion-monitoring/ground gates below are unchanged.

## 1. Phạm vi và thành phần

Mô hình sử dụng hai GA12-N20 có encoder, TB6612FNG, hai bánh dẫn động và passive
caster/support wheel. Bánh đỡ không đo chuyển động. Loại AS5600, nhánh I2C/phụ
kiện riêng và independent measuring-wheel discrepancy detection; không thêm
sensor/MCU để thay phép đo đó. Giữ I2C cho IMU hoặc module khác.

STM32F407 là bộ điều khiển trung tâm, motion authority cuối cùng. Giữ hai ESP32
Hand/Bridge, ESP-NOW hai chiều, Bridge–STM32 UART, PC Voice qua Wi-Fi/UDP,
Bidirectional Grant/Epoch, Grant Engine, Command Manager và Safety FSM. STOP,
communication timeout, safe boot, validation, output inhibition và fault handling
không thay đổi bởi revision tài liệu.

```mermaid
flowchart LR
    H[ESP32 Hand] <-->|ESP-NOW| B[ESP32 Bridge]
    V[PC Voice] <-->|Wi-Fi / UDP| B
    B <-->|UART / Grant-Epoch| S[STM32 Command Manager / Safety FSM]
    S -->|permit + validated command| C[Motion Controller]
    C -->|wheel speed references| P[Dual PI]
    P --> D[TB6612FNG / TIM4 PWM]
    D --> M[GA12-N20 A/B]
    M --> E[Motor encoders / TIM2-TIM3]
    E --> Q[Speed Estimation]
    Q --> P
    E --> O[Wheel Odometry]
    E --> F[Motion Fault Monitor]
    Q --> F
    C --> F
    P -->|applied PWM| F
    F -->|fault| S
    X[Front/rear Obstacle Monitoring] --> S
    S -->|STOP / inhibit| D
```

Sơ đồ là **kiến trúc đích**, không phải tuyên bố mọi module đã triển khai. Chỉ
một nguồn HAND hoặc VOICE có quyền tại một thời điểm; nguồn lệnh không ghi trực
tiếp PWM hoặc bypass Safety. Các bench SWD hiện tại tách production authority;
không dùng local bench command làm bằng chứng end-to-end Grant/Epoch.

## 2. Motion Control Architecture và mức triển khai

| Thành phần | Trách nhiệm | Mức hiện tại |
|---|---|---|
| Dual Encoder Acquisition | Signed delta/position, width32 A/16 B, wrap/gap/validity/arithmetic | M6.4A CODE/HOST/BUILD, M6.4B simulated VM-OFF, M6.4C real dual bench conditional evidence theo phase |
| Encoder Calibration | CPR/sign/wheel convention | M7.1A Conditional Hardware PASS, nominal1400 provisionally corroborated; precision/repeatability pending |
| Speed Estimation | Signed RPM/linear speed, delta_t, validity | M7.1B implemented/host/build; M7.1 Conditional Hardware PASS in individual C-B bench scope, no independent RPM accuracy |
| Dual PI Speed Control | Hai reference/state, saturation/anti-windup, reset integral | M7.2 Conditional Hardware PASS (single/dual unloaded closed-loop PI); D validation complete, checkpoint pending commit at staged review; gen9 startup/no-motion gap and gen12 discrepancy retained; loaded/ground/production unverified |
| Differential Drive Controller | Motion intent→wheel references, continuous translation/angle turn | M7.3 PLANNED |
| Wheel-based Odometry | Ước lượng displacement/yaw từ hai bánh dẫn động | M7.3 PLANNED |
| Motion Fault Monitor | Đánh giá command/reference/PWM/encoder/time, fault→Safety | M7.4 PLANNED |
| Safety FSM | Authority/guards, STOP/inhibit/recovery | Hiện có; tích hợp motion backend/monitor đầy đủ vẫn còn mở |
| Front/rear obstacle monitoring | Validity/timeout/vật cản→Safety | M8 PLANNED |

Luồng đích: Motion Command → Motion Controller → Wheel Speed References → Dual
PI → TB6612FNG → Motors. Motor encoders → TIM2/TIM3 → Speed Estimation → PI,
Wheel Odometry và Motion Fault Monitor. Monitor báo Safety FSM để dừng cả hai,
inhibit/ghi fault; không tự resume. Không xây lại Grant Engine/Command Manager/FSM.

Motion Fault Monitor dùng startup/stopping grace, threshold/persistence từ dữ
liệu thực; dự kiến MOTOR_NO_RESPONSE, WRONG_DIRECTION, SPEED_DEVIATION,
UNEXPECTED_MOTION, ENCODER_DATA_FAULT. Đây là tên chức năng, chưa là enum đã có.
Zero count không chẩn đoán chắc chắn kẹt/mất encoder; không so hai measured speed
trực tiếp khi hai reference khác nhau. Chi tiết ở roadmap M7.4.

## 3. Motion hardware và nguồn

Giữ mapping hiện có: PD0/PD1 AIN1/2, PD3/PD4 BIN1/2, PD2 shared STBY với10kΩ
pull-down, PD12/PD13 AF2 TIM4_CH1/2, A PA0/PA1 AF1 TIM2, B PA6/PA7 AF2 TIM3.
Không đổi GPIO/.ioc/clock. Header index/onboard loading không suy ra từ AF.
TIM4 cấu hình20kHz PSC0/ARR799 trên bench16MHz; M6 cap20%/100ms giữ nguyên.
M7.1A isolated calibration mặc định100ms, range1..4000ms, duty≤20%, toàn run trong
ENABLE5000ms; chưa đo độc lập waveform.

[M6.4C07/12](../testing/M6_4C_DUAL_MOTOR_ENCODER_POWERED.md) đóng với Conditional
Hardware PASS: A-only trước B TIM3, sau đó B-only/bốn BOTH với real A TIM2/B TIM3.
B HIGH3.29V/LOW≈0.01V và dynamic quadrature observed; topology/CPR chưa xác minh.
Nguồn GreatPower2S1P2000mAh/LM2596 nominal5V, separate logic/common GND;3A inline
fuse gần pin dương, switch,470µF/16V near VM/GND reported installed, source
confirmation trước powered commands. Dynamic current/sag/thermal/fuse coordination
và battery threshold chưa đo. Giữ source gate và deviation M6.3C. Terminal STOP
khi stationary không chứng minh active STOP. Sau đó [M7.1 final audit](../testing/M7_1_FINAL_AUDIT.md)
đóng Conditional Hardware PASS với12 individual trials, active STOP A/B và coasting;
không phải chứng nhận timing/power hoặc vehicle motion.

## 4. Voice và giới hạn đo chuyển động

Giữ thiết kế Voice English only, forward/backward continuous, không dùng khoảng
cách mét trong voice command; quay trái/phải theo góc, mặc định90°. Movement
confirmation trong10s; STOP immediate không xác nhận. HAND/VOICE exclusive mode.
Không thiết kế lại Voice module hay đổi UDP/Grant wire schema.
[Voice UDP V5.2](../protocols/VOICE_UDP_V5_2.md) hiện inhibited: network receipt/
LOCAL_ONLY STOP không chứng minh STM32 authorized motion hoặc full integration.
UDP v1 hiện chỉ nhận `angle_deg=90`; revision này không thêm variable-angle schema.
Source PC được tài liệu V5.2 dẫn ở commit16db48ab; repo hiện không có thư mục PC
`tools/voice`, vì vậy không tuyên bố đã đọc lại implementation PC trong revision này.

Wheel odometry không phải phép đo thân xe độc lập. Slip, đường kính, track width,
backlash, biến dạng bánh và sai số tích lũy ảnh hưởng estimate.1400CPR là nominal,
được M7.1A củng cố tạm thời bằng visual angle/counts, chưa precision calibration;
bánh≈43mm inventory/44mm supplier chưa được đo calibration. Cần đo
ngoài khi đánh giá displacement/90°; không có independent slip detection.

### Mounted wheel convention — M7.1A evidence

[M7.1A](../testing/M7_1A_ENCODER_CALIBRATION_BENCH.md) đóng Conditional Hardware
PASS trong individual unloaded bench. A=RIGHT, B=LEFT; A electrical FORWARD là
wheel vehicle-backward, A REVERSE vehicle-forward; B FORWARD vehicle-forward.
Encoder speed normalization hiện A−1/B+1; vehicle command translation là mapping
dẫn xuất cho tích hợp sau, không đổi raw electrical semantics.
Derived vehicle forward=(A_REVERSE,B_FORWARD), backward=(A_FORWARD,B_REVERSE),
pivot-left=(REVERSE,REVERSE), pivot-right=(FORWARD,FORWARD) chưa thử trên mặt đất.
NominalCPR1400 A/B được giữ tạm cho demo; precision repeats, tốc độ/RPM và temporary
A nonrotation chưa rõ nguyên nhân vẫn mở. Powered A active STOP có quan sát và
firmware total-run478ms, không phải STOP processing latency. M7.1B hiện đã triển khai;
M7.1C accepted active STOP A/B có total-run830/819ms, vẫn không là latency.
M7.1 Conditional Hardware PASS chỉ trong individual unloaded bench scope; nominal
CPR/diameter và độc lập RPM accuracy/PI/ground-motion limits được giữ.

## 5. Nguồn tham chiếu hiện hành và lịch sử

Trạng thái/checkpoint đọc từ PROJECT_STATUS, thiết kế từ phần hiện hành này và
DESIGN_DECISIONS, kế hoạch từ IMPLEMENTATION_ROADMAP, tồn kho/nguồn từ BOM.
[Requirements comparison](../testing/REVIEW_CHANGELOG.md#current-design-traceability)
giữ bảng dẫn yêu cầu gốc và nêu khác biệt chức năng; không sửa yêu cầu gốc.
[Active validation](../testing/INTEGRATION_TEST_PLAN.md#current-validation-plan)
thay phạm vi AT02/03/05 cũ khi lập lượt thử mới. Safety và protocol hiện có giữ
nguyên; M1–M6.4B evidence không được quy đổi thành kết quả M7–M10.

---

## Phụ lục lịch sử — Task01 Revision2, 12/11/2026

Nội dung bên dưới được giữ nguyên để truy vết căn cứ và quyết định tại thời
điểm12/11. Các từ “hiện tại”, “chờ duyệt”, lịch tuần, inventory và phạm vi bánh
đo/Voice trong phụ lục chỉ phản ánh thời điểm đó, không phải trạng thái04/12.
Các link tương đối cũ trong phụ lục được đối chiếu qua danh mục hiện hành phía trên.

# SYSTEM_ARCHITECTURE

**DRAFT — Pending Approval**  
**TASK 01 · Revision 2 · 12/11/2026 · Tuần chính thức 10/17**

## 1. Mục tiêu và căn cứ

Mốc tuần 10 do người dùng xác nhận là chứng minh trên bàn luồng ESP32 #1 → ESP-NOW → ESP32 #2 → UART → STM32F407 → Mock Motor, gồm cả STOP, timeout và phục hồi sau reset. STM32F407 quyết định đầu ra cuối cùng. Nhánh phản hồi STM32 → UART → ESP32 #2 → ESP-NOW → ESP32 #1 cấp quyền gửi báo cáo trong một cửa sổ hữu hạn.

| Nguồn | Cách sử dụng |
| --- | --- |
| Yêu cầu TASK 01 ngày 11/11/2026 | Tuần 10/17. Có một STM32F407 và hai ESP32. Firmware thử nghiệm đã build và flash trên cả ba board. Chưa có motor encoder và chưa có bằng chứng UART, ESP-NOW hoặc hệ điều khiển đã tích hợp. Dự kiến tích hợp hai GA12-N20 có encoder trong tuần 11 nếu nhận được linh kiện. |
| AGENTS.md trong yêu cầu | Quy tắc kỹ thuật, kiểm thử, tiến độ và phân loại bằng chứng. |
| Bản khảo sát thiết kế 25/10/2026, v1.0 | Đã đọc. Tham chiếu phân quyền STM32, kiến trúc găng/bridge, mục giao thức và mô hình lỗi. Lịch 10 tuần, thông số, sơ đồ nối và các lựa chọn linh kiện trong khảo sát là đề xuất của tài liệu tại thời điểm viết. [Bản khảo sát](https://chatgpt.com/library?file_id=libfile_a1105b3ec3908191862acb7694b7ae6c&account_id=personal) |
| Phiếu giao nhiệm vụ ĐATN, sheet Cử nhân | Đã đọc bản XLSX được cung cấp. Mục 3.4 và 4 quy định đầu ra và kiểm thử. Mục 3.2 liệt kê công nghệ và linh kiện tham chiếu chính thức. Thời gian trên Phiếu 24/09/2026–13/01/2027. [Phiếu giao nhiệm vụ](https://chatgpt.com/library?file_id=libfile_9c49996af61081918c928e2de9b7d51e&account_id=personal) |
| PROJECT_STATUS.md | Người dùng cho biết hiện chưa có nội dung. Không tìm thấy file trong workspace hoặc theo tên để đọc trực tiếp. Dùng trạng thái được xác nhận ngày 11/11/2026, gồm tuần 10/17 và build/flash thử nghiệm của ba board. |
| Quyết định xác nhận trong Revision 2 | Chọn phương án B hai chiều. STM32 cấp grant và giữ quyền chuyển động cuối. Cơ chế lifecycle, timing, pin map, phiên bản SDK, phần cứng thực và wire schema cho hành trình vẫn chờ duyệt/xác minh. |

## 2. Phân quyền và đường dữ liệu

```mermaid
flowchart LR
    T["ESP32 #1 · Mock Gesture"] <-->|"ESP-NOW hai chiều"| B["ESP32 #2 · Bridge"]
    B <-->|"UART hai chiều"| S["STM32F407 · Command Manager và Safety"]
    S -->|"Quyền chạy và mục tiêu bánh"| M["Mock Motor"]
```

ESP32 #1 tạo mẫu đầu vào và phản hồi grant. ESP32 #2 chuyển đúng bản tin giữa hai link và báo ID lần boot của bridge. STM32 xác thực quyền theo nguồn, grant, trạng thái và thời hạn. Chỉ lớp điều khiển trên STM32 có quyền gọi motor output. Mock Motor ghi trạng thái enable, hai setpoint chuẩn hóa và mã lý do dừng để quan sát bằng log.

## 3. Module và interfaces đề xuất

Tên dưới đây mô tả ranh giới C và kiểu dữ liệu. Các chữ ký, SDK và pin map sẽ được chốt khi triển khai.

| Nơi chạy | Module | Interface và phụ thuộc |
| --- | --- | --- |
| Dùng chung | `protocol_codec` | `encode(message)`, `decode(bytes, len)` → bản tin có kiểu hoặc mã lỗi. Serialize tường minh, kiểm CRC, schema và byte order. C thuần, không gọi HAL/ESP-IDF. |
| Bridge và STM32 | `uart_framing` | `encode_frame(raw)`, `feed_byte(byte)`, `reset()`. Đóng khung COBS và khôi phục đồng bộ. Trả bản tin raw cho codec. C thuần. |
| Hai ESP32 | `espnow_link` | `init(peer, channel)`, `send(raw)`, sự kiện RX/TX kết quả và queue overflow. Adapter ESP-IDF, giữ một lần gửi đang chờ callback. Callback chép dữ liệu có giới hạn và trả về. |
| ESP32 #1 | `gesture_input` | `read_fresh()` → `cmd`, trạng thái enable, arm/stop edges và tính hợp lệ của mẫu. Tuần 10 điều khiển mock bằng giao diện debug đã xác minh. IMU về sau thay nguồn dữ liệu bên trong interface này. |
| ESP32 #1 | `gesture_tx` | `on_grant(msg)`, `on_stop_edge()`. Quản lý `tx_boot_id`, thứ tự grant, interlock phát hướng, lấy mẫu sau grant, phát REPORT hoặc STOP_REQUEST. Phụ thuộc `gesture_input`, codec, `espnow_link`. |
| ESP32 #2 | `uart_link` | `poll_rx()`, `try_send(frame)`, sự kiện lỗi/overflow. Driver UART ESP-IDF với buffer hữu hạn. |
| ESP32 #2 | `bridge` | `on_rf_rx()`, `on_uart_rx()`, `step()`. HELLO, binding theo grant và kiểm cặp type/source/ingress. Chuyển nguyên raw message hợp lệ. STOP có slot ưu tiên. |
| STM32 | `uart_transport` | RX interrupt đưa byte và marker gap vào ring, đặt cờ lỗi, vòng chính đọc buffer. TX truyền bất đồng bộ, báo START/TC/FAIL có generation. RX cung cấp producer cursor, marker gap, lỗi và thông tin để kiểm tra hết backlog. Dùng STM32 HAL theo bản CubeF4 thực tế. |
| STM32 | `epoch_provider` | `init_seed()`, `next_epoch()` → mã 64 bit hoặc lỗi. Lấy seed RNG có giới hạn thời gian lúc BOOT, cấp epoch tuần tự trong boot và báo lỗi để khóa đầu ra. Host test tiêm giá trị định trước. |
| STM32 | `command_manager` | `on_hello(msg)`, `classify(msg, now)`, `issue_grant(now, phase)`, `revoke()`. Giữ binding, bảng grant, watermark và kết quả đủ điều kiện. Tách `grant_engine` C thuần, nhận event TX theo generation và clock tiêm được. |
| STM32 | `safety_fsm` | `step(inputs, now)` → state, reason, `motion_permit`. Nhận STOP, lệnh đủ điều kiện, ACK cục bộ, deadline và health flags. Một nơi cập nhật trạng thái. |
| STM32 | `motion_control` | `apply(permit, command)` → setpoint trái/phải hoặc zero/disable. Gọi `motor_output`. Tuần 11 gắn encoder và PI tại đây. |
| STM32 | `motor_output` | `force_safe()`, `apply(left, right)`. Mock chỉ ghi dữ liệu. Backend thật sở hữu driver/PWM/enable và chạy khi Safety cấp phép. |
| STM32 | `diagnostics` | `record_event()`, `drain_budgeted()`. Log có timestamp, state, reason, seq và lỗi transport. Dùng đường debug riêng đã xác minh. |

Một nguồn mock có thể trả snapshot rời rạc. Chọn trước quy ước bánh trái/phải ở mức logic với tốc độ chuẩn hóa, dấu dương hướng tiến. Giá trị `u` là độ lớn mock, chưa gán PWM hoặc tốc độ thực.

| Lệnh | Trái | Phải |
| --- | ---: | ---: |
| STOP | 0 | 0 |
| FORWARD | +u | +u |
| REVERSE | −u | −u |
| LEFT | 0 | +u |
| RIGHT | +u | 0 |

## 4. Luồng xử lý và tải

- **ESP32.** Mỗi board dùng một luồng xử lý ứng dụng theo mô hình ESP-IDF. Copy thông điệp từ callback vào queue giới hạn và kiểm peer, frame, tuổi tại task. Overflow tạo sự kiện chẩn đoán. Nếu ứng dụng phải xóa backlog, STOP đã xác thực được xử lý trước và không phục hồi motion từ queue cũ. Kết quả gửi ESP-NOW là thông tin tầng MAC. Bằng chứng thực thi lấy từ STM32. [Espressif ESP-NOW](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/network/esp_now.html)
- **STM32.** Dùng superloop với RX interrupt và TX bất đồng bộ. Xử lý fault/deadline, đọc RX có budget, ưu tiên STOP, rồi dùng điều kiện RX đã phân loại hết trước khi commit ARM hoặc motion. Xem trình tự và điều kiện nguyên tử trong [Safety](SAFETY_STATE_MACHINE.md). Trên tuần 10 thử vòng xử lý tối đa 5 ms, đo cả khi có tải và log. Với 115200 8N1, khoảng 58 byte có thể đến mỗi 5 ms. Điểm bắt đầu là ring 256 byte và budget đọc tối đa 128 byte/lượt. Kiểm tra hiệu năng với frame dồn và tránh ghi log trong ISR. Khi RX còn backlog hoặc ứng viên chưa đóng, không commit hoặc gia hạn motion. Output đã cấp chỉ tồn tại đến deadline cũ. Lỗi mất byte và backlog kéo dài đi qua fault. Nếu lỗi RX/overrun làm mất byte, chuyển fault và tái đồng bộ theo thiết kế.
- **UART HAL.** Thử RX interrupt trước. Xác minh đường callback, ownership ring, cách restart RX sau lỗi và thời gian phục vụ trên phiên bản HAL cài thực tế. Cân nhắc DMA/Receive-to-Idle khi kết quả đo cho thấy mất byte hoặc budget không đạt. Cơ chế ranh giới bản tin luôn do COBS. [STMicroelectronics STM32F4 HAL UART](https://github.com/STMicroelectronics/stm32f4xx-hal-driver/blob/master/Src/stm32f4xx_hal_uart.c)
- **Watchdog.** Đề xuất thử IWDG sau khi có đường đo reset và đầu ra an toàn. Chỉ refresh sau khi vòng chính hoàn thành kiểm tra Safety và cập nhật đầu ra. Xác định timeout theo worst-case đo được. Thử treo độc lập với thử timeout truyền thông. [STMicroelectronics RM0090](https://www.st.com/resource/en/reference_manual/rm0090-stm32f4xx-reference-manual-stmicroelectronics.pdf)

## 5. Ranh giới tích hợp theo Phiếu

| Module tiếp theo | Trách nhiệm và interface dự kiến | Phụ thuộc |
| --- | --- | --- |
| `gesture_input` thực | MPU6050 qua I2C, hiệu chuẩn trung tính, freshness mẫu và thao tác enable/ARM/STOP. Tách intent người dùng khỏi đọc IMU. | Găng, IMU, thử 3–5 m. |
| `pc_voice`, `pc_link` | Whisper small đa ngôn ngữ chạy local bằng whisper.cpp, tiếng Việt, Python/Tkinter. Chuẩn hóa hướng và khoảng cách, người dùng xác nhận trước khi gửi qua Wi-Fi/UDP và bridge. Hiển thị tiến độ, log và lý do từ chối. | PC/micro, mạng và thử đồng tồn tại với ESP-NOW. |
| `command_manager`, `mission_manager` | STM32 chọn một nguồn có quyền. Xác nhận chấp nhận/từ chối và trạng thái hành trình, chống chạy lặp bằng ID. Đổi nguồn qua dừng và thu hồi epoch. Kiểu bản tin hành trình sẽ đặc tả riêng, phân biệt xác nhận người dùng, ACK ứng dụng và callback MAC. | Chính sách xác nhận, sở hữu nguồn và wire schema chờ duyệt. |
| `motion_control`, `motor_output` | Vi sai, PI riêng cho hai bánh, giữ hướng, đổi chiều có kiểm soát, theo dõi hành trình và góc. Backend thật dùng driver tham chiếu TB6612FNG theo Phiếu sau khi xác minh điện. | Hai encoder AB, driver, nguồn, motor và hiệu chuẩn. |
| `odometry`, `motion_monitor` | Đo dịch chuyển bằng bánh đo độc lập, dùng các encoder bánh chủ động cho phản hồi tốc độ và so sánh chuyển động. AS5600 là linh kiện nêu trong Phiếu. Xác định vị trí cơ khí, quy đổi, xử lý wrap và tiêu chí bất nhất theo phép đo. | Bánh đo, kết cấu, cảm biến và phương tiện đo độc lập. |
| `obstacle_monitor`, `safety_fsm`, `diagnostics` | Giám sát trước/sau và tuổi dữ liệu cảm biến, phát hiện fault, khóa đầu ra và log có timestamp. Nếu hai VL53L0X dùng chung I2C, thiết kế đường XSHUT và cấp địa chỉ khi khởi động, rồi thử reset. | Cảm biến, hướng lắp, wiring, ngưỡng theo thời gian/quãng dừng. [ST AN4846](https://www.st.com/resource/en/application_note/an4846-using-multiple-vl53l0x-in-a-single-design-stmicroelectronics.pdf) |

Mock map ở mục 3 chỉ làm bằng chứng plumbing. Hành trình chính thức cần tiến/lùi theo các mức **0,2 / 0,5 / 1 / 2 / 3 / 5 m**, trái/phải **90°** và dừng, có đo quãng đường/góc. Giữ hành trình trong STM32, với quyền chuyển động tiếp tục bị chặn bởi Safety. Chốt giao diện áp dụng từng lệnh cho cử chỉ và giọng nói, kiểu quay, quy tắc xác nhận và ngưỡng nghiệm thu với GVHD. [Requirements Traceability](REVIEW_CHANGELOG.md#requirements-traceability)

## 6. Nguồn kỹ thuật và điều kiện phần cứng

- ST liệt kê RM0090 cho STM32F405/407/415/417 và các biến thể nêu ở bìa. Dùng chương USART, RCC/RNG, IWDG và mục encoder mode của nhóm timer đã chọn. Tra datasheet và sơ đồ đúng board để chốt AF, clock và mức điện. [Danh mục ST](https://www.st.com/en/microcontrollers-microprocessors/stm32f4-series/documentation.html) · [RM0090 PDF](https://www.st.com/resource/en/reference_manual/rm0090-stm32f4xx-reference-manual-stmicroelectronics.pdf)
- Kiểm tra biến thể motor, điện áp/dòng khởi động và kẹt, nhiệt driver/module, STBY, nguồn logic/công suất và hành vi reset trước khi chạy. Không dùng mức logic hoặc chân từ sơ đồ minh họa. Mọi thay thế TB6612FNG cần được đối chiếu với Phiếu và xác nhận với GVHD. [Datasheet Toshiba TB6612FNG](https://toshiba.semicon-storage.com/info/datasheet_en_20141001.pdf?did=10660)
- Chốt hai bản ESP-IDF thực tế và bản CubeF4 trên repo ở M1. Callback ESP-NOW thay đổi theo release. Dùng header đúng tag, không lấy chữ ký callback từ nhánh master để áp dụng mặc định. [Protocol, mục nguồn API](PROTOCOL_DESIGN.md#7-nguồn-api-và-giới-hạn)

**Tài liệu liên quan** · [Protocol](PROTOCOL_DESIGN.md) · [Safety](SAFETY_STATE_MACHINE.md) · [Integration tests](INTEGRATION_TEST_PLAN.md) · [Review changelog](REVIEW_CHANGELOG.md)
