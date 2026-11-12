# M3.3A — Actual build/test results

Ngày chạy **13/11/2026** (Asia/Bangkok), Ubuntu. Baseline HEAD:
`b8814dd3e73252262b59277443aa0ee38099f18f`. Working tree chưa commit.
Không flash, push hoặc chỉnh PROJECT_STATUS.md.

## Mức xác minh

| Hạng mục | Kết quả / nguồn evidence |
| --- | --- |
| M3.2C baseline | Người dùng xác nhận13/13 board PASS, gồm peripheral ORE |
| M3.3A clock/RNG/runtime source | Đã viết và compile, không có kết quả board mới |
| Runtime Debug / Release | **BUILD PASS**, clean compile/link, 0 errors / 0 warnings |
| UART diagnostic Debug / Release, macro=1 | **BUILD PASS**, clean compile/link, 0 errors / 0 warnings |
| M1/M2/M3.1/M3.2B/M3.2C | **HOST PASS** normal và ASan/UBSan |
| RNG/scheduler và platform binding mới | **HOST PASS** normal và ASan/UBSan |
| M3.3A flash, RNG/timebase trên board | **Chưa thực hiện** |
| Worst-case timing, stack watermark, Bridge/motor | Chưa xác minh |

PROJECT_STATUS có phần13/13 confirmed nhưng mục Not Yet Verified vẫn liệt kê
UART fault chưa verify. Đã ưu tiên xác nhận mới nhất và không sửa file status.

## Thiết kế và file changes

[README_M3_3A.md](README_M3_3A.md) ghi clock calculation, datasheet/reference,
RNG policy, scheduler, isolation, exact Expressions và hardware procedure.

Tạo mới:

- `Core/Inc/runtime_foundation.h`, `Core/Src/runtime_foundation.c`: portable
  RNG bootstrap và scheduler/clock validation, callback fake được.
- `Core/Inc/stm32_runtime.h`, `Core/Src/stm32_runtime.c`: HAL/CMSIS binding,
  clock readback, bounded RNG read, DWT, status RAM và compile-time mode.
- `Drivers/STM32F4xx_HAL_Driver/Inc/stm32f4xx_hal_rng.h`,
  `Drivers/STM32F4xx_HAL_Driver/Src/stm32f4xx_hal_rng.c`: vendor files copy nguyên
  từ CubeF4V1.28.3, HAL1.8.5.
- `tests/runtime/Makefile`, `test_runtime.c`, `test_stm32_runtime.c`,
  `fake_hal/stm32f4xx_hal.h`, `README.md`.
- `README_M3_3A.md`, `RESULTS_M3_3A.md`.

Sửa:

- `STM32_GPIO_Register.ioc`: RNG activation, PLL HSI M16/N192/P2/Q4, không tự
  gọi RNG init; không đổi SYSCLK/APB, pin hoặc interrupt priority.
- `Core/Src/main.c`: CubeMX sinh handle/clock/RNG function; USER CODE tạo safe
  context trước clock, init/step runtime và snapshot fatal HAL. PA5 giữ nguyên.
- `Core/Src/stm32f4xx_hal_msp.c`, `Core/Inc/stm32f4xx_hal_conf.h`: phần CubeMX
  RNG clock/MSP và HAL_RNG_MODULE_ENABLED.
- `Core/Src/stm32_app.c`, `Core/Inc/stm32_app.h`: giữ legacy APIs, thêm runtime
  reset/tick và test-mode predicate, luôn giữ TRANSPORT.
- `Core/Src/stm32_uart2.c`: từ chối test START trong runtime trước enqueue.
- `Core/Src/uart_transport.c`: idle expiry đọc lại clock sau RX drain để tránh
  timestamp ISR mới hơn tick main gây unsigned-gap underflow.
- `tests/usart2/Makefile`, `test_uart_faults.c`, `test_uart_transport.c`: test
  isolation và timestamp race mới.
- `README_M3_1.md`, `README_M3_2B.md`, `README_M3_2C.md`: chỉ dẫn dùng diagnostic
  build để tái lập legacy SAFE_RNG/epoch0.

Paths firmware ở bảng/list trên tương đối với `firmware/stm32_controller`.
M1/M2/common, linker/startup, UART pins/config, SysTick/USART IRQ priority, SWD,
packet format, PWM/encoder/motor và PROJECT_STATUS.md giữ nguyên. .project và
.cproject không cần thêm source path: Core/Drivers tự nhận nguồn mới; Shared
vẫn link common. IDE metadata sinh tự động được kiểm tra rồi khôi phục sau build.

## Clock generation thực

Đã chạy CubeMX6.18.1 trên bản sao cấu hình trong
`/tmp/wheelchair-m33a.JU1sKm/stage`, kiểm diff rồi chỉ copy phần cần thiết.
Script cuối:

```text
config load /tmp/wheelchair-m33a.JU1sKm/stage/STM32_GPIO_Register.ioc
project setCustomFWPath /home/kietnt/STM32Cube/Repository/STM32Cube_FW_F4_V1.28.3
project path /tmp/wheelchair-m33a.JU1sKm/stage
project generate
config save /tmp/wheelchair-m33a.JU1sKm/stage/STM32_GPIO_Register.ioc
exit
```

Invocation thực:

```sh
/home/kietnt/STM32CubeMX/jre/bin/java \
  -Duser.home=/tmp/wheelchair-m33a.JU1sKm/mx-home \
  -jar /home/kietnt/STM32CubeMX/STM32CubeMX \
  -q /tmp/wheelchair-m33a.JU1sKm/mx-script.txt
```

CubeMX quiet vẫn cần X11: lần sandbox đầu không chạy được; chạy script ngoài
sandbox trên bản sao /tmp thành công. Lượt đầu cold-cache bị kẹt khi nạp
metadata; đã dừng đúng tiến trình tác vụ và chạy lại. Không generate trực tiếp
đè project làm việc, không cài SDK mới. Log cuối exit0, có `Generated code`,
`OK`, `Bye bye`. Clock function/MSP/driver lấy từ output đó; .ioc giữ package và
location settings gốc. SYSCLK vẫn HSI16, PLLP96 không được chọn làm SYSCLK.

RNG init không gọi generated void MX_RNG_Init vì hàm đó đưa HAL failure vào
Error_Handler. Runtime gọi HAL_RNG_Init trên handle generated và giữ riêng
init/seed/Safety results. CMSIS SR/DR polling thay HAL blocking Generate để
không chờ theo HAL tick đã hỏng. Không có RCC register write tự chế.

## Lệnh host và output thực

Host GCC `Ubuntu15.2.0`, strict C11/Werror. Từ repo root, exit0:

```sh
make -C tests/protocol test sanitize > /tmp/wheelchair-m33a.JU1sKm/m1.log 2>&1
make -C tests/control test sanitize > /tmp/wheelchair-m33a.JU1sKm/m2.log 2>&1
make -C tests/stm32_app test sanitize > /tmp/wheelchair-m33a.JU1sKm/m31.log 2>&1
make -C tests/usart2 test sanitize > /tmp/wheelchair-m33a.JU1sKm/usart2.log 2>&1
make -C tests/runtime test sanitize > /tmp/wheelchair-m33a.JU1sKm/runtime.log 2>&1
```

Normal và sanitizer cùng kết quả:

| Runner | Số tests/scenarios | Checks | Actual |
| --- | ---: | ---: | --- |
| M1 | 17 | 1344177 | PASS |
| M2 | 24 | 19108 | PASS |
| M3.1 legacy | 5 | 140281 | PASS |
| M3.2B transport | 13 | 5784 | PASS |
| M3.2B HAL binding | 5 | 2534 | PASS |
| M3.2C main runner | 17 | 9733 | PASS |
| M3.2C âm abort/init/defer/drop/replay | 5 invocation | 48/51/111/919/382 | PASS |
| Runtime/UART command isolation | 1 | 18 | PASS |
| Runtime fake RNG/clock | 10 | 50765 | PASS |
| Platform ok/init-error/pll-error/tick-error/seed-error/timeout/fatal | 7 invocation | 18/6/4/4/9/36/19 | PASS |
| Platform diagnostic mode1 | 1 | 7 | PASS |

Trích output thật:

```text
TRACE seed=8877665511223344 active_epoch=8877665511223345, transport retained, 2000 scheduled ticks in 10000 simulated ms
RESULT: 10 runtime tests passed, 0 failed, 50765 checks
RESULT: 1 platform scenario fatal mode=0 passed, 0 failed, 19 checks
RESULT: 1 platform scenario ok mode=1 passed, 0 failed, 7 checks
RESULT: 1 runtime/UART isolation scenario passed, 0 failed, 18 checks
```

Đây là input giả định deterministic, không phải seed/độ trễ đo board. Không có
ASan/UBSan diagnostic trong các ca đã chạy. Không suy ra không UB cho mọi input
hoặc interrupt interleaving. Test oracle là literal/count/boundary đã viết độc
lập; không lấy actual output để đặt expected.

## Target build thực

CubeIDE2.2.0, ARM GCC14.3.1. Đã chạy hai clean builds cho hai mode:

```sh
/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration /tmp/wheelchair-m33a.JU1sKm/configuration \
  -data /tmp/wheelchair-m33a.JU1sKm/workspace \
  -D STM32_UART_DIAGNOSTIC_MODE=1 \
  -cleanBuild 'STM32_GPIO_Register/.*' \
  > /tmp/wheelchair-m33a.JU1sKm/target-diag.log 2>&1

/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration /tmp/wheelchair-m33a.JU1sKm/configuration \
  -data /tmp/wheelchair-m33a.JU1sKm/workspace \
  -cleanBuild 'STM32_GPIO_Register/.*' \
  > /tmp/wheelchair-m33a.JU1sKm/target-final.log 2>&1
```

Project đã import trước bằng `-import
/home/kietnt/Projects/graduation-thesis-wheelchair/firmware/stm32_controller`.
Mỗi process exit0; mỗi Debug/Release cuối ghi **0 errors, 0 warnings**.
Lượt cuối runtime:

```text
  34172     12   7752   41936   a3d0 STM32_GPIO_Register.elf
01:04:39 Build Finished. 0 errors, 0 warnings. (took 1s.22ms)
  19816     12   7760   27588   6bc4 STM32_GPIO_Register.elf
01:04:40 Build Finished. 0 errors, 0 warnings. (took 823ms)
```

Lượt diagnostic:

```text
  18164     12   7552   25728   6480 STM32_GPIO_Register.elf
01:03:22 Build Finished. 0 errors, 0 warnings. (took 968ms)
  31276     12   7552   38840   97b8 STM32_GPIO_Register.elf
01:03:23 Build Finished. 0 errors, 0 warnings. (took 1s.68ms)
```

Diagnostic log lần lượt Release/Debug; runtime lần lượt Debug/Release. Các lượt
phụ do managed auto-build cũng không có warning. Đã build runtime sau cùng để
`Debug/` và `Release/` hiện tại là **mode0**, không flash nhầm mode1.
ELF/map mode1 lưu trước tại `build/m3_3a/diagnostic/{Debug,Release}/` dưới project
(gitignored). Muốn tái lập trên GUI dùng symbol trong README và Clean/Build.

## Memory/stack và audit

| Image | text B | data B | bss B |
| --- | ---: | ---: | ---: |
| Runtime Debug | 34172 | 12 | 7752 |
| Runtime Release | 19816 | 12 | 7760 |
| Diagnostic Debug | 31276 | 12 | 7552 |
| Diagnostic Release | 18164 | 12 | 7552 |

Runtime so M3.2C tăng text4340/2492 B và bss368 B (Debug/Release). Static
`runtime`200 B, `g_stm32_runtime_status`144 B, `hrng`16 B; context M2 vẫn2032 B.
Không thêm safety_fsm_t bản sao. bss size gồm cả linker NOBITS heap/stack
reservation, không phải chỉ biến C. Không dùng allocation ở code mới.

Frame riêng từ `.su` (Debug/Release): rt_start48/40 B, rt_poll64/56 B,
stm32_runtime_init120/96 B, stm32_runtime_step8/8 B, stm32_app_runtime_seed40/40 B.
Status copy từ static storage, không tạo local context lớn. M2 không sửa:
sf_reset3128/1096 B, ge_init352/32 B, sf_init2064/32 B. Đường init Debug qua
sf_reset/ge_init cộng khoảng3804 B từ frame reports, chưa gồm ISR/exception hoặc
helper libc. Giữ linker minimum stack1024 B; đây không phải hard cap. SRAM còn
dư nhưng **chưa đo watermark/maximum thực**; cần kiểm trước M3.3B.

Audit bảo toàn linker/startup, pin/UART config/IRQ, common M1/M2, PA5 và
PROJECT_STATUS. Clock/MSP/hal_conf ngoài USER CODE khớp phần CubeMX output đã
review; main custom logic ở USER sections. Mỗi runtime/HAL/M2 symbol cần dùng
có một định nghĩa, không duplicate. Driver RNG byte-identical với SDK đã cài.
.cproject do headless -D bổ sung tên/scanner/builder metadata và một assembler defines
option rỗng, không đổi giá trị compiler/linker; sau kiểm semantic đã khôi phục
bản gốc cùng language.settings env-hash. Không để symbol diagnostic trong project.

Raw log, symbol/map/.su và audit ở `tests/runtime/build/evidence/`, gitignored;
file RESULTS này giữ bảng/output để review. Whitespace check CRLF-aware PASS.

## Hardware acceptance và giới hạn còn lại

[README_M3_3A.md](README_M3_3A.md) có exact flash/debugger steps và Expressions
cho runtime + mode1. Expected default: RNG init/epoch OK, material khác0,
active epoch đúng M2, state FAULT_LATCHED, TRANSPORT giữ, zero motor/setpoints,
no GRANT, timing faults0 ở lượt chức năng không delay. Đây là **expected**,
chưa là actual hardware M3.3A. Không dùng debugger Suspend để báo WCET.

Chưa đo nguồn/clock thật, RNG entropy, worst-case5 ms, PRIMASK/ISR/stack; chưa
có independent watchdog/interlock, real transport readiness, scheduler grant,
TX-status/REPORT ordering hoặc RX atomic gate. Các giới hạn boot HAL timeout
và DWT cùng clock HSI được mô tả rõ trong README. Không có ESP32, PWM, motor,
encoder, mission control hoặc motion permission được thêm vào milestone này.
