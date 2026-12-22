> **Latest:** đã có thêm PNLyMW/KhQm4F. Không lặp powered normal test được đề nghị ở section cuối để chỉ tái hiện lỗi. Xem [review ba session và một phép đo VM-OFF có mục tiêu](M10_VOICE_POST_HAND_FINAL_REVIEW_VI.md).

# Review powered HAND s0erumvj và VOICE 9V9oMf — 22/12/2026

Review offline, VM OFF; không hardware/build/flash/reset/readback hoặc đổi deadline.
[Inventory 15 file raw](evidence/M10_HAND_FINAL/powered_review_20261222_01/raw_inventory.json)
và [review máy đọc được](evidence/M10_HAND_FINAL/powered_review_20261222_01/review.json).
Giữ nguyên HAND ABORT/result và VOICE UNCERTAIN/BLOCKED/actual_exit2; VOICE session
không có ABORT.json nên không tạo receipt ABORT giả. Source observer chạy lúc đó
đã khớp pin và được lưu `before_observer.py` trước khi sửa.

## HAND: host expectation sai, không phải lệch timestamp

53 samples. Snapshot cuối tick3100250, companion tick3100250, cùng ACK55; decode
lại raw CubeProgrammer journal khớp toàn bộ JSON. Không phải ghép hai capture ACK.

| Trường | Giá trị lúc observer abort |
|---|---|
| ICR/state/authority | RUNNING2, command Forward1, authorized1, inhibited0 |
| START | starts=icr_starts=2, generation2, start_ms3100161; sample sau89ms |
| Target phải/trái | +30000/+30000 millirpm |
| Output | STBY1, CCR1=92/CCR2=84, PI mask3, drive_permit1 |
| Feedback | valid1, speed phải7.714/trái11.142RPM, Monitor1/reason0, first_valid0, fault0 |
| Hand companion | selected1, control1, neutral0, released1, flags7, command1, intent1 |
| Proof | accepted_live1, đúng session, RX age7ms, beacon age28ms |
| Hand console gần nhất | FORWARD/cal1, nút raw0/db2/ACTIVE, roll_rel−20.2°, age≈125ms |

Predicate sai là `h['released']==0`. Deployed source đã hash-match build record:
`icr_motion_hw.c` publish `.released=r->released`. Trong `icr_lite.c`, biến đó giữ
qualification đã có release proof để cho phép fresh press; active HAND **cần nó
là true**. Nó không mô tả mức deadman hiện tại. Packet flags7 là VALID1|ENABLE2|
PRESS4 và raw/db console xác nhận đang giữ. Vì thế ABORT này do observer mới hiểu
sai semantics; không có control violation trong snapshot gây lỗi.

Sửa duy nhất host observer: active phải có latch1 **và flags7**, control1 và
command khớp; giữ các guard source/session/age, output/PI/fault, generation và
no-restart. Fixture mock cũ cũng hiểu sai latch nên không bắt lỗi; đã chỉnh fixture
theo source, thêm retained raw replay và các negative case latch0/missing PRESS/
ENABLE/VALID/control/command. **9 focused tests PASS**, gồm replay đủ53 samples,
không hardware hoặc compiler invocation. Không xóa/đổi ABORT cũ thành PASS.

Có hai START, không chỉ một: lần1 start3096575→STOP3096606 =31ms, stop_source1
(HAND); tiếp theo proof-expiry diagnostic ở3096729, muộn123ms sau STOP. Không
gán STOP đầu cho proof expiry muộn hơn; raw không đo GPIO/STOP producer đủ để
chốt trigger duy nhất. Console sau đó có NEED_RELEASE rồi released/Neutral và
press mới trước lần2. CLICK ELIGIBILITY_LOST khi cố ý tilt là observer gesture
Neutral mất eligibility, không phải mode-switch request hay bằng chứng lỗi mới.

Endpoint counter deltas: starts/icr_starts+2, stops+2, soft/resync+2, hard/UART/
parser/overflow không tăng. Lần1 quá ngắn nên polling không bắt ACTIVE; lần2 có
ACTIVE/output/encoder evidence. Operator xác nhận HAND movement vật lý; không
claim đã instrument đủ4 hướng, release STOP latency, Backward13° hoặc sustained
35s. Capture kết thúc còn ACTIVE, không có post-abort settled-off sample trong
session này; không bịa thời điểm cắt VM hay physical ending.

## VOICE: tái hiện feedback-silence limitation

Fresh readiness STOP RTT31.357ms, actual VOICE/IDLE; profile `disable` và runtime
`Power save: off` trênwlo1 đều PASS. Microphone READY, Forward nhận đúng. Một
confirmation và một START ACCEPTED; các Forward nói sau BLOCKED không tạo thêm
START. Operator xác nhận bánh quay, giữ là physical actuation observation.

| Mốc | Host monotonic / kết quả |
|---|---|
| ARM | send18656.266013, AUTHORIZED RTT120.927ms |
| START | send18656.387064, ACK18656.409360; RTT22.296ms, VOICE/ACTIVE2, report3278226 |
| KEEP | request3..10, tám lần gửi; khoảng53.127–53.843ms; first responses cho3/4/6/7 |
| KEEP RTT có reply | 26.751 /107.179 /37.063 /15.930ms |
| Feedback cuối | accepted18656.672200599, report3278492, VOICE/ACTIVE, đúng token/session/epoch |
| Guard check | 18656.822199947; **gap149.999ms ≥148ms**; ≈412.840ms sau START ACK |
| UNCERTAIN event | UTC17:17:48.348719 ngày21/12; context retired, best-effort STOP/CLOSE theo source |

Feedback diagnostics accepted8; wrong session/source, unknown request, context,
age, nonadvancing report và elapsed-regression counters đều0. Không có evidence
valid received feedback bị bộ lọc loại. Estimated max accepted age210.349ms không
phải RTT đo từ pcap và không thay thế receipt-gap guard. Các KEEP thiếu first
reply không tự chứng minh mỗi packet mất: publisher có asynchronous STATUS và
request_trace không chứa mọi datagram.

So với `voice_normal_OaBNA3`: cùng symptom gap150.024ms vượt148ms, feedbackaccepted28,
discard counters0, powersaveOFF và subsequent STOP ACK. Đây là recurrence thật;
không phải intentional HAND ARM refusal/MODE_WAIT hay microphone startup failure.
Không có pcap/per-hop/RAM đồng thời trong lượt mới nên boundary proven chỉ là
**PC không nhận/chấp nhận được feedback mới trong khoảng guard**. Chưa phân biệt
STM32 production/UART/Bridge retirement hoặc forwarding/UDP/network/host delivery.
Không kết luận do HAND RF expiry, UART recovery hay mode switching.

Operator đã bắt đầu nói Stop khoảng47.85ms sau START ACK. Audio Stop18656.457211
→18657.077211; ASR18657.376802→18658.181956, tức inference Stop chỉ bắt đầu sau
UNCERTAIN. Không có Whisper inference overlap với khoảng silence này; KEEP cadence
cũng không cho thấy owner stall148ms. Vẫn không loại trừ mọi host/network scheduling
delay vì không có packet/kernel timing. Không đổi4threads hoặc timing từ suy đoán.

Priority-mailbox STOP ACK tại18658.203949, RTT18.475ms, centralVOICE/IDLE, đã sau
UNCERTAIN≈1.38s. Transcript Stop. cùng chronology hỗ trợ speech priority path;
mailbox label gộp speech/keyboard nên không khẳng định exclusive origin. **Không
claim active spoken STOP acceptance hoặc cause/tick STOP trung tâm thực tế.**
Ctrl+C/EOF cleanup STOP RTT24.933ms; BLOCKED không tự clear/restart. Worker exits0,
first_exception/unhandled_timeout null, ASR timeout serial0; cuối shutdown ghi
worker not alive không phải bằng chứng worker crash gây feedback silence trước đó.

## Đúng một lượt VOICE tiếp theo, không campaign mới

Có thể chuẩn bị một functional trial có cutoff trên bánh nâng, không rider/ground/
long-run; không coi đó là root-cause fix. Không cần chạy lại HAND observer, serial,
SWD, mode stress hay trace. Dùng nguyên normal wrapper và các guard hiện tại.

1. VM rút/cutoffOFF, Hand thả/Neutral; giữ VOICE nếu đã chọn. Chỉ khi đang HAND mới
   Triple Click stationary/VM-OFF sang VOICE. Đóng app/observer/debugger cũ.
2. Chạy command dưới; chờ actual central VOICE/STOPPED/IDLE và mic READY. Wrapper
   tự verify current Wi-Fi/profile/runtime powersave; lỗi thì VM vẫn rời và dừng.
3. Kê chắc/bánh nâng, cutoff trong tầm tay. NốiVM với cutoffOFF→ON, kiểm bánh đứng
   yên. Một Forward mới, đúng pending, manual `/confirm ID` đúngID. Nói Stop ngay
   khi bánh quay. Không thêm movement hoặc thao tác Hand trong lượt VOICE này.
4. UNCERTAIN/BLOCKED/abnormal: cắt/rútVM **ngay**, không đợi ASR; `/stop` fallback
   nếu cần, không `/resume`/reconfirm/retry. Nếu STOP bình thường: bánh dừng rồi
   cắt/rútVM, `/quit`. Giữ logdir và operator observations; chỉ review sau lượt.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
bash tools/voice/scripts/run_ready_device_mic.sh
```

Nếu tái hiện thì kết thúc đúng lượt đó, không tiếp tục tìm một lần PASS. Chưa có
actionable firmware correction từ evidence mới; không increase timeout, suppress
UNCERTAIN, reset/redeploy hoặc coi một lần thành công sau đó là reliability fixed.
Deployed identities, rollback, historical failures và các functional closeout cũ
giữ nguyên. IWDG/obstacle0/ground-turn/thermal limitations vẫn còn.
