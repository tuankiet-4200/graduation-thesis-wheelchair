Operator đã duyệt đúng một diagnostic tiếp theo. [Runbook một lệnh đã mock](M10_VOICE_FEEDBACK_ONCE_RUNBOOK_VI.md); chưa thực thi hardware. Các kết luận và giới hạn bằng chứng bên dưới giữ nguyên.

# Powered VOICE Forward — actuation observed, feedback silence unresolved

20/12/2026. **Operator-observed powered VOICE actuation SUCCESS; powered control
verification INCOMPLETE. Active spoken STOP chưa PASS trong lượt này.** VM giữ rời.
Không đổi hoặc gán lại verdict các campaign cũ/microphone VM-OFF PASS.

Raw: `evidence/B_LITE/hardware/m10_rf5/voice_standalone_1yw99m/voice_events.jsonl`,
28742bytes, SHA256
`c78651983f950d579d74b164aae36cb0115f3aea7cb0a24b7d60fb327c5473ec`.
[Offline reconstruction](evidence/M10_SYSTEM/voice_feedback_silence_20261220_01/review.json).
Original remains byte-identical; script/result exclusive. Operator confirms wheels
rotated <1s and did not issue spoken STOP before interruption. Actual rotation
duration/direction/output PWM/encoders are not independently measured in this log.
Pretest VOICE/STOPPED/IDLE ACK RTT69.82ms is separately operator-reported; raw
pretest receipt/timestamp is not included, not fabricated here.

## Timeline thực

PC monotonic timestamps below are application send/handling/logging, not kernel
packet arrival. Central report is a separate clock; Bridge elapsed is ARM-relative.
Không đồng bộ chúng bằng cách trừ absolute PC time với central tick.

| Event | PC monotonic | Relative START send | Central report / outcome |
|---|---:|---:|---|
| Forward pending /confirm1 |3064.285441849|—|Complete FORWARD, continuous=true|
| ARM send→reply |3068.682175495→3068.723656944|−41.550ms send|AUTHORIZED,723692; RTT41.481ms|
| START send→reply |3068.723725178→3068.743875455|0→20.150ms|ACCEPTED/ACTIVE, active2,723712|
| Last admitted observation |Receive time not logged|Not inferred|CONTINUING/CENTRAL_STATUS, request2,report723737,elapsed46|
| KEEP3 send |3068.776083780|52.359ms|One-way heartbeat, no per-KEEP ACK required|
| KEEP4 send |3068.828808881|105.084ms|No first-associated response in trace|
| KEEP5 send |3068.881932512|158.207ms|No first-associated response in trace|
| UNCERTAIN event |3068.924796225|201.071ms|central feedback silence|
| First later STOP confirmed |3081.123151706|12.399s|New client STOPPED/VOICE/IDLE,report736200; RTT20.597ms|

Đúng một confirmation/START ACK trong PC log; không second START/automatic restart.
Manual confirmation trong10s, actual token/epoch/active/mode match. Actual central
start_ms/generation/targets/stop_ms/first fault/counters không có telemetry trong
session này; không suy từ command ACK thành measured target/PWM hoặc exact motion
duration. Operator wheel observation là phần chứng minh actuation vật lý riêng.

KEEP gaps52.359/52.725/53.124ms: không có150ms scheduling stall giữa các send này,
không synchronous wait cho từng KEEP. Null response fields **không phải chứng minh
KEEP bị mất**: production KEEP chỉ cập nhật source cache, feedback là asynchronous
central STATUS. Ba KEEP đã send từ PC; không chứng minh Bridge đã nhận cả ba.

## Guard gây UNCERTAIN và giới hạn chính xác của reconstruction

`DeviceSession.pump`, device_session.py:159–161:
`now - health_received >= .148` →ProtocolError(`central feedback silence`).
148ms PC guard khác150ms RPC deadline,300ms source-age ceiling, central120/160/200
proof/deadlines và Voice4s cap. Các giá trị giữ nguyên.

Last response là STATUS **mới hơn START ACK** (723737>723712), cùng session/token/
epoch/active2/VOICE. `feedback()` đã cập nhật health_received. Nhưng request2 có
first receive timestamp từ ACCEPTED; `_trace_reply()` chỉ ghi một lần/request.
Do đó không được dùng START ACK receive làm exact last health timestamp.

Gọi H=last admitted feedback receive, T=clock dùng để check guard, E=UNCERTAIN log.
T/H chưa được lưu trong raw. Bounds bảo thủ, cùng PC clock:

- H nằm trong [3068.743875455,3068.776796225].
- Deadline H+0.148 nằm trong [3068.891875455,3068.924796225].
- T−H ≥148ms và ≤180.921ms.180.921ms là upper bound tính từ START first ACK,
  **không phải gap chính xác**. E sau các restrictive-send attempts, không là T.
- Ngay cả elapsed=0, feedback timestamp-age ceiling300ms chưa thể hết hạn trong
  window này: conservative max244.621ms. Không phải300ms filter rejection.
- Current request IDs2–5 đều ở recent history (capacity8); không bị evict. Valid
  new report/context trên các ID đó được source nhận. Wrong session/request hoặc
  duplicate/non-advancing report vẫn có thể bị discard, nhưng không có RX payload
  để chứng minh đã xảy ra. Token/epoch/schema mismatch có error khác silence.

## STOP đã xảy ra như thế nào?

Supported PC path: guard→`UDPClient._uncertain` best-effort STOP→Interactive.poll
best-effort STOP rồi BLOCKED/retire→CLOSE. Các early STOP/CLOSE không đi qua `_send`
trace logger, nên không có exact send/ACK receipt cho chúng. Source kế tiếp sẽ
không KEEP/re-arm; không suy send thành delivery.

STOP confirmed đầu tiên trong raw **sau UNCERTAIN12.198s**; Stop audio bắt đầu
3079.0053, sau interruption10s. Đây là late idle spoken STOP, không active spoken
STOP. ACK epoch đã +1 ở lần sau phù hợp source retirement nhưng không phân biệt
được PC STOP/CLOSE, Bridge retirement hoặc proof expiry trước đó.

Chưa biết exact central first STOP cause/time hoặc liệu Monitor/proof expiry đã
đi trước PC restriction. Không có central telemetry/Bridge trace, không loại trừ
fault chỉ vì không có FAULT reply trên PC. Wheels<1s không đo được thời điểm cắt
output. Không gọi shutdown/late STOP ACK là proof độc lập của initial stop.

Console “STOP confirmed — Listening” không có nghĩa tự resume sau UNCERTAIN:
source giữ `blocked=True`; LIVE_STATUS vẫn BLOCKED, không auto restart. Đây là
wording limitation, không cơ chế recovery hoặc nguyên nhân feedback silence.

## Tách các candidate cause

| Hypothesis | Evidence hiện tại |
|---|---|
| Four-thread Whisper contention trực tiếp | **Không phù hợp window này**: Forward ASR hoàn tất3064.284758, trước ARM4.397s; ASR kế bắt đầu3073.363010, sau UNCERTAIN4.438s. Process con đã được reap trước result. Không inference overlap; không rollback threads. Other CPU load/OS scheduling không đo. |
| PC owner/scheduling | KEEP52–53ms, no worker exception/timeout; không gross owner stall được chứng minh. Exact RX admission/filter timestamp còn thiếu. |
| Central/Bridge feedback | STATUS723737 đã đi central→UART→Bridge→UDP→PC, chứng minh path ban đầu hoạt động. Không có later telemetry để kết luận central ngừng sản xuất hoặc còn tiếp tục. |
| Bridge UART recovery/publication | Central scheduled STATUS40ms; Bridge accepts valid ACTIVE STATUS và emits CENTRAL_STATUS; UART recovery có thể suppress it. No Bridge recovery log/counter tại incident, chưa xác định producer. |
| UDP loss/latency/host receive | Có thể phù hợp nhưng **chưa xác nhận**: không pcap, kernel arrival hoặc socket discard records. Current network power-save state không được ghi. Không gán Wi-Fi interference từ pretest RTT69.82ms. |
| Mode/session/token/filter | START và last feedback match; valid IDs2–5 không evict. Không có evidence context mismatch/filter defect; dữ liệu incoming sau last feedback không được lưu. |

Bridge autonomous UART publisher50ms uses fixed genuine STATUS proof, source cache
300ms. Nó có thể tiếp tục trong một khoảng sau START dù KEEP PC chưa đến; ngược
lại central retirement có thể stop feedback. Không chọn chiều causality khi chưa
có packets/counters. Deployed Bridge/central source hashes match manifests; không
đọc lại flash. Two PC transport modules byte-identical to indoorV3 checkpoint.

## Quan hệ incident cũ

- [Failed Turn Left16Dec](B_LITE_VOICE_TURN_FEEDBACK_SILENCE_REVIEW.md): cùng148ms
  guard/advancing START-id STATUS nhưng exact receive timestamp missing. Case đó
  đã xuất hiện trước profile4-thread. Symptom không chỉ xảy ra ở turn hoặc sau
  profile4-thread; cùng symptom không chứng minh cùng downstream cause.
- [Successful turns pcap](B_LITE_VOICE_POWERED_TURNS_CLOSEOUT.md): feedback gaps
  max71.278/87.039ms, central report40/44ms, same guard worked. Không chứng minh
  intermittent failure đã repaired.
- M10-XSTOP-ACK-01 là synchronous idle STOP RPC timeout, không cùng event với
  active feedback148ms. HAND STOP successes28.14ms và raw successes khác vẫn là
  supplementary; original timeout cause chưa đóng.
- Assembled idle Bridge-source STOP là actual STOP packet/source2 có central
  snapshot. Lần này không có record đó; không gán cùng RF/UART/power cause.

## Minimal PC correction đã chuẩn bị — diagnostic-only

Thiếu hụt logging được chứng minh: H và T vốn còn trong DeviceSession sau cancel,
nhưng không được lưu. Chỉ thêm `feedback_clock` vào TRANSPORT_END: last_check,
last_accepted, gap_ms, last_report/elapsed. Snapshot các scalar đã có, **không thêm
clock call/loop/socket**, không thay control/protocol/filter/guard/deadline/ASR.
Ở failure path, STOPs vẫn đi trước report. Bảy replay tests gồm capture exact H/T
cho dữ liệu synthetic trong bounds (không phải recovered real gap) PASS;45 focused
owner/recovery/profile regressions PASS. Không chạy lại broad suites/ASR/mic.

Đây không phải correction root cause; source patch giữ uncommitted để review.
Original raw và source hashes lúc incident giữ nguyên trong review.json. Không
commit claim powered control complete hoặc bắt đầu Hand Phases2–5.

## Next test ngắn nhất — proposal, chưa thực hiện/được cấp power mới

Không lặp mic-only/HAND/turns, không VM-OFF logical START gây Monitor fault/F-01,
không UDP stress campaign. Không đủ evidence để tune firmware/timeout hoặc xác
định một wiring correction cụ thể.

Đề nghị **một lượt hoàn tất Forward→spoken Stop** với current4-thread runtime,
manual confirm1START và physical cutoff, thêm đúng một passive UDP recording:

1. VM rời: xác minh current interface/permissions/file creation, profile powersave
   disabled và runtime off bằng helper có sẵn; nếu đã đúng không đổi setting.
   Recorder bắt đầu **trước** connectivity STOP, full payload, filter
   `host 192.168.4.1 and udp port 8765`. Reuse corrected M10.1 recorder provenance,
   nonblocking capture/independent bounded host budget (đề nghị120s, không runtime
   motion deadline), owned cleanup/drop stats; recorder lỗi thì không nối VM.
2. Chỉ sau approval mới: elevated secured riderless wheels/cutoff accessible,
   fresh actual VOICE/idle, same persistent microphone. Một manual Forward;
   nói Stop ngay khi quay. Abnormality đầu tiên →cắt/rút VM, không retry/re-arm.
3. Preserve pcap +new feedback_clock +existing event log. Nếu packet advancing/
   matching đã tới host trước deadline nhưng PC không admit: narrow host receive/
   processing/filter boundary. Nếu không tới: narrow Bridge-send/network path,
   **không** tự kết luận radio cause hoặc central source outage.
4. Review trước mọi thay đổi khác/Hand2–5. Không yêu cầu một bộ A/B/C campaign mới;
   chỉ chuẩn bị minimal operator wrapper/mock sau khi scope này được review.

Không execute capture, interface query, microphone, UDP/device command hoặc motor
action bởi Codex. VM tiếp tục rời trong debugging. Không build/flash/reset/push.
