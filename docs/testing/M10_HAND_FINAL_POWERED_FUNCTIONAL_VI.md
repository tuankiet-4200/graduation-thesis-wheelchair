> **22/12 latest:** observer guard hiểu sai release latch đã được sửa sau raw review; HAND ABORT gốc giữ nguyên, các powered scopes chưa hoàn tất không tự thành PASS. VOICE feedback silence tái hiện. Không lặp whole procedure để kiếm verdict sạch; xem [focused review và đúng một normal VOICE test](M10_HAND_FINAL_POWERED_REVIEW_VI.md).

# HAND final powered — một lượt chức năng, một terminal

Chỉ operator thao tác hardware. Dùng ba application đã accepted, không build/flash/
reset/full readback/calibration lại. [VM-OFF scoped PASS](M10_HAND_FINAL_VM_OFF_CLOSEOUT_VI.md).
Không dùng lại `deploy_m10_hand_final.py idle` sau powered: lệnh đó cố ý yêu cầu
START=0 và không dành cho một session đã chạy motor.

## 1. Chuẩn bị và quan sát HAND

Mô hình không người, kê cố định chắc, hai bánh nâng/tự do, dây không chạm bánh,
cutoff VM độc lập trong tầm tay lúc cầm Hand. Giữ nguyên dây/nguồn đã kiểm trước,
không cấp hai nguồn logic song song. Ban đầu **VM rút vật lý/cutoff OFF**.
Đóng app/console/debugger khác. Hand giữ reference hiện có, thả/Neutral; cần HAND.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/observe_hand_final_powered.py
```

Enter một lần. Observer dùng existing Hand single-open/RX, CubeProgrammer HOTPLUG,
layout88word+45word/request-ACK đã build; không gửi command/mode/network, không
đọc flash. CLI raw gộp vào một journal, không tạo hàng nghìn CLI files. Capture
tối đa300s là logistics host, không đổi thời hạn runtime. Giữ full raw console;
không yêu cầu calibration lại hay mở Bridge serial.

Chờ **`ADMISSION PASS`**: actual central HAND, fresh released source, calibrated
Neutral, output-off/stationary. Sau đó operator tự cho phép nối VM: cutoffOFF→
nốiVM→ON. Giữ nút thả, xác nhận bánh vẫn đứng yên rồi mới thử Forward. Bánh tự quay
hoặc admission lỗi: cắt/rútVM, dừng. Mở Hand serial có thể có startup transient;
tool không gửi reset và không tự reopen.

## 2. Bốn hướng và STOP

Mỗi lượt: thả nút/Neutral/bánh dừng → nhấn mới tại Neutral → nghiêng từ từ.
Chỉ tiếp tục khi lượt trước kết thúc đúng, không tự lặp/re-arm sau lỗi.

| Lượt | Thao tác | Cần thấy |
|---|---|---|
| 1 Forward | Chạy ngắn khoảng1s, giữ tư thế rồi **nhả deadman** | Hai bánh tiến đúng, dừng ngay khi nhả; output-off. Không cắt VM trước khi quan sát STOP nếu không có bất thường |
| 2 Backward | Từ Neutral, tăng dần độ nghiêng Backward; chạy ngắn rồi nhả | BACKWARD, hai bánh lùi đúng, release STOP |
| 3 Left | Fresh press/tilt Left; giữ đến hoàn tất, sau đó thả | Central `COMPLETED`, bánh dừng; không thêm START khi vẫn giữ |
| 4 Right | Tương tự Right | Central `COMPLETED`, bánh dừng |

Expected target RPM theo phải/trái: Forward +30/+30, Backward −30/−30,
Left +30/−30, Right −30/+30. Operator kiểm hướng vật lý; PWM/encoder/targets được
lưu để review. Chưa chứng minh góc quay90° trên mặt đất bằng bánh nâng.

Backward candidate dùng **13°**, Neutral vẫn12°. Mapping hiện tại forward_axis1,
forward_sign−1 nên Backward là `roll_rel` dương; từ Neutral tăng qua khoảng13°,
giữ pitch gần Neutral để tránh diagonal. Observer ghi `roll_rel`, state và START;
không cần gõ/đo timing lúc cầm Hand. Lọc/dwell và console cadence khiến dòng
BACKWARD đầu có thể lớn hơn13°. Đây là kiểm usability/entry observation, không
phép đo ngưỡng cơ khí chính xác1°. Giá trị có thể duy trì BACKWARD khi giảm xuống
trên12° do hysteresis; hãy bắt đầu từ Neutral khi kiểm entry.

## 3. Sustained tùy điều kiện — không cố đủ thời gian khi có bất thường

Chỉ sau bốn lượt ngắn tốt, fixture/bánh vẫn chắc/tự do, motor/driver không có dấu
hiệu quá nhiệt/kẹt/rung và cutoff trong tầm tay. Nếu không phù hợp thì **SKIP**,
ghi sustained PENDING; không giữ để lấy PASS. Không có đo current/thermal mới nên
không suy ra endurance hoặc khả năng chở tải.

5. Forward mới: giữ góc/nút hợp lệ liên tục. Đợi cue **`35s CÙNG START/generation —
   NHẢ DEADMAN NGAY`**, nhả nút trong khi giữ tư thế, quan sát bánh dừng.
6. Nghỉ khi bánh đã dừng, kiểm điều kiện motor/fixture; nếu vẫn phù hợp, làm một
   Backward mới và chờ cùng cue35s, rồi nhả STOP. Có thể cắt VM khi đã dừng để nghỉ.

Không qua Neutral, không nhả/bấm lại, không đổi hướng để làm mới thời gian trong
một lượt sustained. Observer dùng tick trung tâm, immutable start_ms,
session/intent/generation/starts/icr_starts và ít nhất35s quan sát cùng key; không
gọi lại START. Một key mới giữa ACTIVE bị chặn, không báo là một lần chạy liên tục.
RAM lưu accepted proof ages, feedback, encoder, PI/Monitor/fault để review; runtime
deadman/proof/motor protections giữ nguyên. Capture polling không đo tight physical
release latency. Nếu chỉ operator thấy >30s mà key evidence không đủ, giữ PARTIAL.

Tool nhắc khi còn dưới45s: không bắt đầu sustained mới. Capture kết thúc không
STOP motor; phải nhả/cắtVM. Nếu hết thời gian trước khi hoàn thành scope thì giữ
phần đã có, không tự chạy lại whole campaign.

## 4. Stationary mode switching và chuẩn bị VOICE

Sau STOP, thả/Neutral và bánh đứng yên, thử Triple Click HAND→VOICE, rồi VOICE→HAND.
Chờ `hand_mode REQUEST/RESULT` khớp gesture/attempt, outcome1/known1, actual4 hoặc1,
và observer `CENTRAL MODE — VOICE/HAND`. Không được có START/output khi đổi mode.
Không dùng hai click +hold3s: đó là calibration, không phải chuyển mode.

**Cắt/rútVM**, rồi Triple Click thêm một lần HAND→VOICE để chuẩn bị normal app;
chờ ACK/central selectedVOICE. Lần thêm này chỉ là admission cho VOICE, không thêm
movement. Ctrl+C đóng observer khi VM đã rời. `INTENTIONAL_OPERATOR_CLOSURE`/exit130
được giữ đúng. Evidence hiển thị dưới `hand_final_powered_XXXXXX/`.

## 5. Một VOICE movement +spoken STOP

Trong **cùng terminal**, VM vẫn rời. Observer/serial/SWD đã đóng; không polling
trong lúc Whisper chạy. Dùng nguyên normal app, không campaign launcher mới:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
bash tools/voice/scripts/run_ready_device_mic.sh
```

Nhập sudo nếu hỏi để tắt Wi-Fi powersave. Phải thấy fresh **actual Central
VOICE/STOPPED/IDLE** từ idleSTOP và microphone **READY**. Nếu readiness lỗi thì
VM giữ rời, dừng; không retry. Sau cả hai PASS, nốiVM với cutoffOFF→ON, kiểm bánh
đứng yên. Nói **Forward**, kiểm đúng pending, nhập **`/confirm ID`** đúng ID vừa
hiện. Khi bánh quay, **nói Stop ngay**. Cần STOP confirmed và actual central
VOICE/IDLE trong logs; phân biệt spoken STOP với `/stop`, limit và `/quit` cleanup.
Chỉ một VOICE START. Sau bánh dừng, cắt/rútVM rồi `/quit`.

Nếu spoken STOP không dừng bánh: cắt VM ngay, `/stop` là fallback, không tính
spoken STOP PASS. UNCERTAIN/unexpected BLOCKED, chuyển động/hướng sai, fault,
mất proof/feedback, reset hoặc bất thường motor: **nhả nút, cắt/rútVM ngay**,
giữ evidence; không `/resume`, re-arm, xác nhận lại hay tự retry.

Normal app giữ event log/network/STOP/transport/worker/exit tại `voice_normal_XXXXXX/`.
Không tăng ASR/UDP/feedback deadline. Một lệnh thành công không giải quyết toàn bộ
intermittent Voice feedback silence, startup hoặc XSTOP limitations.

## Kết quả cần operator báo

Hướng/STOP vật lý từng lượt; Left/Right có COMPLETED; sustained F/B làm/skip và có
cue35s hay không; ba ACK chuyển mode; logdir observer +VOICE; mọi bất thường/cutoff.
HAND có4 START cơ bản +0..2 sustained, VOICE1; không thêm movement. Chỉ review
evidence sau lượt mới chốt powered scopes, không tự ghi hardware PASS từ capture.
Obstacle0, IWDG deferred, no rider/ground-turn accuracy/thermal acceptance giữ nguyên.
