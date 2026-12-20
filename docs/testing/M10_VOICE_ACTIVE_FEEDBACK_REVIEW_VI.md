# VOICE feedback silence — 7 session mới, 20/12

## Kết luận và sửa tối thiểu

Đúng10 START ACCEPTED: Forward4, Backward3, Left1, Right2. Hai phiên STOP_CONFIRMED,
một Left COMPLETED, bảy UNCERTAIN. Operator quan sát motor quay được giữ riêng;
không suy ra PWM, central stop tick hay nguồn dừng chỉ từ PC log. Không xóa FAIL,
UNCERTAIN, ABORT cũ hoặc mở lại HAND/Triple/direction closeout đã chấp nhận.

**Chưa xác định lỗi firmware hoặc mismatch production period/deadline.** Lỗi đã
chứng minh là thiếu admission mạng trong standalone launcher: không kiểm SSID và
profile/runtime powersave trước microphone. Operator xác nhận chưa kiểm powersave
sau khi nối SoftAP trong bảy lượt. Receipt08:18:50 của preparation01 ghi FPT Telecom,
profile default/runtime ON; không được gán trạng thái đó cho SoftAP lúc08:20–08:23.
Preparation01 dừng trước run.once/capture/UDP/mic. Không có pcap mới trong7 session.

Đã sửa standalone để kiểm route/interface, actual SSID, profile disabled (dạng
`disable`, `2`, `2 (disable)`) và runtime OFF trước microphone/UDP. Receipt mới
`network_preflight.json` giữ cả command output và BLOCKED. Không tự sửa network,
mode hay quyền movement; operator đặt powersave OFF khi VM rời. Đây là correction
cho thiếu sót host đã biết, **chưa phải chứng minh giải quyết nguyên nhân7 lỗi**.

Giữ148ms, feedback max-age300ms, source300ms, authority/protocol/STOP, motion limit,
monitoring, manual confirmation, no restart và4thread ASR. Bổ sung counters chẩn
đoán tại những nhánh sẵn có trong DeviceSession: accepted, wrong session/source,
unknown request, context mismatch, age expired, nonadvancing report, regressed
elapsed và tuổi feedback accepted lớn nhất. Chỉ xuất ở TRANSPORT_END, không thêm
IO/clock call vào pump, không làm mới health giả hoặc sửa predicate.

## Reconstruction

| Session | Intent | Kết quả PC | Gap H→T khi UNCERTAIN (ms) |
|---|---|---|---:|
| VoDq3K | Forward | STOP confirmed | — |
| VoDq3K | Backward | UNCERTAIN | 148.532 |
| nzOTXG | Backward | UNCERTAIN | 149.293 |
| yqKpSk | Forward | UNCERTAIN | 150.242 |
| 68Zp6U | Right | UNCERTAIN | 149.051 |
| RkK4GV | Left | actual central COMPLETED | — |
| RkK4GV | Right | UNCERTAIN | 151.179 |
| qplWcz | Forward | UNCERTAIN | 152.262 |
| wWNKaf | Backward | STOP confirmed | — |
| wWNKaf | Forward | UNCERTAIN | 150.957 |

H là PC monotonic receipt của feedback accepted cuối; T là lần check cuối.
Hai lỗi sớm: VoDq3K Backward tạiSTARTsend+194.39ms và68Zp6U Right+183.16ms.
Hai lượt này không có ASR inference overlap trong cửa sổ im lặng. Tổng cộng6/7
lỗi không có recorded inference overlap;1/7 có, đồng thời cả2 lượt STOP thành công
cũng có overlap. Không có event ASR_TIMEOUT/FAIL trong bảy log. KEEP vẫn phát
50.214–55.832ms giữa các send quan sát được. Không có bằng chứng owner bị block
148ms do Whisper. Đây không phải WCET hay chứng minh scheduling không bao giờ trễ.

## Complete feedback path và contract thực tế

| Chặng | Cấu hình/semantics |
|---|---|
| STM32 `ICR/Src/icr_stm32.c` → UART | `ICR_STATUS_MS=40`; khiTX rảnh, RESULT được ưu tiên;40ms không phải network SLA |
| Bridge `app_b_lite.c` | Đọc UART, gọi vbl_status, listener poll trong cùng loop; vTaskDelay1 tick, sdkconfig1000Hz, không phải hard WCET1ms |
| Bridge `voice_b_lite.c` → UDP | latest genuine STATUS slot, mới có thì forward; không có forwarding timer150ms hoặc per-KEEP ACK. Frame có elapsed tại STATUS observation, report=central beacon |
| Bridge → STM32 renewal | publisher50ms; chỉ dùng source cache còn hạn300ms và genuine STATUS, không dùng feedback PC tự tạo |
| PC → Bridge | one-way KEEP50ms từ send, không chờ ACK; heartbeat có elapsed nguồn thật |
| PC freshness | epoch/token phải khớp, session/source đúng, request còn recent, ACTIVE đúng ID, report tiến modulo32, elapsed không lùi, age upper<300ms |
| PC silence | `now-health_received >= .148` → UNCERTAIN, restrictive STOP và hủy authority; không tự restart |

148pc-ms là contract rõ ràng từ14/12 để nhỏ hơn150bridge-ms dưới mô hình clock1%.
Nó chặt hơn max-age300ms của một datagram.300ms là độ cũ tối đa, không phải quyền
cho phép im lặng300ms. Tăng guard sẽ đổi conditional feedback-loss bound610/632ms;
không được coi đó là sửa config40/150ms.40ms production có thể gặp UDP jitter/loss,
nhưng chưa có đo current actual delivery gap để chọn deadline khác có căn cứ.

Source: `firmware/common/icr/icr.h`, STM32 `ICR/Src/icr_stm32.c`, Bridge
`main/app_b_lite.c`, `voice_b_lite.[ch]`, `voice_udp_listener.c`, actual RF5
`sdkconfig`, `esp32_components/espnow_link/espnow_link.c`; PC `device_session.py`,
`udp_transport.py`, `interactive.py`. Bridge APSTA đã gọi WIFI_PS_NONE; điều đó
không đặt power save cho laptop. Không chỉnh hoặc build những firmware này.

## Request-ID, report, context và receipt logging

Bridge dùng **watermark của request PC mới nhất** cho CENTRAL_STATUS, không dùng
request riêng cho từng report. Nhiều report40ms có thể cùng request-ID trong khi
KEEP50ms. PC vẫn gọi feedback() mỗi lần; chỉ RTT trace đầu tiên được ghi cho ID đó.
VoDq3K Backward, nzOTXG Backward và68Zp6U Right có last admitted report mới hơn
first-response trace cùng ID: chính log xác nhận reuse đã refresh H đúng.

Vì thế `KEEP.receive=null` không chứng minh heartbeat mất hay Bridge không xử lý;
khoảng cách giữa first-response traces không phải toàn bộ feedback cadence.
Recent cache8 mục tương ứng khoảng400ms phát KEEP, không yêu cầu ACK từng KEEP;
không thấy capacity/ID reuse defect. Có regression riêng kiểm advancing duplicate
ID, duplicate report, wrong session/request/token/epoch, age expired và fail-closed.
Last admitted feedback age upper trong7 lỗi25.534–88.770ms, không sát age limit300ms.
Không có context-change/reject error trong7 nguyên nhân. Tuy nhiên gói bị ignore
không có trong log cũ; chưa loại trừ packet loss, delivery delay hoặc filtering.

## Chỉ một lượt còn thiếu: đặt powersave OFF + pcap + lý do admission

Không chạy thêm mic-only/HAND/direction campaign. Một lượt chẩn đoán Forward→Stop
có thể thực hiện trong scope operator powered diagnostic đã duyệt, bánh nâng,
VM rời lúc setup, cutoff sẵn. Preparation02 mới giữ pins cho source logging và
preflight hiện tại; preparation01 cùng receipt BLOCKED giữ nguyên. Không flash.

VM rời, cutoff OFF; nối logic như lần đã hoạt động, chọn VOICE stationary nếu cần.
Chạy **một block trong terminal**, giữ terminal này cho confirmation:

```bash
(
set -e
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
nmcli connection modify id wheelchair-b-lite 802-11-wireless.powersave 2
nmcli connection up id wheelchair-b-lite
VOICE_WIFI_IFACE="$(ip -j route get 192.168.4.1 | python3 -c 'import json,sys; r=json.load(sys.stdin); assert len(r)==1; print(r[0]["dev"])')"
sudo iw dev "$VOICE_WIFI_IFACE" set power_save off
exec bash docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_feedback_once_20261220_02/run.sh
)
```

1. VM rời/cutoff OFF, bánh nâng/cố định, không người ngồi, cutoff trong tầm tay.
   Enter initial attestation; sudo password nếu cần. Không nối VM khi setup BLOCKED.
2. Chờ VERIFIED actualVOICE/STOPPED/IDLE và bidirectional STOP trongpcap, rồi READY.
   Cutoff OFF→nối VM→ON; bánh phải đứng yên.
3. Nói Forward, kiểm pending FORWARD, gõ `/confirm ID` một lần. Thấy quay: nói Stop
   ngay. Không hướng thứ hai, không confirm2.
4. STOP confirmed và bánh dừng: cutoff OFF→rút VM→`/quit`→Enter closing attestation.
   UNCERTAIN/LIMIT/lỗi/bất thường: **cắt và rút VM ngay**, launcher cleanup, không
   retry/re-arm/resume. Nếu phải keyboard STOP hay cutoff, ghi đúng nguồn dừng.

Capture120s độc lập, không đổi motion deadline; output giữ actual exit124/provenance,
drops, full payload, clock anchors và hash inventory. Không gán exit124 thành PASS
thiếu nguồn signal. Session02 chưa có run.once/ABORT/pcap hoặc hardware kết quả.

Pcap+H/T+counters phân biệt: (a) không có feedback đến host interface trước guard;
(b) có gói nhưng context/report/age bị loại; (c) gói hợp lệ có trên interface nhưng
PC không admit kịp. Interface capture không chứng minh userspace nhận. Nếu(a),
chưa gán chắc cho STM32, Bridge hay Wi-Fi; không suy diễn fix từ một lượt thành công.

## Launcher normal sau review

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash tools/voice/scripts/run_device_mic.sh
```

Giữ bốn thread, manual confirmation và persistent active spoken STOP. Nay có
NETWORK PASS trướcmic; READY vẫn chỉ microphone, cần actualVOICE ACK trước powered
admission. Ưu tiên lượt có pcap phía trên trước khi kết luận defect đã giải quyết.

## Software verification và preservation

61 test PASS: retained replay4 (gồm7 actual H/T cases), network5, shell/profile2,
old replay7, launcher mock10, C/PC integration33.33 integration dùng cached native
fixtures đã giữ ở `B_LITE/M9_2_VOICE/laptop_20261214_01/host`, không build mới,
không phải xác minh binary mới hay thực thi firmware trên board. Không mạng,
mic, ASR thật, reset, readback, build, flash, commit hoặc push bởi Codex.
Original7 raw hashes,10episode summaries và receipts trong
`evidence/M10_SYSTEM/voice_active_feedback_review_20261220_02/`.
Hand Phases2–5 vẫn chờ; không đóng root cause hoặc powered Voice scope bằng software PASS.
