# M4.1 — Minimal publication optimization và CANCEL diagnostics

SOURCE/HOST/TARGET BUILD VERIFIED. Chưa flash hoặc đo hardware bản mới.

Đầu vào người dùng: Profile_Os/16 MHz/cadence4/max5, Safety missed0/over_max0,
HELLO129, HAL0/overflow0; 16 work overruns đều phase11, quota6000 + IRQ2000,
first8019/max8053 cycles; TIMEBASE runtime bit32 và 30 recovery episodes đều
UT_FAULT_CANCEL. Đây là kết quả của bản trước patch, không phải ELF bên dưới.

## Files và phạm vi

Sửa trong lượt này:

- `Core/Src/stm32_uart2.c`: dirty tracking và conditional publication.
- `Core/Inc/grant_link.h`, `Core/Src/grant_link.c`: bốn origin counters và
  immutable first CANCEL snapshot; request vẫn đi tới API recovery như trước.
- `Core/Inc/stm32_app.h`, `Core/Src/stm32_app.c`: native diagnostic pointer,
  không thêm bản copy diagnostics vào APP_PUBLISH hoặc Safety publication.
- `../../tests/usart2/Makefile`: thêm publication test vào test/sanitize.
- `../../tests/grant_link/test_grant_link.c`: origin trước/sau TIMEBASE.
- `../../tests/runtime/test_stm32_runtime.c`: publisher quota boundary và latch.

Mới: `../../tests/usart2/test_uart_publication.c` và báo cáo này.

Giữ các thay đổi có sẵn, recovery-storm fix, slicing, profiler, cadence4/max5,
M1/M2, Grant/Epoch, atomic gate, STOP, output inhibit và recovery policy.
Không sửa prepare/commit sau TIMEBASE. Không đổi .ioc/.cproject, linker, HAL,
GPIO/baud/clock/IRQ, ESP32 hoặc PROJECT_STATUS.md. Headless scanner chỉ thay
env-hash; đã phục hồi byte-exact settings của đầu lượt, giữ pre-existing diff.

## Publication audit

| Fields | Cách cập nhật |
|---|---|
| ready/offline, RX generation/cursor/pending/partial/discard, tx_state | Mỗi publication được admission; có thể thay đổi bởi transport/ISR |
| counters, slice | Mỗi publication; giữ cả trường history và live, không giả định dirty signal |
| loopback_rx_bytes | Mỗi publication: `stats.rx_bytes - loopback.baseline.rx_bytes`; vẫn đổi trong runtime0 khi LB_IDLE |
| publications, published_at_ms | Mỗi publication như trước |
| initialized, native_counters, native_slice | Startup như trước |
| loopback_commands_rejected | Command handler cập nhật trực tiếp như trước |
| loopback_state/error/verified/mask/tx_start/tx_tc và toàn bộ fault status | Startup hoặc dirty ở mode0; mode1 luôn copy đầy đủ như trước |

Hai test contexts là static, main-only, không được export. Đã kiểm toàn bộ
entry points được binding gọi:

- init đánh dấu dirty sau `lb_init/ufi_init`;
- fault/loopback command đánh dấu trước start/cancel/stop/reset LB, cả khi lệnh
  bị từ chối; dirty không bị clear nếu ADMIN kết thúc lỗi hoặc PUBLISH bị defer;
- `packet_rx` đánh dấu khi một test RUNNING trước `ufi_packet/lb_packet`;
- `port_tx` đánh dấu khi UFI_RUNNING trước `ufi_tx_view`, bao gồm synthetic
  START failure counter;
- diagnostic fallback đánh dấu trước TX event dispatch, safe-check stop và
  `ufi_step/lb_step`, bao gồm PASS/FAIL/timeout/recovery transitions.

ISR chỉ sửa flags và `g_usart2_test_diag` trực tiếp, không sửa hai test contexts.
`publish` clear dirty sau khi copy cả nhóm. Runtime0 từ chối START như trước;
mode1 vẫn full publication mọi lượt. Giữ nguyên định nghĩa/layout của tất cả
published structs cũ (`stm32_uart2_status_t`, `ufi_status_t`, `gl_status_t`,
`stm32_app_status_t`); chỉ thêm diagnostic storage vào internal grant_link_t.

ARM ELF xác nhận UART status240 B và fault status128 B. Runtime0 không dirty
bỏ 6 scalar stores24 B + fault status128 B =152 B mỗi publication; vẫn có cost
kiểm flag/mode. Không suy ra số cycles tiết kiệm từ byte count.

WB_UART_PUBLISH vẫn quota6000, IRQ2000; không sửa wb_begin/wb_end, DWT sampling,
profiler spans, admission margins hoặc thứ tự publication/work_end. Elapsed
vẫn gồm IRQ interference, không phải exclusive CPU cost. Engineering quotas
vẫn chưa phải verified WCET. Overrun vẫn được ghi và latch TIMEBASE/epoch0.

## CANCEL mapping và ownership

`request_cancel()` thay đúng bốn callsites, luôn gọi
`ut_request_recovery(...,UT_FAULT_CANCEL)` sau diagnostics, không coalesce hoặc
chặn request. Không thêm PRIMASK region. First START snapshot đọc cut qua API
lock sẵn có; các origin khác lưu observed cut từ caller. Đây là observation,
không phải cut dùng cấp authority/atomic commit.

| Index | Enum | Callsite |
|---:|---|---|
| 0 | GL_CANCEL_START_REJECTED | drain_events: sf_tx_start trả khác GE_OK |
| 1 | GL_CANCEL_GENERATION_MISMATCH | health: generation thay đổi mà recovery certificate chưa thay đổi |
| 2 | GL_CANCEL_TICKET_NOT_LIVE | health: mapped ticket mất hiệu lực và chưa cancellation_requested |
| 3 | GL_CANCEL_RX_BACKLOG | backlog: physical obstruction đủ SF_BACKLOG_MS |

`g_stm32_grant_cancel_status` trỏ tới diagnostics native của Grant Link. Pointer
được publish bằng volatile store ở app init để giữ symbol với --gc-sections.
Version1 sau gl_init; mode1 không attach GL nên version0 là bình thường.

- count[i]: số REQUEST tại callsite i; không phải số lỗi mới hoặc recovery xong.
- before_timebase[i]/after_timebase[i]: phân loại bằng active SF_FAULT_TIMEBASE
  tại thời điểm request, không suy từ UART history hoặc diagnostic snapshot cũ.
- first: valid ghi cuối; timestamp ms, origin, fault mask/TIMEBASE, mapped/started/
  cancellation_requested, link generation/recoveries, ticket đầy đủ, safety
  epoch, cut và backlog origin time. START có event_at_ms/start_result riêng.
- Main-only writer; publish_seq lẻ trong lúc cập nhật, đọc equal-even hoặc Halt.
  Không bulk-copy nhóm này mỗi poll; chỉ ghi khi có CANCEL. Không reset counters
  hoặc first snapshot khi UART recover/epoch đổi. Counters uint32_t modulo.

Host test chứng minh START rejected có thể tiếp tục gặp dead mapped ticket,
tạo requests ở origins0 và2 trong cùng một recovery episode. Đây là policy có
sẵn và không được sửa. Origin diagnostics không giải thích hồi tố 30 episodes
hardware cũ; cần phép đo mới. `recovery_causes[7]` vẫn đếm NEW CANCEL episodes.

## Actual verification

Đã chạy tại repo root, từng lệnh exit0, normal và ASan/UBSan đều PASS:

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
```

| Suite | Actual output mỗi normal/sanitizer |
|---|---|
| M1 | 17 PASS /1344177 checks |
| M2 | 25 PASS /22132 |
| M3.1 | 5 PASS /150304 |
| UART transport | 16 PASS /16052 |
| HAL binding | 5 PASS /2762; runtime routing profile0 2870/profile1 2881 |
| UART fault runner | 17 PASS /9915; negative/isolation scenarios PASS |
| Publication mới | mode0 3025 checks; mode1 556 checks, 0 failed |
| Runtime | 16 PASS /51660; admission8/273; publisher binding38 checks mỗi profile0/1 |
| Grant Link | 24 PASS /72554 |
| Atomic RX | 27 PASS /9746 |
| Bridge | 19 PASS /380 và 3 STM32 simulations /32366 |
| Slicing | 7 PASS /3372 |
| Profiler | 8 cases /48 |

Host GCC15.2.0; normal O2, sanitizer effective O1, ASAN detect_leaks0/halt1 và
UBSAN halt1. Không sanitizer report. Unchanged suites có thể dùng cached binary
nhưng được thực thi. Publication white-box test compile actual binding cùng
existing fake HAL fixture, không thêm API target. So từng field theo legacy
mapping khi RX/TX/parser/recovery/test data đổi, cả rejected command, dirty
retention khi defer và mode1 unconditional copy. Existing FI suite cũng chạy.

Runtime binding sử dụng chính bảng quotas: elapsed8000 PASS; elapsed8001 latch
RT_TIME_WORK_BUDGET32, epoch0, motor disabled/inhibited, không missed deadline
giả. CANCEL test gây cả bốn callsites trước/sau TIMEBASE, retained first evidence,
producer cursor wrap không recovery certificate và new backlog sau latch.

Target CubeIDE2.2.0/ARM GCC14.3.1, incremental build project hiện có:

```sh
/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration /tmp/m4_1_slicing_6afs69a8/configuration \
  -data /tmp/m4_1_slicing_6afs69a8/workspace \
  -build 'STM32_GPIO_Register/.*'
```

Đây là workspace đã import project, không phải yêu cầu tạo project mới. Bốn
config compile/link 0 errors/0 warnings. Đối chiếu generated commands và ELF:

| Config | C optimization/profile/runtime mode | text | data | bss |
|---|---|---:|---:|---:|
| Debug | O0/1/0 | 65356 | 1048 | 10280 |
| Release | Os/0/0 | 34380 | 16 | 10136 |
| Profile_O0 | O0/1/0 explicit | 65356 | 1048 | 10280 |
| Profile_Os | Os/1/0 explicit | 37248 | 1048 | 10280 |

Default runtime0/profile0 đến từ existing headers khi không có define. Profile
macros nhất quán trong generated translation-unit rules, không đổi .cproject.
New pointer symbol tồn tại trong cả4 ELF; profile builds có g_uart_profile trong
.data như trước. Bss tăng184 B so với artifact slicing trước task; đây là static
memory, không phải stack watermark. Profile_Os .su: publish112 B,
request_cancel216 B, gl_poll168 B; không phải tổng call chain hoặc ARM WCET.

ELF để người dùng tự nạp:
`Profile_Os/STM32_GPIO_Register_Profile_Os.elf`

SHA256: `12a4948749a77253e71cf9e5ad3e7dccc7c72c480cda094a2612c41a93816705`.
Build tag vẫn `M4.1_UART_SLICING_EXPERIMENT_V1`; dùng SHA và symbol mới để phân
biệt artifact, tag cũ không tự chứng minh đã nạp patch này.

Logs, compiler commands, ELF/maps/.su, hashes và exit codes được lưu trong
ignored `build/m4_1_publication_cancel/`. Chưa flash, commit/push hoặc sửa status.

## Hardware verification tiếp theo

1. Người dùng chọn Profile_Os trong CubeIDE, Build Project, chọn đúng ELF trên
   trong Debug Configurations → C/C++ Application, chủ động Program/Debug bằng
   ST-LINK. Ghi SHA của ELF thực dùng nếu rebuild. Không gắn motor/driver.
2. Baseline: ESP32 tách UART, PA2↔PA3, full reset STM32. Kiểm mode0, profile1,
   cadence4/max5, work.phase[11].budget_cycles6000 và irq_cycles2000, diagnostic
   pointer khác0/version1. Run liên tục10 s; không breakpoint hoặc Halt/Resume
   trong cửa sổ. Halt cuối và chụp diagnostics. Lặp clean resets.
3. Mục tiêu baseline: missed0/over_max0/work faults0/HAL0/recoveries0 và output
   inhibited1/motor0/setpoints0. Runtime0 không tự chạy bộ6-frame diagnostic.
4. Tắt nguồn khi đổi dây: tháo jumper PA2↔PA3; GPIO17 TX→PA3 RX, GND chung;
   PA2→GPIO16 vẫn tách. ESP32 ổn định trước reset STM32. Cùng ELF, cửa sổ10 s,
   không debug pause; Halt cuối. Lặp nhiều reset, rồi tăng thời lượng nếu ổn.
5. Ghi HELLO/RX progress, toàn bộ work phases, phase11 max/overruns, time_faults,
   Safety service intervals và CANCEL arrays/first. So publisher cùng mode/profiler
   và traffic; không dùng max của hai work units khác nhau để trừ cycles.
6. Nếu overrun còn xảy ra, giữ first fault/latch nguyên trạng. Nếu CANCEL tăng,
   origin xác định callsite, before/after xác định tương quan TIMEBASE và first
   lưu ticket/cut đầu tiên. So request count với recovery episode count, không
   buộc bằng nhau. Thu evidence trước reset; không sửa quota hoặc clear RAM latch.

Expressions (chỉ đọc; Halt hoặc equal-even publication sequence):

```c
g_stm32_runtime_status.scheduler.service
g_stm32_runtime_status.runtime.missed_deadlines
g_stm32_runtime_status.runtime.time_faults
g_stm32_work_status.irq_cycles
g_stm32_work_status.phase[11]
g_stm32_work_status.first_fault
g_stm32_grant_cancel_status->version
g_stm32_grant_cancel_status->publish_seq
g_stm32_grant_cancel_status->count
g_stm32_grant_cancel_status->before_timebase
g_stm32_grant_cancel_status->after_timebase
g_stm32_grant_cancel_status->first
*g_usart2_status.native_counters
g_usart2_status.native_slice->recovery_causes[7]
g_usart2_status.publications
g_usart2_status.published_at_ms
g_stm32_grant_status.rx_hello
g_stm32_app_status
```

Đọc whole first snapshot khi Halt để nhất quán fields64-bit. Native views vẫn
hiện tại khi optional publication bị skip; ready không phải peer authorization.

## Chưa được giải quyết

Chưa có hardware result của ELF này hoặc bằng chứng publisher luôn <=8000 cycles.
Chưa xác định nguồn30 CANCEL episodes của run trước. Không sửa lặp prepare/commit
sau TIMEBASE trong task này. First CANCEL capture có thêm bounded diagnostic work
nhưng chưa đo ARM cost; cần xem tất cả phases. Không có verified WCET, IRQ/dispatch
bound, runtime stack watermark hoặc hard real-time guarantee. Chưa xác minh
positive atomic commit/STOP với peer hai chiều, ESP-NOW hoặc motor hardware.
