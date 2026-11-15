# M4.1 — USART2 recovery storm và Safety deadline

Ngày13/11/2026 theo client Asia/Bangkok. Base
`6cfbb7853d759d3a848a147272db2a5ca01cf3a6` + working tree Bridge hiện có.
Đã đọc AGENTS, PROJECT_STATUS, Rev2 Safety/protocol/testing, M3.3C results,
STM32 UART/HAL/runtime/GL/RC/M2 và Bridge/config thực. Không sửa PROJECT_STATUS,
Bridge source/sdkconfig, packet, pins, clocks, IRQ priority, M2 hay atomic gate.
Không flash hoặc commit/push. Không có phép đo hardware mới trong lượt này.

## 1. Triệu chứng và thứ tự kết luận

Evidence mới nhất do người dùng cung cấp: USART2 FE callback counter310,
recoveries/recovery_sessions24163, RX4926 byte/HELLO3, offers/START/TC10/10/10,
missed_deadlines2043, time_faults16, output0/inhibit1. Wiring một chiều
GPIO17→PA3+GND; PA2→GPIO16 chủ động ngắt. ESP32 ESP-32D/IDF5.4.1 và baseline
STM32 standalone do người dùng xác nhận; không thay bằng kết quả AI cũ.

| Ưu tiên | Hypothesis → check → kết luận |
| --- | --- |
| 1 | GL dùng tuổi M2 blocked làm tuổi UART backlog → source và deterministic pre-fix test → **production defect PROVEN ở host**, có thể khuếch đại recovery không cần fault mới. Chưa reconstruct đủ24163 lần trên board. |
| 2 | Initial FE từ signal/baud/idle/startup hoặc reset USART giữa byte → local config khớp115200/8N1, baseline loopback sạch nhưng chưa có capture khi paired → **chưa xác nhận nguyên nhân FE**. Recovery storm cũng có thể tự làm mất/cắt frame. |
| 3 | First deadline do UART service/IRQ load/HAL cost hoặc debugger → source cho thấy HAL recovery synchronous trong UART main service, counter gap7 ms cũ chưa rõ → có đường khuếch đại tải, **chưa chứng minh nguyên nhân lần trễ đầu** hoặc toàn bộ2043 misses. |
| 4 | TX timeout/generation/mapping cancellation hoặc Bridge reset → có trigger hợp lệ riêng, cần xem cancelled/dispatch_errors/TX fail/RX arm/ESP boot IDs → không giải thích riêng con số24163 chỉ từ10 START/TC hoàn tất. |

Reverse UART disconnected không làm STM32 TC thất bại: không flow control và
TC chỉ là local transmitter completion. Bridge không thấy PROBE là expected
trong test một chiều, không là bằng chứng STM32 TX hỏng. Cần phân biệt no-peer
với error/reset Bridge nếu GPIO16 không được drive; ghi ESP boot ID/online/errors.

## 2. Call paths thực và counter semantics

| Trigger | Đường source và hành vi |
| --- | --- |
| Hardware FE/NE/PE/ORE | USART2_IRQHandler → HAL_UART_IRQHandler → RxCpltCallback khi RXNE rồi ErrorCallback. Cả callback đều có thể gọi ut_error_isr → fault RX_HW, ready=false, UART NVIC disable. Main ut_poll thấy fault → recover. |
| Ring overflow/arm failure | ut_rx_isr quá256 hoặc port_rx không HAL_OK → fault RX_OVERFLOW/RX_ARM, IRQ disable. Main recover rồi flush/generation++. |
| TX start/timeout/event overflow | start_pending/HAL_Transmit_IT error, active đạt10 ms (poll hoặc TC ISR), event queue4 đầy → UT fault → recover. Queue-only age20 ms chỉ terminal FAIL, không tự là HAL reset. |
| Explicit recovery request | ut_request_recovery khóa ngắn, fault(reason), có thể bỏ offline/recovering để explicit retry (trừ generation exhausted); lần gọi lặp **không đòi new fault edge**. Không sửa API retry này. |
| GL START rejected | drain_events → sf_tx_start không GE_OK → request CANCEL. |
| GL generation mismatch | health thấy generation đổi mà recoveries không đổi → request CANCEL; cursor wrap không là recovery certificate. |
| GL mapping revoked | health thấy ticket không còn live, cancellation_requested=false → request CANCEL một lần, cancel flag chặn lặp. |
| GL backlog (defect cũ) | gl_poll dùng was_blocked/blocked_at của M2, closed!=OK, !cut.active_fault → request CANCEL dù cut đã sạch. Đây là nhánh được sửa. |
| Commit rejection | rc_commit RC_TIMEBASE → sf_set_faults TIMEBASE → sf_commit_abort → blocked. RC_STREAM/GENERATION đặt RX_STREAM; các reject khác không trực tiếp gọi HAL/recovery. |
| Timebase | rt_poll deadline>5 ms → timing_fault TIMEBASE → stm32_app_runtime_tick → gl_safety_tick/enforce_guard. Epoch invalidate0. Gate cũng kiểm private time fault/deadline/SysTick, nên TIMEBASE latch tiếp tục reject. Không có lệnh HAL reset trực tiếp từ timing_fault. |
| Diagnostic-only | usart2_loopback cancel/fail/timeout và usart2_fault_test fail/abort/overflow có request riêng. Runtime mode0 không chạy lb_step/ufi_step và không cho test-start; không được dùng diagnostic counters làm runtime peer evidence. |

`hal_errors` đếm **lần ut_error_isr**, không đếm unique electrical FE. HAL1.8.5
đặt ErrorCode trước UART_Receive_IT; callback RX thấy lỗi và không rearm/clear,
rồi HAL còn gọi ErrorCallback trong cùng handler. Một lỗi với RXNE có thể tăng
counter2 lần. `last_hal_error=4` chỉ là callback cuối; cần cumulative
g_usart2_test_diag.hal_error_mask để biết có ORE/NE trước đó hay không.

M1 CRC/COBS/schema reject chỉ tăng rx_rejected/resync, không đặt USART FE.
Byte zero trong COBS framing vẫn là UART byte hợp lệ với start/stop bits.
Malformed traffic kéo dài có thể gây backlog policy, nhưng không đồng nghĩa
hardware FE. Overrun/byte loss mới cần stream recovery, không rearm trên byte lỗi.

`recoveries` chỉ tăng sau quiesce OK, deadline recovery<10 ms, generation++,
parser restart/flush và arm_rx OK. `recovery_sessions` GL acknowledge mỗi repair,
không là số electrical faults. HAL error310 và repair24163 không mâu thuẫn khi
software request CANCEL sinh lặp. Snapshot counts không cho biết chính xác
thứ tự và có thể không đồng thời giữa các published structs.

## 3. Proven failure và smallest correction

Pre-fix chain:

```text
TIMEBASE latched → clock gate FAULT → RC_TIMEBASE
 → sf_commit_abort → f.blocked=true (blocked_at giữ lần đầu)
 → sau10ms: gl_poll coi mọi commit failure là RX backlog → CANCEL
 → ut_poll recovery OK → GL sf_transport_recovered
 → f.blocked vẫn true → gate vẫn FAULT → CANCEL lại mỗi poll
```

Khi RX đã sạch, cleanup/recovery không chữa TIMEBASE. Cứ retry HAL reset làm
thêm work, flush RX và có thể lặp vào lúc frame mới đến. Không cần byte/error
mới để tiếp tục loop. Đây là amplifier có bằng chứng, không chứng minh FE do
wiring hay tự giải thích first Safety deadline.

Trước sửa production, thêm test và chạy:

```sh
make -C tests/grant_link test
```

Kết quả **FAIL như mong đợi để tái hiện defect** (make exit2, test exit1):

```text
TRACE one FE + latched TIMEBASE + clean RX: HAL=1 recoveries=30 backlog_requests=30 aborts=30
```

Một FE được inject/recover tại0, HELLO tại1 làm transaction, private clock giả
FAULT và SF_TIMEBASE latch; poll2..40 không thêm byte/error/TC. Oracle yêu cầu
recovery1; actual30 trước fix. Test dùng thời gian giả, không phải measured ms ARM.

Khoảng trống test trước: fake commit_clock của Grant Link luôn VALID; ca reset/
time-fault cũ chỉ poll tới8 ms, chưa đi qua10 ms backlog. M2 nhận TIMEBASE nhưng
fake port không mô hình việc callback clock production tiếp tục FAULT khi private
runtime.time_faults đã latch. Ba ca mới bổ sung đúng boundary và contract đó.

Fix chỉ GL C/H: timer `rx_backlog_active/rx_backlog_since` cho operational cut
có bytes_pending/parser_partial/discard_partial thật. Clean cut hoặc certified
recovery kết thúc episode. Timer không reset bởi traffic nếu cut liên tục chưa
đóng; genuine RX block vẫn request recovery tại10 ms. Quan sát cả trước prepare
và sau post-unlock health. Không dùng generic f.blocked để reset peripheral.

Một predicate "còn RX bytes" đơn lẻ chưa đủ: transaction TIMEBASE cũ có tuổi
rất lớn sẽ làm một partial frame mới bị reset tức thì. Timer riêng bảo đảm
episode mới có đủ9/10 ms. Unsigned subtraction giữ tick wrap. Hai field private
không thêm lock/ISR work; M2 blocked/timeouts/fault/epoch0 vẫn giữ nguyên.

Actual sau fix, normal và sanitizer:

```text
TRACE one FE + latched TIMEBASE + clean RX: HAL=1 recoveries=1 backlog_requests=0 aborts=1
PASS clock retry with clean RX is not transport backlog
PASS new RX pending gets its own9/10ms timer after time fault, including wrap
RESULT: 21 grant-link tests passed, 0 failed, 52807 checks
```

## 4. Scheduling, synchronization và UART init audit

Main loop gọi runtime_step trước uart_step, sau đó note_uart. Safety path
gl_safety_tick chỉ process M2/TX events/health, có thể **request** cancel; không
gọi ut_poll/recover/HAL reset. HAL abort/reset/init chạy đồng bộ trong UART main
service; nó có thể kéo dài khoảng tới poll Safety kế tiếp. Source HAL init
không có baud/time wait loop trong nhánh này, nhưng finite không có nghĩa WCET
đã đo. Không tăng deadline hoặc gọi HAL abort từ ISR/Safety để che lỗi.

PRIMASK save/disable/DMB/restore hiện hữu: ring/event/cursor và START/gate được
khóa, ISR không parse hoặc sửa M2. recover publish fault/quarantine dưới lock,
**unlock rồi** port_quiesce. Port khóa ngắn để disable riêng USART2 IRQ/retire ID,
HAL_Abort_IT, USART2 reset và HAL_Init chạy khi global IRQ enabled; sau flush,
arm_rx dưới lock mới enable lại USART2. Không phát hiện đường dài HAL-init dưới
PRIMASK trong source này; actual duration chưa đo. `quiesce_primask_last=0`
không là duration proof; atomic gate cycles cũng không đo mọi PRIMASK region.

Current target: F407V(E-G)Tx/LQFP100, board VET6 theo người dùng; CubeF4V1.28.3,
HAL1.8.5. USART2 PA2/PA3 AF7/no pull,115200/8N1,oversampling16,USART2 IRQ0;
HSI16MHz giữ nguyên. SysTick1 ms và Safety5/5 ms. ESP sdkconfig hiện target
esp32/UART2 TX17/RX16/HZ1000,115200/8N1 source, khớp nominal STM32. Không suy
actual baud/waveform/ground từ config. HELLO29 byte/100 ms nominal290 byte/s,
không tự giải thích RX256 overflow; IRQ/mask/recovery timing vẫn phải đo.

## 5. Verification và artifacts

Files thay trong task: Core/Src/grant_link.c, Core/Inc/grant_link.h,
tests/grant_link/test_grant_link.c, tests/grant_link/README.md; report này mới.
Không đổi ESP32 files/config đang có hoặc other working-tree work.

Exact host commands sau fix (từ repo root):

```sh
make -C tests/protocol test sanitize
make -C tests/control test sanitize
make -C tests/stm32_app test sanitize
make -C tests/usart2 test sanitize
make -C tests/runtime test sanitize
make -C tests/grant_link test sanitize
make -C tests/rx_commit test sanitize
make -C tests/bridge test sanitize
git diff --check
```

Tất cả PASS normal + ASan/UBSan, không sanitizer diagnostic. GCC15.2.0,
new tests strict C11/Werror. Kết quả: M1 17/1344177 checks; M2 24/19108;
M3.1 5/150304; USART transport13/5784, binding5/2534, runtime routing1/2635,
faults17/9733, negatives5 (48/51/111/919/382), isolation1/18; runtime14/51489,
platform8 mode0 (30/10/8/8/14/50/26/41), diagnostic1/12;
GrantLink21/52807; AtomicRX27/9484; Bridge19/380 + link3/28720.

Target commands thực, dùng CubeIDE2.2.0, ARM GCC14.3.1 và project hiện hữu:

```sh
/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration /tmp/wheelchair-recovery.4tbzwt8p/configuration \
  -data /tmp/wheelchair-recovery.4tbzwt8p/workspace \
  -import /home/kietnt/Projects/graduation-thesis-wheelchair/firmware/stm32_controller \
  -D STM32_UART_DIAGNOSTIC_MODE=1 -cleanBuild 'STM32_GPIO_Register/.*' \
  > /tmp/wheelchair-recovery.4tbzwt8p/target-diag.log 2>&1

/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration /tmp/wheelchair-recovery.4tbzwt8p/configuration \
  -data /tmp/wheelchair-recovery.4tbzwt8p/workspace \
  -cleanBuild 'STM32_GPIO_Register/.*' \
  > /tmp/wheelchair-recovery.4tbzwt8p/target-runtime.log 2>&1
```

Clean chỉ khi đổi macro mode để tránh stale objects. Mỗi configuration compile/
link **0 errors,0 warnings**, không duplicate symbol. Cấu hình compiler thực
Debug -O0,-g3; Release -Os; Cortex-M4/FPv4 hard-float, GNU11,Wall,fstack-usage.
Runtime0 build cuối, header default0; Debug/Release cuối không còn define mode1.

| Build | text | data | bss |
| --- | ---: | ---: | ---: |
| Runtime Debug | 51744 | 12 | 8616 |
| Runtime Release | 29632 | 12 | 8624 |
| Diagnostic Debug | 48224 | 12 | 8352 |
| Diagnostic Release | 27648 | 12 | 8352 |

SHA256 ELF lấy từ bốn build thực:

```text
Runtime Debug   cd7f68160af7324b5305df413bae4fde604bece0c25d1d03d153040752ea71f1
Runtime Release 0148ea241156fe6751b7c8e0aa023e8dfe6a2fef87b04eef8801c06ebe448e98
Diag Debug      4d12322c56b4f9c1360a43c773888aed926bd7d371f34de65db9cb0a6e10285d
Diag Release    c030c291062f742ecc30b466535bc637b0e8b233b6220f44bdf212ed9cdb66aa
```

Offline GDB chỉ mở local ELF, không connect board: grant_link_t352 byte
(trước344), gl_status_t240 và safety_fsm_t2056 giữ nguyên. BSS+8 byte, không
dynamic allocation. `.su` individual static frames: observe_rx_backlog Debug24
byte (Release inlined), gl_poll Debug200/Release208; không là call-chain sum
hoặc runtime watermark. Không có actual ARM WCET/stack-watermark measurement.

IDE headless có ghi env-hash, external headlessSettings reference và assembler
definedsymbols option rỗng. Đã audit XML, phục hồi đúng byte settings snapshot
đầu task; không giữ project/config change. Logs before-fix/post-fix/host/target,
ELF audit/hash/source inventory ở ignored `tests/grant_link/build/evidence/m4_1_recovery/`;
ELFs/maps và runtime .su ở ignored `firmware/stm32_controller/build/m4_1_recovery/`.

## 6. Hardware diagnostic procedure — chưa chạy agent

1. Review patch/host reproduction trước khi **người dùng tự flash** runtime0.
   Kiểm local ELF/hash và compare-sections .isr_vector/.text/.rodata trên target.
   Build tag legacy `M3.3C_ATOMIC_INHIBIT_V1` không phân biệt patch này; không
   dùng tag một mình để kết luận flash/source consistent. Không flash diagnostic
   thay runtime. Không motor/driver/encoder, giữ nguồn và wiring đã xác nhận.
2. Reset thật, baseline STM32 PA2–PA3 như lượt đã biết tốt khi ESP TX chưa nối;
   sau đó **tháo jumper trước** nối ESP GPIO17→PA3. Không để PA2 và ESP TX cùng
   drive PA3. Giữ GND chung, reverse PA2→GPIO16 vẫn ngắt cho test một chiều.
   Ghi ESP boot ID/online/errors, không yêu cầu Bridge probes>0 khi reverse ngắt.
3. Timing run riêng: không breakpoint/single-step/SWV/live peripheral refresh,
   không đọc RNG DR/USART DR. Reset, Resume2–5 s rồi Halt, lấy snapshot completed
   publish_seq chẵn. Ghi delta counters/time chạy; nếu đang giữa publish thì
   lấy completed boundary ở lượt khác. Không dùng nhiều structs cached từ nhiều
   lần run làm một snapshot. Lặp deliberate reset, giữ same firmware/wiring.
4. Sau fix: nếu không có UART error/backlog mới, recoveries/quiesce_calls không
   tự tăng vì TIMEBASE đã latch. Nếu FE thật tiếp tục thì recovery hợp lệ vẫn
   có thể tăng; nếu TIMEBASE vẫn xảy ra thì epoch phải0, inhibit1/output0. Không
   gọi timing PASS hoặc clear fault để thấy PROBE. Commit attempts/rejected vẫn
   có thể tăng do TIMEBASE latch; đó không phải recovery mới. Cần reset thật cho
   lượt mới.
5. Call-stack run độc lập (không dùng để đo deadline): breakpoint một lần tại
   ut_request_recovery, xem `reason`, `bt`, caller. CANCEL128 + caller backlog
   branch khác mapping/generation/dispatch. Có thể break `timing_fault` khi
   `(bits & 16)!=0` để capture first cause; halt này tự phá realtime, reset trước
   timing run. Không cần sửa RAM fault/guard hoặc tiêm fake peer để tái hiện.
6. Nếu FE vẫn còn: capture passive trên ESP TX17 và PA3 nếu có dụng cụ, kiểm
   idle-high, nominal bit8,68 µs, stop bit, levels/common reference, frame HELLO
   và reset intervals. Không kết luận wiring/baud sai chỉ từ FE. Ghép reverse
   chỉ ở lượt2-way riêng sau khi one-way errors/timing đã được giải thích.

Exact Expressions để ghi ở mỗi snapshot:

```text
g_usart2_status.counters.hal_errors
g_usart2_status.counters.last_hal_error
g_usart2_status.counters.recoveries
g_usart2_status.counters.recovery_failures
g_usart2_status.counters.rx_arm_errors
g_usart2_status.counters.rx_overflow
g_usart2_status.counters.rx_bytes
g_usart2_status.counters.rx_rejected
g_usart2_status.counters.tx_start
g_usart2_status.counters.tx_tc
g_usart2_status.counters.tx_fail
g_usart2_status.counters.tx_event_overflow
g_usart2_status.counters.faults_latched
g_usart2_status.ready
g_usart2_status.offline
g_usart2_status.rx_generation
g_usart2_status.rx_pending
g_usart2_status.parser_partial
g_usart2_status.parser_discard_partial
g_usart2_test_diag.hal_error_callbacks
g_usart2_test_diag.hal_error_mask
g_usart2_test_diag.quiesce_calls
g_usart2_test_diag.quiesce_last_ms
g_usart2_test_diag.quiesce_max_ms
g_usart2_test_diag.quiesce_primask_last
g_usart2_test_diag.quiesce_mask_violations
g_stm32_grant_status.backlog_events
g_stm32_grant_status.cancelled
g_stm32_grant_status.dispatch_errors
g_stm32_grant_status.recovery_sessions
g_stm32_grant_status.rx_hello
g_stm32_grant_status.bridge_id
g_stm32_grant_status.offers
g_stm32_grant_status.starts
g_stm32_grant_status.completions
g_stm32_grant_status.commit
g_stm32_runtime_status.work
g_stm32_runtime_status.runtime.first_deadline
g_stm32_runtime_status.first_deadline_work
g_stm32_runtime_status.runtime.max_safety_ms
g_stm32_runtime_status.runtime.missed_deadlines
g_stm32_runtime_status.runtime.time_faults
g_stm32_runtime_status.runtime.active_epoch
g_stm32_app_status.state
g_stm32_app_status.active_faults
g_stm32_app_status.armed
g_stm32_app_status.motor_output_inhibited
g_stm32_app_status.motor_enabled
g_stm32_app_status.left_setpoint
g_stm32_app_status.right_setpoint
```

No new diagnostic ABI/counter required for this fix: backlog_events identifies
this request source, cancelled/dispatch_errors identify mapping/START paths,
quiesce_calls distinguishes attempts from successful repairs. faults_latched
is historical OR bitmask, không event count; CANCEL128 không tự phân biệt GL
callers, cần bt. Nếu vẫn chưa đủ, đề xuất riêng per-caller request counts và
first-recovery snapshot (reason/SR/CR1/CR3/BRR, head/tail/generation, M2 blocked
age, clock reason), ghi scalar bounded ngoài parsing, không đọc DR; chưa thêm
trong task để giữ patch nhỏ.

Source/host fix không là hardware success. Chưa xác nhận initial FE, first
deadline, exact ratio24163/310 trên board, all PRIMASK WCET/IRQ latency hoặc
runtime stack watermark. Giữ fail-safe; không bắt đầu M4.2.
