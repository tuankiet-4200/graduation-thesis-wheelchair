**20December supplementary evidence:** operator reports UDP STOP under HAND
returned STOPPED/IDLE ACK, RTT28.14ms. [Separate addendum](evidence/M10_SYSTEM/voice_mic_closeout_20261220_01/operator_addendum.json).
The supplied XUj0uO microphone JSONL contains VOICE ACKs only; no raw HAND28.14ms
payload/timestamp is fabricated. Earlier retained jCOraw also has two HAND STOP
ACKs (89.512/79.821ms), different observations. These successes do not localize
or resolve the original intermittent timeout and do not prove active cross-source
physical STOP or communication reliability. No repeat merely to obtain clean
history; preserve original failures and reviewed guards. Older next-test advice
below describes the evidence gap at that earlier date.

# M10-XSTOP-ACK-01 — kết luận offline và phép kiểm tối thiểu

18/12/2026. Không có sửa firmware, timeout hay hardware access.
[Review gốc giữ nguyên](M10_HAND_UDP_STOP_REVIEW.md).

## Có thể kết luận

- Actual HAND ACK, released/calibrated Neutral, Wi-Fi/powersave đã PASS trước lần lỗi.
- PC gửi duy nhất **STOP request1** lúc2026-12-17T20:17:07.741210Z; không ARM/OPEN/START.
  Nhận/RTT/authority null, UNCERTAIN timed out, exit2. Không có WRONG_MODE response.
-39 paired snapshots/120 CLI được review trước đây; pair cuối trước send42.377ms.
  Một raw snapshot ACK750/tick17164337 sau ABORT chưa có companion, không dùng làm
  admitted pair. STOP/soft/resync tăng nhưng thiếu request identity để gán riêng.
- Không có pcap/Bridge UDP receipt/correlated central STOP RESULT trong attempt đó.
  Vì thế không xác định được request tới Bridge chưa, central xử lý chưa hay reply
  về PC chưa. Không kết luận nhiễu Wi-Fi, firmware HAND-specific hoặc serial cause.

## Trace source thực

| Lớp | Source | Kết quả review |
|---|---|---|
| PC | `tools/voice/voice_control/device_session.py:stop` | STOP trực tiếp, không open; đòi STOPPED/IDLE/active0/token rỗng, không đòi modeVOICE |
| UDP Bridge | `firmware/esp32_bridge/main/voice_b_lite.c:vbl_receive` | STOP đi trước OPEN/WRONG_MODE, binding/control-lock checks; reset/restrict rồi queue request STOP |
| UART/reply | `vbl_take`, `vbl_result`, `vbl_reply`, `voice_udp_listener.c` | Chỉ reply sau result phù hợp seq/hand/intent; queue/reply budgets giữ nguyên. Source không chứng minh thực tế frame đi/đến trong attempt lỗi |
| Central | `firmware/common/icr/icr_lite.c:voice_receive` | Restrictive STOP/CLOSE được xử lý trước selected-VOICE admission; không cấp authority/restart |

4 existing focused Python checks vừa PASS với **in-memory socket**, không socket
thật: retained timeout trace, direct STOP accepted dưới HAND/VOICE, timeout vẫn
UNCERTAIN/no retry, RF-only scope không lén chạy UDP. Không compile lại firmware.
Chưa chứng minh được defect → không có correction firmware được biện minh.

## Một phép kiểm đề nghị,0START, chỉ khi thiếu evidence thiết yếu sau review

19December: F-01 hardware recovery hoãn/chưa verified; không chờ một campaign
F-01 khác. Ưu tiên lắp ráp/nguồn; đề nghị này chưa có approval hay execution mới.

Không ghép vào Triple/Held-source đã đóng; không dùng session/once/ABORT cũ.
Giữ VM physically disconnected; source/USB identities dùng readback đã verified.
Console một lần; Hand released/Neutral; actual HAND ACK và7s output-off/stationary.

- Trước STOP: xác định đúng Wi-Fi interface đang dùng, endpoint192.168.4.1:8765;
  passive full-payload capture, timestamps, file mở được/quyền hợp lệ. Chỉ filter
  `udp and host 192.168.4.1 and port 8765`; không đổi timeout hoặc tự chọn interface
  khác khi sai. Capture bounded, dùng corrected M10.1 recorder cleanup/provenance,
  không chép recorder cũ có lỗi exit124. Không cần packet capture trong F-0108.
- Một request STOP bằng V3 client, không ARM/START; giữ150ms deadline. Ghi send,
  result/timeout, actual exit. Không tự resend và không lấy STOP cleanup làm request
  thứ hai để “PASS”. Nếu cleanup gửi restrictive CLOSE, ghi riêng đúng type/cause.
- Giữ capture/telemetry đến output-off ending ngắn; đóng recorder có receipt đúng
  nguyên nhân, về Home. Hash pcap/decoded payload, correlate PC session/request,
  central STOP/result/epoch/counter. Không đồng bộ hóa hai clock bằng giả định.

| Quan sát mới | Verdict có thể nhận |
|---|---|
| STOP wire + matching STOPPED/HAND/IDLE + central off | Scoped idle XSTOP ACK PASS; không active stop-distance acceptance |
| Central action đúng nhưng reply thiếu/late | Characterized ACK/reception limitation, không logical STOP failure; đánh giá ảnh hưởng admission, không tự coi mọi use-case PASS |
| Chỉ thấy outgoing packet | Chưa chứng minh Bridge/radio nhận; không đoán nguyên nhân |
| Không thấy central action và thiếu matched reply | OPEN/INCOMPLETE; không ground admission dựa trên lời khẳng định STOP đã hiệu lực |

Đây là procedure chuẩn bị để review, chưa phải approval/launcher hardware mới.
Không cấp sẵn lệnh dùng expired campaign hoặc recorder cũ. Final command chỉ assemble
sau review essential safety/readiness nếu cần; không phải chờ F-01 hoặc thuật toán mới.
