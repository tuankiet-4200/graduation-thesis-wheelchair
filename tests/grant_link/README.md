# M3.3B deterministic host integration

Từ repo root: `make -C tests/grant_link test sanitize`.
GCC strict C11/Werror, fake clock/UART, gọi M1/M2/UT/grant_link thật. Không có
HAL, board measurement, allocation hoặc production peer simulator.

18 ca có oracle literal: enqueue0/START1/TC4, start tiếp22; một HELLO và Hand
im tới220 ms tạo11 PROBE theo chuỗi1+21*k trong fixture, tối đa4 ISSUED; TTL
79/80, drain9/10, BUSY/queue20, STOP cả hai thứ tự, duplicate, wire/token sai,
raw receive trước/equal/sau TC, overflow +8 error cycles, backlog/gap, binding
đổi, reset/new seed, callbacks cũ, tick wrap và GRANT loopback bị ingress reject.
Mỗi bước assert output0, state FAULT_LATCHED, GUARD+TRANSPORT active và không có
armed freshness. Từ C, safe/no-op commit được phép; authority vẫn bị chặn. Dùng
sf_current để inspect bank authoritative. Không tạo ARMED/MOVING trong runner B.

Audit C bổ sung error ISR ngay trên gate unlock: GL health phải nhận fault trước
offer, repair giữ sticky counters/latch, và UART ready không thay HELLO mới.

Fake peer chỉ là dữ liệu test. Eligible REPORT bị discard, không consume/bind
Hand hoặc cập nhật watermark; cross-batch candidate có thể lại staging tới
TTL. Đây không phải kiểm nghiệm atomic gate hoặc full command acceptance.

`tests/runtime` thêm ca ghép foundation/app/UT, kiểm một cadence5 ms, metric
motor_disabled vẫn1 khi reserved_grants1 và first-fault gap7 giữ epoch0.
`tests/usart2` thêm `test_stm32_uart2 --grant-runtime`, thực thi binding/callback
production với HAL stub. Xem [API/procedure](../../firmware/stm32_controller/README_M3_3B.md)
và [actual results](../../firmware/stm32_controller/RESULTS_M3_3B.md).
