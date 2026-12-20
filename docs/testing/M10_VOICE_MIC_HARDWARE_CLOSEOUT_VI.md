**Latest20December — microphone VM-OFF PASS below remains valid.**
The following powered attempt produced physical actuation but feedback silence
before spoken STOP; [review](M10_VOICE_POWERED_FEEDBACK_SILENCE_REVIEW_VI.md).
No new powered control/active spoken STOP PASS or Phase2–5 progression yet.

# PC Voice4-thread — microphone VM-OFF scoped hardware PASS

20/12/2026. **PASS: actual microphone nhận bốn hướng →manual pending →spoken STOP
hủy pending, actual central ACK. Chưa powered motor/active spoken STOP PASS mới.**

Raw session: `evidence/B_LITE/hardware/m10_rf5/voice_standalone_XUj0uO/voice_events.jsonl`.
35252bytes/68records, SHA256
`0f6d1921a5adfe5d7c0d0a4a85d6bbb1c2b126e98087964459569023eb3c2488`.
[Offline review](evidence/M10_SYSTEM/voice_mic_closeout_20261220_01/review.json),
[operator addendum](evidence/M10_SYSTEM/voice_mic_closeout_20261220_01/operator_addendum.json).
Không đổi raw/status hoặc chuyển verdict các session cũ thành PASS.

## Evidence thực

| Pending đúng | Transcript | ASR | STOP ACK RTT |
|---|---|---:|---:|
|/confirm1 FORWARD|forward.|1.106s|21.235ms|
|/confirm2 BACKWARD|Go back.|1.056s|73.179ms|
|/confirm3 TURN_LEFT|Left.|1.004s|95.387ms|
|/confirm4 TURN_RIGHT|Right.|0.904s|21.800ms|

Bốn transcript Stop tương ứng được ASR worker hoàn tất trước STOP send1.41–6.81ms;
owner xử lý priority mailbox/ACK trước khi in transcript. Mỗi ACK thực là
VOICE/STOPPED/IDLE/active0/empty token. Cùng operator xác nhận đã nói Stop, evidence
hỗ trợ speech-triggered pending cancellation. Nhãn mailbox tự nó gộp keyboard và
speech nên không dùng riêng nhãn đó làm proof. STOP thứ5 lúc đóng app không có
transcript tương ứng, không tính là spoken STOP; consistent với ending/keyboard
cleanup rồi worker shutdown, không bịa key `/quit` hoặc physical disconnect time.

Không CONFIRM_RESULT/ARM/START trong recorded PC evidence; năm request traces chỉ
có STOP. Không có STM32 START counter capture để independently kiểm mọi input từ
ngoài PC. VM rời là operator confirmation, không là phép đo điện áp trong log.

Microphone READY: warmup57frames, startup77, saturation435samples được loại ở
stabilization; noise floor0.00356568, selected threshold0.00891420<ceiling0.020.
Không ASR_TIMEOUT/ASR_RECOVERED/FAIL_CLOSED/UNCERTAIN; first_exception/unhandled_timeout
null, hai worker exit0. Closing `health_failure=worker process not alive` được
report sau `workers.close()` theo source; không phải spontaneous unhealthy runtime.
Actual shell exit không được lưu, không tự tạo exit0 receipt cho application.

Năm DISCARDED_STALE_AUDIO đều before_barrier=true/age_expired=false: bốn STOP
result và một clipped tail đi qua boundary mới sau STOP, không tái phát lỗi age2s.
Hai Right transcript cap/clipped_tail không hoàn chỉnh bị từ chối đúng; câu Right
hoàn chỉnh sau đó mới tạo pending. Không claim first-attempt/statistical recognition
reliability hoặc bỏ completeness guard. Không cần tối ưu VAD hay lặp mic-only.

## Cross-source STOP supplementary

Operator báo thêm: UDP STOP khi HAND selected trả STOPPED/IDLE, RTT28.14ms.
Ghi riêng là supplementary operator-reported idle transaction. Raw mic log này
chỉ có VOICE ACK, không chứa packet/receipt của HAND28.14ms; không bịa payload,
timestamp, trace identity. Historical HAND ACKs khác đã có ở jCOraw nhưng không
gán chúng cho observation mới. M10-XSTOP-ACK-01 intermittent timeout/rootcause vẫn
OPEN; không claim active cross-source STOP hoặc reliability issue đã resolved.

## Progression

Retain PC `ed3eb76c`, Hand diagnostic/RF5 Bridge/STM32 F-01 OBSTACLE0 và mọi archive.
Bảy retained full-readback files kiểm offline, không actual readback/build/flash.
Chỉ [một powered Forward →spoken Stop đề nghị](M10_VOICE_POWERED_FORWARD_ONCE_VI.md),
bánh nâng/cutoff, explicit confirmation; chờ powered approval riêng. Không lặp
mic-only/bench directions, không F-01 hay campaign mới. Sau actual powered result
và review mới local checkpoint rồi Phases2–5; chưa sửa Hand/STM32 ở bước closeout này.
