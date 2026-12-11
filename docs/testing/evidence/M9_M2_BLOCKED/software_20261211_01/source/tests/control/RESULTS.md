# M2 — Kết quả Grant/Epoch và Safety FSM trên host

Ngày chạy: **12/11/2026, Asia/Bangkok**.

- Nền repository: `a09a3ed551dea6593546142d582bec9b9f4385e4`.
- M2 là working tree chưa commit; HEAD trên chứa nền M1, không phải commit M2.
- Toolchain: `gcc (Ubuntu 15.2.0-16ubuntu1) 15.2.0`, GNU Make 4.4.1, x86_64 Linux.
- Fake epoch seed `0x100`, bridge ID `0xB001`, TX ID `0xA001`, fake uint32 ms.
- Đặc tả: Task 01 Revision 2. Đã đối chiếu AGENTS/PROJECT_STATUS; yêu cầu mới
  nhất cho phép M2 dù PROJECT_STATUS vẫn ghi next task M1. Không tự sửa status.

## Lệnh và kết quả thực chạy

Chạy từ thư mục gốc repository:

```sh
make -C tests/control test
make -C tests/control sanitize
make -C tests/protocol test
```

Cả ba lệnh exit code **0**. GCC build M2 thành công với C11 và các cờ
`-Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror`, không có cảnh báo.

| Runner | Output cuối thực tế |
| --- | --- |
| M2 host thường | `RESULT: 24 tests passed, 0 failed, 19108 checks` |
| M2 ASan + UBSan | `RESULT: 24 tests passed, 0 failed, 19108 checks` |
| M1 hồi quy | `RESULT: 17 tests passed, 0 failed, 1344177 checks` |

Không có chẩn đoán AddressSanitizer/UndefinedBehaviorSanitizer trong lượt M2.
ASan/UBSan kiểm cả các module M2 và mã M1 được link vào runner M2.
Không suy ra chứng minh cho mọi input hoặc phần cứng từ kết quả sanitizer.
Expected literals và các assertion được đặt trước khi chạy; không lưu output
implementation làm expected golden fixture.

Log đầy đủ của lượt M2 cuối:
[host-test.log](build/host-test.log), [sanitizer-test.log](build/sanitizer-test.log).
Các log/binary này là artefact local trong `build/` được ignore. Tái tạo:

```sh
make -C tests/control all
make -C tests/control test > tests/control/build/host-test.log 2>&1
make -C tests/control sanitize > tests/control/build/sanitizer-test.log 2>&1
```

SHA-256 binary đã chạy (phụ thuộc toolchain, đường dẫn và debug info):

```text
21545fd4d63d10c78fc0aace1c5ae38445d17565edc58ccb28242c0b3da2b3f3  build/test_control
d70092404088a20151c2a3e4f5c9729b3c9cf2e5fe360928bb51cebe157135b4  build/test_control_sanitize
```

## Trace thực tế tiêu biểu

Trích nguyên các dòng từ host log; thời gian là **clock giả**, không phải đo
latency phần cứng. Setpoint có đơn vị logic u=1.

```text
TRACE t=119 RUN age 79              state=MOVING        epoch=256 wm=2 anchor=40 motor=(1,1,1) reason=NONE
TRACE t=120 RUN age 80              state=ARMED_IDLE    epoch=256 wm=1 anchor=20 motor=(0,0,0) reason=NONE
TRACE t=239 timeout age 199         state=MOVING        epoch=256 wm=2 anchor=40 motor=(1,1,1) reason=NONE
TRACE t=240 timeout age 200         state=FAULT_LATCHED epoch=257 wm=0 anchor=0 motor=(0,0,0) reason=LINK_TIMEOUT
TRACE t=138 timeout age 199         state=MOVING        epoch=256 wm=2 anchor=4294967235 motor=(1,1,1) reason=NONE
TRACE t=139 timeout age 200         state=FAULT_LATCHED epoch=257 wm=0 anchor=0 motor=(0,0,0) reason=LINK_TIMEOUT
TRACE t=61 FFFFFFFF -> 0 -> 1      state=MOVING        epoch=256 wm=1 anchor=60 motor=(1,0,1) reason=NONE
TRACE t=45 STOP after RX slice     state=WAIT_NEUTRAL  epoch=257 wm=0 anchor=0 motor=(0,0,0) reason=STOP
TRACE t=51 backlog at 10 ms        state=FAULT_LATCHED epoch=257 wm=0 anchor=0 motor=(0,0,0) reason=RX_BACKLOG
TRACE t=61 ACK -> WAIT_NEUTRAL     state=WAIT_NEUTRAL  epoch=258 wm=0 anchor=0 motor=(0,0,0) reason=NONE
TRACE t=121 new ARM + RUN           state=MOVING        epoch=258 wm=2 anchor=120 motor=(1,1,1) reason=NONE
TRACE t=341 ARM held after recovery state=WAIT_ARM      epoch=258 wm=1 anchor=0 motor=(0,0,0) reason=NONE
TRACE t=141 TX repaired + ACK       state=WAIT_NEUTRAL  epoch=259 wm=0 anchor=0 motor=(0,0,0) reason=NONE
TRACE t=61 generation exhaustion   state=FAULT_LATCHED epoch=0 wm=0 anchor=0 motor=(0,0,0) reason=EPOCH
```

Runner còn in mọi lần ghi output trong ca recovery, gồm output chạy trước
E-stop, toàn bộ đoạn safe lúc fault/ACK, và chỉ enable sau ARM + RUN mới.
Các ca ưu tiên batch kiểm cả history để không bỏ sót transient enable.

## Kết luận theo phạm vi kiểm thử

| Nhóm | Kết quả host |
| --- | --- |
| Lifecycle/bounded table/TX generation, cadence, known no-start failure, CANCELLED/late TC, drain 9/10 | PASS |
| Seq wrap/duplicate/stale/delta nửa chu kỳ, reserve limit, epoch wrap/exhaustion, generation exhaustion | PASS |
| GRANT 79/80, TTL qua wrap, expiry giữa prepare/commit, CREATED/TC chưa đủ điều kiện | PASS |
| Timeout armed 199/200 qua wrap, invalid/HELLO/replay liên tục không gia hạn | PASS |
| STOP trước/sau REPORT, STOP lặp/muộn, neutral vs direction, direction vs ARM, trailing idle neutral | PASS |
| Reset transmitter/bridge/STM32, binding thay đổi khi unarmed/FAULT, repeated seed | PASS với giới hạn xác suất seed xuyên reset đã ghi rõ |
| Fault latch, ACK sớm/giữ/cùng neutral batch/STOP/TTL hết, recovery ACK hợp lệ và re-arm | PASS |
| RX partial/multi-slice, cursor/generation/pending/error thay đổi ở gate, rollback không publish motion | PASS |
| RX_BACKLOG 9/10 ms, deadline cũ vẫn hiệu lực khi backlog, partial STOP qua parser M1 | PASS |
| Fake Hand giữ direction/ARM ở boot và sau recovery, STOP bị drop vẫn khóa hướng rồi timeout | PASS với Hand model, không phải bằng chứng firmware Hand thật |
| Source/CRC/ingress sai, init/RNG/timebase/unexpected-state fault, bounded mock history | PASS |

Truy vết cụ thể SW-04–10, UT-04–12 và API/invariants nằm trong
[README.md](README.md). Không đánh dấu board/integration test PASS.

## Điểm chưa chốt và giới hạn trước M3

- Revision 2 chưa chốt hai REPORT khác nội dung trên cùng token. Host dùng
  first-valid ordinary report; restrictive STOP/neutral khi MOVING/reset vẫn
  thắng. Lựa chọn đã báo trước và có test, cần thống nhất khi tích hợp nguồn TX.
- STM32 không thấy mức nút ARM trên wire: chỉ xác minh ARM_EDGE theo token và
  phase. Test giữ nút dựa trên Hand giả; triển khai/xác minh input thật thuộc M5.
- Mốc queue CREATED 20 ms, TX drain 10 ms và tie-break reason khi nhiều fault
  cùng lúc được ghi tường minh trong README, không ngầm đổi packet format.
- Không có quy tắc còn thiếu chặn mô phỏng host. Không coi các lựa chọn host
  hoặc nhãn PASS này là phê duyệt motor, interlock hoặc cấu hình hardware.
- Chưa build STM32/ESP32, flash, kiểm UART/ESP-NOW/CCMP, RNG/clock thật, IWDG,
  latency/Safety budget thực, concurrency/critical section, PWM/encoder/PI.
- Snapshot RX chỉ là API mô hình; M3 phải xác minh producer/ISR/UART pending,
  callback TC thật, recovery driver và atomic publish trên target.
- Seed lặp xuyên reset vẫn có thể làm trùng wire epoch/seq. Generation nội bộ
  ngăn callback cũ, không thay thế entropy RNG hoặc xác thực nguồn thật.
- Mock history hữu hạn 128 bản ghi có counter ghi đè; không có log vô hạn.

## Tệp tạo mới

```text
firmware/common/control/grant_engine.h
firmware/common/control/grant_engine.c
firmware/common/control/command_manager.h
firmware/common/control/command_manager.c
firmware/common/control/safety_fsm.h
firmware/common/control/safety_fsm.c
firmware/common/control/mock_motor.h
firmware/common/control/mock_motor.c
tests/control/Makefile
tests/control/test_control.c
tests/control/README.md
tests/control/RESULTS.md
```

Không sửa tệp có sẵn: mã/test M1, schema và tài liệu Revision 2,
AGENTS/PROJECT_STATUS, cấu hình STM32CubeMX/clock/GPIO/ESP-IDF giữ nguyên.
Không build target, không flash, không commit hoặc push.
