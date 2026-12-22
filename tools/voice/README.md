# M11 current normal application

Normal PC Voice now executes fresh final utterances automatically after explicit
`/listen`; central ARM/START, freshness, STOP and all runtime guards remain.
No `/confirm` prompt or Manual/Auto selector in the normal microphone app.
Use `bash tools/voice/scripts/run_ready_device_mic.sh` after approved paired M11
Bridge/STM32 deployment; Android must be closed. See
[operator/build scope](../../docs/testing/M11_ANDROID_AUTO_VOICE_VI.md) and
[offline Android](android/README.md). The CLI text/mock/manual APIs below are retained
as historical development tools, not the normal microphone workflow.

---

**20December Phase1 PC latency candidate:** use
`bash tools/voice/scripts/run_device_mic.sh` from the active develop worktree.
This persistent device launcher selects four measured CPU threads; ASR/freshness
remain2s, manual confirmation and STOP unchanged. Retained PCM and host regressions
pass; actual new microphone/powered results pending. Original indoorV3 checkpoint
and all raw failures remain preserved. See
[Phase1 evidence/procedure](../../docs/testing/M10_VOICE_LATENCY_CORRECTION_VI.md).
Older two-thread examples below are historical, superseded for this candidate.

**16December PC offline development closed:** actual microphone alias validation
successful; exit2 followed operator Ctrl+C with no fatal worker failure. Current
runtime and aliases are frozen for local demo-voice-pc-offline-v1. No further
recognition optimization or repeated offline campaign requested. Restoration and
closure: `docs/testing/VOICE_PC_OFFLINE_CHECKPOINT.md` at repository root. Physical
motor integration remains separate; historical next-test commands below are retained.

**16December PC aliases:** exact whole-utterance11 phrases/five intents; use
Forward / Go back / Left / Right / Stop if easier to pronounce. Runtime, model,
timeouts and safety unchanged; initial prompt benchmark did not show benefit,
so it remains disabled. [Current short offline command](docs/COMMAND_ALIASES.md).
No new vehicle acceptance follows from local confirmations.

# English voice control — LOCAL MOCK ONLY

Thiết kế hiện tại được xác nhận ngày 01/12/2026: **English only**, tiến/lùi liên tục,
quay trái/phải cố định 90°. Đây là thay đổi thiết kế lâu dài của người dùng,
đang chờ trình GVHD phê duyệt; không phải chế độ demo tạm thời.
Các file trong `docs/results/` là output kiểm thử cục bộ, không được commit;
những đường dẫn evidence trong báo cáo lịch sử chỉ mở được nếu artifact còn
trên máy. Mã test, manifest và hướng dẫn tái tạo được giữ trong Git.

Subsystem độc lập trong nhánh `feature/voice-whisper`. Mặc định MockSink chỉ ghi
object vào bộ nhớ và hiển thị terminal. V5.1 thêm `--udp` opt-in tới fake Bridge/
fake STM32, mặc định server loopback; mọi output vẫn `MOCK_ONLY`. Không gửi board
trong các tests, không sửa firmware/Grant/Epoch/Safety FSM hoặc motor inhibit.

Luồng: WAV/microphone → whisper.cpp (English) → transcript → parser chặt →
schema validation → xác nhận riêng trong 10s → mock. STOP local không cần
xác nhận; không phải emergency stop vật lý. Transcript sai nhưng vô tình
khớp grammar vẫn có thể vào pending: người dùng phải kiểm tra hướng/tham số.

## Thử text và test host

Chạy từ thư mục gốc repository, Python >=3.10; không cần pip/virtualenv:

```bash
PYTHONPATH=tools/voice python3 -m unittest discover -s tools/voice/tests -v
PYTHONPATH=tools/voice python3 -m voice_control --text "Forward."
```

Khi thấy `PENDING_CONFIRMATION`, gõ `/confirm 1` rồi Enter trong 10s.
`/cancel`, EOF hoặc Ctrl-C hủy pending; `/stop` gửi STOP tới sink đã chọn.
Trong UDP active loop, cancel/EOF/Ctrl-C gửi STOP best-effort rồi đóng phiên.
Không có tùy chọn auto-confirm. Mỗi invocation xử lý một utterance.

Năm intent với11 cách nói khớp toàn câu (không cần đọc góc khi quay):

| Câu nói | Application object sau validation |
|---|---|
| `Forward` / `Go forward` / `Go straight` | `{"intent":"FORWARD","continuous":true}` |
| `Backward` / `Backwards` / `Go back` | `{"intent":"BACKWARD","continuous":true}` |
| `Turn left` / `Left` | `{"intent":"TURN_LEFT","angle_deg":90}` |
| `Turn right` / `Right` | `{"intent":"TURN_RIGHT","angle_deg":90}` |
| `Stop` | `{"intent":"STOP"}` |

Forward/Backward không có `distance_mm`. `continuous=true` chỉ mô tả yêu cầu;
không cấp quyền chạy vô hạn. Khi tích hợp, STOP, hết hạn authorization/heartbeat
hoặc control freshness, vật cản/fault và STM32 thu hồi quyền phải dừng chuyển động.
Host chỉ mô phỏng heartbeat/lease với fake STM32, chưa có safety integration thật. Confirmation không
phải STM32 Grant. Object trên không phải wire protocol.

[generate_grammar.py](scripts/generate_grammar.py) là nguồn grammar;
chạy script để tái tạo [grammar.tsv](shared/grammar.tsv), rồi chạy Python/Java tests.
Case, khoảng trắng và một dấu `.`/`!` cuối câu được chuẩn hóa. Không bỏ từ,
không fuzzy matching. Mọi câu khoảng cách cũ (`Move forward five meters`,
`Go backward two meters`), câu kèm góc (`Turn left 90 degrees`), câu ghép,
phủ định, câu hỏi và từ thừa đều bị từ chối. `Stop the wheelchair` cũng không
thuộc whitelist. STOP nhận hợp lệ hủy pending và emit ngay không
cần confirmation; `/stop` vẫn dùng được khi ASR đang chờ.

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

Chỉ khi có task riêng cho phép tải/so sánh thêm model, có thể thử base.en
(báo cáo lịch sử có so sánh trên grammar cũ):

```bash
(cd "$VOICE_WHISPER" && bash models/download-ggml-model.sh base.en)
```

Sau đó thay `--model` bằng `.../models/ggml-base.en.bin`; không nới parser
để chấp nhận transcript sai. Không coi việc nhận được STOP từ giọng nói là
đảm bảo thời gian dừng: dùng `/stop` hoặc nút STOP local để bỏ ASR đang chạy.

## Tài liệu và kiểm chứng

V5.1 xác nhận kiến trúc **PC → Wi-Fi UDP → Bridge**, Hand → ESP-NOW → Bridge;
STM32 giữ quyền cuối cùng với công tắc HAND/OFF/VOICE. Hiện chỉ mô phỏng bằng
Python, chưa có ESP32 UDP server hoặc switch wiring.

```bash
# Terminal 1: boot OFF; --mode mô phỏng thao tác chuyển switch sang VOICE
PYTHONPATH=tools/voice python3 -m voice_control.fake_bridge --mode VOICE
# Terminal 2: tự gõ /confirm 1, rồi /stop; active loop KEEP chỉ là mô phỏng
PYTHONPATH=tools/voice python3 -m voice_control --text "Forward." --udp 127.0.0.1:8765
```

Xem [V5.1 protocol, mode selector và tests](docs/V5_1.md). Không dùng UDP mode
này làm transport tới firmware thật hoặc coi ACK là motor execution.

- [Thiết kế/audit](docs/DESIGN.md), [nghiên cứu](docs/RESEARCH.md).
- [Android build và manual tests](docs/ANDROID.md).
- [Dataset và quy trình benchmark](docs/BENCHMARK.md).
- [V2–V3, kiểm chứng và quy trình microphone thủ công](docs/V2_V3.md).
- [Báo cáo lịch sử 16/11/2026 — schema khoảng cách cũ](docs/REPORT.md).

Microphone desktop đã functional PASS theo xác nhận người dùng: cả năm lệnh
được xử lý thành công ít nhất một lần, tổng ASR đúng 7/14 lượt thử nhỏ. Codex
không tự tái hiện microphone; phiên công cụ trước bị `Operation not permitted`.
Xem phạm vi bằng chứng, giới hạn ASR và quy trình terminal desktop trong V2_V3.md.

Việc tích hợp tương lai cần đặc tả riêng request/session ID, ACK, TTL, authority,
Grant/Epoch, STOP/fault/rearm và chống replay được duyệt. Không nối mock sink
trực tiếp sang driver hoặc ánh xạ voice vào Gesture REPORT.
