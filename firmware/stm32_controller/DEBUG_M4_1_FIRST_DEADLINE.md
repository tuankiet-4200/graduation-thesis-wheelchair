# M4.1 DEBUG 4 — First-deadline profiler

Instrumentation phục vụ điều tra, **chưa đo trên STM32**. Không sửa chính sách
5 ms, TIMEBASE/TRANSPORT/GUARD, Grant/Epoch, atomic gate hoặc output inhibit.
Giữ patch recovery-storm đã được review. Chưa có căn cứ chọn một functional fix.
Kết quả build/host thực nằm trong [RESULTS_M4_1_PROFILE.md](RESULTS_M4_1_PROFILE.md).

## Bật/tắt

`Core/Inc/uart_profile.h` mặc định `STM32_UART_PROFILE=0`. Khi tắt, `UP_CALL`
không đánh giá arguments, source profiler không phát sinh code/data. Không có
thay đổi persistent vào `.cproject`, `.ioc`, HAL, pin, clock hay IRQ priority.

Trong CubeIDE, chọn đúng configuration Debug hoặc Release → Project Properties
→ C/C++ Build → Settings → MCU GCC Compiler → Preprocessor, thêm
`STM32_UART_PROFILE=1`; giữ `STM32_UART_DIAGNOSTIC_MODE=0`. Clean rồi Build.
Kiểm tra flag trên **tất cả** custom C compilation, và ELF có `g_uart_profile`.
Không chỉ dựa vào build tag cũ `M3.3C_ATOMIC_INHIBIT_V1`: tag này không đổi.
Sau thí nghiệm, bỏ define profiler, Clean/Build lại. Không trộn object khác mode.
Build cuối của lượt Codex này là runtime0/profile0; muốn đo phải tự build profile1.

## Ranh giới đo và ownership

| Dữ liệu | Bắt đầu → kết thúc |
| --- | --- |
| `bank[].step_cycles` | `up_uart_begin()` ngay sau initialized guard của `stm32_uart2_step` → sample đầu `up_uart_end()` sau `publish()`, trên cả runtime/diagnostic return |
| `span_cycles[0]` UT | Vào `ut_poll` sau null guard → sau `start_pending`, hoặc sau recovery trước early return |
| `span_cycles[1]` GL | Vào `gl_poll` sau guard → sau toàn bộ RX/health/prepare/commit/offer và cập nhật GL status |
| `gl_outside_ut_cycles` | GL − UT, bao gồm prepare/commit, event draining, health, scheduling và GL status |
| `span_cycles[2]` publish | `stm32_uart2.c:publish` gồm cut, snapshot và ghi `g_usart2_status`/fault status |
| `span_cycles[3]`, `[4]` | Toàn lời gọi `rc_prepare`, `rc_commit`; hook nằm **ngoài** lock atomic, không thêm đo vào linearization point |
| `span_cycles[5]` | Toàn `port_quiesce`, gồm PRIMASK check, abort, reset/init, mọi return qua `quiesce_result` |
| `span_cycles[6]`, `[7]` | Chỉ lời gọi `HAL_UART_Abort_IT`, `HAL_UART_Init` nằm trong quiesce |
| `irq.count/cycles/max_cycles` | Mỗi `stm32_uart2_irq_begin` trước HAL IRQ handler → sample đầu `irq_end` sau HAL/callbacks; cũng quan sát IRQ trước adapter init |
| `outer_*` | Giữ đúng sample cũ: main lấy `uart_start_ms`, DWT trước step; `stm32_runtime_note_uart` lấy stop trước khi publish work; ghi lại cùng giá trị sau publish |

Call path runtime0:

```text
main → stm32_runtime_step → rt_poll (có thể freeze first deadline)
     → stm32_uart2_step
         → stm32_app_runtime_uart_step
             → gl_poll
                 → ut_poll → parse/classify hoặc recover
                 → rc_prepare / rc_commit nếu cần
                 → GL status
             → copy g_stm32_grant_status + app publish_status
         → UART publish
     → stm32_runtime_note_uart → LED PA5
```

`uart_other_cycles = step − GL − UART publish`: gồm command guards, app/GL
status copy **ngoài** gl_poll, khoảng giữa các hook, một phần overhead profiler
và ISR xảy ra ở những khoảng đó. Ở diagnostic mode1, UT không nằm trong GL nên
UT thuộc phần other; mục tiêu điều tra ở đây là runtime0.
`ut_path=1` normal parse/start; `2` recovery; `0` chưa gọi UT.
Các span lồng nhau, **không cộng tất cả span thành total**.

Main là writer duy nhất của hai bank, lifecycle, recovery và frozen deadline.
USART2 ISR là writer duy nhất của IRQ counters và first FE; ISR không sửa bank.
IRQ counters dùng sequence odd/even và DMB, main đọc tối đa hai lần rồi đánh dấu
invalid, không chờ/spin/mask. Main dùng `publish_seq` odd/even khi publish bank.
Frozen deadline chỉ được main copy một lần ở đúng nhánh đóng băng
`first_deadline_work`, trước khi ghi work của poll mới. ISR không thể đổi nó.
Chỉ đọc live bank khi seq chẵn và không đổi qua hai lần đọc, hoặc halt một lần
sau cửa sổ đo. Khi halt trúng seq lẻ, resume rồi lấy lại; không diễn giải bản dở.
Không dùng `volatile` làm cơ chế đồng bộ duy nhất.

## First events và cách đọc

Thêm `g_uart_profile` vào Expressions; mở các struct dưới đây. `.seen=1` được
publish cuối bằng DMB; cặp enter/exit có validity riêng. Không sửa các biến này
bằng debugger để chạy lại: full MCU reset mới reset cả private profiler state.

| Expressions | Ý nghĩa |
| --- | --- |
| `g_uart_profile.version`, `.core_hz`, `.publish_seq` | Version1; clock runtime quan sát được, seq live bank |
| `g_uart_profile.hw_init` | Cube `MX_USART2_UART_Init` USER0 → USER2, bao gồm HAL init |
| `g_uart_profile.runtime_ready` | Sau `rt_start`, DWT được runtime bật theo code cũ |
| `g_uart_profile.adapter_init` | Validated `stm32_uart2_init` → sau publish/init RX |
| `g_uart_profile.first_rx_arm` | HAL Receive_IT attempt đầu: enter/exit, `status` HAL |
| `g_uart_profile.first_rx_ready` | Lần đầu Receive_IT trả HAL_OK, **không phải** peer/session authorization |
| `g_uart_profile.first_hello` | HELLO đầu được M1/M2 chấp nhận SF_OK trong receive_frame; boot ID, stage, service_sequence |
| `g_uart_profile.first_fe` | IRQ đầu thấy **SR FE bit 0x2**, trước HAL; `.at`, `sr/cr1/cr3/brr`, recoveries, stage, service_sequence |
| `g_uart_profile.first_recovery` | Lần `ut_poll` đầu đi vào recovery: event.enter/exit, fault history, recoveries before/after |
| `g_uart_profile.first_recovery.rearm` | HAL RX arm attempt đầu trong recovery đầu; enter/exit và HAL status |
| `g_uart_profile.first_recovery.quiesce_first` | Mốc quiesce đầu |
| `g_uart_profile.first_recovery.quiesce_last_exit` | Mốc cuối, tổng calls/cycles, abort_cycles/init_cycles và last_quiesce_result |
| `g_uart_profile.first_deadline` | `valid`, `previous_uart_valid`, deadline_entry, frozen_at, uart |
| `g_uart_profile.first_deadline.uart` | **UART profile hoàn tất ngay trước first deadline**, không thay bằng vòng mới |
| `g_stm32_runtime_status.runtime.first_deadline` | Snapshot interval/poll delta/DWT/reason/last Safety tick cũ |
| `g_stm32_runtime_status.first_deadline_work` | Work cũ đi cùng cùng snapshot |
| `g_uart_profile.irq` | Cumulative IRQ count/cycles, max single ISR, invalid cycle samples |
| `g_uart_profile.bank[g_uart_profile.last_index]` | Live last completed UART; tiếp tục thay đổi sau fault |

Expressions tính duration (chỉ dùng khi enter/exit đều seen và cycles_valid):

```c
(unsigned)(g_uart_profile.first_recovery.event.exit.cycles - g_uart_profile.first_recovery.event.enter.cycles)
(unsigned)(g_uart_profile.first_recovery.event.exit.ms - g_uart_profile.first_recovery.event.enter.ms)
(unsigned)(g_uart_profile.first_recovery.rearm.exit.cycles - g_uart_profile.first_recovery.rearm.enter.cycles)
g_uart_profile.first_deadline.uart.span_cycles[0]
g_uart_profile.first_deadline.uart.gl_outside_ut_cycles
g_uart_profile.first_deadline.uart.span_cycles[2]
g_uart_profile.first_deadline.uart.usart_irq_cycles
g_uart_profile.first_deadline.uart.usart_irq_count
```

Giá trị stage: IDLE0, HW_INIT1, ADAPTER_INIT2, RUNTIME3, STEP4, RECOVERY5;
16+span: UT16, GL17, PUBLISH18, PREPARE19, COMMIT20, QUIESCE21,
HAL_ABORT22, HAL_INIT23. FE ghi stage main đã publish gần nhất, không ghi stage giả là ISR; có độ lệch
nhỏ ở ranh giới hook/setup profiler, không phải trace từng instruction.

`first_recovery.event.status`: 0 chưa terminal, 1 recovery counter đã tăng,
2 offline. BUSY qua nhiều poll giữ cùng enter, cộng quiesce calls/cycles;
rearm là attempt đầu, không tự coi thành công nếu HAL status khác 0.
`last_quiesce_result`: UT_PORT_OK0/BUSY1/ERROR2.
`faults` là `faults_latched` history tại entry, có thể chứa lỗi trước đó; không
được suy mọi bit là nguyên nhân mới. `recoveries_before/after` là counter thực.
FE snapshot không đọc DR, không clear cờ; HAL vẫn là byte consumer duy nhất.
HAL `last_hal_error=4` là HAL_FE, khác bit phần cứng SR_FE=2.

So thứ tự bằng `.at.ms` / `.event.enter.ms` và DWT nếu cả hai
`cycles_valid=1`, cùng boot/counter. `HAL_GetTick` tính từ HAL_Init, **không phải**
mốc ESP32 bật nguồn hoặc nhất thiết mốc runtime bắt đầu. Mốc `runtime_ready`
là sau rt_start. Trước DWT enable, cycles có thể không chạy: chỉ dùng HAL ms và
stage, không trừ cycles từ các mốc invalid. Không bật DWT sớm cho thí nghiệm.
`deadline_entry` giữ tick/cycles ở entry rt_poll đã phát hiện lỗi;
`frozen_at` là lúc copy sau fault processing, có thể muộn hơn. FE/recovery có
thể được ghi sau deadline: phải so với deadline_entry, không mặc định do chúng.
Nếu deadline xảy ra trước UART đầu, previous_uart_valid=0 là kết quả hợp lệ.

## Diễn giải timing và overhead

Tất cả total/span là **elapsed DWT cycles**, gồm main và ngắt chen vào. DWT
không phải wall clock độc lập: halt/debug/sleep hoặc thay clock có thể làm khác
thời gian ngoài đời. HAL tick lượng tử 1 ms và sample tick/cycles không nguyên tử.
Ở clock xác nhận 16 MHz: cycles/16000 ra ms CPU-active; 80k cycles ≈5 ms.

`span_irq_cycles[]` và `usart_irq_cycles/count` lấy delta counters IRQ để nhận
ra USART2 interference. `step_minus_usart_irq_cycles` chỉ trừ phần thân USART2
đã bracket: **còn SysTick, exception entry/exit, hook overhead và ngoại lệ khác**.
Không gọi nó exclusive CPU execution hoặc ARM WCET. Boundary skew và IRQ đến
sát hook có thể làm sai subtraction; chỉ dùng khi `accounting_valid=1`,
`cycles_valid=1`, `irq_sample_valid=1`. Valid không chứng minh hết mọi nhiễu.
Không có instrumentation SysTick ISR, GPIO pulse hoặc đo PRIMASK WCET mới.
DWT uint32 wrap khoảng268 s tại16 MHz; subtraction dùng modulo, chỉ diễn giải
cửa sổ ngắn hơn một vòng và DWT không reset. IRQ counters cũng wrap.

Khi profile0: ảnh flash được so sánh byte-for-byte với trước task, không symbol
profiler. Khi profile1: số thao tác cố định/bounded mỗi step/span/IRQ; IRQ có hai
hook, FE chỉ chụp một lần; mỗi byte RX có hai hook arm với fast return khi các
mốc đã đủ. Không printf, allocation, blocking call, timer hay mask mới. Các
one-time arm snapshots nằm trong ownership/lock hiện có, nên vẫn tăng latency
của đoạn đó. Hai bank, frozen copy và first records dùng static storage; số RAM,
stack `.su` trong Results. **Chưa đo overhead theo cycles trên ARM**. Không hứa
profiler không ảnh hưởng deadline; Debug O0 có thể tăng tải đáng kể. Step sample
bao gồm begin/clear-bank và các hook bên trong, nhưng không bao gồm phần finalize
sau end sample; outer sample bao gồm finalize, không gồm copy outer_note sau nó.

Cách phân loại kết quả: UT lớn + path2 → xét quiesce/abort/init/rearm; UT lớn +
path1 → parsing/classification/start và IRQ; GL−UT lớn → prepare/commit/health;
publish lớn → UART snapshot/copy; other lớn → app publish/gaps; IRQ delta lớn →
xét IRQ interference. Một sample lớn là căn cứ chọn đoạn cần đo tiếp, chưa tự
chứng minh wire/HAL hoặc debugger có lỗi.

## Thí nghiệm hardware có kiểm soát — người dùng thực hiện

1. Không motor/driver, giữ output inhibit. Ghi SHA256 ELF, config Debug/Release,
   macro profile1/runtime0, firmware ESP32 đang dùng và cách cấp nguồn. Flash
   thủ công bằng CubeIDE đúng ELF vừa build; Codex chưa flash. Xác nhận debugger
   dùng chính ELF đó, `g_uart_profile.version=1`, `core_hz=16000000` khi runtime lên.
2. Baseline sạch: ESP32 hoàn toàn tách UART, PA2 nối PA3 như baseline đã xác nhận.
   Full reset MCU để chạy lại C startup/RAM init. Chạy liên tục từ trước UART init,
   tắt breakpoint/run-to-main/step sau khi bắt đầu cửa sổ đo. Chờ vài giây rồi halt
   **một lần** lấy snapshot. Không chỉ Terminate/Reattach và coi là boot mới.
   Ghi errors/recoveries/misses/time_faults, IRQ và profile validity; baseline
   trước đây PASS không bảo đảm bản bật profiler cũng PASS. Nếu lỗi xuất hiện
   ngay baseline này, lưu nguyên snapshot để đánh giá overhead/startup trước.
3. Tắt nguồn khi đổi dây, bỏ PA2–PA3 jumper **trước** khi nối ESP32 TX vào PA3,
   tránh hai TX cùng lái. Giữ GPIO17→PA3, GND chung, PA2→GPIO16 tách, không nối
   motor. Giữ pins/baud/clocks/priority như cũ. Không dùng RX thả nổi làm baseline
   sạch; ở biến thể ESP32 chưa có nguồn, ghi rõ PA3 có thể chưa được lái.
4. Test A: ESP32 bật ổn định trước, sau đó full reset STM32 và chạy không dừng.
   Test B riêng boot mới: STM32 chạy ít nhất3 s rồi mới cấp nguồn ESP32; ghi video
   hoặc log thao tác để xác nhận thứ tự nguồn bên ngoài. `.first_hello` chỉ xác
   nhận frame tới STM32, không chứng minh thời điểm ESP32 được cấp nguồn.
5. Không mở live USART peripheral register view/DR watch vì debugger có thể đọc
   DR và làm đổi UART. Hạn chế live polling trong cửa sổ đầu; sau vài giây halt
   một lần và lấy first_deadline, first_deadline_work, toàn g_uart_profile,
   g_usart2_status, g_stm32_grant_status, g_stm32_app_status. Nếu đang publish dở,
   resume và lấy lại. Không đặt breakpoint tại FE/recovery trước first deadline.
6. Invariant phải giữ: `motor_enabled=0`, `motor_output_inhibited=1`, hai setpoint0;
   deadline fault vẫn latch TIMEBASE và invalidate epoch0. Trước fault, epoch có
   thể hợp lệ từ RNG theo runtime cũ; không ép epoch0 trong phép đo. Peer readiness
   không được suy từ RX ready/HELLO. Không thực hiện positive RUN/motor test.
7. Mỗi boot lưu `.first_deadline.uart` có sequence, span_calls/cycles/irq_cycles,
   outer vs legacy work, lifecycle .seen/ms/cycles_valid/stage, registers firstFE,
   recovery timing và IRQ totals. Nếu deadline_entry trước firstFE/recovery,
   không quy recovery gây miss đầu. Nếu sau, đối chiếu đúng **sequence và span**,
   không dùng cumulative quiesce_max của cuối lượt làm timing tại first fault.
8. Lặp Debug rồi Release với cùng dây/thứ tự nguồn, reset sạch mỗi lượt. Chỉ so
   số liệu trong cùng cấu hình/boot; không coi debug_attached=1 là bằng chứng
   debugger gây lỗi. Sau lấy dữ liệu, build lại profile0 nếu muốn quay baseline.

Chưa xác nhận: root cause 78k–90k cycles, overhead ARM thực, exclusive CPU,
worst-case IRQ/critical-section latency, mức điện/baud thực trên dây hoặc thứ tự
nguồn ở các run cũ. Không có hardware PASS mới và không đề xuất functional fix.
