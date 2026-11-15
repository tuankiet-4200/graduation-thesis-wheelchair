# M4.1 — First RX_BACKLOG CANCEL capture

Instrumentation only. Không thay quyết định admission, parser, GL, recovery,
Safety, quotas hoặc hardware configuration. Chưa có hardware result bản này.
Build/test evidence: `RESULTS_M4_1_RX_TRACE.md`.

Startup-order correction và evidence mới: `RESULTS_M4_1_RX_TRACE_STARTUP.md`.

## Enable và ownership

`STM32_RX_BACKLOG_TRACE` mặc định0, độc lập với `STM32_UART_PROFILE`, cho firmware
tiếp tục integration. Chỉ capture tests/cấu hình comparison ON chủ động override1
đồng nhất trên mọi translation unit. Không chỉ định riêng một source file.

- Debug/Profile_O0/Profile_Os hiện tại: trace0/profile1/runtime0.
- Release: trace0/profile0/runtime0, không có trace RAM/symbol.
- Diagnostic mode1 không bind trace. Target runtime bind tại startup khi cài
  Work Budget hooks. Không debugger command để reset/clear trace đang chạy.

Runtime0 hiện không publish UART snapshots định kỳ; dùng native views khi
Suspend. Xem `RESULTS_M4_1_UART_PUBLICATION_RUNTIME0.md` cho policy/ELF mới.
Các báo cáo capture/comparison trước là evidence lịch sử, không phải hash của
firmware hiện tại. Không dùng config Trace_ON cho continued integration.

Startup tách thành hai bước: `main` gọi `rbt_reset()` trước
`stm32_runtime_init()` (trước các mốc Safety/RNG). Reset chỉ xóa diagnostic RAM,
không đọc UART, clock hay work context. Sau runtime init, UART init và lấy work
hooks như trước, `stm32_uart2_set_work_hooks()` mới gọi `rbt_init()` để bind.
Binding không xóa RAM hoặc sample clock/peripheral. Khi compile trace0, cả hai
calls bị loại. Host fixture phải reset trước mỗi simulated boot rồi mới bind.
Không gọi reset trong runtime hoặc từ debugger để xóa bằng chứng fault.

Main là writer duy nhất. Không trace từ ISR; callbacks/IRQ ownership cũ giữ.
Các calls chỉ đọc transport/clock/registers và ghi vùng diagnostic riêng;
không consumer nào dùng trace làm permission hoặc thay timer/fault.

Một window bắt đầu khi GL mở physical backlog episode. Window mới reset indices/
counts, không memset cả record array và không thay GL timer. Trace dừng RX sampling
khi GL đã kết thúc episode; window kế tiếp thay window trước nếu chưa CANCEL.
First RX_BACKLOG CANCEL freeze window hiện tại trước `ut_request_recovery`.
Các origins CANCEL khác không freeze. Không bulk-copy trace vào UART/APP publisher.

24 records circular, giữ phần gần nhất. Header, first-clean và first-frame-defer
latches nằm riêng, không bị ghi đè khi ring wrap. Sau freeze không ghi thêm dù
UART recover hoặc ISR vẫn chạy.
Fields frozen là lịch sử tại CANCEL, không phải trạng thái transport hiện tại.

## Fields

`g_stm32_rx_trace`:

| Field | Ý nghĩa |
|---|---|
| version/enabled/capacity | Schema1, target đã bind, capacity24 |
| frozen | First RX_BACKLOG capture đã hoàn tất; không ghi thêm |
| publish_seq | Lẻ trong update, chẵn sau update. frozen1 được publish sau sequence chẵn |
| window/episode_open | Window number và GL episode đang được theo dõi |
| count/next/serial | Records hợp lệ, slot ghi tiếp, serial tăng mỗi record mới trong window |
| dropped | Records cũ bị overwrite trong window; không giả định history đầy đủ khi >0 |
| coalesced | Sự kiện kề nhau cùng loại/state được gộp; xem repeats/last_at |
| clean_observations | Số clean observations trước quyết định CANCEL trong window, không phải packet count |
| first_clean/last_clean | Clean đầu/gần nhất trong window: valid, HAL/DWT stamp, RX snapshot |
| previous_clean | Raw clean được giữ từ window trước; không phải GL idle marker44 ms. Xem thêm native `first.last_clean` của CANCEL diagnostics |
| first_frame_defer_valid/first_frame_defer | First FRAME defer trong window; timestamp, peek và admission payload được giữ riêng |
| gl_fresh_rejected | Số lần GL từ chối fresh cut sau DONE trong window |
| exits[] | UT exit counters, theo bảng bên dưới |
| cancel | First CANCEL capture: valid, check_at_ms, backlog_since_ms, RX record và UART hardware snapshot |
| capture_*/admission_*/mark_* | Calls, total_cycles, max_cycles, invalid. Các DWT brackets được mô tả ở phần overhead |
| records[] | Circular timeline; chỉ đọc count slots hợp lệ |

Thứ tự timeline: slot cũ nhất `(next + capacity - count) % capacity`, rồi tăng
modulo capacity. Đừng đọc các slots ngoài count sau window reset.

Mỗi `rbt_record_t`:

| Field | Ý nghĩa |
|---|---|
| serial/event/reason/stage | ID trong window, loại point, reason, GL scope |
| repeats/at/last_at | Số observations gộp, stamp đầu và gần nhất |
| rx_at | Thời điểm thật của RX payload. Marker có thể mang sample cũ; không đồng nhất rx_at với at |
| rx.generation/head/tail | RX identity và producer/consumer cursors |
| rx.used/parser_state | Candidate length và M1 parser state |
| rx.recoveries | Certified recovery counter tại RX sample |
| rx.flags | Bit mask bên dưới |
| rx.next_byte/next_at_ms | Peek tại tail, không dequeue; chỉ hợp lệ khi NEXT_VALID |
| rx.last_rx_ms | Ingress timestamp của byte đã feed gần nhất, không phải processing time |
| admission.valid | Có cached decision data. Fault không được giả thành một admission thành công |
| admission.phase/result | Work phase và WB_ALLOW0/DEFER1/FAULT2 |
| admission.at_ms/at_cycles | Timestamp của inspector dùng ra quyết định, khác timestamp RX sample sau đó |
| admission.safety_age_cycles/required_cycles/remaining_cycles | Values từ chính `wb_begin`, không tính lại bằng clock mới |
| admission.control_due | Due predicate thực của decision |
| admission.pending_systick_valid/pending_systick | Cờ từ cùng lần runtime work_clock đọc ICSR. valid0 nếu fixture/port không cung cấp |

Budget payload là cached relevant decision; luôn kiểm phase/result/timestamp,
không suy rằng nó trùng thời điểm marker hoặc RX snapshot.

RX flags: PENDING1 (ring hoặc peripheral), PARTIAL2, DISCARD4, READY8,
OFFLINE16, FAULT32, STREAM_HISTORY64, NEXT_VALID128, CLEAN256.
`head==tail` cùng PENDING cho thấy pending đến từ port predicate ở lần sample đó.
STREAM_HISTORY giữ lịch sử, không tự làm operational cut dirty sau certified repair.
CLEAN yêu cầu ready, không pending/partial/discard/offline/active fault. Nó không
chứng minh CRC/HELLO hợp lệ, peer readiness, session authorization hoặc motion.

UT exit indices:

| Index | Reason |
|---:|---|
| 0 | DONE: exact ordinary final cut đã sạch |
| 1 | BYTE_CAP: còn dirty sau byte cap |
| 2 | FRAME_LIMIT: đã xử lý một closing candidate, còn dirty |
| 3 | RX_FRAME_DEFER |
| 4 | RX_BYTE_DEFER |
| 5 | TAIL_DEFER |
| 6 | SERVICE_DEFER |
| 7 | RECOVERY_DEFER |
| 8 | CUT_PENDING |
| 9 | FAULT |
| 10 | RECOVERED: recovery path trả DONE, không giả nó là ordinary clean certificate |

GL stage: ENTRY1, RECONCILE2, POST3, CLOSE4, TX5. GL_DEFER reason chứa
`phase << 8 | WB_result`; dùng `reason >> 8` và `reason & 255`.
Các events được định nghĩa tại `rx_backlog_trace.h`: ARM, AFTER_UNIT, UT_FINAL,
UT_EXIT, GL_DEFER, RECONCILE_ENTER/EXIT, GL_FRESH, GL_FRESH_RESULT,
GL_CLOSED, CANCEL và EXIT_SAMPLE. EXIT_SAMPLE là raw cut trước marker exit,
không được hiểu reason0 của sample này là DONE.

## Clean observation và consistency

Sau byte/frame work_end, nếu parser/ring có thể sạch, instrumentation lấy cut
qua API lock hiện có. Callback và borrowed raw lifetime đã kết thúc; không sample
clean giữa packet decode và callback. Ordinary UT_FINAL và GL_FRESH ghi đúng
sample của cut hiện có trước IRQ unlock, thay vì sample lại rồi mất lịch sử.
Các YIELD/fault/defer exits có raw sample riêng. Trace không thay GL bookkeeping.

Snapshot CANCEL được lấy sau quyết định hủy: nếu nó mới trở nên CLEAN lúc đó,
bit CLEAN vẫn được lưu nhưng không tăng pre-decision clean counter/latches.
Không dùng một clean chỉ xuất hiện trong snapshot CANCEL để kết luận B.

Trong lock chỉ capture scalar RX fields/peek, clock và ở first CANCEL đọc thêm
SR/CR1/CR3/BRR/NVIC. Append/coalesce, clean latches và frozen publication ở ngoài
lock. Không DR, HAL abort/init, parsing, logging hoặc waits trong capture.
Peripheral vẫn chạy độc lập, nên các register reads không phải một phép freeze
wire nguyên tử; snapshot RAM sau freeze mới là immutable.

Sau Suspend chỉ diễn giải capture khi `frozen==1` và `publish_seq` chẵn. Nếu Halt
trúng update chưa hoàn tất, không coi các fields đó là coherent. Không đặt
breakpoint giữa window hoặc clear RAM latch để ép kết quả.

## Overhead và giới hạn

`capture_*` bracket từ trước cut đến sau record/latch publication work, gồm
existing cut cost và IRQ interference. `admission_*` đo diagnostic cache write;
`mark_*` đo marker/copy/coalesce. Các bracket không overlap nhau, nhưng không bao
phủ toàn bộ fast-path checks, window reset, exit counters/first-defer latch và
return/final fence tails. Totals/counters uint32_t modulo; max thường hữu ích hơn.

Đây là elapsed DWT, không exclusive CPU, không measured WCET. Existing profiler
UT/GL/UART spans bao gồm cả instrumentation. Không trừ hai independent maxima.
Host benchmark không quy đổi thành ARM cycles. Chưa có số đo board để chứng minh
overhead đủ nhỏ; instrumentation có thể đổi admission timing hoặc tạo conservative
Work fault. Giữ fault/deadline checks và quota để việc đó vẫn hiện rõ.

## Bước B một chiều — trực tiếp, không bắt buộc baseline

1. Giữ cấu hình đã kiểm: ESP32 GPIO17 TX→STM32 PA3 RX, GND chung; PA2→GPIO16
   vẫn tách. Không PA2↔PA3 jumper; không motor/driver. Không cần quay lại baseline.
2. Người dùng Build Profile_Os, chọn đúng ELF từ Results trong Debug
   Configurations → C/C++ Application và chủ động Program/Debug qua ST-LINK.
   Kiểm trace1/profile1/runtime0; build tag cũ không phân biệt được ELF, dùng SHA.
3. ESP32 phát HELLO ổn định trước full reset STM32. Cho chạy liên tục khoảng2 s,
   không breakpoint hoặc Halt–Resume trong window; sau đó Suspend một lần.
4. Nếu frozen1/sequence chẵn, export toàn bộ g_stm32_rx_trace và các native
   first-fault/CANCEL diagnostics dưới đây. Không ép capture phải ở57 ms: trace
   có overhead, cần báo mốc thực. Nếu chưa frozen hoặc Work/TIMEBASE fault xuất
   hiện trước CANCEL, ghi tình trạng đó, không clear latch hoặc tăng quotas.

```c
g_stm32_rx_trace.version
g_stm32_rx_trace.enabled
g_stm32_rx_trace.frozen
g_stm32_rx_trace.publish_seq
g_stm32_rx_trace.cancel
g_stm32_rx_trace.first_frame_defer_valid
g_stm32_rx_trace.first_frame_defer
g_stm32_rx_trace.clean_observations
g_stm32_rx_trace.first_clean
g_stm32_rx_trace.last_clean
g_stm32_rx_trace.gl_fresh_rejected
g_stm32_rx_trace.exits
g_stm32_rx_trace.count
g_stm32_rx_trace.next
g_stm32_rx_trace.dropped
g_stm32_rx_trace.coalesced
g_stm32_rx_trace.records
g_stm32_rx_trace.capture_max_cycles
g_stm32_rx_trace.admission_max_cycles
g_stm32_rx_trace.mark_max_cycles
g_stm32_grant_cancel_status->first
g_stm32_runtime_status.scheduler.service
g_stm32_runtime_status.runtime.time_faults
g_stm32_work_status.first_fault
*g_usart2_status.native_counters
g_stm32_app_status
```

Đánh giá sau trace:

- A: first FRAME defer peek=0, NEXT_VALID, head>tail/used>0, ingress cũ; phase3
  DEFER với required/remaining/age thực và không có raw clean cùng identity trong
  window. Đừng suy continuous physical obstruction chỉ từ absence of samples.
- B: first/last raw clean trong window cùng generation/recovery nhưng GL marker
  còn cũ; đối chiếu TAIL_DEFER, GL_DEFER scope RECONCILE hoặc UT_FINAL clean rồi
  GL_FRESH dirty/rejected. Clean marker không phải motion authorization.
- Pending-only: frozen head==tail nhưng PENDING; kiểm SR/NVIC và parser. Không
  tự kết luận electrical fault hoặc IRQ bị kẹt từ một snapshot.
- dropped>0: history ring không đầy đủ; first-clean/first-frame-defer latches
  vẫn giữ được, nhưng không dựng lại những events đã bị overwrite.

Chưa kết luận nguyên nhân hardware của run40 recoveries trước khi có capture mới.
