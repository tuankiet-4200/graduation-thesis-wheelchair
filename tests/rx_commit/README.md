# M3.3C isolated atomic RX tests

`make -C tests/rx_commit test sanitize`, GCC strict C11/Werror + ASan/UBSan.
Actual M1/M2/UT/RC source, fake UART/clock, seed0x1234, trusted mock Bridge0xb001
và Hand0xa001 chỉ trong fixture. Không có production peer simulator.

27 ca kiểm: positive neutral/ARM/RUN, STOP cả wire orders và sau prepare/slice
128 byte, error/overflow, recovered generation, TTL79/80, armed199/200,
REPORT trước/equal/sau TC, replay/epoch/seq/token, CRC/source/ingress, reset,
critical ISR/pending, post-cut same-tick STOP, unconfigured/nested mask,
SysTick retry/fault/regression, queued TC, late SysTick, external fault,
TX/backlog10, ACK79/80, continuous CRC traffic, latch/re-arm, tick/DWT wrap và
API lease. Mỗi bước assert backend output/history0 kể cả M2 state MOVING.

Continuation audit thêm UART error đúng trên commit unlock (accepted ở C1,
output vẫn inhibit trước khi main propagate fault) và finish sau một sự kiện
hạn chế. Ca sau kiểm bank swap, finish đọc current core và không replay trial
hoặc ghi output lần nữa khi gọi finish lặp.

Trước/final cut có input mới thì reject. Arrival trên unlock xảy ra sau
linearization nên thuộc cut mới; parse STOP ở cùng HAL tick sau đó vẫn force
safe. Không thể dùng một tick integer để coi mọi event tương lai là cùng batch.

Timing oracle độc lập: fake lock2 cycles, mỗi clock callback3, unlock2. Hai
clock reads cho body6/bracket10; model không tính instruction ARM hoặc WCET.
Callback frame và output/history không được thực thi trong producer lock.
Race injection trong mask chỉ đặt hardware-pending; ISR producer chạy khi
unlock. Fake callbacks không được coi là true peripheral/ESP32 test.

[Design và procedure](../../firmware/stm32_controller/README_M3_3C.md),
[actual results](../../firmware/stm32_controller/RESULTS_M3_3C.md).
