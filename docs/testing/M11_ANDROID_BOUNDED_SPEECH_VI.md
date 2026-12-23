# Android1.5 — sửa output ASR quá dài, giữ nguyên safety transport

Review22 files/7008177byte từ `android_final_review_q2mxVA`. Inventory SHA từng file
giữ tại `evidence/M11/android_bounded_speech_20261223_01/raw_inventory.json`; không sửa
raw, không xóa các session startup/fault cũ. Bundle chứa nhiều lần chạy/nhiều thế hệ
app; không gán toàn bộ22files cho cùng APK/firmware. Logs không có app-version header;
APK1.4 identity là operator-confirmed. Phân tích chính ở session `1798039213090`,
so với các session ngày22/12 và23/12, không suy từ Android UI hoặc hướng người nói.

## Findings đã xác định

Session chính:9029events,28 actual START ACCEPTED:

| Intent | Accepted | STOPPED | COMPLETED | RUN_LIMIT |
|---|---:|---:|---:|---:|
| Forward |14|10|0|4|
| Backward |6|1|0|5|
| Left |2|0|2|0|
| Right |6|1|5|0|

12STOPPED gồm10spokenSTOP khi ACTIVE và2STOP do local ASR oversized (Forward và
Right), không được gọi hai lượt này là spokenSTOP PASS. Tổng có15spokenSTOP ACK
trong session kể cả khi idle; app-measured RTT21–47ms. Max logged active feedback
gap96ms, max KEEP gap79ms; không ACTIVE UNCERTAIN/feedback-silence và không actual
central fault được QUERY report trong session này. Đây là timestamp tại app, không
pcap/radio timing hoặc đảm bảo reliability toàn hệ thống. Timeline từng movement
ở `latest_motion_timeline.json`, giữ session/intent/terminal/STOP origin.

99ASR jobs:65completed transcript,34JNI `oversized transcript`; queue0–4ms,
median2ms. Successful inference248..274ms (median252ms); oversized1187..1329ms
(median1219.5ms), `whisper_full` code0, encoder khoảng230ms. **Không phải job2s timeout
hay queue starvation trong session chính.**36ASR_ERROR=34oversized+2startup noisy;
36explicit ASR_RECOVERED. Các error oversized không có transcript hoàn chỉnh được
chấp nhận; app dừng nghe/recovery vì dùng chung exception cho output quá dài và
worker thật lỗi. Có2lần ASR malformed khi ACTIVE đã STOP và nhận actual STOPPED.

Raw audio không được lưu, và text quá dài bị reject trước khi log transcript. Vì
vậy biết chắc **unusable completed decoder output**, không biết chính xác chuỗi
repetition hay phoneme/acoustic trigger. Không kết luận mọi lỗi do Left/Right,
motors/EMI hoặc Whisper inference chậm. Nhiều Left/Right đúng vẫn COMPLETED. Các
transcript `Last`, `Lars`, `Fold`, `Bapwood`, `[inaudible]` bị grammar từ chối đúng;
không thêm alias nguy hiểm hay buộc noise thành một trong5command.

Một lỗi riêng cuối session: redSTOP TX at142237386ms, timeout xử lý142237557ms
(deadline150ms, task observed after171ms), restrictive bestSTOP sau đó được giữ.
RX cuối cùng trước lỗi142060784ms, **mất host RX176773ms trước BLOCKED**, không có
RX sau trong session. Last accepted movement đã kết thúc lâu trước. Đây là genuine
communication unavailability, không ASR oversized hay ACTIVE feedback-silence mới;
không đủ evidence để định vị Bridge/Wi-Fi/phone. Protected BLOCKED giữ nguyên.

Session1797965928931 cũ có2ASR deadline errors thực và terminal-context failures;
không relabel chúng thành output-only hoặc coi correction này sửa toàn bộ lịch sử.

## Correction nhỏ, Android-only

- JNI single-segment, max16tokens trên clip≤2s; cùng greedy1/audio_ctx256, cùng
  model/tự chọn2/4/6threads. Output phải có **natural EOT** và đúng một segment,
  ≤16tokens. Nếu chạm cap/không EOT/đa-segment/empty/oversized thì không trả text cho
  grammar. Không lấy prefix `Forward...` bị cắt làm movement.
- Completed unusable output có exception riêng `UnrecognizedSpeechException`.
  App ghi ASR_REJECTED và discard job; healthy idle listening tiếp tục, không bắt
  Recover speech vì worker không hỏng. Không auto retry audio/job.
- Nếu ACTIVE/token còn owned: invalid speech **vẫn gửi STOP**; giữ terminal ACK,
  post-terminal stationary/output-off proof và speech mới trước ARM tiếp. Nếu ARM/
  START đang outstanding, giữ authority-ambiguity BLOCKED. FAULT/feedback-silence/
  timeout/worker-cancel thật không được clear bằng speech rejection.
- Generation invalidation, EOF/partial audio, stale result2000ms, ASR/native2000ms,
  RPC150ms, feedback148ms, KEEP50ms và central guards không đổi. Không firmware
  change/rebuild/flash thêm trong correction Android này. Không manual Confirm;
  automatic execution và continuous listening vẫn qua authority thật.

Files: `voice_jni.cpp`, thêm `speech_output.h`, `NativeWhisper.java`,
`MainActivity.kt`, `DeviceController.java`, versionCode15/name1.5-bounded-speech;
focused `SpeechRejectionTest`, exact-JNI fake-output và output-bound native tests.
Grammar, calibration/NVS, RF, UART, mode gates, PI/PWM không sửa.

## Validation và artifact

73JUnit executions PASS (bao gồm inherited cases, không phải73case độc lập).
Cases: idle output rejection không ARM/STOP, không reuse sequence, ACTIVE reject→
STOP/actualACK/new-proof/new-speech, ambiguous authorization/FAULT/feedback loss/
worker timeout vẫn protected, MODE_WAIT/physical-mode compatibility giữ nguyên.
Exact production JNI với fake decoder test token-capped `Forward` prefix, missing
EOT/multiple/empty/oversized output đều reject, natural complete accepted; engine
error/stale generation vẫn failure. Output policy ASan/UBSan PASS.

Real Linux JNI +pinned tiny.en: Forward/stale/silence/short/in-flight cancellation
PASS.7retained PCM clips:6grammar matches, cả3STOP đúng; Left clip vẫn `Lars`, rejected
an toàn như retained baseline. Không gọi Linux timings hay fake-output tests là
phone speech/accuracy PASS. Không có waveform34oversized để replay exact phone audio.

APK release build PASS, arm64-v8a, same certificate với1.4, bundled model và grammar
SHA/bytes giữ nguyên. Initial sandbox Gradle loopback-socket failure giữ log; build
thành công sau quyền build local daemon, không ADB/hardware access bởi Codex.

**APK1.5:**73818839byte, SHA256
`f6bb42fa2ca7f767a7008d96dc56c76d47ae3bbcdef1dff919bda5f4f3073e28`.
[Manifest và rollback1.4](evidence/M11/android_bounded_speech_20261223_01/candidate_manifest.json).
Candidate đã build, **chưa cài/phone-verified bởi Codex**, không claim fully resolved.

## Operator — cài APK trước, không board reset/flash

Giữ VM rời/cutoff OFF, cả3board có nguồn (đặc biệt Hand cho SoftAP). App cũ không
Listening/motion, đóng PC Voice. Điện thoại USB debugging đã authorized, không rút
USB Bridge đang cấp STM32. Lệnh chỉ verify local APK và cài app update:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
printf '%s\n' 'f6bb42fa2ca7f767a7008d96dc56c76d47ae3bbcdef1dff919bda5f4f3073e28  docs/testing/evidence/M11/android_bounded_speech_20261223_01/artifacts/Wheelchair-Control-M11-1.5.apk' | sha256sum -c - && \
.m11-deps/android-sdk/platform-tools/adb -d install -r docs/testing/evidence/M11/android_bounded_speech_20261223_01/artifacts/Wheelchair-Control-M11-1.5.apk
```

VM-OFF ngắn, không campaign mới:

1. Mở app, actual **HAND/IDLE**, no-fault/output-off/no authority; Hand thả. Nếu mode
   khác, chọn HAND khi stationary rồi chờ actual ACK. Không giữ deadman hoặc nghiêng
   để chạy, không K0/reset nếu có fault.
2. Start Listening một lần, chờ READY (profiling local không gửi lệnh). Giữ actual
   **HAND** trong bước này: nói `Turn left`, rồi `Turn right`, sau cùng `Stop`. Any
   movement ARM phải bị central HAND từ chối, MODE_WAIT/no START. Không chuyển VOICE
   rồi nói movement khi VM rời vì app automatic có thể phát logical START.
3. Completed noncommand/output rejection phải hiện SPEECH_REJECTED/REJECT, tiếp tục
   nghe, không tự chuyển mode/START. Không yêu cầu cố gây malformed audio. Lỗi thực
   ASR_ERROR/FAULT/UNCERTAIN vẫn phải dừng và review; không auto recovery/retry.
4. Stop Listening, VM vẫn rời; xuất logs mới bằng lệnh ADB pull đã dùng. Không cần
   capture serial/SWD/trace/pcap cho phép thử APK này.

Current firmware corrections Hand/STM32 ở [runbook riêng](M11_FINAL_REGRESSION_CLOSEOUT_VI.md)
vẫn chưa deployed; không build lại chúng vì APK-only correction. Sau VM-OFF review
và deployment/VM-OFF của hai board bị ảnh hưởng, poweredcap30 chỉ sau approval riêng:
bánh nâng/chắc/no rider/cutoff sẵn, một F→spokenSTOP trước, rồi B/L/R nếu không lỗi.
Không tăng50% để chữa logic/ASR; phải có current/thermal readiness trước bướcPWM.

M11 chưa closeout; known intermittent communication/STOP/feedback limitation và
physical verification pending vẫn ghi rõ. Không push, không obstacle implementation.
