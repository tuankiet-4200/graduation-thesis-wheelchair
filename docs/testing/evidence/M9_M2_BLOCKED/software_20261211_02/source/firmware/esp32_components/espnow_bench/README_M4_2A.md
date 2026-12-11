# M4.2A — ESP-NOW bench hai board

Ngày 23/11/2026. Base: `main`, `01cb502fb6cff55cfe69da989389e96c1257b49a`.
**Source/host/target build PASS; chưa flash, chưa có hardware PASS.**
M4.1 vẫn là Functional PASS / Stability Pending; task này không sửa RX_BACKLOG/D2.

## Phạm vi và traffic

Hand → RF raw M1 REPORT neutral → Bridge → echo đúng raw → Hand.
Không có UART forwarding, GRANT giả gửi STM32, gesture input, ARM/RUN hay motor.
Echo là cơ chế thử ứng dụng riêng của M4.2A, **không phải message/ACK mới của protocol**.
REPORT echo không phải ingress hợp lệ của Hand vận hành; không đưa vào FSM Hand sau này.

- Một request danh định mỗi 100 ms, không catch-up/retry; input luôn STOP + flags0.
- Raw28 byte: version1/type REPORT/source GESTURE/epoch1, seq bắt đầu1,
  tx_boot_id entropy-backed của Hand. Payload/sequence xác định; boot ID thay đổi theo boot.
- Epoch1 chỉ là fixture bench, không phải runtime epoch do STM32 cấp.
- Bridge kiểm đúng source/destination MAC, channel, raw length/CRC/schema,
  neutral-only, cùng tx_boot_id trong phiên, sequence modulo32bit (delta trong (0,2^31)).
- Peer restart đổi boot ID: Bridge đếm `wrong_session`, không tự bind lại. Reset
  **cả hai board**, Bridge trước, để bắt đầu phiên bench mới. Đây không phải policy M4.2B.
- Hand chỉ công nhận echo khớp toàn bộ request đang chờ. Duplicate/late/wrong
  echo không tăng replies. `tx_mac_ok` không phải bằng chứng peer đã xử lý packet.
- Wi-Fi STA, channel6 mặc định là lựa chọn bench có thể cấu hình đồng nhất hai board;
  không scan/AP association. Unicast **không mã hóa**, không có xác thực người gửi.
  CRC/MAC allowlist không chống giả mạo. Không dùng cấu hình này cho phần công suất.

## Ownership và giới hạn

`rf_bench.c` là policy C thuần nằm trong component ESP-IDF riêng, dùng M1 trực tiếp.
`rf_bench_idf.c` giữ Wi-Fi/callback/task/queue; không có dependency bridge_core/UART.

| Tài nguyên | Quy tắc |
|---|---|
| Callback queue | 8 event, storage tĩnh; copy tối đa34 byte + MAC src/dst, RSSI/channel, timestamp callback |
| Callback | Không decode, log, chờ queue hoặc gửi tiếp; `xQueueSend(...,0)` |
| RF owner | Task priority3; xử lý tối đa8 event/lượt, yield1ms; UART Bridge giữ priority5 |
| Logger | Priority1, queue overwrite1 snapshot; console không block owner RF/UART |
| TX | Một active raw buffer + một pending echo/request; không overwrite active |
| RX age | Event nằm queue ≥20ms bị bỏ; đây là tuổi queue cục bộ, không phải tuổi đường truyền |
| TX callback deadline | ≥50ms => RF HOLD; raw buffer không được reuse |
| Reply deadline | ≥80ms => reply_timeout, không retry; request tiếp theo vẫn ≥100ms |
| Overflow/immediate send error/unexpected callback | RF HOLD đến full reset, UART Bridge tiếp tục độc lập |
| MAC send failure | Đếm riêng, không retry packet; gửi request mới theo cadence nếu không fault |

Callback metadata của IDF chỉ sống trong callback nên được copy đầy đủ phần cần dùng.
Queue FreeRTOS đồng bộ việc publish event; spinlock chỉ giữ flags/ticket, không bao quanh
SDK send, codec hoặc logging. Peer/role bất biến sau init. Owner duy nhất sửa core/status.
`g_rf_bench_status` dành cho debugger đọc khi halt toàn target; không phải snapshot
nguyên tử để task khác đọc trực tiếp. Logger dùng queue copy đồng bộ.

IDF send callback không chứa application ticket. Adapter chỉ gán ticket đang outstanding
với giả thiết contract SDK có một completion cho mỗi send được chấp nhận. Không gửi kế
tiếp trước khi owner tiêu thụ completion. Nếu timeout/lỗi làm không xác định ownership,
adapter không restart/reuse trong cùng boot. Ticket không wrap: UINT32_MAX => HOLD.
Host token tests không chứng minh driver vật lý sẽ không phát callback bất thường.

Boot ID được lấy **trước Wi-Fi** bằng SAR entropy enable/fill/disable. Không thay cách
khởi tạo Bridge. RF startup xảy ra trước `br_init()` bắt đầu tính thời gian UART service.
Không tự erase NVS khi init lỗi. Framework Wi-Fi/NVS vẫn dùng heap nội bộ ESP-IDF;
application buffers/queues/tasks đều có storage tĩnh. Wi-Fi load/heap/stack/latency
thực tế chưa đo trên board.

## Files thay đổi

| File | Mục đích |
|---|---|
| `firmware/esp32_components/espnow_bench/{CMakeLists.txt,Kconfig,include/rf_bench.h,rf_bench.c,rf_bench_idf.c}` | Component riêng, cấu hình peer/channel, portable policy và adapter IDF |
| `firmware/esp32_bridge/CMakeLists.txt`, `main/CMakeLists.txt` | Link component chung, không copy codec |
| `firmware/esp32_bridge/main/app_main.c` | Gọi RF startup sau entropy, trước UART core; không sửa UART loop/core |
| `firmware/esp32_bridge/sdkconfig.m4_2a` | Profile opt-in RF; peer để trống |
| `firmware/esp32_hand/{CMakeLists.txt,sdkconfig.defaults,main/CMakeLists.txt,main/app_main.c,components/protocol/CMakeLists.txt}` | Project ESP32 Hand tối thiểu và link M1 source |
| `tests/espnow/{Makefile,test_rf_bench.c}` | Deterministic host fixtures |
| README này | Kết quả thực thi, giới hạn và hướng dẫn hardware |

Không sửa STM32, M1/M2, protocol specification, PROJECT_STATUS.md hoặc voice branch.
Bridge tracked `sdkconfig` giữ nguyên. RF mặc định OFF cho Bridge baseline; build
M4.2A dùng sdkconfig riêng dưới `build/m42a`. Không có MAC phần cứng tự đặt trong source.

## Kết quả thực thi

Lệnh host từ repository root:

```sh
make -C tests/espnow test sanitize
for suite in protocol control stm32_app runtime usart2 grant_link rx_commit slicing rx_trace bridge uart_profile; do
    make -C "tests/$suite" test sanitize || break
done
```

Tất cả suites trên đã chạy normal và ASan/UBSan, exit0. Các dòng kết quả chính:

| Suite | Kết quả thực |
|---|---|
| ESP-NOW bench mới | `ESP-NOW bench: 11 tests PASS, 2210 checks` (cả hai binary) |
| Protocol | 17 tests, 1.344.177 checks |
| Control / STM32 app | 25/22.132; 5/150.304 |
| Runtime | Runtime, admission, platform, deadline, scheduler/work fixtures PASS |
| USART2 | Transport, fault, binding, publication, trace fixtures PASS |
| Grant Link | 30/97.304; POST15/8.900 trace0, POST15/9.285 trace1 |
| Atomic RX | 27/9.746 |
| Slicing / RX trace | 7/3.372; 8/5.163 |
| Bridge | 19/380 + STM32 simulation3/35.252 |
| UART profiler | 8 scenarios /48 checks |

RF tests: 300 synthetic round trips; raw/CRC/truncated/oversized/wrong peer;
reject hướng/ARM; duplicate/reorder/wrap/session reset; một active+một pending;
overflow HOLD; deadline49/50, reply79/80; immediate send failure/MAC failure;
late/wrong token callback; tick wrap; RX age19/20; malformed traffic rồi valid.
FreeRTOS queue implementation, Wi-Fi callback concurrency và RF medium không được
host test mô phỏng như driver thật; cần board logs. Không gán các tests này là WCET.

SDK thực: `/home/kietnt/esp/esp-idf`, tag v5.4.1; target esp32;
compiler `xtensa-esp32-elf-gcc` esp-14.2.0_20241119, `-Og`.
Đã build Hand RF ON, Bridge RF ON và Bridge RF OFF compatibility, đều exit0.
Config RF ON: channel6, peer rỗng (discovery); FreeRTOS1000Hz.
Bridge UART2 TX17/RX16 và BOARD_CONFIRMED=y lấy từ baseline sdkconfig.

Lệnh build thực (biến ROOT là đường dẫn tuyệt đối repo):

```sh
. /home/kietnt/esp/esp-idf/export.sh
ROOT=/home/kietnt/Projects/graduation-thesis-wheelchair
idf.py -C "$ROOT/firmware/esp32_bridge" -B "$ROOT/firmware/esp32_bridge/build/m42a" -DSDKCONFIG="$ROOT/firmware/esp32_bridge/build/m42a/sdkconfig" build
idf.py -C "$ROOT/firmware/esp32_hand" -B "$ROOT/firmware/esp32_hand/build/m42a" -DSDKCONFIG="$ROOT/firmware/esp32_hand/build/m42a/sdkconfig" build
idf.py -C "$ROOT/firmware/esp32_bridge" -B "$ROOT/firmware/esp32_bridge/build/m41_compat" -DSDKCONFIG="$ROOT/firmware/esp32_bridge/build/m41_compat/sdkconfig" build
```

Lượt build đầu dùng `-B build/m42a` từ root đã trùng thư mục giữa hai project và
CMake fail; không phải firmware compile failure. Đã chuyển sang absolute build dirs
như trên, build lại thành công. Không dùng output ở `ROOT/build/m42a`.
Configure có warning Kconfig upstream `BTDM_CTRL_CONTROLLER_DEBUG_MODE_1` về
`visible if`; không có C compiler warning/error trong build thành công.
Logs phiên này ở `/tmp/m42a_*_tests.log`, `/tmp/m42a_{hand,bridge}_build2.log`,
`/tmp/m42a_{hand,bridge}_final.log`, `/tmp/m42a_bridge_compat.log` (file tạm, không commit).

ELF SHA256 tại lúc hoàn tất (peer vẫn rỗng; menuconfig/rebuild sẽ đổi hash):

```text
Hand build/m42a/wheelchair_hand_m4_2a.elf
ede277f2d49ed64d68bb3daec0d00b24b22b68bc7cbc3f52a892a77bc059adc5
Bridge build/m42a/wheelchair_bridge_m4_1.elf
ca99114432ee254ac477797e20b2f0a428f6de44556490ace79c45501155d180
Bridge build/m41_compat/wheelchair_bridge_m4_1.elf
bc0e17e052d1b133be9c06427e31d486f1e3743d51d9312a029fe92806a89fef
```

GNU size text/data/bss: Hand634482/114292/27097; Bridge652086/119964/33761.
Đây là ELF section accounting, không phải runtime heap/stack watermark hay tổng RAM
thực tiêu thụ. Chưa flash hoặc đo board trong phiên này.

## Quy trình hardware — người dùng thực hiện

### 1. Nhận diện và build discovery

Tắt nguồn trước khi tháo dây. Bắt đầu với hai ESP32 cấp USB riêng, tách tín hiệu
UART khỏi STM32 để cô lập RF; không nối motor. Không thay firmware STM32.
Bridge là Type-C ESP-32D; Hand là board ESP-32 trên shield. Cắm từng board và ghi
port/serial tương ứng; chưa suy danh tính từ `/dev/ttyUSB0` cố định.

```sh
ls -l /dev/serial/by-id/
. /home/kietnt/esp/esp-idf/export.sh
# Gán bằng kết quả thực; không dùng các placeholder làm port.
HAND_PORT=/dev/serial/by-id/REPLACE_WITH_ACTUAL_HAND
BRIDGE_PORT=/dev/serial/by-id/REPLACE_WITH_ACTUAL_BRIDGE
python -m esptool --chip esp32 --port "$HAND_PORT" chip_id
python -m esptool --chip esp32 --port "$HAND_PORT" flash_id
python -m esptool --chip esp32 --port "$BRIDGE_PORT" chip_id
python -m esptool --chip esp32 --port "$BRIDGE_PORT" flash_id
```

Các lệnh trên vào bootloader/reset board; Codex chưa chạy chúng. Xác nhận chip esp32
và flash phù hợp trước flash. Build đang dùng mặc định flash2MB DIO40MHz, không phải
khẳng định dung lượng module thực. Không erase-flash/NVS để xử lý lỗi một cách tự động.

Build dirs ở phiên này đã có sẵn. Nếu tái tạo từ checkout mới:

```sh
ROOT=/home/kietnt/Projects/graduation-thesis-wheelchair
HAND="$ROOT/firmware/esp32_hand"
BRIDGE="$ROOT/firmware/esp32_bridge"
mkdir -p "$HAND/build/m42a" "$BRIDGE/build/m42a"
# Chỉ lần đầu, khi file đích chưa tồn tại; giữ cấu hình UART baseline.
test -f "$BRIDGE/build/m42a/sdkconfig" || cp "$BRIDGE/sdkconfig" "$BRIDGE/build/m42a/sdkconfig"
idf.py -C "$BRIDGE" -B "$BRIDGE/build/m42a" -DSDKCONFIG="$BRIDGE/build/m42a/sdkconfig" menuconfig
idf.py -C "$HAND" -B "$HAND/build/m42a" -DSDKCONFIG="$HAND/build/m42a/sdkconfig" menuconfig
```

Trong `Component config → M4.2A isolated ESP-NOW bench`: enable cả hai,
channel6 cả hai, peer để trống ở discovery. Không sửa UART. Hand sdkconfig.defaults
đã enable RF; Bridge cần opt-in. `sdkconfig.m4_2a` cũng có các giá trị profile này,
nhưng defaults không override sdkconfig đã tồn tại — dùng menuconfig để xác nhận.

### 2. Flash discovery và lấy MAC STA thật

```sh
idf.py -C "$HAND" -B "$HAND/build/m42a" -DSDKCONFIG="$HAND/build/m42a/sdkconfig" build
idf.py -C "$BRIDGE" -B "$BRIDGE/build/m42a" -DSDKCONFIG="$BRIDGE/build/m42a/sdkconfig" build
idf.py -C "$HAND" -B "$HAND/build/m42a" -p "$HAND_PORT" flash monitor
```

Terminal khác, export IDF và gán ROOT/BRIDGE/BRIDGE_PORT như trên:

```sh
idf.py -C "$BRIDGE" -B "$BRIDGE/build/m42a" -p "$BRIDGE_PORT" flash monitor
```

Thoát monitor bằng Ctrl+]. Ghi dòng `role=HAND/BRIDGE STA=...` — đây là Wi-Fi STA MAC
thật, không phải MAC Bluetooth/AP. Discovery chưa khởi tạo RF link hoặc gửi packet.

### 3. Cấu hình peer và chạy30s

Mở lại hai lệnh menuconfig: Hand peer = STA MAC Bridge, Bridge peer = STA MAC Hand.
Giữ cùng channel. Build và flash lại bằng các lệnh trên. Không commit MAC/keys cá nhân.
Reset Bridge trước, chờ `ready`; sau đó reset Hand. Log cả hai terminal từ trước reset.
Có thể dùng `script` để lưu nguyên console:

```sh
# Mỗi board một terminal, đặt PORT/APP bằng port/path thật đã xác nhận.
PORT="$HAND_PORT"; APP="$HAND"
script -q -c "idf.py -C '$APP' -B '$APP/build/m42a' -p '$PORT' monitor" /tmp/m42a_hand_serial.txt
# Terminal Bridge dùng PORT="$BRIDGE_PORT", APP="$BRIDGE" và file log riêng.
```

Nếu monitor reset board khi mở, mở Bridge trước Hand; bắt đầu phiên sau reset cuối
cùng. Đo30s theo thời gian thực từ Hand ready, lưu log trước và sau mốc. Khoảng300
requests là giá trị danh định, không phải số đo hoặc điều kiện ép đủ300.
Không suy loss rate từ hai snapshot khác thời điểm; Hand `replies` chứng minh round trip.

### 4. Logs mong đợi — mẫu định dạng, KHÔNG phải log đo

```text
rf_m42a: role=HAND STA=<actual> channel=6 UNENCRYPTED BENCH ONLY boot=<nonzero>
rf_m42a: peer unset/invalid/self: discovery only, no Wi-Fi TX; configure actual other STA MAC
# Sau cấu hình đúng:
rf_m42a: ready local=<actual> peer=<actual> STA channel=6 raw REPORT/echo only, NO UART forwarding
rf_m42a: role=HAND fault=0 TX=<increasing> MACok/fail=<...> RXvalid=<...> replies=<increasing> lastseq/reply=0/<seq> session=0000000000000000
rf_m42a: role=BRIDGE fault=0 TX=<echo count> MACok/fail=<...> RXvalid=<increasing> replies=0 lastseq/reply=<seq>/0 session=<Hand boot ID>
```

Hand `last_seq/session_id` không dùng (0); dùng `last_reply_seq` và boot ID startup.
Bridge `last_seq/session_id` là request cuối đã chấp nhận. Trong lượt danh định,
counters reject/overflow/senderr/TXtimeout/replytimeout/stale_cb mong đợi0; ghi số
thực nếu khác, không reset để làm đẹp kết quả.

### 5. Checklist nghiệm thu và kiểm tra âm

- [ ] Hai board có ready, STA MAC/peer/channel đối xứng, boot ID khác0.
- [ ] Bridge RXvalid/last_seq tăng; session_id đúng Hand boot ID.
- [ ] Hand replies/last_reply_seq tăng, chứng minh echo ứng dụng hai chiều.
- [ ]30s danh định không fault/overflow/timeout/reject bất thường; lưu hai logs, cấu hình,
  ELF hash, thời lượng và counters. Nếu có lỗi, ghi FUNCTIONAL ONLY/FAIL tương ứng,
  không tuyên bố RF reliable hoặc packet loss rate từ snapshots lệch nhau.
- [ ] Host negative tests PASS riêng: corrupt/invalid/duplicate/reorder/stale/token.
  Firmware hiện không có chế độ tự tiêm các gói này; **chưa hardware-verified** các ca đó.
- [ ] Thử có kiểm soát: tắt Bridge5s rồi bật lại. Hand có MACfail hoặc replytimeout,
  không có replies giả; có thể tiếp tục cùng boot ID nếu RF không HOLD. Nếu HOLD,
  reset cả hai theo thứ tự. Không cam kết callback timeout sẽ tự phục hồi.
- [ ] Reset Hand riêng khi Bridge vẫn chạy: Bridge wrong_session tăng, không echo
  phiên mới; reset cả hai để mở phiên mới. Đây là policy bench đã định nghĩa.
- [ ] Sai peer/channel: ghi actual config và logs, không có application replies;
  sửa config/reset để khôi phục. Không coi lần sai peer không có RX là kiểm thử CRC.

Debug nếu có JTAG: `g_rf_bench_status` và các fields `fault`, `tx_started`,
`tx_mac_ok`, `tx_mac_fail`, `rx_valid`, `replies`, `last_seq`, `last_reply_seq`,
`session_id`, `overflow`, `send_errors`, `tx_timeouts`, `reply_timeouts`,
`duplicate`, `reordered`, `wrong_session`, `stale_callbacks`. Serial là đường chính.

Sau khi RF bench PASS mới thử đồng thời với UART M4.1 bằng dây đã xác minh, motor
vẫn inhibit. RF task/Wi-Fi có thể ảnh hưởng service gap; theo dõi Bridge UART
`timestamp_ambiguities`, driver errors/overflow và STM32 Safety/Work như baseline.
RX_BACKLOG/D2 cũ vẫn còn; không coi RF PASS là đã giải quyết UART stability.

M4.2B tương lai: thay bench echo bằng Hand grant policy và Bridge forwarding/STOP
priority theo Revision2, test lại boot/session/freshness, không tái sử dụng epoch1
hoặc coi echo REPORT là ingress vận hành. Chưa triển khai trong patch này.
