# HAND V2 — review readiness/communication, 15/12/2026

**Deployment exact pair PASS; readiness/communication acceptance chưa đóng.**
Review offline, không hardware access/flash/reset/build/commit/push. Không sửa
production firmware, classifier, deadlines hoặc manifest candidate đã chốt.

Evidence gốc dưới `hardware/hand_interactive_v2/responsiveness/`:
Hand `deploy_hand/flash_hand_hgy_qh8r`, STM32 `deploy_stm32/flash_drg_bjs1`,
readiness `capture_nc6w_8mp`, console `console_rphan0ag.log`, Hand raw `hand_a3fy6022`.
[Review machine-readable](evidence/B_LITE/HAND_INTERACTIVE_V2/readiness_review_20261215_01/review.json),
[inventory](evidence/B_LITE/HAND_INTERACTIVE_V2/readiness_review_20261215_01/input_inventory.json).

## Fault cuối: Monitor hoạt động đúng trong điều kiện operator báo

Operator xác nhận VM ngắt, ban đầu nhấn/giữ Neutral rồi có nghiêng sang hướng.
277 snapshot88 và276 companion29 khớp từng raw CLI/ACK;832 CLI đều exit0.
Snapshot fault cuối được lưu nhưng helper dừng trước callback companion, nên không
có companion thứ277; không suy diễn dữ liệu chưa đọc.

| Trường | Giá trị |
|---|---|
| Actual START |291383, command3 TURN_LEFT, generation1 |
| Targets RIGHT/LEFT |+30/−30 RPM |
| Cue MOTION |291410; là drive permit, không phải physical wheel motion |
| FIRST_FAULT / Monitor trip |291825, sau START442ms |
| First origin / stage |8=B2_MONITOR /4=B2_AT_MONITOR |
| First Monitor reason/status |1=MM_STARTUP_FAILURE /0 |
| Startup deadline |440ms, không bị đổi; evaluation quan sát sau threshold2ms |
| Encoder A/B, measured RPM |0/0 trong toàn bộ mẫu |
| Active PWM samples |±126 permille/CCR100; sau đó±198/CCR158 |
| STBY / PI khi active |1 / mask3 |
| Sau fault |authority/drive/STBY/CCR/PI0; hard Motor fault latched |

22 refresh tới trước fault; `comm_soft=44` không tăng trong đoạn motion. Proof
được lưu khi retirement có RX291814/beacon291786: tại trip ages11/39ms, còn fresh.
Mẫu active trước đó giữ cache incident cũ276811/276697, **không dùng cache cũ đó
để kết luận motion đã hết proof**. `stop_ms=0` nghĩa chưa có normal STOP timestamp;
fault timestamp291825 là timestamp quyết định bảo vệ, không đo physical STOP.

Zero encoder/startup failure được giải thích bởi directional request khi VM ngắt.
Giữ nguyên FAIL/INTERRUPTED: đây là actual induced Monitor fault, không phải Ctrl+C
hay tự động chứng minh regression. Không kết luận motor hỏng hoặc powered PASS.

## Tách incident, không đếm mọi soft counter thành một lần dừng mới

Capture span tick206508→292031;85.523 STM seconds. comm_soft32→44, resync33→45,
hard0; UART1336/parse1/overflow0 **không tăng**. UART/parse count là lịch sử trước
capture. Diagnostic accepted8767→12921/rejected150→207; rejected tổng không có
per-reason trace, không gán toàn bộ57 cho stale proof.

| Soft counter | Cause | comm_at | RX age | Proof age | Phân loại |
|---|---|---:|---:|---:|---|
|32|proof|205921|47|160|Đã xảy ra trước capture |
|33|residence|213210|22|97|RX queue vượt20ms |
|34|residence|215648|23|117|RX queue vượt20ms |
|35|residence|218380|22|117|RX queue vượt20ms |
|36|proof|219280|43|160|Expiry, không có wire STOP sau last accepted RX |
|37|proof|223696|54|160|Saved-proof expiry41ms sau Bridge STOP223655 |
|38|proof|227426|41|160|Saved-proof expiry29ms sau Bridge STOP227397 |
|39|residence|228001|10|120|RX queue vượt20ms |
|40|residence|229520|12|89|RX queue vượt20ms |
|41|proof|235054|53|160|Saved-proof expiry36ms sau Bridge STOP235018 |
|42|residence|244989|11|77|RX queue vượt20ms |
|43|residence|266750|11|74|RX queue vượt20ms |
|44|proof|276857|46|160|Expiry, không có wire STOP sau last accepted RX |

Như vậy12 soft events mới =7 residence +2 initiating proof expiry +3 saved-proof
cleanup sau STOP. `comm_interrupt` có guard `retired`: proof cũ hết hạn sau STOP
không retire unused session lần nữa. Các records37/38/41 không phải ba nguyên
nhân dừng mới và RX age ở đó thuộc proof đã lưu, không phải authority hiện tại.

Còn6 actual wire STOP nguồn2=Bridge:223655,227397,235018,251067,278950,282593;
`icr_stops`15→21. Không biết trigger chính xác từ tuple STOP: Bridge `safe_stop`
có thể do RF TX suspension/send error hoặc recoverable UART parser/line event.
Console không có UART_RECOVERY/FIRST_FAULT mới trong capture; không đủ loại trừ
parser hoặc xác nhận RF timeout. Không gán các STOP này cho dead-man operator.

## Vì sao RX gần đây mà proof hết hạn?

Có ba đồng hồ khác nhau: original STM beacon, central last accepted RX, và tuổi
IMU acquisition do Hand báo. Packet mới/IMU mới không làm beacon cũ trẻ lại.
Central nhận COMMAND khi đúng source/session/sequence và beacon age≤120ms; sau
đó vẫn giữ expiry tuyệt đối beacon+160ms và receive guard200ms, không dùng
`last_rx+160` thay cho beacon. Age40ms của sample không thay beacon deadline.

Với hai expiry khởi phát:

- Counter36: last accepted219237, beacon219120; admission age117ms, chỉ còn43ms.
- Counter44: last accepted276811, beacon276697; admission age114ms, chỉ còn46ms.

Proof phải đi STM STATUS→UART→Bridge→ESP-NOW→Hand→ESP-NOW→Bridge→UART→central.
Nguồn vẫn publish nhưng proof không tiến kịp thì packet tiếp theo có thể bị từ
chối ở admission120ms; raw RX không renew authority. Thay beacon bằng local now
hoặc kéo deadline sẽ che lỗi/fabricate proof, không được thực hiện.

## Nút thắt đã chứng minh và phần chưa định vị

1. **Central receive queue có byte chờ quá20ms**: cause4 là nhánh kiểm tra
   `now-entry.at>20`, khác framing error và khác một bước service gap>20. Tại các
   event này proof age77–120ms, nên residence là điều kiện thu hồi đầu tiên được ghi.
2. **Original-proof round trip thiếu headroom**, thể hiện admission114/117ms rồi
   không nhận proof phù hợp trước160ms. Chưa biết phần trễ chính ở UART STATUS,
   Bridge/RF status scheduling, Hand return hay central queue.
3. **Bridge cũng phát STOP**; không có trigger subtype/callback trace trong log
   hiện tại. Có thể cùng nguồn jitter với hai nhánh trên; không buộc chúng thành
   các root cause vật lý độc lập.

STM `ICR_UART_SLICE=64`, ring256, per-byte ISR timestamps; main loop không delay
cố định. Per-byte restrict/parse và bounded slices có thể giữ queue qua nhiều
bước. `service_max=17` là cực đại điểm đo hiện có từ previous post-guard tick tới
next pre-guard tick; không phải byte residence, ISR-off maximum hay đo CPU WCET.
Không có cause3 mới được ghi, nhưng17ms không chứng minh mọi byte được xử lý≤20ms.
Không có queue depth/oldest age/max-slice duration ở đúng incident để chọn sửa
drain/scheduling một cách có căn cứ.

UART115200/8N1,49-byte frame; counted RX khoảng2914B/s so với wire capacity11520B/s.
Không có bằng chứng line bandwidth saturation; average load thấp không loại trừ
burst/CPU queue latency. Build chọn HSI SYSCLK16MHz; không có CPU-load measurement
để tự kết luận overload hoặc đổi clock. Pins/baud/priority/budget giữ nguyên.

Bridge UART reader là single task, RX512/slice64, actual TX-completion gate,
STOP priority; HELLO100ms và HAND latest-report forwarding. STATUS central40ms,
Bridge RF40ms, Hand publication20ms và RF ownership50ms có thể cộng độ trễ theo
phase/jitter. Đã kiểm nguồn; đây là các vị trí có thể trễ, không phải phép đo từng
stage. Không có trace chứng minh dropped advancing STATUS, proof regression,
misbinding hay defect để sửa scheduling ngay.

Peer Hand/Bridge boot IDs không đổi trong276 companion; central sessions thay
theo retirement, không tự suy ra physical resets. Source/sample age là2–14ms ở
các incident samples; nó không đo toàn bộ proof path. Không fabricate clock bridge.

Hand raw mới có prefix rác nhưng40 pose rows đọc được: toàn bộ NEUTRAL/cal1/
need_neutral0/mapVERIFIED, raw/db released, q1/WAIT_PRESS/intent0. Calibration51
samples,0 restarts, spread2.95/RMS0.62/mean gyro1.92; chứng minh calibrated input
trong đoạn được log. Không phải đo initial cold-boot readiness latency và không
đồng bộ trực tiếp Hand uptime với central tick. Không cần tune classifier/baud.

## Capture có góp phần không?

Đang có3 SWD CLI mỗi sample, median wall time34.8ms/call; toàn bộ interval khoảng
306ms/sample. CLI wall time không phải thời gian CPU halt. Snapshot publication
bình thường10ms đã tồn tại cả khi không polling; companion chỉ frozen thêm theo
request. Hotplug/AHB traffic có thể ảnh hưởng service nhưng chưa đo được tác động.
32 soft events và service_max17 đã có ở mẫu đầu, trước polling capture này; điều
đó loại trừ capture này là nguồn duy nhất của lịch sử instability, không loại trừ
ảnh hưởng của tooling trước đó hay ảnh hưởng lên12 event mới.

Host span84.650s trong khi tick span85.523s (ratio khoảng1.0103), cộng acquisition
lag của snapshot. Không dùng một UTC offset cố định để ghép incident với một CLI
rồi tuyên bố nhân quả. Không có quiet control interval nên chưa quy lỗi cho SWD.

So với readiness/retest trước: soft/resync tăng nhưng UART/parser không tăng,
READY xen kẽ, peer/session recovery; đây là cùng triệu chứng availability. Chưa
được nâng historical cause từ snapshot88 thành cause mới nếu dữ liệu cũ không có.

## Kết luận và đúng một bước tiếp theo

Chưa đủ bằng chứng cho một production fix cụ thể. Không tăng deadline, bỏ guard,
đổi classifier, Hand/Bridge/STM firmware hoặc build. Candidate37524/771360 và
Bridge806384 giữ nguyên; V1/V2/rollback/evidence nguyên vẹn.

Chỉ thực hiện [một quiet-versus-polling comparison VM-OFF](B_LITE_HAND_V2_CAPTURE_INFLUENCE_RUNBOOK.md),
nút nhả/Neutral suốt, không directional gesture. Mục tiêu là kiểm observer effect
trước khi thêm profiling/flash hoặc sửa đúng stage. Chưa cho powered rehearsal
tiếp khi communication readiness chưa đạt. Không có new HAND hardware acceptance,
held natural-transition/recovery acceptance hay Voice hardware acceptance.

Offline review raw/hash PASS; diagnostic observer có3 synthetic tests PASS, không
gọi CLI thật. Không chạy broad regressions hoặc firmware build trong review.
