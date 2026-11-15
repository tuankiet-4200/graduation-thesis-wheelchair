# M4.1 — RX Trace startup ordering correction

Source/host/build verification only. Chưa flash hoặc kiểm thử patch này trên
STM32. Không kết luận đã giải quyết GL_POST STARVATION hoặc RX_BACKLOG CANCEL.

## Thay đổi trong lượt này

- `Core/Src/main.c`: thêm include và `RBT_CALL(rbt_reset())` trước runtime init,
  trong USER CODE. Giữ nguyên CRLF và các Cube-generated initializations.
- `Core/Inc/rx_backlog_trace.h`, `Core/Src/rx_backlog_trace.c`: tách reset RAM
  khỏi binding. `rbt_reset()` không đọc clock/peripheral/transport/work context.
  `rbt_init()` chỉ bind pointers/port và bật trace, không xóa RAM hoặc gọi port.
- `Core/Src/stm32_uart2.c`: chỉ thêm comment giải thích late binding; điều kiện
  UART initialized/runtime mode/hooks hợp lệ giữ nguyên.
- `tests/rx_trace/test_trace.c`: reset mỗi simulated boot; ca startup kiểm reset
  frozen state, late binding không clear RAM/sample clock/HW, capture/freeze còn
  hoạt động. Canary trong vùng record chưa dùng phát hiện late bulk clearing.
- `tests/rx_trace/test_startup_order.py`, `tests/rx_trace/Makefile`: kiểm thứ tự
  của startup block thật trong main; chạy cùng test/sanitize. Đây là source
  ordering guard, không phải chạy main trên ARM hoặc đo startup latency.
- `tests/usart2/test_stm32_uart2.c`: actual binding với fake HAL kiểm early reset,
  UART init chưa bind trace, late bind giữ RAM và first-CANCEL capture hoạt động.
- `README_M4_1_RX_TRACE.md`, file results này: startup contract và evidence mới.

Trước: runtime/time anchors → UART init → hooks → trace reset + bind.

Sau: trace reset → runtime/time anchors → UART init → hooks → trace bind.

Không sửa `stm32_runtime.c`, `runtime_foundation.c`, Safety timestamps, RNG
algorithm/timeout, parser, GL, atomic commit, recovery hoặc Work Budget policy.
Cadence4/deadline5, quotas, starvation8ms, backlog10ms và motor inhibit giữ nguyên.
Không thêm PRIMASK section, runtime reset command hoặc tracing framework.

## Host verification thực chạy

Chạy từ repository root, cho từng suite trong danh sách dưới:

```sh
make -C tests/<suite> test sanitize
```

| Suite | Kết quả normal và ASan/UBSan |
|---|---|
| protocol | 17 tests / 1344177 checks PASS |
| control | 25 / 22132 PASS |
| stm32_app | 5 / 150304 PASS |
| runtime | 16 / 51676; admission8/273; platform scheduler/work/fault cases PASS |
| usart2 | UT16/16052, faults17/9915, binding/publication/negative cases PASS |
| grant_link | 27 / 92241 PASS |
| rx_commit | 27 / 9746 PASS |
| slicing | 7 / 3372 PASS |
| rx_trace | 8 / 5160 PASS; Python source-order guard PASS |
| bridge | 19 / 380; STM32 simulation3/35252 PASS |
| uart_profile | 8 scenarios / 48 checks PASS |

Actual UART trace binding: 27 checks PASS, normal và sanitizer. Fake USART type
không có DR field. Tất cả 11 make commands exit0; không sanitizer report.
ASan detect_leaks0/halt_on_error1, UBSan halt_on_error1 theo existing Makefiles.
Source-order guard cũng đã thử với snapshot main trước patch: phát hiện sai thứ
tự như mong đợi; đây là negative check có chủ đích, không phải regression FAIL.

## STM32 builds thực chạy

Existing STM32F407VETx project, HAL1.8.5, CubeIDE2.2.0, ARM GCC14.3.1.
Incremental build, không clean/regenerate project:

```sh
/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration /tmp/m4_1_slicing_6afs69a8/configuration \
  -data /tmp/m4_1_slicing_6afs69a8/workspace \
  -build 'STM32_GPIO_Register/.*'
```

| Config | Profile/trace/runtime | text/data/bss | Build |
|---|---|---|---|
| Debug O0 | 1/1/0 | 70356/1048/14864 | PASS, 0 errors/0 warnings |
| Release Os | 0/0/0 | 34628/16/10184 | PASS, 0 errors/0 warnings |
| Profile_O0 | 1/1/0 | 70356/1048/14864 | PASS, 0 errors/0 warnings |
| Profile_Os | 1/1/0 | 40452/1048/14864 | PASS, 0 errors/0 warnings |

Actual Profile_Os command có `-Os -DSTM32_UART_PROFILE=1
-DSTM32_UART_DIAGNOSTIC_MODE=0`. Trace mặc định bằng profiler trong shared header.
ELF disassembly xác nhận main gọi reset → runtime init → UART init → lấy hooks →
bind hooks. `rbt_reset()` chứa memset3996 byte; `rbt_init()` không có function call.
Trace status vẫn3996 byte, bss không tăng. Release compile-out, không có trace/reset
symbols; Release ELF SHA giữ nguyên so với task entry.

ELF cho người dùng tự nạp:
`Profile_Os/STM32_GPIO_Register_Profile_Os.elf`

SHA256: `77130aba8687c99d2fdf84c8a162914b87e620ba32d006667b687744acf97df6`.

Logs, target evidence/disassembly và continuation diff nằm trong ignored
`build/m4_1_rx_trace_startup/`. CubeIDE chỉ cập nhật env-hash cache của
language.settings.xml; đã trả lại đúng bytes tại task entry, không đổi settings.

## Một lượt hardware HELLO một chiều

Người dùng tự chọn ELF Profile_Os trên trong CubeIDE launch; không nạp nhầm ELF
cũ. Không motor. ESP32 GPIO17 TX → STM32 PA3 RX, GND chung; PA2 → GPIO16 vẫn ngắt.
Không nối PA2 với PA3 đồng thời. Giữ ESP32 phát HELLO, full reset STM32 và Run
liên tục, không stepping/breakpoint trong startup. Không clear fault/trace qua
Expressions. Suspend khi first CANCEL capture hoàn tất hoặc Work/TIMEBASE fault
xuất hiện trước; nếu chưa có lỗi, đọc sau khoảng 15 giây.

Expressions tối thiểu:

```text
g_stm32_runtime_status.runtime.rng_init
g_stm32_runtime_status.runtime.epoch_result
g_stm32_runtime_status.runtime.words_read
g_stm32_runtime_status.runtime.first_deadline
g_stm32_runtime_status.runtime.time_faults
g_stm32_work_status.first_fault
g_stm32_work_status.disabled
g_stm32_grant_status.rx_hello
g_stm32_rx_trace
g_stm32_app_status.motor_enabled
g_stm32_app_status.motor_output_inhibited
```

Expand trace.enabled/frozen/publish_seq/count/dropped/cancel/records và
first_frame_defer khi valid. Sau Suspend đọc sequence chẵn; nếu frozen0 thì trace
chưa phải first-CANCEL snapshot. Nếu Suspend trúng update có sequence lẻ, không
diễn giải payload là snapshot nhất quán.

Mục tiêu kiểm tra: epoch_result RT_OK, words_read3; không deadline trước Safety
service đầu; không Work fault mới; HELLO tăng và output luôn disabled/inhibited.
Đó là tiêu chí đo lại, chưa phải kết quả. Nếu CANCEL xảy ra, frozen1/cancel.valid1
phải giữ được trace để phân biệt starvation với missed clean observation.

## Giới hạn

Patch chỉ đưa chi phí trace reset ra trước time anchors. UART init và các startup
work khác vẫn giữ vị trí cũ; chưa chứng minh toàn bộ startup vừa trong deadline.
Trace hot-path overhead, GL_POST starvation, RX backlog và worst-case IRQ/PRIMASK
latency chưa được giải quyết/chứng minh bởi patch này. Không có ARM WCET,
hard-real-time guarantee hoặc hardware PASS mới. Không flash/commit/push hay sửa
PROJECT_STATUS.md.
