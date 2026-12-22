# Khôi phục binding và kiểm chức năng HAND/VOICE bình thường

22/12/2026 — **chuẩn bị/operator-only, chưa có kết quả hardware mới**. Ưu tiên:
khôi phục → HAND/VOICE thực tế → reliability còn thiếu → checkpoint → mới đến
obstacle. Giữ nguyên ba ứng dụng HAND-final accepted, Voice MODE_WAIT, mọi deadline,
STOP/authority/fault/Monitor. Không build/flash/readback/reset, không triển khai sensor.

Offline preparation: **12 test methods PASS**, gồm10 nhánh assembled binding-only
(VOICE→HAND, alreadyHAND, unsafe output, START mới, UART mới, stale proof, budget,
seq không tiến, identity đổi, snapshot failure), proof deadline/wrap và input/EOF.
Replay raw powered observer đã sửa vẫn PASS. `bash -n` hai launcher VOICE và
`git diff --check` PASS; không firmware diff. [Receipt và full test log](evidence/M10_HAND_FINAL/normal_restore_preparation_20261222_01/receipt.json).
Đây là mock/software, không thay kết quả hardware.

## 1. Binding sau Bridge-only restart

[Review nguyên nhân ARM refusal](M10_VOICE_NO_HT_ABORT_REVIEW_VI.md): actual
VOICE/STOPPED ACK từ QUERY không thay Bridge binding của central. Guard từ chối
Bridge boot ID mới là hợp lệ. Deployed `icr_lite.c` có hai đường recovery hiện có:
actual stationary MODE cập nhật binding/revoke epoch; accepted HAND publisher
reconciles peer identity, sau đó cần proof mới. Không ghi RAM authority hay bỏ guard.

Một Triple Click thật VOICE→HAND là bước bình thường ngắn nhất ở trạng thái cuối
đã lưu. Đây là khôi phục hoạt động sau restart, không chạy lại campaign acceptance
Triple Click. Nếu hiện đã HAND, chỉ kiểm fresh proof; không toggle dư. Không biết
live state hiện tại trước khi operator chạy lệnh dưới đây.

VM **rút vật lý**, cutoff OFF, bánh đứng yên; đóng Voice/console/debugger khác,
Hand thả/Neutral. Giữ nguyên nguồn USB Bridge đang cấp STM32; không rút USB đó.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/observe_hand_final_powered.py --binding-only
```

Enter xác nhận một lần. Khi cue yêu cầu, Triple Click **một lần**, Hand cố định,
rồi thả/Neutral. Không nghiêng để chạy motor. Nếu đã HAND, không click.
Chờ `FRESH_ACCEPTED_HAND_BINDING_OUTPUT_OFF_PASS` trong result và `PASS` trên màn hình.
Nếu ABORT/hết30s, giữ VM rời, gửi evidence path; không lặp/reset tự động.

Đây là nhánh ngắn của observer hiện có, chỉ ST-Link HOTPLUG/request-ACK RAM,
không serial/network/ARM/START/K0. Xác minh VID/PID/SN và frozen layout từ accepted
manifest; output inhibited, state IDLE/READY, faults0, authorized/STBY/CCR/PI/permit0,
encoder speed0/stationary≥200ms; START/icr_starts **delta0** (không đòi cumulative0).
Hai accepted+seq phải tiến, packet sequence/beacon khớp accepted central receipt,
session khớp epoch, RX<200ms/beacon<160ms, released/VALID/no control. Packet peer
IDs phải nhất quán giữa hai proof. Tick wrap xử lý uint32; reset/regression và lỗi
UART/parser/overflow/hard mới abort. Không coi last RX hoặc selectedVOICE đơn lẻ là
binding PASS. Không so hai lần HAL_GetTick ở hai write-site bằng tuyệt đối.

RAM xác nhận **mode thực tại central và proof accepted**, không lưu wire MODE_RESULT
để giả là correlated serial ACK. Released VALID không tự là phép đo góc Neutral;
operator giữ Neutral, calibration/NVS đã verified trước, và Hand vẫn bắt fresh
Neutral/release/press trước mọi movement. Không cho phép power chỉ từ binding PASS.
Evidence mới `hand_binding_restore_*`: snapshot+companion, raw CLI, pins, result/ABORT.

## 2. HAND thực tế — cùng một terminal

Fixture chắc/bánh nâng tự do, không người, không dây vướng bánh, cutoff VM độc lập
trong tầm tay. Giữ nguồn logic đã kiểm, không ghép USB với nguồn5V khác. Không đổi
wiring/calibration. Dùng [observer đã sửa](M10_HAND_FINAL_POWERED_REVIEW_VI.md):

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/observe_hand_final_powered.py --seconds 300
```

Enter khi VM vẫn rời. Tool chỉ mở **Hand RX**, không console Bridge; HOTPLUG RAM
quan sát, không mode/ARM/START/reset request. Chờ `ADMISSION PASS`: actual HAND,
fresh released proof, Hand cal1/Neutral, output-off/stationary. Không mở thêm console.
Sau đó cutoff OFF → nối VM → bật cutoff; nút vẫn thả. Bánh phải tiếp tục đứng yên.

Mỗi lượt: bánh dừng, thả/Neutral → nhấn mới ở Neutral → nghiêng:

| Lượt | Thao tác và kết quả cần thấy |
|---|---|
| Forward | Chạy ngắn khoảng1s; giữ góc rồi nhả deadman: bánh dừng ngay, output OFF |
| Backward | Nghiêng tăng dần từ Neutral; hai bánh lùi, nhả STOP. Entry source13°, Neutral12°; roll_rel dương theo mapping hiện tại. Kiểm usability; không suy góc đo chính xác từ log thưa |
| Left | Giữ đến central COMPLETED, rồi thả/Neutral; không held-repeat |
| Right | Tương tự, đúng hướng và COMPLETED |

Targets phải/trái RPM: F +30/+30; B −30/−30; L +30/−30; R −30/+30.
Không suy góc90° mặt đất từ bánh nâng. Observer lưu targets/PWM/encoder/generation.

**Tùy điều kiện**, chỉ khi bốn lượt ngắn tốt, fixture chắc, không kẹt/rung/bất thường
nhiệt motor/driver: một Forward liên tục, đợi cue `35s CÙNG START/generation`, nhả
STOP; nghỉ/kiểm lại, rồi một Backward tương tự nếu vẫn phù hợp. Không đổi hướng,
qua Neutral hay nhả/bấm lại để làm mới thời gian trong một lượt. Nếu không chắc
khả năng motor/driver hoặc không đủ capture budget, SKIP sustained và ghi PENDING.
Đây không phải kiểm endurance/current/thermal. Tool báo còn45s: không bắt đầu lượt
sustained mới. Không giữ tiếp nếu bất thường, kể cả chưa đạt35s.

Hoàn tất: nhả nút, chờ bánh dừng/output OFF, **cắt và rút VM**, rồi Ctrl+C đóng
observer. Capture kết thúc không tự STOP motor. Lưu evidence path và ghi quan sát
hướng/STOP, sustained PASS hay SKIP; không gõ khi đang giữ Hand.

## 3. VOICE bằng app thường

VM vẫn rời, Hand cố định/Neutral/thả, không pending command. Triple Click stationary
HAND→VOICE một lần; chạy lệnh dưới. Không mở serial Bridge, debugger, trace hay pcap
campaign. Nếu không có actual VOICE ACK, dừng; không toggle/retry để đoán mode.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
bash tools/voice/scripts/run_ready_device_mic.sh
```

Launcher hiện có nối SoftAP khi cần, profile powersave disable và runtime OFF,
kiểm route/SSID, ping và đúng một idle STOP. Cần thấy `NETWORK PASS`,
`actual Central VOICE / STOPPED / IDLE, active0, empty token`, rồi microphone READY.
STOP readiness không tự là ARM binding proof; recovery ở bước1 mới cung cấp điều đó.
Không START nếu admission lỗi. Không chờ/sử dụng first-stop trace.

Khi cả ba đạt và model/cutoff sẵn sàng: operator tự cho phép nối VM với cutoff OFF,
bật cutoff, kiểm bánh vẫn đứng yên. Lần lượt:

1. Nói **Forward**, kiểm đúng pending → gõ `/confirm ID` theo ID thật. Khi ACTIVE/
   thấy bánh quay, nói **Stop** ngay. Cần `STOP confirmed`, central VOICE/IDLE.
2. Fresh speech **Go back** → confirm ID mới → spoken Stop.
3. **Turn left** → confirm mới → actual `COMPLETED`, bánh dừng.
4. **Turn right** → confirm mới → actual `COMPLETED`, bánh dừng.
5. Nếu mọi lượt tốt, thêm Forward→Stop rồi Go back→Stop bằng speech/confirm mới.

Chờ terminal/output-off/bánh dừng giữa các lượt; không confirm sai intent/ID. Nếu
nhận sai chưa có authority: Stop hủy pending. VM vẫn OFF nếu startup/admission lỗi.

Sau VOICE liên tục tốt, kiểm switching riêng trong cùng app: không pending, bánh
dừng, **cutoff OFF**; stationary Triple Click VOICE→HAND, thả/Neutral, gõ **`/stop`
đúng một lần khi vẫn đứng yên**. Cần `STOP confirmed ... Central HAND / IDLE`.
Đây là restrictive STOP theo lệnh operator để đọc mode hiện tại, không poll trong
khi HAND chạy; không gửi ARM/START để dò mode. Thiếu ACK/UNCERTAIN: giữ/cắt VM OFF,
dừng review. Không nói/confirm Voice movement khi đang HAND. Chỉ sau ACK mới bật
cutoff, một HAND Forward ngắn +release STOP nếu điều kiện tốt. Lại bánh dừng/
cutoffOFF, stationary Triple Click HAND→VOICE, thả/Neutral, **`/stop` một lần**;
cần `Central VOICE / IDLE` trước khi bật cutoff và fresh speech/confirm. Fresh ARM
phải thực sự AUTHORIZED VOICE và stationary gate trước START. Một Forward→spoken
STOP xác nhận continued operation. Không tự reuse pending/token.

MODE_WAIT chỉ cho explicit HAND-mode ARM refusal/no START/no uncertain authority;
fresh speech+manual confirmation sau trở lại VOICE, không cần /resume, không polling
STOP trong HAND. **Không dùng MODE_WAIT để xóa genuine BLOCKED/UNCERTAIN**. Nếu mode
ACK không có sẵn mà app chỉ Listening, đó không phải mode proof; giữ cutoffOFF.
App hiện không subscribe mode notification khi idle: STOP ACK trên đây chứng minh
actual selected mode tại thời điểm STOP, không giả là correlated MODE_RESULT wire
capture. Cơ chế binding cần fresh accepted HAND proof ở bước1, không thay bằng STOP.

Cuối lượt: spoken Stop hoặc `/stop` nếu cần, bánh dừng, cutoffOFF/rútVM, rồi `/quit`.
Giữ normal `voice_normal_*` đầy đủ: events, readiness STOP trace, network receipts,
actual exit. Ghi riêng physical observations; event log không tự chứng minh rotation.

## 4. Quy tắc dừng và closeout

Genuine BLOCKED/UNCERTAIN, fault, authority failure, phản hồi/chiều quay bất thường:
**nhả deadman, cắt/rút VM ngay**, `/stop` hoặc `/quit` khi an toàn; không /resume,
auto retry hay tăng deadline. Giữ raw/result/ABORT nguyên trạng, gửi đúng evidence
path và thao tác ngay trước lỗi. Không lặp powered test chỉ để tái hiện.

Chưa có hardware PASS mới. Sau review kết quả mới cập nhật scoped acceptance và
selective local checkpoint, không push. Giữ các failure cũ, F-01 hardware incomplete,
IWDG/CPU-hang deferred, feedback silence/batching reliability unresolved. Không tuyên
bố reliability đã sửa từ một lượt tốt; powered ground/physical90° không được suy
từ lượt bánh nâng. Obstacle physical acquisition vẫn deferred/STM32_OBSTACLE=0.
