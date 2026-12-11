# M4.1 — Host Bridge and actual STM32 path

Từ repo root: `make -C tests/bridge test sanitize`.
GCC C11/Werror; ASan/UBSan. Không cần ESP-IDF, HAL, ESP32/STM32 board hoặc
serial port. Build trực tiếp M1 hiện hữu, không fork codec.

`test_bridge.c`: 19 ca với boot ID/clock/FIFO giả. HELLO đối chiếu literal
raw/UART Revision2; CRC/COBS/length/version/source/schema/ingress, zero/wrong ID,
split mọi vị trí, gap9/10, nhiều frame/budget128, oversize/noise, ring overflow,
new boot ID, no peer/silence, duplicate/reorder, epoch/seq/tick wrap, queue
coalescing, partial/busy/error/timeout/late completion, quarantine và arguments.

`test_link.c`: 3 kịch bản ghép Bridge core với **source STM32 thật**:
UART transport → M1 parser → grant_link → rc_receive/prepare/commit → M2/Grant
Engine → UT START/TC → Bridge M1 parser. Không trực tiếp gán hello_seen/binding,
không synthetic REPORT/Hand. Pending hardware giả phải ngăn offer tới cut sạch.
HELLO lặp, Bridge reset, STM32 reset, disconnect/reconnect giữ mask36, inhibit1,
armed/neutral/watermark/output0. Giả lập thời gian trên dây3 ms; không là đo baud,
IRQ latency, RNG entropy, actual HAL/IDF driver hoặc physical communication.

Expected vector/counters/timeline được viết trước, không sinh từ output test.
Log và kết quả thực trong
[RESULTS_M4_1](../../firmware/esp32_bridge/RESULTS_M4_1.md).
