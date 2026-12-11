# M9 — Three-board hardware integration closeout

10/12/2026 · **PARTIAL HARDWARE CHECKPOINT — RX_BACKLOG BLOCKS FULL AUTHORIZATION**.
Operator chọn **“Chốt evidence với firmware hiện tại”** sau khi nhận báo cáo ACK
thật đã clear latch rồi RX_BACKLOG làm latch lại. Không sửa source, rebuild,
flash artifact khác hoặc mở rộng sang Motion/Motor. Đây không phải full M9 PASS.

## 1. Firmware, board identity và phạm vi

Đọc [physical-input runbook](M9_PHYSICAL_INPUT_ACK.md),
[Hand input/RF checkpoint](M9_HAND_CONTROL_INPUT_RF.md) và software evidence.
Cả3 image, ELF/map/bootloader/partition liên quan,2 SDKCONFIG và203 source/profile
hashes khớp [software checkpoint](evidence/M9_PHYSICAL_INPUT/verification.json)
trước và sau hardware session; **không build lại**. Không ghi đè artifact/evidence cũ.

| Board | Nhận diện trực tiếp | Profile / app BIN SHA256 |
|---|---|---|
| Hand | ESP32-D0WD-V3 rev3.1, MAC `38:18:2B:2E:E9:D4`; USB path `0:4`, ttyUSB0 tại phiên này | M9 control + physical overlay; `66673093a4f0e46d72b91c2cd60cc34708d935b17e16bccee343ba59eccd9d9c` |
| Bridge | ESP32-D0WD-V3 rev3.1, MAC `38:3E:51:CB:11:DC`; USB path `0:2`, ttyUSB1 tại phiên này | M9 control; `f6e17d083a5772fe813c411fd6eb8e70a77ba913be2f8912ba85776816072bc6` |
| STM32 | ST-LINK `37FF71064E57343643E71443`; ID0x413, Cortex-M4,512KiB, operator board F407VET6 | M9_Comm_Physical; `661187b320d4994703579107e93b87cd6d6fdeae1b0451899192cd9859e02b7c` |

Hai CP2102 cùng USB serial `0001`, nên `by-id` bị collision. MAC được đọc trước
flash rồi dùng `by-path`, không đoán board từ ttyUSB index. Một lần nhận diện
Bridge có cảnh báo crystal estimate; lần flash nhận40MHz, không đổi cấu hình clock
và không kết luận root cause từ estimate đó. STM32 CLI chỉ xác nhận device family;
package/board VET6 dựa operator/source, không suy ra chỉ từ ID0x413.

Tool thực thi: esptool4.13.0, STM32CubeProgrammer2.23.0. Flash STM32→Bridge→Hand,
mỗi board có download/hash verification success và reset khởi động firmware.
Raw command/exit-code logs trong session; không mass erase hoặc option-byte change.
Bootloader header có thể được esptool chuẩn hóa theo flash_args; file hashes là
artifact identities và tool verification là bằng chứng programming, không tuyên
bố đã SHA256-readback toàn bộ flash. App BIN identities ở bảng trên được giữ nguyên.

## 2. Operator confirmation và điện áp nút

Operator xác nhận trước flash: **VM tháo vật lý**, PA2→BridgeGPIO16,
BridgeGPIO17→PA3 và commonGND đúng. Hand NO button đã nối GPIO27→GND.

| Kiểm tra | Nguồn kết quả | Thả | Nhấn |
|---|---|---:|---:|
| Hand GPIO27→GND | Operator đo bằng đồng hồ |3.2V|0V|
| STM32 K0/PE4→GND | Operator đo bằng đồng hồ |3.2V|0V|

Firmware ghi nhận Hand presses bị từ chối khi PROBE, không ARM; local ACK cuối
presses4/releases4/delivered8, held0. `delivered` là API delivery, không phải8
fault-clear successes. SWD đọc PE4 HIGH lúc nhả. Probe voltage3.29V là một dữ
liệu khác, không thay phép đo GPIO của operator. External Hand10kΩ vẫn chưa xác
nhận lắp; firmware dùng internal pull-up. Không thay pin/peripheral/.ioc.

## 3. Kết quả hardware đã quan sát

| Nhóm | Kết quả và giới hạn |
|---|---|
| Flash đúng3 firmware | **FLASHED / TOOL VERIFIED**; đúng MAC/probe và hashes |
| Startup/default output | RAM: unarmed, inhibited1, motor_enabled0, setpoints0; không phải đo điện motor |
| IMU/calibration | Capture đầu cal0/no REPORT được giữ. Hai lần reset Hand rõ ràng sau operator giữ Neutral cho cal1/NEUTRAL,51samples,0 window restarts |
| HELLO/GRANT | Bridge UART RX/PROBE và Hand grants/epoch/seq tăng, RF downlink thật |
| Neutral REPORT | Gesture neutral thật tạo REPORT, Bridge RF RX và UART REPORT completion tăng |
| GPIO27/K0 input | Operator voltage + firmware input counters xác nhận basic binding trên board |
| Local ACK acceptance | Một cạnh K0 được quan sát làm FAULT_LATCHED→WAIT_NEUTRAL/new epoch, rồi RX_BACKLOG latch lại |
| Full Neutral→ACK→ARM→RUN | **BLOCKED / NOT VERIFIED**; không có WAIT_ARM/ARMED_IDLE/MOVING trong các samples |
| Bốn hướng điều khiển khi giữ nút | **NOT RUN**; chưa thiết lập RUN, không quy classifier/history thành control PASS |
| Active release→STOP/revoke | **NOT RUN** trong authorized motion; watchdog STOP counters không thay bài thử này |
| Held-at-boot / controlled disconnect-reconnect | **NOT RUN** như test đầy đủ; spontaneous RF reset/recovery có log nhưng không thay controlled lifecycle test |

Trong một capture, pose sau thao tác đo đã lệch reference khoảng+10° pitch, vượt
neutral±6°. Firmware chuyển INVALID/need_neutral và ngừng REPORT, không dùng mẫu
cũ. Sau operator xác nhận lại Neutral, reset Hand lấy reference mới; không auto
recalibration trong firmware hoặc thay thresholds. Các boot/capture được phân
biệt, không gộp counter khởi động lại thành delta của một session.

## 4. Lỗi integration: symptom → hypothesis → check → result → conclusion

**Symptom:** Hand Grant watchdog/STOP và STM32 recovery/epoch changes xuất hiện
khi có REPORT; local ACK không giữ được tiến trình tới ARM/RUN.

**Hypotheses:** UART physical framing, backlog/scheduling/episode bookkeeping,
ACK epoch cancellation hoặc RF callback fault. Đây là các khả năng khác nhau;
không mặc định D2 là root cause của tất cả recovery.

**Checks/results:**

- UART registers đọc trực tiếp: PA2/PA3 AF7, USART2 BRR0x8B, CR1/2/3 phù hợp
  nominal115200 8N1/HSI16MHz. Không đo actual waveform/frequency bằng scope.
- Có HAL framing history (`last_hal_error=4`). Tuy nhiên cửa sổ không REPORT
  từ tick890331→965133ms (**74802ms**) giữ HAL errors6532 và recoveries3643 không
  đổi. Trong khi đó HELLO/UART packets vẫn tiến. Không kết luận dây hiện tiếp tục
  hỏng chỉ từ counter tích lũy.
- Sau REPORT trở lại, snapshot tick1023930ms: HAL errors vẫn6532, recoveries3651,
  requested/cancel cause377→385. Tương quan với REPORT, chưa là isolated A/B test
  hoặc chứng minh nguyên nhân scheduling/budget cụ thể.
- Snapshot Grant cancel có origin RX_BACKLOG; giữ nguyên `first`, cut, timestamp,
  count arrays và source ABI. Không xóa/reset counters để lấy PASS.
- Raw Bridge logs cũng có RF fault8/software-reset episodes. Phân tích stability
  phải giữ chúng, không chỉ lấy các boot có ready/fault1/0. Một số xảy ra trong
  giai đoạn flash/reset peer; không khẳng định mọi episode có cùng nguyên nhân.

**ACK thật, bằng firmware samples:**

| STM32 tick | State / reason | Active faults | ACK presses/releases | Epoch suffix |
|---:|---|---:|---|---|
|1413917|FAULT_LATCHED / historical GUARD|0|3/3|23ca|
|1414172|**WAIT_NEUTRAL / NONE**|0|4/3,held1|23cb|
|1414423|**FAULT_LATCHED / RX_BACKLOG**|32 GUARD|4/4,held0|23ce|

251ms là khoảng cách giữa hai samples, **không phải ACK response hoặc fault
latency**. Không biết các trạng thái ngắn hơn khoảng sampling250ms có xảy ra hay
không; không tuyên bố WAIT_ARM đã đạt. Hai observers thu tổng1060 live samples,
đều inhibited1/motor_enabled0/left0/right0, state chỉ1 hoặc5. Live SWD reads không
phải atomic frozen snapshots; observer có thể ảnh hưởng workload/timing. Không
suy WCET, electrical shutdown hoặc physical safety từ các samples này.

**Conclusion:** Physical ACK binding và ít nhất một authorized latch-clear đã
được quan sát; **RX_BACKLOG tái latch là blocker thực nghiệm cho full M9 control**.
Root cause cụ thể của backlog và D2 repeated-BUSY recovery **chưa được xác nhận**.
Không tăng timeout, bỏ cut/guard, auto ACK/ARM hoặc thay quyền để vượt lỗi.

**Fix:** Không thực hiện, theo quyết định operator chốt firmware hiện tại.
Đúng một bước tiếp theo khi được mở task mới: tái hiện và sửa riêng RX_BACKLOG
trên STM32 communication path bằng evidence này, rồi lặp ACK→ARM/RUN VM-OFF;
không redesign hệ thống hoặc chuyển sang Motion/Motor.

## 5. Trạng thái kết thúc và preservation

Final tick1683782ms: FAULT_LATCHED, historical reason RX_BACKLOG, active GUARD32,
armed0, decision_motion_permit0, inhibited1, motor_enabled0, setpoints0;
K0 held0. Runtime tự báo time_faults0/missed_deadlines0/max_safety_ms5 tại snapshot,
không là independent timing measurement.

Final UART:1450736 RX bytes,47081 packets,rx_rejected0/overflow0/arm_errors0;
HAL callback error count6540, recoveries4289, recovery_failures0;
TX queued/start71003,TC71002,fail1. Native recovery causes stream3270 và
requested/cancel1019. Đây là counters từ boot (bao gồm programming/peer-reset
transients), không là số lỗi trong một steady run hoặc mỗi loại root cause.

Cả hai serial captures đã đóng; không còn monitor/observer task của phiên đang
chạy. Board có thể tiếp tục chạy firmware và recovery policy hiện hữu; không có
command/ACK/ARM tự động đang được gửi từ host. VM tiếp tục ngắt theo operator.
MOTOR-STARTUP-01 OPEN, duty200‰/startup440ms/Kp4/Ki10 giữ nguyên; không Motion,
powered/ground movement, obstacle mock CLEAR hoặc physical motor safety claim.

Source/profile/artifact hashes vẫn khớp checkpoint, branch/HEAD không đổi,
index trống, không stage/commit/push. Các thay đổi hardware session chỉ là
evidence và tài liệu/status; working tree trước đó đã có implementation M9
được operator chấp nhận nhưng chưa commit.

## 6. Evidence

[Session README](evidence/M9_THREE_BOARD_HARDWARE/session_20261210_01/README.md),
[machine summary](evidence/M9_THREE_BOARD_HARDWARE/session_20261210_01/summary.json),
[SHA manifest](evidence/M9_THREE_BOARD_HARDWARE/session_20261210_01/manifest.json).

Raw serial `.raw`, nguyên văn `.txt`, line JSONL với host-read UTC + monotonic
time; raw CLI/memory words, command/cwd/exit-code records; ELF-derived layouts,
per-sample decoded data, operator voltage replies, MAC/probe identities và exact
operational helper copies được lưu lâu dài. Host timestamps là thời điểm đọc/
command, không phải on-air timestamp. Không có raw on-wire RF/UART packet capture;
packet-level evidence hiện là phase/epoch/sequence/counters và firmware states.
Partial/unparsed serial prefixes được giữ, không dùng làm count trial mới.
