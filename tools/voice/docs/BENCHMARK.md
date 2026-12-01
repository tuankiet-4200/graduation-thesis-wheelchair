# Dataset và đo lặp lại

Hai manifest:

- `shared/smoke.jsonl`: 8 câu, 5 hợp lệ + 3 không hợp lệ; dùng eSpeak NG để
  kiểm pipeline có chạy. Đây là giọng tổng hợp, không đo độ tin cậy người dùng.
- `shared/benchmark-human.jsonl`: 14 câu, năm intent mới và chín câu không
  hợp lệ (phủ định, câu ghép, góc không hỗ trợ, câu theo khoảng cách cũ, hội thoại).
  Chưa có WAV microphone người dùng tương ứng. Không ghi số đo cho dữ liệu chưa thu.

Manifest/grammar cũ có thể khôi phục từ commit `9fbd3de`; kết quả lịch sử trong
REPORT.md/results không được sửa theo thiết kế mới.

## Tái lập smoke

```bash
export VOICE_WHISPER=/tmp/voice-whisper-deps/whisper.cpp
python3 tools/voice/scripts/synthetic_audio.py /tmp/voice-whisper-deps/audio
python3 tools/voice/scripts/benchmark.py \
  --manifest tools/voice/shared/smoke.jsonl \
  --audio-dir /tmp/voice-whisper-deps/audio --audio-kind synthetic \
  --whisper-cli "$VOICE_WHISPER/build/bin/whisper-cli" \
  --model "$VOICE_WHISPER/models/ggml-tiny.en.bin" \
  --output /tmp/voice-tiny-results.json
python3 tools/voice/scripts/smoke_e2e.py \
  --audio-dir /tmp/voice-whisper-deps/audio \
  --whisper-cli "$VOICE_WHISPER/build/bin/whisper-cli" \
  --model "$VOICE_WHISPER/models/ggml-tiny.en.bin"
```

Nếu thiếu `libespeak-ng`, cài tùy chọn `libespeak-ng1`; app production không
phụ thuộc nó. Script dùng en-us, 145 words/min, retrieval callback không ra
loa, thêm silence 0.25s hai đầu, linear resample 22050→16000 Hz. WAV hash
trong JSON giúp nhận biết khác biệt version TTS. TTS không được coi là giọng
người thật, và không được nới grammar để làm đẹp kết quả.

E2E script gửi `/confirm 1` **bằng chương trình kiểm thử** cho bốn movement
sau khi CLI hiển thị pending. STOP không được gửi confirmation. Harness kiểm
thêm negative transcript, cancel, hết hạn 10s và STOP khi ASR chờ. Đây là
automated test input, không phải xác nhận của người dùng hoặc microphone PASS.

## Thu dữ liệu thật sau này

Thu mỗi câu manifest thành `<id>.wav`, PCM16/mono/16 kHz, 0.25–8s. Dùng ít
nhất ba lượt/giọng, gồm giọng Anh của người dùng, ở yên tĩnh và nền ồn thực tế;
ghi microphone, khoảng cách miệng-mic, môi trường và máy/SoC/OS. Không có
motor tham gia. Thêm silence, tiếng quạt, nhạc và câu thoại ngoài grammar.
Audio cá nhân giữ ngoài Git; không upload cloud. Không bỏ ca nhận sai khỏi số liệu tổng.
Có thể tạo bộ synthetic khác bằng `--voice en --rate 175`; mặc định là en-us
145 words/min. Nếu chọn clip từ nhiều bộ để phủ các đường E2E, phải ghi rõ
nguồn/hash và không coi đó là benchmark độ chính xác độc lập.

Chạy cùng WAV trên tiny.en/base.en, tuần tự, không build/chạy benchmark khác
đồng thời. Dùng `--audio-kind human-recorded --repeats 3`. Lưu model hash,
revision, threads, CPU, tình trạng nhiệt/nguồn, backend, WAV hash. Nếu cần
latency ổn định, chạy một warm-up rồi nhiều lượt riêng; phân biệt cold/warm
filesystem cache và model context load. Android đo release build riêng.

Tách các chỉ số:

- Exact command match cho câu hợp lệ (intent + số nguyên), không chỉ WER.
- False reject và **false accept movement** trên câu không hợp lệ/tiếng ồn.
- Tỷ lệ STOP nhận đúng và thời gian **local** STOP; không suy ra thời gian
  dừng xe. Không dùng số `matches` tổng hợp để che khuất movement sai.
- Thời gian ASR p50/p95/max; capture, user confirmation và future transport
  đo riêng. Script ghi raw latency và median; với 8 mẫu không kết luận p95.
- Bộ test confirmation: xác nhận sai ID/cũ/lặp/hết hạn, STOP/cancel/background
  trong inference; bất kỳ kết quả cũ nào cũng không được tự phát lại.

Script benchmark chỉ nhận dạng/parse, không dispatch. Failure backend được
ghi lỗi, không tính là nhận dạng đúng một negative. Silence gate phải báo lỗi
riêng; ghi nhận việc không có command, không xem đó là chất lượng transcript.

Ngưỡng nghiệm thu thực tế cần được chốt sau khi có dữ liệu đại diện. Bộ smoke
nhỏ hiện tại chỉ là bằng chứng plumbing và phát hiện giới hạn model.
