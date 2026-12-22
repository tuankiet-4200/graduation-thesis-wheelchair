# YMRL6R — practical VOICE compatibility PASS với HAND-final

Review offline22/12/2026. Giữ nguyên cả6 raw files của `voice_normal_YMRL6R`,
bao gồm208056-byte `voice_events.jsonl`. [Inventory SHA256](evidence/M10_HAND_FINAL/voice_YMRL6R_recalibration_review_20261222_01/raw_inventory.json)
và [derived review](evidence/M10_HAND_FINAL/voice_YMRL6R_recalibration_review_20261222_01/voice_review.json).
Không thao tác hardware, không build/flash hay sửa runtime.

| Confirmation | Intent | Actual terminal |
|---|---|---|
|1|Forward|LIMIT / RUN_LIMIT|
|2|Backward|STOPPED|
|3|Right|COMPLETED / TURN_COMPLETED|
|4|Left|COMPLETED / TURN_COMPLETED|
|5|Right|HAND WRONG_MODE → MODE_WAIT, ARM only/no START|
|6|Forward|Fresh MODE_READY/AUTHORIZED → START → STOPPED|
|7|Backward|LIMIT / RUN_LIMIT|
|8|Forward|HAND WRONG_MODE → MODE_WAIT, ARM only/no START|
|9|Forward|Fresh MODE_READY/AUTHORIZED → START → LIMIT/RUN_LIMIT|

- Đúng7 accepted START. Mỗi movement session có một ARM AUTHORIZED và một START
  ACCEPTED/VOICE/ACTIVE; terminal IDLE/active0/empty token. Không thêm START ở hai
  refused sessions. Recovery dùng session, speech và pending confirmation ID mới;
  không replay command/token cũ và không /resume.
-507 accepted feedback, mọi rejection counter0, không dropped transport trace,
  không ACTIVE UNCERTAIN/unexpected BLOCKED hoặc ASR_TIMEOUT. Maximum estimated
  accepted feedback age115.197ms. Đây là host feedback estimate, không one-way
  network latency; không có pcap/per-packet STATUS journal để báo interarrival max.
- Hai STOPPED có active ASR Stop clip: audio bắt đầu sau START ACK, ASR hoàn tất
  trước STOP send, transcript được owner log ngay sau priority STOP processing.
  STOP RTT lần lượt35.271ms (Backward) và26.145ms (Forward). Source mailbox dùng
  chung speech/keyboard; không có raw key journal để khẳng định loại trừ mọi
  simultaneous keyboard input. Đây là speech-correlated active STOP, tách khỏi
  final idle shutdown STOP22.355ms. RUN_LIMIT là central terminal bình thường,
  không nhận nhầm thành spoken STOP hay communication failure.
- Idle readiness actual VOICE/STOPPED/IDLE PASS. Final STOP confirmed, exit0;
  first_exception/unhandled_timeout null, workers đều exit0. Text post-close
  `health_failure=worker process not alive` giữ nguyên, không phân loại thành
  unhealthy worker khi ACTIVE. Nhiều utterance không đúng grammar bị từ chối,
  không tự phát movement.

**Supported verdict:** practical normal-app VOICE compatibility với ba HAND-final
applications accepted; operator báo vận hành vật lý trơn tru. Physical observations
được ghi riêng, không giả có snapshot PWM/encoder hay phép đo góc quay trong lượt này.
Không suy statistical reliability, ground90° accuracy hoặc toàn bộ safety acceptance.

Giữ các ACTIVE feedback-silence failures trước, packet batching và startup limitation
chưa giải quyết; lượt tốt này không xóa chúng. Không yêu cầu lặp VOICE để kiếm thêm
campaign PASS. HAND improvements chưa đóng vì [recalibration replacement cần review](M10_HAND_RECALIBRATION_PROPOSAL_VI.md);
obstacle vẫn HOLD, không checkpoint acceptance tổng thể khi issue này còn mở.
