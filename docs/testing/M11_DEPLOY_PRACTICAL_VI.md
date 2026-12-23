# M11 — Operator deployment và kiểm tra thực tế ngắn

**Continuation03:** phiên02 dừng ở Bridge ROM connect, chưa nạp board nào.
Xem [ROM115200 và lệnh mới](M11_BRIDGE_ROM_CONTINUATION_VI.md). Giữ nguyên ABORT01/02.

22 December: operator đã duyệt deployment cặp M11 Bridge/STM32. Chưa có kết quả
hardware M11. Không rebuild, không chạm/reset/nạp Hand. Hai lần Forward powered dưới
đây mới là phạm vi đề xuất; chỉ yêu cầu phê duyệt sau khi VM-OFF readiness có kết quả.
Không tự nạp hoặc chạy hardware bởi Codex. Không push.

## 1. Nạp đúng hai application — một terminal

VM **rút vật lý**, cutoff OFF. Giữ Hand và nguồn logic hiện tại; không rút USB Bridge
đang cấp5V STM32, không thêm nguồn target. ST-Link cắm SWD/GND như cấu hình đã xác minh.
Đóng PC Voice, Android app, serial console, CubeProgrammer GUI và debugger.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/deploy_m11_candidate.py deploy --session docs/testing/evidence/B_LITE/hardware/m11/deploy_20261222_03
```

- Nhập `DEPLOY M11` tại prompt phê duyệt đã có. Helper tự kiểm manifest/hash,
  by-path Bridge0:2, port ownership; ST-Link0483:3748/SN37FF71064E57343643E71443 duy nhất.
- Chỉ khi ACTION Bridge hiện: giữ BOOT → nhấn/thả EN → chờ1s → thả BOOT → Enter.
  Không bấm nút Hand. Một ROM sync115200, exact chip magic/MAC, SDK chuyển38400/8N1 và kiểm MAC lại trước stub/write.
- Bridge: chỉ app0x10000,818288byte, SHA256
  `72e4c6b770b184b885d8754cb32f4e77af9023395c2ffc12d6b2fabc593e5a9f`.
  Terminal phải thấy `VERIFIED — BRIDGE full application identity PASS.`
  Marker `FULL_APPLICATION_BYTE_SHA256_PASS` được lưu trong `bridge/operations.jsonl`.
- Sau Bridge PASS mới STM32: UID0053004F/30395119/35353239, app0x08000000,
  39788byte, SHA256 `61bf144cb808afb4a57a4a6abdcf109deb4f2fed8c87db9b6019f1d2e5ee39b7`.
  Phải thấy write verification, full readback và `VERIFIED — STM32 full application identity PASS.`
- Kết thúc: `PASS — paired application identity only; VM stays OFF.`
  Không cần gõ lệnh flash/readback/reset riêng. Bootloader/partition/NVS giữ nguyên.

Evidence mới: `docs/testing/evidence/B_LITE/hardware/m11/deploy_20261222_03/`.
Bất kỳ lỗi nào: giữ VM rời, dừng, giữ ABORT/result/log/readback; không chạy lại command,
không tự rollback hoặc rewrite app đã write-verify chỉ vì transport readback hỏng.
Không tiếp STM32 nếu Bridge chưa PASS. Các candidate/rollback M10/M11 và archive cũ giữ nguyên.

## 2. Cài APK có sẵn — không cần Android Studio

Điện thoại arm64, Android8/API26+. Dùng platform-tools đã có trong worktree; không cài
SDK/Studio hoặc build lại. Cắm điện thoại bằng cáp riêng; không rút dây của Hand/Bridge.
Bật Developer options → USB debugging, mở khóa và chấp nhận laptop khi điện thoại hỏi.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
.m11-deps/android-sdk/platform-tools/adb devices -l
```

Phải có đúng điện thoại dự định ở trạng thái `device`, không phải `unauthorized`.
`-d` bên dưới chỉ chọn một Android USB device; nếu nhiều điện thoại hoặc không được
phép thì dừng, không chọn đại. Install chỉ cài ứng dụng, không tự mở/chạy movement:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
printf '%s\n' 'f2428d7648cc5367248585f28ccef9f1b751078d88f95673b68dac71c3d1e910  docs/testing/evidence/M11/software_20261222_01/artifacts/Wheelchair-Control-M11.apk' | sha256sum -c - &&
.m11-deps/android-sdk/platform-tools/adb -d install -r docs/testing/evidence/M11/software_20261222_01/artifacts/Wheelchair-Control-M11.apk
```

Kết quả: `Success`. APK73797008byte, SHA256
`f2428d7648cc5367248585f28ccef9f1b751078d88f95673b68dac71c3d1e910`.
Không uninstall/xóa data nếu signature/install lỗi: giữ logs và báo lỗi thật.
ADB là công cụ standalone; tham khảo [Android official ADB guide](https://developer.android.com/tools/adb).
Nếu không dùng USB debugging, có thể chép đúng APK qua USB File transfer/MTP vào
Downloads, rồi mở file và cho phép trình Files cài app đó. Không cần Android Studio.

## 3. VM-OFF — mode/status/STOP, không nói hướng

Giữ VM rời/cutoff OFF suốt bước này. Bánh đứng yên, Hand thả/Neutral.
PC Voice đóng. Trên điện thoại chọn Wi-Fi `wheelchair-b-lite`, giữ mạng dù không Internet.
Mở Wheelchair Control, đợi Connected và mode/state thật; UNKNOWN/STALE không phải PASS.

1. Stop Listening (mặc định chưa nghe). Chọn nút HAND, chờ actual HAND/IDLE. Chọn
   VOICE, chờ actual VOICE/IDLE. Nút chỉ gửi yêu cầu; không lấy màu nút làm ACK.
   Nếu refused/timeout, dừng trước powered; không nhấn liên tục để thử lại.
2. Đặt Hand ổn định: ba nhấn-thả ngắn (không giữ lần3) để VOICE→HAND;
   chờ UI Android cập nhật HAND/IDLE. Ba nhấn-thả tiếp để HAND→VOICE; chờ VOICE/IDLE.
   Các mode change phải không làm motor/output hoạt động, không tự bật Listening.
3. Bấm STOP đỏ; phải có STOPPED rồi central IDLE. Bấm Start Listening, cấp quyền mic
   lần đầu và bấm lại nếu cần, chờ `READY`. Chỉ nói **Stop**; không nói bất kỳ hướng nào
   khi VM rời. Phải có nguồn `spoken STOP` và STOPPED. Nếu mic/startup lỗi thì dừng.
4. Stop Listening. Đưa app xuống nền/quay lại khi đang idle: không tự nghe/chạy lại.
   Đóng app Android trước bước PC; không vận hành hai Voice clients đồng thời.

Không mở Bridge serial/SWD, không arm trace, không reset thêm. Không thay timeout nếu
app không đạt gate. Lưu logs/screenshot và phản hồi operator về actual mode/STOP.

## 4. PC bình thường — kiểm readiness trước powered

Android đã đóng. Actual VOICE đang được chọn, Hand Neutral/thả; VM vẫn rời.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash tools/voice/scripts/run_ready_device_mic.sh
```

Script dùng network readiness hiện có, powersave profile/runtime OFF; QUERY thật
phải cho VOICE, stationary=true, output_off=true, authority=false, fault=false trước
một idle STOP/ACK. Kết quả cần: `VERIFIED — actual Central VOICE / STOPPED / IDLE`,
active0/empty token và `MIC READY — PAUSED`. Query proof/STOP/network/exit được giữ
trong đường `Evidence:` in trên terminal.

Gõ `/listen`, chỉ nói **Stop**, chờ STOP confirmed/Central VOICE/IDLE. Gõ `/pause`,
rồi `/quit`. Không nói hướng, không `/confirm`, không `/resume` để vượt lỗi.
**Dừng tại đây và gửi kết quả readiness để review trước khi yêu cầu powered.**
Các bước trên kiểm non-actuating readiness; không tự suy ra ground/powered PASS.

## 5. Phạm vi powered đề xuất sau readiness PASS và operator approval

Chỉ hai movement, không lặp direction campaign đã có. Mô hình cố định/không người,
hai bánh nâng, cutoff độc lập trong tầm tay. VM rời lúc mở mỗi client.

- **PC:** mở lại đúng lệnh bước4, chờ actual readiness +STOP/IDLE +mic READY PAUSED.
  Chỉ sau approval: nối VM/bật cutoff; bánh phải vẫn đứng. `/listen`, nói Forward
  (không `/confirm`) → ngay khi quay nói Stop. Đối chiếu central ACCEPTED/ACTIVE,
  nguồn spoken STOP và STOPPED/IDLE với bánh quay/dừng. Nếu không kịp nói trước LIMIT,
  giữ kết quả LIMIT đúng nhãn, không tự thêm lượt. Rút VM trước `/quit`.
- **Android:** PC đã thoát. VM rời, mở app, chờ actual VOICE/IDLE, STOP và READY;
  sau approval và powered idle mới nối VM. Một Forward tự thực thi → spoken Stop.
  Cần actual ACTIVE, STOPPED/IDLE và bánh dừng. Rút VM, Stop Listening, đóng app.

UNCERTAIN, BLOCKED bất ngờ, fault, mode/authority sai, feedback bất thường hoặc bánh
không dừng: **cắt/rút VM ngay**, dùng STOP nếu còn kết nối; không retry/resume/re-arm.
Giữ mọi log thật. Intermittent ACTIVE feedback silence là hạn chế chưa giải quyết;
không gọi một vài PASS là chứng minh reliability đầy đủ.

## 6. Lưu kết quả, không tạo campaign mới

Deployment receipts ở session M11 nói trên; PC có sẵn `voice_normal_*/voice_events.jsonl`,
`readiness_network.json`, `central_readiness.json`, `readiness_stop.json`, `exit.json`.
Android giữ TX/RX/transcript/mode/status/STOP origin trong external app files.
Sau khi app đóng và VM rời, xuất toàn bộ sessions bằng ADB đã cài:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
mkdir -p docs/testing/evidence/B_LITE/hardware/m11/android_logs_20261222_01
.m11-deps/android-sdk/platform-tools/adb -d pull /sdcard/Android/data/org.thesis.voice/files/sessions docs/testing/evidence/B_LITE/hardware/m11/android_logs_20261222_01/
```

Nếu OEM chặn export, giữ dữ liệu trên phone và gửi screenshot/log lỗi; không xóa data.
Ghi nhận riêng quan sát bánh thực tế và kết quả central instrumented. Chỉ sau review
actual hardware evidence mới checkpoint M11 chức năng và chuẩn bị front/rear VL53L0X;
chưa sửa/enable obstacle trong lần chuẩn bị deployment này.
