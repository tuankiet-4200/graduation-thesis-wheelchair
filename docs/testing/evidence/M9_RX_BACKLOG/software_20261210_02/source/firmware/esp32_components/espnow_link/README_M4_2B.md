# M4.2B — Hand policy và Bridge forwarding, host-first

Ngày 26/11/2026. Base `main` / `01cb502fb6cff55cfe69da989389e96c1257b49a`.
Working tree đầu phiên có M4.2A chưa commit; giữ nguyên phần đó, không reset/revert.
Không sửa STM32, M1/M2, protocol specification, PROJECT_STATUS.md hoặc voice worktree.
Không flash/commit/push. Không có ESP-NOW hardware PASS; board đang không sẵn có.

## Contract được đối chiếu

Nguồn: `docs/protocols/PROTOCOL_DESIGN.md` Revision2, Safety FSM, M1 `protocol.h`,
M2 `command_manager.c`, `grant_engine.c`, `safety_fsm.c`, Bridge M4.1 và bench M4.2A.
Wire format/type/source/flags không có mismatch cần thay đổi codec:

| Packet | Source | Raw bytes | Routing/ý nghĩa |
|---|---|---:|---|
| GRANT1 | STM32=3 | 27 | UART→RF; epoch/seq STM32, phase PROBE0/ARM_GATE1/RUN2, Bridge boot ID |
| REPORT2 | Gesture=1 | 28 | RF→UART; echo epoch/seq, Hand boot ID, command, ENABLE_HELD1/ARM_EDGE2 |
| STOP_REQUEST3 | Gesture=1 | 18 | RF→UART, epoch/seq0; independent binding/grant/freshness |
| BRIDGE_HELLO4 | Bridge=2 | 26 | UART only; Bridge boot ID, khoảng100ms |

RF dùng raw; UART dùng M1 COBS. Production không có epoch1 cố định, echo bench hoặc
ACK mới. Bridge decode/re-encode cùng schema M1 giữ nguyên mọi field của packet hợp lệ.

Các điểm quan trọng đã xác nhận bằng source/test:

1. GRANT không mang `issued_at`: Hand/Bridge không thể tự chứng minh TTL80ms STM32.
   Tuổi queue20ms và watchdog Hand80ms là bộ lọc cục bộ bảo thủ, không thay TTL hoặc
   freshness200ms. STM32 vẫn kiểm token, TC, phase, watermark, TTL và atomic cut.
2. Target STM32 hiện giữ `SF_FAULT_GUARD | SF_FAULT_TRANSPORT` và hard output inhibit.
   REPORT có thể được stage, atomic gate có thể hoàn tất nhưng `sf_prepare()` không
   áp ordinary REPORT khi TRANSPORT còn active: **không được hứa neutral binding,
   ARM hoặc RUN trên target hiện tại**. Không clear barrier để làm test PASS.
3. STOP trong FAULT_LATCHED xóa neutral evidence và staged data; không bắt buộc
   đổi epoch. Bridge vẫn cho PROBE/neutral mới sau STOP trong cùng epoch đi qua,
   nhưng không cho REPORT hướng/ARM cũ đi qua. Hand vẫn cần epoch mới để re-arm.
4. Initial design/status có các đoạn cũ về cadence5/M4 chưa bắt đầu. Task này giữ
   checkpoint hiện tại cadence4/max5 và M4.1 Functional PASS / Stability Pending.

## Files và ownership

| Thay đổi M4.2B | Lý do |
|---|---|
| `esp32_hand/components/hand_policy/{hand_policy.c,include/hand_policy.h,CMakeLists.txt}` | Hand policy C thuần, caller-owned static storage |
| `esp32_components/espnow_link/{rf_tx.c,espnow_link.c,include/espnow_link.h,CMakeLists.txt,Kconfig}` | RF transport nhỏ, TX ownership testable, callbacks/queue ESP-IDF |
| `esp32_bridge/components/bridge_core/bridge_core.c`, `include/bridge_core.h` | Opt-in forwarding, latest GRANT/REPORT slots, STOP priority và filters |
| Hand/Bridge `CMakeLists.txt`, `main/CMakeLists.txt`, `main/app_main.c` | Select mode, link component, chạy policy trong owner task, log snapshot |
| Hand/Bridge `sdkconfig.m4_2b` | Profile riêng, peer MAC trống, không đổi baseline sdkconfig |
| `tests/hand/{Makefile,test_policy.c,test_idf.c,idf_shim.h}` | Hand/physical TX contract và actual adapter với SDK mocks |
| `tests/bridge/{Makefile,test_forward.c,test_link.c}` | Forwarding, pure M2, real STM32 source/atomic simulation |
| README này | Contract, actual results và hardware preparation |

`espnow_bench` source/test M4.2A không thay đổi. Adapter production có owner API riêng
vì Bridge phải giữ policy RF và UART **cùng task**; không tái sử dụng task/echo/session
policy của bench. Không thêm dispatcher/event framework tổng quát hoặc Grant authority.
M1 source dùng trực tiếp từ `firmware/common/protocol`, không sao chép codec.

### Hand

- Bind MAC peer cấu hình rõ; bind Bridge boot ID/epoch mới chỉ qua PROBE hợp lệ.
  Đổi session xóa pending/report/ARM state, tăng local generation, khóa hướng.
- Seq mới theo modulo32bit; duplicate/reordered không refresh watchdog. Phase chỉ
  tiến PROBE→ARM_GATE→RUN. RUN cần ARM_EDGE đã submit trong epoch và chưa bị STOP.
- `hp_sample()` phải lấy mẫu mới sau `hp_grant()`, không dùng input cached trước
  grant. Same-ms được phép bởi thứ tự gọi trong một owner. Tối đa một REPORT/grant;
  input invalid/không được phép không tạo REPORT trễ cho cùng token.
- Khi vào ARM_GATE phải thấy ARM nhả rồi cạnh nhấn mới với neutral, enable nhả.
  ARM giữ qua reset/gate không tạo edge. ARM MAC fail tại gate yêu cầu nhả/nhấn lại
  trên **grant mới**, không retry token. MAC success không tự mở khóa hướng.
- STOP khóa hướng, bỏ pending REPORT, tăng generation; slot STOP không age-drop.
  Watchdog ≥80ms từ GRANT mới nhất tạo STOP một lần và block re-arm cùng epoch.
  Neutral thật vẫn có thể REPORT qua PROBE để xác minh phục hồi.
- Physical RF buffer thuộc `rl_tx_t`; Hand token chỉ bảo vệ **logical** ARM/STOP
  state. Callback thuộc generation cũ không thể mở khóa lại.
- Target `app_main` chỉ tạo fresh neutral mock, không có input ARM/direction/IMU/GPIO.
  Host tests có input ARM/hướng để kiểm policy; không phải lệnh chuyển động vật lý.

### Bridge

- `br_forward_enable()` opt-in; mode bench/compat giữ chức năng HELLO/observe cũ.
- GRANT phải đúng Bridge boot ID, seq mới, queue age<20ms. Một RF pending slot
  mới nhất; chỉ dequeue khi RF TX rảnh. Epoch/phase mới loại pending REPORT cũ.
- REPORT phải đúng peer/type/source/CRC/schema, epoch đã thấy, không mới hơn
  GRANT cuối, không trước GRANT đầu của phase, mới hơn REPORT watermark và
  queue age<20ms. Không tự bind Hand boot ID: reset Hand phải tới STM32 để xử lý.
- Đây là **transport filter**, không phải bảng issued grants hay permission.
  Seq nằm trong cửa sổ không chứng minh token đã TX/TC; STM32 kiểm cuối cùng.
- Slot UART: STOP riêng, HELLO riêng, latest REPORT thường. Active frame không
  interleave/cắt ngang; sau active chọn STOP→HELLO→REPORT. REPORT mới có thể
  supersede snapshot chưa gửi; đó không phải queue overflow hay retry.
- STOP xóa pending REPORT/GRANT; không cho REPORT vượt STOP đang chờ/đang phát.
  Trong epoch cũ chỉ PROBE/neutral có seq sau mốc STOP được đi tiếp sau STOP TC.
  Epoch mới mở lại transport filter; chỉ STM32 có quyền cho ARM/motion.
- RF ordinary MAC failure: không retry GRANT; STM32 tự hết hạn nếu không REPORT.
  RX queue loss, TX ownership không xác định/immediate send error/timeout:
  Bridge fault, đóng UART, full ESP32 reset theo đường recovery sẵn có, boot ID mới.
  Hand giữ RF HOLD đến reset. Không có in-place adapter restart/callback reuse.

### Adapter và thời gian

Wi-Fi STA một kênh rõ ràng; peer unicast rõ ràng; channel6 là default bench,
không tự tìm MAC. Entropy SAR boot ID hoàn tất trước Wi-Fi init. Không tự erase NVS.
Raw event queue8, copy tối đa34 byte; callback copy peer/ingress timestamp và kiểm
destination/channel khi metadata còn sống. Codec chạy tại owner, không callback.
Callback-shared flags/ticket dùng portMUX ngắn, queue FreeRTOS publish dữ liệu.
Không parse/log/SDK send trong critical section. Pending normal/STOP sống trong policy,
active raw nằm ổn định trong adapter đến completion hoặc được quarantine đến reset.

Một TX outstanding, deadline50ms cục bộ (engineering setting, kế thừa bench),
ticket không wrap. Callback không có application token trong API IDF: adapter dựa
vào một completion cho mỗi accepted send. Callback muộn sau timeout không tái dùng
buffer/session. Đây là ownership contract, không phải tuyên bố đo latency/WCET.
Overflow là sticky indicator; không phải tổng số RF packets mất.

Bridge owner giữ priority5, Hand owner3; logger priority1 qua overwrite queue1.
Bridge lấy timestamp mới trước `br_poll()` sau xử lý RF để không age packet mới
bằng tick cũ ở đầu loop. Mode cũ giữ thứ tự loop cũ. RF/Wi-Fi interference trên
UART thực chưa đo; STM32 scheduling/deadline không đổi.
Timestamp GRANT ở Bridge vẫn là task observation của UART adapter M4.1, không
phải per-byte ISR/wire timestamp; không dùng nó để chứng nhận freshness STM32.

Link hiện **unencrypted development integration**; MAC allowlist/CRC không xác
thực chống giả mạo. Production ở đây chỉ nghĩa luồng protocol thật, không phải
đã đủ điều kiện triển khai phần công suất. CCMP/key provisioning và motor vẫn ngoài phạm vi.

## Verification thực tế

Host normal + ASan/UBSan đã PASS:

| Suite | Actual result |
|---|---|
| Hand/RF ownership mới | 11 tests /223 checks |
| Actual `espnow_link.c` với SDK mocks | 4 scenarios /181 checks, normal và sanitizer |
| Bridge forwarding mới | 6 tests /466 checks |
| Bridge core cũ | 19 tests /380 checks |
| Bridge/actual STM32 source | 4 scenarios /68.409 checks (3 ca cũ +1 luồng Hand mới) |
| M4.2A RF bench cũ | 11 tests /2.210 checks |
| M1 / M2 / STM32 app | 17/1.344.177; 25/22.132; 5/150.304 |
| Runtime, USART2, Grant Link, Atomic RX, slicing, RX trace, UART profiler | Toàn bộ `test sanitize` PASS |

Trace thực của fake RF/UART với actual STM32 source:

```text
TRACE M4.2B fake RF/real STM32: grants=20 reports=19 atomic=25 STOP=1 boundTX=0 motor=0 inhibit=1
```

`boundTX=0` đúng barrier target hiện tại. Một neutral REPORT có thể bị bỏ khi STOP
UART đang bay; PROBE kế tiếp vẫn tiến triển. Không coi `atomic=25` là 25 motion grants.
Fixture pure M2 riêng giữ output inhibit, dùng healthy host context: PROBE neutral
bind42→WAIT_ARM; release/fresh ARM→ARMED_IDLE; neutral RUN; timeout199/200ms giữ
đúng semantics gốc. Không clear target guard hoặc sửa M2 để chạy ca này.

Trong phát triển, fixture mới ban đầu kỳ vọng bind neutral và đổi epoch sau STOP
trong FAULT đã FAIL. Đối chiếu `sf_prepare()`/`stop()` xác nhận kỳ vọng đó sai với
target barrier; đã sửa fixture và Bridge same-epoch PROBE handling như mô tả trên.
Không bỏ assertion hoặc làm yếu target để che lỗi.

Lệnh host từ repo root (thực tế đã chạy từng suite, log và exit status riêng):

```sh
for suite in hand bridge espnow protocol control stm32_app runtime usart2 grant_link rx_commit slicing rx_trace uart_profile; do
    make -C "tests/$suite" test sanitize || break
done
```

Logs tạm `/tmp/m42b_*_regression.log`, `m42b_hand_final_tests.log`,
`m42b_hand_adapter_tests.log`, `m42b_bridge_last_tests.log`. Adapter tests compile
actual source, SDK headers/functions được thay bằng test-only mocks: kiểm copy
metadata sau callback, length âm/quá cỡ, peer, overflow ở event thứ9, callback tới
deadline50, duplicate completion và immediate send error. Compiler host strict
đã phát hiện signed/unsigned length comparison; đã sửa cast hằng số đúng kiểu,
normal/sanitizer PASS. Các SDK header rỗng chỉ được sinh trong ignored build dir.
Wi-Fi driver/FreeRTOS scheduler thật, runtime stack/heap và RF loss vẫn cần board evidence.

## Build và chọn mode

ESP-IDF v5.4.1 tại `/home/kietnt/esp/esp-idf`; target esp32, FreeRTOS1000Hz.
Bridge UART2 TX17/RX16,1152008N1 giữ nguyên. Không thay STM32 pin/clock/IRQ.
`RF_POLICY_ENABLED` và `RF_BENCH_ENABLED` loại trừ nhau bằng Kconfig và compile guard.
Cả hai peer MAC hiện trống: build thành công không có nghĩa runtime link ready.

Tạo sdkconfig riêng **chỉ nếu chưa có**, không ghi đè peer đã cấu hình:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
. /home/kietnt/esp/esp-idf/export.sh
python3 - <<'PY'
from pathlib import Path
for name in ['esp32_hand','esp32_bridge']:
    app=Path('firmware')/name; out=app/'build/m42b'; out.mkdir(parents=True,exist_ok=True)
    config=out/'sdkconfig'
    if config.exists(): continue
    base=app/'sdkconfig'
    if not base.exists(): base=app/'sdkconfig.defaults'
    lines=[l for l in base.read_text().splitlines() if 'CONFIG_RF_BENCH_ENABLED' not in l and 'CONFIG_RF_POLICY_' not in l]
    config.write_text('\n'.join(lines)+'\n'+(app/'sdkconfig.m4_2b').read_text())
PY
ROOT="$PWD"
HAND="$ROOT/firmware/esp32_hand"
BRIDGE="$ROOT/firmware/esp32_bridge"
idf.py -C "$HAND" -B "$HAND/build/m42b" -DSDKCONFIG="$HAND/build/m42b/sdkconfig" build
idf.py -C "$BRIDGE" -B "$BRIDGE/build/m42b" -DSDKCONFIG="$BRIDGE/build/m42b/sdkconfig" build
```

Các configurations cần giữ riêng:

| Folder | RF bench | RF policy | ELF tên hiện hữu |
|---|---|---|---|
| Hand `build/m42b` | OFF | ON | `wheelchair_hand_m4_2a.elf` |
| Bridge `build/m42b` | OFF | ON | `wheelchair_bridge_m4_1.elf` |
| Hand `build/m42a` | ON | OFF | `wheelchair_hand_m4_2a.elf` |
| Bridge `build/m42a` | ON | OFF | `wheelchair_bridge_m4_1.elf` |
| Bridge `build/m41_compat` | OFF | OFF | `wheelchair_bridge_m4_1.elf` |

Tên ELF kế thừa project cũ: **phải chọn đúng build directory/config/hash**, không
suy mode từ basename. Bench instructions ở `../espnow_bench/README_M4_2A.md` vẫn áp dụng.
SHA/build results cuối phiên được ghi ở bảng cuối tài liệu này.

## Hardware preparation — chưa thực hiện

1. **M4.2A standalone:** theo README bench, nhận diện serial/chip, flash discovery,
   lấy hai STA MAC, cấu hình peer đối xứng/channel giống nhau, chạy30s REPORT/echo.
   PASS chức năng cần Hand replies tăng và Bridge RXvalid/session tương ứng; ghi
   lỗi/drop/timeout thật. Không suy RF packet-loss rate từ snapshots không đồng bộ.
2. **M4.2B startup với hai ESP32:** bật policy, tắt bench, dùng hai lệnh menuconfig
   dưới đây để nhập MAC thật. Peer trống/invalid => HOLD, production Bridge không
   bắt đầu HELLO core. Khi đủ cấu hình: hai board ready; Hand không phát REPORT định
   kỳ và không dùng epoch1 khi chưa có GRANT. Bench echo cũ không được chấp nhận.
   **Chỉ hai board production không có nguồn GRANT**: không thể chứng minh positive
   GRANT→REPORT qua RF bằng tự tạo authority trên Bridge. Positive test cần STM32 ở
   bước3, hoặc UART test peer độc lập được xác minh và tách khỏi STM32.
3. **M4.2C bench ba board, chỉ chuẩn bị:** dùng firmware STM32 hiện hữu, motor vẫn
   inhibit; GPIO17 Bridge→PA3, PA2→GPIO16 Bridge, GND chung, logic3.3V. Reset Bridge
   trước Hand, rồi ghi30s logs/Expressions. Theo dõi HELLO→STM32 PROBE→Bridge RF TX→
   Hand GRANT→Hand neutral REPORT→Bridge UART REPORT→STM32 staged/rejected/atomic.
   Tương quan boot IDs/epoch/seq, không chỉ TX MAC success. Không đòi ARM/RUN hoặc
   neutral binding khi TRANSPORT barrier target vẫn active.

```sh
idf.py -C "$HAND" -B "$HAND/build/m42b" -DSDKCONFIG="$HAND/build/m42b/sdkconfig" menuconfig
idf.py -C "$BRIDGE" -B "$BRIDGE/build/m42b" -DSDKCONFIG="$BRIDGE/build/m42b/sdkconfig" menuconfig
# Component config → M4.2B: enable policy, actual peer MAC, same channel.
# Build lại, ghi hash; chỉ người dùng thực hiện flash khi có board/port đã xác nhận:
idf.py -C "$HAND" -B "$HAND/build/m42b" -p "$HAND_PORT" flash monitor
idf.py -C "$BRIDGE" -B "$BRIDGE/build/m42b" -p "$BRIDGE_PORT" flash monitor
```

Hai lệnh monitor chạy ở hai terminal riêng đã export SDK/biến; thoát Ctrl+]. Không
flash nhầm mode bench. Full reset để đổi boot ID/session; không force-clear fault bằng debugger.

Counters/observations tối thiểu:

- Hand serial `hand_m42b`: boot ID, epoch/bridge/seq/phase; grants/reports/stops;
  locked/blocked/fault; RF send/ok/fail/timeout/overflow. Debug `g_hand_status` và
  `g_rf_link_status`, đọc sau halt toàn target.
- Bridge serial: HELLO/PROBE cũ; `forward RFgrant/REPORT/STOP`, UART REPORT/STOP done;
  RF ready/fault/TX/ok/fail/timeout/overflow; reject/duplicate/stale. Debug
  `g_bridge_status`, `g_rf_link_status`. `rf_grants` là dequeued, chưa chứng minh RF receipt.
- STM32 hiện hữu: `g_stm32_grant_status.rx_hello`, `.reports_staged`, `.reports_rejected`,
  `.rx_stop`, `.commit`; native UART counters, recovery/CANCEL origins; runtime
  missed_deadlines/time_faults, Work first_fault; motor enabled0/inhibited1.

PASS chức năng cần correlate packet hợp lệ xuyên hai hop, không echo, không token
do Bridge tự cấp, không motion permission. RF/UART queue fault không được âm thầm bỏ
qua; không auto re-arm. Tắt Hand/Bridge, reset từng board, sai peer/channel cần test
riêng, ghi lý do rejection/session mới và trạng thái safe; không gộp với nominal run.
Target neutral-only không phát ARM hoặc STOP button: STOP hiện chỉ phát bởi local
watchdog; các ca ARM edge/STOP button/malformed/late callback đã host-tested, chưa
được tuyên bố hardware-tested. Không thêm GPIO hoặc debug motion hook để ép nghiệm thu.

## Blockers/giới hạn còn lại

- ESP-NOW chưa hardware-verified; M4.2A board test phải làm trước khi kết luận RF hoạt động.
- M4.1 RX_BACKLOG recoveries, D2 BUSY recovery deadline và UART stability vẫn tồn tại.
  Thêm RF có thể tăng tải; host simulation không chứng minh timing trên STM32/ESP32.
- Target guard/TRANSPORT cố ý chặn ordinary commit/binding; cần milestone riêng nếu
  muốn thay guard. Patch này không làm điều đó và không tự triển khai M4.2C.
- Không có gesture thật, ARM/STOP GPIO, encryption provisioning, hardware stack
  watermark, IRQ/RF latency measurement, motor/encoder hoặc đo chuyển động.

## Build evidence cuối phiên

Năm lệnh build cuối đều exit0; ESP-IDF5.4.1, Xtensa esp-14.2.0_20241119, `-Og`
theo `compile_commands.json`. Configure còn warning Kconfig upstream
`BTDM_CTRL_CONTROLLER_DEBUG_MODE_1` / `visible if`; không có C compiler warning/error
trong target builds thành công. Logs `/tmp/m42b_esp32_{hand,bridge}_{mode}_final.log`.
Không chạy STM32 target build vì không sửa source/configuration STM32; đã chạy host regressions.

| Target/mode | Actual build | ELF SHA256 |
|---|---|---|
| Hand m42b | PASS | `7ffaec61a28853e1754b62cff104c2e99aa5796fee75d63f5a581234e9b4afac` |
| Bridge m42b | PASS | `ce21d5acb39569bbf3a84dca6237ff61c85398b5b261f530b5bbacc8fe80f745` |
| Hand m42a | PASS | `f685ff409691281904e4f55bb4c0489bcb5cab191fd428301fe8328ce8ae433e` |
| Bridge m42a | PASS | `af6e412c82fe60ffd7e6c51f17f16c1ae0f1ff1d9801bdaf85819e164dd5ed86` |
| Bridge m41_compat | PASS | `18904f110a2ee846ec122c82e2f70218a172553d14663e7752d292d435442d53` |

Hashes là artifact hiện tại, **không chứng minh đã flash**. Đổi peer/channel/config
và rebuild sẽ đổi hash. Hash M4.2A trong README trước là bằng chứng lịch sử ngày23/11,
không phải hash của rebuild hiện tại. `git diff --check` PASS; protected STM32/M1/M2,
PROJECT_STATUS.md và tracked Bridge sdkconfig không có diff.
