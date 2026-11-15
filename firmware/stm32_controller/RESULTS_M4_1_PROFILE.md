# M4.1 DEBUG 4 — Kết quả source/build/host

Ngày client: 14/11/2026. Thực hiện instrumentation, không functional fix.
**Không flash và không đo hardware trong lượt này.** Evidence của người dùng
(Test A/B) là đầu vào điều tra, không phải kết quả của firmware mới.

Hướng dẫn ranh giới đo, Expressions và reset sạch:
[DEBUG_M4_1_FIRST_DEADLINE.md](DEBUG_M4_1_FIRST_DEADLINE.md).

## Files của lượt này

Tạo mới:
- `Core/Inc/uart_profile.h`, `Core/Src/uart_profile.c`.
- `DEBUG_M4_1_FIRST_DEADLINE.md`, `RESULTS_M4_1_PROFILE.md`.
- `../../tests/uart_profile/Makefile`.
- `../../tests/uart_profile/fake_hal/stm32f4xx_hal.h`.
- `../../tests/uart_profile/test_uart_profile.c`.

Sửa:
- `Core/Src/main.c`: USER CODE hooks quanh Cube USART2 init; giữ CRLF.
- `Core/Src/stm32_uart2.c`: step/publish/IRQ, arm, quiesce, abort/init hooks.
- `Core/Src/uart_transport.c`: UT/recovery begin/end, không sửa quyết định recovery.
- `Core/Src/grant_link.c`: GL/prepare/commit, HELLO accepted hook; giữ patch cũ.
- `Core/Src/stm32_runtime.c`: chốt previous UART cùng first_deadline_work,
  lifecycle stage và copy exact legacy outer sample.
- `../../tests/runtime/Makefile`, `fake_hal/stm32f4xx_hal.h`,
  `test_stm32_runtime.c`: production runtime freeze integration test profile1.
- `../../tests/usart2/Makefile`, `fake_hal/stm32f4xx_hal.h`,
  `test_stm32_uart2.c`: actual binding/GL hooks profile1 + fake HAL.

Các path tests tính tương đối từ `firmware/stm32_controller/`.
Không sửa PROJECT_STATUS.md, M1/M2, ESP32, `.ioc`, HAL, startup, linker, clock,
GPIO, priorities, motor hoặc rx_commit. `.cproject` và language.settings bị
headless tạo metadata; đã so XML và phục hồi đúng bytes snapshot đầu lượt,
không checkout/revert patch người dùng. Những file ESP32, tests/bridge và patch
recovery-storm có từ đầu lượt không tính là code tạo mới ở lượt này.

## Actual target builds

Dùng project STM32_GPIO_Register hiện có; STM32F407VET6, HAL1.8.5; CubeIDE2.2.0,
ARM GCC14.3.1. GNU11, Cortex-M4 hard-float FPv4, Wall/fstack-usage; Debug O0/g3,
Release Os. Mỗi configuration compile/link **0 errors, 0 warnings**.

| Configuration | Runtime mode | Profile | text | data | bss |
| --- | ---: | ---: | ---: | ---: | ---: |
| Debug runtime thường | 0 | 0 | 51744 | 12 | 8616 |
| Release runtime thường | 0 | 0 | 29632 | 12 | 8624 |
| Debug UART diagnostic regression | 1 | 0 | 48224 | 12 | 8352 |
| Release UART diagnostic regression | 1 | 0 | 27648 | 12 | 8352 |
| Debug first-deadline profiler | 0 | 1 | 55620 | 1048 | 8768 |
| Release first-deadline profiler | 0 | 1 | 32496 | 1048 | 8768 |

Các lệnh đã chạy từ repository root (final mode runtime0/profile0):

```sh
/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration /tmp/wheelchair-profile.zh17wn6k/configuration \
  -data /tmp/wheelchair-profile.zh17wn6k/workspace \
  -import /home/kietnt/Projects/graduation-thesis-wheelchair/firmware/stm32_controller \
  -D STM32_UART_PROFILE=1 -cleanBuild 'STM32_GPIO_Register/.*' \
  > /tmp/wheelchair-profile.zh17wn6k/target-profile.log 2>&1

/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration /tmp/wheelchair-profile.zh17wn6k/configuration \
  -data /tmp/wheelchair-profile.zh17wn6k/workspace \
  -D STM32_UART_DIAGNOSTIC_MODE=1 -cleanBuild 'STM32_GPIO_Register/.*' \
  > /tmp/wheelchair-profile.zh17wn6k/target-diag.log 2>&1

/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration /tmp/wheelchair-profile.zh17wn6k/configuration \
  -data /tmp/wheelchair-profile.zh17wn6k/workspace \
  -cleanBuild 'STM32_GPIO_Register/.*' \
  > /tmp/wheelchair-profile.zh17wn6k/target-runtime.log 2>&1
```

Headless `-D` override tạm thời; không persist macro. Clean khi đổi macro để
tránh stale object. Sau tối ưu storage của profiler, profile1 được clean-build
lại, host profile/binding/runtime re-run; runtime0 được clean-build cuối.
Diagnostic mode1/profile0 không phụ thuộc code profiler nằm trong `#if 1`.

Đã lấy binary toàn bộ flash-load image bằng `arm-none-eabi-objcopy -O binary`
và so với Debug/Release ELF snapshot trước task: **cả hai giống từng byte**
khi profile0. `arm-none-eabi-nm` cũng xác nhận không còn `g_uart_profile` hay
`up_*` function ở ELF mặc định. Full ELF SHA có thể khác do debug metadata.
Đây là bằng chứng software/build về switch off, không chứng minh runtime board.

Profile1: `g_uart_profile` 1032 bytes, hai UART bank và frozen UART trong struct;
private storage tăng thêm tổng RAM khoảng1188 B Debug /1180 B Release so với
runtime0. Không heap. Dùng static const zero bank để tránh automatic temporary
196 B ở Debug. `.su` của profiler: `up_uart_begin`40 B (cả hai),
`up_uart_end`56 B; `up_freeze`72 B Debug /48 B Release; firstFE hook48 B Debug
/16 B Release. Đây là **per-function static compiler frames**, không phải tổng
call-chain/ISR nesting hay runtime watermark. Linker stack reserve0x400 không
phải giới hạn watermark đã đo. Chưa chứng minh stack high-water hoặc ARM WCET.

## Actual host regression và ASan/UBSan

```sh
make -C tests/protocol test sanitize
make -C tests/control test sanitize
make -C tests/stm32_app test sanitize
make -C tests/usart2 test sanitize
make -C tests/runtime test sanitize
make -C tests/grant_link test sanitize
make -C tests/rx_commit test sanitize
make -C tests/bridge test sanitize
make -C tests/uart_profile test sanitize
```

Tất cả exit0. GCC15.2.0; Wall/Wextra/Wpedantic/Wconversion/Wshadow/Werror,
normal O2, sanitizer O1, address+undefined, fno-sanitize-recover=all,
ASAN_OPTIONS=detect_leaks=0:halt_on_error=1, UBSAN_OPTIONS=halt_on_error=1.
Không sanitizer report trong các case đã chạy. Không suy thành proof mọi input.

| Actual RESULT — mỗi normal và sanitizer | PASS | Checks |
| --- | ---: | ---: |
| M1 | 17 | 1344177 |
| M2 | 24 | 19108 |
| M3.1 app | 5 | 150304 |
| UART transport | 13 | 5784 |
| HAL binding | 5 | 2534 |
| HAL/runtime routing profile0 | 1 | 2635 |
| UART fault scenarios | 17 | 9733 |
| UART negative abort/init/defer/drop/stale + isolation | 6 | 48/51/111/919/382/18 |
| Runtime core | 14 | 51489 |
| Runtime platform profile0 | 9 | 31/11/9/9/15/51/27/42/13 |
| Grant Link recovery patch regression | 21 | 52807 |
| Atomic RX | 27 | 9484 |
| Bridge core | 19 | 380 |
| Bridge/STM32 host integration | 3 | 28720 |
| **Profiler isolated new** | **8** | **48** |
| **Runtime first-deadline integration profile1 new** | **1** | **35** |
| **Actual HAL-binding/GL hooks profile1** | **1** | **2646** |

Raw profiler output (normal và sanitizer giống nhau):

```text
RESULT: profile accounting PASS, 13 checks (synthetic cycles, NOT ARM WCET)
RESULT: profile fe PASS, 6 checks (synthetic cycles, NOT ARM WCET)
RESULT: profile recovery PASS, 9 checks (synthetic cycles, NOT ARM WCET)
RESULT: profile offline PASS, 4 checks (synthetic cycles, NOT ARM WCET)
RESULT: profile lifecycle PASS, 6 checks (synthetic cycles, NOT ARM WCET)
RESULT: profile wrap PASS, 3 checks (synthetic cycles, NOT ARM WCET)
RESULT: profile invalid PASS, 4 checks (synthetic cycles, NOT ARM WCET)
RESULT: profile empty PASS, 3 checks (synthetic cycles, NOT ARM WCET)
RESULT: 1 platform profile-deadline passed, 0 failed, 35 checks (fake cycles)
RESULT: 1 M3.3B HAL/runtime routing scenario passed, 0 failed, 2646 checks
```

Expected cycles là input/expected literal độc lập: UART85555, GL70000, UT50000,
IRQ200, publish10000, GL outsideUT20000, other5555. Kiểm bank reuse/freeze,
firstFE registers không DR, BUSY→success và offline, first arm khác first ready,
DWT/tick wrap, invalid samples/bounded retry, deadline trước event sau đó.
Runtime test gọi nhánh `stm32_runtime_step` thật để freeze, kiểm epoch invalid0 và
hard inhibit khi fault. Binding test chạy callback/UT/GL thực với fake HAL, kiểm
HELLO accepted + FE trước fake reset + first recovery/rearm và đúng span calls.
Fake UART struct cố ý không có DR; profiler stub cũng không có mask APIs.
Không mô phỏng toàn ST HAL, analog FE, ARM instruction latency hoặc điện trên dây.

## Chưa xác minh / hành động tiếp

Chưa đo hardware với profile1, chưa biết slow span hay ISR nào gây78k–90k cycles.
Chưa có cơ sở sửa functional path hoặc đổ lỗi physical UART/debugger. Overhead
cycles, peripheral-level FE và startup event order phải lấy lại theo quy trình
trong Debug guide. Giữ cấu hình mặc định profile0 sau task. Người dùng cần tự
build profile1/runtime0, flash đúng ELF, chạy baseline PA2–PA3 rồi one-way A/B
với reset sạch, thu frozen records; không chạy motion hoặc M4.2.

Không flash/commit/push, không sửa PROJECT_STATUS.md, không hardware PASS mới.

## ELF và evidence lưu cục bộ

Raw build/host logs, map, profiler `.su` và ELF của từng mode được giữ trong
`build/m4_1_profile/` (ignored build artifacts, không phải source tạo mới).
[Target evidence](build/m4_1_profile/target-evidence.txt),
[profile build log](build/m4_1_profile/target-profile.log),
[runtime build log](build/m4_1_profile/target-runtime.log),
[diagnostic build log](build/m4_1_profile/target-diag.log).
SHA256 lấy từ ELF thực, không suy từ source/build tag:

```text
profile Debug: 1c905806e1be68cf972bf463ce725920a623a21cb00b0311cfd943565069013a
profile Release: ed7ca52078de80dbc72f38ca0b2ddf43f4e57db004c57e25fd9b03fe68ace73d
diag Debug: ef2eb4cb304d42e74f953cd7ce298c0844719f39c2ca0b054c276ad6105f9f5e
diag Release: c030c291062f742ecc30b466535bc637b0e8b233b6220f44bdf212ed9cdb66aa
runtime Debug: 2bd6dbe7596daef3b7e1ac21ad506ff3ac4bbc4f12fa6e6b803c32a992af4ef4
runtime Release: 0148ea241156fe6751b7c8e0aa023e8dfe6a2fef87b04eef8801c06ebe448e98
```
