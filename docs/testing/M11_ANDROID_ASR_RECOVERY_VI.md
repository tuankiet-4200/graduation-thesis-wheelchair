**Latest operational finding23December:** Hand must staypowered. Operator reproduced
HandOFF/APmissing andHandON/APreturn, includingindependentHandpower; nofurtherRF/scan/
reset/NVSerase campaign. [RestoreM11 andresumeAndroid1.2](M11_HAND_POWER_RESTORE_ANDROID_VI.md).
PriorrawFAIL/ABORToutcomes remain unchanged; internalRFcoexistence mechanismunproven.

# M11 Android1.2 — ASR latency và local recovery

## Bằng chứng giữ lại

Nguồn: `evidence/B_LITE/hardware/m11/android_asr_ACoM2F/`,8 session JSONL613004byte
và2 file model/SoC18byte. Phone báo23049RAD8C/SM7475. Tất cả file có inventory/SHA256;
không sửa outcome cũ. Paired deployment03 đã kiểm lại readback files offline:
Bridge818288/72e4c6b7… và STM39788/61bf144c… full byte/SHA256 PASS. Hand không đổi.
Operator xác nhận VM-OFF connection, actual mode display, software switches và
Triple Click/status sync; phạm vi này được ghi nhận riêng với ASR chưa PASS.

Có5 lần `ASR 2-second worker deadline` sau READY2.691/4.670/5.412/4.580/8.010s.
Toàn bộ8 sessions:619 QUERY_STATUS,4 MODE_REQUEST,5 cleanup STOP; **0 ARM/START/KEEP**,
không có TRANSCRIPT. Trước mỗi ASR timeout94–366ms và sau145–429ms vẫn có ACK thật
VOICE/IDLE, stationary/output_off=true, authority/fault=false. Vì vậy đây là local
speech job expiry, không phải bằng chứng ACTIVE feedback silence hay UDP mất lúc đó.
Connected/actual central IDLE vẫn hiển thị là thông tin đúng, còn nhãn BLOCKED và
chặn mode/recovery do mọi local exception gọi chung `failure()` là lỗi phân loại UX.
Background/reopen Activity không bảo đảm tạo controller/process mới, nên không chữa
latch và không phải cách recovery đáng tin cậy.

APK cũ không lưu clip/queue/native timings; không tách được encode/decode/queue/silence
trigger bằng dữ liệu cũ. READY xảy ra sau prepare(model) nên không gán lỗi cho disk
model-load. First inference/backend cold work vẫn có thể góp phần. Code dùng4threads,
beam-search5 và audio_ctx mặc định1500/30s cho mọi clip<=2s. PC trước đó2→4threads
đã giúp, nhưng Android đã4 và không thể suy ra tăng thread luôn tốt trên SoC khác.

## Wi-Fi biến mất: giữ vấn đề riêng

Có một callback `Wi-Fi lost`, nhiều query timeout; hai phiên cuối chỉTX QUERY/noRX.
ACK cuối giữ lại lúc2026-12-22T16:43:28.875Z; phiên sau+~41s không có ACK.
Không có scan SSID, Bridge console, reset counter hoặc power trace trong dữ liệu này.
Không kết luận Bridge crash/reset, SSID bị app tắt, RF interference hay ASR gây mất AP.
Các5 ASR incidents đều có central feedback tiếp tục; không đồng nhất chúng với mất
SSID về sau. APK không cấu hình/tắt SoftAP của Bridge. Firmware không đổi trong task.
23 December: operator xác nhận SSID mất trên cả laptop/phone và APK1.2 installed/hash
PASS. Dùng [khôi phục SoftAP ngắn đã được duyệt](M11_SOFTAP_RECOVERY_VI.md): không mở
console; một Bridge-only EN nếu SSID vẫn mất, rồi actual HAND→VOICE/STOP readiness.
Không reset Hand/STM32, không build/nạp lại, không thêm campaign RF. Không audio hay
powered/movement test khi actual link chưa trở lại.

## Sửa riêng Android

- Cached tiny.en giữ nguyên SHA921e4cf8…; encoder context dùng SDK audio_ctx256
  (5.12s) chứa toàn bộ clip<=2s, thay default30s; không truncate input.
- Greedy deterministic1, temperature0/no fallback sampling thay beam5; parser English
  whole-utterance, no fuzzy repair giữ nguyên. Không thêm từ đoán vào grammar.
- Một warm local Stop +phép đo local2/4/6threads trước khi mở microphone. Chọn profile
  nhanh nhất **nhận đúng Stop và<2s**; nếu không profile nào đạt thì không Listening.
  Mẫu local được hash-pin và không bao giờ chuyển sang controller/UDP. Đây không phải
  một speech command gửi xe, khôngARM/START/STOP stimulus. Không cần operator nói gì
  trong warmup. Một lần profile/Activity; không tự retry speech thất bại.
- Log MODEL_READY, ASR_PROFILE/SELECTED, AUDIO_STARTUP, MIC_READY, ASR_QUEUED/BEGIN/END
  ghi load/hash, queue, encode/decode/wall, số mẫu/thread/VAD/result-age. Bounded log
  queue giữ độc lập với UDP. ASR budget2s tính từ submit vẫn giữ, native abort2s và
  final result-age2s vẫn giữ; KEEP50/feedback148/RPC150/source300/motion caps không đổi.
- Cap2s/incomplete clip bị bỏ; tail phải qua200ms quiet mới tạo utterance mới. Không
  giảm DC/saturation/noise rejection/startup limits. Không ASR silence trống.
- Load/warmup local diễn ra trước microphone/listening, không authority. Không in READY
  khi chỉ load xong: chờ mic calibration và fresh actual central readiness.

Host x86_64 cùng model/7 clips: median cũ1085.98ms, mới khoảng194.604ms trong phép đo
đã giữ (xem host_performance.json; không phải phone measurement).6/7 parser matches
ở cảhai; clipLeft cũ“Last.”/mới“Lars” bị từ chối đúng, không được gọi Left PASS.
BaStop kể cả short naturalStop đều khớp. Không suy ra reliability từ một PCM.
Trên phone, thread choice/timings sẽ được đo ngay khi bấm Start Listening ở bản mới;
chưa có hardware PASS cho optimization này. Không quảng cáo số host là tốc độ SM7475.

## Safe recovery

Local ASR/mic failure → **ASR_ERROR**, tắt capture/invalidate generation, bỏ queued
audio/transcript/command. Nếu không authority/pending, không gửiSTOP để ngắt HAND.
Nếu ACTIVE đã xác nhận: ngừng KEEP, gửi restrictive STOP, yêu cầu STOPPED ACK rồi một
QUERY được gửi **sau** STOP/error để chứng minh actual IDLE/stationary/output-off,
noauthority/nofault. Response của query đã gửi trước error không đủ, dù đến sau.

Nút **Recover speech · VM OFF** yêu cầu xác nhận VM đã rời, worker cũ/capture/prepare
đã thoát, không pending/token/active, proof mới và còn fresh. Generation khác mỗi
Activity/session, stale result không tái hợp lệ. Native cancellation cooperative;
không tạo worker mới khi worker cũ chưa thoát. Recovery giữListening OFF, mode không
tự đổi, không replay/START; bấmStart Listening mới bắt đầu audio mới.

ARM/START outcome mơ hồ, STOP timeout, feedback silence, malformed/context mismatch
hoặc actual centralFAULT vẫn ở latch bảo vệ; Recover speech không xóa chúng. Mode
button không vượt gate này. LocalASR đã an toàn thì không còn vĩnh viễn chặn chọn
mode; vẫn cần proof stationary/off/noauthority và mode ACK thật. Nútmode khi đang
owned motion chỉSTOP/retire, không tiếpKEEP sau tắt mic và không tự gửiMODE; phải
chọn lại rõ ràng sau settled proof. SpokenStop/redStop vẫn ưu tiên.

## Cài bản cập nhật — không nạp firmware

VM rời/cutoff OFF, PCVoice đóng. Đóng app cũ trên phone, không uninstall/xóa data.
APK mới v1.2/versionCode12,73818127byte, SHA256
`147b0222bac17fee64f365583253ec26b90c971dfc60e48e48b4362cea0dff97`
nằm trong `evidence/M11/android_asr_recovery_20261222_01/artifacts/`;
manifest ghi exact size/SHA/signature. Cài bằngplatform-tools có sẵn:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
printf '%s\n' '147b0222bac17fee64f365583253ec26b90c971dfc60e48e48b4362cea0dff97  docs/testing/evidence/M11/android_asr_recovery_20261222_01/artifacts/Wheelchair-Control-M11-1.2.apk' | sha256sum -c - &&
.m11-deps/android-sdk/platform-tools/adb -d install -r docs/testing/evidence/M11/android_asr_recovery_20261222_01/artifacts/Wheelchair-Control-M11-1.2.apk
```

Cần `Success`. Không AndroidStudio, khôngbuild, khôngfirmware/reset/readback.

1. VM rời. Nếu SSID còn mất, làm recovery SoftAP trong tài liệu riêng trước; không
   bắt đầu ASR hoặc tự reset thêm. Chỉ phone nối wheelchair-b-lite (AP một client).
   App chỉ tiến khi Connected +actual VOICE/IDLE, off/noauthority.
2. BấmSTOP đỏ, chờSTOPPED và freshIDLE. BấmStart Listening (grant mic nếu hỏi).
   Chờ warm local/profile và mic READY, không nói trong calibration. Chỉ nói **Stop**
   2–3 lần có khoảng nghỉ; không nói hướng vì automatic speech sẽ ARM/START.
3. Stop Listening. Kiểm HAND/VOICE bằngnút, TripleClick khi thả/Neutral; actualmode
   phải đồng bộ. Không làm lại cảdirection campaign. Background/return không tựnghe.
4. NếuASR_ERROR: VM vẫn rời, bấmRecover speech→VM disconnected—Recover. Chỉ khi proof
   fresh và worker thoát mới ASR_RECOVERED/PAUSED; bấmStart Listening mới thử lại.
   Không cố tạo lỗi timeout hay tự thêm retry nếu gặp BLOCKED/UNCERTAIN/FAULT.
5. Đóngapp, xuấtlogs mới bằnglệnh dưới để review actualprofile/timings/recovery.
   Powered test chỉ sau review riêng; chưa coiStopVM-OFF là activeStopPASS.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
m11_android_review=$(mktemp -d "$PWD/docs/testing/evidence/B_LITE/hardware/m11/android_asr_updated_XXXXXX")
.m11-deps/android-sdk/platform-tools/adb -d pull /sdcard/Android/data/org.thesis.voice/files/sessions "$m11_android_review/"
printf 'Evidence: %s\n' "$m11_android_review"
```

Nếu file export bị OEM chặn, giữdata và lấy logcat đọc-một-lần (không bắtđầu mic/reset):
`adb -d logcat -d -s WheelchairSpeech:I '*:S'`. Khôngclear logs cũ.

M11 practicalspeech/obstacle progression vẫn pending actual corrected-phone result;
những scoped hardwarePASS cũ và feedback-silence limitation giữ nguyên.

## Kết quả phần mềm

33 JUnit executions PASS (22 cases khác nhau;11 inherited baseline chạy cảhai suite),
bao gồm localidleASR không STOP HAND, fresh post-error query, knownACTIVE→STOP ACK→
new off proof, stale worker drain, no replay, ambiguousARM/START, feedback148ms,
STOP timeout, actualFAULT không đượcRecover, mode-ownedmotion STOP-only. LinuxJNI
stale/silence/length/in-flight cancellation PASS. APK Release build/signaturev2,
same signing certificate với1.1, ABI AArch64, bundled model/probe SHA PASS.
Không có phone-speed PASS từhost hoặc claim intermittent communication fixed.

Các file thay đổi chức năng: MainActivity.kt (preparation/measurement/log/recovery UI),
DeviceController.java (failure taxonomy/fresh explicit recovery), AsrProfile.java,
voice_jni.cpp/NativeWhisper.java (short inference/threads/metrics), app/build.gradle
(version only), assets localprobe và các focusedtests. Không đổi firmware hoặc PCVoice.

Archive đã giải nén/rehash: `archives/m11_android_asr_recovery_20261223_01/manifest.json`.
Originals/oldAPK/firmware vẫn ở nguyên đường dẫn; Git clone không tự chứa các payload local.
