# M3.3C — Atomic RX commit, backend luôn inhibit

STM32F407VET6/LQFP100, CubeIDE2.2.0, CubeF4V1.28.3/HAL1.8.5. Giữ USART2
PA2/PA3 AF7/115200 8N1 IT, HSI SYSCLK16 MHz, PLL RNG48 MHz, SysTick1 ms,
IRQ priorities, SWD và PA5. Không thay packet Revision2, driver hoặc power GPIO.
Build marker hiện tại: `M3.3C_ATOMIC_INHIBIT_V1`.

M3.3B safe-start trên board là xác nhận của người dùng. Bản C mới chỉ có build
và host evidence; **agent chưa flash hoặc đo critical section trên STM32**.
Gap7 ms cũ chưa có nguyên nhân xác nhận. Period/deadline5/5 ms, first-fault
snapshot và DWT poll/UART metrics tiếp tục giữ nguyên.

## Ownership, state và output

| Owner | Ranh giới |
| --- | --- |
| runtime_foundation | Duy nhất cadence Safety5 ms; bootstrap RNG, kiểm timebase/deadline và first-fault diagnostics |
| M2 safety_fsm | Duy nhất owner state, token, grant, epoch, sequence, watermark, neutral/ARM/ACK/freshness |
| uart_transport | RX producer generation/cursor, byte timestamps, parser, event queue, stable TX storage và quiescent recovery |
| rx_commit | Snapshot/call ordering giữa UT và M2; không chứa core FSM hoặc Grant table thứ hai |
| grant_link | Một mapping ticket↔M2 token, drain START/TC/FAIL, bounded UART service, health propagation và gọi commit boundary |
| UART ISR | Collect byte/timestamp hoặc TC/error event; không parse hoặc gọi M2 |
| Backend inhibit | Một chiều qua sf_inhibit_output, giữ qua sf_reset; không phụ thuộc packet/debugger status |

State machine không đổi: BOOT→WAIT_NEUTRAL; neutral PROBE→WAIT_ARM; fresh ARM
edge→ARMED_IDLE; RUN direction→MOVING. STOP/neutral/reset/binding change làm
hạn chế quyền theo Rev2; fault/timeout latch. Clear fault không ACK/re-arm.
ACK hợp lệ chỉ về WAIT_NEUTRAL và thu hồi epoch, rồi cần neutral/ARM/RUN mới.

Runtime vẫn giữ **TRANSPORT4 | GUARD32** vì chưa có readiness xác minh của
Bridge/Hand hoặc local ACK input được tích hợp. HELLO/UART ready không clear
chúng. Vì vậy runtime chưa bind Hand/refresh freshness hoặc vào armed/moving;
commit ở đó có thể chỉ đóng một transaction safe/no-op. Đây là policy riêng
với inhibit đầu ra. `accepted` của gate **không phải** REPORT đã cấp motion.

M2 nay có `output_inhibited`, được app đặt trước traffic và RC init cũng đặt.
Mọi đường apply output của M2 đều AND permit với !output_inhibited; không có
API wire/debugger command để bỏ inhibit. sf_reset giữ flag. App exports riêng
`decision_motion_permit` và `motor_output_inhibited`; không dùng state MOVING
để kết luận đã có output. Chưa có PWM/driver backend hoặc motor hardware.

Harness tests/rx_commit **chỉ trên host** dùng peer/RNG/clock giả được khai báo
explicit, clear fault cho mô hình đó, chạy full neutral/ARM/RUN/ACK. Nó commit
M2 tới MOVING nhưng toàn bộ output/history vẫn0. Production không có mock peer,
HELLO/REPORT/Hand ID giả hoặc switch để mở quyền qua RAM diagnostics.

## Vì sao cần sửa API M2

ut_rx_cut cũ nhả lock trước khi trả về; nó không tự bảo vệ prepare→commit.
sf_commit cũ gọi sf_tick và copy368 B core, thêm output/history work. Bọc toàn
bộ bằng PRIMASK sẽ tăng latency cấm ngắt, có thể gây UART ORE.

Giữ **hai core live/trial đã có**, dùng live_bank làm selector khi atomic mode
bật. sf_current()/sf_current_const() là accessor bắt buộc trong integration;
không giữ pointer core qua commit tiếp theo. Các field storage .live/.trial
không luôn là current/trial sau khi swap. Legacy M2 tests dùng sf_commit với
atomic mode tắt vẫn giữ copy semantics/bank0 và hành vi cũ.

sf_prepare tiếp tục tạo trial ngoài lock. Nó tính một budget từ thời điểm
prepare tới deadline gần nhất: TTL80 của từng Grant bị consume, timeout200 của
authority hiện tại và trial, neutral WAIT_ARM200, ACK neutral80, TX-drain10,
CREATED20 và backlog10 khi chưa faulted. Budget có thể0 và khi đó không commit.
Đặc biệt, trial mới không được refresh một authority đã hết deadline cũ.

sf_commit_validate kiểm O(1): prepared/revision/fault mask, generation/cursor,
clock tiến và budget còn hạn. sf_commit_publish kiểm validation lease cùng now,
đổi selector32 bit và đóng transaction bằng scalar writes. Không copy core,
không loop Grant, sf_tick, parser, HAL hoặc motor/history ở publish.
sf_commit_finish áp backend sau unlock. sf_commit API cũ dùng cùng các bước
khi atomic mode bật; adapter dùng split validate/publish để đặt final hardware
observation giữa chúng. Abort/tick/fault work chạy ngoài lock; trường hợp entry
đã masked bị từ chối, chỉ cancel lease O(1), không chạy sf_tick dưới mask cũ.

## Thứ tự và các race

1. Drain tối đa4 TX events trước poll và trước từng frame callback. TC đúng
   token mới được M2 ghi wire_done_at. Enqueue không là START/TC. Pending TX
   events hoặc UART NVIC pending tại gate chặn commit.
2. UT parse tối đa128 byte bằng M1. Raw bytes đã validate được mượn đồng bộ
   trong callback, giữ ingress/RX delimiter timestamp/generation, không encode
   lại. M2 chỉ stage ordinary REPORT; STOP/fault/reset có tác dụng hạn chế ngay.
3. Cut C0 lấy sau bounded drain. Còn ring bytes, peripheral pending, parser
   partial/discard hoặc lỗi thì sf_prepare không tạo authority. STOP sau slice
   đầu giữ commit blocked tới khi được validate; không reorder byte UART hoặc
   cấp output trong lúc đi qua các REPORT trước STOP.
4. Prepare/copy/policy và budget chạy với IRQ enabled. Byte/error/TC đến trong
   đoạn này có thể đổi UT; M2 revision có thể đổi nếu main xử lý STOP/reset/fault.
   C0 không được coi là snapshot cuối.
5. Gate mask bằng port PRIMASK save/restore + DMB hiện hữu. Entry phải key0.
   Kiểm lại operational fault/ready/offline, generation, recovery count, cursor,
   ring empty, parser/discard, event queue và SR/NVIC pending. Không đọc DR.
6. Clock callback đọc private runtime time state, config/DWT, deadline5 ms và
   SCB.PENDSTSET. Tick pending là **RETRY**, không giả báo clock hỏng. Config/
   deadline/timebase sai là FAULT. now phải giữ nguyên giữa các sample trong mask.
7. M2 validate lease O(1). Final clock observation được bracket bằng pending
   UART/error checks; khi cả hai sạch, đó là **điểm chốt C1/linearization**.
   M3.2C IT/no DMA là điều kiện quan trọng: ISR/HAL không thể clear byte/error
   trong mask, nên pending xuất hiện trước C1 không thể âm thầm biến mất.
8. Publish bằng bank selector khi IRQ vẫn masked, rồi unlock. ISR không đọc/
   ghi M2, nên các scalar metadata được main quan sát nhất quán sau gate.
   Event phần cứng đến sau C1 thuộc cut kế tiếp theo Rev2, dù cùng HAL tick.
   Đây không phải thao tác đóng băng vật lý receiver hoặc toàn bộ dây UART.
9. Output/history và diagnostics chạy sau unlock. GL drain/health một lần nữa
   để xử lý fault/TC được ISR publish ngay khi mở ngắt, trước Grant offer mới.

| Race | Kết quả |
| --- | --- |
| Byte/STOP vào ring sau C0, trước C1 | cursor/pending mismatch, reject; parse STOP ở slice tiếp theo |
| STOP đã phân loại sau prepare | M2 revision/prepared thay đổi, reject; hành động STOP không rollback |
| Error/overflow/abort | active_fault/ready hoặc pending flag chặn gate, assert RX_STREAM ngoài lock |
| Repair/generation đổi | recovery/generation mismatch, reject; GL chỉ acknowledge repair sau M2 revoke epoch/session |
| TTL, old armed timeout hoặc ACK neutral hết hạn | budget không còn, reject; sf_tick ngoài lock force safe/latch theo M2 |
| CRC/schema sai không vào M2 | UT cursor vẫn đổi, nên không dùng C0 cũ; traffic lỗi không refresh |
| TC đến nhưng chưa drain | queue/NVIC blocker; không dùng eligibility từ event chưa xử lý |
| Không có clock/gate config, tick pending, snapshot không nhất quán | fail closed, không retry loop vô hạn |
| Event sau C1 | cut mới; đầu ra runtime vẫn inhibit, fault/STOP xử lý ở lượt main tiếp theo |

Không có main re-entry hoặc ISR mutation của M2. Port clock/validate/publish
callbacks phải O(1), không block/log/parse. UT instance không được re-init khi
còn sống; recovery hiện hữu giữ transfer IDs, quiesces và tăng RX generation.
NMI/fault handler/driver mới tác động state này cần audit lại, không tự suy API
đã an toàn cho mọi producer. M2 là authority duy nhất, không shadow watermark.

## STOP, timestamps và authentication

Giữ quy tắc B: REPORT RX trước hoặc cùng tick1 ms với TC bị loại bảo thủ;
quyết định TTL dùng now STM32, không hồi tố về timestamp RX. Duplicate/replay
không consume/refresh lại. Atomic commit mới có thể consume/bind/watermark khi
policy cho phép; guard runtime hiện tại vẫn chặn những quyền này.

STOP cần version/type/source Gesture, payload rỗng, epoch/seq0, CRC/schema và
ingress STM32_FROM_BRIDGE_UART hợp lệ. Nó độc lập Grant/Hand binding và age.
CRC/source byte không xác thực mật mã. Rev2 coi UART vật lý là trusted link;
RF peer verification thuộc Bridge chưa tích hợp. Người có quyền tiêm frame
STOP đúng schema lên dây có thể gây dừng/DoS, không cấp motion. Không gọi mọi
byte hoặc CRC-pass packet bất kỳ là STOP authenticated. Tests sai CRC/source/
ingress không tạo STOP event.

## Diagnostics và đo critical section

`g_stm32_runtime_status.runtime.motor_disabled` từ C chỉ kiểm backend output:
motor_enabled0 và hai setpoint0. Trước C nó còn yêu cầu armed0; vì inhibit nay
độc lập với quyết định nội bộ, dùng field cũ làm bằng chứng "FSM chưa armed"
sẽ sai. Đây là thay đổi nghĩa của diagnostic, không phải nới điều kiện motion.
Field không điều khiển FSM/inhibit và không chứng minh power GPIO đã đo safe.

Đọc riêng các chỉ báo hiện hữu, không gộp chúng thành một permit:

| Chỉ báo | Nghĩa |
| --- | --- |
| g_stm32_runtime_status.runtime.motor_disabled | Output backend mock đang zero/disabled |
| g_stm32_app_status.armed; .state; .decision_motion_permit | Command freshness armed và quyết định state/MOVING nội bộ |
| g_stm32_app_status.motor_output_inhibited | Inhibit backend một chiều, giữ qua reset context |
| g_stm32_grant_status.no_motion_guard; g_stm32_app_status.active_faults | Policy integration và fault mask thực tế |

Safe-start vẫn phải đồng thời có FAULT_LATCHED, armed0, decision_motion_permit0,
mask TRANSPORT|GUARD, inhibit1 và motor/setpoints0. Host assertions của runtime
và safe-start không bị bỏ. Harness authorized-mock kiểm riêng trường hợp
internal MOVING nhưng backend output/history vẫn0.

`g_stm32_grant_status.commit` là read-only status, copy ngoài lock. accepted
đếm transaction đã qua gate, không đồng nghĩa motion/policy accepted. rejected
gồm cut chưa đóng và gate bị từ chối. token_or_replay_rejects gộp token/TTL/
order bị M2 loại. deadline_rejects đếm prepared budget hết hạn tại gate.
UART error ngay trên unlock thuộc event sau C1: transaction có thể đã accepted,
nhưng finish vẫn bị inhibit; GL post-health assert fault trước Grant offer mới.
`transport_races` đếm gate reject do stream/generation, không đếm mọi lỗi sau C1;
đối chiếu thêm UART hal_errors/faults_latched, recovery_sessions và fault_mask.

DWT samples:

- body_cycles: từ sau lock tới trước unlock; không gồm prologue/epilogue lock.
- bracket_cycles: từ trước lock tới sau unlock, gồm overhead và có thể cả IRQ
  preemption ở ngoài mask. Khi DWT chạy bình thường, đây là khoảng bao quanh
  vùng masked, không phải thời gian thuần của mỗi lệnh C.
- max chỉ cập nhật cho sample timing_valid. Sample invalid/retry vẫn có last
  raw fields nhưng không dùng làm WCET. Modulo32 xử lý một lần wrap.

**Maximum masked duration trên STM32: NOT MEASURED.** Source path hữu hạn/O(1)
không phải bằng chứng WCET. Host6 body/10 bracket cycles là oracle chi phí port
giả, không đổi thành microsecond ARM. HCLK danh định16 MHz cho phép đổi dữ liệu
board hợp lệ bằng cycles/16 sang µs; phải ghi nguồn clock/mode/tải/debugger.
Chưa chứng minh margin so khoảng UART10/115200≈86,8 µs hoặc Safety5 ms.

Clock gate có thể force M2 TIMEBASE ngay trong UART service; first-deadline của
runtime_foundation vẫn ghi tại poll phát hiện tiếp theo. Đọc decision_ms cùng
first_deadline, không ghép các struct đọc ở nhiều thời điểm thành một snapshot.
Debugger halt/step không là phép đo realtime. Không thêm GPIO logging mới.

## CubeIDE build/flash/verify — người dùng thực hiện

1. Chọn Debug, bỏ macro STM32_UART_DIAGNOSTIC_MODE=1 (default0), Clean/Build.
   Kiểm C/C++ Application là Debug/STM32_GPIO_Register.elf và marker C ở trên.
   [RESULTS_M3_3C](RESULTS_M3_3C.md) có exact CLI commands/hash/output.
2. Không nối motor/encoder/ESP32. Giữ nguồn/ST-LINK baseline. Người dùng tự
   Download/flash rồi Reset thật; tắt breakpoint/watchpoint, SWV và continuous
   peripheral/live refresh, không đọc RNG->DR. Resume liên tục2–3 giây rồi Halt.
3. Đọc root publish_seq bằng nhau/chẵn trước/sau status. App/grant/UART status
   được copy ở main, không bảo đảm atomic cross-struct; nếu Halt giữa copy,
   đọc lại ở boundary sau publish. Không dùng live cached fields để kết luận
   bất biến, không ghi diagnostics để clear fault hoặc fabricate identity.
4. GDB Console chỉ đọc: `info files`, `compare-sections .isr_vector`,
   `compare-sections .text`, `compare-sections .rodata`,
   `x/s g_stm32_runtime_build_tag`. Không compare .data RAM; backend không hỗ
   trợ thì ghi NOT VERIFIED. Đối chiếu đúng local ELF trước khi compare.
5. Ghi actual seed/epoch/mask/output, timing/first fault, counters, wiring,
   ELF hash và trạng thái debugger. Lặp reset có chủ ý. Không tăng deadline để
   làm lượt lỗi thành PASS. Release cần chọn cả Release build và Application ELF.

| Exact Expression | Expected khi không có Bridge/input sạch |
| --- | --- |
| g_stm32_runtime_status.mode, .version, .build_tag | 0,2,"M3.3C_ATOMIC_INHIBIT_V1" |
| g_stm32_runtime_status.runtime.rng_init, .epoch_result, .words_read | RT_OK,RT_OK,3 |
| g_stm32_app_status.version, .state, .active_faults | 2,SF_FAULT_LATCHED5,36 |
| g_stm32_app_status.motor_enabled, .left_setpoint, .right_setpoint | 0,0,0 |
| g_stm32_app_status.motor_output_inhibited, .decision_motion_permit | 1,0 |
| g_stm32_grant_status.hello_seen, .offers, .starts, .completions | 0,0,0,0 |
| g_stm32_grant_status.commit.attempts, .accepted, .rejected, .reason | 0,0,0,RC_IDLE0 nếu chưa có RX candidate/partial |
| g_stm32_grant_status.commit.cut_generation, .decision_ms | 0,0 trước attempt đầu; g_usart2_status.rx_generation vẫn có generation khởi tạo1 |
| g_stm32_grant_status.commit.stop_events, .transport_races | 0,0 khi không có event |
| g_stm32_grant_status.commit.token_or_replay_rejects, .deadline_rejects | 0,0 khi không có event |
| g_stm32_grant_status.commit.last_body_cycles, .max_body_cycles | dữ liệu body;0 nếu chưa attempt, không gọi đó là measured0 µs |
| g_stm32_grant_status.commit.last_bracket_cycles, .max_bracket_cycles, .timing_valid | dữ liệu bao quanh mask/validity; ghi actual |
| g_stm32_grant_status.commit.output_inhibited, .state, .fault_mask | 1,5,36 sau service |
| g_stm32_runtime_status.runtime.first_deadline; g_stm32_runtime_status.first_deadline_work | giữ evidence nếu tái hiện delay |

Reason enum: ACCEPTED1, NOT_CLOSED2, STREAM3, GENERATION4, RX_CHANGED5,
TX_EVENTS6, CLOCK_RETRY7, TIMEBASE8, PREPARED_CHANGED9, DEADLINE10,
NOT_CONFIGURED11, CONTEXT12, MODE13. Chưa Bridge thì nối PA2→PA3 cũng không tạo
HELLO/GRANT, nên không thực thi positive gate hoặc đo duration chỉ bằng jumper.
PA3 không jumper có thể có noise; ghi actual RX/recovery, không đổi pull/pin.

Legacy diagnostic riêng: build macro1 cho cả cấu hình cần dùng, tự flash với
PA2→PA3; ghi g_usart2_loopback_command=0x4c423232 rồi Resume, expected LB_PASS,
6 frames/mask0x3F. CRC: g_usart2_fault_command=0x46490001, xem README_M3_2C.
Mode1 giữ SAFE_RNG/epoch0 và không attach RC/runtime. Nó không verify atomic
gate. Sau đó bỏ macro, Clean/Build và tự flash lại mode0; agent build mode0 cuối.

## Readiness và việc còn lại

Có thể bắt đầu Bridge UART bring-up **với inhibit và readiness faults giữ** để
quan sát HELLO→PROBE, raw REPORT/STOP và gate diagnostics. Chưa đủ evidence để
mở ARM/RUN trong runtime thật hoặc tuyên bố an toàn cơ khí.

Chờ Bridge/Hand thật để kiểm RF identity, Grant/Report timing, reset/loss và
end-to-end STOP/ACK/re-arm; không suy từ local loopback hoặc host mock. Chốt
positive peer-readiness/local ACK input riêng trước khi bỏ fault policy.
Đo critical/WCET dưới tải, IRQ/PRIMASK và stack watermark; xử lý rủi ro7 ms,
watchdog/interlock trước powered tests. Không thêm ESP32 firmware hoặc driver
motor trong tác vụ. IRQ/CPU halt hoàn toàn vẫn cần cơ chế độc lập ngoài gate.
