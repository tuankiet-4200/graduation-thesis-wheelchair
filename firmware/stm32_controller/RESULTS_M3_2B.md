# M3.2B — Kết quả thực thi

Ngày chạy: **2026-11-12**, Ubuntu, workspace
`/home/kietnt/Projects/graduation-thesis-wheelchair`.
Baseline HEAD trước sửa: `2656c2183bbd3b65b1fbce7fc679aba99918baed`.
Kết quả áp dụng cho working tree M3.2B; không tạo commit và không flash.

## Mức xác minh

| Hạng mục | Actual |
| --- | --- |
| Adapter/core/loopback code | Đã viết, compile trong target và host |
| STM32 Debug + Release | **PASS**, compile/link thực bằng CubeIDE hiện có, 0 errors / 0 warnings |
| M1/M2/M3.1 host regression | **PASS** thường + ASan/UBSan |
| Adapter fake-port / fake-HAL host tests | **PASS** thường + ASan/UBSan |
| Flash firmware M3.2B | **Chưa thực hiện** |
| Physical PA2 → PA3 loopback | **Chưa thực hiện**, chưa có đo/ảnh Expressions board |
| UART errors/abort/reset/TC timing trên STM32 | **Chưa xác minh phần cứng** |
| ESP32 UART / ESP-NOW / tích hợp Grant thật | **Chưa thực hiện** |
| Motor/encoder | Chưa tích hợp, không có kết quả hardware |

M3.1 đã hardware verified và M3.2A đã build/commit theo xác nhận người dùng;
đó không phải bằng chứng hardware cho thay đổi M3.2B. `PROJECT_STATUS.md` còn
ghi bước kế tiếp M1; đã giữ nguyên, ưu tiên xác nhận mới nhất của người dùng.

## Files tạo/sửa

Tạo:

- `Core/Inc/uart_transport.h`, `Core/Src/uart_transport.c`: bounded RX/TX,
  timestamp, event lifecycle, fault/recovery, RX cut.
- `Core/Inc/stm32_uart2.h`, `Core/Src/stm32_uart2.c`: binding HAL, IRQ hooks,
  callback, RAM diagnostics/debugger control.
- `Core/Inc/usart2_loopback.h`, `Core/Src/usart2_loopback.c`: literal R2 fixtures
  và runner không nối vào đường quyền M2.
- `README_M3_2B.md`, `RESULTS_M3_2B.md` trong project STM32.
- `tests/usart2/Makefile`, `README.md`, `test_uart_transport.c`,
  `test_stm32_uart2.c`, `fake_hal/stm32f4xx_hal.h`.

Sửa đúng USER CODE:

- `Core/Src/main.c`: include, init adapter sau M3.1 init, gọi step không chặn.
- `Core/Src/stm32f4xx_it.c`: include, begin/end hooks quanh HAL USART2 handler.

Không đổi M1/M2, `stm32_app`, `.ioc`, `.cproject`, `.project`, MSP, HAL driver,
linker/startup, clock, pin, interrupt priority, PWM/encoder/motor hoặc status.
CubeIDE tự lấy các file C dưới source entry Core; Shared link M3.1 giữ nguyên.
Env-hash trong `.settings/language.settings.xml` do IDE tự cập nhật đã được
đối chiếu là thay đổi duy nhất của file đó rồi khôi phục nguyên bản.

## Lệnh đã chạy và output

Host GCC: `gcc (Ubuntu 15.2.0-16ubuntu1) 15.2.0`.
Lệnh chạy từ repo root, mỗi lệnh exit **0**:

```sh
make -C tests/protocol test sanitize > /tmp/wheelchair-m32b.LSWbvQ/m1.log 2>&1
make -C tests/control test sanitize > /tmp/wheelchair-m32b.LSWbvQ/m2.log 2>&1
make -C tests/stm32_app test sanitize > /tmp/wheelchair-m32b.LSWbvQ/m31.log 2>&1
make -C tests/usart2 test sanitize > /tmp/wheelchair-m32b.LSWbvQ/m32b.log 2>&1
```

Output cuối của từng executable (giống nhau ở thường và sanitizer):

```text
M1: RESULT: 17 tests passed, 0 failed, 1344177 checks
M2: RESULT: 24 tests passed, 0 failed, 19108 checks
M3.1: RESULT: 5 tests passed, 0 failed, 140281 checks
M3.2B core: RESULT: 13 tests passed, 0 failed, 5713 checks
M3.2B binding: RESULT: 5 binding scenarios passed, 0 failed, 2359 checks
```

Tiền tố M1/M2/... được thêm để định danh executable; phần `RESULT: ...` là
output thật. Không có ASan/UBSan diagnostic trong các lượt này. Đây không phải
chứng minh tất cả input đều không UB; chỉ xác nhận các ca đã thực thi.

Trích event trace thực từ runner fake-port:

```text
TRACE TX: queued -> START(0) -> TC(3); active buffer stable; late ID does not retire next TX
TRACE TX timeout: 9 active, 10 FAIL, abort pending quarantines buffer, 20 offline, explicit recovery never reuses ID
TRACE simulated loopback: verified=6 mask=3F START=6 TC=6 RX_bytes=173, no hardware claim
```

Coverage adapter: TX stable storage, BUSY/start error, terminal credit cho hai
slot cùng fail, TC 9/10 ms, queue 19/20 ms, TC timestamp trước main trễ, tick
wrap, ID/generation exhaustion, cursor wrap, ring 256/257, RX pending ở hardware,
slice 128, gap 9/10 ms, CRC/COBS/truncated/oversize/insert-byte và frame tốt theo
sau; loopback sạch/mất echo/corrupt/duplicate/cancel. Binding test còn kiểm RX
ngay khi init mở IRQ, callback ngoài IRQ bị loại, ErrorCode không bị rearm xóa,
abort/reset đúng thứ tự, offline giữ buffer và SAFE_RNG xuyên suốt.

Target dùng STM32CubeIDE **2.2.0**, ARM GCC **14.3.1** trong installation đó.
Lệnh build thực, giữ workspace/configuration tạm riêng có quyền ghi:

```sh
/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration /tmp/wheelchair-m32b.LSWbvQ/configuration \
  -data /tmp/wheelchair-m32b.LSWbvQ/workspace \
  -import /home/kietnt/Projects/graduation-thesis-wheelchair/firmware/stm32_controller \
  -build 'STM32_GPIO_Register/.*' \
  > /tmp/wheelchair-m32b.LSWbvQ/target-build-final.log 2>&1
```

Process exit **0**. Log lượt cuối:

```text
  14348     12   6728   21088   5260 STM32_GPIO_Register.elf
19:42:35 Build Finished. 0 errors, 0 warnings. (took 212ms)
19:42:35 Build Finished. 0 errors, 0 warnings. (took 61ms)
  25216     12   6728   31956   7cd4 STM32_GPIO_Register.elf
19:42:36 Build Finished. 0 errors, 0 warnings. (took 975ms)
```

Các dòng size tương ứng **Release**, **Debug**. Có lượt build phụ do managed
builder/auto-build của IDE; cả hai ELF cuối đều tồn tại. Đây là incremental
build bằng project hiện hữu, không tạo project khác và không regenerate .ioc.
Để tái lập trên môi trường này có thể dùng lại lệnh, hoặc tạo thư mục tạm mới
bằng `mktemp -d` rồi dùng làm `-configuration` và `-data`; không cần root.
Trên GUI chọn project → Build Configurations → Set Active → Debug/Release →
Build Project. Debug thuận tiện hơn để quan sát Expressions.

Raw logs đã lưu tại `tests/usart2/build/evidence/{m1,m2,m31,m32b}.log`,
`target-build-final.log`, cùng `size-symbols.log`, Debug/Release maps và `.su`.
Thư mục build bị gitignore, không phải artifact đã commit. Hai ELF nằm trong
`firmware/stm32_controller/{Debug,Release}/STM32_GPIO_Register.elf`.

## RAM / stack / kiểm tra tích hợp

`arm-none-eabi-size` / `nm -S --size-sort` và `.su` đọc trực tiếp từ build:

| Target | text | data | bss |
| --- | ---: | ---: | ---: |
| Debug | 25216 | 12 | 6728 |
| Release | 14348 | 12 | 6728 |

`transport` 2664 B (RX entries gồm timestamp/padding, active/pending TX, event
FIFO và parser), `loopback` 144 B, `g_usart2_status` 136 B, debug command 4 B;
còn các biến binding nhỏ và alignment. `control_context` M2 vẫn 2032 B.
Cột bss của size tính cả NOBITS heap/stack reserve 512/1024 B của linker;
không sử dụng dynamic allocation. `_end=0x20001458`, `_estack=0x20020000`
ở Debug; không sửa linker để tăng stack hoặc đổi vùng RAM.

| Frame riêng từ `-fstack-usage` | Debug B | Release B |
| --- | ---: | ---: |
| `stm32_uart2_init` | 56 | 48 |
| `ut_init` | 40 | 24 |
| `stm32_uart2_step` | 80 | 72 |
| `ut_poll` | 88 | 128 |
| `ut_send` | 80 | 48 |
| `lb_step` | 152 | 144 |
| `lb_packet` | 64 | 56 |
| `port_quiesce` | 16 | 16 |

Aggregate-zero init transport ban đầu tạo temporary 2704 B ở Debug; đã đổi
sang memset static storage, frame còn 40 B như trên. M2 không sửa: `sf_init`
vẫn 2064 B và `mock_motor_init` 1072 B ở Debug. Call chain init M3.1 cộng
3256 B trước ISR/exception/libc vẫn là giới hạn cần đo; reservation 1024 B
không phải stack cap cứng. Chưa đo watermark, max call chain runtime hoặc IRQ
nesting trên board. Không suy ra an toàn stack từ số liệu compile riêng hàm.

Các symbol adapter/loopback/M1/M2 cần dùng có đúng một định nghĩa trong mỗi
ELF; linker không có duplicate symbol. So sánh byte với HEAD xác nhận nội dung
ngoài USER CODE của main/IRQ giữ nguyên, CRLF giữ nguyên; .ioc, project, linker,
MSP, M3.1 và common sources/status giữ nguyên. Kiểm diff whitespace exit 0:

```sh
git -c core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol diff --check
```

Không thêm truy cập motor register. MMIO mới chỉ gồm đọc UART SR, IRQ mask/NVIC
và reset USART2; HAL UART theo config có sẵn. PA5 diagnostic và init GPIO hiện
hữu không đổi. Build xác minh cú pháp/link; phần cứng mới chưa được chạy.

## Còn lại trước M3.3

- Người dùng tự flash và thực hiện [hướng dẫn loopback](README_M3_2B.md#kiểm-tra-pa2--pa3-trên-board--người-dùng-thực-hiện).
  Expected sạch: PASS=2, error=0, verified=6, mask=0x3F, START=TC=6,
  RX=173 byte/6 packet, mọi error/recovery counter=0, app vẫn SAFE_RNG/epoch0.
- Đo true TC, ORE/error/rearm và abort/reset/late IRQ, thời gian critical section,
  ISR latency ở HSI16, SysTick/priority0, RX timestamp và stack watermark.
- M3.3 nối token/lifecycle vào M2, drain TX status trước REPORT/tick, RX batch
  đóng được và atomic gate kiểm lại cursor/fault/pending/deadline ngay trước
  commit; thêm backlog deadline, RNG/timebase thật và scheduler. Adapter snapshot
  hiện tại không tự cung cấp atomic motion commit.
- HAL callback không có token: generation hợp lệ nhờ sole ownership + captured
  IRQ ID + abort/reset quiescence, không hỗ trợ deferred callback/DMA tùy ý.
  Contract này cần board evidence trước khi cấp quyền runtime.
- Loopback chỉ diagnostic. Không chứng minh ESP32/ESP-NOW, cấp quyền chuyển
  động, motor hoặc encoder; không có số đo vật lý được tạo trong lần làm này.
