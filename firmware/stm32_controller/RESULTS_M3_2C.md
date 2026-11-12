# M3.2C — Kết quả build và fault tests

Ngày thực thi: **2026-11-12**, Ubuntu. Baseline HEAD
`96f45359b5c29270c16813157ffc05e5b30c89a8`; kết quả dưới áp dụng cho working
tree M3.2C chưa commit. Không flash, không thay đổi PROJECT_STATUS.md.

## Verification levels

| Hạng mục | Evidence / kết quả |
| --- | --- |
| M3.2B normal hardware loopback | **Người dùng xác nhận** LB_PASS, 6/6, mask0x3F, TX6/6, RX173, reject/HAL errors0, SAFE_RNG |
| M3.2C code | Đã viết, kiểm tra nguồn và compile host/target |
| STM32 Debug / Release M3.2C | **BUILD PASS**, 0 errors / 0 warnings |
| M1/M2/M3.1/M3.2B regression | **HOST PASS**, thường và ASan/UBSan |
| M3.2C deterministic fault tests | **HOST PASS**, 17 scenario + 5 invocation âm, thường và ASan/UBSan |
| Flash M3.2C | **Không thực hiện** |
| M3.2C fault/recovery/ORE board | **Chưa chạy**, không có measured result |
| ESP32 / full Grant runtime / motor | Chưa xác minh trong milestone này |

Test âm có runner `UFI_FAIL` là expected; test host PASS khi phát hiện đúng,
offline/quarantine theo yêu cầu và Safety vẫn safe. Không đổi chúng thành một
báo cáo hardware PASS. Các TRACE trong log là simulation.

## Files thay đổi

| File / nhóm | Thay đổi |
| --- | --- |
| `Core/Inc/uart_transport.h`, `Core/Src/uart_transport.c` | quiesce ngoài lock, live-clock deadline sau HAL, giữ UART exclusion tới rearm |
| `Core/Inc/stm32_uart2.h`, `Core/Src/stm32_uart2.c` | debug commands/status, phân loại injection/callback, hook bounded, recovery metrics và Safety observation |
| **Mới** `Core/Inc/usart2_fault_test.h`, `Core/Src/usart2_fault_test.c` | 13-case runner portable, probe có ID riêng, repeat8, bounded phase |
| `tests/usart2/Makefile` | build/run test mới thường + sanitizer và 5 mode âm |
| `tests/usart2/test_uart_transport.c`, `test_stm32_uart2.c` | đổi assertion contract quiesce sang ngoài lock, UART IRQ chỉ bật sau arm |
| **Mới** `tests/usart2/test_uart_faults.c` | production binding/runner với fake clock/HAL, fault/replay/failure model và expected độc lập |
| `tests/usart2/README.md`, `README_M3_2B.md` | chỉ dẫn contract/test hiện tại, xác nhận M3.2B mới nhất |
| **Mới** `README_M3_2C.md`, `RESULTS_M3_2C.md` | physical procedure, Expressions, expected và evidence |

Đường Core/README/RESULTS tương đối với `firmware/stm32_controller/`. Giữ nguyên
M1/M2, M3.1 app, main/IRQ generated hooks, .ioc, project/build config, MSP,
HAL driver, pin/clock/SWD/PA5, linker/startup và PROJECT_STATUS.md. Không có
PWM/encoder/motor GPIO hoặc đường cấp quyền được thêm. Source mới được
CubeIDE tự nhận qua source entry Core, Shared link tiếp tục dùng M1/M2 gốc.

## Quyết định và lỗi được phát hiện khi test

- Nguồn M3.2B cho thấy HAL abort/init nằm trong vùng PRIMASK; **chưa có số đo**
  thời gian vùng đó. Sửa tối thiểu: mask riêng USART2 trong quiescence, mở global
  IRQ cho HAL, rồi flush/generation/rearm dưới khóa ngắn trước khi unmask UART.
  Fake HAL assert PRIMASK=0 và UART IRQ disabled trong abort/reset/init. Tick giả
  tiến trong HAL để chứng minh core dùng clock mới khi kiểm budget 10 ms.
- TC vật lý bị suppress chỉ trong ca 0A, counter synthetic riêng. Start ERROR
  tổng hợp xảy ra trước HAL. Synthetic stream fault chỉ gọi recovery request,
  không gọi giả HAL error callback hoặc tăng hal_errors.
- Firmware ca ORE chỉ ngừng RX rearm 5 ms; TXE/TC còn chạy, receiver vẫn bật.
  Không sửa SR hoặc ErrorCode để bịa ORE. Đây là test peripheral **chờ board**;
  fake HAL model trên host không chứng minh lỗi điện/ORE thật.
- Lượt host đầu phát hiện runner FAIL tự yêu cầu retry khi transport đã offline.
  Đã sửa: offline được giữ nguyên, không rearm/tái sử dụng buffer hoặc retry ngầm.
  Các lượt cuối dưới đây PASS sau sửa. Không đổi output/expected theo implementation.
- CRC/length/schema/gap theo M1 R2. Fixture chỉ HELLO; không GRANT, motion
  REPORT, epoch thật hoặc token cấp quyền. M3.1 vẫn SAFE_RNG/epoch0 trong mọi
  step host. `unexpected_packets` không được tính là probe sạch.

## Lệnh thực thi

Từ repository root, các lệnh cuối đều exit **0**:

```sh
make -C tests/protocol test sanitize > /tmp/wheelchair-m32c.SVNeUQ/m1.log 2>&1
make -C tests/control test sanitize > /tmp/wheelchair-m32c.SVNeUQ/m2.log 2>&1
make -C tests/stm32_app test sanitize > /tmp/wheelchair-m32c.SVNeUQ/m31.log 2>&1
make -C tests/usart2 test sanitize > /tmp/wheelchair-m32c.SVNeUQ/usart2.log 2>&1

/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration /tmp/wheelchair-m32c.SVNeUQ/configuration \
  -data /tmp/wheelchair-m32c.SVNeUQ/workspace \
  -import /home/kietnt/Projects/graduation-thesis-wheelchair/firmware/stm32_controller \
  -build 'STM32_GPIO_Register/.*' \
  > /tmp/wheelchair-m32c.SVNeUQ/target-build.log 2>&1
```

CubeIDE 2.2.0, ARM GCC 14.3.1; host GCC Ubuntu15.2.0. HAL checked in repo1.8.5,
callback registration=0, no DMA. Target STM32F407VET6/LQFP100, USART2 PA2/PA3
AF7, 115200 8N1, IRQ priority0/0 và HSI16 giữ nguyên. Build dùng workspace tạm
riêng; lần tái lập có thể dùng `mktemp -d` để lấy path mới cho configuration/data.
GUI: chọn project → Build Configurations → Set Active → Debug/Release → Build.

Output RESULT thật, lặp lại cùng số ở normal và sanitizer:

| Executable | Tests/scenarios | Checks | Actual |
| --- | ---: | ---: | --- |
| M1 `test_protocol` | 17 | 1344177 | PASS |
| M2 `test_control` | 24 | 19108 | PASS |
| M3.1 `test_stm32_app` | 5 | 140281 | PASS |
| M3.2B core `test_uart_transport` | 13 | 5727 | PASS |
| M3.2B binding `test_stm32_uart2` | 5 | 2534 | PASS |
| M3.2C `test_uart_faults` | 17 | 9733 | PASS |
| `--abort-fail` | 1 | 48 | PASS (expected offline/FAIL) |
| `--init-fail` | 1 | 51 | PASS (expected offline/FAIL) |
| `--abort-defer` | 1 | 111 | PASS (expected deadline/offline/FAIL) |
| `--drop-echo` | 1 | 919 | PASS (expected timeout/FAIL) |
| `--stale-probe` | 1 | 382 | PASS (expected unexpected packet/FAIL) |

Không có ASan/UBSan diagnostic trong các lượt đã chạy. Không suy ra rằng mọi
input/interrupt interleaving đều đã được chứng minh không UB.

Trích TRACE thực từ fake HAL model:

```text
TRACE case=7 PASS cycles=1 RX=1 rejected=0 START/TC/FAIL=10/9/1 recoveries=1 late=0
TRACE case=10 PASS cycles=1 RX=1 rejected=0 START/TC/FAIL=2/1/1 recoveries=1 late=1
TRACE case=11 PASS cycles=1 RX=1 rejected=0 START/TC/FAIL=2/1/1 recoveries=1 late=1
TRACE case=12 PASS cycles=8 RX=8 rejected=0 START/TC/FAIL=16/16/0 recoveries=8 late=8
TRACE case=13 PASS cycles=1 RX=1 rejected=0 START/TC/FAIL=2/2/0 recoveries=1 late=0
PASS quiesce success at 10ms goes offline; global tick progressed while HAL ran
RESULT: 17 fault scenarios passed, 0 failed, 9733 checks
```

Coverage cũ vẫn gồm tick/cursor wrap, TX9/10 ms, queue19/20, ring256/257, partial
và pending hardware, truncated/oversize/resync, buffer bất biến và late generation.
Coverage mới bổ sung wire/schema faults riêng, recovery loop/probe identity,
HAL PE/FE/NE/ORE model, cancel/guard, abort/init thất bại và quiesce deadline
khi HAL đã làm clock tiến. Expected cụ thể viết độc lập trong test, không lấy
implementation output làm oracle.

Target log:

```text
21:18:40 Build Finished. 0 errors, 0 warnings. (took 63ms)
  29832     12   7384   37228   916c STM32_GPIO_Register.elf
21:18:41 Build Finished. 0 errors, 0 warnings. (took 920ms)
21:18:42 Build Finished. 0 errors, 0 warnings. (took 60ms)
  17324     12   7392   24728   6098 STM32_GPIO_Register.elf
21:18:42 Build Finished. 0 errors, 0 warnings. (took 713ms)
```

Hai dòng size lần lượt Debug/Release. Build managed có lượt phụ do auto-build;
cả hai ELF cuối tồn tại và link thành công với các module mới.

## Bộ nhớ và source audit

`arm-none-eabi-size`, `nm -S` và `.su` của build thực:

| Config | text B | data B | bss B |
| --- | ---: | ---: | ---: |
| Debug | 29832 | 12 | 7384 |
| Release | 17324 | 12 | 7392 |

So M3.2B: Debug text +4616 B, bss +656 B; Release text +2976 B, bss +664 B
(alignment khác). `fault_test`448 B, `g_usart2_fault_status`128 B,
`g_usart2_test_diag`52 B; transport vẫn2664 B. bss từ size gồm cả vùng NOBITS
heap/stack reserve của linker, không phải chỉ biến C; không có dynamic allocation.

Frame riêng `ufi_step`416/320 B, `ufi_start`56/96 B, `port_quiesce`32/24 B,
`stm32_uart2_step`88/80 B, `ut_poll`88/128 B (Debug/Release). Không phải tổng
call chain/IRQ stack. M3.1/M2 Debug init chain khoảng3256 B theo báo cáo cũ
vẫn chưa được đo watermark; không sửa M2 hoặc linker. Cần đo stack thật.

Source audit đối chiếu HEAD giữ nguyên các file cấu hình/phần cứng và common
libraries, mỗi symbol cần thiết có một định nghĩa trong ELF. CubeIDE cập nhật
chỉ env-hash ở language.settings.xml; đã khôi phục bản gốc sau đối chiếu.
`git diff --check` với CRLF-aware whitespace config PASS. Raw logs, maps,
symbol/stack và audit snapshot lưu ở `tests/usart2/build/m3_2c/` (gitignored);
các bảng/trích output ở file này là evidence có thể review trong working tree.

## Phần cứng và giới hạn

Quy trình PA2→PA3, từng stimulus/command, exact Expressions, expected delta,
phân loại F/P/host, cancel/reset và điều kiện FAIL nằm trong
[README_M3_2C.md](README_M3_2C.md). Expected là tiêu chí kiểm tra, **chưa là
measured hardware actual**. Agent không flash, reset thiết bị hoặc commit.

Trước M3.3 còn cần board evidence cho recovery/ORE và thời gian PRIMASK/ISR,
timebase/RNG thật, stack watermark, RX atomic gate/backlog và thứ tự TX status
trước REPORT/tick của FSM. Không có ESP32/UART peer, motor, encoder hoặc
electrical fault test tổng quát nào được hoàn thành bởi host suite này.
