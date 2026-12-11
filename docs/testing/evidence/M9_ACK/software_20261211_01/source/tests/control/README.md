# M2 — Grant/Epoch Engine, Command Manager, Safety FSM, Mock Motor

Triển khai C11 thuần theo Task 01 Revision 2, `PROTOCOL_DESIGN.md` §4–5,
`SAFETY_STATE_MACHINE.md` §1–3 và phạm vi M2 của `INTEGRATION_TEST_PLAN.md`.
Đã đọc `AGENTS.md`, `PROJECT_STATUS.md` trước khi triển khai. Trạng thái repo
vẫn ghi next task M1; yêu cầu M2 mới nhất của người dùng cho phép công việc
này và xác nhận M1 đã được review độc lập. Không tự cập nhật trạng thái dự án
hoặc đổi nhãn phê duyệt của tài liệu gốc.

## Build và test

Từ thư mục gốc repository, dùng GCC/GNU Make đã cài, không cài thêm package:

```sh
make -C tests/control test
make -C tests/control sanitize
make -C tests/protocol test
```

Runner C tự chứa, trả exit code khác 0 ở assertion đầu tiên thất bại. Cờ build
gồm `-std=c11 -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror`.
Bản sanitizer bật AddressSanitizer và UndefinedBehaviorSanitizer, dừng ngay
khi phát hiện lỗi; không bật leak detector vì không có heap trong thư viện.
`build/` đã được ignore bởi cấu hình repository hiện có.

Đầu vào là fake clock, seed/boot ID cố định và các sự kiện START/TC/FAIL được
tiêm tường minh. Không dùng đồng hồ host, RNG hệ điều hành hoặc thiết bị.
Expected state/output/deadline được ghi bằng literal trong test, lấy từ các
bảng Revision 2; không tạo golden file từ output của implementation.
`TRACE` in state/epoch/watermark/anchor/output/reason thực tế. `OUTPUT` in
mọi lần ghi Mock Motor trong ca recovery. Ring cũng được kiểm để phát hiện
transient enable ở các batch chỉ được phép safe.

## Module và API

| Tệp trong `firmware/common/control/` | Trách nhiệm |
| --- | --- |
| `grant_engine.h/.c` | 4 ISSUED + 1 CREATED, lifecycle, epoch/seq/generation, cadence, TX ownership/TC, expiry/consume/revoke |
| `command_manager.h/.c` | Bridge/TX binding, eligibility theo phase/grant/watermark, consume một lần, các mốc neutral/armed |
| `safety_fsm.h/.c` | Sáu state, fault/deadline/STOP/reset, staging, local ACK, prepare/commit RX gate |
| `mock_motor.h/.c` | Setpoint logic, enable, reason và ring 128 bản ghi output, không có quyền truy cập thiết bị |

Tất cả object do caller cấp vùng nhớ tĩnh/stack. Không heap, VLA, HAL, ESP-IDF,
OS hoặc callback phần cứng. Không thay đổi bất kỳ tệp M1 hoặc wire format nào.
Các field public phục vụ cấp phát tĩnh/quan sát; application không được tự sửa.
Test được phép inject counters gần ngưỡng cạn để không cần chạy hàng tỷ bước.

### Grant Engine

- `ge_init(seed, generation_base)`: seed khác 0; epoch đầu là seed. `ge_revoke`
  tăng modulo uint64, bỏ 0, giữ tổng epoch trong một boot dưới 2^32. Khi cạn,
  epoch bị vô hiệu (0), cần reset. Không tự sinh seed thay thế.
- `ge_offer`: tạo GRANT và token `(epoch, seq, generation)`. Seq modulo uint32,
  kể cả token hủy/lỗi cũng đã được reserve. Trả `GE_SEQUENCE_LIMIT` trước khi
  reserve đạt 2^31. `GE_OK` mới được dùng output; các lỗi không cấp token.
- Cadence create và khoảng TX start tối thiểu đều 20 ms, không catch-up. Một
  CREATED chờ quá 20 ms bị CANCELLED. Seq/watermark giữ qua đổi phase, xóa
  khi thu hồi epoch. Terminal slots được tái sử dụng, không tái dùng token.
- `ge_tx_start(token, now, outcome)`: BUSY không ghi issued_at; known no-start
  FAILED thành SEND_FAILED; ACCEPTED chuyển vào bảng ISSUED và ghi thời gian
  thật của start. Caller chỉ được báo ACCEPTED khi start đủ điều kiện về slot,
  TX ownership và cadence. M3 phải kiểm điều kiện trước thao tác driver và xử
  lý kết quả thật trong cùng adapter, không báo start đã xảy ra sau khi vi phạm
  cadence hoặc BUSY.
- TC chỉ mở eligibility với đúng toàn bộ token/generation và trước 10 ms.
  TC lúc 10 ms đã quá budget. `ge_tick` phát hiện mất TC từ 10 ms; abort/error
  sau start trả `GE_TX_UNCERTAIN`. UART/RF ACK không thay thế TC.
- Thu hồi/đổi phase vô hiệu grant ngay nhưng không cắt TX vật lý đang bay.
  TC đúng token của frame đã hủy chỉ giải phóng TX, không hồi sinh grant.
  TC không đúng generation không giải phóng một frame khác đang bay.
- `ge_transport_recovered` chỉ dùng sau khi adapter thật đã drain/reset RX/TX
  theo lỗi, không tự hồi sinh token hoặc xóa fault FSM.
- `ge_check` không mutate; yêu cầu epoch/phase hiện tại, ISSUED đã TC, transport
  dùng được và tuổi <80 ms từ issued_at. `ge_consume` dùng đúng một lần.
  `ge_sequence_newer` dùng `0 < (new-last) < 0x80000000`.
- Lưu terminal gần nhất và counter; không hứa giữ toàn bộ lịch sử lifecycle.
  Các sự kiện và trạng thái quan trọng có trace ở runner.

### Command Manager và Safety

`cm_check` là eligibility thuần trước staging, không cập nhật watermark hay
freshness. `cm_consume` thực hiện lại kiểm tra ở điểm chốt rồi tiêu thụ token
và tiến watermark. Gói eligible nhưng policy từ chối cũng được consume; nó
không refresh armed. `cm_source`/`cm_bind_neutral` chỉ dùng với record đã được
kiểm: TX ID mới chỉ bind từ neutral PROBE; ID thay đổi trên report đủ điều
kiện trở thành sự kiện reset trong Safety. `cm_observe_bridge` phân biệt
HELLO đầu, lặp và đổi ID. HELLO lặp không làm mới freshness.

`sf_init` xuất safe, state BOOT; `sf_boot_complete` xác nhận init. Sau BOOT,
chờ HELLO rồi neutral PROBE → WAIT_ARM → ARM_EDGE hợp lệ ARM_GATE → ARMED_IDLE
→ direction RUN mới → MOVING. ARM không tự tạo output. Mock map có u=1:
FORWARD=(1,1), REVERSE=(-1,-1), LEFT=(0,1), RIGHT=(1,0), STOP=(0,0), disable.
Không gán u thành PWM/RPM hoặc quãng đường/góc thật.

`sf_tick(now)` phải chạy độc lập với traffic, mỗi vòng Safety (mục tiêu tích
hợp ≤5 ms). `sf_set_faults` cung cấp mức lỗi đang active: E-stop, RX stream,
transport, RNG, timebase hoặc guard/backend. RNG/timebase không tin cậy làm
vô hiệu epoch, không thể ACK để tái tạo seed. Mất init/seed, counter cạn hoặc
state không hợp lệ đều fail closed. Latch giữ reason đầu tiên; một lỗi làm
epoch không dùng được vẫn khóa allocator kể cả đang latch vì lý do khác.

Timeout armed là age ≥200 ms từ **issued_at của grant đã cấp quyền**, không
phải lúc RX/commit. TTL <80 ms kiểm **lúc cấp quyền/commit**; output đã cấp
được giữ tới deadline armed 200 ms theo Revision 2, không tự dừng ở TTL 80 ms
của token đã consume. Trong WAIT_ARM, neutral age ≥200 ms về WAIT_NEUTRAL,
không latch LINK_TIMEOUT. ARM_EDGE ở RUN không làm mới armed. Neutral RUN
khi MOVING dừng và thu hồi; khi đang idle chỉ giữ idle/refresh đúng điều kiện.

### RX slice và prepare/commit

1. Drain TX START/TC/FAIL theo generation trước khi giao REPORT. Các API `sf_tx_*`
   chuyển sự kiện thật/mô phỏng vào engine. REPORT tới khi TC callback chưa
   được xử lý bị từ chối; TC về sau không tự phục hồi REPORT đã loại.
2. Dùng parser M1 bên ngoài để phân loại UART. `sf_receive_raw` kiểm lại CRC,
   schema và ingress; chỉ chấp nhận `PROTO_STM32_FROM_BRIDGE_UART`. RF MAC/CCMP
   thuộc adapter bridge, không thuộc thư viện này.
3. REPORT thường được giữ tối đa một ứng viên/token và bốn token, theo thứ tự
   wire. Không có thay đổi watermark/armed/motor khi mới STAGED.
4. STOP được áp dụng ngay khi phân loại; nó xóa staged motion/ARM/ACK. Neutral
   đủ điều kiện khi live MOVING, direction khi WAIT_ARM và thay binding/reset
   cũng hạn chế quyền ngay. Cả hai thứ tự trong batch đều không publish motion
   tạm. STOP lặp trong một đợt WAIT_NEUTRAL chỉ thu hồi một lần; STOP muộn vẫn
   dừng sau re-arm; STOP trong FAULT không xóa latch, nhưng xóa neutral recovery.
5. `sf_prepare(cut, now)` chỉ chạy permissive policy trên `trial` nếu RX sạch.
   `cut` gồm generation/cursor producer và các cờ bytes pending, parser partial,
   discard đang chứa phần ứng viên lỗi chưa phân loại, lỗi pending. Sau gap
   đã bỏ candidate, parser DISCARD rỗng không còn là partial; adapter phải
   phân biệt hai trường hợp này. `generation` phải đổi nếu cursor wrap/reset
   để không có ABA snapshot. Đây là metadata, không được suy ra RX sạch chỉ
   vì ring ứng dụng rỗng trong khi UART/ISR còn byte pending.
6. `sf_commit` nhận cut mới trong cửa sổ nguyên tử do adapter bảo đảm. Cut đổi,
   pending/error, sự kiện mới qua API, token hết TTL hoặc deadline tới làm
   rollback. Grant/watermark/freshness/output tạm không được publish. Ứng viên
   còn đủ điều kiện được giữ để xét lại sau phân loại RX mới. Chỉ các hành
   động hạn chế quyền trước đó được giữ. Bộ đếm policy là số lần đánh giá
   policy (có thể gồm prepare bị rollback), không phải số packet riêng biệt.
7. Chỉ commit cuối mới publish state và output. Trường hợp live ARMED_IDLE có
   direction rồi neutral trong cùng batch giữ ARMED_IDLE safe, không transient
   enable. Không cấp grant mới trong khi batch RX còn mở. Mỗi commit đóng batch.
8. Khi prepare/commit không đóng được RX, lưu mốc blocked đầu tiên, không reset
   bởi traffic. Quyền cũ chỉ giữ tới deadline cũ, không refresh. Backlog kéo
   dài ≥10 ms latch RX_BACKLOG; deadline đến trước vẫn latch LINK_TIMEOUT.
   Muốn xử lý phần slice tiếp theo phải tiếp tục gọi API với timestamp hiện tại.

Pure C không tự biết interrupt/register/producer thật và không tự tắt IRQ.
Caller phải serialize toàn bộ API; driver M3 phải cung cấp snapshot atomic,
drain event, gọi tick kể cả khi im lặng, và bảo đảm thứ tự xử lý như trên.
Không dùng `volatile` để thay cho synchronization. Buffer, struct và output
arguments phải hợp lệ, không alias nhau; không tự truy cập `trial` như state
đã chốt. Không đưa logging chậm hoặc thao tác HAL chờ vào cửa sổ atomic.

### Local ACK, reset và recovery

`sf_ack_input` nhận **mức** input cục bộ, phát hiện cạnh mới; ACK sớm hoặc giữ
không được queue lại. Khi FAULT, cần lỗi đã hết, epoch/transport tốt, neutral
PROBE <80 ms từ issued_at **đã chốt ở batch trước**, và ACK cạnh mới sau khi
đủ điều kiện. ACK cùng batch neutral mới/STOP bị loại. Commit kiểm lại tuổi.
ACK hợp lệ chỉ về WAIT_NEUTRAL và thu hồi epoch; cần neutral, ARM và RUN mới.
Probe neutral có thể được quan sát khi E-stop/guard còn active, nhưng ACK bị
chặn tới khi lỗi hết. RX/RNG/timebase/transport không dùng được thì không cấp probe.

`sf_reset` chỉ dùng trên instance đã init: publish safe trước, xóa bindings,
buffers, freshness, quyền và ACK; về BOOT, nhận seed caller cung cấp. Giữ
history mock và tăng TX generation qua reset. Active faults vẫn được giữ, cần
cung cấp lại trạng thái thực trước boot complete. Tạo object mới phải dùng
`sf_init`, không gọi reset trên bộ nhớ chưa khởi tạo. M3 phải drain/reset
adapter vật lý khi reset; continuity generation ở mô phỏng không thay thủ tục đó.

Tick uint32 milliseconds dùng cùng clock và hiệu unsigned. Các sự kiện phải
được giao theo thời gian địa phương không lùi; không để một khoảng đo đi hết
chu kỳ uint32 (~49,7 ngày). RNG/clock ở đây là input giả, chưa kiểm phần cứng.

Mock lưu **mọi lần ghi output**, bao gồm ghi safe lặp, tick và reason. Ring
128 bản ghi ghi đè bản cũ, có `overwritten`/`writes`; đây là trace bounded,
không phải log vô hạn. Không cấp motion permission từ mock hoặc packet trực tiếp.

## Quy tắc làm rõ và điểm còn mở

| Chủ đề | Quy tắc tối thiểu dùng cho host M2 |
| --- | --- |
| Hai REPORT khác nội dung cùng token, tài liệu không chốt tie-break | Giữ ứng viên thường hợp lệ đầu tiên; ứng viên sau bị loại. Sự kiện hạn chế quyền luôn được phân loại trước quy tắc này, nên neutral khi live MOVING/STOP/reset vẫn thắng. Đây là lựa chọn triển khai đã báo trước; cần thống nhất khi tích hợp adapter/TX |
| Wire không chứa mức ARM | STM32 kiểm ARM_EDGE/schema/phase/grant/seq, không thể chứng minh thao tác nút vật lý. Hand giả trong test yêu cầu nhả trong ARM_GATE rồi cạnh mới và interlock sau STOP. Chứng minh trên Hand thật thuộc M5, không thêm field hoặc tự đổi wire |
| CREATED quá tuổi queue | Dùng mốc ≥20 ms từ created_at, tương ứng mục tiêu age queue <20 ms và cadence 20 ms Revision 2 |
| Lỗi start so với mất TC/abort | Known no-start chỉ SEND_FAILED token; uncertain sau start hoặc thiếu TC từ 10 ms latch transport. BUSY không làm lỗi |
| Nhiều fault đồng thời | Chọn reason theo TIMEBASE → RNG → ESTOP → RX_STREAM → TRANSPORT → GUARD; fault/deadline được kiểm trước STOP, latch giữ reason đầu. Mọi trường hợp đều safe |
| Seed xuyên reset có thể trùng | Không tự hứa chống trùng tuyệt đối. Test ép seed lặp cho thấy wire epoch/seq có thể trùng; generation nội bộ vẫn ngăn callback cũ. RNG entropy thật, CCMP và giới hạn xác suất phải được xác minh sau |

Không còn thiếu quy tắc chặn chạy mô phỏng M2. Những lựa chọn làm rõ trên
không thay schema; không xem chúng là phê duyệt cho tích hợp công suất.

## Truy vết kiểm thử và giới hạn tích hợp

| Test spec | Ca host M2 |
| --- | --- |
| SW-04 / UT-05 | Seq FFFFFFFE/FFFFFFFF/0/1, duplicate/stale/delta nửa chu kỳ, seq exhaustion, tick wrap |
| SW-05 / UT-06 | CREATED chưa cấp, trước TC/chưa drain callback, phase/epoch cũ, 79/80 ms, expire giữa prepare/commit, consume một lần |
| SW-06 | 199/200 ms, clock wrap, malformed/HELLO/replay liên tục không gia hạn |
| SW-07 / UT-10 | PROBE/gate/RUN, held direction/ARM ở boot và sau recovery; Hand giả khóa hướng sau STOP |
| SW-08 / UT-07–09 | STOP/direction cả hai thứ tự, neutral thắng motion, direction thắng ARM, STOP replay/lặp, STOP rơi rồi timeout, sai source/CRC/ingress |
| SW-09 / UT-11 | Fault latch, ACK sớm/giữ/cùng neutral batch/STOP/hết TTL, ACK hợp lệ chỉ về WAIT_NEUTRAL, re-arm mới |
| SW-10 | TX/bridge/STM32 reset, binding khi chưa armed/đang fault, ARM ngoài RUN policy không refresh |
| UT-04 | CREATED/BUSY/replace/known failure, START/TC, bounded table, late TC/cancel/fail, TX ownership, không catch-up |
| UT-08–09 | Multi-slice và partial STOP thật qua M1 parser, cursor/generation/pending/error đổi, rollback watermark/freshness, RX_BACKLOG 9/10 ms, fault/deadline thắng STOP |
| UT-12 | Seed 0/lỗi, gần wrap, epoch exhaustion, generation exhaustion, repeated seed fixture, unexpected state fail closed |

Đây là coverage host của các phần liên quan. Không coi toàn bộ UT/SW có
phụ thuộc Hand/adapter/peer thật là đã được chứng minh trên board. Không build
target/flash, không UART/ESP-NOW/CCMP thực, không RNG thật, IWDG, công suất,
encoder/PI hoặc backend motor. Các ngưỡng 5/10/20/80/200 ms là input/tiêu chí
mô phỏng, không phải số đo latency thực.

Trước M3: xác minh MCU/CubeF4, UART/clock/pin/config đang dùng, callback UART
TC thực, semantics error/reset, snapshot RX/ISR/DMA và atomic gate; đo Safety
loop ≤5 ms, TX drain/RX backlog và stack/static memory footprint trên target.
Chạy BD-02/04 với Mock Motor theo kế hoạch sau khi có cho phép thao tác board.
Phải chốt ACK cục bộ, trạng thái enable khi reset và interlock độc lập trước
thử công suất. Các việc đó chưa được thực hiện trong M2.
