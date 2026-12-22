# VOICE: khoảng trễ sau phía ứng dụng Bridge, chưa tách Wi-Fi/driver

Review offline 22/12/2026, trong timebox 30 phút. Không truy cập hardware, chạy lại
diagnostic, đổi firmware/deadline, build hoặc flash. Evidence gốc giữ nguyên tại
`B_LITE/hardware/m10_rf5/voice_vmoff_boundary_20261222_01/`.

**Kết luận:** đã thấy batching/delay giữa timestamp phần mềm Bridge và kernel
ingress của host. Chưa có lỗi logic ứng dụng Bridge được chứng minh để sửa. Không
được diễn giải thành đã loại trừ toàn bộ UART, đã biết root cause Wi-Fi cụ thể,
hoặc đã sửa intermittent ACTIVE feedback silence.

## 1. Identity, số liệu và timestamps

Replay [analysis.json](evidence/M10_HAND_FINAL/voice_vmoff_boundary_review_20261222_01/analysis.json),
[CSV từng khoảng gói](evidence/M10_HAND_FINAL/voice_vmoff_boundary_review_20261222_01/packet_intervals.csv),
[source identity](evidence/M10_HAND_FINAL/voice_vmoff_boundary_review_20261222_01/source_identity.json).
Script `analyze_retained.py` trong cùng thư mục chỉ đọc file, không có device,
subprocess hay network call. Mọi assert đã PASS; đây không phải test firmware mới.

- Hash/size **31 file** trong inventory gốc khớp; không có file thêm/mất trong
  dataset. Pcap 107347 byte, 328 packet, record đầy đủ, kernel drops 0.
- Capture actual exit124 được giữ nguyên. Signal INT vào owned PID đã ghi nhận
  sau khoảng 12,206s, trước independent17s deadline; recorder đóng khoảng12,253s.
  Phân loại INTENTIONAL_INTERRUPTION dựa provenance, không dựa riêng exit124.
- Đúng **ARM request1 → STOP request2**, không START/KEEP/MODE/CLOSE. ARM authorized
  và STOPPED đều thực sự VOICE/IDLE; zero START theo counters. Snapshot cuối
  output_inhibited1, authorized/STBY/CCR1/CCR2/PI/drive_permit0, faults0.
- 295/295 observer packet q1..295, không thiếu/đảo thứ tự; Bridge observer_ok295,
  observer_error0. Ethernet đích unicast `b4:8c:9d:d3:89:a9`, không phải broadcast.

| Khoảng giữa hai STATUS observer | Min | Median | P95 | Max |
|---|---:|---:|---:|---:|
| Host pcap ingress (ms) | 0 | 29,751 | 143,604 | **215,349** |
| Timestamp Bridge trước sendto (ms) | 27 | 40 | 41 | **42** |
| Bridge UART RX timestamp (ms) | 38 | 40 | 41 | **42** |
| STM32 beacon tiến triển (ms) | 40 | 40 | 41 | **42** |

P95 ở đây là order statistic floor(0,95×(n−1)), n294, không phải reliability study.
Có **10 khoảng host ≥148ms**, 105 khoảng ≤5µs và 53 cụm cùng timestamp host.

Khoảng lớn nhất, packet index zero-based137→138, q119→q120:

| Điểm | UTC host pcap | Bridge ms | Bridge RX ms |
|---|---|---:|---:|
| q119 | 2026-12-21 18:34:55.379973 | 8699071 | 8699070 |
| q120 | 2026-12-21 18:34:55.595322 | 8699111 | 8699110 |

Host gap215,349ms so với Bridge/RX gap40ms: **độ trễ tương đối tăng175,349ms**.
Đây không phải phép đo absolute one-way latency vì clock Bridge/host chưa đồng bộ.
q120..q124 được tạo trải160ms ở Bridge nhưng cùng xuất hiện tại host lúc
18:34:55.595322. Timestamp host độ phân giải microsecond không cho biết chúng
thực sự cùng lên sóng hay cùng được NIC/driver giao lên kernel.

Host wall/monotonic offset đổi chỉ256ns giữa hai anchors. Pcap→Python receive ở
q119/q120 chỉ khoảng0,126/0,152ms. Sau giao dịch ARM/STOP, q≥7 có median0,165ms,
max3,156ms. Q3 chờ trong socket khoảng157ms là do launcher đang thực hiện hai RPC
đồng bộ; **không dùng điểm này để chẩn đoán scheduling của app Voice bình thường**.
Khoảng215ms đã hiện ngay trong kernel pcap, không do app đọc/log chậm.

ARM kernel RTT36,089ms / app36,481ms. STOP kernel129,903ms / app130,162ms, đều dưới
RPC150ms. STOP ACK packet22, observer q5 packet23 và q6 packet24 cùng timestamp
18:34:50.932975. Bridge ghi q5/q6 cách40ms; control_at cuối8694518 sớm hơn q6
ms8694585 khoảng67ms. Đây là bằng chứng batching tác động cả port8765 và8766,
không riêng observer socket. `control_at` cũng là timestamp phần mềm, không on-air.

## 2. Ranh giới nào đã và chưa được chứng minh

| Giả thuyết | Đánh giá từ dataset này |
|---|---|
| STM32 ngừng sản xuất STATUS215ms | Không phù hợp với beacon40..42ms, STATUS TX done+300 và cumulative max completion-gap47ms không tăng. Chỉ kết luận cho cửa sổ này. |
| Main-loop Bridge ngừng chạy215ms / đợi callback RF | Không phù hợp với loop max12ms không tăng, q liên tục, UART RX38..42ms, RF API max2ms. |
| JSON/UDP forwarding bỏ gói | Không thấy ở observer:295 enqueue-success và295 nhận đủ, không UDP error mới. API success chỉ chứng minh enqueue, không xác nhận on-air. |
| Dồn ở stack/driver ESP32, Wi-Fi MAC/air/reordering hoặc NIC/driver host | Phù hợp nhất với cụm nhiều timestamp Bridge khác nhau cùng kernel timestamp host. **Chưa tách được các thành phần này.** |
| Python/ASR xử lý chậm là nguyên nhân gap215ms | Không phù hợp: không ASR/mic và gap có trước Python receive; q120 đọc sau ingress0,152ms. Không suy rộng thành mọi session Voice đều không có scheduling issue. |
| UART hoàn toàn tốt trong mọi tình huống | **Không được kết luận.** Observer timestamp là software RX, không electrical trace; ACTIVE chưa chạy. Cumulative Bridge line_error206/status_gap1512ms đã tồn tại trước phép đo. |

STM32 STATUS attempt/start+301/done+300; HAL error+0. Bridge STATUS RX+294,
RESULT RX+2; UART parser/line errors+0. Các cửa sổ RAM/B/D khác thời điểm, nên
**không lấy300−294 thành6 UART packet mất**. Main-gap5ms, STATUS start-gap46ms,
completion-gap47ms, TX duration5ms đều là maxima cumulative không tăng.

RF callbacks+292, send_errors+0; ESP-NOW vẫn hoạt động song song. Đây là coexistence
thực tế, chưa là chứng cứ nó gây batching. Không có motor power hay inference nên
hai yếu tố đó không cần hiện diện để tạo khoảng trễ này; chúng vẫn có thể ảnh
hưởng thêm trong ACTIVE ở session khác.

## 3. Retirement, STOP và counters

- Actual central epoch `e4204157869925a2`→`...a3` xuất hiện từ q5 sau STOP. Không
  có epoch/mode change tiếp theo; toàn bộ q5..295 modeVOICE, reset_count381,
  cause2=`VPD_STOP`. Khoảng215ms xảy ra nhiều giây sau khi STOP đã hoàn tất.
- `reset_count+2` là **vbl context resets**, không phải ESP32 reboot: source gọi
  `vbl_reset` khi nhận UDP STOP và khi xử lý STOP RESULT. Bridge tick vẫn tiến.
  Không có external STOP/UART-recovery cause mới sau admission trong observer.
- `icr_stops+2` phù hợp STOP path hiện có: vbl_reset của context bound đặt
  stop_pending (restrictive ICR_STOP), sau đó gửi pending ICR_V_STOP để lấy actual
  terminal ACK. Chỉ có một UDP STOP từ operator/helper, không retry.
- `comm_resyncs+1` phù hợp ARM/open mới giải phóng comm_hold đã có ở snapshot
  trước. `comm_soft+1` phù hợp proof đã giữ lại sau revoke hết hạn; source
  icr_lite giữ original proof và không retire epoch đã dùng lại. Không có event
  timestamp/cause độc lập để chốt chính xác tick tăng này; không gọi nó là UART
  packet loss hay nguyên nhân của batching. Hard/UART/parser/overflow giữ nguyên.
- `eligible+0`, `feedback_selected+0` là đúng vì không ACTIVE. STOP packet send+2
  (hai response ARM/STOP), control_error+0. ACTIVE publisher/KEEP không được kiểm.

## 4. Review đúng source/config đã build

Các source được review khớp SHA256 trong manifest Bridge816880 đã accepted;
build SDK config hash `ae8b76ed…0628b1` khớp. Giữ nguyên phương pháp acceptance
Bridge: write +approved independent full-region ROM MD5 +partial exact readback;
không gọi là full SHA256 device readback.

- [app_b_lite.c](../../firmware/esp32_bridge/main/app_b_lite.c): một main loop,
  UART trước, UDP không đợi RF ACK; một tick delay cuối vòng. Các callback RF
  chỉ copy event/ghi counters, không format/log dài. Actual loop bound nêu trên.
- [voice_udp_listener.c](../../firmware/esp32_bridge/main/voice_udp_listener.c):
  O_NONBLOCK, tối đa4 receive/vòng và một async reply. `sendto` errors được ghi,
  không có app batching timer100/200ms hoặc gửi UDP trong callback ESP-NOW.
- [espnow_link.c](../../firmware/esp32_components/espnow_link/espnow_link.c):
  sole Wi-Fi owner, APSTA cùng channel6, không kết nối external STA/scan/reconnect
  trong loop. ESP-NOW dùng STA MAC, PC dùng SoftAP MAC; không nhầm interface/peer.
  `rl_use_latest` không đợi callback trước khi service UART/UDP.
- [voice_b_lite.c](../../firmware/esp32_bridge/main/voice_b_lite.c): ARM500ms,
  source300ms, UART publisher50ms; chỉ ACTIVE/current-context STATUS được làm
  CONTINUING. Phép đo này không chạy các nhánh đó, không xác nhận chúng đã hết lỗi.
- Wi-Fi task/core0, main/core0, TCPIP priority18/no-affinity; không có căn cứ đổi
  task priorities/core từ gap này. Bluetooth không compiled. ESP-NOW/Wi-Fi dùng
  chung radio, `CONFIG_ESP_COEX_ENABLED=y` không tự chứng minh có BT contention.
- Preflight host SSID/channel6, signal−38dBm, MCS7/72,2Mbps RX; profile `disable`,
  runtime `Power save: off` đã ghi trước capture. Source Bridge gọi WIFI_PS_NONE.
  Chưa có802.11 capture để kiểm retry, power-management bit hoặc BlockAck.
- Compiled AMPDU TX/RX bật, BA windows6; AP chưa ép protocol nên SDK default
  11b/g/n. STA-disconnected-PM flag cũng bật mặc định; chỉ flag này không chứng
  minh radio ngủ trong APSTA khi code đã gọi WIFI_PS_NONE.

Đã đọc Kconfig và API header của ESP-IDF5.4.1 đang cài; chúng được hash trong
source_identity.json. **Không thấy concrete application defect mới đủ căn cứ
để patch**. Không biến việc chưa dùng QoS/tắt aggregation thành lỗi logic đã chứng minh.

## 5. Quyết định và bước kỹ thuật nhỏ nhất để review

Không sửa runtime, tăng148ms/150ms, bỏ guard, đổi token/session hoặc ngắt Hand RF.
Không chạy lại diagnostic. Điều tra dừng ở ranh giới phần mềm Bridge→host ingress;
không khẳng định riêng AP firmware, không khí hay NIC host là root cause.

Nếu chọn một mitigation cho độ trễ thay vì tiếp tục đo từng hop, ứng viên hẹp để
**review/duyệt riêng** là ép **chỉ SoftAP** sang802.11b/g qua API được SDK hỗ trợ
`esp_wifi_set_protocol(WIFI_IF_AP, WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G)` trước
start Wi-Fi, kiểm return code. Mục đích bỏ HT/A-MPDU trên link PC; giữ APSTA,
STA ESP-NOW/channel6, mọi control source/deadline/guard và Hand/STM32 nguyên vẹn.
Đây là giả thuyết mitigation dựa trên batching và HT đang dùng, **không phải root
cause/fix đã chứng minh**; vẫn có thể không tác động đến buffering ở NIC/driver host.
Không thay nhiều knobs, không build/flash hay tự chuẩn bị thêm campaign. Nếu được
duyệt về sau, dùng kiểm tra normal-app ngắn hiện có để đánh giá, không gọi đó là
đã chứng minh packet-level root cause hoặc reliability tổng quát.

Nếu không duyệt ứng viên này, giữ firmware hiện tại cùng fail-closed guards và
ghi link latency/reliability là limitation mở. Không tiếp tục yêu cầu phép đo
hardware giống nhau. HAND/VOICE functional closeouts cũ và mọi failure vẫn giữ nguyên.
