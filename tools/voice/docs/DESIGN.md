# English direction voice — thiết kế V2–V3 (01/12/2026)

Worktree `graduation-thesis-voice`, branch `feature/voice-whisper`, baseline
`9fbd3de6fb1ac7d2068e6ca5d121ce8524bbb868`. Thiết kế do người dùng thay đổi
lâu dài, chờ trình GVHD phê duyệt: English only; không dùng khoảng cách cho
Voice tiến/lùi. Source/tài liệu cũ khôi phục được từ checkpoint trên.
`PROJECT_STATUS.md` vẫn cũ; không dùng nó để thay đổi baseline R3 do người dùng
xác nhận `2c3b2ddee89d406104c2c7ec93f2982a2c93f2e0`. Không sửa firmware.

## Schema và parser

- `Forward` → `FORWARD, continuous=true`.
- `Backward` → `BACKWARD, continuous=true`.
- `Turn left` → `TURN_LEFT, angle_deg=90`.
- `Turn right` → `TURN_RIGHT, angle_deg=90`.
- `Stop` → `STOP`, không có tham số chuyển động.

Python immutable dataclass; bool continuous được kiểm kiểu tường minh. Không có
field `distance_mm`; API cũ không được tiếp tục dùng ngầm. Java đồng bộ bool
continuous và góc. Generator → TSV chung → lookup toàn câu; chỉ case/whitespace
và một dấu chấm/chấm than cuối câu được chuẩn hóa. Không fuzzy/LLM/substrings.
Từ chối mọi câu khoảng cách cũ, góc tùy chọn, câu ghép/phủ định hoặc từ thừa.

## Session, output và an toàn

RECOGNIZED → PARSED → VALIDATED → PENDING_CONFIRMATION → CONFIRMED → MOCK_OUTPUT.
Giữ timeout monotonic 10s, ID pending và xác nhận một lần. Input mới, cancel,
error hoặc timeout vô hiệu pending cũ. STOP hủy pending và emit local ngay;
đường `/stop`/UI không chờ ASR xong. Session do UI thread sở hữu; worker ASR
không tự confirm/dispatch. Output chỉ là dictionary/JSON `MOCK_ONLY`.

Continuous là ngữ nghĩa yêu cầu, không phải quyền chạy vô hạn. Firmware tương
lai phải dừng khi STOP, authorization/freshness/heartbeat hết hạn, obstacle/fault
hoặc STM32 thu hồi quyền. Host chưa triển khai heartbeat/lease của firmware, không tự tạo
Grant/Epoch; confirmation không cấp quyền STM32. Không map object Voice vào
Gesture REPORT, không thêm trường vào packet hiện hữu. Transport, ACK/dedup,
nguồn có quyền và bounded failure/reconnect vẫn cần contract riêng trên R3.
V5.1 đã thêm [UDP/fake authority mô phỏng](V5_1.md), với HAND/OFF/VOICE;
đây không phải triển khai heartbeat/Grant/Epoch trong firmware thật. Kiến trúc
được xác nhận hiện tại là PC Wi-Fi UDP và Hand ESP-NOW cùng đi qua Bridge,
chỉ nguồn do switch HAND/OFF/VOICE chọn mới có quyền điều khiển.

## Audio và dependencies

Python >=3.10 stdlib; whisper.cpp CLI v1.8.2 tại commit
`4979e04f5dcaccb36057e059bbaed8a2f5288315`, tiny.en, `language=en`, CPU.
WAV PCM16 mono16kHz, 0.25–8s; không tự resample/cắt câu. RMS floor không phải
VAD và không chứng minh ý định/người nói. Transcript hallucination khớp grammar
vẫn có thể vào pending: cần người dùng xem lệnh trước confirmation.

ALSA arecord PTT bằng Enter; worker inference timeout/cancel. Không always-listen.
Android chỉ đồng bộ interface dùng chung, không mở rộng; host Java PASS không
đồng nghĩa APK/microphone PASS. Runtime/model/audio/log nằm ngoài Git; hướng dẫn
kiểm mic desktop và trạng thái xác minh ở [V2_V3.md](V2_V3.md).
