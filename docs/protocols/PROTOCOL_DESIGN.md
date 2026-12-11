# Current protocol selection — 11/12/2026

ICR B1 uses independent [version 2 schema](ICR_B1.md), authorized by the operator
for this implementation. Version1 Grant/Epoch and observation schemas below are
preserved historical contracts, not the active ICR authorization requirements.

---
## Preserved version1 specification

# PROTOCOL_DESIGN

**DRAFT — Pending Approval**  
**TASK 01 · Revision 2 · 12/11/2026 · Application protocol v1 đề xuất**

Phần 8 bổ sung codec observation đã được duyệt trong D4.2A-R2; không thay đổi
wire format, golden vectors hoặc semantics điều khiển của Revision 2.

## 1. Phương án và lựa chọn

| Phương án | Chi phí triển khai | Khôi phục và kiểm thử |
| --- | --- | --- |
| ASCII theo dòng + checksum | Debug nhanh bằng terminal. Cần định nghĩa cú pháp và giới hạn từng dòng. | Dễ đọc khi thử tay. Phải xử lý dòng quá dài, ký tự phân cách, sai trường và chuyển kiểu. |
| Binary + sync word + length + CRC | Parser cần quét lại sync sau khi lệch length, kể cả khi sync có trong payload. | Là hướng của bản khảo sát. Cần nhiều ca lỗi length/false sync để kiểm chứng. |
| Binary + COBS + delimiter 0x00 + CRC-16 | Thêm một codec nhỏ, buffer có trần rõ. | Có mốc đồng bộ xác định, dễ tiêm lỗi và dùng cùng raw message trên cả hai link. Đề xuất chọn. |

Sequence và session nhận diện thứ tự nhưng gói đến trễ có thể mang sequence chưa từng thấy. Phương án phát định kỳ một chiều kết hợp queue ngắn dễ triển khai, song thời hạn tính từ lúc nhận có thể kéo dài hiệu lực của dữ liệu cũ. Theo phương án B đã xác nhận, STM32 cấp grant tuần hoàn, dùng clock STM32 để giới hạn tuổi và thu hồi cả epoch khi dừng. Chi phí là hai đường truyền hai chiều và tối đa bốn grant ISSUED còn hạn, cộng một slot CREATED trên STM32. COBS tạo delimiter dành riêng với overhead bị chặn. [Cheshire và Baker](https://stuartcheshire.org/papers/COBSforToN.pdf)

## 2. Bản tin raw

Một ESP-NOW datagram chứa đúng một raw message. UART dùng `00 | COBS(raw) | 00`. Application version độc lập với version ESP-NOW. Giới hạn payload 16 byte, raw tối đa 34 byte, UART tối đa 37 byte kể cả hai delimiter. Giới hạn ESP-NOW v1.0 là 250 byte theo tài liệu Espressif. [Espressif ESP-NOW](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/network/esp_now.html)

| Offset | Byte | Trường | Quy tắc |
| --- | ---: | --- | --- |
| 0 | 1 | `version` | `0x01`. |
| 1 | 1 | `type` | Theo bảng loại bản tin. |
| 2 | 1 | `source` | `0x01` Gesture, `0x02` Bridge, `0x03` STM32. |
| 3 | 1 | `payload_len` | 0–16, phải đúng kích thước của type. |
| 4 | 8 | `epoch` | `uint64` little-endian. Epoch dùng grant khác 0. |
| 12 | 4 | `seq` | `uint32` little-endian. Có thể bằng 0 trên grant/report. |
| 16 | L | `payload` | Theo schema. Mọi số nhiều byte là little-endian. |
| 16 + L | 2 | `crc16` | Little-endian. Tính trên byte 0 đến hết payload. |

Tổng độ dài raw phải bằng `18 + payload_len`. Mã hóa/giải mã theo offset. CRC-16/IBM-3740 (CCITT-FALSE) dùng width 16, poly `0x1021`, init `0xFFFF`, refin/refout false, xorout `0x0000`, check ASCII `123456789` = `0x29B1`. CRC phục vụ phát hiện lỗi dữ liệu. Ghép peer ESP-NOW unicast, kiểm địa chỉ MAC của peer trên cả hai ESP32. Đề xuất bắt buộc xác minh unicast CCMP với PMK/LMK cấu hình riêng trước thử có phần công suất. MAC allowlist và CRC một mình không xác thực người gửi. Kết nối UART vật lý là link tin cậy trong phạm vi mô hình. [CRC RevEng](https://reveng.sourceforge.io/crc-catalogue/16.htm#crc.cat.crc-16-ibm-3740) · [Espressif ESP-NOW Security](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/network/esp_now.html#security)

| Type | Source | Đường truyền | Payload và quy tắc |
| --- | --- | --- | --- |
| `0x01 GRANT` | STM32 | STM32 → Bridge → Gesture | 9 byte. Offset payload 0 là phase `0x00 PROBE`, `0x01 ARM_GATE` hoặc `0x02 RUN`. Offset 1 là `bridge_boot_id` 8 byte, khác 0. Epoch/seq do STM32 cấp. |
| `0x02 REPORT` | Gesture | Gesture → Bridge → STM32 | 10 byte. Offset 0 là `tx_boot_id` 8 byte khác 0, offset 8 là `command_id`, offset 9 là flags. Echo đúng epoch/seq của GRANT. |
| `0x03 STOP_REQUEST` | Gesture | Gesture → Bridge → STM32 | Payload rỗng, epoch = seq = 0. Áp dụng fail-safe sau kiểm tra schema và ingress, độc lập với binding và quyền chạy. |
| `0x04 BRIDGE_HELLO` | Bridge | Bridge → STM32 | 8 byte `bridge_boot_id` khác 0, epoch = seq = 0. Gửi khoảng mỗi 100 ms, lần đầu ngay khi UART sẵn sàng. |

| Command ID | Ý nghĩa |
| --- | --- |
| `0x00` | STOP / neutral trong REPORT, diễn giải theo state. |
| `0x01` | FORWARD |
| `0x02` | REVERSE |
| `0x03` | LEFT |
| `0x04` | RIGHT |

**REPORT flags.** Bit 0 `ENABLE_HELD`, bit 1 `ARM_EDGE`, các bit còn lại phải bằng 0. Bộ giá trị hợp lệ là STOP + flags 0 (neutral, enable đã nhả), STOP + `ARM_EDGE` (operator edge khi neutral/enable nhả), hoặc một hướng + `ENABLE_HELD`. Trạng thái đầu vào không tạo được một tổ hợp hợp lệ sẽ không phát REPORT. Khi enable được nhả, mẫu trở về neutral, hoặc đầu vào mất hợp lệ sau khi TX đã tạo REPORT chuyển động, TX ưu tiên phát STOP_REQUEST. Nút STOP riêng luôn phát STOP_REQUEST khi nhấn. STOP_REQUEST có thể đi khi chưa có grant hoặc bridge chưa bind. Mẫu neutral định kỳ trong lúc đứng chờ dùng REPORT. Khi tạo STOP_REQUEST, TX khóa phát REPORT hướng ngay và bỏ mẫu hướng đang chờ. Nếu STOP_REQUEST thất lạc, TX tiếp tục khóa hướng, gửi neutral REPORT khi đầu vào thực sự neutral hoặc im lặng để STM32 timeout. TX chỉ mở khóa sau một epoch điều khiển mới, ARM_EDGE mới do TX gửi trong epoch đó và RUN grant đến sau ARM_EDGE. Lúc boot, TX cũng bắt đầu với hướng bị khóa.

## 3. UART, ingress và STOP_REQUEST

- Mốc cấu hình đề xuất 115200 baud, 8N1, full duplex. Parser bắt đầu `DISCARD_UNTIL_ZERO`, bỏ ứng viên rỗng, chặn encoded >35 byte và decoded >34 byte. Khi encoded vượt trần hoặc gap giữa byte từ 10 ms trở lên trong ứng viên, hủy ứng viên và bỏ đến delimiter tiếp theo. Đo gap tại RX bằng timestamp hoặc marker, gồm trường hợp byte chưa về và vòng chính phải hết hạn ứng viên theo đồng hồ. Delimiter kết thúc ứng viên hỏng cũng mở ranh giới mới. Prefix/suffix tạo hai mốc giữa hai frame, giúp phục hồi nếu mất một mốc. Nếu mất cả hai, ứng viên ghép sai bị loại và parser tìm mốc nguyên tiếp theo. Overrun/ring overflow hoặc driver báo mất byte tạo lỗi stream và yêu cầu reset/restart RX. [Espressif UART](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/peripherals/uart.html)
- Bridge chỉ nhận unicast từ đúng peer trên RF, kiểm chiều/type/source/length/CRC/schema và chỉ chuyển GRANT khớp `bridge_boot_id`. Khi đã thấy GRANT khớp ID boot, chuyển REPORT raw nguyên vẹn. HELLO cùng ID chỉ là sự kiện chẩn đoán, không gia hạn. HELLO ID mới làm vô hiệu phiên cũ tại STM32 trước khi dùng binding mới. HELLO cũ đến muộn có thể làm dừng hoặc gián đoạn, không cấp quyền chạy. STM32 kiểm type/source/ingress của UART bridge. Kiểm RF peer thuộc trách nhiệm Bridge.
- STOP_REQUEST là frame v1 từ Gesture trên ingress đã ghép, payload rỗng, epoch/seq bằng 0. Sau kiểm đầy đủ schema, CRC và ingress, STOP được áp dụng độc lập với boot ID, binding, grant và watermark. Một STOP cũ hợp lệ có thể dừng cả sau re-arm. Trong WAIT_NEUTRAL, STOP lặp giữ safe và chỉ tạo một lần thu hồi trong cùng đợt chờ. STOP trong FAULT không xóa latch. Chi tiết thứ tự ở [Safety](SAFETY_STATE_MACHINE.md).
- Ưu tiên STOP đã xác thực bằng slot riêng. Có thể dùng type/MAC để định tuyến ứng viên vào slot kiểm ưu tiên, chỉ codec và ingress validation mới được đặt cờ STOP. Khi Hand tạo STOP, khóa hướng, xóa mẫu hướng đang chờ và bỏ mọi callback muộn qua generation. Bridge khi nhận STOP xóa REPORT thường đang chờ lên UART. UART không cắt giữa frame đang phát. STM32 thu hồi grant, loại staged motion/ARM/ACK và dừng. STOP đã xác thực đang chờ không bị thay bởi REPORT hoặc age-drop dành cho snapshot. Nếu STOP thất lạc, Hand chỉ gửi neutral thật hoặc im lặng cho tới khi thực hiện chu kỳ re-arm mới. Tối đa còn dữ liệu đã lên dây.
- Mỗi chiều giữ tối đa một frame in-flight và một slot thường mới nhất. HELLO và STOP có slot riêng, STOP trước HELLO trước REPORT. Age queue thường theo clock cục bộ, mốc thử ban đầu <20 ms từng hop, cần đo. Overflow làm mất dữ liệu từ peer hợp lệ hoặc lỗi mất byte trên Bridge khiến Bridge ngừng chuyển REPORT, xóa slot thường và phục hồi adapter bằng reset có boot ID mới. Nếu vẫn chuyển được STOP đã xác thực thì ưu tiên gửi, nếu mất đường thì STM32 dừng theo timeout. Log riêng kết quả UART/RF. Không retry GRANT/REPORT. Việc reset adapter, TX-drain và recovery chỉ được xác nhận khi có board test.

## 4. GRANT lifecycle trên STM32

Mỗi record chứa epoch, seq, phase, generation của TX và các mốc thời gian. Terminal state có thể ghi vào log rồi giải phóng slot, không tái dùng token. Chỉ `ISSUED` có bằng chứng UART `TC` mới có thể được tiêu thụ.

| State | Đi vào và xử lý |
| --- | --- |
| `CREATED` | Reserve seq và tạo frame để đưa vào slot chờ. Chưa có `issued_at`, REPORT khớp bị từ chối. Tối đa một slot. Chờ BUSY, không ghi lùi timestamp. |
| `ISSUED` | Adapter chấp nhận bắt đầu TX UART thật từ slot ứng dụng. Chụp clock STM32 ngay trước thao tác start trong adapter và chỉ ghi `issued_at` nếu start được chấp nhận. Không dùng lúc enqueue hoặc callback MAC. Lưu `wire_done` khi thấy UART TC đúng generation và hoàn tất xử lý TX status trước khi xét REPORT. |
| `CONSUMED` | REPORT đúng schema/ingress, epoch/phase, đúng ISSUED có TC, tuổi <80 ms và seq mới. Tiêu thụ đúng một lần tại điểm xét được phép sau RX cut. Báo cáo hợp lệ ở tầng vận chuyển nhưng bị policy từ chối vẫn tiêu thụ, không làm mới tuổi armed. Neutral đang MOVING và reset TX đủ điều kiện có thể được xử lý theo nhánh dừng ưu tiên. |
| `EXPIRED` | ISSUED chưa consume có tuổi ≥80 ms, loại trước khi xét REPORT. Không kéo dài theo RX timestamp. CREATED quá tuổi queue kết thúc ở CANCELLED. |
| `CANCELLED` | CREATED bị thay, quá tuổi hoặc mất quyền. ISSUED bị hủy khi đổi phase, thu hồi epoch, STOP, reset/binding đổi hoặc fault. Xóa slot chờ; UART frame đã khởi động có thể phát xong nhưng token vô hiệu ngay. |
| `SEND_FAILED` | Lỗi start thực sự, UART abort/lỗi TX trước TC, hoặc không có TC trong budget TX-drain thử nghiệm 10 ms. BUSY khi driver đang giữ frame khác chỉ giữ CREATED tới khi được thay/hủy. Không phát lại token. Callback muộn sau terminal không hồi sinh grant. Lỗi TX khiến trạng thái transport không xác định được xử lý theo Safety. |

Phát theo cadence 20 ms, khoảng cách giữa hai TX start GRANT ít nhất 20 ms, không catch up. Cứ đến hạn mới thay slot CREATED cũ nếu cần. Tối đa bốn record ISSUED chưa quá 80 ms. Prune terminal/expired trước cấp slot. Nếu RF fail ở Bridge/Hand sau UART TC, ghi log tại board tương ứng; STM32 không có xác nhận RF end-to-end và grant tự hết hạn nếu không có REPORT. Mốc cuối giữ chuyển động lấy từ `issued_at` của grant đã cấp quyền, không phải thời điểm RX. Không dùng clock board khác trong quyết định.

## 5. Epoch, sequence và báo cáo

1. **Epoch và boot ID.** STM32 lấy seed 64 bit khác 0 từ hardware RNG lúc BOOT với timeout/lỗi clock rõ ràng. Mỗi lần thu hồi cấp giá trị kế tiếp modulo 64 bit, bỏ 0 và giới hạn tổng epoch một boot dưới 2^32, fail closed khi cạn. Cơ chế cấp tuần tự bảo đảm không tái dùng trong cùng boot. Khi reset, seed độc lập làm nguy cơ trùng xuyên boot hữu hạn. ESP32 Bridge/Hand lấy boot ID 64 bit khác 0 sau khi bật nguồn entropy RF theo ESP-IDF, giữ qua lần boot. ID ngẫu nhiên hỗ trợ phân biệt reset, không thay xác thực peer. Kiểm lỗi seed và đường clock trước phần công suất. [ST RM0090](https://www.st.com/resource/en/reference_manual/rm0090-stm32f4xx-reference-manual-stmicroelectronics.pdf) · [Espressif RNG](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/system/random.html)
2. **Seq.** Cấp seq 32 bit modulo, kể cả token sau đó hủy/lỗi cũng không tái cấp trong epoch. Trong một epoch, `d = (uint32_t)(new - last)`. `0 < d < 0x80000000` là mới, `d = 0` là lặp, còn lại là cũ hoặc mơ hồ. `FFFFFFFF → 0` hợp lệ. Watermark có cờ initialized. Thu hồi trước khi số seq đã reserve trong một epoch đạt 2^31, gồm CREATED, CANCELLED và SEND_FAILED. Đổi phase xóa grants cũ, giữ seq/watermark của epoch. Đổi epoch xóa grants và watermark. Tính tuổi với hiệu unsigned trên STM32 và kiểm qua tick wrap.
3. **Hand.** Chỉ tiếp nhận một epoch chưa hoạt động qua PROBE đúng peer. Khi đổi epoch xóa pending, khóa hướng và bỏ ARM cũ. Trong epoch, bỏ grant lặp/đảo thứ tự. Chỉ tiến phase PROBE → ARM_GATE → RUN. PROBE lạ bị replay có thể làm gián đoạn Hand, nhưng không cấp quyền trên STM32. Sau GRANT mới, đọc mẫu được tạo sau lúc nhận, một REPORT/grant. Khi vào ARM_GATE, cần quan sát ARM đã nhả trong gate, rồi cạnh nhấn mới khi neutral và enable nhả. RUN trong epoch đó chỉ cho phát hướng nếu Hand đã gửi ARM_EDGE và chưa bị interlock bởi STOP. Mất ARM_EDGE yêu cầu nhả và nhấn lại. Khởi động lại khi đang giữ nút không tạo ARM. STOP khóa hướng đến chu kỳ PROBE/ARM/RUN ở epoch mới.
4. **REPORT.** Kiểm wire schema/ingress trước, sau đó binding, epoch, grant đúng phase đã TC, TTL và seq. Staging chưa tiêu thụ grant. Tại điểm chốt, kiểm lại deadline, grant và watermark. Chỉ neutral PROBE có thể bind TX ID. ID thay đổi trên một REPORT đủ điều kiện tạo sự kiện reset. Hướng từ ID mới không chạy. Neutral khi MOVING là dừng và thu hồi. Chỉ ARM được chấp nhận hoặc RUN được phép mới cập nhật mốc armed. Neutral RUN chỉ cập nhật khi đang ARMED_IDLE. Frame lỗi, ACK MAC, HELLO, duplicate và replay không gia hạn.
5. **Thu hồi.** STOP theo state, timeout, lỗi cấm chạy, thay binding/nguồn, đạt giới hạn seq, recovery ACK hoặc reset STM32 làm mất hiệu lực quyền trước đó. Đổi PROBE/ARM_GATE/RUN trong chuỗi hợp lệ chỉ hủy grant phase cũ. Không làm mất ARM được chấp nhận để bắt đầu RUN. Hand/Bridge không đổi token qua các hop. Mở rộng chính thức cho hành trình/PC cần schema riêng, không ánh xạ trực tiếp FORWARD mock thành hành trình. ACK nhận lệnh, ACK xác nhận người dùng và ACK tầng MAC có ngữ nghĩa riêng.

## 6. Vector tham chiếu

Vector tính từ đặc tả, dùng làm fixture cho encoder/decoder. REPORT bên dưới chỉ được phép tạo chuyển động nếu có grant RUN tương ứng và FSM cho phép.

| Bản tin | Raw hex | UART hex |
| --- | --- | --- |
| HELLO | `01 04 02 08 00 00 00 00 00 00 00 00 00 00 00 00 18 17 16 15 14 13 12 11 1F 59` | `00 05 01 04 02 08 01 01 01 01 01 01 01 01 01 01 01 0B 18 17 16 15 14 13 12 11 1F 59 00` |
| GRANT RUN | `01 01 03 09 08 07 06 05 04 03 02 01 FE FF FF FF 02 18 17 16 15 14 13 12 11 CE 38` | `00 1C 01 01 03 09 08 07 06 05 04 03 02 01 FE FF FF FF 02 18 17 16 15 14 13 12 11 CE 38 00` |
| REPORT FORWARD | `01 02 01 0A 08 07 06 05 04 03 02 01 FE FF FF FF 28 27 26 25 24 23 22 21 01 01 EA E3` | `00 1D 01 02 01 0A 08 07 06 05 04 03 02 01 FE FF FF FF 28 27 26 25 24 23 22 21 01 01 EA E3 00` |
| STOP_REQUEST | `01 03 01 00 00 00 00 00 00 00 00 00 00 00 00 00 6A 5A` | `00 04 01 03 01 01 01 01 01 01 01 01 01 01 01 01 01 03 6A 5A 00` |
| REPORT ARM_EDGE, seq 0 | `01 02 01 0A 08 07 06 05 04 03 02 01 00 00 00 00 28 27 26 25 24 23 22 21 00 02 4A B6` | `00 0D 01 02 01 0A 08 07 06 05 04 03 02 01 01 01 01 09 28 27 26 25 24 23 22 21 04 02 4A B6 00` |
| REPORT neutral, seq 1 | `01 02 01 0A 08 07 06 05 04 03 02 01 01 00 00 00 28 27 26 25 24 23 22 21 00 00 69 ED` | `00 0E 01 02 01 0A 08 07 06 05 04 03 02 01 01 01 01 09 28 27 26 25 24 23 22 21 01 03 69 ED 00` |

Các vector COBS thuần chưa có delimiter gồm input rỗng → `01`, `00` → `01 01`, `11 00 00 22 00` → `02 11 01 02 22 01`, 34 byte `AB` → `23` và 34 byte `AB`, 34 byte `00` → 35 byte `01`. Các fixture COBS thuần ở đây dùng để kiểm lớp framing. Schema phải loại packet rỗng hoặc raw không có header/CRC hợp lệ.

## 7. Nguồn API và giới hạn

- Xác minh `esp_now_init`, `esp_now_add_peer`, `esp_now_send`, `esp_now_register_recv_cb` và `esp_now_register_send_cb` theo ESP-IDF ESP32. Bật Wi-Fi trước init, cấu hình peer/interface/channel đúng, copy dữ liệu và metadata cần thiết trong callback rồi xử lý ở task. Chỉ một TX đang chờ callback. Giữ slot đến callback tương ứng. Nếu callback mất hoặc adapter không còn xác định được nó thuộc TX nào, khóa phát hướng và phục hồi adapter trước lần gửi mới để callback muộn không được gán nhầm. Tách lỗi trả ngay của `esp_now_send` khỏi status tầng MAC. [Espressif ESP-NOW](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/network/esp_now.html)
- Header đối chiếu v5.4.1 và v5.5.1 đều có receive callback với `esp_now_recv_info_t`. Send callback v5.4.1 có đối số đầu `const uint8_t *mac_addr`. V5.5.1 là `const esp_now_send_info_t *tx_info` (alias `wifi_tx_info_t`). Đây là mẫu đối chiếu, SDK trên hai board chưa được xác minh. Compile adapter theo đúng header và tag của từng target. [ESP-IDF v5.4.1](https://github.com/espressif/esp-idf/blob/v5.4.1/components/esp_wifi/include/esp_now.h) · [ESP-IDF v5.5.1](https://github.com/espressif/esp-idf/blob/v5.5.1/components/esp_wifi/include/esp_now.h)
- Tra STM32 UART TC/error/reset và RNG theo RM0090 áp dụng cho STM32F407. Xác nhận đường callback HAL thật sự tương ứng UART TC trong CubeF4 đã cài, kể cả khi dùng DMA sau này. [RM0090](https://www.st.com/resource/en/reference_manual/rm0090-stm32f4xx-reference-manual-stmicroelectronics.pdf) · [Danh mục ST](https://www.st.com/en/microcontrollers-microprocessors/stm32f4-series/documentation.html)

## 8. D4.2A-R2 — GESTURE_OBSERVATION, codec only

Type `0x05` là telemetry quan sát riêng, không phải REPORT, motion command,
ENABLE_HELD, ARM, RUN, STOP_REQUEST hay ACK. Không cấp/tiêu thụ Grant, không cập
nhật freshness điều khiển, không clear fault hoặc tác động motor. R2 chỉ có codec
và host tests: chưa có RF/UART routing, rate limiter, observer session hay driver.

### 8.1. Wire layout đã duyệt

| Offset raw | Byte | Trường | Quy tắc |
| --- | ---: | --- | --- |
| 0 | 1 | version | Chính xác `0x01` |
| 1 | 1 | type | `0x05 GESTURE_OBSERVATION` |
| 2 | 1 | source | `0x01 Gesture` |
| 3 | 1 | payload_len | Chính xác 16 |
| 4 | 8 | epoch | Bắt buộc 0, không mang quyền điều khiển |
| 12 | 4 | observation_seq | Counter quan sát riêng, dùng trường `seq` hiện có trong API |
| 16 | 8 | hand_boot_id | Khác 0 |
| 24 | 4 | sample_ms | Timestamp mẫu theo clock Hand; 0 hợp lệ tại boot/wrap |
| 28 | 1 | state | Enum quan sát dưới đây |
| 29 | 1 | status | Flags chất lượng quan sát dưới đây |
| 30 | 2 | sample_age_ms | Tuổi mẫu đã biết tại nguồn, hoặc sentinel `0xFFFF` |
| 32 | 2 | crc16 | CRC-16/IBM-3740 trên byte 0–31, lưu little-endian |

Mọi trường nhiều byte little-endian, serialize tường minh; C struct không phải
wire format. Raw chính xác 34 byte. UART vẫn `00 | COBS(raw) | 00`, tối đa 37 byte;
không thay các trần payload16/raw34/encoded35/UART37, CRC hoặc implementation COBS.

State wire: `0 INVALID`, `1 NEUTRAL`, `2 FORWARD`, `3 BACKWARD`, `4 LEFT`,
`5 RIGHT`, `6 AMBIGUOUS`. Không cast từ `hg_state_t` hoặc enum command M1.

Status bit0 `CALIBRATED`, bit1 `OBS_READY`; bit2–7 bắt buộc 0. OBS_READY chỉ là
chất lượng dữ liệu, tuyệt đối không phải quyền ENABLE_HELD/ARM. Hai bit có thể
trùng giá trị số với flags REPORT nhưng thuộc type/namespace khác nhau.

| State | Các status hợp lệ |
| --- | --- |
| INVALID | 0 hoặc CALIBRATED |
| NEUTRAL | CALIBRATED hoặc CALIBRATED + OBS_READY |
| FORWARD/BACKWARD/LEFT/RIGHT | CALIBRATED + OBS_READY |
| AMBIGUOUS | CALIBRATED |

Không calibrated chỉ được INVALID/OBS_READY=0. INVALID/AMBIGUOUS luôn OBS_READY=0.
Không có mẫu: chỉ INVALID, sample_ms=0, age=0xFFFF; CALIBRATED có thể bằng 0 hoặc 1
vì reference đã có không có nghĩa đang có mẫu mới. Mọi trường hợp có mẫu, kể cả
INVALID, phải age <100ms (0–99). age100..65534 bị loại. age=0xFFFF không được kết
hợp với timestamp khác 0 hoặc state khác INVALID. Quy tắc R2 này thay thế đề xuất
R1 cho phép INVALID có tuổi mẫu lớn. Nếu cần báo stale, producer tương lai phải
đánh dấu không có mẫu quan sát hiện hành, không gửi hướng/neutral cũ như mẫu mới.

Codec chỉ kiểm giá trị wire và schema, không xác minh đồng bộ clock, boot ID là
thật, chống replay, thứ tự seq hoặc tuổi đầu-cuối. Các cơ chế này thuộc observer
tương lai và không được dùng làm authorization.

### 8.2. Ingress và compatibility

Generic `proto_packet_validate`, `proto_raw_encode/decode`, `proto_uart_encode`
nhận type mới. **Cả bốn ingress hiện có đều từ chối observation**, không thêm một
ingress permissive trong R2. STM32 control ingress dùng allowlist tường minh
REPORT/STOP_REQUEST/BRIDGE_HELLO thay cho `type != GRANT`; hành vi với bốn type
cũ không đổi. UART parser control trả INGRESS, không publish packet observation,
và tiếp tục nhận frame control hợp lệ sau delimiter. Không có thay đổi M2.

Firmware cũ trả TYPE khi gặp 0x05; không hỗ trợ telemetry nhưng không diễn giải
thành lệnh cũ. Golden vectors mục 6 và tests M1 gốc được giữ nguyên. Trước khi
phát telemetry thật phải thêm observation-specific ingress và dispatcher riêng;
không nới allowlist control hoặc đưa telemetry vào rc_receive/Command Manager/FSM.

### 8.3. Golden observation vectors

Fixtures độc lập được tính từ layout bằng Python `struct.pack` và
`binascii.crc_hqx(..., 0xFFFF)` cùng encoder COBS tham chiếu riêng, không lấy output
của firmware làm expected. hand_boot_id=0x1122334455667788. FORWARD có seq1,
sample_ms1000, state2, status3, age10. INVALID_NO_SAMPLE có seq2, state/status0,
sample_ms0, age0xFFFF. CRC lần lượt 0x314E và 0x9F06.

| Fixture | Raw hex |
| --- | --- |
| FORWARD | `01 05 01 10 00 00 00 00 00 00 00 00 01 00 00 00 88 77 66 55 44 33 22 11 E8 03 00 00 02 03 0A 00 4E 31` |
| INVALID_NO_SAMPLE | `01 05 01 10 00 00 00 00 00 00 00 00 02 00 00 00 88 77 66 55 44 33 22 11 00 00 00 00 00 00 FF FF 06 9F` |

| Fixture | UART hex |
| --- | --- |
| FORWARD | `00 05 01 05 01 10 01 01 01 01 01 01 01 02 01 01 01 0B 88 77 66 55 44 33 22 11 E8 03 01 04 02 03 0A 03 4E 31 00` |
| INVALID_NO_SAMPLE | `00 05 01 05 01 10 01 01 01 01 01 01 01 02 02 01 01 09 88 77 66 55 44 33 22 11 01 01 01 01 01 05 FF FF 06 9F 00` |

Host command: `make -C tests/protocol test sanitize`. Makefile chạy tests M1 gốc
không sửa cùng executable observation riêng. Không có claim target build, RF/UART
hardware test hoặc motion safety từ codec tests.

### 8.4. Kết quả host thực chạy R2

Normal và ASan/UBSan đều PASS: M1 gốc 17 tests / 1.344.177 checks; observation
8 tests / 401.532 checks. Observation gồm truth table 256 state × 256 status,
age99/100, no-sample sentinel, endian, capacity canaries, golden raw/UART, mọi
control ingress và phục hồi sau malformed/corrupt/truncated/oversized frame.
File test_protocol.c, reference_vectors.h, cobs.c và uart_parser.c được đối chiếu
giữ nguyên byte-for-byte so với checkpoint e0e3aa34150d.

Regression consumers: `make -C tests/<suite> test sanitize` với control, hand,
bridge, rx_commit đều PASS. Logs tại `/tmp/d4_2a_r2/` là artifact local, không phải
bằng chứng board. Không sửa M2 hoặc firmware ứng dụng, không build/flash target.

**Tài liệu liên quan** · [Architecture](SYSTEM_ARCHITECTURE.md) · [Safety](SAFETY_STATE_MACHINE.md) · [Integration tests](INTEGRATION_TEST_PLAN.md) · [Review changelog](REVIEW_CHANGELOG.md)
