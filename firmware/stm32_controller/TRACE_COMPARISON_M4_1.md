# M4.1 — Controlled RX Trace ON/OFF comparison

Build/software verification PASS. Chưa flash, đo board hoặc kết luận RX Trace
là nguyên nhân timing fault. Không đề xuất functional fix từ build/host results.

## Cặp build và scope

Hai configurations mới clone nguyên Profile_Os trong project STM32_GPIO_Register:

| Config | Optimization | UART profiler | Runtime | RX backlog trace |
|---|---|---:|---:|---:|
| Profile_Os_Trace_ON | Os | 1 | 0 | 1 |
| Profile_Os_Trace_OFF | Os | 1 | 0 | 0 |

Both: DEBUG/g3, GNU11, Cortex-M4/Thumb, FPv4-SP-D16/hard-float, same source/include
entries, STM32F407VETx flash linker script, nano/nosys/static/gc-sections. Explicit
`STM32_UART_PROFILE=1`, `STM32_UART_DIAGNOSTIC_MODE=0` và trace define trên C/ASM/
C++ settings. Không có C++ source hiện tại. Chỉ RX Trace khác; UART DWT profiler
vẫn hoạt động ở cả hai, không phải so toàn bộ diagnostics ON/OFF.

Files thay đổi trong lượt này: `.cproject` (thêm2 configs và refresh entries),
`.settings/language.settings.xml` (providers mới), `.gitignore` (2 output dirs),
report này. Không đổi C/H, tests, .ioc, linker/startup, PROJECT_STATUS.md hoặc
4 configurations cũ. Cadence4/deadline5, Work status version2/quotas/starvation,
UART115200/PA2/PA3/IRQ, Grant/Epoch, atomic gate, recovery và motor inhibit giữ.

## Actual target build và equivalence checks

CubeIDE2.2.0, GNU Tools for STM32 14.3.rel1. Hai output dirs mới, không reuse
objects của Profile_Os hoặc của nhau; không cần clean các configs đang làm việc.

```sh
/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration /tmp/m4_1_slicing_6afs69a8/configuration \
  -data /tmp/m4_1_slicing_6afs69a8/workspace \
  -build 'STM32_GPIO_Register/Profile_Os_Trace_(ON|OFF)'
```

Both compile/link PASS, 0 errors/0 warnings. Actual commands có40 C units +1 ASM
mỗi config. Từng source compile command chỉ khác `STM32_RX_BACKLOG_TRACE=1/0`;
mọi C unit có Os, profile1/runtime0. Source sets/object order giống hệt; linker
arguments giống sau normalize output ELF/map names. Config XML cũng đã kiểm
clone equivalence với Profile_Os, chỉ khác names/IDs và explicit trace define.

| Artifact | text | data | bss |
|---|---:|---:|---:|
| ON | 40512 | 1048 | 14904 |
| OFF | 37544 | 1048 | 10368 |

ELFs (tương đối với thư mục stm32_controller):

```text
Profile_Os_Trace_ON/STM32_GPIO_Register_Profile_Os_Trace_ON.elf
SHA256 4a83286bb4e29e03cc52149abae2c9f4f06afc21776f842935bc319fb45112a3

Profile_Os_Trace_OFF/STM32_GPIO_Register_Profile_Os_Trace_OFF.elf
SHA256 38458a859e6c77bd5ae4cee75927dcc68d9909b3bcd637b5d00ac7917a9c4e6d
```

`arm-none-eabi-nm/objdump/size` đã kiểm:

- ON có19 RX trace/capture symbols và31 call/branch sites tới các hàm đó.
- OFF không có rbt_* / g_stm32_rx_trace / trace_stamp / trace_hardware symbols
  hoặc disassembled call sites. rx_backlog_trace.o có text/data/bss=0/0/0.
  Existing `RBT_CALL` compile-out, không chỉ tắt publication hoặc ẩn RAM.
- `g_uart_profile` tồn tại cả hai, size1032B, ELF initializer version1 và records
  zero. Đây là kiểm ELF image, không phải đọc RAM board.
- ON flash-load binary giống từng byte với Profile_Os tại task entry. ELF hash
  khác do config/debug metadata; không dùng hash ELF để suy ra code speed.

Source hashes/commands/logs/nm/disassembly/evidence và host matrix được lưu trong
ignored `build/m4_1_trace_comparison/`. IDE chỉ đổi env-hash cache khi build;
đã trả về đúng intentional settings với2 providers mới và giữ4 providers cũ.

## Actual host regression

Đã chạy `make -C tests/<suite> test sanitize` cho cả11 suites: protocol, control,
stm32_app, runtime, usart2, grant_link, rx_commit, slicing, rx_trace, bridge,
uart_profile. All exit0, không ASan/UBSan report. Ví dụ current results:

- M1 17 tests; M2 25; M3.1 app5; GL27; atomic RX27.
- POST policy15 cases /8900 checks trace0, /9285 trace1; RX trace8/5162.
- Runtime16; UT16 và fault17; Bridge19 + STM32 simulation3; profiler8 PASS.

Chạy thêm matrix actual platform/runtime và UART binding với UART profiler1 ở
cả hai, explicit RX Trace0/1, không sửa source/Makefiles. Lấy compile recipes từ
`make -n -B build/test_platform_profile[_sanitize]` trong tests/runtime và
`make -n -B build/test_stm32_uart2_profile[_sanitize]` trong tests/usart2; đổi
output ra file riêng và thêm uniform trace define. Normal effective Os; sanitizer
giữ O1/address+undefined/fno-sanitize-recover, detect_leaks0/halt1, UBSan halt1.

8 host builds,42 run invocations đều PASS: profile-deadline, scheduler, work
binding, deadline, timeout, seed-error, fatal, scheduler-jitter; UART binding và
grant-runtime cho cả hai; trace-freeze thêm riêng ON. Capture-only tests không
áp dụng cho compile-out OFF. Full compiler argv/outputs trong profile-matrix.json.
Host fake clocks/HAL không phải ARM timing, IRQ measurements hoặc hardware PASS.

## Flash đúng variant — người dùng thực hiện

1. Refresh/reopen project để thấy2 configurations. Không đổi source giữa các run.
   Chọn Profile_Os_Trace_ON hoặc OFF; build nếu cần và xác minh lại hash của ELF
   vừa build. Không nạp nhầm Profile_Os cũ hoặc Release.
2. Duplicate launch ST-LINK đã hoạt động thành Trace_ON và Trace_OFF. Main →
   C/C++ Application trỏ đúng ELF tương ứng ở trên; build configuration phải
   khớp. Load image và symbols cùng ELF, không giữ image/symbol của variant kia.
   Nếu dùng ELF đã hash, tránh launch tự rebuild config khác.
3. Giữ nguyên SWD, reset/debug settings, dây và nguồn đã kiểm. Người dùng bấm
   Debug để download/verify; Codex không flash. Không dùng địa chỉ RAM cũ: OFF
   có memory layout khác, phải reload đúng symbols. Build tag chung vẫn
   M4.1_UART_SLICING_EXPERIMENT_V1, không phân biệt variants.

## Controlled board procedure — cùng30 giây mỗi run

- Không motor. ESP32 GPIO17 TX → STM32 PA3 RX, GND chung. PA2 → GPIO16 vẫn ngắt;
  không PA2–PA3 loopback. Giữ firmware ESP32, HELLO100ms, nguồn/cáp giống nhau.
- ESP32 chạy ổn định trước STM32 mỗi run; reset riêng STM32. Không power/reset
  ESP32 giữa variants trừ khi làm giống nhau cho toàn bộ series. UART arrival
  phase chưa đồng bộ tuyệt đối; ghi first_hello timestamp để nhận biết khác biệt.
- Disable breakpoints/stepping và Live Expressions/continuous refresh ở cả hai.
  Full reset STM32 → Run liên tục30s từ Resume → Suspend một lần để đọc. Không
  dừng sớm khi có fault: first snapshots đã giữ, cần cùng observation duration.
  Ghi runtime.elapsed_ms thực tế; fault vẫn phải latch và motor inhibit, không
  clear fault/counters/trace bằng debugger. Giữ debug_attached giống nhau.
- Ít nhất4 runs theo ON → OFF → OFF → ON (ABBA), mỗi run reset mới, cùng30s.
  Một cặp PASS/FAIL đơn lẻ chưa phân biệt hết UART phase, IRQ và debugger effects.
- Nếu Suspend trúng publish_seq lẻ, không diễn giải payload là coherent snapshot;
  ghi nhận, Resume rồi Suspend lại và ghi elapsed thực tế mới. Không ghi RAM
  để ép sequence hoặc xóa lỗi. Frozen first snapshots vẫn là dữ liệu ưu tiên.

Common Expressions — dùng được cả ON và OFF:

```text
g_stm32_runtime_status.runtime.elapsed_ms
g_stm32_runtime_status.runtime.debug_attached
g_stm32_runtime_status.runtime.epoch_result
g_stm32_runtime_status.runtime.missed_deadlines
g_stm32_runtime_status.runtime.time_faults
g_stm32_runtime_status.runtime.first_deadline
g_stm32_runtime_status.first_deadline_work
g_stm32_runtime_status.scheduler.service
g_stm32_work_status.first_fault
g_stm32_work_status.disabled
g_stm32_work_status.phase[9]
g_stm32_work_status.phase[13]
g_stm32_work_status.phase[14]
g_uart_profile.first_deadline
g_uart_profile.first_hello
g_uart_profile.first_fe
g_uart_profile.first_recovery
*g_usart2_status.native_counters
*g_usart2_status.native_slice
g_stm32_grant_status.rx_hello
g_stm32_app_status.motor_enabled
g_stm32_app_status.motor_output_inhibited
```

Các native pointers chỉ dereference sau initialized; published rx_hello/status
có thể là publication gần nhất trước Work fault. first_deadline_work/UART frozen
có thể mô tả UART step trước đó, không tự chứng minh step gây lỗi; kiểm valid/
previous_uart_valid và timestamps. Cả hai phải giữ motor0/inhibited1.
Chỉ ON có g_stm32_rx_trace; OFF không có symbol này, không thêm nó vào common
watch list. RX trace frozen0 không phải tiêu chí timing PASS/FAIL.

Mỗi run ghi: variant+SHA, elapsed, first_hello.at, first_fault (phase/reason/time/
age/elapsed/unit), first_deadline (HAL interval/DWT delta), missed/time_faults,
service.max_interval_cycles/over_max_cycles, HAL errors/recoveries và HELLO count.
Latest hardware phase9 = WB_APP_PUBLISH, reason2 = WB_INTERVAL. Đây là nơi phát
hiện age>deadline; snapshot hiện có chưa chứng minh publisher gây ra gap.

## Cách kết luận sau khi có số đo

ON lặp lại fault nhưng OFF không fault trong các runs tương đương sẽ hỗ trợ
RX Trace góp phần vào vấn đề, chưa chứng minh nó là nguyên nhân duy nhất.
Cả hai fault không loại trừ ảnh hưởng của RX Trace hoặc UART profiler chung.
Cả hai PASS chỉ có nghĩa chưa tái hiện trong observation window này.
Khác biệt layout/text/bss là hệ quả hợp lệ của compile-out; không trừ hai maxima
độc lập thành exclusive CPU overhead hoặc WCET. Không suy hard-real-time guarantee.
Chỉ chọn functional/policy correction sau khi xem board evidence mới.

Không flash, commit/push, đổi policy/scheduler/thresholds hoặc PROJECT_STATUS.md.
