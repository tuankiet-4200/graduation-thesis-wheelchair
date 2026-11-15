# M4.1 bounded cooperative scheduling — P1/P2 và stop gate

**P1/P2 SOURCE/HOST/BUILD PASS. DỪNG TRƯỚC P3–P5 THEO YÊU CẦU.**
Không có bounded UART integration hoặc hardware PASS mới. Không dùng ELF này để
khẳng định đã sửa Safety deadline miss. Không flash, commit/push hoặc sửa
PROJECT_STATUS.md. Không thay period5 ms, max interval5 ms, clock/pins/IRQ/protocol.

## 1. Kết quả theo thứ tự thực hiện

| Phần | Thay đổi | Kiểm chứng trước khi tiếp tục |
| --- | --- | --- |
| P1 | runtime_foundation inspector, checkpoint, admission, dedup missed gap | runtime +8 test mới, normal/ASan/UBSan PASS; Debug/Release/Profile_O0/Profile_Os compile/link PASS |
| P2 | STM32 facade main-only, pending SysTick rejection, RAM diagnostics, freeze first work | runtime +3 platform cases mới, normal/ASan/UBSan PASS; cả4 target PASS |
| Stop gate | period=deadline không có dispatch headroom; thiếu target WCET/IRQ bounds | Counterexample core và actual STM32 wrapper với fake clocks xác nhận không có strict5ms proof |
| P3/P4/P5 | **Chưa triển khai** | Không sửa transport, GL, main hoặc lắp admission policy |

Có hai điều cần tách biệt: admission có thể ngăn UART bắt đầu một unit quá sát
hạn; nó không tự bảo đảm mọi actual Safety start-to-start interval≤5 ms.

Default source vẫn `{16000000,5,5,10,2,10}`. Control chỉ dispatch khi HAL age≥5,
fault khi HAL age>5. Healthy/DUE checkpoint không dispatch periodic control.

Core fixture không có UART: release80000 + jitter1 → control poll-entry anchor
80001 cycles; HAL vẫn5 ms, guard cũ không fault. STM32-wrapper fixture: checkpoint
và clock-read dispatch mất tổng2 cycles giả → anchor80002. Safety call thực không
thể bắt đầu trước anchor này. Đây là **mô hình xác định**, không đo latency ARM.
Nó là counterexample cho việc suy strict5ms từ việc giữ period=deadline và thêm
checkpoint; không phải phép đo nguyên nhân duy nhất của run hardware trước đó.

Không tự đổi period, thêm timer ISR, nới deadline hoặc ép TIMEBASE clear để đi
qua stop gate. Muốn tiếp tục cần quyết định rõ yêu cầu strict physical/DWT interval
và giải pháp release/dispatch headroom, cùng bound từng work unit và IRQ.
Timer5 ms đơn thuần cũng không tự xóa latency/jitter.

## 2. Files/functions thay đổi trong lượt này

P1:
- `Core/Inc/runtime_foundation.h`: types/checkpoint/admission API; diagnostic
  source của first deadline; context nhớ gap đã report.
- `Core/Src/runtime_foundation.c`: `rt_inspect_time`, `rt_admit`, `rt_checkpoint`,
  `record_deadline`; `rt_poll` dùng record helper để không đếm lại cùng gap.
- `../../tests/runtime/test_admission.c`:8 test mới, fake clock và literal costs.
- `../../tests/runtime/Makefile`: build/run tests mới normal và sanitizer.

P2:
- `Core/Inc/stm32_runtime.h`: appended scheduler diagnostic schema1, facade APIs.
  Prefix schema2 cũ và build tag được giữ; hash ELF phân biệt build.
- `Core/Src/stm32_runtime.c`: `stm32_runtime_checkpoint`, `stm32_runtime_admit`,
  `scheduler_context`, `publish_scheduler`, `freeze_first_work`.
- `../../tests/runtime/fake_hal/stm32f4xx_hal.h`: IPSR/PRIMASK read doubles.
- `../../tests/runtime/test_stm32_runtime.c`: scheduler, scheduler-jitter,
  profiler freeze qua checkpoint, unavailable/ISR/masked/diagnostic-mode cases.
- Báo cáo `RESULTS_M4_1_BOUNDED_P1_P2.md` này.

Đường dẫn tests ở trên tương đối từ firmware/stm32_controller. Không sửa source
M1/M2, uart_transport, grant_link/recovery-storm patch, rx_commit, UART adapter,
profiler, main, HAL, startup/linker, ESP32, `.ioc` hoặc cấu hình build. Headless
metadata đã kiểm XML và phục hồi đúng bytes snapshot đầu task, giữ cả4 config và
các thay đổi có sẵn của người dùng; không git checkout/revert chúng.

## 3. Quy tắc API và bounds

`rt_inspect_time`: chỉ quan sát, không cập nhật context, không M2/RNG/Safety stamp.
Dùng cùng invalid/regression/stall/drift/HAL-deadline policy của runtime hiện có.
`rt_checkpoint`: không chạy control hoặc RNG khi khỏe mạnh/DUE; chỉ force-safe
qua fault path hiện có khi xuất hiện fault bit mới. Fault latch không bị clear.
Một gap được đếm một lần dù checkpoint lặp, và không đếm lại lúc rt_poll xử lý
cùng gap. Sau actual periodic dispatch, gap mới có thể được ghi nhận.
First snapshot chỉ ghi một lần; origin checkpoint được báo riêng.

`rt_admit` là query không side effect, kết quả:

| Enum | Giá trị | Ý nghĩa |
| --- | ---: | --- |
| RT_ADMIT_UNSCHEDULABLE | 0 | Không có bound, bound invalid/overflow hoặc không vừa fresh window |
| RT_ADMIT_ALLOW | 1 | Thỏa phép tính với các bound caller đã cung cấp |
| RT_ADMIT_DEFER | 2 | Không vừa remaining budget |
| RT_ADMIT_CONTROL_DUE | 3 | Trả dispatcher; chưa tự chạy control |
| RT_ADMIT_FAULT | 4 | Clock/context không hợp lệ hoặc hiện đang quá hạn |

Fault và control-due có ưu tiên trước việc xét unit; CONTROL_DUE không cho phép
chạy unit có bound chưa xác nhận. Default zero bound không bao giờ tạo ALLOW.

```text
required = unit + exit_to_checkpoint + dispatch + IRQ_margin
fresh_cost = required + control_cost

verified && unit>0 && control_cost>0
&& sums không overflow
&& fresh_cost < period_cycles
&& required < remaining_cycles
```

Remaining dùng DWT modulo từ control poll-entry anchor. So age với limit trước
khi trừ để không underflow. Giữ guard HAL5 ms; không biến DWT thành ngưỡng fault
mới hoặc lấy tolerance2 ms của drift-check làm Safety allowance.

`verified` chỉ là **caller attestation**, không phải proof mà API tự tạo.
**Không có bảng target WCET nào được cài đặt**. Các số trong tests (unit23735,
exit1000, dispatch100, IRQ500, control4000 cycles) là vector synthetic để kiểm
phép tính. Unit23735 cũng là số được người dùng cung cấp, nhưng không được dùng
làm production WCET. `verified=true` trong fixture chỉ mô hình hóa đầu vào đã
được giả định có bound; không chứng nhận các số đó trên ARM.

Các facts đã xác nhận: core config16 MHz/5 ms cho80000 cycles; số học overflow,
wrap và boundary đã có host tests. Chưa xác nhận: WCET parser+callback,
transaction, recovery, control, facade publication/exit hoặc IRQ latency.

TIMEBASE history không tự cấm mọi bounded maintenance khi clock hiện tại khỏe.
Test cho admission ALLOW sau một historical TIMEBASE vẫn giữ epoch0/latch;
`stm32_runtime_commit_clock` tiếp tục trả UT_CLOCK_FAULT. Admission không phải
permission, RX-cut certification hoặc quyền commit.

STM32 facades từ chối ISR hoặc PRIMASK-masked context mà không publish/M2 call.
Caller vẫn phải ở safe boundary, không ở borrowed-frame callback hoặc prepared
transaction. Pending SysTick downgrade ALLOW→DEFER, không tự tạo recovery/fault.
Facade bookkeeping phải thuộc dispatch/exit bound tương lai; chưa có bound đó.

## 4. Actual host results

Sau P1:

```sh
make -C tests/runtime test sanitize
```

P1 normal và ASan/UBSan: runtime14/51489 PASS; admission8/433 PASS; tất cả platform
và profile-deadline regressions PASS. Không đi sang P2 trước khi lệnh exit0 và
cả4 target builds PASS.

Sau P2, chạy lại lệnh trên; actual normal và sanitizer đều có:

```text
RESULT: 8 admission/checkpoint tests passed, 0 failed, 433 checks (synthetic costs, NOT target WCET)
RESULT: 1 platform scheduler profile=1 passed, 0 failed, 65 checks (synthetic timing)
RESULT: 1 platform scheduler profile=0 passed, 0 failed, 63 checks (synthetic timing)
RESULT: 1 platform scheduler-jitter profile=0 passed, 0 failed, 29 checks (synthetic timing)
RESULT: 14 runtime tests passed, 0 failed, 51489 checks
```

Các platform regression khác PASS; diagnostic mode case tăng thành16 checks vì
thêm assertions API bị vô hiệu, không RNG/M2 call. Profile-deadline cũ35 checks
vẫn PASS; first-fault work/profile immutable qua checkpoint mới cũng PASS.

Tám core cases gồm: checkpoint/control cadence, full-cost/exact boundary/overflow,
age4ms+UART1.48ms DEFER, HAL/DWT wrap, fault-before-stamp+dedup+immutable snapshot,
historical latch maintenance, invalid/regression/drift clock và strict5ms blocker.
Không có periodic tick hoặc RNG read do healthy checkpoint/admission.

Final regression commands đã chạy:

```sh
make -C tests/protocol test sanitize
make -C tests/control test sanitize
make -C tests/stm32_app test sanitize
make -C tests/usart2 test sanitize
make -C tests/grant_link test sanitize
make -C tests/rx_commit test sanitize
make -C tests/bridge test sanitize
make -C tests/uart_profile test sanitize
```

Tất cả exit0. M1 17/1344177; M2 24/19108; app5/150304; USART2 transport13/5784,
binding5/2534, routing profile0 1/2635/profile1 1/2646, fault17/9733 và toàn bộ
negative/isolation cases PASS; GL21/52807; atomic27/9484; Bridge19/380 +3/28720;
profiler8/48. ASan/UBSan không có report trong các case đã chạy; harness dùng
ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 và UBSAN_OPTIONS=halt_on_error=1.
Runtime targets thay đổi được rebuild với GCC15.2.0, normal O2, sanitizer O1;
những suite không đổi có thể dùng binary cache đã build trước, nhưng đều đã chạy.

RX slices/fairness mới chưa tồn tại, nên không có PASS cho chúng. Existing tests
STOP/atomic/TX-generation/malformed/overflow/backlog/recovery vẫn là regressions
của implementation hiện có, không phải bằng chứng về P3/P4/P5 chưa triển khai.

## 5. Actual STM32 builds

Dùng CubeIDE2.2.0/ARM GCC14.3.1 và project/config hiện có, sau mỗi phase:

```sh
/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration /tmp/m4_1_bounded.hblsr5qx/configuration \
  -data /tmp/m4_1_bounded.hblsr5qx/workspace \
  -import /home/kietnt/Projects/graduation-thesis-wheelchair/firmware/stm32_controller \
  -build 'STM32_GPIO_Register/.*'
```

P2 dùng cùng workspace, bỏ -import vì đã import. Incremental build vì source
thay đổi; không repeated clean. Mỗi phase có đủ Debug, Release, Profile_O0,
Profile_Os compile/link **0 errors, 0 warnings**.

| Phase | Config | text | data | bss |
| --- | --- | ---: | ---: | ---: |
| P1 | Debug | 55700 | 1048 | 8816 |
| P1 | Release | 29664 | 12 | 8672 |
| P1 | Profile_O0 | 55700 | 1048 | 8816 |
| P1 | Profile_Os | 32528 | 1048 | 8816 |
| P2 | Debug | 55884 | 1048 | 8968 |
| P2 | Release | 29780 | 12 | 8824 |
| P2 | Profile_O0 | 55884 | 1048 | 8968 |
| P2 | Profile_Os | 32648 | 1048 | 8968 |

Profile configs vẫn profile1/runtime0, O0/Os; Debug giữ profile1 như người dùng
đã đặt, Release giữ profile0. New facade APIs không có caller từ main/UART vì
P5 chưa làm: linker GC loại entrypoints chưa dùng trong cả4 ELF. Chúng được
compile ở object và thực thi trong host binding tests; không claim API đang
điều phối UART trên board. Scheduler diagnostic block vẫn có trong runtime RAM.
Static RAM tăng ở bảng trên không phải stack watermark hay WCET proof.

Logs/ELF/map theo phase và SHA256 được giữ tại ignored directory
`build/m4_1_bounded_p1_p2/`; xem
[build-evidence.json](build/m4_1_bounded_p1_p2/build-evidence.json),
[p1-host.log](build/m4_1_bounded_p1_p2/p1-host.log),
[p2-host.log](build/m4_1_bounded_p1_p2/p2-host.log).

## 6. Expressions và hardware procedure

**Không có hardware verification mới. Không nạp bản này như một completed fix.**
Current main vẫn chạy whole UART step như trước, nên deadline miss có thể còn.
Read-only Expressions sau khi init, nếu người dùng tự nạp để kiểm compatibility:

```c
g_stm32_runtime_status.scheduler.version
g_stm32_runtime_status.scheduler.enabled
g_stm32_runtime_status.scheduler.period_ms
g_stm32_runtime_status.scheduler.deadline_ms
g_stm32_runtime_status.scheduler.control_stamp_ms
g_stm32_runtime_status.scheduler.control_stamp_cycles
g_stm32_runtime_status.scheduler.checkpoints
g_stm32_runtime_status.scheduler.admission_calls
g_stm32_runtime_status.scheduler.last_admission
g_stm32_runtime_status.runtime.safety_runs
g_stm32_runtime_status.runtime.first_deadline
g_stm32_runtime_status.runtime.time_faults
g_stm32_runtime_status.first_deadline_work
g_uart_profile.first_deadline
g_stm32_app_status
```

scheduler.version1, enabled1 chỉ nghĩa foundation available ở runtime0, **không
phải bounded integration active hoặc permission**. Current main chưa gọi facade:
checkpoint/admission calls expected0. Last_admission zero/UNSCHEDULABLE không phải
một lần từ chối thực nếu admission_calls0. Không gọi function từ Expressions để
thử timing. Control_stamp là legacy poll-entry anchor, chưa phải actual Safety
start/finish. Schema2 prefix cũ được giữ, scheduler schema1 được append phía sau.

Quy trình hardware sau khi blocker được giải quyết và P3–P5 được phép hoàn thành:

1. Baseline: Profile_Os/runtime0, PA2↔PA3, ESP32 tách UART, không motor; full reset,
   không breakpoint/live peripheral DR read trong cửa sổ đo. Kiểm counters, seed,
   epoch, motor0/inhibit1/setpoints0 và control cadence5 ms.
2. One-way: tháo jumper khi đổi dây; GPIO17→PA3, GND chung, reverse PA2→GPIO16 tách;
   ESP32 ổn định trước reset STM32. Cùng ELF/profiler/cách reset/cửa sổ khoảng10 s,
   lặp nhiều boot. Đo actual Safety start/finish, phase/unit bounds và queue progress
   bằng instrumentation đã review, không dùng poll stamp để thay actual service.
3. Fault/recovery: chỉ dùng stimulus/hook đúng scope đã được phê duyệt, phân biệt
   synthetic error với peripheral ORE. Runtime0 vẫn từ chối M3.2 loopback/FI start
   keys; không tự bật chúng hoặc đổi mode để tuyên bố scheduler đã được thử.
   Kiểm quarantine/token, HAL error/recovery, TIMEBASE latch/epoch0 và safe outputs.
4. Chỉ diễn giải các budget counters khi dispatcher thật đã được nối và calls>0.
   Khi không miss deadline, first_deadline.valid0 không cung cấp frozen HELLO profile.
   Không clear faults/counters trong RAM; full reset cho mỗi lượt.

Hiện chưa có bound đã chứng minh cho IRQ/dispatch/unit hoặc idle policy tương
thích HAL/DWT. Không thêm WFI/busy-wait, đổi period/clock/IRQ hay timer ownership
để vòng qua gate. Cần quyết định thiết kế tiếp theo trước P3, không bắt đầu M4.2.
