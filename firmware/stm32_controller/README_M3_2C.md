# M3.2C — USART2 fault injection và bounded recovery

**Firmware từ M3.3A:** image mặc định giữ seed thật và chặn lệnh START UART test.
Để chạy quy trình M3.2C này, build `STM32_UART_DIAGNOSTIC_MODE=1`, kiểm mode1 /
SAFE_RNG / epoch0 trước. Xem [README_M3_3A.md](README_M3_3A.md) cho bước build và
ranh giới isolation. Xác nhận 13/13 của người dùng là evidence baseline; firmware
với PLL/RNG mới cần được người dùng kiểm lại, không tự suy ra hardware PASS.

M3.2B loopback **đã được người dùng xác nhận trên STM32F407VET6**: 6 frame,
mask 0x3F, START/TC 6/6, RX 173 byte, không reject/HAL error, vẫn SAFE_RNG.
Thay đổi M3.2C dưới đây mới được build và kiểm thử host; **chưa flash/chạy trên
board trong lần làm này**. Xem [RESULTS_M3_2C.md](RESULTS_M3_2C.md).

## Recovery và giới hạn concurrency

M3.2B giữ PRIMASK quanh cả `HAL_UART_Abort_IT`/reset/`HAL_UART_Init`. Không có
số đo duration board cho vùng này. M3.2C sửa đúng ranh giới recovery, giữ nguyên
API/wire format và cấu hình USART2:

1. Core khóa ngắn: ready=false/fault=true, phát FAIL cho active/pending, giữ
   buffer quarantine; mở khóa **trước** gọi port `quiesce`.
2. Binding khóa ngắn để disable **riêng USART2_IRQn**, xóa hardware ID/cờ test
   và đặt trạng thái abort, rồi restore PRIMASK. HAL abort/reset/init chạy với
   global IRQ mở; SysTick và IRQ khác có thể chạy. Chỉ owner main được gọi HAL
   USART2; IRQ khác không được truy cập handle, core hoặc RCC reset USART2.
3. Không DMA theo guard hiện hữu. HAL 1.8.5 gọi AbortCplt đồng bộ trong đường
   không DMA. Nếu callback chưa có, trả BUSY, không busy-wait và không tái dùng
   buffer. UART IRQ vẫn tắt suốt recovery, kể cả khi init thất bại.
4. Sau quiesce OK, core khóa ngắn để flush ring, tăng generation, restart parser
   và arm RX. **Chỉ arm RX thành công mới bật USART2 IRQ lại**. Không có cửa sổ
   RX ISR chen vào giữa HAL init và flush generation.
5. Deadline recovery 10 ms dùng clock **đọc lại sau quiesce**, vì tick có thể
   tiến trong HAL. Quy tắc bảo thủ: elapsed ≥10 ms, HAL error, mất AbortCplt
   hoặc rearm lỗi → offline, giữ quarantine, không tự retry. Kể cả HAL trả OK
   đúng/sau 10 ms cũng không rearm. Reset MCU để bắt đầu lượt board mới.

`quiesce_primask_last` / `quiesce_mask_violations` kiểm precondition global IRQ
mở. `quiesce_last_ms/max_ms` đo tick quanh **một lần gọi** port, không đo độ dài
vùng PRIMASK, không phải jitter/latency µs hay tổng thời gian một chuỗi BUSY.
Core vẫn giới hạn toàn attempt từ mốc đầu. Các vùng khóa còn lại chứa publish,
copy buffer/event hữu hạn, HAL start/rearm IT; cần đo duration thực trước M3.3.

Generation/token không reset khi recovery. Late TC sai ID hoặc sau terminal
không tạo TC mới. HAL callback không mang token; tính đúng vẫn yêu cầu owner
độc quyền, IT không DMA/deferred callback và quiescence thật trước reuse.

## Thiết kế test

`usart2_fault_test.c/.h` là runner main-only. ISR chỉ dùng các cờ/ID riêng do
main publish dưới PRIMASK; ISR không parse/log hoặc chạy state machine test.
CRC/COBS fixture được chuẩn bị ngoài vùng khóa. Port chỉ chọn buffer test đã
chuẩn bị; buffer này bất biến tới TC/quiescence. Không thêm API gửi raw vào M1.
Mọi frame đúng dùng **BRIDGE_HELLO**, epoch=seq=0; không cấp GRANT hoặc REPORT
chuyển động, không đưa packet vào M2. Mỗi probe có diagnostic boot ID khác theo
run/cycle; ID này không phải entropy/runtime binding thật.

Sau stimulus, runner kiểm điều kiện lỗi rồi gửi HELLO sạch, chỉ PASS khi nhận
đúng probe + TC + adapter idle. `unexpected_packets` khác 0 làm FAIL. Codec có
thể nhận diện một HELLO replay là packet hợp lệ; runner không được tính nó là
probe mới. Giới hạn chờ **100 ms/phase** là diagnostic watchdog, không đổi TTL,
TX-drain hoặc timeout Safety. Repeated test thực hiện 8 chu kỳ độc lập.

Phân loại bằng chứng:

- **Host**: `test_uart_faults` compile runner/binding thật với fake HAL/clock,
  assert độc lập theo bảng dưới. Model wire 10 byte/tick chỉ phục vụ test.
- **Firmware-injected (F)**: CRC/COBS/schema/... được phát thật qua jumper;
  lỗi start, suppress TC, stale ID, yêu cầu stream fault được tổng hợp có chủ ý.
  Không được diễn giải chúng là lỗi UART điện hoặc ORE thật.
- **Peripheral (P)**: ca ORE dừng rearm RX sau byte đầu, vẫn để TXE/TC chạy và
  receiver bật. Sau 5 ms main arm RX lại. Các byte còn lại phải làm SR RXNE/ORE
  thật phát sinh và đi qua HAL IRQ. Firmware **không ghi giả SR/ErrorCode**,
  không gọi giả HAL ErrorCallback. Chỉ ghi peripheral PASS sau quan sát board.
- **Host-only âm**: abort ERROR, init ERROR, AbortCplt mất, echo mất và replay
  probe. Runner phải FAIL; test host PASS khi phát hiện đúng và giữ safe.

`g_usart2_fault_status.synthetic_stream_faults` và `.synthetic_start_failures`
tách riêng injection. `g_usart2_test_diag.synthetic_tc_drops/synthetic_late_tc`
ghi các hook tổng hợp. `rx_rearm_pauses` ghi thao tác gây ORE, **không phải lỗi**.
`g_usart2_status.counters.hal_errors` và `hal_error_callbacks/hal_error_mask`
chỉ được cập nhật từ callback HAL thực trong firmware, không từ ca synthetic.
Một ORE có thể báo ở cả RxCplt và ErrorCallback nên số notification có thể >1.

## Quy trình board — người dùng thực hiện

1. Tắt nguồn, xác nhận đúng header rồi nối **PA2 → PA3**. Rút ESP32/USB-UART và
   nguồn phát khác khỏi hai chân. Giữ nguồn, SWD, PA5 theo baseline; không nối
   VCC vào PA2/PA3. Không cần motor, encoder hoặc thiết bị UART ngoài.
2. Build Debug bằng project hiện có; tự flash
   `Debug/STM32_GPIO_Register.elf` qua cấu hình ST-LINK đang dùng. Reset rồi
   Resume tới superloop. Không regenerate .ioc, đổi pin, clock hoặc priority.
3. Halt và thêm các Expressions dưới đây. Trước test phải ready=1, offline=0,
   command=0, fault state `UFI_IDLE=0`; app ở safe như bảng. Có thể chạy lại
   M3.2B bằng `g_usart2_loopback_command=0x4C423232` trước các ca mới.
4. Khi Halt, ghi **một** command trong bảng vào `g_usart2_fault_command`, rồi
   Resume liên tục khoảng 1 giây, Halt sau đó. Không đặt breakpoint trong ISR,
   HAL hoặc giữa frame khi chạy ca bình thường. Dừng CPU có thể làm mất byte,
   tạo ORE/gap/timeout và làm test FAIL.
5. Ghi case, commit/working diff, build, wiring, expected/actual, ảnh Expressions
   hoặc log debugger. Có thể chạy nhiều case mà không reset nếu adapter idle;
   các số trong bảng là **delta mỗi run**, không phải counter tích lũy từ boot.
   Offline hoặc lỗi bất ngờ → giữ nguyên kết quả, ghi evidence rồi reset MCU.
6. Sau mọi test kiểm PA5 vẫn nháy và app vẫn safe. Muốn hủy lượt đang chạy:
   `g_usart2_fault_command=0x4649FFFF` → UFI_FAIL/error CANCEL=7, recovery khi
   adapter chưa offline. Không tự retry một port offline.

Expressions chung (đọc snapshot sau khi trạng thái đã ổn định):

| Expression | Expected mọi lượt đạt |
| --- | --- |
| `g_stm32_app_status.state`, `.reason` | `SF_FAULT_LATCHED=5`, `SAFE_RNG=12` |
| `g_stm32_app_status.epoch`, `.reserved_grants`, `.armed` | 0, 0, 0 |
| `g_stm32_app_status.motor_enabled`, `.left_setpoint`, `.right_setpoint` | 0, 0, 0 |
| `g_usart2_fault_command` | 0, đã consume |
| `g_usart2_fault_status.state`, `.error`, `.phase` | `UFI_PASS=2`, 0, `UFI_DONE=4` |
| `g_usart2_fault_status.cycles_verified`, `.unexpected_packets` | 1 (hoặc 8 ca repeat), 0 |
| `g_usart2_status.ready`, `.offline`, `.tx_state` | 1, 0, `UT_TX_IDLE=0` |
| `g_usart2_status.rx_pending`, `.parser_partial`, `.parser_discard_partial` | 0, 0, 0 |
| `g_usart2_test_diag.safe_checks`, `.safe_failures` | tăng khi chạy, 0 failures |
| `g_usart2_test_diag.quiesce_primask_last`, `.quiesce_mask_violations` | 0, 0; meaningful sau một ca recovery |
| `g_usart2_test_diag.quiesce_last_ms`, `.quiesce_max_ms` | ghi actual; mỗi lần recovery thành công phải <10 ms |
| `g_usart2_fault_status.delta.recovery_failures`, `.delta.tx_event_overflow`, `.delta.rx_arm_errors` | 0, 0, 0 |

Trong bảng sau, **R/Q/S/T/F/V/L** lần lượt là các Expressions:
`g_usart2_fault_status.delta.rx_packets`, `.delta.rx_rejected`, `.delta.tx_start`,
`.delta.tx_tc`, `.delta.tx_fail`, `.delta.recoveries`, `.delta.stale_callbacks`.
Đọc thêm `.last_rejection`, `.delta.rx_overflow`, `.delta.hal_errors` khi chỉ rõ.

| Command | Stimulus / loại | Expected R/Q/S/T/F/V/L và điều kiện riêng |
| --- | --- | --- |
| `0x46490001` | CRC hỏng, F: đổi CRC raw của HELLO rồi COBS, qua dây | **1/1/2/2/0/0/0**, last_rejection=`PROTO_ERR_CRC=4` |
| `0x46490002` | COBS `00 05 01 00`, F: code vượt ứng viên | **1/1/2/2/0/0/0**, last_rejection=`PROTO_ERR_COBS=9` |
| `0x46490003` | payload_len=7 nhưng raw 26 byte, F | **1/1/2/2/0/0/0**, last_rejection=`PROTO_ERR_LENGTH=2` |
| `0x46490004` | HELLO boot ID=0, CRC đúng, F | **1/1/2/2/0/0/0**, last_rejection=`PROTO_ERR_SCHEMA=8` |
| `0x46490005` | Chỉ phát 10 byte đầu, F; chờ parser gap | **1/1/2/2/0/0/0**, last_rejection=`PROTO_ERR_GAP=11` |
| `0x46490006` | Bỏ delimiter cuối (28 byte), F; idle gap ≥10 ms | **1/1/2/2/0/0/0**, last_rejection=11 |
| `0x46490007` | F điều khiển backlog, dữ liệu qua peripheral: budget parse=0, phát HELLO tới overflow | **1/0/10/9/1/1/0**, rx_overflow=1, RX accepted byte=285, high_water=256 |
| `0x46490008` | F: HELLO nằm trong ring chưa parse, yêu cầu RX_HW recovery tổng hợp | **1/0/2/2/0/1/0**, synthetic_stream_faults=1, **hal_errors=0** |
| `0x46490009` | F: port trả ERROR trước HAL TX start | **1/0/1/1/1/1/0**, synthetic_start_failures=1; FAIL này started=false |
| `0x4649000A` | F: TC vật lý có nhưng bỏ notification cho core, timeout 10 ms; tiêm old ID tại RX đầu của probe mới | **1/0/2/1/1/1/1**, synthetic_tc_drops tăng 1, synthetic_late_tc tăng 1 |
| `0x4649000B` | F điều khiển abort HAL thật: nhận START, giữ USART IRQ trước TXE đầu rồi hủy | **1/0/2/1/1/1/1**, late ID bị bỏ, buffer chỉ nhả sau quiescence; đây là active transfer trước byte đầu |
| `0x4649000C` | F + loopback: 8 vòng HELLO cũ chưa parse → stream fault → probe ID mới, old TC trong mỗi probe | **8/0/16/16/0/8/8**, synthetic_stream_faults=8, RX bytes=464, cycles_verified=8 |
| `0x4649000D` | **P**, pause RX rearm sau byte đầu 5 ms, TX vẫn chạy; arm lại để HAL xử lý ORE thật | **1/0/2/2/0/1/0**, hal_errors≥1, `delta.last_hal_error & 0x8 !=0`, rx_rearm_pauses tăng 1 |

Tất cả ca trừ ORE phải có `g_usart2_fault_status.delta.hal_errors=0`. Nếu có lỗi
UART thật ngoài dự kiến, ghi FAIL/actual, không trừ nó khỏi kết quả. Với mọi ca
recovery, `generation_after-generation_before` =1, riêng repeat =8; ca 1–6 =0.
Các trường `.delta.last_hal_error`, `.delta.faults_latched`, `.delta.rx_high_water`
là giá trị **absolute**, không trừ baseline. Fault mask sticky qua nhiều run là
bình thường; repair peripheral không xóa latch Safety hoặc tạo epoch.

ORE PASS chỉ khi SR thực sự tạo lỗi và HAL báo ORE; nếu không xuất hiện đúng
điều kiện trong watchdog hoặc phát sinh lỗi khác, runner FAIL. Callback HAL
trong host là stub, nên host PASS của ca 13 **không phải** evidence ORE board.
Ca 7 chứng minh ring overflow do main không drain; không tự chứng minh điện UART.

## Ca âm và reset

- Tháo jumper khi đã tắt nguồn rồi chạy ca 8: dự kiến thiếu probe làm FAIL
  TIMEOUT=5, vẫn SAFE_RNG. RX thả nổi có thể gây lỗi khác; ghi actual. Firmware
  không tự tạo PASS khi echo mất. Reset và nối lại jumper trước ca tiếp theo.
- Host `--stale-probe` đổi echo probe thành HELLO R2 cũ có CRC hợp lệ: expected
  UFI_FAIL/PACKET=4, unexpected_packets=1, không tăng cycles_verified. Host
  `--abort-fail`, `--init-fail`, `--abort-defer` phải offline/quarantine; không có
  lệnh firmware giả vờ các HAL failure này là lỗi phần cứng thật.
- Reset thật tùy chọn: chạy ca 0B, đặt breakpoint **ở dòng gọi HAL_UART_Abort_IT
  trong port_quiesce**, sau khi core đã phát FAIL nhưng HAL còn BUSY_TX; ghi
  `huart2.gState`, `g_usart2_status` (snapshot có thể từ lượt trước) và app safe.
  Người dùng tự Reset MCU qua debugger rồi Resume, kiểm command/test IDLE,
  epoch 0, grants 0, motor disabled, PA5 hoạt động. Đây là bài reset riêng,
  không dùng lượt đang dừng breakpoint để báo timing/loopback PASS. Không có
  reset/flash tự động trong firmware hoặc lệnh agent.

## Trước M3.3

Chưa chứng minh worst-case IRQ/PRIMASK duration, jitter tick, STOP ≤5 ms,
RX_BACKLOG, RNG/epoch thật, RX atomic commit gate hoặc Grant scheduler bằng các
test này. Cần đo trên target, hoàn thiện gate và thứ tự TX status trước FSM.
Tách/khóa các hook chẩn đoán trước khi mở motion runtime; hiện chỉ dùng trên
board loopback và Safety cố định SAFE_RNG. Không chứng minh ESP32, ESP-NOW,
motor/encoder hoặc electrical fault detection tổng quát.
