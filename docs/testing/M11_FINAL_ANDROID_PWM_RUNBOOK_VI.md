# M11 cuối — APK1.3 và STM32 PWM candidate

Software commits: Android `716c989f`, PWM `72cebfab`; chưa install/flash bởi Codex.
Candidate manifests/evidence: `evidence/M11/final_android_pwm_20261223_01/`.
Bridge M11 restore818288/full identity PASS, STM32 cũ39788/20% full identity PASS;
Hand recalibration/NVS giữ nguyên. Hand **luôn có nguồn**, dùng nguồn độc lập đã thử
nếu cần dành USB cho phone. Không điều tra Wi-Fi hoặc rollback ESP tiếp.

## 1. Trước deployment

VM rút vật lý, cutoff OFF. Hand thả/Neutral; đóng Android/PC Voice, CubeIDE debugger/
CubeProgrammer GUI. Giữ nguồn logic Bridge→STM32, không thêm target power. Bằng chứng
cho thấy FAULT thật ở trial Forward khi VM ON; không xóa bằng ASR recovery/mode button.
Lệnh STM32 dưới đây lưu một RAM read chứa first-fault **trước** ghi flash/reset. Nếu
version/UID không đúng, tool dừng; không cố nạp khi chưa giữ được receipt.

## 2. Cài APK1.3 có sẵn — không build lại

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
printf '%s\n' '7eea3a1c5b217911c71ac03ff6632772b99ec9eef64c74423b0cf37d996f4f51  docs/testing/evidence/M11/final_android_pwm_20261223_01/artifacts/Wheelchair-Control-M11-1.3.apk' | sha256sum -c - && \
.m11-deps/android-sdk/platform-tools/adb -d install -r docs/testing/evidence/M11/final_android_pwm_20261223_01/artifacts/Wheelchair-Control-M11-1.3.apk
```

Mong đợi `Success`. APK73818123byte, versionCode13, same signingcertificate.
Không uninstall/xóa data hoặc rút nguồn Hand. Chưa mở Listening/movement.

## 3. STM32-only — first candidate30%, VM vẫn rời

Lệnh sau là deployment để operator review/chạy; chưa được chạy bởi Codex. Không phải
phê duyệt powered. Giữ ST-Link/cấu hình SWD hiện tại; không USB serial ESP.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/deploy_m11_pwm_candidate.py deploy --cap 30
```

Enter xác nhận VM rời và scope. Tool tự kiểm ST-Link SN37FF71064E57343643E71443,
UID0053004F/30395119/35353239, đọc RAM live0x20000df4/352bytes, giữ firstfault JSON/raw,
rồi mới write/verify và full application readback39788byte. `before_flash_status.json`
lưu fault origin/stage/Monitor reason/timestamps; không tái hiện lỗi bằng START.

Chờ `VERIFIED — STM32 full application identity PASS.` và `PASS — STM32 application
identity only.` Lỗi thì dừng, không chạy lại hoặc tự rollback. Evidence mới
`evidence/B_LITE/hardware/m11/pwm30_deploy_20261223_01/`.

Hardware current/thermal chưa có nên **không nối VM chỉ vì deployment PASS**. Review
RAM first-cause và điều kiện điện/driver trước powered. Reset STM32 nằm trong lệnh
programming đã xác định; không phải tự clear fault để công nhận trial cũ PASS.

Sau kết quả30% và phê duyệt từng bước, các lệnh40/50 dùng đúng artifacts đã build,
không đổi firmware source hoặc runtime deadline:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/deploy_m11_pwm_candidate.py deploy --cap 40
```

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/deploy_m11_pwm_candidate.py deploy --cap 50
```

Baseline20% nguyên bản được giữ. Chỉ sau review/approval nếu cần rollback STM32:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/deploy_m11_pwm_candidate.py deploy --cap 20
```

Không có automatic step-up, retry hoặc rollback. Mỗi level mặc định là một fresh
one-attempt session; lỗi phải review trước mọi tiếp tục. Không nạp Bridge/Hand.

| cap | .bin size | SHA256 |
|---|---:|---|
|20% retained|39788|61bf144cb808afb4a57a4a6abdcf109deb4f2fed8c87db9b6019f1d2e5ee39b7|
|30%|39788|05ebca07d0b65e3dadc2bf0b874fd604adb8a0d2e5b4fb36c98205b4b9bcf54a|
|40%|39788|fc650a2ebc7e16453c788dbb1611291114deb8ab9046ed5cf26ed68b41701623|
|50%|39788|da645f4759de93d19327d3259137375784a48536be89a25eb3d1a2e77117285b|

Paths: `evidence/M11/pwm30_candidate_20261223_01/powered/artifacts/`, tương tự40/50.
Build config explicitcap300/400/500, STM32_OBSTACLE=0, HAND continuous/V2/VPD retained.
Mỗi build không warning; flash text+data39788byte, bss11512byte, chưa đo stack trên
hardware. Không rebuild unchanged20%, Hand hoặc Bridge.

## 4. Android1.3 VM-OFF — ngắn, dùng app thường

1. Nối phone tới wheelchair-b-lite; chỉ phone chiếmAP client. Mở app sau deployment;
   cần Connected +actual HAND/VOICE, IDLE, nofault. Nếu còn FAULT/UNKNOWN/STALE, dừng.
2. Hand thả/Neutral đến khi UI báo actual released-Hand proof OK. Bấm HAND/VOICE khi
   xe đứng yên; QUERY đang chờ được serialize, MODE không retry. Phải thấy mode thật
   đổi bằng ACK. Thiếu proof là điều kiện input, không bấm liên tục hoặc bỏ guard.
3. Chọn VOICE, STOP đỏ → STOPPED/freshoff. Start Listening **một lần**, chờ model/
   microphoneREADY. Nói Stop2lần có khoảng nghỉ, không nhấn StartListening lại.
   Không nói hướng khi VM rời vì M11 tự ARM/START, không Confirm.
4. Genuine FAULT/UNCERTAIN/feedbackloss giữ latch, không dùng localASR recovery để vượt.
   ASR_ERROR local chỉ Recover speech sau oldworkerdrain/freshcentraloff; Listening
   vẫn OFF sau recovery, cần explicit StartListening cho audio mới.
5. Mode button, Stop Listening, background/disconnect có thể pause/invalidate audio;
   đó khác normal STOPPED/COMPLETED/RUN_LIMIT. Không yêu cầu StartListening sau từng
   normal terminal. Triple Click cập nhậtactualmode/epoch và bỏ speech cũ; không làm
   lại stationaryTripleClick campaign đã đóng.

## 5. Powered đề xuất — chỉ sau readiness/current-thermal review và approval riêng

Đúng motor12V/driverPCB chưa có dòngstall/định mức/số đo; không mặc định50% an toàn.
Dùng datasheet/đo dòng motor phù hợp dưới tải dự kiến và kiểm nhiệt driver/motor trước
khi duyệt nângcap; fuse3A không phải currentlimiter. Không intentionally stall để đo.
Xem M11_PWM_CANDIDATE_REVIEW_VI.md. Chỉ thực hiện trên mô hình kê chắc/bánh nâng, không
người, cutoffVM độc lập trong tầm tay, motor/encoder/logic wiring đúng cấu hình cũ.

Saucap30, idle/actualoff/readiness PASS: operator tự nốiVM và kiểm poweredidle. Chọn
HAND, một lượtngắn Forward/Backward/Left/Right với freshdeadman và releaseSTOP, kiểm
Backward13° giữ đúng. Dừng/settle giữa hướng; không sustained>30s hoặc ground ngay.
Nếu đạt, chọnVOICE lúcstationary, actualmodeACK, StartListeningmộtlần: Forward→spoken
Stop, Backward→spokenStop, Left/Right→COMPLETED và mộtRUN_LIMIT bình thường nếu điều
kiệnmotor cho phép. Mỗi movement là speech mới qua actualARM/START, khôngConfirm.
Không utterance chồng khiactive; ưu tiênStop. Normalterminal phải tiếp tụcListening,
phải có postterminaloffproof trước ARM mới. Không auto movement hoặc cũ replay.

Nếu current/thermal và functional kết quả30% đạt, mới review lên40 rồi50. Nếu duty
thực tế không chạm cap, không gọi đó là acceptance vận hành tại duty50%. Nếu target
30RPM đã đạt mà vẫn muốn xe nhanh hơn, cần quyết địnhtarget khác sau đo; task này
không đổi target/gains hoặc Monitor bounds20–30RPM/440ms.

Bất kỳ FAULT, BLOCKED/UNCERTAIN, unexpectedmovement, nóng/kẹt bất thường: cắt/rútVM,
Stop Listening/đóngapp khiđãan toàn, giữlogs/latchedcause; không /resume/retry hoặc
cốchạy lệnh khác. Kết thúc rútVM trướcđóngapp. Không claim groundturn90°/system safety
acceptance từwheelraised. Khôngpowered action bởiCodex.

## 6. Lấy normal app logs

GiữHandpowered khi cắmADB. Khôngclear logs/data:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
m11_phone_review=$(mktemp -d "$PWD/docs/testing/evidence/B_LITE/hardware/m11/android13_practical_XXXXXX")
.m11-deps/android-sdk/platform-tools/adb -d pull /sdcard/Android/data/org.thesis.voice/files/sessions "$m11_phone_review/"
printf 'Evidence: %s\n' "$m11_phone_review"
```

M11 practical hardware closeout/checkpoint sau review đúng scope; lỗi cũ vẫnFAIL/ABORT.
Sau đó front/rear obstacle sensors theo M10.3 softwarecandidate, không mở rộng VAD/
Whisper/PI/transport campaign. Obstacle vẫn off trong các images này.
