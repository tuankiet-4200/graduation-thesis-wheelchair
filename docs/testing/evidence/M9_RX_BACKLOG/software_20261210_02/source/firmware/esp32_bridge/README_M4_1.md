# M4.1 — ESP32 Bridge UART HELLO/PROBE

**IMPLEMENTED / HOST TESTED. ESP-IDF TARGET BUILD, FLASH, PHYSICAL UART:
NOT VERIFIED.** Xem [actual commands/results](RESULTS_M4_1.md).

Người dùng chọn `ESP32-CP2102-TypeC-D`, module ghi `ESP-32D`, USB Type-C làm
Bridge; board `ESP-32` trên expansion shield tím dành cho Hand, không triển khai
trong task này. Target chọn **esp32**, không phải S2/S3/C3. Chưa đọc chip bằng
serial, chưa có schematic của carrier hoặc ảnh board trong attachment hiện tại.

## Pin map PROPOSED và prerequisites

| Nối dự kiến | Trạng thái |
| --- | --- |
| STM32 PA2 USART2 TX → Bridge GPIO16 / UART2 RX | PROPOSED, chưa kiểm header hoặc đo |
| STM32 PA3 USART2 RX ← Bridge GPIO17 / UART2 TX | PROPOSED, chưa kiểm header hoặc đo |
| GND ↔ GND | Bắt buộc chung reference; xác minh đúng GND trước nối |
| UART 115200,8N1, no RTS/CTS | Cấu hình source; ESP32 chưa build/test |
| USB CP2102 / console | Giữ UART0 riêng; không nối UART0 vào STM32 |

Espressif WROOM-32D/32U datasheet §2.2 cho IO16/U2RXD, IO17/U2TXD; đây là
**module reference**, không chứng minh carrier thương mại trùng schematic.
Module pad27/28 không phải vị trí chân thứ27/28 trên dev-board header.
GPIO16/17 có thể dành cho PSRAM trên biến thể khác; kiểm đầy đủ chữ module,
header `16/RX2`, `17/TX2`, đường mạch và không dùng PSRAM/peripheral khác trước
khi bật UART. Không dùng chữ CP2102 để suy pinout: đó là USB–UART converter.
[Datasheet Espressif](https://www.espressif.com/sites/default/files/documentation/esp32-wroom-32d_esp32-wroom-32u_datasheet_en.pdf),
[GPIO restrictions](https://docs.espressif.com/projects/esp-idf/en/v5.4.1/esp32/api-reference/peripherals/gpio.html).

**Tháo jumper PA2–PA3** trước nối hai board. Chỉ logic3.3V, không RS232/5V.
Chưa nối motor/driver/encoder/Hand. Giữ nguồn USB/ST-LINK đã xác minh cho từng
board; không nối 5V/VIN/3V3 rail giữa board khi chưa có power plan được kiểm.
Không coi không-peer RX floating là một test UART yên lặng đáng tin; ghi FE/noise.

## Modules và actual protocol contracts

- `components/protocol`: CMake build trực tiếp `firmware/common/protocol/*.c`
  M1. `proto_uart_encode` xuất `00|COBS(raw)|00`, CRC16/IBM-3740, little-endian.
  Không packed struct hoặc codec thứ2. Raw18..34, encoded≤35, UART≤37 byte.
- `bridge_core`: single owner, RX256 byte kèm local timestamps, parse tối đa128
  byte/poll. M1 kiểm CRC/version/length/schema/source và ingress
  `PROTO_BRIDGE_FROM_STM32_UART` (chỉ GRANT). Wrong boot ID không establish peer.
- `main/bridge_uart_idf`: ESP-IDF event/RX ring adapter, không custom ISR hoặc
  ISR parsing. RX driver512, event queue32, không TX driver ring. Main task sở
  hữu core và UART TX; logger queue1/task thấp priority, không ghi protocol port.
- `bridge_boot_id`: một ID64 bit khác0 cho mỗi boot, giữ nguyên qua HELLO lặp.
  Không fixed ID/fallback MAC/time. Collision xuyên reset vẫn có xác suất hữu hạn.
- `app_main`: fail hold khi config/init/RNG sai. Fatal stream/TX fault làm offline,
  quiesce driver và full `esp_restart` sau1 s; boot mới lấy ID mới. Không resume
  session cũ. Counter reset cùng boot; log boot ID phân biệt các lượt recovery.

HELLO: version1, type04, source02, epoch0, seq0, payload8 LE boot ID. Gửi lần đầu
sau init, rồi100 ms theo clock `esp_timer_get_time`, không catch-up burst.
Một active frame và một pending HELLO; yêu cầu lặp coalesce, không tạo queue dài.
TX timeout10 ms là giới hạn adapter bảo thủ, cần đo trên target; không đổi timeout
STM32. Không có REPORT, STOP_REQUEST, RF forwarding hoặc Hand input API.

GRANT chỉ record khi M1 valid và ID khớp. Ghi phase/epoch/seq; PROBE có counter
riêng. ARM_GATE/RUN chỉ diagnostic unexpected_phase, không tạo hành động.
Duplicate/out-of-order cùng epoch không refresh timer diagnostics; seq modulo32.
Đổi epoch ghi epoch_changes, **không khẳng định STM32 reset** vì revoke cũng đổi
epoch. Không coi GRANT nhận được là motion permission hoặc tự suy TTL STM32.

STM32 production giữ nguyên. HELLO raw đi qua parser→GL→RC→M2. M2 quan sát
binding trong bước classification (đổi ID là restrictive event), rồi GL chỉ
offer khi batch đóng thành công qua prepare/atomic gate. Không gán hello_seen
trực tiếp. `sf_offer_grant` cho PROBE trong FAULT_LATCHED khi epoch/transport
engine khỏe, Bridge đã biết, không RNG/TIMEBASE/RX_STREAM fault; mask
TRANSPORT4|GUARD32 và hard output inhibit vẫn giữ. Enqueue ≠ START ≠ TC;
UT START/TC đúng ticket/generation mới cập nhật Grant Engine. Không cần clear
transport/guard để làm demo. Nếu không PROBE, xem exact reject/fault counters.

## SDK và RNG boundary

Máy hiện không tìm thấy ESP-IDF; `idf.py --version` không chạy được. Adapter là
**reference ESP32 / ESP-IDF v5.4.1**, đối chiếu official headers/source, chưa
target-compiled. Guard compile từ chối SDK/target khác và RTOS tick khác1000 Hz;
nếu SDK thực khác, đọc API thực và audit rồi mới chỉnh guard, không tự downgrade.

App bật `bootloader_random_enable`, gọi `esp_fill_random` tối đa4 lần nếu zero,
rồi luôn disable trước logger hoặc RF/ADC/I2S. Non-RF SAR ADC entropy là đường
được Espressif cho phép; khác với giả định chỉ gọi esp_random sau app boot là
đủ entropy. M4.1 không init Wi-Fi/BT/ADC/I2S. SDK không cung cấp health-result
cho entropy API này; prerequisites dựa source, chưa đo entropy/board.
[Official RNG v5.4.1](https://docs.espressif.com/projects/esp-idf/en/v5.4.1/esp32/api-reference/system/random.html).

TX dùng `uart_tx_chars` partial/FIFO acceptance và poll `uart_wait_tx_done(...,0)`.
v5.4.1 source check TX idle/TX_DONE, có check delay2 µs. `hello_accepted` chỉ khi
đủ frame vào FIFO; `hello_completed` chỉ khi API trả ESP_OK. Không gọi positive
write là TC, và local TX done không chứng minh STM32 đã nhận HELLO. Driver có
mutex nội bộ; bounded use dựa một writer/port, console tuyệt đối tách.
[UART header](https://github.com/espressif/esp-idf/blob/v5.4.1/components/esp_driver_uart/include/driver/uart.h),
[UART implementation](https://github.com/espressif/esp-idf/blob/v5.4.1/components/esp_driver_uart/src/uart.c).

Driver event queue không có per-byte ISR timestamp. Adapter dùng task observation
time, kiểm error trước/sau read, quarantine nếu task gap≥10 ms cùng RX pending.
M1 gap10 ms vẫn hoạt động theo timestamps được cung cấp, nhưng không phải proof
chính xác của wire gap nếu dữ liệu đã buffered. Queue-full snapshot fail closed
là conservative detection, chưa chứng minh phát hiện mọi event queue loss giữa
hai snapshot. Cần đo/tăng timestamp fidelity trước mở forwarding/authority.
API UART dùng SDK allocation ở init; core và application buffers/tasks/log queue
static, không allocation trong hot path. Chưa có target stack watermark/WCET.

## Diagnostics

`g_bridge_status` và log `bridge_m41` là observation, không command interface.
Counter cùng tên field: `boot_id`, `hello_attempted/accepted/completed/coalesced`,
`tx_bytes_accepted/tx_busy/tx_errors/tx_timeouts`, `rx_bytes/rx_frames/rx_rejected`,
`grants/probes/wrong_boot_id`, `grant_epoch/grant_seq/grant_phase`,
`crc_errors/cobs_errors/length_errors/schema_errors/ingress_errors/gap_errors/oversize_errors`,
`rx_overflows/stream_faults`, `uart_overflows/uart_errors/event_backlogs`,
`timestamp_ambiguities/rx_service_max_ms/recovery_requested`,
`epoch_changes/duplicates/reordered/unexpected_phase`,
`peer_seen/peer_silent/no_peer_events/silence_events/peer_resumes`, `online/fault/last_reject`.

No peer sau300 ms: diagnostic no_peer_events1, peer_silent1, online1; HELLO tiếp
tục, không transport fault. Sau peer hợp lệ rồi im300 ms: silence_events tăng,
không suy nguyên nhân electrical/reset. Ngưỡng300 chỉ dành logs, không wire/Safety
deadline. CRC/COBS/schema/gap/oversize cô lập chỉ reject/resync, không reset.
Mất stream (ring/driver overflow, error/BREAK, event saturation) hoặc uncertain
TX thì quarantine và reset, không giữ session. `uart_*` chỉ từ adapter driver;
host injection không phải bằng chứng UART peripheral lỗi thật.

## Build và staged hardware handoff

Sau khi có SDK thực đúng phiên bản và kiểm header/power plan, từ repo root:

```sh
. "$IDF_PATH/export.sh"
idf.py --version
cd firmware/esp32_bridge
idf.py set-target esp32
idf.py -D 'SDKCONFIG_DEFAULTS=sdkconfig.defaults;sdkconfig.uart2-proposed' reconfigure
idf.py menuconfig
idf.py build
```

Trong menu Wheelchair Bridge: review UART2/RX16/TX17; chỉ bật
`BRIDGE_BOARD_CONFIRMED` sau khi đã kiểm header/conflicts, không cần gọi mapping
là hardware PASS trước bring-up. Base default vẫn port/pins -1 và confirmation n;
profile chỉ đề xuất pins, không bật confirmation. Không đặt flash size/pin theo
module reference; xác minh flash thực trước flash. Review source ZIP trước flash.
Lệnh **chỉ người dùng tự thực hiện** sau review và xác định đúng serial by-id:

```sh
idf.py -p /dev/serial/by-id/BRIDGE_CONFIRMED_PORT flash
idf.py -p /dev/serial/by-id/BRIDGE_CONFIRMED_PORT monitor
```

Tên port trên là placeholder phải thay; không dùng ngẫu nhiên ttyUSB0.
Không download/flash STM32 khác baseline M3.3C runtime0.

| Stage | Stimulus | Expected và acceptance (chưa chạy board) |
| --- | --- | --- |
| A standalone | Bridge boot, không nối STM32, UART init/pins đã kiểm | Boot ID nonzero ổn định; HELLO request/accepted/completed tăng≈10/s, RX/probes0, no_peer_events1, online1; không TX error/reset loop. API completion chưa chứng minh có frame trên header; cần capture nếu muốn xác minh wire. |
| B HELLO→PROBE | Tháo jumper, nối cross TX/RX+GND theo map PROPOSED đã kiểm, chạy STM32 runtime0 | STM32 rx_hello/commit.accepted/offers/START/TC tăng, bridge_id khớp; Bridge probes tăng≈cadence20 ms, boot ID/epoch/seq đúng, errors0 ở lượt baseline; STM32 mask36/inhibit1/armed0/output0. Không đòi số TC bằng START tại mọi snapshot. |
| C Bridge reset | Reset Bridge trong khi STM32 chạy | ID mới nonzero, HELLO cập nhật binding; epoch revoke theo M2, old-ID GRANT có thể bị wrong_boot_id reject; PROBE mới đúng ID; output0, không Hand bind/auto-arm. Ghi actual trước/sau. |
| D STM32 reset | Giữ Bridge, reset STM32 | Seed/epoch mới có xác suất trùng hữu hạn; Bridge ID giữ, HELLO lặp tái establish, PROBE trở lại; epoch_changes nếu epoch khác, không gọi counter là reset proof. Output luôn0. |
| E Disconnect/reconnect | Giữ nguồn/GND; ngắt riêng từng signal có kiểm soát rồi nối lại | Nếu mất GRANT: peer_silent/silence_events; open RX có thể phát FE/noise. Có lỗi stream thì offline/recovery_requested/reset/ID mới; chỉ silence không bắt buộc reset. HELLO/PROBE phục hồi theo đường thật, không REPORT/ARM. Ghi wiring, counters/time faults và lỗi actual; không mặc định reconnect luôn sạch. |

Expressions chính xác trên STM32 (halt sau publish hoàn tất, không live refresh):

```text
g_stm32_runtime_status.mode
g_stm32_runtime_status.build_tag
g_stm32_grant_status.rx_hello
g_stm32_grant_status.hello_seen
g_stm32_grant_status.bridge_id
g_stm32_grant_status.offers
g_stm32_grant_status.starts
g_stm32_grant_status.completions
g_stm32_grant_status.last_offer
g_stm32_grant_status.last_rx
g_stm32_grant_status.last_tx
g_stm32_grant_status.commit
g_usart2_status.counters.rx_bytes
g_usart2_status.counters.tx_start
g_usart2_status.counters.tx_tc
g_usart2_status.counters.hal_errors
g_usart2_status.counters.last_hal_error
g_usart2_status.counters.recoveries
g_usart2_status.ready
g_usart2_status.offline
g_stm32_app_status.state
g_stm32_app_status.active_faults
g_stm32_app_status.armed
g_stm32_app_status.motor_output_inhibited
g_stm32_app_status.decision_motion_permit
g_stm32_app_status.motor_enabled
g_stm32_app_status.left_setpoint
g_stm32_app_status.right_setpoint
g_stm32_runtime_status.runtime.active_epoch
g_stm32_runtime_status.runtime.max_safety_ms
g_stm32_runtime_status.runtime.missed_deadlines
g_stm32_runtime_status.runtime.time_faults
g_stm32_runtime_status.runtime.first_deadline
g_stm32_runtime_status.first_deadline_work
```

Commit struct đọc attempts/accepted/rejected/reason/transport_races/deadline_rejects;
UART counters là nested fields `.counters`, không dùng tên tx_starts/tx_completes
của loopback fixture để đọc runtime. `accepted` là closed transaction, không motion.
Giữ5 ms và first-fault7 ms investigation; không clear fault để ép PROBE. Nếu
TIMEBASE/RNG/RX_STREAM active thì chẩn đoán blocker trước; không gỡ GUARD/TRANSPORT.

Dừng ở M4.1 source/host + bring-up handoff; ESP-NOW/M4.2/Hand, positive REPORT
atomic commit, local ACK/readiness, powered motor và physical safety chưa triển khai.
