**Latest20December — this proposed functional attempt has been performed.**
[1yw99m review](M10_VOICE_POWERED_FEEDBACK_SILENCE_REVIEW_VI.md): operator-observed
actuation, powered control INCOMPLETE after148ms feedback silence; no active
spoken STOP. Do not rerun this procedure blindly. VM stays disconnected; next
passive-capture-assisted attempt is a separate proposal pending review/approval.
The procedure below is retained as history, not fresh powered authorization.

# Đề nghị một lượt VOICE Forward →spoken Stop, bánh nâng

20/12/2026. **PREPARED FOR OPERATOR REVIEW / powered approval riêng còn pending.**
Không có hardware execution bởi Codex. VM giữ rời đến khi operator được duyệt và
đến đúng bước nối dưới đây. Reuse [microphone hardware PASS](M10_VOICE_MIC_HARDWARE_CLOSEOUT_VI.md);
không lặp bốn pending/cancel, không firmware change/build/flash/reset/readback.

## Phạm vi duy nhất

Một Forward được operator confirm, quan sát cả hai bánh quay đúng, nói Stop ngay
khi thấy quay, actual central STOPPED/IDLE rồi output-off theo chức năng/physical
settling. Không Backward/turn/retry. Giới hạn một START là **operator procedure**;
standalone app không có supervisor đếm START: tuyệt đối không `/confirm` lần hai.
Không giả là firmware motion limit hay one-attempt marker mới.

Giữ actual RF5/Hand diagnostic/STM32 F-01 OBSTACLE0 và PC4-thread checkpointed.
VOICE cap4s, KEEP/freshness, confirmation10s, ASR/freshness2s, watchdog/Monitor/
fault guards hiện có giữ nguyên. Cap4s là fallback, không thay kiểm spoken STOP.
Không independent CPU-hang watchdog hoặc obstacle protection mới được claim.

## Chuẩn bị vật lý — operator

- Fixture chắc, bánh chủ động nâng khỏi mặt sàn, không người ngồi; dây không chạm
  bánh; cutoff VM ngay trong tầm tay. Giữ nguồn/wiring đã dùng cho HAND ground,
  không thêm external logic5V song song USB hay đổi GPIO/encoder.
- Deadman thả/Hand Neutral; VM rời, cutoff OFF. Không fault hiện hữu/boot-loop/
  nguồn nóng bất thường. Nếu có bất thường, không clear/reset để tiếp tục.
- Giữ đúng Wi-Fi wheelchair-b-lite và powersave-off đã cấu hình. Chỉ app Voice
  này chạy; không F-01, capture-budget campaign, serial console hoặc UDP client
  khác tranh session. Chỉ stationary switching; không switch khi ACTIVE.

## Một terminal — lệnh và thao tác

**1. VM vẫn rời.** Nếu đang HAND, dùng Triple tự nhiên đã verified để về VOICE,
Hand stationary/Neutral, rồi thả nút. Không toggle nếu đã VOICE. Kiểm ACK mới:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
PYTHONPATH="$PWD/tools/voice" /home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u -m voice_control --text Stop --udp 192.168.4.1:8765 --device-profile B_LITE_DEVICE --udp-timeout 0.15
```

Yêu cầu ACK, authority STOPPED, mode VOICE, state IDLE, active0/empty token.
Đây là fresh mode/admission check, không mic-only retest. Nếu timeout/HAND/FAULT,
dừng, không retry hoặc tự tăng timeout.

**2. Mở đúng app hiện có; ghi lại evidence path hiện ở đầu:**

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash tools/voice/scripts/run_device_mic.sh
```

WAIT VOICE READY/Listening. Startup tự nhiên của app cần thiết, không lặp bài
bốn hướng. Chưa nói movement hoặc nhập confirmation; không pending trước nối VM.
READY chỉ là microphone, không actual mode ACK.

**3. Chỉ sau approval powered:** cutoff OFF→nối VM→bật cutoff ON. Quan sát powered
idle: hai bánh đứng yên, không twitch/reset/nguồn bất thường. Cutoff luôn với được.
Không cần gõ Enter hoặc attestation khi đang thao tác nguồn.

**4. ACTION duy nhất:** nói **Forward** một lần. Kiểm đúng FORWARD pending và ID
hiện tại; tự gõ **`/confirm ID`** một lần trong10s (app mới thường1, phải theo màn
hình). Không pretype/auto-confirm. Sai intent hoặc pending hết hạn: không confirm,
`/stop`, cắt/rút VM và giữ log; không thêm movement để hoàn thành lượt.

**5. Khi actual `ACTIVE — STM32 ACCEPTED`/bánh bắt đầu quay:** nói **Stop ngay khi
thấy hai bánh quay**. Không đợi LIMIT, không nói một hướng khác. Yêu cầu `STOP
confirmed`, cả hai bánh dừng khi VM vẫn ON. Giữ Hand/deadman thả xuyên suốt.
Mic vẫn nghe ACTIVE; spoken STOP có latency ASR, không là physical emergency cutoff.

Nếu không dừng, chiều sai, LIMIT/timeout/UNCERTAIN/fault/worker unhealthy: cắt VM
ngay, rút VM; `/stop` chỉ là fallback phần mềm nếu thuận tiện, không trì hoãn cutoff
để gõ. Keyboard STOP/LIMIT/communication expiry/shutdown không được ghi là speech
STOP PASS. Không `/confirm2`, không `/resume`, không K0/reset hoặc thử lại.

**6. Sau STOP confirmed/bánh đứng:** chờ bánh đứng yên hoàn toàn, cutoff OFF và rút
VM trước, rồi `/quit`. Không typing khi thao tác cutoff. Gửi directory log và bốn
observation ngắn: cả hai bánh quay Forward? dừng sau nói Stop khi VM còn ON? có
LIMIT/keyboard fallback/fault không? VM đã rút? Không tự gán physical timestamps.

## Offline review sau lượt — không thêm hardware

Đối chiếu đúng một ARM/START ACCEPTED, intended FORWARD, KEEP/central reports,
STOP transcript/ASR completion và request trace STOP; kiểm STOPPED/IDLE active0/
empty token trước LIMIT/expiry, tách `/quit` cleanup. Không trộn PC UTC với central
tick, không gọi RTT là speech-to-wheel STOP latency. Physical direction/rotation/
stopping là operator observation; standalone log không đo PWM/encoder/output-pin
tail, không thay một instrumented safety acceptance. Không yêu cầu SWD capture
campaign mới chỉ để có campaign sạch.

Sau supported powered PASS và evidence review: tạo local checkpoint rồi mới
triển khai Phases2–5 đã duyệt (calibration/NVS, Four Click, Backward13°, continuous
HAND F/B) theo đúng guards. Chưa làm firmware changes ở giai đoạn chuẩn bị này.
