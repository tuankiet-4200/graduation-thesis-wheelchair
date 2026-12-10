# M8 Obstacle Monitor Contract — Revision 2.2

10/12/2026. **DESIGN ONLY — chờ operator review, chưa triển khai Obstacle Monitor.**
Branch tại thời điểm review: `feature/demo-runtime`.
HEAD: `c1a839602145bc69385b118c932dba8fc3cd85ff`.

## 1. Scope và nguồn contract

Revision 2.2 bổ sung bốn clarification A–D cho Revision 2.1: recovery sau
READ_ERROR, continuity notification khi queue đầy, chống replay STOP proof qua
lifecycle và arithmetic timestamp. Không thay kiến trúc, directional policy,
threshold hoặc trách nhiệm giữa Obstacle Monitor, Safety và Motion.

Revision 2 và 2.1 của **Obstacle Monitor** là các báo cáo trong hội thoại hiện
tại; khi tìm theo tên/nội dung trong repository chưa có file hai revision này.
Tài liệu này dùng đúng các báo cáo đó làm baseline, không coi tài liệu Safety
Revision 2 trong repository là Obstacle Monitor Revision 2.

Nguồn đã đối chiếu trực tiếp:

- [Sensor Measurement interface](../../firmware/stm32_controller/SensorMeasurement/Inc/sensor_measurement.h),
  [implementation](../../firmware/stm32_controller/SensorMeasurement/Src/sensor_measurement.c)
  và [contract/test README](../../tests/sensor_measurement/README.md).
- [Motion Controller interface](../../firmware/stm32_controller/MotionControl/Inc/motion_controller.h),
  [Safety interface](../../firmware/common/control/safety_fsm.h) và
  [M7.4 design](M7_4_MOTION_FAULT_MONITORING_DESIGN.md).
- [Project status](../../PROJECT_STATUS.md), [M8 roadmap](../architecture/IMPLEMENTATION_ROADMAP.md#m8--obstacle-monitoring)
  và [hardware record](../hardware/CURRENT_HARDWARE_BOM.md#m81--hai-module-vl53l0x-confirmed-hardware-proposed-interface).

Nhãn task hiện tại là M8.2 Obstacle Monitor; roadmap/README hiện có vẫn dùng
M8.1 hardware audit, M8.2 acquisition, M8.3 obstacle monitor. Revision này không
đổi các milestone đó hoặc tuyên bố milestone phần cứng/software đã hoàn thành.

## 2. A — READ_ERROR và recovery

### 2.1. Phân loại sự cố

| Trường hợp | Restriction và barrier | Recovery được phép |
|---|---|---|
| READ_ERROR thông thường, continuity và counter còn được bảo đảm | Sensor SENSOR_FAULT; xóa clear proof/count; đặt barrier tại `now_ms` monitor xử lý lỗi | Acquisition mới valid/fresh, vượt barrier và ordering hợp lệ được bắt đầu qualification; không bắt buộc STREAM_RESET |
| Mất continuity của sensor do overflow/interruption, counter restart hoặc không biết đã mất event nào | Giữ restriction nguồn; xóa qualification, đặt barrier | Owner chấp nhận STREAM_RESET của nguồn, reset core/history, đặt barrier mới, UNKNOWN và qualification lại |
| Mất continuity toàn stream hoặc không xác định được phạm vi | Restriction toàn monitor, barrier cả hai | Recovery có chủ ý qua controlled `om_init()`, sau safe-off/revoke/stationary; hai sensor xác nhận lại |
| Input vi phạm contract, xác định chắc chắn một sensor | Lỗi contract của sensor được giữ; barrier nếu timebase còn tin cậy | STREAM_RESET được owner chấp nhận, sau đó acquisition mới và qualification lại |
| Contract/config/time/context lỗi toàn monitor | Giữ global restriction; không dựng barrier từ clock không đáng tin | Controlled `om_init()` sau owner xác nhận quiescence và timebase hợp lệ |

READ_ERROR chỉ thuộc hàng đầu nếu provider bảo đảm chưa mất continuity. Nếu
không biết counter/queue/stream còn liên tục hay không, phải thông báo continuity
loss; không gán nhãn lỗi đọc thông thường để bỏ qua recovery tường minh.

Core hiện tại giữ nguyên ordering watermark khi `sm_read_error()`; `SM_OK` của
API này chỉ xác nhận đã ghi nhận lỗi. Monitor phải đặt barrier trước khi xét
measurement recovery, không dùng ID mới hơn watermark như bằng chứng duy nhất.

### 2.2. Acquisition sau lỗi đọc

Khi xử lý READ_ERROR, monitor dùng thời điểm tiếp nhận `now_ms` làm barrier,
không dùng thời điểm dequeue measurement về sau. Mẫu trước hoặc bằng barrier
không được nạp vào core để thay latest error, không tăng count hoặc phục hồi
CLEAR; vẫn thực hiện aging cả hai sensor. Bỏ qua mẫu cũ không dời barrier.

Mẫu vượt barrier chỉ là **ứng viên**: còn phải qua validation timestamp,
sequence, freshness và measurement status. Với mẫu được chấp nhận:

- Near: BLOCKED ngay; không tạo clear proof.
- Band: UNKNOWN sau mất clear proof; không khôi phục CLEAR trước lỗi.
- Far: bắt đầu count mới; chỉ đủ `clear_confirmation_count` mới CLEAR.

Qualification ở đây là các acquisition mới được quan sát liên tiếp đủ điều
kiện, không phải các lần poll. Duplicate/out-of-order/NONE không tăng count,
không phục hồi lỗi. Confirmation có thể bằng một nếu cấu hình được duyệt là một;
revision này không tự chọn giá trị.

Revision 2 cho phép recovery có barrier sau READ_ERROR; Revision 2.1 chỉ bắt
recovery tường minh đối với continuity loss và input vi phạm contract. Vì vậy,
READ_ERROR thông thường không trở thành contract latch mới. Nguyên tắc “sensor
fault không tự clear bằng measurement thông thường” được hiểu là không lấy một
measurement bất kỳ, last-good hoặc một lần nộp thành công để clear restriction:
chỉ đường qualification sau barrier ở hàng đầu được phép. Các latch continuity,
contract, service-gap và fault của Safety/Motion không được measurement clear.
Đây là cách phân biệt dứt điểm hai nghĩa fault theo yêu cầu clarification A.

Sự phục hồi health/classification không xóa STOP pending, không ACK Safety fault
và không cấp authorization. Stale/invalid measurement đúng định dạng vẫn theo
Revision 2/2.1; không đánh đồng với malformed input.

### 2.3. FIFO và measurement tồn đọng

Provider giữ FIFO cho READ_ERROR, STREAM_RESET và measurement; READ_ERROR phải
được xử lý trước measurement thuộc giai đoạn recovery. Không đảo FIFO để ưu
tiên measurement, không gán lại acquisition timestamp lúc giao nhận.

Một acquisition trước lỗi có thể được giao sau READ_ERROR; dù core thấy ID mới,
nó vẫn không vượt barrier và bị loại khỏi recovery. Nếu measurement thật sự đã
enqueue **trước** READ_ERROR trong cùng FIFO thì FIFO đúng phải xử lý nó trước.
Trace xử lý ngược trong cùng FIFO là ordering/continuity violation, phải báo sự
cố; không hợp thức hóa bằng timestamp gate. Gate vẫn ngăn mẫu cũ phục hồi CLEAR
nếu một measurement đã lấy ra/đang tồn đọng được đưa lại sau lỗi.

## 3. B — Continuity notification ngoài FIFO

### 3.1. Interface tối thiểu

Provider có sticky continuity mask ngoài FIFO, gồm phạm vi FRONT, REAR và GLOBAL
(toàn stream/không xác định). Overflow phải đặt bit trước khi cho stream tiếp tục.
Đây là notification mất continuity, không phải measurement hoặc READ_ERROR giả.

Contract handoff chỉ cần thao tác khái niệm `claim_next`:

1. Lấy-và-xóa sticky mask như một giao dịch không thể xen ngang bởi producer.
2. Nếu mask khác không, trả notification đã claim; chưa giao measurement.
3. Nếu mask bằng không, có thể lấy event FIFO tiếp theo trong cùng thứ tự nhất
   quán với producer. Không được check flag và dequeue rời rạc tạo khe bỏ sót loss.

Consumer giữ notification đã claim trong local pending đến khi monitor ghi nhận
restriction; nếu xử lý thất bại, phải giữ nó và safe-off, không giao tiếp measurement.
Consumer kiểm tra lại notification trước mỗi handoff measurement có thể tham gia
recovery. Overflow phát sinh sau giao dịch handoff được xếp sau event đã handoff;
owner còn phải kiểm tra restrictive notification mới tại boundary quyết định
START/output apply. Đây là yêu cầu thứ tự, không phải thiết kế atomic code.

### 3.2. Không xóa mất overflow mới

Producer chỉ set bit. Consumer không dùng “đọc rồi clear sau khi xử lý”. Một lần
claim lấy mask cũ và clear đúng tại điểm handoff; overflow sau điểm đó set bit
lại và được giữ cho lần claim tiếp theo. Consumer **không clear lần nữa** sau
khi xử lý notification đã claim.

Ví dụ: claim FRONT cũ → producer báo overflow FRONT mới → xử lý FRONT cũ → bit
FRONT mới vẫn pending. Nhiều overflow trước cùng một claim có thể hợp nhất thành
một thông báo continuity loss của phạm vi đó; không dùng điều này để coalesce
READ_ERROR/STREAM_RESET trong FIFO. Việc ghi nhận restriction không đồng nghĩa
đã recovery stream; notification được nhận xong thì latch continuity vẫn còn.

### 3.3. Event điều khiển khi queue đầy

READ_ERROR/STREAM_RESET phải được giữ chờ và giao đúng thứ tự; không âm thầm ghi
đè bằng measurement mới. Khi không thể enqueue, provider phải dừng nhận thêm
acquisition cho recovery, giữ control event chờ cùng continuity notification.
Nếu không thể bảo đảm giữ đủ event/thứ tự, báo GLOBAL continuity loss và giữ
stream ở trạng thái không đủ điều kiện cho đến recovery tường minh. Không tiếp
tục như thể chuỗi control event vẫn đầy đủ. Không yêu cầu bộ nhớ vô hạn.

Controlled `om_init()` không tự xóa sticky mask của provider. Owner phải xử lý
loss còn pending và điều phối việc retire backlog/stream cũ trước khi cho stream
mới qualification. Chỉ notification continuity được hợp nhất theo phạm vi;
READ_ERROR/STREAM_RESET không được âm thầm mất hoặc hợp nhất thành một event khác.

Atomic exchange/critical section, queue size, storage cho control event chờ và
cách dừng acquisition là quyết định triển khai provider sau này. Chưa có code
đồng bộ hoặc provider trong revision này.

## 4. C — Lifecycle token và STOP proof

### 4.1. Thay đổi API tối thiểu

Thêm `context_generation` kiểu `uint64_t` vào tham số `om_init()`, context,
output và STOP proof. Dạng contract của init trở thành
`om_init(ctx, config, now_ms, context_generation)`; đây không phải code triển khai.

Owner giữ bộ đếm token bên ngoài `om_t`, chỉ một owner serialized cấp token:

- Zero không hợp lệ. Mỗi lần init/reinit phải cấp token mới, tăng đơn điệu và
  không tái sử dụng, kể cả lần init thất bại; `om_init()` không reset bộ đếm owner.
- STREAM_RESET của một sensor không tạo lifecycle monitor mới và không đổi token.
- Không wrap token. Nếu cạn miền token, giữ restriction; không tự quay về zero.
- Owner hủy proof cũ và điều phối stream pending khi đổi lifecycle; không copy
  context cũ để bỏ qua token mới.

Monitor kiểm tra token khác zero, bind token vào lifecycle và chỉ nhận proof có
token khớp. Monitor không thể chứng minh một số caller cấp là duy nhất toàn lịch
sử khi context vừa bị xóa; bảo đảm không tái sử dụng thuộc ledger của owner.
Đây là boundary của API, không phải authentication, Grant/Epoch hoặc framework mới.

Trong một owner lifetime, ledger phải tồn tại qua mọi `om_init()`. Nếu owner/host
restart mà proof có thể sống ngoài RAM qua restart, phải duy trì token không lặp
qua persistence hoặc cấm và retire toàn bộ proof channel cũ trước lifetime mới.
Không mặc định chọn persistence cho firmware; ràng buộc tích hợp này còn cần chốt.

### 4.2. Điều kiện ACK

Danh tính proof là bộ ba `(context_generation, stop_id, evaluation_id)`. Dù hai
ID sau khởi tạo lại bằng giá trị cũ, proof lifecycle trước vẫn không khớp token.
Owner không nhận proof từ queue hoặc lưu deferred ACK.

Trình tự giữ nguyên Revision 2.1:

1. `om_update()` phát hiện restriction và tạo/giữ STOP pending.
2. Owner safe-off cả output/PI, revoke authority.
3. Tiếp tục periodic update trong lúc stationary qualification hiện có chạy.
4. Với feedback/off-state hiện tại, gọi `om_update(NONE)` cuối tại decision time.
5. Owner kiểm tra lại các điều kiện dừng, lập proof từ output mới nhất và gọi
   ngay `om_ack_stopped()` trong cùng lượt serialized.

ACK phải khớp bộ ba, có STOP pending và
`verified_at_ms == now_ms == evaluated_at_ms`. Không có monitor update hay thay
đổi trạng thái owner liên quan chen giữa proof và ACK. Chỉ timestamp bằng nhau
không đủ chứng minh proof còn mới. Owner chứng nhận stationary cho quá trình dừng
này bằng feedback còn hợp lệ, không dùng stationary proof của run trước.

`om_ack_stopped()` không aging ngầm, không tăng `evaluation_id`; chỉ clear STOP
pending khi proof hợp lệ. ACK sai/lặp/đến sớm bị từ chối, không ghi nhớ để áp dụng
sau. ACK không clear obstacle/coverage/incident restriction, fault Safety/Motion,
không ARM/START và không cấp authorization. `stop_id`/`evaluation_id` không wrap
âm thầm; cạn counter cần recovery quiescent và lifecycle token mới.

## 5. D — Timestamp và unsigned modulo arithmetic

### 5.1. Miền hợp lệ

Đặt `H = 0x80000000`. Mọi phép trừ timestamp/ID bên dưới là phép trừ uint32
modulo 2^32. Không dùng phép so sánh timestamp tuyệt đối kiểu `t > now_ms`, hoặc
ép signed để suy ra thứ tự. Provider và monitor dùng cùng timebase millisecond.

Mọi khoảng thực cần so sánh phải nhỏ hơn H. Chỉ giá trị uint32 không thể phát
hiện một/vài vòng clock đã trôi mà không quan sát; bảo đảm delivery/service trong
miền half-range là điều kiện bên ngoài bắt buộc, không phải kết quả đoán từ số.

### 5.2. Clock monitor

Với `dt = uint32(now_ms - previous_now_ms)`:

| Điều kiện | Xử lý |
|---|---|
| `dt == 0` | Cho phép nhiều lời gọi cùng millisecond; NONE không tăng confirmation |
| `0 < dt < H` | Clock tiến hợp lệ, kể cả counter wrap |
| `dt >= H` | Regression/elapsed không xác định: global time fault, giữ restriction |
| `dt < H` và `dt > max_service_gap_ms` | Service-gap incident theo Revision 2.1; không để event mới che mất |

Clock/timebase không đáng tin không được sửa bằng measurement. Owner phải safe-off
và recovery với timebase được xác nhận; không tạo barrier “hợp lệ” từ bad clock.
`max_service_gap_ms` vẫn là cấu hình bắt buộc trong miền `0 < value < H`, không
có giá trị vận hành mặc định; không nhầm giới hạn toán học H với service cadence.

### 5.3. Acquisition so với now

Với `a = uint32(now_ms - acquired_ms)` và clock đã qua kiểm tra:

| Điều kiện | Kết luận |
|---|---|
| `a == 0` | Acquisition bằng now hợp lệ về thời gian; còn phải qua barrier và core |
| `0 < a < H` | Acquisition thuộc quá khứ trong miền so sánh |
| `a >= H` | Reject: future/too old/ambiguous; không dùng để qualification |
| `a < stale_timeout_ms` | Fresh về tuổi; không tự chứng minh measurement valid |
| `stale_timeout_ms <= a < H` | Timestamp so sánh được nhưng mẫu stale, không đủ điều kiện hiện tại |

Một timestamp tương lai gần cho `a` gần UINT32_MAX nên bị reject; `a >= H` không
cho phép kết luận chắc đó là future thay vì acquisition quá cũ. Exact-half cũng
bị reject. Cấu hình vẫn yêu cầu `0 < stale_timeout_ms < H`.

Nếu now hợp lệ và nguồn đã định danh chắc chắn, acquisition không hợp lệ là lỗi
contract của sensor, cần STREAM_RESET như mục A; nếu now lỗi thì là global time
fault. Acquisition cũ hơn barrier nhưng vẫn trong miền thời gian hợp lệ chỉ là
backlog bị loại, không tự tạo thêm contract incident hoặc dời barrier.

Monitor kiểm tra format/timebase/acquisition age trước khi cho sample tham gia
recovery. Core có thể trả DUPLICATE/OUT_OF_ORDER trước khi kiểm tra acquisition
timestamp; các kết quả đó không được dùng như chứng nhận timestamp hợp lệ và
không cho phép count/refresh/recovery. Không sửa thứ tự implementation của core.

### 5.4. Recovery barrier

Với barrier đang có hiệu lực, đặt `b = uint32(now_ms - barrier_ms)`. Phải biết
tuổi thực barrier vẫn `< H`; theo dõi elapsed qua các lần service, không để
barrier sống qua full wrap rồi nhìn lại như mới. Khi tuổi barrier đạt H, giữ
restriction và yêu cầu recovery/reset stream tường minh với clock hợp lệ.

Sau khi đã chứng nhận `a < H` và `b < H`, điều kiện strictly after là **`a < b`**.
Tương đương `d = uint32(acquired_ms - barrier_ms)` có `0 < d < H` trong miền đã
chứng nhận. Không kiểm tra riêng `d` rồi bỏ qua validation so với now.

| Điều kiện | Xử lý |
|---|---|
| `a == b` hoặc `d == 0` | Trùng barrier: không đủ điều kiện recovery |
| `a < b` | Vượt barrier; tiếp tục kiểm tra core/status/freshness, chưa tự CLEAR |
| `a > b`, với cả hai `< H` | Acquisition trước barrier: bỏ khỏi recovery |
| Tuổi/delta không so sánh được | Không qualification; giữ restriction, báo lỗi theo phạm vi |

Khi `barrier_ms == now_ms`, `b == 0`, không acquisition nào tại/before now vượt
được barrier; cần acquisition mới ở millisecond sau. Barrier được đặt khi có
gián đoạn mới, không dịch theo mỗi NONE hoặc mẫu backlog bị loại. Sau acquisition
recovery đầu tiên được core chấp nhận, barrier đã hoàn thành vai trò chặn backlog;
ordering watermark của core tiếp tục bảo vệ thứ tự. Gián đoạn mới đặt barrier mới.

Core giữ nguyên quy tắc: ID delta `0` duplicate, `1..H-1` newer, `>=H` old/ambiguous;
acquisition cùng millisecond được phép, còn delta timestamp `>=H` bị từ chối khi
core kiểm tra ordering của một ID mới. Provider counter restart cần STREAM_RESET.
Mọi acquisition dùng để qualification phải thực sự được core chấp nhận và có
`sm_result_t.valid == true`; last-good/good-fresh riêng lẻ không đủ.

Ví dụ kiểm tra logic bằng tay, không phải kết quả chạy test:

| Barrier | Acquisition | Now | Kết quả |
|---|---|---|---|
| `100` | `100` | `120` | Trùng barrier, reject recovery |
| `100` | `110` | `120` | `a=10, b=20`: qua time/barrier, còn kiểm tra freshness/core |
| `100` | `120` | `120` | Bằng now nhưng sau barrier: hợp lệ về time/barrier |
| `100` | `121` | `120` | `a=0xFFFFFFFF`: reject timestamp |
| `0xFFFFFFF0` | `0x00000004` | `0x00000010` | `a=12, b=32, d=20`: wrap hợp lệ |
| Không có | `0` | `0x80000000` | `a=H`: reject, không suy ra thứ tự |

## 6. Recovery lifecycle và invariant giữ nguyên

Service-gap vẫn yêu cầu chủ động controlled `om_init()` sau owner xác nhận
quiescence; token lifecycle mới, barrier mới cả hai và từng sensor xác nhận CLEAR
lại. NONE/measurement không clear incident. Lỗi riêng sensor chỉ được STREAM_RESET
đã được owner chấp nhận clear contract/continuity latch của nguồn, thay bằng UNKNOWN
và qualification mới. STREAM_RESET không clear STOP pending hoặc latch nguồn khác.

Mỗi update aging cả hai sensor trước ingest; expiry tại `age >= timeout`, NONE
không tăng count. Bất kỳ restriction khiến intent đang/có thể đang thực hiện
không được phép đều tạo STOP; STOP giữ qua recovery đến ACK hợp lệ. STOPPING phải
giữ intent trước đó hoặc fail-closed khi không biết hướng còn chuyển động.

Directional policy Revision 2.1 không đổi: bất kỳ UNKNOWN/SENSOR_FAULT inhibit
mọi hướng; khi cả hai thuộc CLEAR/BLOCKED, tiến cần front CLEAR, lùi cần rear
CLEAR; pivot cần cả hai CLEAR và coverage approval. STOP luôn được chấp nhận.
Trong STOP pending, inhibit mọi chuyển động mới. `inhibit=false` không cấp permit.

Giữ `clear_distance_mm > block_distance_mm`, hysteresis trong continuity hợp lệ,
confirmation chỉ đếm acquisition mới đủ điều kiện. Không khôi phục clear proof
cũ sau mất validity/freshness. Không GPIO/I2C/motor, không sửa Grant/Epoch hoặc
tạo Safety FSM mới. Owner thực hiện safe-off/revoke/stationary và nhận lệnh mới
qua Safety/Motion hiện có; không tự ARM/START/resume.

VM tiếp tục ngắt vật lý. MOTOR-STARTUP-01 OPEN; giữ cap 200‰, startup timeout
440 ms, Kp=4/Ki=10. Không ground motion/full powered integration trong task này.

## 7. Những quyết định còn pending

- Block/clear threshold, stale timeout, confirmation count và max service gap:
  chưa có giá trị vận hành mặc định; cần timing/range/stopping evidence thực tế.
- Provider phải chốt điểm acquisition timestamp thực tế, clock chung, delivery
  bounds, capacity/backpressure và mapping ordinary READ_ERROR so với continuity loss.
- Cách hiện thực handoff nguyên tử và pending control storage; chưa chọn primitive
  đồng bộ, queue hoặc triển khai driver.
- Owner ledger qua restart nếu proof có thể tồn tại qua restart; không tái sử dụng
  token khi proof cũ còn khả năng được đưa lại.
- Coverage/layout/FoV pivot và mapping fault vào Safety khi tích hợp vẫn pending.

Các semantics A–D ở trên đã chốt cho revision này; các mục pending không cho phép
bỏ qua barrier, generation, notification hoặc cấp chuyển động sớm.

## 8. Change log so với Revision 2.1

| Thay đổi | Quyết định Revision 2.2 |
|---|---|
| READ_ERROR và fault latch dễ bị nhập chung | Tách ordinary read error khỏi continuity/contract; recovery qualification sau barrier không bắt buộc STREAM_RESET cho ordinary read error |
| Queue full và race khi clear flag | Sticky scope mask ngoài FIFO, claim lấy-và-xóa nhất quán; không clear sau xử lý notification cũ |
| FIFO/backlog | Không reorder control event; mẫu không vượt barrier không recovery; đảo cùng FIFO là violation |
| Proof replay sau init | Thêm owner-issued `uint64_t context_generation` vào init/context/output/proof; khớp bộ ba trước ACK |
| Timestamp diễn đạt chưa đủ chính xác | Điều kiện uint32 half-range cho now/acquisition/barrier, exact-half reject, wrap ví dụ, không so timestamp tuyệt đối |
| Các quyết định khác | Giữ nguyên directional policy, service-gap recovery, STOP level, ACK không tăng evaluation, explicit recovery và no automatic resume |

Chỉ tạo tài liệu này. Không thay source/config/profile, Sensor Measurement Core,
roadmap/BOM/timeline hoặc archive. Không build/test, flash/reset hoặc hardware
operation. Đây không phải M8 implementation, hardware PASS hay integration PASS.
