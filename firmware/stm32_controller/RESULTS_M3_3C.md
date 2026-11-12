# M3.3C — Kết quả hoàn tất và audit Atomic RX commit

Ngày chạy: 13/11/2026, Ubuntu26.04. Base commit:
`36aaff5938bd8f2f4a06c8de6acc250a603119bc`, cộng working tree M3.3C đang có.
Tiếp tục implementation hiện hữu; không restart/revert hoặc đổi kiến trúc M1/M2.

**SOURCE/HOST VERIFIED; TARGET BUILD VERIFIED; M3.3C HARDWARE NOT VERIFIED.**
Không flash, commit/push, sửa PROJECT_STATUS.md, .ioc, PLL, UART pins, IRQ
priority, linker/startup, deadline5 ms hoặc thêm ESP32/motor firmware.
M3.3B safe-start và các milestone trước là evidence người dùng; không phải
phép đo mới của bản C. PROJECT_STATUS vẫn giữ nguyên nội dung người dùng.

## 1. Files trong working tree

Toàn bộ delta M3.3C so với base: 26 file modified và8 file mới. Danh sách này
bao gồm phần đã tồn tại trước lượt continuation, không nhận là đều viết mới.

Modified:

```text
firmware/common/control/safety_fsm.c
firmware/common/control/safety_fsm.h
firmware/stm32_controller/Core/Inc/grant_link.h
firmware/stm32_controller/Core/Inc/runtime_foundation.h
firmware/stm32_controller/Core/Inc/stm32_app.h
firmware/stm32_controller/Core/Inc/stm32_runtime.h
firmware/stm32_controller/Core/Inc/uart_transport.h
firmware/stm32_controller/Core/Src/grant_link.c
firmware/stm32_controller/Core/Src/runtime_foundation.c
firmware/stm32_controller/Core/Src/stm32_app.c
firmware/stm32_controller/Core/Src/stm32_runtime.c
firmware/stm32_controller/Core/Src/stm32_uart2.c
firmware/stm32_controller/Core/Src/uart_transport.c
firmware/stm32_controller/README_M3_3B.md
tests/grant_link/Makefile
tests/grant_link/README.md
tests/grant_link/test_grant_link.c
tests/runtime/Makefile
tests/runtime/README.md
tests/runtime/fake_hal/stm32f4xx_hal.h
tests/runtime/test_runtime.c
tests/runtime/test_stm32_runtime.c
tests/stm32_app/Makefile
tests/stm32_app/test_stm32_app.c
tests/usart2/Makefile
tests/usart2/test_stm32_uart2.c
```

New:

```text
firmware/stm32_controller/Core/Inc/rx_commit.h
firmware/stm32_controller/Core/Src/rx_commit.c
firmware/stm32_controller/README_M3_3C.md
firmware/stm32_controller/RESULTS_M3_3C.md
tests/rx_commit/Makefile
tests/rx_commit/README.md
tests/rx_commit/test_rx_commit.c
tests/usart2/fake_runtime_clock.c
```

Riêng continuation này sửa6 file đã có: comment trong
`Core/Inc/runtime_foundation.h`, `README_M3_3C.md`,
`tests/rx_commit/{test_rx_commit.c,README.md}` và
`tests/grant_link/{test_grant_link.c,README.md}`; tạo report này.
Không sửa thuật toán production `.c` trong continuation vì audit chưa chứng
minh lỗi cần sửa. Bổ sung3 ca regression độc lập và làm rõ diagnostics.
Liên kết README tới report bị thiếu đã được hoàn tất.

Headless IDE tự ghi compiler env-hash và một assembler definedsymbols option
rỗng. Sau khi so sánh XML xác nhận chỉ có metadata đó, `.cproject` và
`.settings/language.settings.xml` được trả đúng byte snapshot đầu continuation.
Không đổi source inclusion hoặc settings người dùng. Shared M1/M2 vẫn được
build qua linked folder `Shared`; RC nằm trong Core/Src, không nhân bản source.

## 2. Kết luận audit safety

| Điểm kiểm | Kết luận source/host |
| --- | --- |
| Ownership | Main duy nhất sửa M2; ISR chỉ collect RX/timestamp hoặc TX/error event. IT, không DMA. Không dùng volatile thay lock/barrier. |
| C0 và C1 | Cut lúc prepare là provisional. Điểm chốt C1 là final valid clock observation được bracket bởi UART pending checks trong ut_commit_gate. Publish bank selector vẫn trong PRIMASK. |
| Pending | Đọc SR RXNE/ORE/FE/NE/PE, NVIC USART2 pending và in_uart_irq; không đọc DR. Trong mask ISR/HAL không thể clear pending phần cứng. RX head/tail/cursor, generation/recovery, parser partial/discard và TX event queue đều phải sạch/khớp. |
| Clock | Private runtime state/config/DWT phải hợp lệ, không có time fault, Safety interval không vượt5 ms. SysTick pending trả RETRY; regression hoặc prepared budget hết hạn bị từ chối. Callback clock được gọi trước và sau validate, now phải nhất quán. |
| PRIMASK | Save/disable/DMB và DMB/restore key hiện hữu. Key khác0 từ chối CONTEXT; cancel lease O(1), không sf_tick/abort policy dưới mask cũ. |
| Trial stale | Validate kiểm prepared/revision/fault/cut/budget, publish kiểm lease cùng now/revision/fault. Reset/STOP/fault/recovery hủy hoặc làm lease lỗi; không dùng trial cũ. |
| Bank swap | Dùng đúng hai core live/trial đã có, selector32 bit. Mọi access integration dùng sf_current; không giữ pointer core qua commit. Legacy M2 copy mode giữ nguyên. |
| Vùng masked | Không copy368 B core, loop Grant, parser, sf_tick, HAL, allocation, log hoặc motor/history work. Disassembly Debug xác nhận validate chỉ gọi cut_clean; publish chỉ gọi clear_candidates. Callback clock/port vẫn thuộc phạm vi audit và cần đo ARM. |
| Unlock→finish | Event sau C1 thuộc cut mới, kể cả cùng HAL tick. sf_commit_finish đọc current bank và idempotent; hard inhibit luôn giữ output/history0. GL drain/health sau unlock trước offer mới. |
| STOP | Trước prepare/cả hai wire orders: hạn chế thắng REPORT. Sau prepare/trước C1: revision hoặc pending/cursor chặn commit. Sau C1: xử lý cut tiếp; không rollback một transaction đã đúng tại C1. |
| Recovery | Quiescence certificate tăng recoveries rồi M2 revoke session/epoch trước nhận cut mới. Sticky history không clear; chỉ clear active stream condition đã repair. UART ready không clear TRANSPORT/GUARD, không chứng minh peer sẵn sàng hoặc session được authorize. |

Prepare tính budget nhỏ nhất của Grant TTL80, old/trial armed freshness200,
WAIT_ARM neutral200, ACK neutral80, TX drain10, CREATED20 và backlog10 theo M2.
Trial mới không refresh authority đã hết hạn cũ. Policy/loop/copy nằm ngoài lock.

Không phát hiện bug production mới đã chứng minh trong audit này. Các trường
hợp dễ hiểu sai đã được kiểm bằng ca mới, không thay deadline hoặc nới fail-safe:

- `error_immediately_after_unlock`: harness được authorize nội bộ để MOVING;
  ISR error đúng khi mở PRIMASK sau C1, trước finish. Transaction có thể accepted,
  nhưng backend/history vẫn0; main nhận fault rồi latch/revoke authority.
- `finish_after_restrictive_event`: validate/publish swap bank không ghi motor;
  ESTOP trước finish buộc đọc bank đã hạn chế, không replay trial; finish lần2
  không tạo write mới.
- `post_unlock_fault_health`: chạy GL production với UART giả, fault ngay trên
  unlock được health xử lý trước offer. Repair giữ counters/latch/GUARD/TRANSPORT;
  cần HELLO mới, ready riêng không đủ để tiếp tục session.

`accepted` đếm transaction hợp lệ tại C1, không đồng nghĩa accepted RUN hoặc
link vẫn khỏe sau đó. `transport_races` chỉ đếm gate STREAM/GENERATION rejects;
error sau C1 cần đối chiếu hal_errors, faults_latched và recovery_sessions.

### Nghĩa diagnostics

Trong implementation C đã có, `runtime.motor_disabled` bỏ điều kiện armed0:
nay chỉ báo backend mock disabled và hai setpoint0. Continuation ghi rõ nghĩa
này trong header/README, không thay logic. Không dùng field đó để kết luận
FSM unarmed hoặc đã đo power GPIO. Các chỉ báo riêng đã hiện hữu:

| Expression | Nghĩa |
| --- | --- |
| g_stm32_runtime_status.runtime.motor_disabled | Logical backend output disabled/zero |
| g_stm32_app_status.armed; .state; .decision_motion_permit | Armed freshness, state và quyết định nội bộ |
| g_stm32_app_status.motor_output_inhibited | Hard one-way inhibit, giữ qua sf_reset |
| g_stm32_grant_status.no_motion_guard; g_stm32_app_status.active_faults | Integration policy và active faults |

Safe-start assertions vẫn yêu cầu đồng thời FAULT_LATCHED, armed0, decision0,
mask36, inhibit1 và output0. Mọi M2 apply output AND với !output_inhibited;
không có API/diagnostic command gỡ inhibit. Harness authorized mock có thể
MOVING nội bộ nhưng output/history vẫn0; runtime thật giữ TRANSPORT|GUARD.

## 3. Build STM32 đã chạy

CubeIDE2.2.0; CubeF4V1.28.3/HAL1.8.5 từ source thực;
STM32F407VETx/LQFP100 tương ứng board F407VET6 đã xác nhận.
ARM GCC output:

```text
arm-none-eabi-gcc (GNU Tools for STM32 14.3.rel1.20251027-0700) 14.3.1 20250623
```

Exact commands, từ repository root (workspace/configuration tạm của lượt chạy):

```sh
/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration /tmp/wheelchair-m33c-audit.2fmmq4v8/configuration \
  -data /tmp/wheelchair-m33c-audit.2fmmq4v8/workspace \
  -import /home/kietnt/Projects/graduation-thesis-wheelchair/firmware/stm32_controller \
  -D STM32_UART_DIAGNOSTIC_MODE=1 -cleanBuild 'STM32_GPIO_Register/.*' \
  > /tmp/wheelchair-m33c-audit.2fmmq4v8/target-diag.log 2>&1

/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration /tmp/wheelchair-m33c-audit.2fmmq4v8/configuration \
  -data /tmp/wheelchair-m33c-audit.2fmmq4v8/workspace \
  -cleanBuild 'STM32_GPIO_Register/.*' \
  > /tmp/wheelchair-m33c-audit.2fmmq4v8/target-runtime.log 2>&1
```

Clean khi đổi macro mode để tránh object mode cũ; không lặp clean cùng mode.
Runtime build cuối cùng. Header default `STM32_UART_DIAGNOSTIC_MODE=0`;
Debug/Release compiler commands cuối không có define mode1. Các option thực:
`-mcpu=cortex-m4 -std=gnu11 -Wall -fstack-usage -mfpu=fpv4-sp-d16
-mfloat-abi=hard -mthumb --specs=nano.specs`; Debug `-O0 -g3`, Release `-Os`.

| Configuration | Kết quả thực | text | data | bss |
| --- | --- | ---: | ---: | ---: |
| Debug runtime0 | 0 errors, 0 warnings | 51536 | 12 | 8608 |
| Release runtime0 | 0 errors, 0 warnings | 29488 | 12 | 8616 |
| Debug diagnostic1 | 0 errors, 0 warnings | 48016 | 12 | 8344 |
| Release diagnostic1 | 0 errors, 0 warnings | 27504 | 12 | 8344 |

Không có duplicate symbol/link error. Text/data/bss là GNU size, không là
runtime stack watermark; bss bao gồm vùng heap/stack reservation của linker.
Linker min stack0x400 là phần reservation, không hard cap SP.

SHA256 ELF lấy độc lập sau build này:

```text
runtime Debug   95e8b71f6f1096a0d9622a66f8de939283ec59efef3dfff82b8f89bffa103f95
runtime Release 1e9189b412df6f20fb3c37333e71345e7c01e66931fd25ba28372d6cb0daa053
diag Debug      45af90c0d8dfcdb0d33a17d8b924cc152cc2e598d1b2e73403fad11c04e15d46
diag Release    9b0033f58bda376089a4ec54b59643ad3bad1a57f0a22be3c161e96abfcc4f2d
```

Offline GDB `-nx -nh -batch`, chỉ mở Debug ELF, không connect target:
`x/s g_stm32_runtime_build_tag` trả `M3.3C_ATOMIC_INHIBIT_V1`.
Đây là xác nhận local ELF, chưa chứng minh ELF trong flash board.
Không kỳ vọng hash giống nếu IDE/toolchain/path/debug metadata khác.

## 4. Host regressions và sanitizer đã chạy

Host GCC: `gcc (Ubuntu 15.2.0-16ubuntu1) 15.2.0`.
Exact commands từ repo root:

```sh
make -C tests/protocol test sanitize
make -C tests/control test sanitize
make -C tests/stm32_app test sanitize
make -C tests/usart2 test sanitize
make -C tests/runtime test sanitize
make -C tests/grant_link test sanitize
make -C tests/rx_commit test sanitize
git diff --check
```

Mỗi suite chạy normal rồi ASan/UBSan, cùng expected oracle và cùng số checks.
Tất cả exit0; `git diff --check` sạch. New runner strict C11/Werror,
`-fsanitize=address,undefined -fno-sanitize-recover=all`,
`ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1`.
Không có sanitizer diagnostic trong các ca đã chạy; không suy thành proof
cho mọi input hoặc concurrency ARM.

| Actual RESULT (mỗi normal và sanitizer) | PASS | FAIL | Checks |
| --- | ---: | ---: | ---: |
| M1 protocol | 17 | 0 | 1344177 |
| M2 control | 24 | 0 | 19108 |
| M3.1 app | 5 | 0 | 150304 |
| USART transport | 13 | 0 | 5784 |
| USART actual binding, fake HAL | 5 | 0 | 2534 |
| M3.3B HAL/runtime routing, fake HAL | 1 | 0 | 2635 |
| USART fault injection | 17 | 0 | 9733 |
| Negative abort-fail / init-fail / abort-defer / drop-echo / stale-probe | 5 | 0 | 48 / 51 / 111 / 919 / 382 |
| Runtime/UART isolation | 1 | 0 | 18 |
| Runtime core | 14 | 0 | 51489 |
| Runtime platform mode0: ok/init/pll/tick/seed/timeout/fatal/deadline | 8 | 0 | 30 / 10 / 8 / 8 / 14 / 50 / 26 / 41 |
| Runtime platform diagnostic1 | 1 | 0 | 12 |
| Grant Link | 18 | 0 | 36873 |
| Atomic RX | 27 | 0 | 9484 |

Các dòng cuối liên quan trực tiếp tới continuation, nguyên văn output:

```text
RESULT: 18 grant-link tests passed, 0 failed, 36873 checks
RESULT: 27 atomic RX tests passed, 0 failed, 9484 checks
```

Coverage giữ TTL79/80, timeout199/200, tick/sequence wrap, raw timestamp quanh
TC, STOP ba vị trí, overflow/error/pending/queued TC, nested mask, clock retry/
fault, recovery/reset/replay, ACK/re-arm, invalid continuous traffic/backlog.
Expected constants/timing fixtures không lấy từ output implementation.

## 5. Memory, stack và timing evidence

Offline sizeof từ ARM Debug ELF (byte): safety_fsm2056, sf_core368,
rx_commit36, rc_status72, grant_link344, gl_status240, uart_transport2720,
stm32_app_status64, runtime_foundation264, stm32_runtime_status264.
Không thêm core FSM thứ3; selector/validation metadata nằm trong M2 context.

Compiler `.su` actual, **individual static frame**, không là call-chain sum:

| Function | Debug | Release |
| --- | ---: | ---: |
| sf_reset | 3152 | 1104 |
| sf_prepare | 40 | 88 |
| sf_commit_validate | 24 | 12 |
| sf_commit_publish | 24 | 16 |
| rc_prepare | 96 | 112 |
| rc_commit | 88 | 72 |
| RC validate callback | 72 | 80 |
| ut_commit_gate | 72 | 56 |
| stm32_app_init | 672 | 32 |

`sf_reset` có frame lớn do giữ mock motor/history khi reset; không chạy trong
atomic gate. Tổng call-chain, interrupt stacking, stack/heap collision margin
và **runtime watermark: NOT MEASURED**. Không đổi linker stack để che rủi ro.

**ARM maximum PRIMASK duration/WCET: NOT MEASURED.** Fake host body6/bracket10
cycles chỉ là oracle model lock/clock/unlock, không là ARM cycles hoặc µs.
`body_cycles` bỏ overhead lock/unlock; `bracket_cycles` bao quanh mask, có thể
gồm IRQ sau unlock. Chỉ dùng max khi timing_valid. Sample clock lỗi/retry không
chứng minh bound. UART byte86,8 µs ở115200 và deadline5 ms chưa có margin đo.
Khoảng Safety7 ms trước đây vẫn chưa có nguyên nhân xác nhận.

Logs đầy đủ của lượt continuation được lưu local trong ignored
`tests/rx_commit/build/evidence/audit/`: bảy host logs, hai target logs,
offline ELF/disassembly/size, hash/source continuation audit và file lists.
ELF/maps bốn mode và runtime `.su` ở ignored
`firmware/stm32_controller/build/m3_3c_audit/`. Đây là build artifacts local,
không được commit. Report giữ kết quả chính nếu artifacts bị clean.

## 6. Bước kiểm tra board tiếp theo — người dùng tự thực hiện

1. Chọn **Debug runtime0** trong CubeIDE hiện hữu. Bỏ define mode1, Build;
   nếu vừa đổi mode thì Clean/Build. Kiểm C/C++ Application trỏ đúng
   `Debug/STM32_GPIO_Register.elf`; kiểm tag C. Release phải đổi cả Build
   Configuration và Application ELF. Không flash ELF diagnostic để test gate.
2. Không motor/encoder/ESP32, giữ nguồn/ST-LINK/PA5 baseline; không tự gán hoặc
   nối chân mới. PA2→PA3 chỉ dùng khi chủ động chạy legacy diagnostic; jumper
   không tạo peer hay positive atomic commit ở mode0. Ghi rõ wiring/PA3 noise.
3. Người dùng tự Download/flash, Reset thật. Tắt breakpoint/watchpoint, SWV và
   continuous/live peripheral refresh; không đọc RNG->DR. Resume liên tục2–3 s
   rồi Halt và đọc Expressions dưới đây. Không đánh giá realtime bằng single
   step hoặc Resume sau một halt dài mà không reset.
4. Xác minh source/flash bằng GDB Console: `info files`,
   `compare-sections .isr_vector`, `compare-sections .text`,
   `compare-sections .rodata`, `x/s g_stm32_runtime_build_tag`. Chỉ người dùng
   thực hiện khi đã connect debugger; không compare .data RAM. Backend không
   hỗ trợ thì ghi flash/source consistency NOT VERIFIED.
5. Root `publish_seq` phải bằng nhau/chẵn trước/sau read. App/grant/UART structs
   publish ngoài lock, không là một atomic snapshot chung; nếu Halt giữa copy,
   đọc tại completed main boundary sau reset/run khác. Không ghi RAM status để
   xóa fault, giả HELLO/seed hoặc mở inhibit. Lưu actual values/ELF hash/debugger
   state/time chạy; lặp reset có chủ ý.

| Exact STM32CubeIDE Expressions | Expected no-Bridge, RX sạch |
| --- | --- |
| g_stm32_runtime_status.mode | 0 |
| g_stm32_runtime_status.version | 2 |
| g_stm32_runtime_status.build_tag | M3.3C_ATOMIC_INHIBIT_V1 |
| g_stm32_runtime_status.publish_seq | chẵn, snapshot ổn định |
| g_stm32_runtime_status.runtime.rng_init | RT_OK |
| g_stm32_runtime_status.runtime.epoch_result | RT_OK |
| g_stm32_runtime_status.runtime.words_read | 3 |
| g_stm32_runtime_status.runtime.seed_material | khác0, ghi actual, không gán expected seed giả |
| g_stm32_runtime_status.runtime.active_epoch | khác0 nếu không time/RNG fault; lỗi phải invalidate về0 |
| g_stm32_app_status.version | 2 |
| g_stm32_app_status.state | SF_FAULT_LATCHED (5) |
| g_stm32_app_status.active_faults | TRANSPORT4 \| GUARD32 =36 khi không lỗi khác |
| g_stm32_app_status.armed | 0 |
| g_stm32_app_status.decision_motion_permit | 0 |
| g_stm32_app_status.motor_output_inhibited | 1 |
| g_stm32_app_status.motor_enabled | 0 |
| g_stm32_app_status.left_setpoint | 0 |
| g_stm32_app_status.right_setpoint | 0 |
| g_stm32_runtime_status.runtime.motor_disabled | 1 |
| g_stm32_grant_status.no_motion_guard | 1 |
| g_stm32_grant_status.hello_seen | 0 |
| g_stm32_grant_status.offers | 0 |
| g_stm32_grant_status.starts | 0 |
| g_stm32_grant_status.completions | 0 |
| g_stm32_grant_status.commit.attempts | 0 nếu chưa có RX/partial/fault |
| g_stm32_grant_status.commit.accepted | 0 nếu chưa có RX/partial/fault |
| g_stm32_grant_status.commit.rejected | 0 nếu chưa có RX/partial/fault |
| g_stm32_grant_status.commit.output_inhibited | 1 sau service |
| g_stm32_grant_status.commit.state | 5 sau service |
| g_stm32_grant_status.commit.fault_mask | 36 sau service |
| g_stm32_grant_status.commit.max_body_cycles | ghi actual;0/no attempts là chưa đo |
| g_stm32_grant_status.commit.max_bracket_cycles | ghi actual;0/no attempts là chưa đo |
| g_stm32_grant_status.commit.timing_valid | ghi actual cùng decision_ms/reason |
| g_stm32_runtime_status.runtime.max_safety_ms | mục tiêu <=5 khi chạy liên tục, ghi actual |
| g_stm32_runtime_status.runtime.missed_deadlines | mục tiêu0; khác0 phải điều tra |
| g_stm32_runtime_status.runtime.time_faults | mục tiêu0; khác0 phải giữ fail-safe |
| g_stm32_runtime_status.runtime.first_deadline | capture nếu lỗi; không clear để che delay |
| g_stm32_runtime_status.first_deadline_work | capture UART/poll metrics nếu lỗi |
| g_usart2_status | ghi RX/generation/error/recovery thực tế |

Nếu có timing fault: kỳ vọng epoch0, output vẫn0, latch thêm TIMEBASE; đây là
fail-safe behavior, không gọi lượt đó timing PASS. Debugger attached riêng
không xác định nguyên nhân. Giữ first fault/counters và so ELF trước khi kết luận.

Diagnostic UART riêng (không verify gate): build mode1, người dùng tự flash,
PA2→PA3, ghi `g_usart2_loopback_command=0x4c423232`, Resume, expected LB_PASS,
6 frames/mask0x3F; CRC command `g_usart2_fault_command=0x46490001` theo M3.2C.
Mode1 giữ SAFE_RNG/epoch0 và không attach runtime RC. Sau đó build/flash lại
runtime0. Các expected này là procedure, **chưa được đo lại trên board bản C**.

## 7. Giới hạn và điểm dừng

M3.3C hoàn tất source/host trong scope. Chưa có peer thật nên chưa positive
atomic-commit hardware verification, STM32↔ESP32 Grant/Report/STOP hoặc end-to-end
ACK/re-arm. Host authorized mock không thay cho RF identity/physical UART test.
Readiness/ACK thật chưa tích hợp; TRANSPORT/GUARD và hard inhibit phải giữ.

Cần đo mask duration/IRQ latency/5 ms worst-case dưới tải, xử lý nguy cơ7 ms,
đo runtime stack watermark trước bước integration tiếp theo. NMI/driver/DMA
mới hoặc ISR đọc M2 cần audit ownership lại. Không có kết luận physical motor
safety/interlock từ build, host simulation hoặc safe-start RAM. Dừng tại đây;
không triển khai M3.3D hoặc ESP32 Bridge trong lượt này.
