# Assembled HAND: ABORT do Bridge-source STOP trong chuẩn bị idle

20/12/2026. **Giữ nguyên ABORT/INCOMPLETE; Forward chưa được thực hiện.**
VM phải tiếp tục rời. Không chuẩn bị lượt motor mới, không thay firmware/deadline.

Evidence gốc: `evidence/B_LITE/hardware/m10_rf5/assembled_hand_forward_release_20261220_01/`.
[Review](evidence/M10_SYSTEM/assembled_hand_idle_abort_review_20261220_01/review.json)
kiểm 83 inventory entries; decode lại 25 snapshot/companion pairs từ raw CLI,
76 CLI receipts exit0/SHA256 khớp. Request/ACK/tick trong từng cặp khớp. Replay
**guard gốc** trên retained data: mẫu0–23 PASS, mẫu24 tái hiện đúng ABORT, không IO.
[Replay receipt](evidence/M10_SYSTEM/assembled_hand_idle_abort_review_20261220_01/guard_replay.json).

## Predicate chính xác

Guard là `comm_soft == baseline.comm_soft and fresh(row)`. `fresh` đòi cả
accepted_live, không comm_hold, RX age<200ms và beacon age<160ms.

| Predicate tại mẫu cuối tick4200969 | Kết quả |
|---|---|
| comm_soft không tăng | PASS:70→70 |
| accepted_live | **FAIL:1→0** |
| không comm_hold | **FAIL:0→1** |
| RX age<200 | PASS:4200969−4200890=79ms |
| central beacon age<160 | PASS:4200969−4200851=118ms |

Thông báo gộp “communication interruption/proof expiry” không đủ cụ thể: **không
predicate age nào hết hạn trong snapshot này**. Đây là source đã bị thu hồi sau
STOP; không được sửa guard để chấp nhận `accepted_live=0` hoặc `comm_hold=1`.

## Timeline — dùng tick central, không giả định đồng hồ đồng bộ

| Central tick | Evidence |
|---|---|
|4197426|Baseline HAND/READY, live1/hold0, START0, STOP97, session low3712230004|
|4200789|Mẫu cuối còn READY/live1/hold0, RX age17ms/proof58ms|
|4200851|Beacon của report Hand cuối được accepted (không là timestamp RF challenge)|
|4200890|Report Hand VALID/released command0 được accepted; seq543|
|4200912|Central ghi `stop_source=2` = **ICR_BRIDGE**, STOP mới|
|4200969|IDLE/live0/hold1, STOP98; session low3712230005; output vẫn off|

STOP mới xảy ra 22ms sau RX Hand cuối và 61ms sau beacon của report đó; mẫu cuối
chụp sau STOP57ms. `icr_stop_local→revoke→save_proof` trong compiled STM32 source
giải thích nhất quán STOP+1, session+1, have_rx=false và comm_hold=true, không
comm_soft mới. `stop_source` là field được ghi khi central decode packet STOP,
không phải suy đoán từ state. Không khẳng định instruction-level revoke timestamp
trùng hoàn toàn timestamp logging packet.

`comm_cause=1/comm_at4186843/rx_age140/beacon_age160` là record incident **cũ**,
trước STOP mới14069ms. Không gán số160 đó cho nguyên nhân lần này.

Tất cả25 mẫu: START/ICR START/generation=0; output inhibited/STBY/CCR/PI off;
không fault. Accepted +168; rejected31 không đổi. comm_resyncs98, comm_hard0,
UART51/parser1/overflow0 không tăng. `released=0` cuối là state bị revoke, không
bằng chứng operator đã bấm deadman hoặc calibration hỏng. VALID released reports
đã đi qua calibration gate đến tick4200890; không có evidence tái phát calibration
failure trước STOP. Không có log Hand cal trực tiếp trong session này.

## Correlation với nguồn và host

Operator xác nhận sau review: **đã nối dây VM vào driver nhưng cutoff vẫn OFF**.
Không có thao tác cutoff ON trước ABORT. Ghi confirmation này riêng với raw session;
không bịa timestamp nối dây, điện áp VM hay closing/disconnection receipt.
`powered_idle_operator_receipt.json` không tồn tại: launcher chưa nhận Enter tại
prompt nối VM/powered-idle, chưa qua idle sau prompt hoặc in Forward action cue.
Không có capture terminal prompt/physical edge nên không đo được khoảng cách giữa
thao tác nối dây và STOP; lời xác nhận operator là evidence cho trạng thái cutoff.

Host sample cuối được trả sau request121.823ms, dưới delivery bound1s; paired
raw/decoded records coherent, tick tiến liên tục, service gap max5ms. Các CLI đều
HOTPLUG, chỉ request-word RAM, không reset hoặc motion command. Điều này loại
trừ false decode/stale snapshot như lời giải thích cho predicate fail. Không biến
thời gian CLI121.823ms thành thời gian CPU dừng. Không có dữ liệu định lượng để
gán can nhiễu do SWD hay loại bỏ mọi ảnh hưởng phép đo.

Đã xác định **central thực sự nhận restrictive Bridge-source STOP**, nhưng chưa
xác định producer ở Bridge. Compiled Bridge `app_b_lite.c` (không phải legacy
`app_icr.c`) có các đường phù hợp: RF source/challenge TTL120ms, Hand identity
change, recoverable UART line/parse/partial error; Voice owner cũng có thể phát
Bridge-source STOP, không được đồng nhất source2 với một nguyên nhân duy nhất.
Không có UDP/Voice command do launcher gửi. RF120ms là deadline riêng ở Bridge;
central beacon age118ms không chứng minh Bridge challenge còn hạn. TTL tính từ
challenge issue time, không phải từ lúc report tới; do đó cũng chưa chứng minh
đã mất hẳn RF RX120ms.

Central UART counters chỉ phản ánh chiều Bridge→STM32 và không loại trừ lỗi
chiều STM32→Bridge. Session không thu Bridge console/runtime recovery/RF reason
hoặc first-event trace; không thể chọn một nhánh producer bằng raw hiện có.
Tick central liên tục, không evidence STM32 reset. Không có Bridge/Hand boot log
đương thời để khẳng định hoặc loại trừ reset của hai ESP32.

Trước lượt này baseline đã có soft70/resync98/STOP97; sau USB recovery trước đó
chỉ soft1/resync1/STOP0. Trong khoảng tick2736580→4197426 (~24m20.846s), các số đã
tăng trước admission của lượt này. Đây là lịch sử gián đoạn/revocation cần giữ,
không proof mọi incident cùng nguyên nhân hoặc tương quan với VM. Việc nối VM
khi cutoff OFF có thể trùng một incident sẵn có hoặc thay đổi contact/ground;
không có điện áp/timestamp để kết luận electrical transient. Không có căn cứ quy
lỗi cho cấp nguồn motor sau bật cutoff, vì operator chưa bật cutoff.

## Kết luận và correction ngắn nhất

Guard dừng đúng khi authority/source đã bị retire; không có target/Forward lỗi,
không có bằng chứng firmware calibration regression. Chưa đủ căn cứ sửa firmware,
nguồn, RF timing hoặc bỏ guard. Hạn chế host đã xác định là error text quá gộp và
thiếu timestamp physical edge/Bridge reason; raw script của session giữ nguyên.
Đính kèm predicate breakdown này thay vì sửa lịch sử để thành PASS.

Dữ liệu phân biệt còn thiếu là **Bridge STOP producer/reason** (RF source age,
identity/context hoặc UART recovery), không phải một lượt Forward mới. Chưa tạo
launcher/campaign/diagnostic mới; giữ VM rời và không build/flash/reset/calibrate.
Input recovery, Held-source, stationary Triple Click và hướng bench đã đóng giữ
nguyên scope; không lặp các chức năng đó để điều tra idle STOP này.
