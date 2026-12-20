# Điều tra VOICE theo từng chặng — 20/12, timebox30 phút

## Kết luận hiện tại

VOICE reliability vẫn là **operational blocker**. Giữ functional PASS của phiên
`voice_feedback_once_20261220_03` nhưng rút đề xuất chuyển sang Hand improvements
trong lúc này. Không chạy thêm powered standalone hoặc gửi START khi VM rời.

| Session mới | Kết quả | Feedback accepted trước lỗi | Gap H→T |
|---|---|---:|---:|
| 9LIrnO | Startup FAIL_CLOSED, không READY/ARM/START | — | — |
| YJreKq | START ACCEPTED →UNCERTAIN | 24 | 149.533ms |
| HxFusM | START ACCEPTED →UNCERTAIN | 56 | 148.787ms |
| 0RWEx8 | START ACCEPTED →UNCERTAIN | 17 | 149.951ms |

Cả4 network receipt xác nhận profile/runtime powersave OFF. Ba movement có UUID
và token mới, đúng VOICE/ACTIVE; mọi rejection counter đều0. KEEP tiếp tục phát;
không thấy packet bị loại vì token/epoch/report/age/request. Điều chứng minh được
là **không có feedback protocol-valid được pump PC xử lý trước guard**, không phải
đã chứng minh STM32 ngừng sản xuất STATUS. Không có failed-run pcap để phân biệt
producer, UART, Bridge emission, host interface và host socket.

Operator xác nhận đã chọn HAND **sau UNCERTAIN** ở0RWEx8. ACK HAND / IDLE tới lúc
8976.206963, muộn33.483167s sau UNCERTAIN8942.723796. Vì thế HAND ACK này không phải
bằng chứng tự chuyển mode gây lỗi trước đó. Không đếm delta epoche0→e8 thành số
lần đổi mode hay fault. Bridge token prefix giữ nguyên, connection tănga417→a419;
không có bằng chứng Bridge reboot giữa ba lần accepted.

9LIrnO là capture AudioError: noise_floor0.008130037, required0.020325094 vượt
rejection0.020; warmup63, startup83/120. Đó là policy calibration rejection, không
phải feedback silence, ASR inference timeout hoặc startup budget hết. Không sửa VAD.

## Source audit, đúng source RF5 đã triển khai

Đã so byte source với checkpoint `15e72f781694528d7d95ac03d8ff646de6bb00b1`:
`icr_stm32.c`, `app_b_lite.c`, `voice_b_lite.c`, `voice_udp_listener.c` và
`espnow_link.c` đều khớp. Đọc sdkconfig **retained Bridge artifact**, không lấy
unbuilt obstacle candidate làm deployed identity. STM32_OBSTACLE=0 được giữ.

### STM32 production và UART

- Main gọi `icr_stm32_step()` liên tục. Service gap>20ms retire/inhibit; RX ring256,
  mỗi lần xử lý tối đa64 byte, giữ timestamp và guard residence20ms.
- STATUS due40ms **chỉ phát khi `!tx_busy`**. RESULT pending được phục vụ trước
  STATUS. Khi tx_busy, không có STATUS mới; chỉ callback đúng USART2 mới clear busy.
  HAL error lúc bắt đầu TX fault/inhibit, không giả completion.
- 49 byte tại115200/8N1 cần khoảng4.254ms trênwire. Nominal25 STATUS/s +20 RESULT/s
  chiếm khoảng19.14% dung lượng chiều TX, chưa có bằng chứng quá tải băng thông
  nominal. Nhưng ưu tiên RESULT, HAL/ISR stall hoặc main stall vẫn có thể tạo gap;
  không có measured worst-case STATUS publication bound trong những session mới.
- STATUS không bị cố ý tắt theo HAND/VOICE hoặc IDLE/ACTIVE. Không có newSTATUS
  queue; result_pending là một slot. `status_at` tăng tại lần thử phát; nó không
  thay thế counter HAL-accepted/TX-complete. SWD hiện có không chứa lịch sử đầy đủ
  các gap TX ngắn nên một snapshot sau lỗi không đủ loại trừ transient TX stall.

### Bridge reception, scheduling và suppression

- UART115200/8N1, RX driver512 byte, event queue32, tối đa32 event và64 byte/loop.
  Frame/parity/break đi qua STOP/discard/recovery. Queue/integrity hard failure vẫn
  sticky. Main service>20ms khi UART còn pending có thể hard-fault.
- Bridge main priority1 trêncore0; Wi-Fi cũngcore0; lwIP priority18, UDP mailbox6;
  FreeRTOS1000Hz. `vTaskDelay(1)` không bảo đảm toàn loop1ms. Không có measured
  task scheduling/WCET hoặc Wi-Fi delivery SLA. Không đổi affinity/priority/queue
  size nếu chưa đo; tăng chúng tùy ý không phải correction có căn cứ.
- ESP-NOW callback chỉ enqueue bằng zero-wait; latest-send policy không chờ ACK
  callback trước khi nhận input. Main gửi challenge40ms; phản hồi Hand20ms vẫn
  chia radio APSTA với UDP. WIFI_PS_NONE không loại trừ contention/backpressure.
- `status_report()` parse actualSTATUS rồi `vbl_status()`. UDP CENTRAL_STATUS chỉ
  được tạo khi phaseACTIVE, source_valid, đúngepoch/RUNNING/command và không fault.
  Một latest slot được ghi đè bằng STATUS mới; không có per-KEEP ACK queue.
- `safe_stop()` cho Hand STOP, RF/line conditions reset Voice session trước UART
  STOP. Nó có thể làm PC mất CENTRAL_STATUS mà không có terminal UDP notification.
  Không được suy ra mọi feedback silence đều là network loss. Hand STOP được ưu
  tiên kể cả VOICE là đúng safety; không sửa bằng cách bỏ cross-source STOP.
- `vudp_listener_poll()` nonblocking, tối đa4 datagram input và1 reply mỗi loop.
  `vbl_reply()` tiêu thụ latest feedback trước `sendto()`. Lỗi send chỉ tăng
  `listener.send_errors`, không lưu errno/history hoặc xuất ra PC. Đây là thiếu
  observability cụ thể; chưa có counter hardware để gán nó là root cause. Không
  tự retry/re-stamp STATUS hoặc sửa control khi chưa có dữ liệu.

### PC và contract

KEEP50ms độc lập ACK; CENTRAL_STATUS nominal40ms; silence guard148ms; feedback age
upper<300ms; Bridge source cache300ms; central proof160ms/RX200ms.148ms bao phủ chưa
đến4 chu kỳ STATUS. Nó là policy đã chọn, **không phải latency SLA đã được chứng
minh cho deployed wireless path**. Các failure cho thấy policy thường kích hoạt,
nhưng dữ liệu bị censor ngay tại guard, nên chưa biết độ dài gap nếu chờ lâu hơn.

Tăng guardG sẽ đổi bound mất feedback+STOP: khoảngG+300+160ms nominal, cộng clock
drift/service allowance. Published610/632ms cũ dựa trên guard148pc-ms≤150bridge-ms.
Không lấy max-age300ms làm quyền im lặng300ms. Nếu cần timing correction, phải đo
gap từng hop, chọn ngân sách rõ ràng rồi kiểm lại STOP-lost/feedback-lost bound;
chưa chọn hoặc đổi deadline trong review này.

## Offline reproduction đã làm, không compile hay hardware

Dùng đúng cached native fixture với real STM32 UART/Motion/Monitor core và Bridge
publisher, peripheral/network giả. Mỗi case fault chỉ có1 synthetic START trong
native process, **không có START gửi ra thiết bị**, không socket thật:

| Injection synthetic | PC outcome | Central tại detection | Sau settling |
|---|---|---|---|
| Normal | ACTIVE | authorized | ACTIVE cho tới explicit fixture STOP |
| Mất UDP downlink | feedback silence | còn authorized | off bởi STOP/guards |
| Giữ STM32 TX completion | feedback silence | còn authorized | off |
| UART unavailable | feedback silence | còn authorized | off |
| Bridge reset session qua MODE cùngVOICE | STALE_SESSION | off | off |

Ba nguyên nhân đầu tạo cùng reason và counter pattern. Case MODE của fixture có
STALE_SESSION, không phải chứng minh hardware MODE gây4 lỗi. Fixture không chứa
toàn bộ ESP-IDF RF5 scheduling/radio; không biến mô phỏng thành root-cause claim.

Đã chạy thêm2 cached tests cho feedback-loss+STOP-loss bound610ms và allowance
20ms service: PASS.200 STOP-only requests/10 synthetic seconds tạo0 START,0 output,
0 fault; mô tả load không-actuating cho phép đo đề xuất, không phải hardware PASS.
Tổng5 characterization cases +1 STOP-load case +2 bound checks. Không rerun broad suite.
Receipts và hashes tại `evidence/M10_SYSTEM/voice_per_hop_review_20261220_04/`.

## Correction và phép đo cần duyệt

Chưa có correction điều khiển đủ bằng chứng. Hành động kỹ thuật nhỏ nhất là thêm
**diagnostic-only counters từng hop**, không sửa timeout hay motion logic, rồi một
lần30s VM-OFF, không microphone/ARM/START. Operator không có analyzer/USB-UART dự
phòng và không muốn tháo dây; không đề nghị tháo phần cứng.

[Thiết kế cụ thể](M10_VOICE_PER_HOP_DIAGNOSTIC_DESIGN_VI.md) dùng USB/SWD hiện có,
giữ nguyên UART/RF/control UDP; không có launcher campaign mới trong review này.
Để phân biệt transient STM TX với UART mà không tap dây, cần counters hoàn tất TX
trênSTM và RX/forward/send-result trênBridge. Chỉ thêm Bridge log sẽ không đủ kết
luận về STM production. Thiết kế diagnostic candidate cần review; **build/deployment cần approval riêng**
theo yêu cầu user. Chưa sửa firmware, chưa build hoặc flash.

Nếu tìm thấy send-backpressure, sửa latest-observation handling mà không replay
START/ACK hoặc restamp freshness; nếu TX/ISR stall, sửa đúng TX owner/callback;
nếu safe_stop/mode retire, xử lý đúng nguyên nhân và báo retirement rõ ràng, giữ
STOP priority. Chưa chọn một trong các correction này chỉ dựa vào giả thuyết.
Không có thêm powered standalone test hoặc Hand improvements ở bước này.
