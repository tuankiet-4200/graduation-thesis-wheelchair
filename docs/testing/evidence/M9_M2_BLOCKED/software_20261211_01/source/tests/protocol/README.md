# Protocol Core M1 — host tests

Triển khai theo `docs/protocols/PROTOCOL_DESIGN.md` Revision 2, §2, §3, §6,
và phạm vi M1/SW-01–03/UT-01–03 của kế hoạch kiểm thử. Tài liệu thiết kế vẫn
có nhãn DRAFT; yêu cầu M1 cho phép triển khai schema/vector này. Không đổi
wire format hoặc cập nhật trạng thái phê duyệt của tài liệu gốc.
Đã đối chiếu `PROJECT_STATUS.md` cập nhật ngày 12/11/2026 trước khi chốt M1:
Grant/Epoch hai chiều được chọn, Revision 2 đã review và M1 được phép triển khai.
Ba board đã build/flash firmware thử nghiệm; chưa xác minh UART, ESP-NOW,
tích hợp ba board, Grant/Epoch hoặc safety FSM trên phần cứng. Hai động cơ
GA12-N20 chưa có, và tích hợp motor chưa được cho phép. Kết quả host M1
không thay đổi các trạng thái xác minh phần cứng này.

## Build và chạy

Chạy từ thư mục gốc repository, dùng GCC và GNU Make đã có trên Ubuntu:

```sh
make -C tests/protocol test
make -C tests/protocol sanitize
```

Không cần cài package, framework hay test runner bên ngoài. Runner C trả về
exit code khác 0 ngay khi một kiểm tra thất bại; luôn in expected/actual hex
của sáu vector chuẩn, mã reject và counters cho các ca recovery.
`build/` được `.gitignore` hiện có bỏ qua. Cờ build gồm C11, `-Werror`,
`-Wall -Wextra -Wpedantic -Wconversion -Wshadow`; bản sanitizer bật cả
AddressSanitizer và UndefinedBehaviorSanitizer, dừng ngay khi phát hiện lỗi.
Leak detection tắt vì thư viện không cấp phát động và M1 kiểm tra bounds/UB.

## Tệp và giao diện

| Tệp | Chức năng |
| --- | --- |
| `firmware/common/protocol/protocol.h`, `.c` | Giá trị packet ứng dụng, serialize/deserialize LE theo offset, CRC, schema và ingress validation, UART encoder |
| `firmware/common/protocol/cobs.h`, `.c` | COBS thuần không delimiter, có kiểm capacity |
| `firmware/common/protocol/uart_parser.h`, `.c` | Parser từng byte có timestamp, timeout khi idle, recovery, counters, latch stream fault |
| `tests/protocol/reference_vectors.h` | Sáu fixture raw/UART chép nguyên từ Revision 2; không tạo expected bằng codec đang kiểm |
| `tests/protocol/test_protocol.c` | Runner, kiểm thử xác định và canary |
| `tests/protocol/Makefile` | Hai bản build host thường/sanitizer |
| `tests/protocol/RESULTS.md` | Kết quả thực chạy, toolchain, phạm vi và giới hạn |

Chỉ cần biên dịch ba tệp `.c` trong thư mục thư viện và thêm đường dẫn header
để dùng ở target sau này. Không phụ thuộc HAL, ESP-IDF, heap, VLA hoặc OS.
Struct ứng dụng không packed và không được copy làm wire format. Các trường
epoch/seq/boot ID/CRC được đọc/ghi LE tường minh, kể cả khi không aligned.

### Codec và validation

- Raw dài `18 + payload_len`, tối đa 34 byte. Payload hiện tại có độ dài cố
  định 9/10/0/8 byte theo type. Không chấp nhận type/version/source chưa biết.
- GRANT/REPORT yêu cầu epoch khác 0, chấp nhận seq 0; boot ID khác 0.
  STOP_REQUEST/HELLO bắt buộc epoch và seq bằng 0.
- REPORT chỉ có sáu tổ hợp command/flags hợp lệ đã đặc tả. Phase GRANT 0–2.
- Decode kiểm đối số → giới hạn tổng độ dài và length khai báo → CRC →
  version/type → length theo type → source/nội dung schema. Fixture lỗi schema
  tính lại CRC để kiểm đúng lớp. `PROTO_ERR_LENGTH` cũng dùng cho length sai
  schema; `PROTO_ERR_SCHEMA` cho các giá trị trường không hợp lệ.
- `proto_raw_decode` chỉ kiểm wire/schema. Gọi thêm `proto_validate_ingress`
  cho raw ESP-NOW. Parser UART tự gọi cả hai trước khi phát `PACKET`.
  Bốn ingress thể hiện nơi nhận và hướng truyền; không xác thực MAC/CCMP.
  Adapter phải kiểm peer unicast trước khi giao raw vào thư viện.
- Không kiểm binding boot ID, epoch/seq hiện hành, grant đã TC, TTL, replay,
  hoặc phase của FSM. Một REPORT đúng schema chưa có quyền điều khiển.
- Output packet chỉ thay đổi khi thành công. Các hàm encode/COBS trả length 0
  nếu lỗi; byte output có thể đã ghi một phần, phải bỏ toàn bộ khi lỗi.
  Caller cung cấp vùng nhớ thật đủ bằng capacity/length đã khai báo, không
  dùng buffer chồng lấn, không alias output length/packet vào byte buffer.
  NULL input chỉ hợp lệ với length 0 cho CRC/COBS; output pointer bắt buộc.
- COBS rỗng là `01`; encoded rỗng, code 0, zero trong run và run vượt input
  bị loại. Pure COBS hỗ trợ cả block 254 byte (ngoài giới hạn protocol).
  Encoder kết thúc block 254 byte bằng code tiếp theo `01`; decoder cũng
  nhận block `FF` đủ 254 byte kết thúc ngay tại cuối input.

### Parser và tích hợp sau này

1. `proto_uart_parser_init` với ingress thích hợp; trạng thái đầu là
   `DISCARD_UNTIL_ZERO`. Mỗi instance thuộc một luồng thực thi, caller bảo đảm
   đồng bộ nếu có ISR/task khác nhau.
2. `proto_uart_parser_feed` từng byte với timestamp **RX thực**, cùng clock
   `uint32_t` milliseconds. `NONE` không có packet; `REJECTED` đọc `last_error`;
   chỉ `PACKET` mới được dùng output. Không có callback hoặc queue ngầm.
3. Sau khi xử lý hết RX đang có theo thứ tự thời gian, gọi
   `proto_uart_parser_expire(now_ms)` kể cả khi không còn byte. Gap ≥10 ms
   trong candidate hủy nó và chuyển discard. Không expire theo thời gian xử
   lý rồi feed ngược lại các timestamp cũ còn backlog.
4. Buffer encoded có đúng 35 byte; byte nonzero thứ 36 gây một reject
   `OVERSIZE`, bỏ đến delimiter kế tiếp. Decode dùng buffer raw 34 byte.
   Delimiter chốt candidate lỗi cũng mở ranh giới mới. Candidate rỗng bị bỏ.
   Mất cả suffix/prefix làm hai frame ghép bị loại, frame sạch sau ranh giới
   còn nguyên được nhận lại.
5. Khi driver báo overrun/ring overflow/mất byte, gọi
   `proto_uart_parser_stream_error`: latch lỗi, bỏ toàn bộ input tới khi
   adapter thực sự sửa/reset/restart RX rồi gọi `proto_uart_parser_restart`.
   Hàm restart thư viện không thao tác thiết bị và giữ counters.

Tick wrap dùng hiệu unsigned; phải phục vụ parser trước khi clock đi hết một
chu kỳ uint32 (khoảng 49,7 ngày). `packets` đếm packet qua schema+ingress;
`rejected` đếm mỗi reject candidate/gap/overflow/lần báo stream error hoặc lỗi
đối số feed. Noise lúc discard không tăng reject. `empty_delimiters` đếm
delimiter khi đang COLLECT và chưa có candidate, không đếm delimiter đồng bộ
đầu tiên. Các counters uint32 wrap modulo. `last_error` giữ lỗi gần nhất tới
packet thành công/restart; `NONE` không xóa nó.

## Phạm vi kiểm thử và giới hạn

- CRC check `123456789 = 29B1`; encode/decode sáu vector raw/UART đúng từng byte.
- Length cắt ở mọi vị trí, thừa byte, raw >34, length field 0–255, lật từng bit
  của mỗi packet chuẩn; ca schema có CRC hợp lệ.
- Version/source 0–255, type lạ, epoch/seq/boot ID sai, phase 0–255; toàn bộ
  65.536 command/flags, encode và decode (đúng sáu tổ hợp hợp lệ).
- LE số 64/32 bit ở biên 0, bit cao và giá trị tối đa phù hợp schema.
- COBS fixture rỗng/zero liên tiếp/cuối, 34 zero/nonzero, block 254, lỗi code/
  run, sweep capacity và canary. Input cắt được đặt sát cuối buffer để ASan
  bắt đọc quá vùng nhớ.
- Parser mọi điểm chia/cắt frame, noise, delimiter rỗng/mất một/mất cả hai,
  chèn/xóa byte, CRC/source/ingress sai rồi frame sạch, trần 35/36, idle expire,
  9/10 ms kể cả tick wrap, stream fault và restart.
- Stress 10.000 lượt với xorshift32 seed `0x4D315232`; không dùng thời gian thực,
  RNG hệ điều hành hoặc phần cứng.

Không triển khai M2 (grant scheduling, sequence freshness, epoch generation,
binding, FSM, STOP arbitration), motor, driver UART/RF hoặc cấu hình target.
Chưa build target, flash, kiểm UART/ESP-NOW, latency phần cứng hoặc tích hợp
ba board. Sanitizer chỉ cung cấp bằng chứng cho các đường chạy đã kiểm thử,
không phải chứng minh an toàn vật lý hay tính đúng cho mọi input.

Sau M2 và khi cấu hình board được xác minh, kiểm BD-02 bằng adapter UART với
chính các fixture này: đối chiếu wire hex, RX timestamps, gap và recovery;
tiêm stream fault riêng để kiểm RX restart. Kiểm peer RF/CCMP thuộc BD-03.
Các lượt flash/thao tác thiết bị phải được cho phép riêng.
