# HAND V2 — ổn định và phản hồi, 14/12/2026

Candidate **software/host/build PASS; chưa flash, chưa hardware PASS**. Không còn
deadline demo tức thời. HAND là ưu tiên; VOICE tiếp tục hoãn. Không rollback V1.
[Manifest](evidence/B_LITE/HAND_INTERACTIVE_V2/responsiveness_20261214_01/final_manifest.json),
[runbook operator](B_LITE_HAND_V2_RESPONSIVENESS_RUNBOOK.md),
[raw review](evidence/B_LITE/HAND_INTERACTIVE_V2/responsiveness_20261214_01/hardware_review.json).

## A. Runtime: bằng chứng và giới hạn

Full live Hand readback `readback_hand_3fd506fn`: cả3 vùng đúng V2;26 chunks,
zero cache reuse. App771232/83bc0586…fe1425. Không còn lấy mismatch làm giả thuyết
chính. STM32 V2 deployment/readback PASS theo evidence trước đó.

| Capture | Rows | START counter | comm_soft | UART errors | Nhận định |
|---|---:|---|---|---|---|
| readiness/bdzf9seo |167|0→0|16→22|445→445|READY0/1 xen kẽ; không motion |
| retest02/2xq663en |994|0→15|85→129|445→445|Có cả4 hướng; cuối capture còn active |
| retest03/n7s64g39 |1663|66→114|456→510|445→445|Có nhiều chuỗi cùng session |
| retest03/nssuuahd |448|0→0|84→101|700→700|Không START; READY0/1 vẫn xuất hiện |

3272 snapshots đều khớp raw CLI và qua kiểm tra output gates; không sampled hard,
Monitor hay FIRST_FAULT. Parse/overflow0. Generation76 LEFT→77 FORWARD→78 BACKWARD
→79 RIGHT có cùng session3508268031:1766607673, intent1..4. Có thêm chuỗi96..99
F/L/R/B cùng session. Operator xác nhận giữ nút qua cả4 hướng; snapshot cũ không
chứa raw nút nên không suy ra thời gian nhấn/nhả chính xác. n7s có48 START tăng
nhưng chỉ47 generation có mẫu drive_permit: polling không bắt được mọi đoạn.

Các bản FAIL/INTERRUPTED vẫn giữ nguyên: bdz/n7s hết budget host ở lần đọc cuối;
nss Programmer CLI exit1. Đây không phải kết luận firmware fault. Durations có
đủ START/STOP: retest02 285–2147ms, retest03 560–1725ms; không chứng minh cap30s.
STOP counter gồm cả STOP lúc idle. `comm_beacon_ms` có thể thuộc incident cũ;
không gán mọi STOP sau đó cho expiry của beacon đã lưu.

Không có `cold_boot_failure_01`. Log Hand115200 bị garbled; sdkconfig thực sự
UART0/115200, không có căn cứ đổi baud hoặc kết luận IMU/RF lỗi. Soft/resync tăng
chứng minh availability chưa ổn định; không xác định duy nhất RF, service hay
parser. Không sửa RF/UART hay nới deadline theo suy đoán.

Đã kiểm tra luồng boot: GPIO27 pull-up, released qualification/press20ms, RF init
trước IMU; wake100ms, calibration settle200/window1000/deadline3000ms, stable pose
bắt buộc. Calibration terminal failure không tự retry; lỗi sample/RF đình chỉ
thu hồi control. STATUS session/peer mới buộc fresh release/Neutral/press. Không
có bộ đếm Neutral2s hay ACK chain bắt buộc mới. Mất freshness160/200ms, UART event,
parser error hoặc service/RX residence>20ms vẫn dừng và cần re-arm.

Để phân biệt ở lần cold boot tiếp theo, thêm companion29 words frozen cùng ACK,
không đổi snapshot88/wire: first observed comm cause/ages, service gap/max, last
received Hand tuple/flags và STOP source/time. Đây là phân loại điều kiện software,
không tự nhận là nguyên nhân vật lý. Một lần capture readiness kèm log Hand sẵn
có đủ xác định nhánh kế tiếp; không mở campaign reset/baud/RF thử vận may.

## B. Neutral và độ trễ

Đã đối chiếu sdkconfig/header được build của V2 cũ, không chỉ Kconfig defaults.

| Tham số | V2 đã deploy | Candidate |
|---|---:|---:|
| Neutral cả2 trục |±10°|±12°|
| Direction entry |12°|14°|
| Hysteresis |2°|2°|
| Neutral dwell |120ms|40ms/ít nhất3 acquisition20ms|
| Direction dwell |120ms|120ms|
| Sample / filter tau |20/80ms|20/80ms|
| Motor stationary |200ms valid feedback|200ms, độc lập Neutral|

Mounting capture lịch sử88 rows/44s có Neutral lệch tối đa khoảng4.95°, intended
direction ổn định thấp nhất khoảng17.21°; không phải đo noise tốc độ cao. Dịch
cả2 ngưỡng thêm2° là lựa chọn vừa phải, giữ gap, vẫn dưới intended pose; không
chọn vùng chồng lấn. Accel norm/gyro120°/s/pose/stale guards giữ nguyên.

Timing: acquisition→lọc vector alpha=dt/(80+dt)→cả2 góc vào vùng Neutral→40ms
dwell trên mẫu mới→urgent Neutral/new intent→RF/Bridge/UART→central restriction.
Sau đó hướng mới cần120ms classifier dwell và được publish khi còn fresh; actual
output chờ measured stationary200ms. Không phải giữ Neutral cho hết timer bánh;
hướng hiện tại mới nhất có thể chờ settling, không lưu queue/replay hướng cũ.
Radio/service/coast/estimator thêm latency biến thiên;80ms không phải delay cố định.

Test mô hình20°→Neutral:30°/s old540→new400ms;90°/s old320→new200ms, tính từ lúc
bắt đầu di chuyển tay mô phỏng, gồm trajectory/filter/dwell. Không phải phép đo
hardware hay cam kết physical latency. Crossing quá ngắn vẫn bị từ chối an toàn.

## C. Sửa lỗi transition đã tái hiện

Trước: direct different gesture sau khi đã chọn hướng gọi `hand_revoke`, central
cũng revoke nếu nhận direct change; trở lại Neutral khi giữ nút không đủ phục hồi.
Candidate: dừng/inhibit ngay, consume intent cũ, giữ qualified control; Hand latch
`need_neutral` và chỉ publish PRESS/no ENABLE. Không coi ambiguity là Neutral.
Về hướng cũ cũng không chạy lại. Genuine Neutral mới tăng intent, rồi deliberate
direction mới mới được xét theo stationary/freshness/gates.

Không phục hồi cùng hold sau release, true invalid/FAST_MOTION, comm loss, reset,
mode, external STOP, expiry hoặc fault. Những trường hợp đó vẫn cần nhả→valid
Neutral→nhấn mới. Turn90° completion consume intent, không tự lặp. HAND30s per
motion intent, VOICE4s, startup440/settle1000, PWM20%/CCR160, Monitor/PI/output
gates và nguồn loại trừ giữ nguyên. Startup assist cũ giữ nguyên.

## Validation / artifacts

- V2 core11 cases/3571 checks ×normal/sanitizer; actual Hand→Bridge→STM32 UART/
  output19 cases ×profiles0/1 ×normal/sanitizer=76 executions PASS.
- Classifier coupled7 cases/2862 checks ×2: slow/fast/imperfect Neutral, noise,
 4 hướng cùng hold, direct rejection/recovery/release; retained gesture296×2 PASS.
- Cap/fault6 cases/54166 checks ×2 PASS; pending change/loss/release, stale/reorder,
  mode/reset, Monitor/encoder/settle, service-gap covered.
- V1-default core13/5328 ×2, backend13/2764 ×2, actual Hand app3 cases ×2 PASS.
  Shared-core retained Voice native8 cases ×2profiles ×normal/san=32 PASS;
  không thay PC/Bridge Voice hoặc chạy hardware Voice. Decoder/cue2 Python tests PASS.
- Build STM32 đúng1 lần:37524 bytes, SHA
  `9d837730976eb2b1811d55a09e2c9363eae595326f5f3d84b520af6f4d4434d5`.
- Build Hand đúng1 lần:771360 bytes, SHA
  `f1e94cb976588b08188a392d691f50120a624ac1af8d70a4261da920e383b838`.
- STM32 không warning; Hand chỉ warning ESP-IDF BT Kconfig `visible if` đã có,
  không compiler warning. Bridge806384/c8ba16ba…47872ba giữ nguyên, không build.

Production changes: common ICR Hand semantics; Hand classifier/config/IMU config
adapter; STM32 diagnostics only; builder metadata/config overrides; focused tests
và `tools/hand_v2_capture.py`. Không sửa MotionControl, Monitor, PI, encoder, pins,
SDK version, Bridge application, PC Voice hoặc UDP format/deadlines trong task.
Các thay đổi V2 trước task vẫn được giữ, không rollback/overwrite.

V1 tag/commit/archive, V2 cũ, rollback35820 startup-assist và mọi raw evidence vẫn
giữ nguyên.8293 file hardware cũ đã rehash; preservation receipt giữ artifact hashes.
Không hardware access/flash/reset/commit/push. Deployment mới cần phê duyệt riêng.

Chưa xác minh candidate trên thiết bị: cold-boot reliability, natural transitions,
Neutral/dead-man STOP/rejected recovery, active loss/reset và fault handling vật
lý còn cần scoped bench evidence. Không nhận ground/standalone/full B2/full safety,
Motor A tuning hoặc microphone acceptance. Không tuyên bố cold-boot defect đã sửa.
