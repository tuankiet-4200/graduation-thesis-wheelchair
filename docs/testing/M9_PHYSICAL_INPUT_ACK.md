# M9 — Physical Hand input và STM32 local ACK

**RX software follow-up:** [V4 candidate / identities / future hardware plan](M9_RX_BACKLOG_SOFTWARE_CLOSEOUT.md).
IMPLEMENTED / HOST TESTED / BUILT only; V4 not flashed. The original checkpoint
and firmware identities below remain historical, preserved evidence.

**Hardware follow-up:** [three-board partial closeout](M9_THREE_BOARD_HARDWARE_CLOSEOUT.md):
accepted images flashed/verified; input/neutral link observed, physical ACK clears
then RX_BACKLOG relatches. Full authorization remains unverified. The software
checkpoint and build/evidence below retain their original scope and identities.

10/12/2026 · `feature/demo-runtime`, base `9cb448cf9207a9c22be73265051849882dacc8c2`.
Phần tiếp nối [Hand input/RF](M9_HAND_CONTROL_INPUT_RF.md), không đổi tên/số M9.
Implementation và verification chỉ host/build, **không flash/reset/board access**.
Kết quả cuối và firmware identities: [verification.json](evidence/M9_PHYSICAL_INPUT/verification.json).

## Hardware đã được operator xác nhận

- Hand ESP32-WROOM-32: GPIO27/G27 có trên board và trống; IMU hiện dùng21/22,
  GND/3V3. Nút momentary NO bốn chân đã đo nhấn thông/thả ngắt. Chốt active-low,
  internal pull-up; external10kΩ khuyến nghị, **chưa xác nhận lắp**.
- STM32_F4VE/F407VET6: K0 nhấn thông PE4→GND, thả không thông khi ngắt nguồn.
  Chốt PE4 active-low ACK; mức điện áp cấp nguồn **chưa đo**.
- VM ngắt vật lý. Không dùng công tắc ON/OFF thay dead-man. Không thay pin IMU,
  UART, encoder/motor, SWD, clock hoặc IRQ priorities.

## Implementation và file thay đổi

| File/module | Vai trò |
|---|---|
| `firmware/common/input/momentary_button.h` | Debouncer C thuần dùng chung, NEED_RELEASE/RELEASED/HELD,20ms, raw HIGH nhả ngay |
| `esp32_hand/components/hand_control_input/{hand_button.c,include/hand_button.h,CMakeLists.txt}` | Button→hc_operator→adapter→Hand Policy; generation/phase/current-Grant interlock |
| `esp32_hand/main/{app_main.c,CMakeLists.txt,Kconfig.projbuild}` | GPIO27 input/internal pull-up/interrupt OFF, poll trong owner1ms, opt-in riêng |
| `esp32_hand/sdkconfig.m9_physical_inputs` | Overlay bật physical button, không ghi đè profile/input build trước |
| `stm32_controller/M9Input/Inc/m9_local_ack.h`, `Src/m9_local_ack.c` | GPIOE clock, PE4 input/pull-up, main-only polling và existing ACK API; debugger-readable status |
| STM32 `Core/Inc/runtime_profile.h`, `Core/Src/main.c`, `Core/Src/stm32_runtime.c`, `Core/Inc/stm32_app.h` | Flag defaultOFF, init/poll trong USER CODE, build tag riêng và API comment |
| STM32 `.cproject` | Thêm duy nhất `M9_Comm_Physical`, clone Demo_Comm với `STM32_M9_LOCAL_ACK=1`;23 block cũ giữ nguyên byte |
| STM32 `.gitattributes` | Chỉ nhận CRLF của `Core/Src/main.c` trong whitespace check; giữ line endings CubeMX |
| `tests/physical_input/`, conditional fixture hooks ở `tests/{hand_control_input,demo_runtime}` | Tests debounce/binding và actual runtime/Safety recovery với fake HAL/time |
| `tools/verify_m9_physical_input.py` | Targeted tests,3 builds, commands/SDK/compiler/symbols/hashes và preservation |

Không sửa Hand Policy, Bridge Core, RF transport, codec/CRC/COBS, Grant Engine,
Safety FSM hoặc M7/M8 cores. Motion Controller không được link vào profile mới.
Các observation flags/entry points giữ nguyên; physical flag mặc địnhOFF.

## Button semantics

`NEED_RELEASE` sau boot/reset/generation change; chỉ HIGH liên tục20ms mới sang
`RELEASED`. LOW liên tục20ms từ RELEASED mới sang `HELD`. HIGH đầu tiên tại HELD
đưa về NEED_RELEASE, disable và tạo STOP ngay trong lượt đọc; không chờ debounce
nhả hoặc mẫu IMU mới. HIGH/LOW bounce không khôi phục enable. Không blocking
delay, không GPIO interrupt/callback ownership mới.1ms là cadence owner hiện có,
không phải latency/WCET đã đo trên hardware.

| Tình huống | Logical input/result |
|---|---|
| Released, neutral ready | arm0/enable0, neutral REPORT theo Grant |
| Fresh debounced press trong ARM_GATE | Chỉ xét nếu neutral fresh, neutral qualification cùng generation, policy đã thấy ARM nhả, current Grant unused/age<20ms, không blocked/fault |
| Eligible ARM press | arm1/enable0; adapter vẫn đòi sample mới strictly after Grant để tạo ARM_EDGE |
| Press ngoài điều kiện hoặc bắt đầu trước ARM_GATE | Bỏ cạnh, NEED_RELEASE; không gửi ARM về sau chỉ vì nút vẫn giữ |
| ARM chưa submit thành công mà đổi/expire Grant | Hủy logical press; không mang cạnh sang Grant mới. RF busy/ARM fail cần thao tác mới |
| Giữ sau ARM, nhận RUN từ STM32, valid directional gesture | arm1/enable1 → ENABLE_HELD; không tạo START/ARM mới mỗi REPORT |
| Giữ ở neutral RUN | enable0 theo neutral semantics. Nếu đã tạo direction thì neutral dừng/khóa theo policy hiện hữu |
| Nhả, invalid/stale khi đang direction, timeout hoặc fault | STOP/invalidate hiện hữu, direction khóa; release/press mới và authorization mới mới được chạy lại |

Không gán raw `arm=enable=held`. Button binder chỉ diễn giải input, không cấp
Grant hoặc tự tiến RUN. ARM đủ điều kiện được gắn với **current seq/generation**;
nếu sample mới không đến trước khi token hết hạn/đổi thì bị bỏ. Một lần nhấn có
thể bị từ chối vì cửa sổ Grant/input không phù hợp; cần nhả và nhấn lại, không
cất cạnh để tự ARM sau. MAC ACK không chứng minh STM32 chấp nhận.

## Local ACK PE4

`m9_local_ack_init()` chỉ cấu hình PE4 trong profile mới: input, GPIO_PULLUP,
không EXTI. Main-loop gọi poll sau `demo_runtime_step()`. Debounce20ms, giữ nút
khi boot không tạo ACK; bắt buộc quan sát HIGH20ms rồi LOW20ms. Deliver cả mức
nhấn/nhả qua `stm32_app_demo_ack_input()`, một lần mỗi transition, không retry
một cạnh sớm/bị từ chối. Guard main/unmasked áp trước GPIO/API; không ACK từ ISR.

API và Safety vẫn quyết định: fault conditions đã hết, transport/session/epoch
hợp lệ, neutral fresh từ batch trước, ACK mới và atomic closure. `delivered` chỉ
là API delivery, không phải fault-clear acknowledgment. Recovery thành công về
WAIT_NEUTRAL/new epoch; vẫn cần neutral và ARM mới. Output luôn inhibited.

Host regression ghi một giới hạn **hiện hữu**: ACK đổi epoch lúc GRANT UART còn
active có thể gây certified UART recovery và session GUARD trở lại. Host case
`physical-tx-cancel` tái hiện1 recovery; healthy HELLO/neutral về sau không tự dùng
lại ACK đang giữ. Phải sửa điều kiện phiên và nhả/nhấn K0 mới. Không bypass/cached
ACK/đổi scheduling để che hành vi này; không coi đó là electrical timing evidence.
D2 repeated-BUSY recovery/RX_BACKLOG stability vẫn chưa đóng trong task này.

## Verification và artifact preservation

Tái tạo offline từ repository root:

```sh
python3 -B tools/verify_m9_physical_input.py
```

13 suites liên quan, normal + ASan/UBSan: physical_input, hand_control_input,
demo_runtime, hand, bridge, grant_link, control, gesture, mpu6050, espnow,
protocol, bridge_isolation, observation_rf. New Hand fixture12groups/1370checks
mỗi mode, trong đó8groups/808checks của adapter trước vẫn chạy;7 physical ACK
scenarios với actual PE4 adapter + Demo/UART/Grant/Safety source và fake HAL/time.
Bao gồm19/20ms, first-HIGH STOP, bounce, held boot, wrong gesture/no Grant,
unsubmitted ARM, epoch/Bridge reset, invalid/stale, MAC ARM fail, local ACK early/
held/context/fault/recovery và UART cancellation. Counts nguyên văn trong logs.
Không rebuild mọi profile lịch sử.

| Target | Profile/config | Nơi artifacts mới |
|---|---|---|
| ESP32 Hand | defaults + `sdkconfig.m9_hand_control` + `sdkconfig.m9_physical_inputs` | `firmware/esp32_hand/build/m9_physical_inputs/` |
| ESP32 Bridge | defaults + `sdkconfig.m9_hand_control` | `firmware/esp32_bridge/build/m9_physical_inputs/` |
| STM32F407VET6 | `M9_Comm_Physical`, DEMO1/LOCAL_ACK1, optional traces OFF, hard output inhibit | `firmware/stm32_controller/build/m9_physical_inputs/artifacts/` |

STM32 build dùng isolated source/workspace trong `/tmp`, không ghi metadata hoặc
artifact các profile gốc. ESP builds dùng SDKCONFIG mới riêng; không chạy tool
verification cũ để ghi đè evidence/image M9 trước. Compiler versions/exit codes,
resolved flags, source/test hashes, actual command logs, ELF/BIN/bootloader/partition
hashes nằm trong [evidence](evidence/M9_PHYSICAL_INPUT/verification.json).
Preservation entry manifest giữ2005 artifact/config files và2 metadata files;
final verification kiểm byte/hash không đổi, cộng23 XML configuration blocks cũ.
Lượt phát triển từng gặp stale sanitizer binary do fixture đang compile khi được
cập nhật; giữ log `development_cached_fixture.txt`, final physical suite force
fresh compilation. Không dùng kết quả cached đó làm PASS evidence.

## Wiring và hardware runbook — chờ operator thực hiện

| Kết nối | Đấu dây/điều kiện |
|---|---|
| Hand GPIO27/G27 | Một nhóm tiếp điểm nút đã đo |
| Hand GND | Nhóm tiếp điểm còn lại; nhấn nối GPIO27→GND |
| GPIO27 pull-up | Internal firmware ON; external10k lên3V3 khuyến nghị nhưng chưa xác nhận lắp, không lên5V |
| MPU6050 | Giữ21 SDA/22 SCL/3V3/GND như checkpoint |
| STM32 K0 | Nút onboard PE4→GND đã đo; không cần thêm dây button; internal pull-up trong profile mới |
| STM32 PA2→BridgeGPIO16 | UART STM TX→Bridge RX |
| BridgeGPIO17→STM32 PA3 | UART Bridge TX→STM RX,115200 8N1 |
| GND STM32/Bridge | Common logic GND; Hand có thể cấp USB riêng qua RF |

1. Sau review/authorization hardware riêng: VM tháo vật lý, xác minh board/ports,
   hashes/profile đúng3 images mới. Không dùng M7 powered bench hoặc observation
   image. Operator flash từng board bằng quy trình hiện có; task này chưa flash.
2. Với logic cấp nguồn, đo GPIO27 và PE4 nhả gần3V3/nhấn gầnGND; lưu giá trị thực.
   Không chạm hai chân cùng nhóm của tactile; xác nhận nhả không còn nốiGND.
3. Boot khi giữ Hand và K0: không ARM/ACK. Nhả cả hai, giữ glove neutral tới cal1/
   ready. Kiểm HELLO/PROBE/neutral REPORT, RF peer/channel6, boot IDs và lỗi UART/RF.
4. Khi FAULT_LATCHED chỉ còn chờ ACK, active_faults0 và neutral mới: nhấn K0 mới.
   Quan sát WAIT_NEUTRAL/new epoch rồi neutral→WAIT_ARM/ARM_GATE. Nếu GUARD trở lại,
   chờ phiên khỏe/neutral fresh và thực hiện nhả/nhấn mới; không ép clear counters.
5. Nhả Hand ổn định rồi nhấn ở neutral/ARM_GATE. Chỉ sau STM32 RUN mới nghiêng
   hướng khi tiếp tục giữ. Kiểm ARM report, RUN phase, direction REPORT và STM32
   logical state; **motor_enabled0/output_inhibited1/setpoints0 luôn giữ**.
   Nếu press bị bỏ, nhả/nhấn lại sau khi xem Grant/neutral/RF state; không auto retry.
6. Thả khi đang logical MOVING, thử bounce/nhấn lại khi còn nghiêng, held reset/
   reconnect, invalid/stale sensor và mất link có kiểm soát. STOP/timeout phải khóa
   hướng, không auto resume; recovery/fault cần đầy đủ lifecycle mới. Lưu logs liên
   tục cả3 board và input thao tác; không suy measured latency từ log rate1Hz.

Chỉ expected criteria, chưa là hardware PASS. Không gọi debugger function để ACK,
không kích hoạt motor hoặc Motion Controller. MOTOR-STARTUP-01 vẫn OPEN;
duty200‰/startup440ms/Kp4/Ki10 không đổi; không mock obstacle CLEAR cấp quyền motor.
