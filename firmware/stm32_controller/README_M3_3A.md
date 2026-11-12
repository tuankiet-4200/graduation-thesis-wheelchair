# M3.3A — RNG, timebase và Safety Runtime foundation

Sau tích hợp M3.3B, mode0 có guard bổ sung và marker M3.3B_NO_MOTION_V1;
expected runtime mới ở [README_M3_3B](README_M3_3B.md). Các bảng M3.3A dưới đây
ghi baseline trước khi attach Grant/UART; diagnostics first-fault vẫn được giữ.

Phạm vi: bring-up RNG, seed epoch, kiểm tra HAL tick và lịch Safety hữu hạn.
Chưa có Grant Scheduler, RX atomic gate, Bridge readiness, ARM/ACK hoặc motion.
M1/M2 không sửa. Người dùng đã flash/thử M3.3A: RNG OK, nhưng có DEADLINE,
max Safety interval7 ms, epoch0. Bản bổ sung diagnostics timing V2 đã được
build/host test; **agent chưa flash hoặc thử bản V2 trên board**. Xem
[điều tra timing, kết quả mới và quy trình đo](TIMING_INVESTIGATION_M3_3A.md).
RESULTS_M3_3A ghi kết quả lịch sử của lần triển khai trước điều tra này.

## Clock và nguồn

Giữ HSI làm SYSCLK. Chỉ bật main PLL phục vụ RNG, không dùng HSE:

| Thành phần | Tính toán danh định |
| --- | --- |
| HSI | 16 MHz, nguồn nội hiện hữu |
| PLL M=16 | 16/16 = 1 MHz tại VCO input |
| PLL N=192 | VCO = 192 MHz |
| PLL P=2 | PLLP = 96 MHz, **không chọn làm SYSCLK** |
| PLL Q=4 | PLL48CLK = 48 MHz cấp RNG |
| SYSCLK/HCLK/APB1/APB2 | 16 MHz, các divider /1 giữ nguyên |
| USART2 / SysTick / PA5 / SWD | Cấu hình và clock nguồn hiện hữu giữ nguyên |

Đối chiếu [ST DS8626 Rev12](https://www.st.com/resource/en/datasheet/stm32f407ve.pdf),
bảng14/15/36: PLL input 1 MHz và VCO192 nằm trong giới hạn, HCLK16 cho phép
FLASH_LATENCY_0 trong dải VDD1.8–3.6 V. VOS1 giữ nguyên. VDD/VDDA và nguồn
VCAP thật chưa đo trong tác vụ; PCC.Vdd=3.3 trong .ioc chỉ là tham số công cụ.
Trước flash cần xác nhận nguồn board đáp ứng datasheet. HSI có sai số nên
48 MHz là danh định; đây không phải kiểm chuẩn clock tuyệt đối hay USB clock.

Clock/RNG/MSP được sinh bằng **CubeMX6.18.1 + CubeF4V1.28.3**, trước trên bản
sao /tmp, rồi chỉ áp dụng phần đã review vào project hiện hữu. Không viết RCC
register thủ công. `SystemClock_Config` dùng HAL_RCC_OscConfig/ClockConfig;
MSP RNG chỉ enable/disable clock AHB2, không GPIO hoặc IRQ mới. HAL1.8.5 RNG
source/header được copy nguyên từ package đã cài, build theo source entry Drivers.

.ioc bật RNG và đặt Advanced Settings RNG **Not to be generated = checked**,
**static = unchecked** (`3-MX_RNG_Init-RNG-true-HAL-false`). CubeMX vẫn tạo handle
`hrng`, MSP và hàm `MX_RNG_Init`, nhưng không tự gọi hàm đó. Runtime là owner
duy nhất của handle và gọi HAL_RNG_Init để ghi nhận kết quả lỗi thay vì đi thẳng
vào Error_Handler của hàm generated void. Không gọi thêm MX_RNG_Init từ module
khác. Giữ cấu hình này khi regenerate, review diff và SDK version trước build.

## RNG và hợp đồng M2

`runtime_foundation.c/.h` không HAL, không allocation. Port
`stm32_runtime.c/.h` kiểm PLL/RNG clock, gọi HAL_RNG_Init rõ ràng, rồi lấy tối
đa **một word mỗi poll**, không chờ. HAL1.8.5 GenerateRandomNumber có vòng đợi
DRDY dựa HAL_GetTick; để không mắc kẹt khi tick lỗi, binding dùng CMSIS đọc
SR/DR word-wide, kiểm CECS/SECS/CEIS/SEIS trước và sau DR, trả BUSY nếu chưa có
DRDY. Không có reader khác hoặc IRQ RNG, không reset/retry lỗi seed tự động.

Theo [RM0090, mục24.3.1](https://www.st.com/resource/en/reference_manual/dm00031020-stm32f405-415-stm32f407-417-stm32f427-437-and-stm32f429-439-advanced-arm-based-32-bit-mcus-stmicroelectronics.pdf),
word đầu chỉ dùng so sánh; bỏ nó khỏi seed và kiểm hai word liên tiếp không
bằng nhau. Hai word sau tạo `seed=(high<<32)|low`, khác0. Lỗi HAL init, cờ RNG,
word lặp, seed0 hoặc deadline từ10 ms đều dừng RNG, xóa material tạm, giữ fault;
không thay bằng hằng số/UID/tick. Sau thành công cũng tắt RNGEN vì M3.3A chỉ
cần material một lần lúc boot. Clock PLL không bị đổi trong superloop.

`stm32_app_init` vẫn là API legacy SAFE_RNG. Main gọi nó sớm sau HAL_Init, trước
clock/peripheral bring-up. Runtime chuyển chế độ qua `sf_reset`, giữ generation
M2, cập nhật fault mask trước `sf_boot_complete`. Khi RNG tốt, chỉ bỏ RNG fault;
**TRANSPORT luôn giữ**, các fault khác không bị xóa bởi reseed. Không có readiness
policy Bridge ở M3.3A; HAL UART ready hoặc loopback PASS không thay thế policy đó.

Expected healthy foundation: `safety_init=SF_OK`, `boot_result=SF_NOT_READY`,
state FAULT_LATCHED, fault mask TRANSPORT. M2 latch transport thu hồi epoch một
lần: `active_epoch=seed_material+1`, bỏ0 khi wrap. Reason theo M2 là
SAFE_TX_UNCERTAIN, **không kết luận UART phần cứng hỏng**. Khi timing fault xuất
hiện sau đó, TIMEBASE bit được thêm và epoch bị invalid về0; M2 có thể giữ reason
của lần latch đầu, nên phải đọc fault mask và `time_faults`, không chỉ reason.

Chỉ start một runtime/context mỗi boot. Gọi init lần nữa bị từ chối, xóa seed
khả dụng, không chạy RNG/reuse material. Phục hồi cần reset MCU có chủ ý và đọc
RNG mới. Không có reseed qua debugger/status hoặc retry lỗi tự động. Seed ngẫu
nhiên không bảo đảm duy nhất tuyệt đối giữa các boot; test vài lần reset không
chứng minh entropy, tính độc lập hoặc đạt NIST/FIPS certification.

## Timebase và scheduler

- HAL_GetTick vẫn là lịch chính **1 ms**; kiểm SystemCoreClock16M, nguồn/divider
  RCC, HAL tick1kHz, SysTick LOAD15999 và enable/interrupt/core-clock bits.
- Bật DWT CYCCNT bằng CMSIS, giữ giá trị hiện có và các bit trace khác. Không
  thêm timer/GPIO, không reset counter debugger. Counter chu kỳ kiểm CPU-active
  progress của HAL tick, không thay HAL tick hoặc tạo epoch.
- Mặc định period=5 ms, max Safety interval=5 ms, clock window=10 ms,
  tolerance=2 ms cho lượng tử hóa, RNG deadline=10 ms; `rt_config_t` cấu hình và
  host test được. **5 ms là target, chưa là worst-case timing đã đo**.
- Mỗi poll đọc clock một lần và xử lý hữu hạn. Delta uint32 modulo xử lý wrap;
  delta HAL ≥2^31 bị coi là regression/ambiguous. DWT wrap cũng modulo; nếu bỏ
  service lâu thì missed deadline đã force safe, không dựa nó để cấp quyền.
- Cùng HAL tick trong nhiều poll nhanh là bình thường. Trong cửa sổ10 ms CPU,
  tick không tiến → STALL; hai clock lệch >2 ms → DRIFT. DWT disabled/config
  sai → INVALID. Safety interval >max (mặc định6 ms) → DEADLINE.
- Một scheduled sf_tick tối đa mỗi poll, không catch-up; boot/fault có các lần
  gọi M2 hữu hạn để force safe ngay, không đợi tới kỳ tiếp theo. Fault timing
  sticky, không tự phục hồi epoch hoặc xóa transport khi clock có vẻ tốt lại.
  Không HAL_Delay, busy-wait hoặc parse/log trong vùng IRQ-disabled mới.

DWT và SysTick cùng clock HSI nên không phát hiện sai tần số HSI tuyệt đối.
Kiểm stall chỉ hoạt động khi CPU còn poll; không thay IWDG/interlock khi CPU
treo/halt hoàn toàn. HAL RCC startup còn dựa timeout SysTick của vendor; context
đã safe trước bước đó nhưng chưa có watchdog độc lập để thoát boot hang.
Debugger Suspend/Step không phải phép đo realtime. `debug_attached` chỉ là mẫu
DHCSR ở lần poll cuối, có thể chưa đổi lúc vừa Attach/Halt; không dùng bất kỳ
lượt có Suspend/Step để nghiệm thu latency, dù snapshot flag vẫn bằng0.

## Hai chế độ và ranh giới UART test

| Build | Mục đích / expected |
| --- | --- |
| Mặc định `STM32_UART_DIAGNOSTIC_MODE=0` | RNG thật + foundation, transport fault giữ, không TX GRANT. Lệnh START loopback/FI bị từ chối **trước** enqueue |
| `-DSTM32_UART_DIAGNOSTIC_MODE=1` | Legacy M3.1/M3.2B/C SAFE_RNG, epoch0, RNG/runtime disabled, các lệnh UART test cũ hoạt động |

Đây là lựa chọn **khi build**, không phải debugger command chuyển runtime đang
chạy. `stm32_app_uart_tests_allowed` dựa mode private, không dựa status có thể
viết trong RAM. Cả hai mode đều không gọi sf_receive_raw, sf_offer_grant,
sf_tx_*, sf_prepare/commit hoặc ACK. Status là read-only về mặt hợp đồng; sửa
Expressions không phải thao tác phục hồi hợp lệ.

Sửa nhỏ liên quan timestamp: parser idle expiry dùng clock đọc lại dưới RX lock
sau khi drain. Một byte ISR có thể mang timestamp mới hơn tick main chụp lúc
đầu; dùng tick cũ làm unsigned gap underflow và reject nhầm. M1/wire behavior
không đổi; test mới kiểm race đó và gap9/10 ms. Đây chưa phải RX commit gate.

## Flash và debugger — người dùng thực hiện

1. Dùng board STM32F407VET6 đã xác minh, nguồn/SWD baseline; xác nhận VDD/VDDA
   đáp ứng datasheet. Không gắn motor/encoder/ESP32. Runtime không cần jumper;
   có thể giữ PA2→PA3 khi kiểm lại UART ở image diagnostic.
2. Chọn Debug trong CubeIDE, **không thêm** symbol diagnostic cho lượt runtime.
   Build/Clean Project, người dùng tự flash `Debug/STM32_GPIO_Register.elf`
   bằng ST-LINK hiện có, Reset rồi Resume liên tục khoảng2 giây, sau đó Halt.
   Không step qua từng RNG word để kiểm deadline. Không suy ra timing từ lượt
   này; đây là kiểm tra trạng thái chức năng.
   Chỉ xem RAM diagnostics; không auto-refresh `RNG->DR` trong Peripheral view
   khi seed đang tạo vì đọc DR sẽ tiêu thụ word của owner runtime.
3. Thêm Expressions `g_stm32_runtime_status`, `g_stm32_app_status`,
   `g_usart2_status`. Đọc bảng dưới. Lưu build/commit+working diff, screenshot,
   nguồn/wiring, expected/actual. Không ghi hardware PASS nếu thiếu actual.
4. Reset MCU có chủ ý, lặp lại vài lần, ghi seed/epoch/state. Mỗi boot phải đọc
   mới, không resume hướng; không dùng một tập reset nhỏ để chứng minh entropy.
5. Kiểm PA5 vẫn đổi trạng thái mỗi500 ms và USART2/SWD vẫn dùng cấu hình cũ.
   Muốn chạy lại13 ca M3.2C: thêm symbol `STM32_UART_DIAGNOSTIC_MODE=1` ở
   Project Properties → C/C++ Build → Settings → MCU GCC Compiler → Preprocessor
   cho cấu hình đang chọn, Clean/Build rồi tự flash. Xác nhận mode1/epoch0 trước
   khi theo [README_M3_2C](README_M3_2C.md). Bỏ symbol, Clean/Build và tự flash
   lại để trở về runtime. Không flash nhầm image diagnostic khi nghiệm thu RNG.

| Expression (`g_stm32_runtime_status.` viết tắt là R.) | Expected runtime khi boot tốt |
| --- | --- |
| `R.version`, `R.mode`, `R.initialized`, `R.platform_fatal` | 2, 0, 1, 0 |
| `R.build_tag`, `R.publish_seq` | "M3.3A_TIMING_V2"; sequence bằng nhau và chẵn trước/sau khi đọc status |
| `R.runtime.first_deadline`, `R.first_deadline_work`, `R.work` | snapshot lỗi đầu tiên và chu kỳ poll/UART; xem tài liệu timing trước khi đo |
| `R.core_hz`, `R.systick_reload`, `R.rng_clock_hz`, `R.clock_config_valid` | 16000000, 15999, 48000000, 1 (nominal/config readback) |
| `R.rng_hal_init_attempted`, `R.rng_hal_init_result`, `R.rng_error_flags` | 1, HAL_OK=0, 0 |
| `R.runtime.rng_init`, `.epoch_result`, `.words_read` | RT_OK=1, RT_OK=1, 3 |
| `R.runtime.seed_material`, `.active_epoch` | seed khác0; active=seed+1 (bỏ0 khi wrap) |
| `R.runtime.safety_init`, `.boot_result` | SF_OK=0, SF_NOT_READY=9 |
| `R.runtime.state`, `.reason`, `.fault_mask` | SF_FAULT_LATCHED=5, SAFE_TX_UNCERTAIN=10, SF_FAULT_TRANSPORT=4 |
| `R.runtime.motor_disabled` | 1 |
| `R.runtime.polls`, `.safety_runs`, `.tick_ms`, `.elapsed_ms` | tăng khi Resume; không có số đo actual được đặt sẵn |
| `R.runtime.last_step_ms`, `.max_step_ms`, `.last_safety_ms`, `.max_safety_ms` | ghi actual, safety interval ≤5 ms khi không fault; chưa phải WCET |
| `R.runtime.time_faults`, `.timing_fault_events`, `.missed_deadlines`, `.reinit_rejected` | 0, 0, 0, 0 trong lượt chức năng không chèn delay |
| `R.runtime.debug_attached` | thường1 khi debugger nối; chỉ là mẫu cuối |
| `g_stm32_app_status.armed`, `.reserved_grants`, `.motor_enabled`, `.left_setpoint`, `.right_setpoint` | đều0, mọi mode/mọi lỗi |

Mode1: R.mode=1, rng_hal_init_attempted=0, runtime.rng_init/epoch_result=
RT_DISABLED=9, active_epoch=0, state5/reason12/faultmask12, motor_disabled=1;
không yêu cầu counter scheduled runtime tăng. Các diagnostics UART giữ API cũ.

Các negative test được chạy bằng fake RNG/clock trên host, không cần lệnh ghi
clock/RNG register ở debugger: init/read lỗi, BUSY đến10 ms, seed0/word lặp,
regression/stall/drift, gap6 ms, reset/reinit và isolation. Khi lỗi RNG: seed
khả dụng/epoch0, RNG bit giữ; khi lỗi timing: TIMEBASE bit giữ và epoch0. Không
tự clear latch khi input khỏe lại. Dùng log RESULTS cho actual host output.

## Tiêu chí hardware acceptance và việc còn lại

Chỉ xác nhận M3.3A hardware sau quan sát clock readback/RNG3word/epoch khác0,
Safety vẫn faulted/disarmed, không TX GRANT, PA5/UART/SWD được giữ và reset mới
không phục hồi hướng. Chạy lại M3.2C bằng mode1 trên firmware mới để xác minh
khả năng diagnostic sau thay đổi PLL. Những bước này **chưa được agent chạy**.

Trước M3.3B còn: đo VDD/clock/timing thật, PRIMASK/ISR và stack watermark, IWDG
hoặc interlock cho hang, real transport readiness, TX-status ordering,
Grant scheduler, RX batch/atomic commit gate, fault/ACK policy và board peer.
Không có motion, motor/encoder hoặc ESP32 integration được chứng minh ở đây.
