# Host tests M3.2B

M3.2C mở rộng cùng Makefile: `test_uart_faults` chạy 13 debugger case qua binding
production/fake HAL, thêm guard/repeated run/live-clock deadline và 5 executable
invocation âm (`--abort-fail`, `--init-fail`, `--abort-defer`, `--drop-echo`,
`--stale-probe`). Mọi lượt kiểm trạng thái M3.1 SAFE_RNG/epoch0/mock disabled.
Fake HAL assert abort/reset/init chạy PRIMASK=0, USART2 IRQ bị mask, và chỉ
unmask khi core đã flush/rearm. Core fake-port test cũng đổi assert quiesce
sang ngoài lock. Không thực thi driver HAL hoặc đo wire timing thật trên host.
Lệnh test/sanitize dưới chạy cả M3.2B hồi quy và M3.2C. Xem
[quy trình M3.2C](../../firmware/stm32_controller/README_M3_2C.md) và
[kết quả](../../firmware/stm32_controller/RESULTS_M3_2C.md).

Chạy từ repository root trên Ubuntu có GCC và GNU Make:

```sh
make -C tests/usart2 test
make -C tests/usart2 sanitize
```

`test_uart_transport` compile **core và loopback production** với fake port:
clock, lock, HAL OK/BUSY/ERROR, quiesce pending và pending RX có thể điều khiển.
Assertions đặc tả độc lập: biên 9/10 và 19/20 ms, wrap tick/cursor, credit event,
active buffer bất biến, late ID không retire TX mới, abort chưa xác nhận không
giải phóng buffer, stream fault sticky, parse ngoài lock/ISR, budget 128,
truncated/CRC/oversize/COBS/gap/resync. Sáu raw/UART vector lấy từ literal
`tests/protocol/reference_vectors.h`, đối chiếu với literal loopback production;
không dùng output encoder để tự đặt expected.

`test_stm32_uart2` compile **binding HAL production + stm32_app + M1/M2** với
header fake HAL chỉ trong include path host. Kiểm guard cấu hình/no DMA, RX
ngay khi mở PRIMASK lúc init, IT callback ownership, loopback tắt mặc định,
6 fixture, ErrorCode trước rearm, abort/reset/clear IRQ/restart, cancel,
rearm BUSY, abort mất callback và M2 vẫn SAFE_RNG trong mọi lượt step. Stub
không thực thi driver HAL thật và không mô hình hóa register/wire/IRQ latency.

Makefile dùng C11, `-Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror`.
Sanitizer bật AddressSanitizer/UndefinedBehaviorSanitizer, dừng ở lỗi đầu;
không kiểm leak vì firmware không allocation. Log TRACE là sự kiện mô phỏng,
không phải số đo board. Xem kết quả thực tại
[RESULTS_M3_2B.md](../../firmware/stm32_controller/RESULTS_M3_2B.md), API và bài
test board tại [README_M3_2B.md](../../firmware/stm32_controller/README_M3_2B.md).

Các binary/log ở `build/` bị gitignore; không cần package hay cài test runner
ngoài GCC/Make. Test runner C trả exit status khác 0 ngay khi assertion sai.
