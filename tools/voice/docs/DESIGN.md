# English voice — thiết kế và audit (16/11/2026)

## Phạm vi và nguồn sự thật

Worktree `/home/kietnt/Projects/graduation-thesis-voice`, nhánh
`feature/voice-whisper`, HEAD ban đầu `e6c19f28896c07c3653d1c2761dc8fa119ea87ac`,
working tree sạch. Main ở worktree khác; không sửa firmware/common protocol.
Đã đọc AGENTS.md, PROJECT_STATUS.md, SYSTEM_ARCHITECTURE.md,
PROTOCOL_DESIGN.md và header protocol/command_manager hiện có.

PROJECT_STATUS còn ghi M4 chưa bắt đầu; yêu cầu mới xác nhận M4.1 FUNCTIONAL
PASS / STABILITY PENDING. Kiến trúc cũ dự kiến tiếng Việt/small/UDP; công việc
này theo yêu cầu mới: **English, tiny.en, local/mock only**. Không sửa các tài
liệu cũ. Motor inhibit và quyền cuối cùng của STM32 không thay đổi.

Protocol hiện có chỉ có Gesture/Bridge/STM32, REPORT hướng tức thời,
GRANT/Epoch và STOP_REQUEST; chưa có schema hành trình voice, ID mission,
ACK hay chính sách đổi nguồn đã duyệt. Object voice là dữ liệu ứng dụng cục bộ,
không phải packet, không ánh xạ vào REPORT và không cấp quyền motor.

## Quyết định

- Python 3.10+ standard library; subprocess `whisper-cli`, không binding Python
  bên thứ ba, không PyTorch, không cloud credentials. Ghim whisper.cpp v1.8.2
  commit `4979e04f5dcaccb36057e059bbaed8a2f5288315`; dependency nằm ngoài repo.
- Audio PCM signed 16-bit, mono, 16000 Hz; 0.25–8 giây. WAV không đúng format
  bị từ chối. ALSA `arecord` cho push-to-talk (Enter bắt đầu/kết thúc, tối đa 8s).
- Parser tra cứu toàn bộ câu từ bảng grammar dùng chung Python/Java. Chỉ
  chuẩn hóa ASCII case, whitespace và tối đa một dấu chấm/chấm than cuối câu.
  Không bỏ phủ định, không sửa từ gần đúng, không lấy substring, không dùng LLM.
- Schema: intent enum; `distance_mm` nguyên thuộc 200/500/1000/2000/3000/5000
  chỉ cho tiến/lùi; `angle_deg=90` chỉ cho quay; STOP không có tham số.
- Mỗi transcript mới hủy pending cũ. RECOGNIZED → PARSED → VALIDATED →
  PENDING_CONFIRMATION → CONFIRMED → MOCK_OUTPUT. Confirm bằng thao tác riêng,
  gắn ID của pending, hết hạn sau 10s (monotonic); không tự retry/replay.
  REJECTED/CANCELLED/TIMED_OUT/ERROR không sinh motion. STOP cục bộ hủy pending
  và kết quả ASR đang chờ; không cần confirm, không phải emergency stop vật lý.
- Không thể phát hiện mọi hallucination nếu ASR tạo ra đúng một câu hợp lệ.
  Lọc silence/format và grammar chỉ giảm rủi ro; người dùng vẫn phải xem lệnh
  và xác nhận. Whisper không xác minh danh tính người nói.
- Android Java Activity + AudioRecord + JNI whisper.cpp, worker riêng; UI
  giữ STOP, cancel và confirmation. Generation token bỏ kết quả cũ sau STOP,
  background hoặc ghi âm mới. Cùng bảng grammar/corpus, không network permission.

## Cấu trúc và trình tự

`voice_control/`: schema/parser, session, audio adapter và CLI.
`shared/`: bảng câu lệnh và corpus kiểm thử dùng chung.
`tests/`: host parser/state/adapter tests.
`android/`: Java/JNI prototype; dependency qua đường dẫn CMake ngoài repo.
`scripts/`: setup, benchmark; `docs/`: hướng dẫn và bằng chứng.

A audit/design → B parser/confirmation/mock/tests → C build whisper/WAV/PTT
→ D Java/JNI/Android instructions. Kết quả thực tế ghi riêng trong REPORT.md.

## Môi trường và giới hạn audit

Ubuntu 26.04 x86_64, Intel i5-12500H, 16 logical CPU, RAM hệ thống ~6.9 GiB,
Python 3.14.4, CMake 4.2.3, Ninja và ALSA có sẵn. `arecord -l` trong sandbox
không thấy soundcard; chưa ghi âm microphone. JDK 21 đi kèm CubeIDE nằm ngoài
PATH; chưa tìm thấy Android SDK/NDK/Gradle/adb. Redmi chưa rõ SoC/ABI/Android.
Không suy ra latency Android từ RAM 8 GB hoặc từ benchmark desktop.
