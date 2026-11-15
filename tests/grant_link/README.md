# M3.3B deterministic host integration

Từ repo root: `make -C tests/grant_link test sanitize`.
GCC strict C11/Werror, fake clock/UART, gọi M1/M2/UT/grant_link thật. Không có
HAL, board measurement, allocation hoặc production peer simulator.

21 ca có oracle literal: enqueue0/START1/TC4, start tiếp22; một HELLO và Hand
im tới220 ms tạo11 PROBE theo chuỗi1+21*k trong fixture, tối đa4 ISSUED; TTL
79/80, drain9/10, BUSY/queue20, STOP cả hai thứ tự, duplicate, wire/token sai,
raw receive trước/equal/sau TC, overflow +8 error cycles, backlog/gap, binding
đổi, reset/new seed, callbacks cũ, tick wrap và GRANT loopback bị ingress reject.
Mỗi bước assert output0, state FAULT_LATCHED, GUARD+TRANSPORT active và không có
armed freshness. Từ C, safe/no-op commit được phép; authority vẫn bị chặn. Dùng
sf_current để inspect bank authoritative. Không tạo ARMED/MOVING trong runner B.

Audit C bổ sung error ISR ngay trên gate unlock: GL health phải nhận fault trước
offer, repair giữ sticky counters/latch, và UART ready không thay HELLO mới.

M4.1 recovery audit thêm3 ca: một FE + TIMEBASE latch không lặp recovery khi
RX sạch; clock RETRY không phải backlog UART; RX pending mới sau một transaction
time-fault cũ phải có timer9/10 ms riêng, gồm wrap. Trước fix, ca đầu tái hiện
HAL1/recovery30 sau40 ms; sau fix HAL1/recovery1, backlog requests0. M2 blocked,
fault latch/epoch0 và output inhibit giữ nguyên. Xem
[debug report](../../firmware/stm32_controller/DEBUG_M4_1_RECOVERY_STORM.md).

Fake peer chỉ là dữ liệu test. Eligible REPORT bị discard, không consume/bind
Hand hoặc cập nhật watermark; cross-batch candidate có thể lại staging tới
TTL. Đây không phải kiểm nghiệm atomic gate hoặc full command acceptance.

`tests/runtime` thêm ca ghép foundation/app/UT, kiểm một cadence5 ms, metric
motor_disabled vẫn1 khi reserved_grants1 và first-fault gap7 giữ epoch0.
`tests/usart2` thêm `test_stm32_uart2 --grant-runtime`, thực thi binding/callback
production với HAL stub. Xem [API/procedure](../../firmware/stm32_controller/README_M3_3B.md)
và [actual results](../../firmware/stm32_controller/RESULTS_M3_3B.md).

## M4.1 — Deferred GL_POST scheduling

`test_post_schedule.c` dùng fixture GL/UT/M2 và `wb_begin/end` thật với chi phí
injected. Source trước fix tái hiện POST DEFER96/100 → STARVATION104, Safety
releases93/97/101, không pending tick hoặc unit overrun. Fix thử POST sớm ở lượt
sau chỉ khi `ut_idle()`; không giữ raw pointer, RX certificate hoặc prepared bank.
RX/peripheral pending, active/queued/terminal TX và faults giữ đường UT bình thường.
POST và atomic gate vẫn kiểm tra dữ liệu mới; idle không cấp quyền motion.

Make test/sanitize chạy thêm8 ca với RX trace0 và1 (profiler target không chạy
trong portable runner này): prefix liveness/fairness, admission boundary17000,
pending tick/control due, HELLO atomic close, STOP/pending RX, fault/generation,
TX timeout/stale callback, IRQ sau idle và starvation8ms vẫn fail closed.
Đây là synthetic timing, không ARM WCET hoặc kết quả hardware.
Xem [results mới](../../firmware/stm32_controller/RESULTS_M4_1_GL_POST.md).

## M4.1 — Closure POST và Maintenance POST

Runner hiện có15 scheduling/policy cases với RX trace0/1. Phase13 chỉ dùng khi
`batch_open || blocked`; phase14 là maintenance, cùng quota12000 và reservation
17000, chỉ miễn STARVATION. Budget/clock/interval/elapsed checks giữ nguyên.
Maintenance có wait riêng, không xóa/refresh wait13. Chuỗi maintenance0..8 rồi
closure12 phải fault20 nếu vẫn bị defer. Closure chỉ chuyển thành maintenance
sau khi M2 closure thực sự hoàn tất; POST ALLOW/CLOSE DEFER vẫn mandatory và
CLOSE starvation8ms vẫn latch TIMEBASE/epoch0. RX progress/YIELD không reset wait.

Regression chính: TX START2, maintenance DEFER3/7/11 khi TX age9<10 không được
phát sinh Work fault; TC11 drain12 vẫn hợp lệ. Đây là injected schedule với real
GL/UT/M2/budget code, không measured ARM timing. Tests thêm mỗi nhánh batch/blocked,
maintenance overrun14001 vẫn fault (quota12000 + IRQ2000), và giữ toàn bộ ca cũ.
Target binding tests kiểm status version2, IDs13/14 và cùng quota/reservation.
Chi tiết/ELF mới: [classification results](../../firmware/stm32_controller/RESULTS_M4_1_POST_CLASSIFICATION.md).
