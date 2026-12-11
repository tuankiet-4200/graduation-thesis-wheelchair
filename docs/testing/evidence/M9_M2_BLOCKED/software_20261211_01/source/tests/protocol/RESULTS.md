# M1 — Kết quả host Protocol Core

Ngày chạy: **12/11/2026 (Asia/Bangkok)**.

- Nền repository: `6e66f509916818056e475db183b190474997ee06`.
- Mã M1 là thay đổi working tree chưa commit; không coi HEAD trên là commit
  chứa triển khai M1. SHA-256 binary bên dưới nhận diện đúng bản đã chạy.
- Toolchain: `gcc (Ubuntu 15.2.0-16ubuntu1) 15.2.0`, GNU Make 4.4.1, host x86_64 Linux.
- Đặc tả: Revision 2 trong repository; không thay đổi tài liệu thiết kế.

Đã đọc lại `PROJECT_STATUS.md` cập nhật ngày 12/11/2026 trước khi chốt M1.
Trạng thái xác nhận M1 được phép triển khai, Grant/Epoch hai chiều được chọn
và Revision 2 đã review. Không có xung đột yêu cầu sửa codec/parser hoặc test.
Chỉ cập nhật tài liệu M1 theo trạng thái mới; không sửa `PROJECT_STATUS.md`.
Ba board đã build/flash **firmware thử nghiệm** trước đó, nhưng chưa xác minh
giao tiếp hoặc giao thức trên phần cứng. Hai GA12-N20 chưa có và tích hợp
motor chưa được cho phép.

## Lệnh đã chạy và kết quả thực

Từ thư mục gốc repository:

```sh
make -C tests/protocol test
make -C tests/protocol sanitize
```

Cả hai lệnh build và chạy test thành công, exit code **0**, với
`-Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror`.
Bản sanitize bật `-fsanitize=address,undefined -fno-sanitize-recover=all`.
Không có chẩn đoán AddressSanitizer hoặc UndefinedBehaviorSanitizer trong lượt chạy.

Kết quả cuối của **cả hai** runner:

```text
RESULT: 17 tests passed, 0 failed, 1344177 checks
```

Trích output thực:

```text
  CRC 123456789: expected=29B1 actual=29B1
  R2 HELLO                   raw=26 UART=29 expected/actual=MATCH
  R2 GRANT RUN               raw=27 UART=30 expected/actual=MATCH
  R2 REPORT FORWARD          raw=28 UART=31 expected/actual=MATCH
  R2 STOP_REQUEST            raw=18 UART=21 expected/actual=MATCH
  R2 REPORT ARM_EDGE seq 0   raw=28 UART=31 expected/actual=MATCH
  R2 REPORT neutral seq 1    raw=28 UART=31 expected/actual=MATCH
  REPORT command/flags: 65536 combinations, valid=6
  Recovery mode=0 reject=COBS packets=1 rejected=1
  Recovery mode=1 reject=COBS packets=1 rejected=1
  Recovery mode=2 reject=COBS packets=1 rejected=1
  Recovery mode=3 reject=CRC packets=1 rejected=1
  Recovery mode=4 reject=SOURCE packets=1 rejected=1
  Deterministic stress: seed=4D315232 iterations=10000
```

Log đầy đủ có hex expected/actual cho từng vector:
[host-test.log](build/host-test.log), [sanitizer-test.log](build/sanitizer-test.log).
Đây là artefact cục bộ trong `build/` đã được ignore, không phải tệp nguồn.
Có thể tái tạo log sau khi thư mục build bị xóa bằng:

```sh
make -C tests/protocol all
make -C tests/protocol test > tests/protocol/build/host-test.log 2>&1
make -C tests/protocol sanitize > tests/protocol/build/sanitizer-test.log 2>&1
```

SHA-256 của binary đã chạy (phụ thuộc toolchain, đường dẫn và debug info):

```text
1a2fc2709c243dfa5bf59cd8fcf3a535a00e58995f5c642556f795e4fd6b9489  build/test_protocol
251e02c2cae72a8f085a897fa6faecc0b9b94b78fd44c5bd411358aa2ea15c38  build/test_protocol_sanitize
```

## Đối chiếu và giới hạn

| Phạm vi | Kết quả |
| --- | --- |
| SW-01 / UT-01 codec, CRC, endian | PASS trên host: sáu vector raw/UART và CRC check; boundary uint32/uint64 |
| SW-02 / UT-01 length/schema/ingress | PASS trên host: truncated/oversized/corrupted packet, CRC hợp lệ nhưng schema sai, sai nguồn/hướng; output không được publish khi ingress sai |
| UT-02 COBS | PASS trên host: vector thuần, block 254, code/run hỏng, capacity/canary |
| SW-03 / UT-03 parser | PASS trên host: chia/cắt mọi vị trí, noise, chèn/xóa byte, mất delimiter, trần buffer, gap 9/10 ms, idle expiry, tick wrap, stream fault/restart và recovery |
| Memory safety trong các ca đã chạy | PASS: canary và ASan/UBSan không phát hiện lỗi; không phải chứng minh cho mọi đường chạy |
| M2 / grant scheduling / safety FSM / motor | Chưa triển khai, không đánh dấu PASS |
| Build STM32/ESP32 cho mã M1 | Chưa chạy; thiếu xác minh target/SDK/configuration. Build firmware thử nghiệm trước đó đã được người dùng xác nhận cho cả ba board |
| Flash mã M1 | Không thực hiện. Flash firmware thử nghiệm trước đó đã được người dùng xác nhận cho cả ba board |
| BD/IT/MT/AT trên phần cứng | Chưa chạy; không có kết luận UART/RF, latency, motor, encoder hoặc an toàn vật lý |

Parser được kiểm bằng timestamp giả; adapter về sau phải cung cấp thời điểm RX
thực, gọi idle expiry đúng thứ tự và xử lý reset/restart driver. Kiểm ingress
không thay xác thực peer, binding hay grant/FSM. Hướng dẫn bench tiếp theo nằm
trong [README.md](README.md). Không sửa clock/GPIO/CubeMX/ESP-IDF, không commit
hoặc push.

## Danh sách tệp nguồn/tài liệu mới

```text
firmware/common/protocol/protocol.h
firmware/common/protocol/protocol.c
firmware/common/protocol/cobs.h
firmware/common/protocol/cobs.c
firmware/common/protocol/uart_parser.h
firmware/common/protocol/uart_parser.c
tests/protocol/reference_vectors.h
tests/protocol/test_protocol.c
tests/protocol/Makefile
tests/protocol/README.md
tests/protocol/RESULTS.md
```

M1 chỉ thêm các tệp trên; trong lượt đối chiếu trạng thái mới chỉ chỉnh
`tests/protocol/README.md` và `tests/protocol/RESULTS.md` thuộc bộ tệp M1.
Không thay đổi mã hoặc build/test artefact; kết quả và SHA-256 ở trên là của
lượt chạy đã ghi, không phải một lượt test mới. Không chỉnh sửa các tệp có sẵn
trước M1, bao gồm `PROJECT_STATUS.md`.
