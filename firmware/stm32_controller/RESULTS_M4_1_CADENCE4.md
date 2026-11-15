# M4.1 — Experimental nominal Safety cadence 4 ms

**SOURCE / HOST / TARGET BUILD VERIFIED. Chưa flash hoặc đo board bản này.**

Đây là engineering experiment: cadence danh định 4 ms, maximum cấu hình 5 ms.
Không triển khai P3–P5 UART slicing/admission integration và không chứng nhận
hard real-time. Luồng main/UART, recovery-storm fix, profiler và Profile_O0/Os
được giữ. PROJECT_STATUS.md không thay đổi. Báo cáo P1–P2 trước đó là bằng chứng
lịch sử của config 5/5; default hiện tại là 4/5 theo task này.

## 1. Thay đổi trong lượt này

| File | Thay đổi |
|---|---|
| Core/Inc/runtime_foundation.h | Thêm `rt_service_status_t` và storage main-only; cập nhật comment cadence |
| Core/Src/runtime_foundation.c | Default 4/5; due predicate chung; `service_check()`; ưu tiên Safety trước RNG, kiểm lại sau housekeeping; đo dispatch interval/duration |
| Core/Inc/stm32_runtime.h | Append service diagnostics vào scheduler schema2; làm rõ control stamp |
| Core/Src/stm32_runtime.c | Publish diagnostics; scheduler.version=2; build tag riêng cho experiment |
| ../../tests/runtime/test_runtime.c | Default4 expectations, RNG priority/slow port, deferred RNG timeout, HAL/DWT timing/wrap tests |
| ../../tests/runtime/test_admission.c | Boundary vectors phù hợp window4; giữ fail-closed/overflow/history tests |
| ../../tests/runtime/test_stm32_runtime.c | Config/tag/schema mới, fixed timing fixtures và actual binding diagnostics |
| ../../tests/control/test_control.c | So sánh cadence4/5 với 79/80 TTL, issued_at freshness và 199/200 timeout, gồm tick wrap |
| RESULTS_M4_1_CADENCE4.md | Báo cáo này |

Không sửa production M1/M2, Grant Link, atomic gate, UART adapter/transport,
main/LED, HAL, .ioc, clock/pins/IRQ, linker/startup hoặc ESP32. CubeIDE headless
chỉ đổi scanner env-hash; kiểm diff rồi phục hồi đúng bytes cấu hình đầu task.
Không dùng git checkout/revert để xóa các thay đổi có sẵn của người dùng.

## 2. Scheduling và safety semantics

Đường gọi vẫn thuộc main:

```text
main -> stm32_runtime_step -> rt_poll -> service_check
     -> stm32_app_runtime_tick -> gl_safety_tick -> sf_tick
```

`safety_due()` dùng HAL age >= period, chung cho inspector và dispatcher.
Default `{16000000,4,5,10,2,10}`. DWT tiếp tục dùng cho clock cross-check,
admission query và quan sát; không đổi clock hoặc thêm timer ISR.

`rt_poll()` xử lý due Safety/fault trước RNG. Khi cần service, lấy mẫu clock gần
dispatch và kiểm lại deadline trước cập nhật anchor. First-deadline snapshot
giữ lần quan sát đầu tiên, kể cả khi clock tiến thêm trong đường dispatch.
Không tạo timestamp release giả hoặc chạy vòng lặp catch-up.

RNG chỉ được đọc sau kiểm tra mới cho thấy Safety chưa due. Sau RNG/startup
housekeeping, kiểm lại clock/deadline và phục vụ Safety nếu vừa đến hạn trước
khi trả về UART. Nếu read bị defer vì service luôn due, RNG timeout vẫn được
kiểm; không để attempt hết hạn ở PENDING vô hạn. Không thêm vòng chờ hoặc delay.
Một lần RNG init HAL khi khởi động vẫn được giữ; không tuyên bố startup WCET.

Ngưỡng fault hiện có **không đổi**: HAL Safety age >5 ms tạo RT_TIME_DEADLINE,
latch TIMEBASE, invalidate epoch, giữ output inhibited. Invalid/regression,
stall/drift, RNG health, STOP/guard/transport và atomic-commit policies được giữ.
Cadence4 không xóa một fault lịch sử hoặc tạo quyền motion.

M2 timeout vẫn là phép trừ timestamp thực, không phải số lần tick:

- GRANT TTL 80 ms từ issued_at, spacing 20 ms, TX drain 10 ms.
- Armed/neutral timeout 200 ms; backlog 10 ms.
- Freshness chỉ cập nhật từ issued_at của GRANT đủ điều kiện.
- ARM/ACK/neutral và fault recovery vẫn cần đúng event/guard; thêm tick không
  tự arm hoặc tự phục hồi chuyển động.

Mốc timeout logic giữ nguyên; cadence mới có thể giảm độ trễ phát hiện đến lượt
service tiếp theo. Không hứa trace thời điểm chuyển state giống hệt cadence5.

## 3. Diagnostics và giới hạn diễn giải

Build tag: `M4.1_CADENCE4_EXPERIMENT_V1`.

`g_stm32_runtime_status.scheduler` có schema2:

- period_ms=4, deadline_ms=5: cấu hình danh định/maximum.
- service.starts: periodic runtime services, bằng runtime.safety_runs sau publish.
- service.entry_ms/entry_cycles: mẫu gần dispatch thật, sau quyết định due và
  trước lời gọi application; control_stamp dùng cùng mẫu này.
- service.last_interval_ms/max_interval_ms: khoảng dispatch đo bằng HAL tick.
- service.last_interval_cycles/max_interval_cycles: khoảng dispatch DWT modulo.
- service.last_duration_cycles/max_duration_cycles: từ mẫu dispatch đến clock
  sample sau application service; gồm preemption và overhead lấy mẫu.
- service.over_max_cycles: số khoảng DWT >80000 cycles (5 ms tại16 MHz).
- service.invalid_samples: end samples invalid hoặc HAL regressed.

First start chưa có interval trước đó. Đây là khoảng periodic service dispatch,
không phải mọi lời gọi sf_tick bên trong M2/Grant Link, thời điểm PWM/output,
hoặc phép đo instruction-exact tại đầu sf_tick. Vẫn có một đoạn lệnh ngắn giữa
sample và application call; chưa bound latency đó. DWT không phải wall clock
độc lập và debugger halt làm hỏng diễn giải run liên tục.
runtime.tick_ms vẫn là poll-entry sample; service.entry_ms hoặc first_deadline
ghi sau housekeeping có thể muộn hơn trong cùng poll. Đây là các mốc khác nhau,
không được dùng thay thế nhau hoặc đọc khi publish_seq đang odd.

Giữ rõ **hai phép quan sát**: HAL delta5 có thể ứng với DWT delta80001. Test ghi
over_max_cycles nhưng không tự thêm fault DWT mới: guard HAL hiện có chưa latch
trong ca đó. Vì vậy time_faults=0 không chứng minh actual interval <=5 ms.
Một run có over_max_cycles>0 không được báo là đạt mục tiêu physical5ms.

P1–P2 checkpoint/admission APIs được giữ, chưa nối worker. Admission window
theo period hiện là64000 cycles; không thêm WCET constants. Các cost vectors
trong tests là synthetic. checkpoint/admission calls trên board vẫn dự kiến0;
scheduler.enabled chỉ là API khả dụng, không phải UART slicing đang hoạt động.

## 4. Host verification thực chạy

Từ repository root:

```sh
make -C tests/runtime test sanitize
make -C tests/control test sanitize
make -C tests/protocol test sanitize
make -C tests/stm32_app test sanitize
make -C tests/usart2 test sanitize
make -C tests/grant_link test sanitize
make -C tests/rx_commit test sanitize
make -C tests/bridge test sanitize
make -C tests/uart_profile test sanitize
```

Normal và ASan/UBSan đều PASS. GCC15.2.0; runtime/control thay đổi được rebuild
normal O2, sanitizer O1. Các suite không đổi có thể dùng binary cache nhưng đã
thực thi. Không sanitizer report; detect_leaks=0:halt_on_error=1 và
UBSAN_OPTIONS=halt_on_error=1 theo harness.

| Suite | Actual result mỗi normal/sanitizer |
|---|---|
| Runtime | 16 PASS, 51580 checks |
| Admission/checkpoint | 8 PASS, 273 checks, synthetic costs |
| STM32 binding | Tất cả scenarios PASS; scheduler profile0 63 checks, profile1 65 checks; jitter30; first-deadline profile31 |
| M2 | 25 PASS, 22132 checks |
| M1 | 17 PASS, 1344177 checks |
| M3.1 app | 5 PASS, 150304 checks |
| USART2 | Transport13/5784, binding5/2534, fault17/9733; routing, negative và isolation cases PASS |
| Grant Link | 21 PASS, 52807 checks |
| Atomic RX | 27 PASS, 9484 checks |
| Bridge | 19 PASS/380 checks; 3 STM32 simulation cases/28720 checks |
| Profiler | 8 cases PASS, 48 checks |

63/65 là hai cấu hình khác nhau, cả hai 0 failed. Fixture cũ đã được cập nhật
theo expected độc lập:10000/4=2500 periodic services, literal deadline5/6/7,
TTL79/80 và timeout199/200. Không lấy output implementation làm expected.

Test RNG chậm xác nhận Safety đã chạy khi vào read callback; crossing release
được service trước khi return, crossing maximum vẫn snapshot/latch/epoch0.
RNG bị defer liên tục vẫn timeout. Test HAL/DWT quantization và wrap phân biệt
cadence, actual sampled interval, first fault và output inhibit.

Logs đầy đủ tại ignored `build/m4_1_cadence4/`.

## 5. STM32 target verification

Dùng project hiện có, CubeIDE2.2.0, HAL1.8.5, ARM GCC14.3.1:

```sh
/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration /tmp/m4_1_cadence4_xsepuvmd/configuration \
  -data /tmp/m4_1_cadence4_xsepuvmd/workspace \
  -import /home/kietnt/Projects/graduation-thesis-wheelchair/firmware/stm32_controller \
  -build 'STM32_GPIO_Register/.*'
```

Final incremental build dùng cùng command, bỏ -import. Không clean không cần
thiết; build lại sau correction cho RNG timeout khi reads bị defer.
Debug/Release/Profile_O0/Profile_Os đều compile/link **0 errors, 0 warnings**.
Kiểm actual compile flags: Debug/Profile_O0 O0; Release/Profile_Os Os.
Profile_Os vẫn explicit STM32_UART_PROFILE=1, STM32_UART_DIAGNOSTIC_MODE=0.
Không thay settings; xác nhận tag mới trong mỗi ELF. File sizes/SHA256 và
compiler commands tại `build/m4_1_cadence4/target-evidence.json` và logs.

| Final build | text | data | bss |
|---|---:|---:|---:|
| Debug | 57224 | 1048 | 9056 |
| Release | 30508 | 12 | 8912 |
| Profile_O0 | 57224 | 1048 | 9056 |
| Profile_Os | 33376 | 1048 | 9056 |

Profile_Os ELF SHA256:
`c6c702f7caaacb0a5cef3984f54b343a4dc2d195385fe6d8d4ef8b1b7a143c23`.
ELF/map bản đã kiểm được lưu thêm trong
`build/m4_1_cadence4/target/Profile_Os/`. Static .su reports cũng được giữ:
Profile_Os rt_poll144 B, service_check56 B, stm32_runtime_step16 B từng function;
đây không phải tổng call-chain stack hoặc runtime watermark.

Đây không phải hardware PASS, WCET, runtime stack watermark hoặc chứng minh
actual5ms. UART vẫn xử lý toàn bộ budget cũ nên có thể tiếp tục gây deadline miss.

## 6. Quy trình thử STM32 (người dùng tự thực hiện)

### Chuẩn bị đúng ELF

1. Không motor/driver; chọn Build Configuration **Profile_Os**, Build Project.
2. Trong Run -> Debug Configurations -> STM32 C/C++ Application, chọn đúng:
   `Profile_Os/STM32_GPIO_Register_Profile_Os.elf` của project này. Tránh ELF
   Debug hoặc ELF experiment trước. Dùng ST-LINK launch để nạp khi chủ động thử.
3. Kiểm build tag mới, scheduler.version2, period4/deadline5, runtime mode0,
   g_uart_profile.version1. Ghi ELF SHA256 nếu rebuild; SHA có thể đổi theo build.
4. Mỗi lượt full target reset, chạy liên tục khoảng10 s. Không breakpoint,
   printf, live peripheral DR reads hoặc Halt/Resume giữa cửa sổ đo. Halt cuối
   lượt để đọc snapshot; publish_seq phải even và ổn định. Nếu halt ở odd,
   bỏ mẫu đó và chạy lại clean reset. Không dùng Resume của run cũ làm baseline.

### A — Baseline

ESP32 tách UART; PA2↔PA3 như baseline đã xác nhận. Runtime0 không tự chạy bộ6-frame
loopback test; không ghi các test-start keys của diagnostic mode1.

Kỳ vọng: RNG init/epoch_result RT_OK, words_read3; runtime Safety starts tăng,
service.starts khớp safety_runs; nominal4/max5; missed_deadlines0/time_faults0.
Mục tiêu đo DWT max_interval_cycles<=80000, over_max_cycles0; invalid_samples0.
HAL errors/recoveries0; không có peer HELLO. Motor0/inhibit1/setpoints0. Epoch
có thể nonzero khi seed hợp lệ; đây không phải permission và GUARD/TRANSPORT giữ.

### B — HELLO one-way

Tắt nguồn khi đổi dây; tháo PA2↔PA3 jumper. ESP32 GPIO17 TX→STM32 PA3 RX, GND
chung; PA2→GPIO16 vẫn tách. ESP32 ổn định trước khi reset STM32; ghi thứ tự nguồn.
Dùng cùng ELF, profiler và cửa sổ đo; lặp nhiều clean resets.

Kỳ vọng rx_bytes/rx_hello tăng; PROBE START/TC có thể tăng khi epoch hợp lệ.
Reverse disconnected nên không kỳ vọng ESP32 nhận PROBE hoặc REPORT quay về.
Motor luôn0/inhibit1. Đánh giá cả HAL deadline và DWT interval, không chỉ xem
missed_deadlines. Nếu fault: giữ first_deadline/profile/work, ghi FE/recovery
seen flags và counters. TIMEBASE phải giữ latch/epoch0 dù UART tiếp tục chạy.
Không xóa RAM counters để biến run lỗi thành PASS.

### Expressions

```c
g_stm32_runtime_build_tag
g_stm32_runtime_status.publish_seq
g_stm32_runtime_status.mode
g_stm32_runtime_status.scheduler.period_ms
g_stm32_runtime_status.scheduler.deadline_ms
g_stm32_runtime_status.scheduler.service
g_stm32_runtime_status.runtime.safety_runs
g_stm32_runtime_status.runtime.max_safety_ms
g_stm32_runtime_status.runtime.missed_deadlines
g_stm32_runtime_status.runtime.time_faults
g_stm32_runtime_status.runtime.first_deadline
g_stm32_runtime_status.first_deadline_work
g_stm32_runtime_status.runtime.epoch_result
g_stm32_runtime_status.runtime.active_epoch
g_uart_profile.first_deadline
g_uart_profile.first_hello
g_uart_profile.first_fe
g_uart_profile.first_recovery
g_usart2_status.counters
g_stm32_grant_status
g_stm32_app_status
```

DWT cycles /16000 cho ms theo cấu hình16 MHz; không đọc DR và không gọi functions
từ Expressions. Không thay fault policy hoặc tăng clock nếu experiment còn miss.
