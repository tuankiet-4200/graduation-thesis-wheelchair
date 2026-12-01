# Báo cáo English voice — 16/11/2026

> **LỊCH SỬ:** schema khoảng cách và số đo bên dưới thuộc prototype cũ.
> Thiết kế hiện tại: [V2–V3](V2_V3.md), tiến/lùi continuous, quay 90°.
> Giữ nguyên kết quả cũ; không dùng chúng để kết luận grammar mới đã PASS.

## Kết quả chính

Đã triển khai subsystem local/mock cho text, WAV và giao diện microphone
push-to-talk; có prototype Android Java/JNI. Parser/xác nhận được host-verify;
ASR offline chạy được trên PC nhưng **chưa đủ bằng chứng độ tin cậy với người
dùng**. Android APK, Redmi và microphone thật chưa được kiểm thử.

Chỉ thêm `tools/voice/`. Không sửa firmware STM32/ESP32, common protocol,
PROJECT_STATUS.md hoặc báo cáo M4.1; không flash, commit, push hay gửi lệnh
board. Worktree/branch được xác minh là `feature/voice-whisper`, HEAD gốc
`e6c19f28896c07c3653d1c2761dc8fa119ea87ac`.

## Thành phần được tạo

| Vị trí | Nội dung |
|---|---|
| `voice_control/core.py` | Immutable typed command, integer units, validation, whole-utterance parser, pending ID/deadline, local sink |
| `voice_control/audio.py` | WAV validation, silence floor, arecord PTT, bounded subprocess whisper.cpp, cancellation/error handling |
| `voice_control/__main__.py` | CLI text/WAV/mic, transcript/parsed command, `/confirm ID`, `/cancel`, `/stop` |
| `shared/` | 70 câu grammar chung, negative corpus, smoke 8 câu, human benchmark manifest 22 câu |
| `tests/` | Python parser/schema/session/audio adapter/CLI tests |
| `android/` | Java UI/AudioRecord, shared parser/session, JNI, CMake/Gradle/manifest, host Java/JNI tests |
| `scripts/` | Pinned setup, grammar generator, synthetic fixtures, benchmark, E2E smoke, Java test runner |
| `README.md`, `docs/` | Design, research, Ubuntu/Android instructions, benchmark và evidence |

Luồng motion: RECOGNIZED → PARSED → VALIDATED → PENDING_CONFIRMATION
→ CONFIRMED → MOCK_OUTPUT. Không dùng LLM, fuzzy matching hoặc substring.
Pending chỉ tồn tại 10s, xác nhận đúng ID một lần; input mới/STOP/cancel/error
vô hiệu lệnh cũ. STOP local có đường UI/CLI độc lập với hoàn tất ASR.
Không có wire schema hay mapping voice → Gesture REPORT.

## Bằng chứng thực thi

| Mức xác minh | Kết quả thực tế | Evidence |
|---|---|---|
| Python parser/schema | PASS; toàn bộ 70 câu và variants, negative corpus, 9.800 câu ghép, 1.000 noise strings | [29 tests tổng](results/python-tests.txt) |
| Confirmation/validation | PASS; đúng/sai/cũ/lặp ID, deadline boundary, cancel, STOP, invalid replacement, sink failure | Cùng test log; bao gồm adapter/CLI, không phải 29 parser tests riêng |
| Java core | PASS, 29.871 checks trên JVM, grammar/corpus chung | [Java log](results/java-core-tests.txt) |
| whisper.cpp PC build | PASS, v1.8.2 Release CPU; tiny.en checksum PASS | [Build log tóm tắt](results/build-and-jni.txt) |
| WAV recorded human speech | ASR chạy trên 8s đầu JFK; transcript hội thoại bị parser từ chối | [Recorded result](results/jfk-recorded.json) |
| WAV synthetic commands | 8 WAV qua inference thật trên tiny.en và base.en | [tiny](results/tiny-en-synthetic.json), [base](results/base-en-synthetic.json) |
| PC E2E mock | PASS: forward 500 sau confirmation test tự động; STOP trong ASR-wait không sinh movement | [E2E log](results/pc-e2e.txt) |
| Linux JNI build/smoke | PASS: model thật → transcript → parser; stale/silence/length/cancellation | [JNI log](results/build-and-jni.txt) |
| Live microphone | **NOT VERIFIED**; `arecord -l` trong sandbox không thấy soundcard | Không có ghi âm mic hay kiểm quyền trên desktop thật |
| Android APK build/lint | **NOT VERIFIED**; SDK/NDK/Gradle chưa có ở môi trường được audit | Source và build instructions đã tạo |
| Android real-device | **NOT VERIFIED** | Chưa kết nối/cài app/thử Redmi |
| Physical motor / board integration | **NOT TESTED**, ngoài scope | Không có board output |

Một lượt CLI tương tác trong công cụ hết hạn trước khi nhập confirmation:
`TIMED_OUT`, output rỗng. Sau đó E2E harness nhập confirmation đúng thời điểm;
đây là **test tự động**, không phải bằng chứng người dùng đã xác nhận qua mic.

## Phép đo ASR trên PC

Ubuntu 26.04 x86_64, i5-12500H, 16 logical CPUs, RAM khả dụng hệ thống ~6.9 GiB;
Python 3.14.4, GCC 15.2.0, CMake 4.2.3. whisper.cpp commit
`4979e04f5dcaccb36057e059bbaed8a2f5288315`; CPU, 4 inference threads,
beam_size=5, best_of=5, language=en, default temperature fallback, không prompt
grammar. Mỗi clip chạy process riêng; thời gian gồm load model/decode/output,
không gồm thu âm hay confirmation. Không đo RSS/điện/nhiệt.

eSpeak NG 1.52.0 en-us, 145 words/min; 8 WAV synthetic dài 1.02–2.44s.
Đo một lượt/clip, tiny rồi base tuần tự; không chạy build/inference khác của
task đồng thời ở lượt ghi report. Filesystem cache và tải nền hệ thống không
được kiểm soát. Lượt đầu có compile chạy song song đã bỏ khỏi bảng latency.

| Model | Câu hợp lệ khớp object | Negative từ chối đúng | Median ASR | Min–max |
|---|---:|---:|---:|---:|
| tiny.en | 3/6 | 2/2 | 2.538s | 2.212–2.764s |
| base.en | 3/6 | 2/2 | 5.376s | 5.124–5.577s |

tiny nhận đúng forward 500, turn right 90, STOP ngắn; base nhận đúng forward
500 và hai câu STOP. Ví dụ lỗi: `Go backward to meters` bị từ chối, không tự
sửa `to` thành `two`. Cả hai từ chối câu phủ định và khoảng cách ngoài tập.
Không quan sát false movement acceptance trong **hai negative synthetic này**;
không đủ để suy ra tỷ lệ false accept thực tế hoặc an toàn vật lý.

JFK 8s: `And so my fellow Americans ask not what your country can do for you.`,
ASR 2.965s với tiny.en, parser reject. Đây là mẫu ghi âm lời nói công khai từ
whisper.cpp, không phải bộ giọng nói lệnh của người dùng.

Giữ tiny.en mặc định để nhẹ và dễ tái hiện. Base.en chưa cho cải thiện tổng
thể trên smoke này; phải dùng WAV người thật trước quyết định model cuối.
Không tăng grammar để chấp nhận những transcript sai đã thấy.

## Giới hạn và bước tiếp

- Chưa có độ chính xác/latency microphone thực tế, accent người dùng, nhiễu
  nền hoặc Redmi. Hai model không đạt toàn bộ sáu câu synthetic hợp lệ.
- Parser không thể phân biệt hallucination với câu nói thật nếu ASR tạo
  đúng một câu hợp lệ. Confirmation vẫn bắt buộc; RMS floor không phải VAD,
  Whisper không có speaker identity verification trong implementation này.
- Cú pháp cố ý hẹp; phủ định/đơn vị khác/câu hỏi/polite words bị reject.
  Trải nghiệm cần hướng dẫn nói đúng câu, không tự đoán ý định.
- Android Activity/AudioRecord/CMake NDK chưa được build/lint/device-test;
  host JNI PASS không thay thế kiểm ABI, permission, lifecycle và native 16KB
  alignment. Native model loading không hard-preempt tại mọi thời điểm.
- Chưa có protocol mission/ACK/TTL/authority cho voice; không nối mock sink
  vào mạng. Tích hợp tương lai phải duyệt đặc tả và giữ STM32 là final authority.
- Bước tiếp: người dùng chạy mic CLI; thu 22 câu theo manifest ít nhất ba lần;
  đo tiny/base; xác nhận SoC/ABI/Android Redmi, cài SDK/NDK và build/lint APK;
  thực hiện checklist STOP/cancel/timeout/background trên thiết bị.

Lệnh kiểm thủ công đầy đủ ở [README](../README.md), [Android](ANDROID.md) và
[Benchmark](BENCHMARK.md). Dependency/model/audio thử nghiệm nằm ở
`/tmp/voice-whisper-deps`, có thể mất sau reboot; setup script tái tạo được.
