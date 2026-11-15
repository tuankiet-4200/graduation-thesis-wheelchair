# M4.1 — Runtime0 UART snapshots: initialization only

Source/host/build verified. Chưa flash hoặc kiểm thử hardware patch này.

## Exact changes

- `Core/Src/stm32_uart2.c::stm32_uart2_step`: bỏ block định kỳ
  WB_UART_PUBLISH → publish → work_end khỏi runtime route. Không chuyển publisher
  ra ngoài budget; runtime return sau GL/app work như trước. Init vẫn publish1
  lần; diagnostic route vẫn full publish như trước.
- `Core/Inc/stm32_uart2.h`: document snapshot freshness và native views; không
  thay struct layout/API. Direct loopback_commands_rejected vẫn cập nhật riêng.
- `Core/Inc/rx_backlog_trace.h`: default Trace0 độc lập UART profiler; explicit1
  chỉ dành cho capture tests/historical comparison. Không tối ưu/thêm trace code.
- `tests/usart2/test_stm32_uart2.c`: runtime assertions chuyển sang native counters,
  kiểm publication count/time và copied counters/slice giữ init values; UART
  profiler runtime UP_PUBLISH span calls0, RX/TX/recovery spans còn hoạt động.
- `tests/usart2/test_uart_publication.c`: mode0 init-only, native progress, spy
  xác nhận không begin/end phase11; poison debugger copies vẫn HELLO/recover được.
  Mode1 giữ toàn bộ field mapping/dirty-event/loopback/fault-test oracle cũ.
- `tests/usart2/Makefile`: capture-specific profile harness explicit Trace1 cho
  mọi TU để trace regression tiếp tục chạy dù firmware default Trace0.
- `tests/runtime/test_stm32_runtime.c`, `tests/runtime/Makefile`: thêm
  work-mandatory case cho actual runtime hooks, profile0/1 + sanitizer.
- `README_M4_1_RX_TRACE.md` và report này.

Không sửa transport/parser, common M1/M2, sf_commit_publish/atomic gate, Grant
Link, runtime foundation, main checkpoints, Work Budget policies/quotas,
cadence4/max5, backlog10ms, starvation8ms, HAL/.ioc/clock/baud/pins/IRQ,
.cproject hoặc PROJECT_STATUS.md. Không thêm scheduling/instrumentation layer.

## Publication semantics và source audit

Firmware decisions dùng static transport, actual loopback/fault-test state,
GL/M2 và runtime clock. Audit firmware references không có control consumer của
copied UART snapshots. Snapshot poison test là cross-check thực thi điều này.
sf_commit_publish của M2 là authoritative bank swap, hoàn toàn không phải UART
debugger publisher và không bị thay đổi.

Mode0, sau successful initialization:

| Fields | Freshness |
|---|---|
| ready/offline/rx_generation/rx_cursor/rx_pending/parser flags/tx_state | Init snapshot, không phải trạng thái hiện tại |
| counters/slice/loopback copied fields và g_usart2_fault_status | Init snapshot |
| publications/published_at_ms | Giữ count1 và timestamp lúc init, không phải timestamp0 bắt buộc trên board |
| native_counters/native_slice | Stable read-only pointers tới live transport fields |
| loopback_commands_rejected | Direct counter có thể tăng dù snapshot không refresh |
| g_usart2_test_diag/g_stm32_grant_cancel_status | Existing native diagnostics tiếp tục cập nhật như trước |

Không đọc volatile native views như một coherent concurrent C snapshot; debugger
Suspend trước khi inspect. Không ghi chúng để điều khiển FSM/clear faults. Mode1
vẫn full publication, bao gồm test state transitions và reject/recovery counters.

WB_UART_PUBLISH quota6000/IRQ2000 và fault handler vẫn tồn tại, không bị miễn
elapsed fault. Runtime0 chỉ không còn chạy unit không thiết yếu này. Mandatory
work, actual Safety deadline checks trước timestamp update, TIMEBASE latch,
epoch invalidation và permanent motor inhibit giữ nguyên.

## Actual host regressions và sanitizers

Từ repo root đã chạy `make -C tests/<suite> test sanitize` cho11 suites:

| Suite | Normal và ASan/UBSan |
|---|---|
| protocol | 17 /1344177 checks PASS |
| control | 25 /22132 PASS |
| stm32_app | 5 /150304 PASS |
| runtime | 16 /51676; admission8/273; platform/deadline/profile/mode cases PASS |
| usart2 | UT16/16052, faults17/9915, binding5/2762, negative/routing PASS |
| grant_link | 27 /92244; POST policy15/8900 trace0 và15/9285 trace1 PASS |
| rx_commit | 27 /9746 PASS |
| slicing | 7 /3372 PASS |
| rx_trace | 8 /5162 và startup guard PASS |
| bridge | 19 /380; STM32 simulation3/35252 PASS |
| uart_profile | 8 scenarios /48 PASS |

All11 commands exit0, không ASan/UBSan report. ASan detect_leaks0/halt1, UBSan
halt1 theo Makefiles. Actual publication outputs:

```text
UART publication mode0 init-only/native progress: PASS, 3072 checks
UART publication mode1 full snapshot/dirty events: PASS, 556 checks
```

Mode0 fixture thực thi HELLO/START/TC/REPORT/STOP/error recovery, xác nhận copied
snapshot không đổi và native RX/TX/recoveries/slices/frames tăng. Hook spies ghi0
phase11 begins/ends, nên publisher không bị chuyển sang một đường chạy không
budget. Poison copied ready/offline/tx_state/rx_bytes vẫn parse HELLO/recover;
state thực, packet eligibility và outputs không dựa vào các bản sao đó.

work-mandatory dùng WB_RX_BYTE quota1600 + IRQ2000: elapsed3600 được chấp nhận,
3601 latch RT_TIME_WORK_BUDGET/TIMEBASE, epoch0, motor disabled/inhibited. Actual
runtime hook tests profile0/1 đều42 checks PASS, normal/sanitizer. Ca phase11
elapsed8001 vẫn fault theo quota cũ dù production không gọi unit đó. Existing
deadline injection vẫn latch RT_TIME_DEADLINE và giữ first-fault snapshot.
Host costs/clock/HAL là synthetic; không phải đo IRQ/WCET hoặc hardware PASS.

## Actual target builds

CubeIDE2.2.0, ARM GCC14.3.1, project STM32F407VETx/HAL1.8.5 hiện có. Incremental,
chỉ4 integration configurations; không build historical Trace_ON:

```sh
/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration /tmp/m4_1_slicing_6afs69a8/configuration \
  -data /tmp/m4_1_slicing_6afs69a8/workspace \
  -build 'STM32_GPIO_Register/(Debug|Release|Profile_O0|Profile_Os)'
```

| Config | Profile/Trace/Runtime | text/data/bss | Build |
|---|---|---|---|
| Debug O0 | 1/0/0 | 65976/1048/10368 | PASS, 0 errors/0 warnings |
| Release Os | 0/0/0 | 34648/16/10224 | PASS, 0 errors/0 warnings |
| Profile_O0 | 1/0/0 | 65976/1048/10368 | PASS, 0 errors/0 warnings |
| Profile_Os | 1/0/0 | 37500/1048/10368 | PASS, 0 errors/0 warnings |

Preprocessing với actual config defines/includes xác nhận Trace0/runtime0 trên
cả4; nm không có RX trace symbols. g_usart2_status giữ layout240B, Work status
version2/660B; native lifetime/ownership không đổi. Disassembly Profile_Os đã lưu.
ELF đề nghị cho lượt board tiếp theo:

`Profile_Os/STM32_GPIO_Register_Profile_Os.elf`

SHA256: `0685487d2b8c6b4155990014eb9595ee84b44045083714c2d661368d082ff8fe`.
Build tag cũ được giữ; dùng hash và publication semantics mới để phân biệt.
Logs/commands/hash/diff trong ignored `build/m4_1_uart_publication_runtime0/`.
IDE env-hash metadata được phục hồi đúng bytes tại task entry.

## Một lượt HELLO một chiều30 giây

Người dùng tự nạp ELF Profile_Os trên, load đúng symbols/config. Không dùng ELF
historical Trace_ON hoặc ảnh của comparison cũ. GPIO17 ESP32 TX → PA3 STM32 RX,
GND chung; PA2 → GPIO16 ngắt, không PA2–PA3 loopback/motor. ESP32 phát HELLO100ms
như trước. Full reset STM32 → Run liên tục30s, không breakpoints/stepping/Live
Expressions → Suspend một lần cuối lượt. Không clear faults/counters hoặc Resume
để cộng tiếp cùng measurement window.

Expressions chính:

```text
*g_usart2_status.native_counters
*g_usart2_status.native_slice
g_usart2_status.publications
g_usart2_status.published_at_ms
g_stm32_grant_status.rx_hello
g_stm32_work_status.first_fault
g_stm32_work_status.phase[11]
g_stm32_runtime_status.runtime.elapsed_ms
g_stm32_runtime_status.runtime.missed_deadlines
g_stm32_runtime_status.runtime.time_faults
g_stm32_runtime_status.scheduler.service
g_stm32_app_status.motor_enabled
g_stm32_app_status.motor_output_inhibited
```

Các pointers chỉ dereference sau UART init. Nếu cần live ready/offline/TX state,
dùng GDB file-scope expression, không dùng copied fields:

```text
'stm32_uart2.c'::transport.ready
'stm32_uart2.c'::transport.offline
'stm32_uart2.c'::transport.tx_state
```

Existing native GL cancel view: `*g_stm32_grant_cancel_status`. Runtime Safety
status vẫn publish như trước; g_stm32_grant_status là optional app snapshot, nên
rx_hello có thể là publication gần nhất nếu Work Budget đã fault.

Mục tiêu đo lại: publications1, timestamp giữ lúc init; phase11 allowed/completed0;
native RX packets/TX START/TC/slices tiến triển; missed0/time_faults0 và motor0/
inhibited1. Nếu fault vẫn xuất hiện, giữ first_fault/first_deadline/service stats
và native recovery causes; không tăng quotas hoặc clear TIMEBASE để tiếp tục.

## Remaining limits

Chưa có hardware PASS mới, chưa chứng minh WCET/IRQ latency hoặc mọi scheduling
gap đã hết. WB_APP_PUBLISH phase9 và các work units khác vẫn có thể fault nếu
vượt engineering quota/deadline; không được miễn trong patch này. RX backlog/
closure/recovery policies giữ nguyên và có thể vẫn phát hiện obstruction.
Không flash, commit/push, đổi motor control hoặc PROJECT_STATUS.md.
