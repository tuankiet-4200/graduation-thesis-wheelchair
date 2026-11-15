# M4.1 — Closure POST vs Maintenance POST

Source/host/build verified. Chưa flash hoặc hardware-verify patch này.

## Scope và files thay đổi trong lượt này

- `Core/Inc/work_hooks.h`: append `WB_GL_POST_MAINTENANCE=14`; IDs0..13 giữ nguyên.
- `Core/Src/grant_link.c::gl_poll`: chọn phase13 nếu `batch_open || blocked`,
  còn lại phase14. Cùng POST body; begin/end dùng cùng phase được chọn.
- `Core/Src/work_budget.c::wb_begin`: phase14 chỉ được miễn STARVATION giống
  optional work; feasibility/admission/clock/interval/elapsed checks không đổi.
  `wb_init` publish version2 vì phase array thêm một slot.
- `Core/Src/stm32_runtime.c::stm32_runtime_work_hooks`: phase14 quota12000,
  cùng `WB_ENGINEERING`; tất cả quotas/margins/defer_limit cũ giữ nguyên.
- `tests/grant_link/test_post_schedule.c`:15 scheduling/policy cases trace0/1.
- `tests/runtime/test_stm32_runtime.c`: kiểm IDs13/14, version2, quota12000 và
  reservation17000 qua actual target hook binding với fake HAL.
- `tests/grant_link/README.md` và report này.

Không sửa M1/M2, POST business body, UT/ut_idle gate, parser/trace/publisher,
atomic commit, RX backlog10ms, TX timeout, STOP/recovery, RNG/startup hoặc motor
inhibit. Không đổi cadence4/max5, clock, baud, pins, IRQ, .ioc/.cproject hoặc
PROJECT_STATUS.md. Không thêm tracing framework/bulk publication.

## Policy và invariants

| Phase | Điều kiện hiện tại trước admission | Quota | Reservation | Starvation |
|---|---|---:|---:|---|
| 13 WB_GL_POST | batch_open hoặc blocked | 12000 | 17000 | Mandatory8ms |
| 14 WB_GL_POST_MAINTENANCE | Cả hai false | 12000 | 17000 | DEFER không phát sinh STARVATION |

Reservation = unit12000 + exit1000 + dispatch1000 + IRQ2000 + sampling1000.
Period64000, maximum80000 cycles tại16MHz. Cả hai chỉ ALLOW khi age<47000 và
không control_due/pending SysTick. Quota là engineering input, không WCET được
chứng minh; không dùng hardware observed max4531 để thay bound.

Phân loại lại từ main-owned M2 state mỗi lần admission, không dùng post_pending,
ut_idle, TX progress hoặc clean history làm bằng chứng transaction hoàn tất.
Begin/end cùng phase dù downstream health phát hiện thêm fault/obstruction.
Maintenance không tự mở batch hoặc cấp motion permission. IRQ tạo dirty cut
sau classification vẫn phải qua POST fresh health và atomic gate cũ.

Wait13 và wait14 nằm ở slots riêng. Không code nào mới xóa wait13; byte progress,
YIELD, TX progress hoặc maintenance ALLOW không refresh nó. POST ALLOW chỉ hoàn
tất POST unit; nếu CLOSE defer/batch chưa đóng, lần POST sau vẫn bắt buộc và
GL_CLOSE còn watchdog riêng. M2 commit/discard mới có thể kết thúc batch/blocked.
Các historical counters giữ nguyên; maintenance waiting1 lâu không đồng nghĩa
closure starvation. Tổng counts13/14 mới không so trực tiếp phase13 cũ vốn gộp
cả hai loại. Native status layout version2 yêu cầu load đúng ELF mới.

## Actual host verification

Từ repository root, đã chạy `make -C tests/<suite> test sanitize` cho cả11 suites:

| Suite | Normal và ASan/UBSan |
|---|---|
| protocol | 17 tests /1344177 checks PASS |
| control | 25 /22132 PASS |
| stm32_app | 5 /150304 PASS |
| runtime | 16 /51676; admission8/273; target work binding42 checks profile0/1; các platform cases PASS |
| usart2 | UT16/16052, faults17/9915; binding/publication/runtime routing PASS |
| grant_link | 27 /92244 PASS |
| new POST trace0 | 15 /8900 PASS |
| new POST trace1 | 15 /9285 PASS |
| rx_commit | 27 /9746 PASS |
| slicing | 7 /3372 PASS |
| rx_trace | 8 /5162 + startup source-order guard PASS |
| bridge | 19 /380; STM32 simulation3/35252 PASS |
| uart_profile | 8 scenarios /48 checks PASS |

All11 make commands exit0, không ASan/UBSan report. ASan detect_leaks0/halt1 và
UBSan halt1 theo existing Makefiles. Trace variant bật RX trace1 trên mọi TU,
portable runner không chạy target DWT profiler. Không measured ARM WCET.

Actual deterministic outputs:

```text
TRACE maintenance wait3..11, TX age9<10: no Work fault;
TC11 drained12; closure counters unchanged
TRACE maintenance since0 does not leak: closure starts12,
faults20 (8ms), not12
RESULT: 15 GL_POST scheduling tests passed, 0 failed, 8900 checks (trace=0)
RESULT: 15 GL_POST scheduling tests passed, 0 failed, 9285 checks (trace=1)
```

Tests giữ closure STARVATION8ms; POST ALLOW/CLOSE DEFER không bị relabel thành
maintenance và CLOSE vẫn fault8ms; mỗi nhánh batch_open/blocked đều mandatory;
RX progress/malformed delimiter/YIELD không refresh closure wait; maintenance
elapsed14000 còn hợp lệ nhưng14001 fault, TIMEBASE/epoch invalidation/motor safe.
Các ca cũ STOP/REPORT ordering, RX backlog10, stale cut, TX timeout/late callback,
recovery-storm và atomic commit giữ nguyên expected behavior.

## Actual STM32 builds và ELF

CubeIDE2.2.0, ARM GCC14.3.1, existing STM32F407VETx project, HAL1.8.5. Incremental:

```sh
/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration /tmp/m4_1_slicing_6afs69a8/configuration \
  -data /tmp/m4_1_slicing_6afs69a8/workspace \
  -build 'STM32_GPIO_Register/.*'
```

| Config | Profile/trace/runtime | text/data/bss | Result |
|---|---|---|---|
| Debug O0 | 1/1/0 | 70472/1048/14904 | PASS, 0 errors/0 warnings |
| Release Os | 0/0/0 | 34688/16/10224 | PASS, 0 errors/0 warnings |
| Profile_O0 | 1/1/0 | 70472/1048/14904 | PASS, 0 errors/0 warnings |
| Profile_Os | 1/1/0 | 40512/1048/14904 | PASS, 0 errors/0 warnings |

Actual Profile_Os command giữ Os/profile1/runtime0; trace default bằng shared
profile macro. Bss tăng40B tổng do phase/policy slot và alignment; native grant
status vẫn256B, RX trace3996B. Work status660B/version2; không copy qua publisher.

ELF: `Profile_Os/STM32_GPIO_Register_Profile_Os.elf`.
SHA256: `0ade1b34f406fe54836cff93e8a77e2b56fe909ea232eb59f9029c4f7191bf93`.
Build tag giữ `M4.1_UART_SLICING_EXPERIMENT_V1`; dùng ELF hash và work.version2
để phân biệt với bản trước. Logs/commands/disassembly/diff trong ignored
`build/m4_1_post_classification/`. IDE env-hash cache được trả về task-entry bytes.

## Một lượt HELLO một chiều trên board

Người dùng tự nạp đúng Profile_Os ELF trên. ESP32 GPIO17 TX → STM32 PA3 RX,
GND chung; chiều PA2 → GPIO16 ngắt, không PA2–PA3 loopback, không motor. ESP32
phát HELLO; full reset STM32 rồi Run liên tục, không stepping startup. Suspend
sau15s hoặc khi first Work/TIMEBASE fault hay CANCEL xuất hiện trước; không clear
counters/faults qua debugger.

```text
g_stm32_work_status.version
g_stm32_work_status.phase[13]
g_stm32_work_status.phase[14]
g_stm32_work_status.first_fault
g_stm32_work_status.disabled
g_stm32_runtime_status.runtime.missed_deadlines
g_stm32_runtime_status.runtime.time_faults
g_stm32_grant_status.rx_hello
g_stm32_rx_trace
g_stm32_app_status.motor_enabled
g_stm32_app_status.motor_output_inhibited
```

Mục tiêu: version2, cả hai budget_cycles12000; HELLO và closure completions tiến
triển, missed0/time_faults0, first_fault.valid0/disabled0, motor0/inhibited1.
Maintenance DEFER/waiting được phép tăng mà không Work starvation. Nếu phase13
vẫn fault, đó là admission với M2 closure pending theo policy8ms; chưa chứng minh
nguyên nhân RX vật lý bị kẹt. Nếu RX_BACKLOG CANCEL thì giữ frozen/cancel/records
và count/dropped để phân tích theo trace có sẵn, không tăng timeout.

Chưa có hardware PASS mới. Chưa chứng minh WCET, IRQ latency, fairness dưới mọi
load hoặc đã hết STARVATION/RX_BACKLOG trên board. Không flash/commit/push hay
PROJECT_STATUS.md modification.
