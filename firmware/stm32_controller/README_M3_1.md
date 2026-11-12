# M3.1 — STM32F407VET6: tích hợp target và safe boot

Từ M3.3A, image mặc định dùng RNG thật và giữ transport fault. Để tái lập đúng
safe hold SAFE_RNG/epoch0 trong bài M3.1 này, build
`STM32_UART_DIAGNOSTIC_MODE=1`; xem [README_M3_3A.md](README_M3_3A.md).

Phạm vi: đưa M1/M2 vào **dự án CubeIDE hiện có** `STM32_GPIO_Register`, khởi
tạo context an toàn và có entry point vòng chính không chặn. Chưa có UART
transport, RX/TX callback, grant scheduling, RNG provider hoặc motor thật.

Baseline đã được người dùng xác nhận build/flash/LED PA5 trên board. Kết quả
build bản M3.1 và các phần chưa kiểm trên board nằm trong [RESULTS_M3_1.md](RESULTS_M3_1.md).
Không tự cập nhật `PROJECT_STATUS.md`; thông tin baseline mới và phạm vi M3.1
theo yêu cầu mới nhất của người dùng.

## Cấu hình thực đã đối chiếu

| Nguồn | Giá trị |
| --- | --- |
| `STM32_GPIO_Register.ioc` | `Mcu.CPN=STM32F407VET6`, LQFP100; CubeMX 6.18.1; CubeF4 1.28.3 |
| `Drivers/.../Src/stm32f4xx_hal.c` | HAL 1.8.5 |
| `.cproject` | `STM32F407VETx`, `STM32F407xx`, Cortex-M4, FPv4-SP-D16/hard float; Debug `-O0 -g3`, Release `-Os` |
| Linker/startup | `STM32F407VETX_FLASH.ld`, `startup_stm32f407vetx.s`; Flash 512 KB, SRAM 128 KB, CCM 64 KB |
| `SystemClock_Config()` | HSI 16 MHz, `PLL_NONE`, AHB/APB1/APB2 chia 1 |
| `.ioc` / IRQ | SWD PA13/PA14; SysTick priority 15; `SysTick_Handler` gọi `HAL_IncTick()` |
| PA5 | Bài thử LED cấu hình bằng thanh ghi trong USER CODE của baseline, không phải pin motor |
| HAL config | UART, RNG, TIM chưa được bật; M3.1 giữ nguyên |

Không coi các giá trị PLLQ hiển thị trong `.ioc` là bằng chứng clock RNG
đang chạy: mã khởi tạo thực không bật PLL. Chưa có nguồn seed đủ điều kiện.

## Cách đưa source chung vào build

- `.project` thêm linked folder **Shared**, URI
  `PARENT-1-PROJECT_LOC/common`, trỏ tới `firmware/common/` trong chính repo.
- `.cproject` thêm source entry `Shared` cho **Debug và Release**, cùng các
  include path `../../common/protocol` và `../../common/control` tính từ thư
  mục build của mỗi cấu hình. Giữ nguyên compiler/CPU/FPU/ABI/linker hiện có.
- CubeIDE sinh `Shared/protocol/*.o` và `Shared/control/*.o`; mỗi cấu hình
  compile 7 source chung đúng một lần. Không copy source, không include `.c`
  trong `.c` khác, không đưa host runner vào firmware.
- `Core/Src/stm32_app.c` được source entry `Core` hiện có tự nhận.
- Không sửa các Makefile/subdir.mk tự sinh; headless build đã tái sinh đường
  dẫn linker theo vị trí repo thay cho đường dẫn của workspace baseline cũ.
- Linker vẫn có `--gc-sections`: các API chưa gọi có thể bị loại khỏi ELF.
  Compile đủ 7 source không có nghĩa UART/parser/FSM runtime đầy đủ đã chạy.

Khi import, chọn dự án tại `firmware/stm32_controller/` và **không copy dự án
ra khỏi cây repo**, để linked folder và include paths còn đúng. Nếu dự án đã
mở trước thay đổi, Refresh hoặc đóng/mở lại rồi Clean/Build.

## Khởi tạo và main loop

`stm32_app_init(now_ms)` dùng static `safety_fsm_t`, gọi API M2 `sf_init`
với seed **0 không hợp lệ**, rồi đặt `SF_FAULT_RNG | SF_FAULT_TRANSPORT`.
Kết quả chủ đích là:

```text
init_result = SF_NOT_READY
state = SF_FAULT_LATCHED
reason = SAFE_RNG
epoch = 0
reserved_grants = 0
armed = 0
motor_enabled = 0
left_setpoint = right_setpoint = 0
```

Seed 0 không phải một epoch được cấp; nó chọn đường fail-closed đã có của M2.
Không gọi `sf_boot_complete`, cấp GRANT, nhận REPORT, local ACK hoặc restore
state cũ. Không có API trong lớp M3.1 nhận lệnh chuyển động hoặc seed tùy ý.
Khởi tạo lại cũng xóa toàn bộ context, giữ output safe.

`stm32_app_step(now_ms)` chỉ chạy `sf_tick` trong trạng thái giữ an toàn và
cập nhật quan sát RAM. Step trước init không làm gì. Đây chưa phải scheduler
runtime: không parse RX, không prepare/commit, không gửi UART, không motor IO.
Không delay, chờ busy, cấp phát heap hoặc gọi HAL bên trong lớp app này.

`main.c` chỉ sửa trong vùng USER CODE, giữ nguyên CRLF và phần Cube-generated:

1. Giữ `HAL_Init`, clock, `MX_GPIO_Init` và cấu hình thanh ghi PA5 của baseline.
2. Gọi `stm32_app_init(HAL_GetTick())`, bật LED PA5 ban đầu như bài thử cũ.
3. Mỗi lượt gọi `stm32_app_step(HAL_GetTick())`; LED đổi mức mỗi 500 ms bằng
   hiệu tick unsigned. Bỏ hai `HAL_Delay(500)` để không chặn entry point.

Chỉ dùng HAL tick hiện có cho diagnostics/LED. Điều này chưa chứng minh
timebase và deadline của protocol trên board. Mất/tạm dừng tick vẫn không cấp
quyền, vì RNG/transport chưa sẵn sàng và epoch luôn vô hiệu.

## Quan sát tạm qua debugger

Không bật UART/SWO/printf hoặc gán pin logging mới. Cơ chế tạm được tài liệu
hóa là global **`g_stm32_app_status`** trong RAM, quan sát bằng debugger SWD
của baseline. `volatile` giúp giữ các lần ghi phục vụ quan sát, không phải
primitive đồng bộ ISR và không tạo command interface.

Halt CPU trước khi đọc một snapshot đầy đủ, nhất là epoch 64 bit; Live
Expressions có thể thấy snapshot đang ghi dở. Không sửa status để điều khiển
FSM. Context điều khiển là static/private và không lấy lệnh từ status.

| Trường | Giá trị mong đợi trên board sau init, chưa xác minh thực tế |
| --- | --- |
| `version`, `init_complete` | 1, 1; init_complete chỉ nói lớp tích hợp đã khởi tạo, không nói BOOT đã đủ điều kiện chạy |
| `init_result/state/reason` | `SF_NOT_READY / SF_FAULT_LATCHED / SAFE_RNG` |
| `active_faults` | `SF_FAULT_RNG \| SF_FAULT_TRANSPORT` |
| `epoch/reserved_grants/armed/motor_enabled` | Tất cả 0 |
| `left_setpoint/right_setpoint` | 0 / 0 |
| `steps/last_tick_ms` | Tăng khi resume và SysTick đang chạy; counters không phải số đo worst-case latency |
| `control_context_bytes` | 2032 trong bản ARM GCC đã build; xem lại nếu compiler/ABI thay đổi |

## Build trên Ubuntu

Qua GUI: import/open dự án hiện có, Refresh, chọn **Debug** rồi **Project →
Build Project**; lặp với Release nếu cần. Không regenerate CubeMX cho M3.1.

Lệnh đã dùng, chạy từ thư mục gốc repository; đường dẫn CubeIDE là bản đã tìm
thấy trong môi trường này:

```sh
M31_WORK=$(mktemp -d /tmp/wheelchair-m31-user.XXXXXX)
/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration "$M31_WORK/configuration" \
  -data "$M31_WORK/workspace" \
  -import "$PWD/firmware/stm32_controller" \
  -build 'STM32_GPIO_Register/.*'
```

`-configuration` tránh ghi vào configuration mặc định ngoài workspace không
cho ghi trong sandbox; `-data` là workspace IDE tạm, không phải dự án target
mới. Build dùng `.project/.cproject` hiện có và không nối debugger/flash board.
Có thể dùng `-build STM32_GPIO_Register/Debug` cho riêng Debug.

Host regression và test lớp app không dùng HAL:

```sh
make -C tests/protocol test
make -C tests/control test
make -C tests/stm32_app test
make -C tests/stm32_app sanitize
```

## Stack và bộ nhớ trước khi mở rộng runtime

Giữ nguyên linker: heap tối thiểu 512 B, stack tối thiểu 1024 B. Đây là phần
dự trữ/link-time check, **không phải giới hạn cứng của MSP**. Debug `-O0` tạo
temporary lớn cho aggregate init trong M2: riêng `sf_init` 2064 B, và
`mock_motor_init` 1072 B. Cộng các frame trong đường init qua mock cho ước
lượng 3256 B trước exception frame/ISR; chưa phải stack watermark đo trên board.

SRAM còn dư lớn và M3.1 không dùng heap hoặc gọi `sf_reset`; không sửa M1/M2
hay linker chỉ để che số liệu này. Cần kiểm MSP/stack watermark trên board,
và lập ngân sách mới trước runtime/UART/IRQ/heap. `sf_reset` chưa được gọi và
bị GC khỏi ELF; frame Debug của nó 3128 B cũng cần xét nếu dùng về sau.

## Build, flash và kiểm safe boot trên board — người dùng thực hiện

1. Build Debug như trên; chọn đúng ELF mới
   `Debug/STM32_GPIO_Register.elf`, không dùng ELF baseline cũ.
2. Dùng cấu hình ST-LINK/SWD đã hoạt động của baseline để Debug/Download.
   Bước này ghi flash/chạy board; Codex chưa thực hiện trong M3.1.
3. Dừng sau `stm32_app_init` hoặc tại `stm32_app_step`; xem Expressions cho
   `g_stm32_app_status` và đối chiếu bảng. SAFE_RNG là trạng thái giữ an toàn
   mong đợi ở mốc này, không phải xác nhận RNG phần cứng đã hỏng.
4. Resume, quan sát LED PA5 giữ chu kỳ HIGH/LOW khoảng 500 ms mỗi mức; halt
   lại kiểm steps/tick tăng, epoch/grants/armed/output vẫn 0. Ghi kết quả thật,
   không đánh dấu PASS nếu chỉ build được.
5. Thử reset/reboot theo quy trình baseline, kiểm không restore hướng/grant.
   Không cần UART, ESP-NOW hoặc motor để kiểm M3.1; không bật PWM/driver.

Sau đó mới chốt RNG/timebase và adapter UART ở mốc tiếp theo; chưa cho phép
đổi clock, UART pin, ACK hoặc motor configuration từ lớp safe-boot này.
