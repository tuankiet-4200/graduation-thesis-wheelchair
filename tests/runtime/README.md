# M3.3A host tests

Hiện runner có14 ca core: giữ13 ca M3.3A và thêm ca ghép M3.3B foundation/app/UT.
API platform vẫn chạy cả mode0/mode1; marker hiện tại M3.3C_ATOMIC_INHIBIT_V1.
Platform clock-gate tests thực thi code production với fake CMSIS: chưa init,
config/DWT lỗi và Safety quá5 ms đều FAULT; SCB tick pending chỉ RETRY. Không
biến lời gọi read-only này thành first-deadline event giả.

Từ repo root: `make -C tests/runtime test sanitize` (GCC + Make trên Ubuntu).
Makefile strict C11/Wall/Wextra/Wpedantic/Wconversion/Wshadow/Werror, ASan/UBSan,
không cần cài test framework. Output và binary nằm trong `build/` gitignored.

`test_runtime` dùng fake HAL-ms và CPU-cycle clock, fake RNG OK/BUSY/ERROR,
nhưng gọi app/M2 thật. Expected seed literal, epoch seed+1 do M2 transport latch,
5 ms cadence, 9/10 ms boundary, wrap/regression/stall/drift, no catch-up,
reinitialization, faults và outputs được assert độc lập, không sinh oracle từ
implementation output. Giả lập MCU reset dùng context mới và words mới; không
chứng minh entropy/uniqueness trên board.

Timing V2 thêm oracle literal biên5/6/7 ms, poll4→6, snapshot đầu tiên bất biến,
tick/DWT wrap và lỗi DRIFT+DEADLINE đồng thời. `test_platform deadline` gọi
production binding, mô phỏng poll37 cycles và UART3 ms/48000 cycles; kiểm
publication chẵn, work trước lỗi được đóng băng, epoch0/faultmask20. Đây là
fake timing deterministic, không phải latency đo board. Các runner này đều
được chạy cả normal và ASan/UBSan. Xem
[điều tra và actual output](../../firmware/stm32_controller/TIMING_INVESTIGATION_M3_3A.md).

`test_platform` compile **stm32_runtime.c production** với fake HAL/CMSIS RAM
registers và RNG init stub. Các invocation init-error/pll-error/tick-error/
seed-error/timeout kiểm guard binding và lỗi. `test_platform_diag` compile cùng
source với `STM32_UART_DIAGNOSTIC_MODE=1`, kiểm không init/read RNG kể cả gọi init
lại. Không thực thi HAL ST hoặc mô hình hóa RNG analog/IRQ/wire timing thật.

UART tests thêm `--runtime-guard`: lệnh FI/loopback bị từ chối trước start khi
app đã ở runtime. Legacy M3.1/M3.2 vẫn chạy nguyên safe hold riêng biệt. Xem
[thiết kế/procedure](../../firmware/stm32_controller/README_M3_3A.md) và
[actual results](../../firmware/stm32_controller/RESULTS_M3_3A.md).
