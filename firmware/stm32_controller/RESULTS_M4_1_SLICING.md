# M4.1 — Experimental UART slicing P3–P5

**SOURCE/HOST/TARGET BUILD PASS. Chưa flash hoặc đo hardware bản mới.**

Đầu vào hardware từ người dùng: cadence4/max5, Profile_Os/16 MHz; baseline
missed0/over_max0/max66766 cycles; one-way HELLO171, missed2/over_max63/max88649,
TX fail1/stale1/recovery1, motor inhibited1. Đây là số đo của bản TRƯỚC patch này.
Không dùng chúng làm verified WCET hoặc kết quả của ELF mới.

## 1. Files và API

Mới:
- `Core/Inc/work_hooks.h`: phase/result/budget-kind enums, main-only hook pair.
- `Core/Inc/work_budget.h`, `Core/Src/work_budget.c`: portable budget monitor,
  admission, absolute defer limit, per-phase elapsed maxima, immutable first fault.
- `../../tests/slicing/Makefile`, `test_slicing.c`: deterministic budget tests.
- Báo cáo này.

Sửa production:
- `Core/Inc/uart_transport.h`, `Core/Src/uart_transport.c`: `ut_poll()` trả
  DONE/YIELD/FAULT; startup `ut_set_work_hooks`; RX slices, recovery/TX cause
  diagnostics. Buffer/TX token/generation/lock contract giữ nguyên.
- `Core/Inc/grant_link.h`, `Core/Src/grant_link.c`: PRE/POST/transaction/TX units;
  yield không prepare/commit/offer; terminal TX/fault reconciliation độc lập;
  giữ physical backlog timer và M2 blocked/deadline bằng existing non-clean
  `sf_discard_rx` path, không tạo trial hoặc mất staged candidates.
- `Core/Src/stm32_app.c`: budget RAM publication; attached runtime luôn được
  nhận diện, kể cả khi yield, không fallback sang diagnostic parser.
- `Core/Inc/runtime_foundation.h`, `Core/Src/runtime_foundation.c`: thêm
  `RT_TIME_WORK_BUDGET=32`, `rt_work_fault()` latch TIMEBASE một lần/new bit.
  Không thay cadence4/max5, M2 timeout hoặc P1 admission semantics.
- `Core/Inc/stm32_runtime.h`, `Core/Src/stm32_runtime.c`: target hook binding,
  experimental quotas, `g_stm32_work_status`, build tag mới.
- `Core/Inc/stm32_uart2.h`, `Core/Src/stm32_uart2.c`: configure hooks; ADMIN/PUBLISH
  units; publication timestamp/count và read-only native counter pointers.
- `Core/Src/main.c`: bind runtime hooks sau UART init; Safety trước/sau workers;
  diagnostics/PA5 LED optional khi budget cho phép, trong USER CODE sections.

Sửa tests:
- `tests/usart2/test_uart_transport.c`, `tests/grant_link/test_grant_link.c`,
  `tests/runtime/test_stm32_runtime.c`: slicing/lifetime/STOP/defer/quarantine và
  target binding với fake CMSIS clock, pending SysTick, ISR/PRIMASK rejection.
- Makefiles của runtime/usart2/grant_link/rx_commit/stm32_app/bridge: dependencies
  cho hook header; runtime liên kết budget core mới.

Không sửa M1/M2 production, rx_commit/atomic gate, profiler implementation,
HAL, .ioc, UART baud/pins/clock/IRQ, linker/startup, ESP32 hoặc PROJECT_STATUS.md.
Giữ các thay đổi dirty/untracked có sẵn. Headless scanner env-hash đã đối chiếu
và phục hồi đúng cấu hình đầu task; không git revert/checkout configs.

## 2. Ownership và yield contract

```text
main: runtime_step -> uart2_step -> optional note/LED -> runtime_step
UART: ADMIN -> app GL -> optional APP publication -> optional UART publication
GL:   PRE -> UT slice -> POST -> [whole CLOSE transaction] -> [TX offer/send]
```

- Target runtime: tối đa8 bytes và1 closing candidate mỗi `ut_poll`; opening/
  empty sync delimiter là cheap byte. Closing delimiter + COBS/CRC/schema +
  synchronous borrowed-frame callback là một unit, không yield ở giữa.
- Peek rồi admission, chỉ dequeue sau ALLOW và integrity recheck dưới lock.
  Parser state/ingress byte timestamps/RX generation giữ qua các slices.
- YIELD/FAULT không chảy xuống prepare/commit/offer. IRQ có thể làm cut dirty
  sau UT DONE; POST kiểm lại và cũng không commit/offer nếu cut chưa sạch.
- `prepare -> gate -> finish/abort -> immediate post-unlock TX/health` là một
  logical unit. Không checkpoint/admission trong transaction hay PRIMASK.
  Existing atomic cut, pending peripheral/IRQ/TX/clock và stale-bank checks giữ.
- STOP/fault restrictive actions vẫn ngay trong classification. Ordinary
  candidates không tiêu thụ grant/refresh freshness trước atomic commit.
- Yield không reset backlog timer. Idle partial được M1 expire trước khi
  quyết định repair; malformed frame không tự biến thành recovery storm.
  M2 blocked guard được giữ riêng khỏi physical RX backlog, như storm fix.
- Recovery gọi tối đa một quiesce attempt mỗi poll; HAL abort/reset/init vẫn
  ngoài global IRQ mask. Active TX storage chỉ được release sau TC/quiescence.
- P1–P2 query/checkpoint APIs không đổi. Null hook pair giữ callers diagnostic/
  host legacy; runtime0 main LUÔN cài hooks. Mode1 không tham gia experiment này.

Periodic cadence vẫn4 ms, maximum5 ms. M2 event APIs có thể gọi sf_tick để áp
fault/timeout/obstruction; đây không phải thêm periodic dispatch ngoài cadence.
Không FSM trong ISR, dynamic allocation, HAL_Delay hoặc retry/busy-wait loop.

## 3. Admission và timing assumptions

**Tất cả target phases là WB_ENGINEERING=1. Không phase nào là WB_VERIFIED=2.**
WB_UNAVAILABLE=0 fail closed; class VERIFIED trong API chỉ là caller attestation,
không phải proof do API cung cấp. Không gán `rt_work_bound_t.verified=true` cho
engineering quotas và không nới P1 API để cho qua bound chưa xác nhận.

Chỉ bật experimental binding khi đã có permanent output inhibit và GUARD +
TRANSPORT barrier của M4.1. Không dùng controller này để bật motor.

### Quotas cấp cho thử nghiệm tại16 MHz

| ID | Phase | Unit cycles (engineering) |
|---:|---|---:|
| 1 | UT_SERVICE: timeout/terminal state | 2000 |
| 2 | RX_BYTE | 1600 |
| 3 | RX_FRAME: closing delimiter và toàn bộ callback | 24000 |
| 4 | UT_TAIL: idle expiry, pending TX start | 4000 |
| 5 | RECOVERY: quiesce/flush/rearm attempt | 16000 |
| 6 | GL_PRE: TX/health/obstruction | 12000 |
| 7 | GL_CLOSE: full prepare/gate/finish/abort/reconcile | 20000 |
| 8 | GL_TX: fresh checks/offer/encode/queue | 12000 |
| 9 | APP_PUBLISH | 6000 |
| 10 | UART_ADMIN: diagnostic command rejection/handling | 3000 |
| 11 | UART_PUBLISH | 6000 |
| 12 | MAIN_AUX: UART outer timing + PA5 | 5000 |
| 13 | GL_POST: cut/TX/health/observations | 12000 |

Các số là **quota engineering**, không phải upper bound đã chứng minh hoặc
observed maxima được đổi tên thành WCET. Profile_O0 có thể vượt quotas; ngay cả
Profile_Os cũng chưa được hardware xác nhận. Không tự tăng chúng để đạt PASS.

```text
T = 64000 cycles (nominal4ms), D = 80000 cycles (maximum5ms)
a = current DWT age from actual periodic service dispatch sample
required = unit + exit1000 + dispatch1000 + IRQ2000 + sampling1000

fresh feasibility: required + control24000 < T
current admission: a < T AND required < T-a AND control not due
```

Cost sau mẫu begin gồm hook bookkeeping và toàn bộ work/callback. Exit là
unconditional tail đến boundary tiếp theo; dispatch/sampling allowance bao
gồm kiểm tra/return về Safety. Các phase tiếp theo phải admission riêng bằng
age mới, không cộng lại cost phase đã xong. Control24000 chỉ xét feasibility
của fresh window, không trừ lần nữa khi cost control trước đã nằm trong age.

Elapsed đo bằng DWT chứa ISR interference: end so elapsed với unit+IRQ, không
cộng IRQ vào elapsed lần nữa. Exit/end-publication được dành riêng ở margins.
Đây vẫn là accounting dựa assumptions, chưa bound CPU execution, IRQ latency,
dispatch, sample hoặc toàn bộ tail. End kiểm crossing nominal/maximum, clock và
quota; phát hiện **sau unit**, không thể ngăn mọi overrun xảy ra.

Pending SysTick => DEFER; không dequeue, không coi tick pending đơn lẻ là clock
fault. HAL/DWT invalid/regression/stall/drift vẫn theo runtime. Work monitor
thêm kiểm DWT age>D, nên có thể latch budget bit32 dù guard HAL chưa có bit16.

Mandatory phase bị defer liên tục8 ms (2 nominal periods) => terminal
UNSCHEDULABLE/STARVATION; unavailable/overflow/fresh-window impossible cũng
terminal. Không DEFER vô hạn. Optional publication/LED được skip mà không tạo
starvation fault chỉ vì không đủ budget. Faulted-stream recovery work retire
RX budget wait episodes; không reset GL physical backlog timer vì yield.

## 4. Fault và diagnostics

Build tag: `M4.1_UART_SLICING_EXPERIMENT_V1`.

- `g_stm32_work_status`: version1, enabled/experimental/disabled/active,
  allowed/deferred/overruns/unschedulable, required/remaining, margins và per-phase
  kind/quota/count/max elapsed. Reader dùng equal-even publish_seq.
- `first_fault` immutable: phase/reason/kind, start/end/elapsed cycles, timestamp,
  unit quota và Safety age. Begin failure có elapsed0: phase phát hiện lỗi,
  không nhất thiết phase đã gây trễ. End failure có duration của unit vừa chạy.
- Reasons: CLOCK1, INTERVAL2, UNIT_OVERRUN3, RELEASE_CROSSED4,
  UNSCHEDULABLE5, STARVATION6, CONTEXT7.
- `RT_TIME_WORK_BUDGET=32` conservatively latch TIMEBASE, invalidate epoch, giữ
  motor disabled. Khác `RT_TIME_DEADLINE=16` của HAL age>5. Genuine deadline/clock
  được checkpoint trước khi thêm32, giữ first-deadline evidence. Cả hai có thể
  cùng có trong mask; không xóa lịch sử để tiếp tục phép đo.
- Unit overrun cho phép bounded maintenance với latch giữ nguyên; recovery
  overrun hoặc terminal unschedulable dừng controller, cần reset/review. Không
  tự abort/reinit lặp để cố vượt qua budget. Accepted TX buffer có thể vẫn giữ
  trong terminal state cho đến quiescence/reset; không tái sử dụng hoặc coi late
  TC là quyền mới. Không báo ready chỉ từ snapshot lịch sử.

`g_usart2_status.slice` là snapshot optional: slices/yields/defers, bytes/frames,
last/max bytes mỗi slice, TX start/queue/active/late-TC timeout causes.
`recovery_causes[bit]` đếm NEW recovery episode:0 HW,1 overflow,2 RX arm,3 TX start,
4 TX timeout,5 event overflow,6 generation,7 cancel,8 budget. History không tự
tạo recovery mới. Budget fault không tăng genuine HAL error counter.

`publications/published_at_ms` giúp nhận biết snapshot cũ. Dùng native pointer
views sau khi Halt để đọc counters hiện tại ngay cả khi publish bị defer hoặc
controller disabled. Các diagnostics này không được dùng làm authorization.

Safety service intervals vẫn ở `runtime_status.scheduler.service`; retained
profiler đo nested UT/GL/prepare/commit và IRQ như trước. Nếu fault xảy ra TRONG
worker, profiler freeze vẫn là last COMPLETED UART step; có thể không phải unit
vừa lỗi. Dùng first_fault để xác định phase hiện tại, không suy từ bank cũ.

## 5. Actual verification

Đã chạy từ repo root, mỗi suite normal và ASan/UBSan, tất cả exit0:

```sh
make -C tests/runtime test sanitize
make -C tests/slicing test sanitize
make -C tests/usart2 test sanitize
make -C tests/grant_link test sanitize
make -C tests/protocol test sanitize
make -C tests/control test sanitize
make -C tests/stm32_app test sanitize
make -C tests/rx_commit test sanitize
make -C tests/bridge test sanitize
make -C tests/uart_profile test sanitize
```

| Suite | PASS / checks mỗi normal và sanitizer |
|---|---|
| Budget core | 7 / 3372 |
| USART2 transport | 16 / 16052 |
| HAL binding | 5 / 2762; routing profile0 2870/profile1 2881; negative/isolation PASS |
| UART faults | 17 / 9915 |
| Grant Link | 23 / 69124 |
| Runtime | 16 / 51660; admission8/273; experimental binding33 checks mỗi profile0/1 |
| M1 | 17 / 1344177 |
| M2 | 25 / 22132 |
| M3.1 | 5 / 150304 |
| Atomic RX | 27 / 9746 |
| Bridge | 19 / 380 +3 STM32 simulations /32366 |
| Profiler | 8 cases /48 |

Host GCC15.2.0, normal O2, sanitizer effective O1; existing unchanged suites có
thể dùng binary cache nhưng đã chạy. No ASan/UBSan report trong tested paths;
detect_leaks=0:halt_on_error=1, UBSAN halt_on_error=1 theo harness.

Tests mới: partial/timestamp wrap; delimiter callback lifetime; no dequeue on
defer; one closing candidate; STOP/REPORT cả thứ tự qua nhiều slices; transaction
defer không trial; held backlog9/10; malformed stream progress; TX quarantine,
stale TC, one recovery; budget provenance/overflow/boundary/IRQ accounting,
pending SysTick, main context, overrun latch và immutable first evidence.

Synthetic workload (không phải ARM): UART23735 cycles, control4000, observed
400 units/199 services/max interval64470 cycles; fairness và interval<80000
asserted independently. Không dùng các kết quả synthetic làm actual WCET.

Target CubeIDE2.2.0 / ARM GCC14.3.1, project hiện có:

```sh
/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration /tmp/m4_1_slicing_6afs69a8/configuration \
  -data /tmp/m4_1_slicing_6afs69a8/workspace \
  -import /home/kietnt/Projects/graduation-thesis-wheelchair/firmware/stm32_controller \
  -build 'STM32_GPIO_Register/.*'
```

Final incremental command dùng cùng workspace, bỏ -import. Không repeated clean.
Cả4 compile/link 0 errors, 0 warnings. Actual rebuilt Core commands được audit:
Debug/Profile_O0 O0, Release/Profile_Os Os; Profile_Os explicit profiler1/runtime0.
Các symbols wb_begin/wb_end và g_stm32_work_status có trong mỗi ELF, tag mới đúng.

| Build | text | data | bss |
|---|---:|---:|---:|
| Debug | 64436 | 1048 | 10096 |
| Release | 33908 | 12 | 9952 |
| Profile_O0 | 64436 | 1048 | 10096 |
| Profile_Os | 36776 | 1048 | 10096 |

Profile_Os SHA256: `cfbec06e376544895e444813f9f0cc87815de75f7ff605b2235d839bcdea427c`.
Logs, per-suite exit codes, compile commands, saved ELF/maps và .su reports tại
ignored `build/m4_1_slicing/`. Static individual Profile_Os frames: ut_poll160 B,
gl_poll168 B, wb_begin104 B, wb_end80 B. Không phải call-chain stack watermark.

## 6. Hardware procedure và Expressions

Không có hardware PASS mới. Không flash, commit/push hoặc sửa PROJECT_STATUS.md.

1. Chọn **Profile_Os**, Build Project; Debug Configurations chọn đúng
   `Profile_Os/STM32_GPIO_Register_Profile_Os.elf`. Người dùng chủ động nạp bằng
   ST-LINK. Kiểm tag mới, mode0, profiler.version1, scheduler period4/deadline5,
   work.experimental1 và mọi phase kind1. Nếu rebuild, ghi SHA của ELF thực dùng.
2. Baseline: không motor/driver, ESP32 tách UART, PA2↔PA3 như baseline cũ. Full
   reset và chạy liên tục10 s, không breakpoint/live DR read/Halt-Resume giữa
   cửa sổ. Halt cuối, chỉ nhận equal-even publication snapshots. Lặp nhiều boot.
3. Mục tiêu: missed_deadlines0, over_max_cycles0, max service interval<=80000,
   work faults/overruns/disabled0, motor0/inhibit1/setpoints0. Baseline runtime0
   không tự chạy bộ6-frame loopback; không dùng diagnostic start keys.
4. One-way: tắt nguồn khi đổi dây, tháo PA2↔PA3 jumper; GPIO17 TX→PA3 RX, GND
   chung, PA2→GPIO16 vẫn tách. ESP32 ổn định trước reset STM32. Cùng ELF/profiler/
   cửa sổ10 s, lặp clean resets. Theo dõi rx_hello/bytes/frames tiến triển, slice
   max_bytes<=8, last_frames<=1; defer có thể tăng nhưng progress phải tiếp tục.
5. Nếu work fault32: chụp first_fault/phase/quota/elapsed, native UART counters,
   Safety interval và flags FE/recovery. Nếu genuine16, chụp thêm first_deadline.
   Không tăng deadline/quota hoặc clear latch trong RAM để biến run thành PASS.
   disabled1/UNSCHEDULABLE cần reset và review phase trước run mới.
6. Fault/recovery đã có host tests. Runtime0 vẫn từ chối M3.2 FI start keys.
   Defined peripheral ORE test mode1 là phép thử riêng, không chứng minh sliced
   runtime0; synthetic injection cũng không chứng minh electrical FE/ORE.

```c
g_stm32_runtime_build_tag
g_stm32_runtime_status.scheduler.service
g_stm32_runtime_status.runtime.missed_deadlines
g_stm32_runtime_status.runtime.time_faults
g_stm32_runtime_status.runtime.first_deadline
g_stm32_work_status.publish_seq
g_stm32_work_status
g_stm32_work_status.first_fault
g_stm32_work_status.phase[3]
g_stm32_work_status.phase[7]
g_usart2_status.publications
g_usart2_status.published_at_ms
*g_usart2_status.native_counters
*g_usart2_status.native_slice
g_usart2_status.native_slice->recovery_causes[7]
g_usart2_status.native_slice->recovery_causes[8]
g_stm32_grant_status
g_stm32_app_status
g_uart_profile.first_deadline
g_uart_profile.first_fe
g_uart_profile.first_recovery
```

Cycles/16000 là ms ở cấu hình hiện tại. Native views chỉ để quan sát khi Halt,
không sửa counters hoặc gọi functions từ Expressions. Ready snapshot có thể cũ
khi publication bị skip; ready cũng không phải peer/session authorization.

## 7. Residual risks

Không proven WCET/IRQ/dispatch bound, actual<=5ms guarantee hoặc runtime stack
watermark. Một indivisible callback/transaction/recovery vẫn có thể vượt quota
và deadline trước khi monitor phản ứng. Quotas sai có thể gây false conservative
fault/UNSCHEDULABLE; không tự tune. Optional diagnostics có thể stale.
Sustained full-baud adversarial patterns có thể vượt service capacity và gây
overflow/backlog fail-safe; fairness test là tải synthetic đã nêu, không bảo đảm
mọi traffic. Real REPORT/positive atomic commit/STOP qua ESP32 và physical FE/ORE
của ELF mới chưa được verified. Hard motor inhibit và GUARD phải được giữ cho
toàn bộ experiment; không chuyển cấu hình này sang motor-enabled integration.
