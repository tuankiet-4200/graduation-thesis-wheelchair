# HAND communication runtime — 15/12/2026

**Superseded by hardware regression:37980 flashed/full readback PASS, readiness
functional FAIL. No powered admission; do not follow the old powered continuation.**
Raw334 paired records show soft+737/resync+736, service max23ms/RX max21ms.
[Current regression review and scoped C proposal](B_LITE_HAND_RX_RUNTIME_REGRESSION_REVIEW.md).
No corrective firmware implementation/build yet. The software closeout below is
historical; all original artifacts and raw evidence remain preserved.

**Sửa một lỗi scheduling đã tái hiện; host/one STM32 build PASS. Candidate chưa
flash/hardware-verified; chưa kết luận mọi incident vật lý đã được giải quyết.**
[Manifest](evidence/B_LITE/HAND_INTERACTIVE_V2/rx_frame_completion_20261215_01/final_manifest.json),
[runbook](B_LITE_HAND_RX_FRAME_RUNBOOK.md),
[raw review](evidence/B_LITE/HAND_INTERACTIVE_V2/runtime_review_20261215_01/review.json).

## Evidence và root-cause scope

Đã decode/rehash192 snapshot88 +192 companion29 của comparison `compare_wg_dz1qn`,
tất cả khớp raw CLI/ACK. Quiet1 endpoint trước/1 sau, live190 samples; source thật
sự tiến, không START/outputs/fault. Các status COMPLETE gốc giữ nguyên.

| Interval | STM time | soft/resync | accepted/rejected | UART/parser/overflow delta | Wire STOP delta |
|---|---:|---|---|---|---:|
| Quiet |61084ms|+8/+8|+2976/+38|0/0/0|0|
| Live polling |59266ms|+4/+4|+2905/+23|0/0/0|0|

Quiet last cause4 ở111547,10904ms trước endpoint122451: không thể quy event này
cho lần đọc endpoint. SWD polling không phải điều kiện cần; tỷ lệ7.858 so với4.050
không chứng minh polling cải thiện độ ổn định từ chỉ một pair. Service max17 tồn
tại cả hai đoạn. Live có3 residence mới và1 primary proof expiry;8 quiet events
chỉ có endpoint/latest cause4, **không gán cả8 là residence khi không có lịch sử**.
Không có Bridge STOP mới trong comparison; Bridge STOP không phải điều kiện cần
để lỗi receiver/proof xuất hiện.6 Bridge STOP ở capture trước vẫn chưa có subtype.

Confirmed location: internal STM RX residence quá20ms và original proof không
tiến kịp. Recent sample/RX không renew beacon gốc. Live expiry175437 có last
accepted175384/beacon175277: admission age107ms, còn53ms đến expiry160ms. Tương
tự capture trước admission114/117ms. Admission120/RX200/beacon160 bảo vệ đúng;
không kéo deadline hoặc đổi timestamp sang arrival để giấu lỗi.

Confirmed/reproduced scheduler failure: frame wire49 bytes, nominal UART slice64.
HELLO + released Hand report hợp lệ98 bytes có thể đến liên tiếp trên115200/8N1
trong<9ms. Với service tại17ms rồi34ms, code cũ xử lý64 byte, để34 byte cuối của
report dở qua feedback/publication. Lần sau tuổi cuối frame vượt20ms dù không có
UART error và measured service interval không quá17ms. Cùng regression yêu cầu
nhận đủ98 byte fail trên source cũ, pass trên source mới.

Đây là lỗi cắt frame do work slicing tái hiện bằng actual UART/parser/core, không
phải phép đo CPU cost hay chứng minh waveform của từng physical incident. Byte
timestamps/queue depth/phase costs cũ không được lưu tại mỗi event. Candidate
loại bỏ một cơ chế drop nội bộ có căn cứ; hardware vẫn phải kiểm chứng.

Source V1 checkpoint so với current: console_poll/status_report, Hand status
handler, Bridge status/receive/take, RF poll/event giữ nguyên. V1 rehearsal từng
có41 soft events/180s; scoped physical motion PASS không đồng nghĩa communication
stability PASS. Không gọi đây là transport regression mới do classifier V2.

## Sửa đổi nhỏ ở STM32

Sau64 byte nominal, chỉ hoàn tất **frame đang dở**, tối đa49 byte đuôi, tổng≤113.
Phần đuôi chỉ được đọc thêm khi elapsed RX service<20ms; dừng ngay khi frame đó
kết thúc. Không drain thêm frame tiếp theo trong extension và không loop vô hạn.

Original per-byte age>20, parser CRC/schema, service>20, admission120, expiry160,
RX200, STOP/fault checks trước/sau byte vẫn giữ nguyên. Nếu deadline bị vượt trong
lúc làm việc, guard cũ vẫn reject/revoke. Time check không phải WCET guarantee;
workload/interrupt có thể vượt điểm kiểm tra và phải fail closed. Feedback vẫn
được service sau bounded slice; không thêm queue/authority replay/auto-rearm.
HAND30s/VOICE4s/turn90/PWM20%/Motor Monitor/startup440/stationary200 giữ nguyên.

Snapshot88/wire3 giữ nguyên. Companion version0xB2D20002 tăng29→45 words, thêm
queue/oldest age maxima, slice bytes/time maxima, tail batch/byte counts, leftover
maximum, last first-residence depth/byte timestamp/event time, feedback/publication
time maxima và accepted RX/beacon, received beacon/live flag. Maxima tích lũy từ
boot, không chứng nhận WCET; publication max có thể lag một publication. Last
residence record không được ghép với incident proof mới nếu timestamp không khớp.
New helper đọc schema từ manifest; old captures phải dùng old manifest29 words.

Changed production files: `ICR/Src/icr_stm32.c`, `ICR/Inc/icr_stm32.h`,
`ICRMotion/Src/icr_motion_hw.c`, `ICRMotion/Inc/icr_motion_hw.h`; builder chỉ cập nhật
diagnostic schema metadata. Không thay Hand/Bridge/common ICR/codec/UDPv2, PI,
Monitor, sensor, peripheral/pin/clock/priority/config hoặc classifier.

## Hai lần nhập mode hand

Latest console: host ghi hai lần gửi cách10.65s; chỉ nhận MODE_RESULT request1.
`mode_seq` chỉ tăng khi `vbl_mode` thật sự queue được transaction. `vbl_reset`
giữ sequence; queued/awaiting timeout không đặt về0. Bridge forward MODE ưu tiên
sau STOP; central kiểm session/beacon/sequence/stationary và sinh RESULT. Bridge
chỉ log RESULT khi hand0/sequence khớp transaction đang awaiting.

Focused tests actual console function xác nhận:

- Dòng sạch đầu tiên với context fresh: queue request1.
- Không có context: warning, không cấp request; lần sau có thể vẫn request1.
- Partial line overflow có thể nuốt dòng tiếp theo **không warning**, rồi dòng
  thứ hai queue1. Đây là một đường tái hiện khả dĩ, chưa chứng minh noise/overflow
  đã xảy ra trên thiết bị.
- Transaction đã cấp1 bị timeout: sequence vẫn1; lần tiếp theo cấp2, late RESULT
  không phục hồi transaction. Không thể đơn giản gọi request1 là replay/ACK retry.

Log cũ không có raw Bridge RX/line/overflow/context/queued/sent timestamps, nên
không kết luận lần đầu dropped/delayed/rejected/processed-no-ACK. UART0 VFS SDK
v5.4.1 nonblocking và parser đã được kiểm nguồn; không tìm thấy bằng chứng một
blocking read giải thích cả console và central queue. Cũng không chứng minh hai
triệu chứng chung root cause. Bridge giữ nguyên; runbook thêm newline prelude và
exact TX byte count để đồng bộ line, **chỉ là workaround, chưa hardware-validated**.

Nếu còn tái hiện sau lần kiểm candidate: exact gap là queue phase/age ở STM (nay
có thêm fields), và Bridge cần trace subtype STOP/console-input→allocation→UART→
RESULT cùng beacon-keyed status-RF-return timing. Không lặp generic SWD comparison
hay cold-boot campaign; capture mới phải trả lời đúng các gap đó trước sửa tiếp.

## Verification và artifacts

- Before-fails/after-passes cùng input98 byte/schedule; proof expiry và uint32
  rollover;4 console cases ×normal/sanitizer:14 executions PASS.
- Tail safety5 cases(STOP/no replay, CRC, residence21, elapsed20 budget, proof
  expiry trong tail) ×profiles0/1 ×normal/sanitizer:20 executions PASS.
- HAND actual UART/output19×2profiles×normal/san=76 PASS; shared Voice UART8×2=16
  với V2/Hand30 flags; default UART8×2=16 PASS. Decoder2 Python tests PASS.
- Chỉ1 STM32 build: **37980 bytes**, SHA256
  `3868e2fb3b0eaf19bd8e61f0a4bcc34493ce6df77ee2ce40de707fc111dab505`, không warning.
- Hand771360/f1e94cb9…83b838, Bridge806384/c8ba16ba…47872ba giữ nguyên;0 ESP builds.
  Deployed STM3237524/9d837730…4434d5, V1 tag/archive và mọi old artifacts/raw đều
  được rehash/preserve. Không commit/push/device access/flash/reset.

Các timing của host test được inject rõ ràng, không phải physical measurements.
Logs lỗi fixture ban đầu giữ nguyên; không nới guard để làm test pass.

## Hardware acceptance còn thiếu

Sau deployment riêng: đúng STM32 readback mới, một released-Neutral baseline120s
không unintended soft/resync/session retirement/Bridge STOP mới, UART/parser/
overflow/fault0 delta, source/accepted advancing, outputs0. Tiếp đó chỉ khi baseline
được chấp nhận: một wheels-raised natural held4-direction chain qua Neutral,
ordinary rejection→Neutral mới→hướng mới phục hồi cùng hold, Neutral/dead-man STOP;
không stale restart/unsafe reversal. Genuine loss/expiry/fault vẫn bắt fresh press.
Đo queue/proof/phase fields mới để xác minh correction chứ không chỉ nhìn counter.

Không đóng actual active-loss/reset,30s expiry/full90deg, ground/standalone/fullB2
hay toàn bộ safety nếu chưa có evidence riêng. VOICE hardware tiếp tục deferred.
Nếu baseline còn incident, dừng với một capture mới này; không tự tăng budget,
deadline, reset/reflash loop hoặc thử powered nhiều lần.
