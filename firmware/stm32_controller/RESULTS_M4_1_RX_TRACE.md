# M4.1 — First-CANCEL instrumentation results

SOURCE/HOST/TARGET BUILD VERIFIED. Không flash, không có hardware conclusion mới.
User input trước patch: first CANCEL57/since46/GL last_clean44/cursor29,
pending+partial, Work faults0/Safety misses0/HAL0, total RX_BACKLOG CANCEL40.
Không coi đây là số đo của ELF mới hoặc đã xác định nguyên nhân A/B.

Field definitions và Bước B trực tiếp: `README_M4_1_RX_TRACE.md`.

## Exact files/functions

Mới:

- `Core/Inc/rx_backlog_trace.h`: compile switch, events/exit reasons, RAM schema,
  main-only port/API và compile-out macro.
- `Core/Src/rx_backlog_trace.c`: arm/window, bounded ring/coalesce/drop, consistent
  cut capture, clean/first-FRAME latches, admission cache, first CANCEL freeze,
  DWT bracket counters. Không có writer nào vào control state.
- `../../tests/rx_trace/Makefile`, `test_trace.c`: A/B/peripheral/bounds/behavior
  equivalence và host benchmark, actual M1/M2/UT/GL + fake input.
- Hai tài liệu README/Results này.

Sửa:

- `Core/Src/uart_transport.c`: `slice_exit`, `ut_poll`, `ut_rx_cut` thêm hooks và
  diagnostic exit labels. Không đổi dequeue/admission/parser/callback/return
  result semantics. After-unit clean probe chỉ chạy sau callback/work_end và
  cheap candidate check; ordinary final cut được capture trước unlock.
- `Core/Src/grant_link.c`: `observe_rx_backlog`, `observe_clean_before_post`,
  `admit_result`, `gl_poll`, `backlog` thêm window/scope/reconciliation/fresh
  outcome/freeze markers. Freeze nằm trước request RX_BACKLOG recovery; không
  thay quyết định hoặc reset timer từ trace.
- `Core/Src/work_budget.c::wb_begin`: cache computed decision values sau existing
  status publication, không gọi inspector lại hoặc đổi arithmetic/thresholds.
- `Core/Src/stm32_runtime.c::work_clock`: ghi cùng pending SysTick value đang dùng
  cho control_due, không đọc ICSR thêm lần nữa cho quyết định chức năng.
- `Core/Src/stm32_uart2.c`: `set_work_hooks` bind trace startup runtime0;
  `trace_stamp` đọc HAL/DWT, `trace_hardware` đọc SR/CR1/CR3/BRR/NVIC. Không DR.
- `../../tests/usart2/test_stm32_uart2.c`: actual-binding freeze/register test.
- Makefiles runtime/usart2 thêm module khi profile enabled; grant_link/rx_commit/
  stm32_app thêm header dependency. Không đổi compile optimization/settings.

Giữ source dirty có sẵn. Không sửa .ioc/.cproject, linker/startup, clocks/baud/
pins/IRQ, main scheduler, M1/M2, rx_commit/atomic gate, ESP32, hoặc PROJECT_STATUS.
Headless chỉ đổi scanner env-hash; đã phục hồi task-entry bytes, giữ diff có sẵn.

Trace code không trả permission/result cho logic chức năng. Không dynamic
allocation/printf/waits, không ISR logging, không recovery calls trong module.
Existing motor inhibit, GUARD/TRANSPORT, TIMEBASE và deadline/quota checks giữ.
Instrumentation có thể đổi elapsed timing; không tuyên bố hardware behavior
không bị perturb chỉ vì các quyết định nguồn được giữ nguyên.

## Actual host tests

Tại repo root, từng lệnh normal + ASan/UBSan exit0:

```sh
make -C tests/protocol test sanitize
make -C tests/control test sanitize
make -C tests/stm32_app test sanitize
make -C tests/usart2 test sanitize
make -C tests/runtime test sanitize
make -C tests/grant_link test sanitize
make -C tests/rx_commit test sanitize
make -C tests/bridge test sanitize
make -C tests/slicing test sanitize
make -C tests/uart_profile test sanitize
make -C tests/rx_trace test sanitize
```

Host GCC15.2.0; normal O2, sanitizer effective O1; ASAN detect_leaks0/halt1,
UBSAN halt1. Không ASan/UBSan report. Một số unchanged suites dùng binary cache
nhưng đã thực thi. Rebuild incremental sau final source changes, không clean.

| Suite | Actual output mỗi normal/sanitizer |
|---|---|
| M1 | 17 PASS /1344177 checks |
| M2 | 25 PASS /22132 |
| M3.1 | 5 PASS /150304 |
| Grant Link | 27 PASS /92241 |
| Atomic RX | 27 PASS /9746 |
| Runtime | 16 PASS /51676; admission8/273; scheduler profile0 63/profile1 65; work binding38 mỗi profile |
| UART transport | 16 PASS /16052 |
| UART fault runner | 17 PASS /9915; negative/isolation cases PASS |
| HAL binding | 5 PASS /2762; runtime routing profile0 3094/profile1 3105 |
| Publication | mode0 3253/mode1 556 |
| Bridge | 19 PASS /380 và3 STM32 simulations /35252 |
| Slicing / profiler | 7 PASS /3372 và8 cases /48 |
| New RX trace | 7 PASS /5124 |
| Actual trace HAL binding | PASS /24; fake USART type không có DR field |

New deterministic traces:

```text
TRACE A: ingress46..48, delimiter queued48; FRAME defer50/53/57;
         clean=0; head29/tail28/used27; freeze57/since46
TRACE B: raw clean50 AFTER callback; TAIL YIELD + reconciliation PRE defer;
         GL last_clean44; new obstruction53 inherits46 -> freeze57
TRACE B IRQ: exact UT final cut clean50 survives in trace;
             RX before GL fresh sample -> rejection, not a motion permission
TRACE peripheral: ring4/4 empty but combined pending + partial;
                  HW SR/CR/NVIC frozen, no DR access
RESULT: 7 RX trace scenarios PASS, 0 failed, 5124 checks
```

Các traces là injected schedules/inputs, không phải suy ra ARM elapsed costs.
Test real wb_begin kiểm required29000/remaining24000, pending SysTick và POST
decision sau clean acknowledgement. Bounds test ép circular wrap/coalesce/drop,
giữ clean latch, frozen/even publication và byte-for-byte immutable sau recovery.
Functional digest của trace enabled/disabled dưới cùng inputs so RX/TX/recovery
counters, epoch/FSM/permission/commit và kết quả giống nhau.
Actual binding test chạy `trace_hardware` thật với fake HAL, kiểm registers không
bị consume/reset khi capture và motor vẫn inhibited. Nó không chứng minh FE/ORE
hay peripheral pending thực trên STM32.
Test bổ sung xác nhận clean chỉ xuất hiện trong snapshot sau quyết định CANCEL
không bị ghi nhầm vào pre-decision clean counter/latches để kết luận B.

## Host overhead và target measurement hooks

Actual final host benchmark (20.000 calls, inactive fast-path so với active
snapshot/coalesce trong fixture; không phải build compile-out so với compile-in):

```text
HOST BENCH: 20000 sample calls, disabled=138923 ns,
enabled=3155944 ns, enabled mean=157 ns/call;
host fixture + capture/coalesce, NOT ARM WCET
```

Đây là mean của một host run, chịu scheduling/cache/compiler effects, không
upper bound. Benchmark không bao phủ mọi first-FRAME/freeze/hardware path.
Không chuyển157 ns thành STM32 cycles.

Các `capture_*`, `admission_*`, `mark_*` DWT counters đã cài. Capture bracket gồm
cut/record/latch và IRQ interference; mark/cache có bracket riêng. Fast checks,
window resets, exit bookkeeping/first-FRAME latch và final tails không được bao
phủ hoàn toàn bởi các counters đó. Existing UT/GL/UART profiler spans ghi elapsed
work bao gồm toàn bộ instrumentation. Không trừ các maxima độc lập để tính cost.

Chưa chạy STM32, nên **chưa đo được overhead ARM và chưa chứng minh nó đủ nhỏ**.
Các vùng IRQ mask chỉ capture RX scalars/peek, bounded tick/DWT read và first
CANCEL register reads. Full record append/copy ở ngoài mask. Không có measured
PRIMASK WCET/latency. Giữ quotas và Work/TIMEBASE faults để việc perturb timing
vẫn lộ ra; không tăng allowance để làm trace PASS.

## STM32 build evidence

CubeIDE2.2.0, ARM GCC14.3.1; existing imported workspace/project:

```sh
/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration /tmp/m4_1_slicing_6afs69a8/configuration \
  -data /tmp/m4_1_slicing_6afs69a8/workspace \
  -build 'STM32_GPIO_Register/.*'
```

Bốn compile/link PASS, 0 errors/0 warnings. New C source được CubeIDE tự include
trong Core/Src, không thay .cproject. Actual generated compiler commands và
ARM preprocessing đã xác nhận macros từng config:

| Config | C flags | trace/profile/runtime | text | data | bss |
|---|---|---|---:|---:|---:|
| Debug | O0 | 1/1/0 | 70340 | 1048 | 14864 |
| Release | Os | 0/0/0 | 34628 | 16 | 10184 |
| Profile_O0 | O0 | 1/1/0 | 70340 | 1048 | 14864 |
| Profile_Os | Os | 1/1/0 | 40408 | 1048 | 14864 |

`g_stm32_rx_trace` tồn tại trong configs trace1, không có ở Release trace0.
Trace status3996 B; module thêm tổng4536 B bss khi bật so với clean-cut artifact.
Profile_Os text tăng2924 B. Existing Grant/UART/fault published sizes vẫn256/240/
128 B, không bulk copy trace trong publisher. Release bss không đổi.

Static Profile_Os .su: rbt_cut_locked40 B, rbt_cut_finished56 B, append24 B,
mark64 B, rbt_admission72 B. Không phải call-chain stack, watermark hoặc WCET.
Disassembly trace_hardware đọc USART offsets0(SR),12(CR1),20(CR3),8(BRR) và
NVIC pending; không đọc USART offset4(DR). Đã lưu disassembly để review.

ELF người dùng tự nạp cho Bước B:
`Profile_Os/STM32_GPIO_Register_Profile_Os.elf`

SHA256: `d2e5b90cdd0af1343177ef32d2f15ae54f8c8da5b452b0cac07e6fb3e20c563e`.
Build tag vẫn `M4.1_UART_SLICING_EXPERIMENT_V1`; kiểm thêm trace schema1/enabled1
và SHA, không dùng tag cũ đơn lẻ để nhận diện artifact.

Actual logs, per-suite exits, full task-entry diff/source hashes, compiler
commands, saved ELF/maps/.su và disassembly: ignored `build/m4_1_rx_trace/`.

## Hardware action và remaining limits

Chuyển trực tiếp sang **Bước B một chiều** theo README, không bắt buộc baseline:
giữ GPIO17→PA3/GND chung/reverse disconnected, tự nạp Profile_Os, full reset,
chạy liên tục khoảng2 s rồi Suspend. Chỉ diễn giải snapshot khi frozen1/seq chẵn.
Export trace cùng native first CANCEL, Work first_fault, Safety intervals và
motor inhibit. Nếu instrumentation gây Work fault trước first CANCEL, báo đúng
tình trạng đó; không clear latch, nới quota hoặc ép timing về57 ms.

Chưa có hardware trace A/B mới; không kết luận nguyên nhân40 recoveries trước.
No sampled clean không chứng minh mọi instantaneous hardware gap đều dirty;
dropped records giới hạn reconstruction. Positive clean cùng identity được giữ
riêng giúp xác nhận missed GL observation, không cấp motion permission.
Không flash, commit/push, thay PROJECT_STATUS.md hoặc bắt đầu M4.2.
