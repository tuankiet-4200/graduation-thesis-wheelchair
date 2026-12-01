# V5.2 — PC UDP contract on the inhibited ESP32 bring-up profile

Ngày 01/12/2026. English only. Đây là application protocol PC ↔ Bridge,
không phải UART Grant/Epoch. STM32 vẫn là motion authority trong kiến trúc
được xác nhận; V5.2 chưa tích hợp authority đó.

Source of truth: Voice commit `16db48ab75d24496ba17f5bcdaa3c67262192a66`,
`tools/voice/voice_control/pc_protocol.py` và tests V5.1. Không sửa PC codec.
Xem [profile và verification](../../firmware/esp32_bridge/README_V5_2.md).

## Wire format và endpoint

- IPv4 UDP port mặc định 8765, cấu hình `CONFIG_BRIDGE_UDP_PORT` (1..65535).
- Chỉ profile `CONFIG_BRIDGE_UDP_BRINGUP=y` mở listener trên STA sau khi có IP.
  ESP32 bind INADDR_ANY, không có SoftAP; địa chỉ PC dùng là IP được log sau DHCP.
- Một JSON object ASCII trên mỗi datagram, 1..512 byte, không có newline bắt buộc,
  binary header, CRC riêng hay UART framing. Integrity trên UDP không thay cho
  authentication. Chỉ dùng bring-up trên AP đã cấu hình; chưa có crypto/ACL ứng dụng.
- Host harness dùng cùng listener C nhưng luôn bind loopback, port ephemeral.
- Bounded batch 4 datagrams/lần poll, socket nonblocking, response không retry.
  Oversize đọc 513 byte rồi drop cả datagram, không parse prefix.

Mọi request có đúng các trường chung:

| Field | Type/value |
|---|---|
| v | JSON integer 1 |
| type | OPEN / START / KEEP / STOP / CLOSE |
| source | VOICE; HAND nhận REJECT/WRONG_SOURCE trên UDP |
| session | 32 ký tự hex lowercase, không toàn zero |
| request | JSON integer 1..4294967295 |

Trường bổ sung bắt buộc:

| Type | Fields |
|---|---|
| OPEN | Không thêm field, request phải bằng 1 |
| START | token: nonzero 32 lowercase hex; command: object bên dưới |
| KEEP | token cùng định dạng; active: integer 1..4294967295 |
| STOP / CLOSE | Không thêm field |

Command object đúng một trong bốn dạng:

```json
{"intent":"FORWARD","continuous":true}
{"intent":"BACKWARD","continuous":true}
{"intent":"TURN_LEFT","angle_deg":90}
{"intent":"TURN_RIGHT","angle_deg":90}
```

STOP dùng message STOP riêng. Không distance, variable angle, fuzzy matching,
field thừa/thiếu, bool thay integer, numeric continuous, duplicate key hay
trailing garbage. Integer không chấp nhận decimal/exponent notation. cJSON của
ESP-IDF được bổ sung bounded lexical preflight để không nhận JSON số/control
characters mà Python từ chối. Depth >4, raw NUL, escaped NUL hoặc JSON không có
identity đáng tin cậy bị drop. Đây đều không phải các request hợp lệ của schema.
Escaped ASCII trong key/string được decode bình thường. Payload/schema/version
sai nhưng còn identity đã validate nhận REJECT/BAD_PACKET khi có thể.

## Response: chỉ network receipt và local inhibited processing

OPEN ví dụ:

```json
{"v":1,"type":"OPEN","source":"VOICE","session":"11111111111111111111111111111111","request":1}
```

Response tương thích chính xác bộ key/enum mà PC v1 hỗ trợ:

```json
{"v":1,"kind":"MOCK_ONLY","bridge":"RECEIVED","session":"11111111111111111111111111111111","request":1,"source":"VOICE","status":"ACK","authority":"NOT_AUTHORIZED","reason":"INHIBITED","mode":"OFF","state":"IDLE","active":0,"token":""}
```

- Không có message WELCOME trong v1; OPEN response là welcome/receipt ứng dụng.
- `kind=MOCK_ONLY` là tag bắt buộc của PC V5.1: với V5.2 network peer là ESP32
  thật, nhưng authorization/execution vẫn không được triển khai. Không đổi tag
  để lách PC validation; không dùng nó làm bằng chứng thiết bị là simulator.
- `bridge=RECEIVED` chỉ nói Bridge nhận/validate request, không nói STM32 nhận.
- `mode=OFF`, `state=IDLE`, `active=0`, `token=""` luôn cố định trong profile này.
  OFF là placeholder inhibited, không phải giá trị switch thật hay STM32 telemetry.
- Không có AUTHORIZED/ACCEPTED/CONTINUING, RUNNING hoặc completion từ V5.2.

| Request hợp lệ | status / authority / reason |
|---|---|
| OPEN mới | ACK / NOT_AUTHORIZED / INHIBITED |
| START hoặc KEEP trong binding hợp lệ | REJECT / REJECTED / INHIBITED |
| STOP | ACK / STOPPED / LOCAL_ONLY |
| CLOSE trong binding hợp lệ | ACK / CLOSED / OK |
| Source HAND qua UDP | REJECT / REJECTED / WRONG_SOURCE |

STOP ưu tiên đường restrictive: không cần OPEN/token/peer binding/request mới,
chỉ cần packet Voice hợp lệ; clear local session. STOPPED/LOCAL_ONLY **không**
xác nhận STM32 đã dừng. Không có UART driver/control core trong entry point này.
START/KEEP không forward đến STM32 dù payload có hợp lệ.

PC CLI yêu cầu confirmation trước khi gọi transport. Khi OPEN nhận NOT_AUTHORIZED,
client hiện hữu báo ERROR/REJECTED và không gửi START. Vì vậy kiểm tra schema
START/KEEP dùng protocol fixture riêng với dummy token, không phải authorization.
Wire protocol không chứng minh được người dùng đã confirm.

## Session, duplicate, timeout, reconnect

- Một Voice binding cục bộ: session + sender IPv4/port, tối đa 5 giây kể từ OPEN.
  Không có token hoặc active motion lease trong V5.2. KEEP không gia hạn gì.
- OPEN session mới thay binding cũ, không replay. OPEN cùng session → DUPLICATE;
  đổi peer với cùng session → PEER_MISMATCH. OPEN request !=1 bị reject.
- Request watermark tăng đơn điệu, không wrap. 32 logical requests cuối được lưu:
  cùng ID/cùng type-command-token-active → DUPLICATE; khác → ID_REUSE; ID cũ ngoài
  cache → STALE_REQUEST. Reordering không được thực thi hay replay.
- Session cũ/đóng/expired → STALE_SESSION. Lưu 32 retired sessions trong RAM;
  lịch sử không tồn tại qua power-cycle. Profile luôn inhibited kể cả sau reboot.
- STOP/CLOSE, mất IP/disconnect, IP generation mới và listener restart đều clear
  binding. Không tự mở lại session hoặc chuyển mode khi Wi-Fi reconnect.
- Socket lỗi đóng/reset, retry sau 1 giây; association retry backoff 2 giây.
  Lỗi gửi response không retry request. PC timeout vẫn UNCERTAIN, không motion PASS.

## Wi-Fi / ESP-NOW separation

STA theo AP 2.4 GHz; sau GOT_IP đọc `esp_wifi_get_channel`, không gọi set_channel.
Hand R3 đã cấu hình channel6 trong SDKCONFIG đang có. AP cần dùng channel đó để
test mà không sửa Hand. Nếu AP khác channel, cấu hình Hand cần task/approval riêng.

V5.2 có RX-only adapter độc lập, peer channel0 theo current STA channel; kiểm Hand
MAC, local destination MAC và receive channel. Callback chỉ copy bounded latest
mailbox; owner gọi observer CRC/schema/session/sequence/age hiện hữu. Mất link hoặc
đổi channel xóa observation availability và dữ liệu queued từ generation cũ.
Control frame bị drop, không app TX, không đổi Hand. Adapter `espnow_link` fixed
channel và profile R3 isolation không bị thay đổi.

Chưa có hardware evidence về RF coexistence, Wi-Fi timing, STOP thật hoặc motor.
Task tiếp theo: flash có approval, xác nhận AP/IP/channel và UDP cùng observation
thật; sau đó review authority/UART contract riêng trước khi triển khai STM32 Voice.
