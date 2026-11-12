# M3.3A — Điều tra DEADLINE và diagnostics V2

Ngày13/11/2026, Ubuntu. Chỉ điều tra M3.3A; không flash, commit, thay protocol
hoặc sửa PROJECT_STATUS.md. Kết quả lịch sử trước tác vụ ở RESULTS_M3_3A.md.

## Triệu chứng → kiểm tra → kết luận

Người dùng xác nhận hai boot có RNG init/epoch_result RT_OK, đọc3 words, seed
khác0, epoch0, time_faults16, timing_fault_events1, missed_deadlines1. Latest
run: max_safety_ms7, debug_attached1, active_faults20, UART/main vẫn chạy.
Số4 thuộc một lượt restart khác, không dùng thay số7 của lượt mới nhất.

| Kiểm tra | Kết quả / giới hạn |
| --- | --- |
| Cấu hình thật trong Debug ELF trước sửa | literal `{16000000,5,5,10,2,10}` khớp rt_default_config |
| rt_poll trong ELF trước sửa | nhánh `interval>5`, tăng missed rồi cập nhật max, gọi Safety và latch TIMEBASE khớp source |
| Compile lại hai source runtime trước sửa, đúng flags của managed Makefile | các section executable/constant của object mới khớp byte object Debug đã có |
| Layout DWARF trước sửa | rt_status96 B, public root144 B, enum ARM1 B; không dùng layout enum host4 B để đọc RAM target |
| Copy public status trong ELF cũ | gọi memcpy96 B; memcpy copy byte theo địa chỉ tăng; không có marker publication |
| Launch hiện hữu | cả `STM32_GPIO_Register Debug.launch` và `Debug (1).launch` chọn `Debug/STM32_GPIO_Register.elf` |
| Writers của max/missed | runtime core là owner; public được copy sau rt_poll. Không tìm thấy lệnh debugger/UART reset riêng các counter này |
| Flash đang chạy trên board | agent không đọc target; chưa chứng minh byte flash trùng local ELF. Cần compare-sections ở quy trình dưới |

SHA256 ELF Debug **trước sửa**:
`2804b52d747fc68784d4e8cb8e0003f8806a72e2d5981184028f3ba1e6da4907`.
Release trước sửa:
`cc772f4f10e8feb76c7258a55afa4984f5665478bd56e7dd48b83ac9d3692a14`.
Đây là fingerprint artifact local tại đầu tác vụ, không phải checksum board.

Với config mặc định và context hợp lệ, một rt_poll hoàn tất có missed>0 thì
max_safety_ms phải≥6 và không giảm sau đó. **4/1 không phải trạng thái hoàn tất
hợp lệ**. Core private cũ có cửa sổ giữa tăng missed và cập nhật max; Halt ngay
đó có thể thấy cặp tạm thời này trong private context. Public chỉ copy sau poll;
với memcpy tăng địa chỉ của Debug ELF cũ, max được ghi trước missed, nên không
quy cặp public4/1 lúc Halt ổn định cho thứ tự copy đó. Live Expressions có thể
hiển thị field cũ/mới lấy ở các lần đọc khác nhau. Nếu tái hiện public4/1 ở một
lần Halt ổn định, cần kiểm ELF/symbol/layout, đúng boot và tính toàn vẹn RAM;
chưa có bằng chứng kết luận memory corruption. Latest7/1 phù hợp source.

Fault path vẫn fail-safe: DEADLINE thêm TIMEBASE16 vào TRANSPORT4, invalidates
epoch về0. RT_OK/seed được giữ làm kết quả RNG lịch sử nếu đã thành công, không
phải quyền motion còn hiệu lực. M2 có thể giữ reason của latch transport đầu;
đọc fault_mask20/time_faults16 thay vì suy lỗi UART điện từ reason. Fault sticky
không dừng main/UART, nên việc UART còn chạy không mâu thuẫn evidence.

## Scheduler, tick, UART và debugger

rt_poll chụp clock tại đầu poll, kiểm delta/config/clock drift, tính interval
từ last_safety_tick. Nếu interval≥period thì chạy một scheduled Safety update,
đặt last_safety_tick=now; không catch-up. Nếu interval>deadline thì fault ngay.
Period/deadline vẫn **5/5 ms**. Trong M3.3A, application runtime tick giữ fault
qua sf_set_faults; full scheduler/command integration chưa thuộc milestone này.

HAL tick lượng tử1 ms: poll thấy tick4 rồi6 sẽ bỏ lỡ kỳ tick5 dù poll delta chỉ
2 ms. Period bằng deadline không có dự phòng trễ. Phase giữa hai sample tick
có thể làm chênh lệch thời gian thực và delta nguyên gần1 ms; giá trị7 không
đủ để kết luận chỉ do lượng tử hóa của một khoảng thực≤5 ms. Clock tolerance2
ms chỉ dùng so HAL/DWT trong cửa sổ10 ms, **không cộng vào deadline5 ms**.
HAL tick và DWT được đọc tuần tự, có thể straddle tick. DWT là đối chiếu
CPU-active cùng HSI, không phải đồng hồ wall-clock độc lập hoặc watchdog.

Một poll-entry gap gồm phần còn lại của rt_poll trước, publication diagnostics,
UART service, LED và IRQ/preemption. RNG word thứ3 còn gọi reset/bootstrap M2
trong poll; runtime init và UART init cũng nằm sau mốc clock đầu tiên. Các phần
này chưa có số đo board để chọn nguyên nhân. UART drain có budget hữu hạn128
byte, nhưng giới hạn byte không tự chứng minh giới hạn thời gian. Recovery
vẫn có HAL abort/init ở main; không thêm PRIMASK hoặc thay adapter trong tác vụ.
USART2 priority0 và SysTick15 giữ nguyên; RX traffic/preemption hoặc vùng mask
có thể ảnh hưởng service/tick, cần đối chiếu counters thay vì suy từ baud.

debug_attached1 chỉ chứng minh C_DEBUGEN được thấy ở sample, không chứng minh
đã Suspend/Step hoặc chính debugger gây gap. Suspend/Step, breakpoint, live
refresh và bus reads là yếu tố cần kiểm soát. Quan hệ DWT/HAL lúc halt/resume
không đủ làm phép đo wall-clock; không miễn timing check khi debugger attached.
Terminate phiên debug không tự chứng minh MCU đã reset; xác nhận reset thật.

## Thay đổi nhỏ đã áp dụng

1. Cập nhật last/max interval trước count missed ở source; giữ nguyên điều kiện
   deadline và mọi đường invalidation. Không đổi cadence hoặc fault recovery.
2. Core chụp `first_deadline` đúng lần đầu phát hiện DEADLINE, trước thay
   last_safety_tick và xử lý fault. Snapshot không bị lỗi sau/reinit ghi đè;
   context BSS mới sau reset mới xóa nó. `valid` được đặt sau điền fields.
3. Public status version2 có publish_seq odd/even và CMSIS DMB, main-only,
   không mask IRQ. Reader debugger nhận dữ liệu khi seq trước/sau bằng nhau và
   chẵn. Đây không phải API cho ISR/task C đọc struct đồng thời bằng volatile.
4. Đo DWT duration của rt_poll, HAL/DWT duration của UART main service. Khi lỗi
   đầu xảy ra, đóng băng work của poll/UART **trước lỗi** vào first_deadline_work.
   Không log/parse ở ISR; không ghi motor/clock/UART register mới.

Chưa chọn sửa lịch chạy theo một giả thuyết chưa đo. Nếu snapshot cho thấy một
service dài, correction tiếp theo là cắt/budget đúng service đó. Nếu chỉ có
poll nhỏ nhưng bỏ tick5, cân nhắc service Safety sớm hơn để có margin trong
hard deadline5 ms, rồi đo lại. Không tăng deadline hoặc tắt check để đạt PASS.

| File thay đổi trong tác vụ này | Mục đích |
| --- | --- |
| Core/Inc/runtime_foundation.h; Core/Src/runtime_foundation.c | snapshot, DWT anchor, thứ tự stats |
| Core/Inc/stm32_runtime.h; Core/Src/stm32_runtime.c | publication, build marker, work timing |
| Core/Src/main.c | bracket UART service trong USER CODE |
| tests/runtime/test_runtime.c; test_stm32_runtime.c | boundary/snapshot/wrap/combined-fault/platform tests |
| tests/runtime/Makefile; fake_hal/stm32f4xx_hal.h | chạy scenario deadline, DMB stub |
| tests/runtime/README.md; firmware/stm32_controller/README_M3_3A.md | hướng dẫn mới |
| firmware/stm32_controller/TIMING_INVESTIGATION_M3_3A.md | điều tra, actual results, procedure |

Core paths tương đối firmware/stm32_controller; các test filenames sau dấu `;`
trong cùng hàng dùng thư mục của file test đầu. Không ghi đè thay đổi M3.3A đã
có trước tác vụ. .cproject/language.settings do headless sinh metadata đã được
kiểm semantic rồi trả về đúng byte đầu tác vụ; không đổi build options.

## Actual build và host results

GCC host15.2.0, CubeIDE2.2.0, ARM GCC14.3.1. Lệnh thực từ repo root, mỗi lệnh
exit0; normal và sanitizer đều chạy:

```sh
make -C tests/protocol test sanitize
make -C tests/control test sanitize
make -C tests/stm32_app test sanitize
make -C tests/usart2 test sanitize
make -C tests/runtime test sanitize
```

| Runner | Normal + ASan/UBSan actual |
| --- | --- |
| M1 protocol | 17 tests,1344177 checks, PASS |
| M2 control | 24 tests,19108 checks, PASS |
| M3.1 app | 5 tests,140281 checks, PASS |
| USART2 transport / binding | 13/5 scenarios,5784/2534 checks, PASS |
| USART2 fault runner | 17 scenarios,9733 checks, PASS |
| USART2 negative abort/init/defer/drop/stale | 48/51/111/919/382 checks, PASS |
| Runtime/UART isolation | 18 checks, PASS |
| Runtime core | 13 tests,51118 checks, PASS |
| Platform ok/init/pll/tick/seed/timeout/fatal/deadline | 24/9/7/7/13/49/25/40 checks, PASS |
| Diagnostic mode1 platform | 11 checks, PASS |

Không có ASan/UBSan report trong các ca này. Không suy ra đã bao phủ mọi IRQ
interleaving hoặc chứng minh timing/hardware. Trích output thật:

```text
TRACE deadline boundary: 5ms accepted; 6/7ms latch TIMEBASE, epoch0; first snapshot immutable
RESULT: 13 runtime tests passed, 0 failed, 51118 checks
RESULT: 1 platform scenario deadline mode=0 passed, 0 failed, 40 checks
RESULT: 1 platform scenario ok mode=1 passed, 0 failed, 11 checks
```

Target commands thực (không generate, flash hoặc cài đặt):

```sh
/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration /tmp/wheelchair-m33a-timing.ay7MF1/configuration \
  -data /tmp/wheelchair-m33a-timing.ay7MF1/workspace \
  -import /home/kietnt/Projects/graduation-thesis-wheelchair/firmware/stm32_controller \
  -D STM32_UART_DIAGNOSTIC_MODE=1 -cleanBuild 'STM32_GPIO_Register/.*'

/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration /tmp/wheelchair-m33a-timing.ay7MF1/configuration \
  -data /tmp/wheelchair-m33a-timing.ay7MF1/workspace \
  -cleanBuild 'STM32_GPIO_Register/.*'
```

Debug/Release cả hai mode clean compile/link **0 errors,0 warnings**. Mode0
build cuối; Debug/Release hiện tại là runtime. Actual size (byte):

| Image | text | data | bss |
| --- | ---: | ---: | ---: |
| Runtime Debug | 34892 | 12 | 7936 |
| Runtime Release | 20224 | 12 | 7944 |
| Diagnostic Debug | 31460 | 12 | 7672 |
| Diagnostic Release | 18304 | 12 | 7672 |

Runtime so đầu tác vụ: text+720/+408 B, bss+184 B. Core context200→264 B,
public status144→264 B. Frame riêng .su: rt_poll168/64 B, runtime_step32/24 B,
note_uart24/16 B (Debug/Release); chưa đo stack watermark. Stack M2/bootstrap
lớn hơn vẫn giữ nguyên, xem RESULTS_M3_3A; không có bằng chứng stack corruption.
Diagnostics có overhead hữu hạn; poll duration không gồm publication sau nó,
UART duration không gồm publication note_uart. Cả hai gồm IRQ/preemption khi
CPU counter còn chạy; không đồng nghĩa pure CPU time của module hay WCET.

SHA256 ELF runtime **sau sửa**:

```text
Debug   a6c349d5224e08cf786a9aeaa632c05f25aa4bcfc6b695f7a9c24c5d4bc60539
Release 8c62789f24d844da67290c46dea4dd6ad16dafcd2c6e285be7ef1e51b53ea7d3
```

Local GDB đã kiểm marker `M3.3A_TIMING_V2`, layout và DMB trong ELF; không kết
nối target. Raw logs/GDB/manifests lưu trong tests/runtime/build/evidence/timing/
(gitignored). Chưa có board result cho image diagnostics V2.

## Build/flash/debug — người dùng thực hiện

1. Không nối motor/encoder/ESP32; giữ nguồn/SWD baseline. Runtime không cần
   PA2→PA3; nếu giữ jumper, ghi rõ wiring. Không gửi test-start UART mode1.
2. CubeIDE: chọn Debug, bỏ STM32_UART_DIAGNOSTIC_MODE=1, Project→Clean rồi Build.
   Đảm bảo linker dùng firmware/stm32_controller/Debug/STM32_GPIO_Register.elf.
   Lưu SHA256, diff/source và build output. Xóa breakpoint/watchpoint cũ;
   tắt Live Expressions/continuous refresh, SWV/trace và Peripheral refresh,
   đặc biệt không đọc RNG->DR. Giữ SWD/clock/IRQ như project hiện hữu.
3. Debug Configurations: kiểm C/C++ Application đúng ELF trên, dùng ST-LINK
   baseline. Người dùng tự Download/flash, system/hardware Reset rồi Resume
   liên tục2–3 giây từ main, không Step/Suspend ở RNG hoặc superloop. Terminate
   đơn thuần không thay một thao tác reset được xác nhận.
4. Halt một lần, đọc publication và snapshot dưới đây. Nếu seq lẻ, copy đang
   dở; xem call stack, chọn frame stm32_runtime_step hoặc
   stm32_runtime_note_uart và `finish` tới sau publisher rồi đọc lại. Không
   diễn giải max/missed riêng lẻ khi seq lẻ. Nếu first snapshot chưa xuất hiện
   trước Halt, lượt resume/finish này có thể tự tạo lỗi: đánh dấu contaminated,
   không dùng nó để quy lỗi tự nhiên; reset và đo lượt mới. Snapshot đã chụp
   trước Halt thì không bị các lỗi do resume sau đó ghi đè.
5. Khi đã Halt và seq chẵn, GDB Console (chỉ đọc flash/symbol):

   ```gdb
   info files
   compare-sections .isr_vector
   compare-sections .text
   compare-sections .rodata
   x/s g_stm32_runtime_build_tag
   set $seq_before = g_stm32_runtime_status.publish_seq
   p g_stm32_runtime_status
   p ($seq_before == g_stm32_runtime_status.publish_seq && ($seq_before & 1) == 0)
   ```

   Compare phải MATCH (hoặc reported equivalent); nếu backend không hỗ trợ,
   ghi NOT VERIFIED thay vì suy đã khớp. Không compare .data RAM đang thay đổi.
   Kiểm đúng local ELF bằng info files trước compare. Marker chỉ xác định revision
   diagnostics, không phải hash source/image độc nhất. Không ghi RAM status để
   clear/recover. Nếu kết quả cuối expression là0 thì đọc lại sau publish.
6. Ghi actual fields, seed, wiring, build fingerprint, có halt/refresh trước
   lỗi hay không, PA5/UART counters; reset thật và lặp5 lượt. Thử Release bằng
   chọn Release/Clean/Build và đổi cả C/C++ Application sang Release ELF;
   hai launch hiện có đều trỏ Debug, không giả định đổi build config là đủ.
   So hai build riêng, không lấy timing ở lượt có breakpoint làm nghiệm thu.

Expressions chính xác (`R` chỉ là viết tắt văn bản cho
`g_stm32_runtime_status`, không phải biến firmware):

| Expression sau `g_stm32_runtime_status.` | Expected / ý nghĩa |
| --- | --- |
| version, build_tag, mode, initialized, platform_fatal | 2, M3.3A_TIMING_V2,0,1,0 |
| publish_seq | cùng giá trị chẵn trước/sau đọc |
| runtime.first_deadline.valid | 0 nếu chưa có DEADLINE; 1 nếu đã chụp đầu tiên |
| runtime.first_deadline.fault_bits | 16 nếu chỉ DEADLINE; có thể OR DRIFT8 hoặc STALL4 cùng poll |
| runtime.first_deadline.safety_interval_ms | >5 khi valid1; không đặt sẵn expected actual7 |
| runtime.first_deadline.last_safety_tick_ms, now_ms | modulo difference bằng safety_interval_ms |
| runtime.first_deadline.poll_delta_ms, poll_delta_cycles | delta giữa hai poll-entry samples, không phải duration poll hiện tại |
| runtime.first_deadline.safety_delta_cycles, last_safety_cycles, now_cycles | modulo DWT difference từ scheduled sample trước (hoặc start nếu chưa chạy) |
| runtime.first_deadline.period_ms, deadline_ms | 5,5 |
| runtime.first_deadline.poll_number, safety_runs_before, words_read, debug_attached | phase/count đúng lúc lỗi, không cập nhật sau |
| first_deadline_work.last_poll_cycles, last_uart_ms, last_uart_cycles | service trước lỗi, frozen; /16000 để đổi cycles→ms danh định |
| first_deadline_work.max_poll_cycles, max_uart_ms, max_uart_cycles | max tới trước lỗi; không tự khẳng định max này gây lỗi |
| work | duration mới nhất/max tiếp tục cập nhật sau fault |
| runtime.missed_deadlines, max_safety_ms, time_faults | nếu DEADLINE đã có: missed≥1, max≥6, time_faults có bit16 |
| runtime.epoch_result, seed_material, active_epoch, fault_mask | RNG đã thành công rồi deadline: RT_OK, nonzero,0,20 (nếu không lỗi khác) |
| runtime.motor_disabled | 1 mọi lúc |

Đọc riêng `g_stm32_app_status.state`=5, `armed`=0, `reserved_grants`=0,
`motor_enabled`=0, `left_setpoint`=0, `right_setpoint`=0. Đồng thời lưu
`g_usart2_status` (struct toàn bộ), `g_usart2_test_diag.quiesce_last_ms`,
`g_usart2_test_diag.quiesce_max_ms` và `.quiesce_mask_violations`. Không yêu cầu
UART recovery counter tăng nếu không có lỗi UART thật.

Nếu safety_delta≈7 ms và poll/UART trước lỗi chiếm phần lớn thì khoanh đúng
service/preemption đó; nếu poll delta nhỏ mà interval6 thì xem cadence/phase.
Nếu HAL/DWT lệch lớn, xem masking/tick/debugger, vẫn giữ fail-safe. Snapshot
không tách IRQ khỏi service hoặc phát hiện điện/entropy/HSI chính xác. Cần
actual first snapshot trước khi chốt nguyên nhân và correction scheduler.
