# M3.3B — Actual build và host results

Ngày13/11/2026, Ubuntu26.04. Baseline HEAD
`be717517ddc09a8ba7ef8abd019233b2bca2cbf6`. Working tree chưa commit.
Không flash, push, generate CubeMX hoặc sửa PROJECT_STATUS.md.

## Mức xác minh

| Hạng mục | Kết quả thực |
| --- | --- |
| M3.3A4 startup/loopback/CRC baseline | Người dùng xác nhận HARDWARE FUNCTIONAL VERIFIED |
| M3.3B code | Implemented, no-motion guard luôn giữ |
| STM32 Debug/Release mode0 | Clean compile/link PASS,0 errors/0 warnings |
| STM32 Debug/Release diagnostic mode1 | Clean compile/link PASS,0 errors/0 warnings |
| M1/M2/M3.1/M3.2/M3.3A regressions | HOST PASS normal và ASan/UBSan |
| M3.3B component, foundation và HAL routing | HOST PASS normal và ASan/UBSan |
| M3.3B flash/board/ESP32 integration | NOT PERFORMED, không có kết quả phần cứng mới |
| Worst-case5 ms, PRIMASK/ISR/stack watermark | NOT VERIFIED; lỗi7 ms trước đây chưa rõ nguyên nhân |

Thiết kế/API ownership, correction bootstrap, RX timestamp, limitations và
exact CubeIDE/Expressions procedure ở [README_M3_3B.md](README_M3_3B.md).

## Files

Tạo7 files:

- `firmware/stm32_controller/Core/Inc/grant_link.h`
- `firmware/stm32_controller/Core/Src/grant_link.c`
- `firmware/stm32_controller/README_M3_3B.md`
- `firmware/stm32_controller/RESULTS_M3_3B.md`
- `tests/grant_link/Makefile`
- `tests/grant_link/test_grant_link.c`
- `tests/grant_link/README.md`

Sửa21 files:

| Files | Thay đổi |
| --- | --- |
| firmware/common/control/grant_engine.h, grant_engine.c | Record wire_done_at từ true TC; không đổi lifecycle/wire |
| firmware/common/control/safety_fsm.h, safety_fsm.c | Recovery PROBE khi faulted, revoke session sau quiescence, raw_at API và discard-only batch |
| firmware/common/protocol/uart_parser.h, uart_parser.c | Exact raw buffer/length borrowed, không reconstruct hoặc đổi codec |
| firmware/stm32_controller/Core/Inc/uart_transport.h; Core/Src/uart_transport.c | Raw handler + timestamp/generation; operational cut tách sticky history |
| firmware/stm32_controller/Core/Inc/stm32_app.h; Core/Src/stm32_app.c | Attach real UT vào một private FSM, guard và RAM status |
| firmware/stm32_controller/Core/Src/stm32_uart2.c | Route runtime riêng, legacy diagnostic callbacks giữ nguyên |
| firmware/stm32_controller/Core/Src/runtime_foundation.c | motor_disabled không phụ thuộc số PROBE đã reserve |
| firmware/stm32_controller/Core/Src/stm32_runtime.c | Marker M3.3B_NO_MOTION_V1, giữ timing/publication logic |
| firmware/stm32_controller/README_M3_3A.md | Link expected runtime mới |
| tests/runtime/Makefile, README.md, test_runtime.c, test_stm32_runtime.c | Link dependencies, marker và full foundation+app+UT test |
| tests/stm32_app/Makefile | Link production grant_link/UT dependencies |
| tests/usart2/Makefile, test_stm32_uart2.c | Production HAL-routing scenario với fake HAL |

Trong hàng Core/Inc+Core/Src, prefix Core dùng firmware/stm32_controller.
Files sau dấu phẩy cùng hàng dùng directory của file đầu nếu không ghi rõ.
Main.c, IOC, .project/.cproject, linker/startup, vendor HAL, clock/SysTick/IRQ,
GPIO/PA5/SWD/PWM/encoder và PROJECT_STATUS giữ nguyên so đầu tác vụ. .cproject
và language.settings do headless thay một empty assembler option/env-hash;
đã kiểm semantic rồi restore chính xác bytes đầu tác vụ.

M1/M2 có adaptation API nhỏ nêu rõ ở README; packet version/schema/CRC/COBS và
vector Revision2 giữ nguyên. Không gọi đó là M1/M2 source hoàn toàn không đổi.

## Host commands và actual output

GCC `Ubuntu15.2.0-16ubuntu1`, strict C11, Wall/Wextra/Wpedantic/Wconversion/
Wshadow/Werror. Từ repo root, từng lệnh exit0:

```sh
make -C tests/protocol test sanitize > /tmp/wheelchair-m33b.6fzctfv6/protocol.log 2>&1
make -C tests/control test sanitize > /tmp/wheelchair-m33b.6fzctfv6/control.log 2>&1
make -C tests/stm32_app test sanitize > /tmp/wheelchair-m33b.6fzctfv6/stm32_app.log 2>&1
make -C tests/usart2 test sanitize > /tmp/wheelchair-m33b.6fzctfv6/usart2.log 2>&1
make -C tests/runtime test sanitize > /tmp/wheelchair-m33b.6fzctfv6/runtime.log 2>&1
make -C tests/grant_link test sanitize > /tmp/wheelchair-m33b.6fzctfv6/grant_link.log 2>&1
```

Normal và ASan/UBSan cùng số checks dưới; không có sanitizer diagnostic:

| Runner | Actual PASS |
| --- | --- |
| M1 | 17 tests,1344177 checks |
| M2 | 24 tests,19108 checks |
| M3.1 | 5 tests,140281 checks |
| USART2 transport / legacy HAL binding | 13/5 scenarios,5784/2534 checks |
| USART2 fault runner | 17 scenarios,9733 checks |
| Negative abort/init/defer/drop/stale | 48/51/111/919/382 checks |
| Runtime/UART diagnostic isolation | 18 checks |
| Runtime foundation | 14 tests,51480 checks |
| Platform ok/init/pll/tick/seed/timeout/fatal/deadline | 24/9/7/7/13/49/25/40 checks |
| Platform diagnostic mode1 | 11 checks |
| Grant-link | 17 tests,35123 checks |
| M3.3B HAL/runtime routing | 1 scenario,2391 checks |

Trích output thật, **tất cả timing dưới là fake clock**:

```text
TRACE enqueue0 != START1; TC4 marks wire_done; next enqueue21/START22, token gen1->2, transfer1->2
TRACE HELLO once, silent Hand220ms: 11 PROBE START/TC, <=4 ISSUED, TTL pruning, no armed freshness
TRACE REPORT RX2/4, TC4: reject before/equal tick; RX5, decision7: stage then discard
TRACE overflow + 8 HAL-error cycles: 9 repaired sessions, old REPORT rejected, latch+guard retained
RESULT: 17 grant-link tests passed, 0 failed, 35123 checks
TRACE foundation+app+UT: 5ms owner, PROBE reserve1 with motor_disabled1; gap7 latches TIMEBASE, epoch0
RESULT: 14 runtime tests passed, 0 failed, 51480 checks
RESULT: 1 M3.3B HAL/runtime routing scenario passed, 0 failed, 2391 checks
```

Oracle là fixtures literal/timeline/boundary đã viết trước khi chạy, không lấy
actual để sinh expected. Negative runner báo FAIL của thiết bị mô phỏng đúng
expected rồi scenario PASS. Không suy từ sanitizer host rằng mọi interleaving
ISR hoặc timing target đều đã được chứng minh.

## STM32 target build

CubeIDE2.2.0, ARM GCC14.3.1. Project hiện hữu import vào workspace riêng bằng:

```sh
/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration /tmp/wheelchair-m33b.6fzctfv6/configuration \
  -data /tmp/wheelchair-m33b.6fzctfv6/workspace \
  -import /home/kietnt/Projects/graduation-thesis-wheelchair/firmware/stm32_controller \
  -D STM32_UART_DIAGNOSTIC_MODE=1 -cleanBuild 'STM32_GPIO_Register/.*'
```

Lượt xác minh cuối sau khi hoàn tất source:

```sh
/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration /tmp/wheelchair-m33b.6fzctfv6/configuration \
  -data /tmp/wheelchair-m33b.6fzctfv6/workspace \
  -D STM32_UART_DIAGNOSTIC_MODE=1 -cleanBuild 'STM32_GPIO_Register/.*' \
  > /tmp/wheelchair-m33b.6fzctfv6/target-diag.log 2>&1

/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration /tmp/wheelchair-m33b.6fzctfv6/configuration \
  -data /tmp/wheelchair-m33b.6fzctfv6/workspace \
  -cleanBuild 'STM32_GPIO_Register/.*' \
  > /tmp/wheelchair-m33b.6fzctfv6/target-runtime.log 2>&1
```

Hai process exit0. Runtime Debug kết thúc03:38:53, Release03:38:54; mỗi build
ghi0 errors/0 warnings. Diagnostic Release03:36:20, Debug03:36:21 cũng0/0.

| Image | text B | data B | bss B |
| --- | ---: | ---: | ---: |
| Runtime Debug | 43976 | 12 | 8384 |
| Runtime Release | 25740 | 12 | 8392 |
| Diagnostic Debug | 40552 | 12 | 8120 |
| Diagnostic Release | 23824 | 12 | 8120 |

SHA256 final runtime ELF:

```text
Debug   328bc78461ef3f79f33a708ff6ea52b83f70096d9beba8721bdad1d41f65bf97
Release c82d3b2536ca32b48a583ead2cf1c649e645dd1dcf2da25d96eff7050e53011e
```

Offline GDB kiểm marker/layout và config trong ELF, không connect target.
Debug/Release generated flags cuối không có macro diagnostic=1; header default0.
Source inclusion qua Core và Shared mỗi symbol GL/M2/UT đúng một định nghĩa,
không duplicate/link errors. Diagnostic artifacts lưu riêng
firmware/stm32_controller/build/m3_3b/diagnostic/{Debug,Release}/.

## Memory/stack và audit

ARM ABI actual sizes: grant_link_t232 B, gl_status_t168 B,
safety_fsm_t2032 B, uart_transport_t2712 B, ge_record_t40 B,
runtime_foundation_t264 B, stm32_runtime_status_t264 B. TC timestamp dùng phần
padding của record trên ARM này; không dựa vào điều đó làm wire layout.
Không thêm safety_fsm_t bản sao ngoài live/trial M2 hiện hữu, không allocation.
BSS bảng size gồm cả linker reservation, không phải chỉ biến C.

Frame riêng .su Debug/Release: gl_poll200/224 B, drain_events240/264 B,
receive_frame96/72 B, gl_init304/72 B, ut_poll112/152 B, app_init480/32 B.
M2 sf_reset3128/1096 B và sf_init2064/32 B vẫn lớn trong Debug. Các frame có
thể lồng nhau; không cộng một vài số rồi coi là actual maximum. Linker minimum
stack1024 B giữ nguyên, không phải hard cap. Chưa đo watermark/ISR nesting.

git diff --check PASS. Task-start hash audit xác nhận không đổi IOC/clock/IRQ,
HAL, linker/startup, main/LED hoặc PROJECT_STATUS. Tests/trace/ELF/map/.su,
offline GDB và manifests lưu tests/grant_link/build/evidence/ (gitignored).

## Giới hạn và bước tiếp theo

Runtime mode0 không có peer thì **không có GRANT TX**, cả khi jumper PA2–PA3.
Host fake peer không tồn tại trong production. Có thể tự flash và kiểm startup,
guard, PA5 và timing; mode1 legacy loopback/CRC chỉ chứng minh UART pipeline.
Không gọi đó là M3.3B three-board/scheduler hardware PASS.

Cross-batch candidates chưa consume/watermark; policy phase/Hand binding và
ARM/ACK commit chưa đưa vào runtime. Raw_at reject same-ms TC là quy tắc bảo
thủ được công khai; C cần xem ordering marker/độ phân giải và atomic gate thật.
Missing peer luôn giữ TRANSPORT/GUARD, không fabricate armed state để đo200 ms
motion timeout; M2 host regression vẫn kiểm deadline đó độc lập.

Trước C: đo5 ms worst-case, stack và IRQ/PRIMASK, xử lý RX cut/commit race,
readiness/ACK policy thật, rồi mới xét mở quyền. Trước ba board: Bridge/Hand
firmware, RF peer/security, wire capture và reset/loss/recovery end-to-end.
Không triển khai C, ESP32, PWM/motor/encoder hoặc watchdog trong tác vụ này.
