# M3.3B — Grant scheduler và UART, luôn cấm motion

Sau M3.3C, batch đi qua atomic prepare/commit gate với backend inhibit riêng;
các mô tả stage/discard của B dưới đây là baseline lịch sử. Xem
[README_M3_3C](README_M3_3C.md) cho source/Expressions hiện tại.

STM32F407VET6/LQFP100, CubeF4 V1.28.3/HAL1.8.5, CubeIDE2.2.0. Giữ USART2
PA2/PA3 AF7,115200 8N1 IT, HSI SYSCLK16 MHz/PLL RNG48 MHz, SysTick1 ms,
USART2 priority0, SWD và PA5. Không sửa .ioc, clock, IRQ hoặc motor peripherals.

Người dùng xác nhận M3.3A có4 clean startup PASS, loopback/CRC regression PASS.
Gap7 ms trước đây vẫn chưa rõ nguyên nhân. Giữ period/deadline5/5 ms, toàn bộ
first-deadline snapshot, DWT/work metrics và publication V2. Source hiện tại
có marker `M3.3B_NO_MOTION_V1`; đây là revision marker, không thay SHA256 ELF.
PROJECT_STATUS mục5 còn các dòng RNG/UART chưa verify trái với kết quả mới ở
mục4; ưu tiên xác nhận mới nhất, không tự sửa status.

## Ownership và bootstrap

| Module | Owner / trách nhiệm |
| --- | --- |
| runtime_foundation | Một cadence Safety5 ms duy nhất, RNG/bootstrap, kiểm clock và first-fault diagnostics |
| stm32_app | Một safety_fsm_t private hiện hữu; attach UART một lần trong runtime mode0 |
| grant_link | Main-only, một mapping ticket UART→token M2 cho tới terminal; không có bảng Grant/epoch/sequence riêng |
| M2 Safety/Grant/Command | Cấp token, phase, epoch, sequence,20 ms creation/start,80 ms TTL,10 ms TX-drain, eligibility, STOP/fault |
| uart_transport | Một active/one pending, bounded ring256 và RX budget128, generation/ownership/abort/recovery |
| HAL UART callbacks | Chỉ collect byte/timestamp, publish TC/error; không gọi M2 hoặc parse trong ISR |

Main giữ thứ tự runtime step→UART step→LED, không thêm periodic loop hoặc delay.
Runtime Safety update drain TX history trước khi tick M2 với clock UART mới.
UART service drain events trước poll, trước từng callback frame và sau poll.
Các API M2 tự kiểm deadline khi có event; đó là kiểm tại sự kiện, không phải
cadence thứ hai. Grant mới chỉ thử khi last_create/last_start trong M2 cho phép;
không catch-up, không dùng timestamp enqueue làm issued_at.

Deadlock cũ: app luôn giữ SF_FAULT_TRANSPORT vì chưa có peer readiness, còn
sf_offer_grant cấm cả PROBE khi bit đó active. Sửa nhỏ trong M2: **chỉ ở
FAULT_LATCHED**, TRANSPORT không chặn PROBE nếu epoch/RNG/timebase tốt,
grants.transport_ok, không RX_STREAM và đã có Bridge binding từ HELLO thật.
Caller còn kiểm UART ready/online; chỉ HAL ready không đủ. Không có HELLO thì
không phát. HELLO là identity hint trên UART được tin cậy theo Rev2, không
chứng minh RF peer đã authenticated hoặc Hand ready.

M3.3B luôn assert **TRANSPORT4 + GUARD32**, không clear theo HELLO/REPORT/UART.
Mọi service và fault entry đều enforce guard bằng private policy; diagnostics
không phải input. Không có ACK API/debugger command mới. M2 state luôn faulted,
Mock Motor disabled, trái/phải0. Nếu phát hiện output khác0 thì force safe và
ghi guard_violations. Production không gọi sf_prepare/sf_commit/sf_ack_input,
không có synthetic ARMED/MOVING và không tạo HELLO/REPORT giả.

## TX lifecycle và cancellation

1. sf_offer_grant tạo CREATED; ut_send encode/copy M1 và trả ticket. Chỉ tăng
   queued, chưa tăng starts/completions hoặc quyền REPORT.
2. HAL start chấp nhận mới có UT_EVENT_START với at_ms thật và đầy đủ transfer
   ID/application generation/epoch/seq. Route đúng token vào sf_tx_start.
3. True UART TC mới vào sf_tx_tc. BUSY giữ pending/CREATED tới deadline, không
   phát lại token sau terminal. FAIL trước start dùng GE_START_FAILED; FAIL
   sau start dùng sf_tx_fail. Physical unknown/error luôn đi recovery.
4. Mapping sai ID/epoch/seq/generation bị bỏ. Nếu M2 thu hồi token trước pending
   start, request bounded adapter recovery trước start_pending; active storage
   vẫn quarantine tới TC hoặc certified abort/quiescence. Chỉ request cancel
   một lần, không reset mãi recovery deadline. M2 có thể giữ terminal callback
   như stale; nó không thể hồi sinh record.
5. sf_transport_recovered nay thu hồi cả issued records đã TC, clear candidates,
   neutral/freshness và tăng epoch qua M2, giữ fault latch và Bridge identity.
   Chỉ gọi sau recoveries counter tăng, tức quiescence/flush/rearm thành công.
   Sau đó runtime yêu cầu HELLO mới trên stream này trước PROBE tiếp.

Transfer IDs đơn điệu trong một UT instance, không reset khi repair hoặc
sf_reset/reseed. sf_reset giữ M2 generation. MCU reset thật tạo context/seed
mới và xóa peripheral/IRQ pipeline; không giả định counter RAM tồn tại xuyên
power cycle hoặc RNG bảo đảm tuyệt đối không trùng xuyên boot.

## RX và ranh giới M3.3C

M1 parser giữ **exact validated raw bytes** trong buffer cố định, không encode
lại packet. Chỉ PACKET có decoded_length hợp lệ. UT raw handler nhận borrowed
pointer, ingress, timestamp delimiter tại ISR và RX generation. Xử lý đồng bộ
trước feed kế tiếp, không giữ pointer. Legacy decoded callback giữ nguyên cho
diagnostic mode1. CRC/schema/ingress sai bị loại ngay tại parser, không tạo
STOP/HELLO/REPORT event cho M2.

M2 API mới sf_receive_raw_at tách thời điểm nhận khỏi decision time. Record M2
giữ wire_done_at từ true TC. REPORT trước TC hoặc cùng tick TC bị loại; cùng
tick là trường hợp không đủ độ phân giải1 ms để chứng minh thứ tự, chọn reject
bảo thủ. Đây là adaptation được ghi rõ, không đổi wire. API sf_receive_raw cũ
giữ thứ tự caller tuần tự và hành vi same-tick của các test M2 hiện hữu. TTL
vẫn kiểm tại decision, không hồi tố về RX; STOP không bị age-drop/Grant gate.

REPORT đủ transport eligibility có thể SF_STAGED, **chưa consume**, chưa bind
Hand, chưa cập nhật watermark/neutral/armed freshness. Sau cut sạch,
sf_discard_rx bỏ candidates mà không prepare/commit. STOP/reset/fault đã áp
dụng vẫn giữ. Vì chưa commit, duplicate trong batch bị reject; một candidate
cùng token ở batch sau có thể lại staging tới TTL, nhưng vẫn bị discard và
không có quyền. Không tạo watermark phụ hoặc gọi đó là REPORT đã thực thi.
Full policy acceptance/consume, stale watermark và RX atomic commit thuộc C.

ut_rx_cut vẫn giữ sticky stream_fault lịch sử như M3.2C. Fields mới ready,
offline, active_fault và recoveries mô tả điều kiện operational hiện tại dưới
lock. Chỉ sau certificate recovery + M2 epoch revocation mới bỏ physical
RX_STREAM; TRANSPORT/GUARD và latch vẫn giữ. RX generation đổi mà không có
certificate (ví dụ cursor wrap) yêu cầu repair an toàn, không coi là TX đã
quiescent. Không dùng historical error bit để tự clear peer readiness.

Parser gap9/10 ms loại ứng viên cắt theo M1; CRC lỗi cô lập không tự giả làm
HAL error. Backlog/partial liên tục tới10 ms request repair và assert RX_STREAM,
không reset mốc bởi traffic. Không có quyền/freshness được chốt qua cut này.
**Đây chưa là atomic gate**: byte/error có thể đến giữa các lần snapshot. Cần
gate nguyên tử và deadline revalidation của C trước khi cho phép motion.

## Build và test host

Xem [RESULTS_M3_3B.md](RESULTS_M3_3B.md) cho actual commands/output, size và
fingerprints. Source mới nằm Core, shared sources tiếp tục qua linked Shared
folder hiện hữu; không thêm bản sao hoặc sửa build configuration. Chạy:

```sh
make -C tests/protocol test sanitize
make -C tests/control test sanitize
make -C tests/stm32_app test sanitize
make -C tests/usart2 test sanitize
make -C tests/runtime test sanitize
make -C tests/grant_link test sanitize
```

Các fake peer/RNG/clock/HAL chỉ có trong tests. Không có injector production.
M2 regression tiếp tục kiểm armed timeout199/200 ms, ACK và re-arm thật trong
host FSM. Integration M3.3B không vào armed nên missing peer giữ fault có sẵn,
không dựng một armed state hoặc giả báo LINK_TIMEOUT đã đo trên board.

## CubeIDE flash và kiểm trên STM32 — người dùng thực hiện

1. Không nối motor/encoder/ESP32. Giữ board/nguồn/ST-LINK baseline đã xác minh.
   Chọn Debug, bỏ STM32_UART_DIAGNOSTIC_MODE=1 (mặc định0), Project→Clean rồi
   Build. Kiểm console0 errors/0 warnings, đúng Debug/STM32_GPIO_Register.elf.
2. Debug Configurations→C/C++ Application chọn đúng ELF trên; người dùng tự
   Download/flash bằng cấu hình ST-LINK hiện có. Không sửa UART/pin/PLL/SysTick.
   Reset MCU thật, bỏ breakpoint/watchpoint, tắt continuous live/peripheral
   refresh/SWV rồi Resume liên tục2–3 giây. Không đọc RNG->DR bằng debugger.
3. Halt một lần và đọc các RAM Expressions dưới. Runtime publish_seq phải
   chẵn và bằng nhau trước/sau đọc; xem quy trình odd-seq/first-fault tại
   TIMING_INVESTIGATION_M3_3A.md. g_stm32_grant_status/g_usart2_status là copy
   nhiều field ở main: Halt để đọc, có thể Halt giữa copy; không suy bất biến
   cross-struct từ Live Expressions. Không ghi RAM để fabricate peer/clear fault.
4. Dùng GDB Console `info files`, `compare-sections .isr_vector`,
   `compare-sections .text`, `compare-sections .rodata` và
   `x/s g_stm32_runtime_build_tag` để kiểm FLASH/symbol đúng ELF. Không compare
   .data RAM. Backend không hỗ trợ thì ghi NOT VERIFIED, không suy đã khớp.
5. Ghi seed, epoch, status/counters, first_deadline, work metrics, wiring,
   source diff/SHA256 ELF và việc có Halt trước fault không. Reset thật và lặp.
   Có timing fault thì giữ fault, ghi snapshot; không tăng deadline để PASS.

| Exact Expression | Expected mode0, startup khỏe và chưa có peer |
| --- | --- |
| g_stm32_runtime_status.mode, .version, .build_tag | 0,2,"M3.3B_NO_MOTION_V1" |
| g_stm32_runtime_status.runtime.rng_init, .epoch_result, .words_read | RT_OK,RT_OK,3 |
| g_stm32_runtime_status.runtime.seed_material, .active_epoch | nonzero, seed+1 modulo bỏ0 ở baseline boot khỏe |
| g_stm32_app_status.state, .active_faults, .armed | SF_FAULT_LATCHED5,36 (TRANSPORT+GUARD),0 |
| g_stm32_app_status.motor_enabled, .left_setpoint, .right_setpoint | 0,0,0 |
| g_stm32_runtime_status.runtime.motor_disabled | 1; PROBE reserved_grants khác0 cũng không làm metric này về0 |
| g_stm32_grant_status.no_motion_guard, .guard_violations | 1,0 sau service |
| g_stm32_grant_status.hello_seen, .bridge_id, .offers, .queued, .starts, .completions | đều0 khi chưa HELLO thật |
| g_stm32_grant_status.physical_ready, .ticket_pending | 1,0 nếu UART khỏe |
| g_usart2_status.counters.tx_queued, .tx_start, .tx_tc | 0,0,0 khi chưa peer |
| g_stm32_runtime_status.runtime.time_faults, .missed_deadlines | 0,0 cho lượt không fault; phải ghi actual |
| g_stm32_runtime_status.runtime.first_deadline; .first_deadline_work; .work | snapshot/latency evidence nếu tái hiện delay |

Hai bài kiểm riêng, mỗi bài reset thật:

| Setup | Stimulus | Expected / giới hạn |
| --- | --- | --- |
| Mode0, PA2/PA3 không jumper, không peer | Chỉ Resume | Không tự tạo HELLO/GRANT; mask36 và zero motor. Không đoán RX noise count nếu PA3 thả nổi; ghi actual lỗi/repair |
| Mode0, PA2 nối PA3, không peer | Chỉ Resume | Vẫn không HELLO/GRANT; jumper không tạo identity. Các TX counters0 khi input sạch; không gọi đây là scheduler end-to-end PASS |
| Mode1, PA2 nối PA3 | Build diagnostic riêng, tự flash, ghi g_usart2_loopback_command=0x4c423232 rồi Resume | Legacy loopback6 frame/mask0x3F; SAFE_RNG/epoch0. Chỉ kiểm pipeline UART, không phải scheduler runtime |

Kiểm lại giá trị key qua symbol LB_START_KEY trong header nếu nhập ở Expressions;
CRC regression mode1: ghi g_usart2_fault_command=0x46490001 rồi Resume,
kiểm g_usart2_fault_status theo README_M3_2C (UFI_CRC, expected UFI_PASS).
không đặt một Bridge ID vào RAM mode0. Sau diagnostic, bỏ macro, Clean/Build và
tự flash mode0. Final artifacts agent build là mode0; mode1 artifacts lưu riêng
dưới build/m3_3b/diagnostic. Release cần chọn Release/Clean/Build và đổi cả
Application ELF sang Release; launch Debug hiện hữu không tự đổi executable.

## Cần Bridge thật và việc còn lại

- GRANT trên dây→Bridge→RF→Hand→REPORT/STOP về thật, Bridge ID reset, Hand reset,
  mất RF/UART và RF peer authentication không thể chứng minh bằng local loopback.
- Khi Bridge có HELLO thật, mode0 chỉ phát PROBE; có thể quan sát ticket/token,
  starts/completions và reports_staged. Mask36 vẫn giữ; không thử ARM/motion.
- Full neutral→ARM edge→RUN, ACK recovery và200 ms motion timeout qua link vật
  lý phải chờ atomic gate C và policy readiness thật. Không tự clear TRANSPORT.
- Cần đo worst-case loop, UART service/IRQ/PRIMASK, stack watermark, tải parser
  burst, timely-TC event ordering khi RX và deadline sát nhau. DWT cùng HSI và
  debugger không thay watchdog/wall clock. Gap7 ms vẫn là rủi ro mở.
- Chưa có motor/PWM/encoder/ESP-NOW/Bridge firmware hoặc chứng minh physical
  safety mới. Agent chưa flash hoặc thực hiện test board của bản M3.3B.
