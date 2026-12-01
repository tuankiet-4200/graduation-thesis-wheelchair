# English voice control — LOCAL MOCK ONLY

Mục tiêu hiện tại được xác nhận ngày 01/12/2026 là **tiếng Anh**.
Các file trong `docs/results/` là output kiểm thử cục bộ, không được commit;
những đường dẫn evidence trong báo cáo lịch sử chỉ mở được nếu artifact còn
trên máy. Mã test, manifest và hướng dẫn tái tạo được giữ trong Git.

Subsystem độc lập trong nhánh `feature/voice-whisper`. Không mở serial/socket,
không gửi ESP32, không thay STM32 Grant/Epoch/Safety FSM hoặc motor inhibit.
`MOCK_ONLY` nghĩa là ghi object vào bộ nhớ và hiển thị terminal/UI.

Luồng: WAV/microphone → whisper.cpp (English) → transcript → parser chặt →
schema validation → xác nhận riêng trong 10s → mock. STOP local không cần
xác nhận; không phải emergency stop vật lý. Transcript sai nhưng vô tình
khớp grammar vẫn có thể vào pending: người dùng phải kiểm tra hướng/tham số.

## Thử text và test host

Chạy từ thư mục gốc repository, Python >=3.10; không cần pip/virtualenv:

```bash
PYTHONPATH=tools/voice python3 -m unittest discover -s tools/voice/tests -v
PYTHONPATH=tools/voice python3 -m voice_control --text "Move forward half a meter."
```

Khi thấy `PENDING_CONFIRMATION`, gõ `/confirm 1` rồi Enter trong 10s.
`/cancel`, EOF hoặc Ctrl-C hủy; `/stop` xuất STOP local và hủy pending.
Không có tùy chọn auto-confirm. Mỗi invocation xử lý một utterance.

Ví dụ hỗ trợ:

```text
Move forward zero point two meters.
Move forward half a meter.
Go backward one meter.
Go backward two meters.
Move forward three meters.
Move forward five meters.
Turn left ninety degrees.
Turn right 90 degrees.
Stop.
Stop the wheelchair.
```

Xem toàn bộ 70 câu trong [grammar.tsv](shared/grammar.tsv). Chỉ chấp nhận
`move/go forward/backward` + tham số; `turn left/right` + `90/ninety degrees`;
`stop` hoặc `stop the wheelchair`. Khoảng cách chỉ 200/500/1000/2000/3000/5000 mm.
Case, khoảng trắng và một dấu `.`/`!` cuối câu được chuẩn hóa. Không sửa từ,
không bỏ từ thừa, không chấp nhận `please`, câu hỏi hay nhiều lệnh.
Thay grammar phải review và chạy cả Python/Java tests.

## Cài whisper.cpp trên Ubuntu

Các package cần thiết (người dùng cài nếu thiếu):

```bash
sudo apt-get install build-essential cmake ninja-build git curl python3 alsa-utils
bash tools/voice/scripts/setup_whisper.sh /tmp/voice-whisper-deps/whisper.cpp
```

Script chỉ tải tiny.en, ghim source/check SHA256, build CPU với 4 job.
Không sửa checkout dependency đã có nếu sai revision. `/tmp` có thể bị xóa
sau reboot; có thể chọn đường dẫn dependency bền vững ngoài thesis repo.
Không commit binary, model, audio cá nhân hoặc cache. Không cần internet sau
khi source/model đã cài. Python trong ESP-IDF cũng chạy được vì chỉ dùng stdlib.

```bash
export VOICE_WHISPER=/tmp/voice-whisper-deps/whisper.cpp
PYTHONPATH=tools/voice python3 -m voice_control \
  --wav /absolute/path/english-command.wav \
  --whisper-cli "$VOICE_WHISPER/build/bin/whisper-cli" \
  --model "$VOICE_WHISPER/models/ggml-tiny.en.bin"
```

WAV bắt buộc PCM16 little endian, mono, 16000 Hz, 0.25–8s. CLI không tự
chuyển format. Nếu có ffmpeg: `ffmpeg -i input.wav -ar 16000 -ac 1 -c:a pcm_s16le output.wav`;
kiểm tra độ dài trước khi dùng, không tự cắt câu lệnh.
Thời gian in `asr_elapsed_s` gồm process/model load/inference; không gồm
thu âm và xác nhận. RMS <0.001 bị từ chối, nhưng đây không phải VAD.

## Microphone push-to-talk

```bash
arecord -l
PYTHONPATH=tools/voice python3 -m voice_control --mic \
  --whisper-cli "$VOICE_WHISPER/build/bin/whisper-cli" \
  --model "$VOICE_WHISPER/models/ggml-tiny.en.bin"
```

Enter bắt đầu, nói tiếng Anh, Enter kết thúc (giới hạn tự động 8s).
Có thể chỉ định `--device plughw:CARD,DEV` theo kết quả `arecord -l`, không
đoán device index. `/stop` + Enter có tác dụng local trong lúc thu/inference;
kết quả đang chờ bị bỏ, worker được dừng. `/cancel` hủy không output.
EOF/Ctrl-C đều hủy. Lỗi permission/device hoặc timeout ASR 60s đi vào ERROR.
Không dùng đầu vào pipe đóng sớm cho thử WAV: EOF chủ động hủy phiên.
File micro tạm bị xóa khi kết thúc; không phát audio ra loa.

Nếu tiny.en hay nhận sai, có thể thử base.en (đã có phép so sánh trong report):

```bash
(cd "$VOICE_WHISPER" && bash models/download-ggml-model.sh base.en)
```

Sau đó thay `--model` bằng `.../models/ggml-base.en.bin`; không nới parser
để chấp nhận transcript sai. Không coi việc nhận được STOP từ giọng nói là
đảm bảo thời gian dừng: dùng `/stop` hoặc nút STOP local để bỏ ASR đang chạy.

## Tài liệu và kiểm chứng

- [Thiết kế/audit](docs/DESIGN.md), [nghiên cứu](docs/RESEARCH.md).
- [Android build và manual tests](docs/ANDROID.md).
- [Dataset và quy trình benchmark](docs/BENCHMARK.md).
- [Kết quả thực tế, giới hạn và bước tiếp](docs/REPORT.md).

Việc tích hợp tương lai cần đặc tả riêng mission ID/ACK, TTL, authority,
Grant/Epoch, STOP/fault/rearm và chống replay được duyệt. Không nối mock sink
trực tiếp sang driver hoặc ánh xạ voice vào Gesture REPORT.
