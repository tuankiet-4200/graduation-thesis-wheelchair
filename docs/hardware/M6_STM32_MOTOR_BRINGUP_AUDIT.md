# M6 — Audit STM32 / TB6612FNG và kế hoạch bring-up motor

Ngày 02/12/2026 · nhánh `feature/demo-runtime` · base `6b8ce5d`.
Đây là snapshot audit trước triển khai; implementation/build tiếp theo được ghi
riêng trong [M6.1 bench](../testing/M6_1_SINGLE_MOTOR_BENCH.md), không nâng các
expected hardware results bên dưới thành PASS.
Checkpoint03/12 trong tài liệu M6.1 ghi **Conditional Hardware PASS** cho một
motor theo user; audit này giữ nguyên căn cứ trước triển khai. Đề xuất kế tiếp
M6.2 Encoder Bring-up khác tên M6.2 hai motor ở roadmap dưới đây: chưa tự chốt
lại roadmap và chưa triển khai encoder/hai motor.
**AUDIT / PLAN ONLY. Chưa triển khai backend motor, chưa đấu dây, chưa flash hoặc
thử motor trong task này.** Demo-first: M6.1 một motor tiến/lùi/STOP → M6.2 hai
motor độc lập → M6.3 chuyển động mô hình. Encoder, PI, odometry và điều khiển qua
Bridge đến sau. Tên M6 ở đây là roadmap motor mới do người dùng yêu cầu; mục
“M6 — Three-board Integration” trong status cũ không phải motor đã hoàn thành.

## 1. Căn cứ và ranh giới

- Đã đọc `AGENTS.md`, `PROJECT_STATUS.md`, architecture/Safety Revision 2,
  `docs/testing/INTEGRATION_TEST_PLAN.md`, review M4.1, báo cáo STM32 M3.3C và
  M4.1 D1, README M4.2B, D3.2, R3 observation/FIX2 và V5.3/V5.3.1.
- Status cũ còn ghi chưa có motor và M4/M5 chưa bắt đầu. Xác nhận mới của người
  dùng và checkpoint D3.2/R3/V5 thay thế các dòng trạng thái cũ đó; không chuyển
  bằng chứng mock/observation thành quyền điều khiển công suất.
- D3.2 có three-board communication snapshot 234426 ms, motor inhibited và
  setpoint 0/0; còn HAL errors/recoveries/backlog. ACK/ARM/RUN phục hồi đầy đủ
  vẫn host-only. V5.3.1 basic RF coexistence và Hand power-cycle observation
  PASS; `UART_FORWARD=0`. Hai profile này không phải một lượt tích hợp motor.
- M1–M4.2, Grant/Epoch, STM32 final authority và output inhibit hiện tại được
  giữ nguyên. M6.1 là bench cục bộ STM32 riêng; không clear `output_inhibited`
  hoặc bỏ fault/giả HELLO, seed, Grant để ép runtime hiện có chạy motor.

## 2. Audit project, clock và tài nguyên thực

| Hạng mục đã đọc | Kết quả từ file hiện tại |
|---|---|
| `.project`, `.cproject` | Project `STM32_GPIO_Register`; linked `Shared` → `firmware/common`; Cortex-M4, hard-float FPv4-SP-D16, `STM32F407xx` |
| `STM32_GPIO_Register.ioc` | STM32F407VET6, LQFP100; CubeMX 6.18.1; CubeF4 V1.28.3 |
| HAL trong `Drivers/.../Src/stm32f4xx_hal.c` | 1.8.5; TIM HAL source/header hiện chưa có trong bản driver copy của project |
| `main.c` | `HAL_Init` → safe mock app init → clock → GPIO/USART2 → Demo hoặc advanced runtime; superloop, không RTOS |
| `SystemClock_Config` + `.ioc` | SYSCLK/HCLK/PCLK1/PCLK2 = HSI 16 MHz, AHB/APB đều DIV1; flash latency 0 |
| PLL | HSI /16 ×192 /2 = 96 MHz PLLP; PLLQ /4 = 48 MHz cho RNG; **CPU không chọn PLLP** |
| `stm32_runtime.c`, `runtime_foundation.c` | HAL tick/SysTick 1 ms, LOAD 15999, DWT cycle check; nominal Safety 4 ms, max 5 ms; không chiếm TIMx |
| `stm32f4xx_hal_conf.h` | `HAL_TIM_MODULE_ENABLED` đang comment; không có `htim`, `MX_TIMx_Init`, PWM start hoặc TIM IRQ integration |
| `stm32_uart2.c`, `stm32f4xx_hal_msp.c`, `stm32f4xx_it.c` | USART2 RX interrupt/TX async, IRQ priority 0/0; không DMA integration; giữ nguyên |
| Build profiles | Debug, Release, Profile_O0, Profile_Os, Demo_Comm, Profile_Os_Trace_ON/OFF |

`Demo_Comm` dùng `-Os`, `STM32_DEMO_RUNTIME=1`, diagnostic mode 0 và các optional
profiler/trace OFF. `Profile_Os` giữ đường advanced. Không tự migrate CubeMX/SDK.

| Pin / resource đang dùng | Chủ sở hữu / điều cần giữ |
|---|---|
| PA2 / PA3, AF7 | USART2 TX/RX 115200 8N1, không flow control; không dùng làm PWM/direction |
| PA13 / PA14 | SWDIO / SWCLK; giữ ST-LINK, không đổi sang GPIO |
| PA5 | LED được user hardware-verify; cấu hình bằng register trong USER CODE `main.c`, **không liệt kê trong `.ioc`**; vẫn phải coi đã chiếm |
| NRST, BOOT0, nguồn | Giữ reset/boot/debug; không cấp cho motor |
| SysTick / DWT | HAL timebase và runtime validation; không đổi vì thêm PWM |
| RNG / PLLQ | Seed runtime; không dùng lại clock này làm giả định timer PWM |
| TIM1–TIM14 | Chưa cấu hình trong `.ioc`/active application; không có timer đã dành cho encoder trong source |
| Các GPIO còn lại | Chưa được application gán; **không đồng nghĩa header/board vật lý trống** |

`system_stm32f4xx.c` có template cấu hình GPIOD/FSMC cho external SRAM/SDRAM,
nhưng `DATA_IN_ExtSRAM`/`DATA_IN_ExtSDRAM` không bật trong project hiện tại.
Không coi template đó là pin đang dùng. Không có schematic/pinout đúng revision
STM32_F4VE trong repo để xác nhận linh kiện onboard và chân header.

### Đề xuất PWM sau audit, chưa áp dụng

Chọn **TIM4_CH1 / PD12 / AF2** cho PWMA; dành **TIM4_CH2 / PD13 / AF2** cho PWMB.
AF được đối chiếu bảng 9 DS8626 và macro `GPIO_AF2_TIM4` trong HAL hiện có.
Hai channel chung tần số, duty riêng; không xung đột PA2/PA3, PA5 hay SWD.
Giữ PB6/PB7 cho khả năng I2C1 sau này; không gán encoder trong M6.1.
[ST DS8626, bảng pin/AF](https://www.st.com/resource/en/datasheet/stm32f407ve.pdf).

TIM4 thuộc APB1. Với DIV1 hiện tại, clock timer dự kiến 16 MHz. Đề xuất PWM1,
up-count, active-high, PSC=0, ARR=799: `16 MHz / (1 × 800) = 20 kHz`, CCR ban đầu
0. Duty 10% → CCR=80; 20% → 160. Đây là tính toán cấu hình, chưa phải phép đo
tần số. Không đổi clock SYSCLK/APB hay SysTick; không cần IRQ/DMA PWM. TIM4 không
có chân break như advanced timer: không giả định fault tự cắt PWM bằng phần cứng.
Hai channel PWM không thể đồng thời dùng TIM4 làm encoder-mode sau này.

## 3. Bảng đấu nối đề xuất, chờ xác minh vật lý

**Tên chân dưới đây là tên MCU, không phải số vị trí header. Chưa chân nào được
gán mới trong `.ioc`, firmware hoặc dây thực tế.** Trước triển khai, kiểm silkscreen,
schematic đúng board và continuity khi tắt nguồn; nếu onboard đã dùng thì chọn
lại có giải thích. Không đoán dây màu motor/encoder hoặc chân nút USER.

| STM32 / nguồn đề xuất | TB6612FNG module | Ghi chú |
|---|---|---|
| PD12 AF2 TIM4_CH1 | PWMA | M6.1; safe boot CCR=0, STBY=0 |
| PD0 GPIO output | AIN1 | M6.1; preload LOW trước output mode |
| PD1 GPIO output | AIN2 | M6.1; preload LOW trước output mode |
| PD2 GPIO output | STBY | Dùng chung cả hai kênh; LOW disable toàn driver |
| PD13 AF2 TIM4_CH2 | PWMB | Dự phòng M6.2; M6.1 giữ input LOW, motor B không nối |
| PD3 GPIO output | BIN1 | Dự phòng M6.2; M6.1 giữ LOW |
| PD4 GPIO output | BIN2 | Dự phòng M6.2; M6.1 giữ LOW |
| 3V3 đã đo trên STM32 | VCC logic | Không nhầm với VM hoặc cổng cấp board |
| LM2596 OUT+ đã kiểm | VM | Đề xuất ban đầu khoảng 5.0 V, không quá 6 V cho motor 6 V |
| STM32 GND + LM OUT− / battery return | GND/PGND module | Common GND, đường dòng motor về nguồn riêng khỏi đường tín hiệu |
| Motor A: hai cực cuộn dây đã nhận dạng | AO1/AO2 (có module ghi A01/A02) | Chỉ hai dây motor; encoder chưa nối |
| Motor B | BO1/BO2 | Để trống trong M6.1 |

PD0/PD1 có alternative CAN1/FSMC; PD2 có SDIO; PD3/PD4 có USART2 CTS/RTS/FSMC.
Các chức năng đó chưa bật; USART2 hiện **không flow control**. PD12/PD13 cũng
có FSMC alternatives. Kiểm onboard tải và header vẫn là điều kiện bắt buộc.

Phải kiểm module có buộc STBY lên VCC bằng jumper/pull-up không. Đề xuất pull-down
ngoài khoảng 10 kΩ STBY→GND nếu chưa có mặc định LOW đủ chắc; không giả định đã
có điện trở này. Không tie STBY HIGH. PWM/direction cũng cần mức LOW xác định khi
MCU reset/mất nguồn; kiểm pull-down thực và không để dây input trôi. Pull-down
không thay thế đường ngắt VM thủ công. Chưa xác nhận có E-stop độc lập.

## 4. Nguồn motor và điều kiện trước cấp điện

### Hàng đã có và số đo thật

User xác nhận: STM32F407VET6, hai ESP32, hai GA12-N20 nominal 6 V khoảng 300 RPM
có encoder, hai bánh/gá, TB6612FNG, LM2596 và pack Li-ion tạm 2S1P đã nhận.
02/12: pin khoảng **7 V**, dòng qua tải **1 kΩ khoảng 6.8 mA**. Đây chỉ là tải
nhẹ, không suy ra dòng xả tối đa/BMS/startup/stall. DSN6000AUD chưa xác nhận nhận.
DMM, dây/connector chịu dòng, cầu chì, nút ngắt, điện trở/pull-down, tụ trên module
và nguồn giới hạn dòng cần kiểm thực tế; không coi mọi phụ kiện đã sẵn có.

### Phân biệt chân nguồn driver

VCC logic hoạt động 2.7–5.5 V; VM 2.5–13.5 V. Chọn VCC=3.3 V để cùng logic
STM32; ngưỡng HIGH là 0.7×VCC, nên VCC=5 V không bảo đảm nhận HIGH 3.3 V.
STBY LOW đưa output high-impedance; PWM LOW khi đang drive có thể short-brake,
không tương đương disable. 1.2 A là absolute maximum trung bình/kênh; peak 3.2 A
chỉ single pulse 10 ms. Operating range nêu 1 A khi VM≥4.5 V, không PWM; không
dùng các số này như dòng module được bảo đảm. Kiểm tản nhiệt và dòng thực.
[Toshiba TB6612FNG, mục ratings/control](https://toshiba.semicon-storage.com/info/datasheet_en_20141001.pdf?did=10660).

Motor nominal 6 V là xác nhận của user, chưa có mã winding/datasheet motor chính
xác. Giới hạn VM theo motor, không theo khả năng VM cao hơn của driver. Không
đấu trực tiếp pack 2S vào motor. Nếu cell loại sạc đầy 4.2 V thì 2S có thể lên
8.4 V; cần xác nhận chemistry/charger thực, không coi số đo 7 V là mức tối đa.
PWM thấp cũng không làm điện áp đỉnh của nguồn quá áp trở nên hợp lệ.

Đường nguồn **đề xuất**, chưa đấu:

```text
Pack P+ -> bảo vệ quá dòng đã chọn + điểm ngắt dễ tiếp cận -> LM2596 IN+
Pack P- -----------------------------------------------> LM2596 IN-
LM2596 OUT+ (đo khoảng 5.0 V ban đầu) --------------------> TB6612 VM
LM2596 OUT- -------------------------------------------> TB6612 GND/PGND
STM32 nguồn USB/board đã xác minh -> 3V3 ----------------> TB6612 VCC
STM32 GND ---------------------------------------------> điểm GND chung
TB6612 AO1/AO2 ----------------------------------------> chỉ motor A
```

Không cấp motor qua chân 3V3/5V STM32, ST-LINK hoặc đường USB. Không nối OUT+
LM2596 vào rail USB/3V3. Xác minh module buck common-negative thay vì mặc định
theo nhãn; tránh backfeed giữa các nguồn. Đường dòng motor ngắn, đầu nối chắc,
không dùng đường tín hiệu mảnh/breadboard chưa biết dòng cho công suất.

### LM2596 có đủ cho lượt đầu không?

**Có thể là ứng viên cho một motor không tải ở VM khoảng 5 V, chưa được xác nhận
đủ dòng hoặc ổn áp. Không kết luận đủ cho 6 V, hai motor hoặc tải thực.**
LM2596 là buck, không boost; con số 3 A của IC phụ thuộc thiết kế/tản nhiệt.
TI cho VSAT điển hình 1.16 V tại 3 A và đồ thị dropout thay đổi theo dòng/nhiệt.
Khoảng headroom 7−6=1 V không bảo đảm regulation; module còn tổn hao cuộn cảm,
dây, sụt áp pin. Không dùng “dropout cố định 2 V” cho mọi tải. Mục tiêu 5 V cho
headroom tốt hơn nhưng phải đo khi có tải; pin yếu có thể tiếp tục sụt áp.
[TI LM2596 Rev G, electrical/figure 7-6/thermal](https://www.ti.com/lit/ds/symlink/lm2596.pdf).

Không mặc định module LM2596 thường có chỉnh giới hạn dòng; current-limit nội
bộ không phải current limiter được đặt để bảo vệ motor/TB6612. Duty thấp không
bảo đảm dòng đỉnh nhỏ khi motor chưa quay. Nếu không có giới hạn dòng đã xác minh,
cần thông số startup/stall và bảo vệ phối hợp trước thử motor; có thể dùng nguồn
giới hạn dòng sẵn có để xác minh. Chỉ cân nhắc bổ sung thiết bị khi đây là blocker,
không mua buck khác chỉ vì chưa thử module hiện có.

### Kiểm tra bằng DMM, chưa nối driver/motor

1. Ngắt mọi nguồn. Kiểm cực pin/IN/OUT, dây tuột/chạm, giá trị/rating tụ và
   bảo vệ; continuity chỉ khi không có điện. Kiểm đồng hồ/dây đo còn tốt.
2. DMM ở **DC volts**, que đen COM/đỏ VΩ, đo song song pin rồi OUT+/OUT−.
   Không đặt chế độ đo dòng trực tiếp ngang pin hoặc ngang output buck.
3. Chỉ nối pin→LM2596 qua điểm ngắt/bảo vệ; driver/motor vẫn rời. Chỉnh biến trở
   chậm tới khoảng **5.0 V**, xác nhận cực tính. Ghi Vin/Vout; output >6 V hoặc
   không điều chỉnh ổn định thì dừng, chưa nối driver.
4. Nếu dùng lại tải 1 kΩ còn tốt, ở 5 V tính ra khoảng 5 mA/25 mW, **chỉ kiểm
   light-load**, không chứng minh motor-start. Tải nặng hơn phải có rating và
   giới hạn dòng phù hợp, không tự nối điện trở chưa biết công suất.
5. Ngắt pin, chờ tụ xả và đo điện áp gần 0 trước thay dây. Khi đã đủ điều kiện
   thử motor, đo Vin tại IN và VM ngay driver lúc khởi động/chạy; kiểm sụt áp,
   nóng/reset. DMM không bắt được mọi ripple/transient hoặc peak startup.
   Không có scope/current capture thì ghi rõ chưa đo các đại lượng đó.

Thông tin cần để chốt dòng: mã cell/chemistry, cấu hình 2S1P, datasheet dòng liên
tục/pulse và sức khỏe cell, BMS có thật hay không/rating/cutoff, dây/connector/
cầu chì; mã winding motor, no-load/rated/startup/stall ở điện áp định dùng và
điều kiện xung; module buck/driver linh kiện, tản nhiệt, khả năng tải. 1P không
cộng dòng như hai cell song song. Không cố kẹt trục trên pin để “đo stall”.
Toshiba cũng lưu ý back-EMF khi dừng/đảo chiều: không giả định buck hấp thụ năng
lượng trả về; kiểm tụ bypass/bulk gần VM/VCC theo application circuit và module.
[Toshiba, application/handling](https://toshiba.semicon-storage.com/info/datasheet_en_20141001.pdf?did=10660).

### Trình tự nguồn đề xuất cho bench

- Đấu dây khi tất cả nguồn OFF; motor/VM rời trong lần kiểm logic đầu. Nối GND
  chung trước. Kiểm pull-down STBY và đường ngắt VM hoạt động độc lập phần mềm.
- Bật STM32 và VCC logic cùng rail 3V3 đã đo; xác nhận STBY LOW, PWM inactive,
  direction LOW. Không đưa logic HIGH vào driver chưa có VCC.
- Sau khi đã kiểm buck và ngắt lại nguồn để nối dây: motor không tải/bánh kê,
  STBY LOW, bật nguồn motor VM **sau** logic. Đo lại VM trước explicit enable.
- Dừng bình thường: STOP/disable → STBY LOW, PWM inactive → đợi bánh dừng →
  ngắt VM/pack → đo tụ đã xả → tắt logic/STM32. Lỗi/chạm/nóng/motion bất ngờ:
  ngắt VM ngay; không chờ firmware hoặc chạm/đổi dây khi có điện.
- Cầu chì đặt gần pack và ngắt thủ công phải phù hợp dây/dòng startup, không
  chọn trị số khi chưa có dữ liệu. BMS/chống nhiệt driver không thay cầu chì hay
  E-stop. Chỉ mở test motor khi bảo vệ dòng, cách ngắt và default STBY đã xác minh.

## 5. Kế hoạch firmware nhỏ nhất, chưa viết code

1. Tạo profile **đề xuất** `M6_Motor_Bench`, mặc định không bật trong các profile
   hiện có. Entry bench cục bộ riêng, giữ clock HSI 16 MHz/PA5/SWD; không gọi
   Grant/UART runtime hoặc tạo command từ ESP32. Giữ USART2 config gốc, tách dây
   Bridge trong lượt bench. Không đổi M1/M2 hay protocol để chạy bài thử này.
2. Sau khi chốt pin vật lý, cập nhật `.ioc` tối thiểu GPIO/TIM4; kiểm diff code
   generation trên bản sao trước. Bổ sung TIM HAL/TIMEx C/H từ **đúng CubeF4
   V1.28.3 / HAL1.8.5**, bật HAL_TIM và build source tương ứng. Hiện project chưa
   chứa chúng; không chỉ uncomment HAL_TIM rồi coi là đủ. USER CODE chỉ hook
   init/step/disable; không ghi đè PA5 thủ công, USART2, clock/IRQ hoặc RNG owner.
3. Module đề xuất `tb6612_motor.c/.h`: static context, HAL GPIO/TIM; API nhỏ
   tương đương `init_safe`, `enable`, `set_direction_a`, `set_duty_a`, `stop_a`,
   `disable_all`. Input enum direction, duty `uint16_t` permille (0..1000),
   invalid/out-of-range → safe/error, không suy ra PWM từ mock ±1.
4. Khởi tạo: preload LOW trước output/AF, STBY LOW trước start timer, CCR=0,
   kiểm HAL status. PWM chỉ chạy nền với compare 0 khi disabled; enable chỉ từ
   một yêu cầu cục bộ mới khi mọi điều kiện bench đạt, không tự chạy khi boot.
5. STOP/fault/expiry thắng request hướng cùng lượt; disable STBY LOW trước,
   xóa duty/pending direction và request cũ. M6.1 `stop_a` có thể disable toàn
   driver vì B không nối. STBY chung: M6.2 phải thiết kế per-channel STOP theo
   truth table để không vô ý dừng B; fault/disable_all vẫn cắt cả hai.
6. Đảo chiều: dừng/disable trước, chờ rotor dừng thực rồi nhận thao tác mới;
   không tự đảo khi còn quay, không dùng blocking `HAL_Delay` trong vòng điều
   khiển. Dead-time trong IC không chứng minh motor/gear đã dừng. Chưa encoder
   nên operator xác nhận quan sát dừng, không coi một delay tùy ý là phép đo.
7. Bench runner nhận thao tác operator cục bộ đã xác minh, có expiry unsigned
   wrap-safe, đề xuất lease tối đa 200 ms và pulse đầu tối đa 100 ms; không tự
   refresh lease bằng giá trị command cũ. Test đầu duty 10%, cap đề xuất 20%;
   nếu motor không quay thì STOP, không giữ stalled hoặc tăng duty mù quáng.
   Các số này là giới hạn thử đề xuất, không chứng minh dòng/sức kéo an toàn.
8. Cách tạo thao tác còn phải chốt: kiểm board có nút USER thật/pin/polarity;
   nếu dùng nút, cần cạnh nhấn mới và nhả về STOP, held-through-reset không chạy.
   Không dùng NRST làm input chạy; không thêm lệnh vào USART2/protocol. Không dùng
   debugger sửa `g_stm32_app_status`/gọi hàm làm quyền chạy. Chưa chốt input thì
   chỉ triển khai/đo safe outputs, chưa enable motor. Cần mất input → expiry,
   lỗi latch → explicit thao tác mới; reconnect/reset không tự tiếp tục pulse.
9. Reuse các bất biến STOP ưu tiên, timeout, fault latch và arithmetic thời gian
   đã kiểm; **không tuyên bố bench đang được FSM Grant/Epoch bảo vệ**. `safety_fsm`
   hiện sở hữu `mock_motor_t`, output inhibit một chiều và không có un-inhibit
   API; tích hợp backend thật vào đường Safety là milestone sau. Error/fatal
   bench phải gọi disable phần cứng trước vòng halt, không chỉ ghi mock status.

Host tests cần thêm **ở bước triển khai**, chưa có trong audit: safe init/HAL
failure, duty/enum invalid, enable chưa đủ điều kiện, STOP thắng hướng, timeout
đúng biên và tick wrap, fault/rearm không replay, reset held input, thứ tự disable
trước đổi chiều. Mock HAL ghi thứ tự GPIO/CCR, không chỉ so một giá trị cuối.
Không claim phần mềm xử lý timeout nếu CPU treo hoặc debugger halt: PWM có thể
tiếp tục/đứng mức HIGH. Lúc đó cần ngắt VM; chưa có hardware watchdog/interlock
được xác minh. Không đặt breakpoint/step khi VM đang bật để thử chức năng dừng.

## 6. Build / host test đã chạy và lệnh tái kiểm

Phiên audit chạy lại trên source base `6b8ce5d`, không thêm test/code motor:

| Verification 02/12 | Kết quả thực, normal và ASan/UBSan |
|---|---|
| `tests/protocol` | 17 tests / 1344177 checks + observation 8 / 401532, PASS mỗi run |
| `tests/control` | 25 tests / 22132 checks, PASS mỗi run |
| `tests/stm32_app` | 5 tests / 150304 checks, PASS mỗi run |
| `tests/demo_runtime` | 34 scenarios / 141687 checks, PASS mỗi run; profile/link isolation PASS |

```bash
cd ~/Projects/graduation-thesis-wheelchair
for suite in protocol control stm32_app demo_runtime; do
  make -C "tests/$suite" test sanitize || exit 1
done
```

Build target bằng CubeIDE 2.2.0 / bundled GNU Arm 14.3.rel1, **bản sao tracked
STM32 và common dưới `/tmp`**, không ghi đè ELF/config đang dùng trên board:

```bash
cd ~/Projects/graduation-thesis-wheelchair
TASK_M6_BUILD=$(mktemp -d /tmp/m6-audit-build.XXXXXX)
git ls-files -z firmware/stm32_controller firmware/common |
  tar --null -T - -cf - | tar -xf - -C "$TASK_M6_BUILD"
/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration "$TASK_M6_BUILD/eclipse-config" \
  -data "$TASK_M6_BUILD/workspace" \
  -import "$TASK_M6_BUILD/firmware/stm32_controller" \
  -cleanBuild STM32_GPIO_Register/Demo_Comm \
  -cleanBuild STM32_GPIO_Register/Profile_Os
```

Lệnh copy dùng **nội dung working tree** của các file tracked; khi triển khai có
file mới chưa tracked cần đưa chúng vào bản sao riêng trước build, không tự `git add`.
Không có profile M6_Motor_Bench để build trong audit này.

| Build hiện tại | errors / warnings | text / data / bss (bytes) |
|---|---|---|
| Demo_Comm | 0 / 0 | 29708 / 16 / 9368 |
| Profile_Os | 0 / 0 | 35516 / 16 / 10232 |

Build không có `-configuration` ban đầu dừng vì Eclipse config mặc định ngoài
sandbox không writable; chạy lại với config `/tmp` thành công. Không sửa cài đặt
IDE toàn cục. Logs/manifest/bản build phiên này: `/tmp/m6_audit_fpq2od1j/`
(`logs/target_retry.log`, `logs/host_*.log`, `manifest.txt`); `/tmp` không phải
kho lưu lâu dài. Đây là build **runtime mock hiện tại**, không phải motor build.

## 7. Quy trình hardware sau triển khai — tất cả hiện CHƯA CHẠY

Mỗi bước chỉ chuyển tiếp khi bước trước đạt; expected dưới đây không phải result.
User tự thực hiện flash/nguồn theo phiên phần cứng được cho phép; audit không
gửi lệnh tới ST-LINK, serial, thiết bị hoặc pin.

| Bước | Thao tác | Expected / điều kiện chuyển bước | Actual |
|---|---|---|---|
| H0 | Chốt header, module, input cục bộ, dòng/bảo vệ và default STBY | Hoàn tất các blocker mục 8; tách ESP32/encoder/motor B | NOT RUN |
| H1 | Build profile M6 mới + host tests + regression hiện có | 0 lỗi; có firmware motor cụ thể để kiểm, safe default | NOT RUN |
| H2 | Ngắt VM/motor, flash STM32 bằng CubeIDE/ST-LINK sau cho phép | Đúng ELF/profile; ghi hash/build tag, không flash nhầm Demo_Comm | NOT RUN |
| H3 | Chỉ cấp STM32 + VCC, chưa cấp VM | STBY≈0 V, direction LOW, PWM inactive; motor không thể enable tự phát | NOT RUN |
| H4 | Kiểm logic không motor/VM; thử input, STOP và expiry | Scope/logic analyzer nếu có: PWM≈20 kHz, duty đúng, disable trước đổi chiều; DMM chỉ xác minh mức tĩnh/giá trị trung bình, chưa chứng minh waveform/glitch | NOT RUN |
| H5 | LM2596 riêng, DMM theo mục 4 | Cực đúng, Vout≈5.0 V ổn; ghi Vin/Vout; light-load không chứng minh startup | NOT RUN |
| H6 | Tắt nguồn, nối logic/GND/VM và motor A theo bảng; kê bánh, không tải | Kiểm hai lần cực, pull-down, cầu chì/giới hạn dòng/điểm ngắt; motor B rời | NOT RUN |
| H7 | Logic trước, STBY LOW; VM sau; đo rail trước enable | Không quay khi chưa explicit enable, không reset/nóng/sụt rail bất thường | NOT RUN |
| H8 | Thao tác mới tiến, pulse≤100 ms, duty 10%, cap≤20% đã chốt | Quan sát chiều; đo Vin/VM/dòng bằng thiết bị phù hợp; nếu chưa quay thì STOP, không giữ stalled | NOT RUN |
| H9 | STOP trong pulse, STOP cùng request hướng, thả input | STBY LOW/output disable; ghi thời điểm tín hiệu và bánh dừng riêng; coast không bảo đảm bánh đứng ngay | NOT RUN |
| H10 | Đợi bánh dừng, yêu cầu mới để lùi | Disable trước đảo; motor quay ngược có kiểm soát; không tự phát lại hướng cũ | NOT RUN |
| H11 | Ngừng refresh/giả mất input, fault và thử reset/startup có kiểm soát | Lease hết≤200 ms + một lượt service theo thiết kế; fault/reset disable, cần thao tác mới; ghi độ trễ thật nếu đo được | NOT RUN |
| H12 | Power-down theo mục 4; lặp startup không tác động input | Không tự chạy; STBY LOW trong reset/lúc MCU chưa init | NOT RUN |
| H13 | Chỉ sau M6.1 đạt và đủ dòng/nhiệt, thêm motor B | Thử độc lập từng kênh trước hai kênh; xác minh STBY chung và tổng dòng startup | NOT RUN |

Không cố short/stall motor hoặc cắt logic trước VM để tạo fault khi chưa có
interlock đã kiểm. Đo logic reset trước khi nối motor; test reset motor về sau
phải có người sẵn ngắt VM. Nếu không quay ở mức thử thấp, đó chưa chứng minh
firmware sai: kiểm rail/coil/STBY/PWM rồi chốt thử tiếp theo từ dữ liệu.
Biên bản cần actual Vin/VM/VCC, pin map, duty/tần số (nếu đo), hướng, STOP,
timeout/reset, thời lượng và nhiệt; không điền PASS từ expected hay từ host build.

## 8. Blocker, quyết định còn mở và bước kế tiếp

- **Trước chốt code pin:** đúng header/revision board, tải onboard trên PD0–4,
  PD12/13; pin/polarity và khả năng dùng nút local thật. Đề xuất pin chưa duyệt/
  chưa đo; chưa có wiring thật nào được chứng nhận.
- **Trước motor power-up:** mã motor/startup-stall và cell/BMS; LM2596 điều
  chỉnh được và chịu tải; VCC/VM/pull-down STBY; đường cắt VM/bảo vệ dòng, dây,
  connector/tụ. Nếu dữ liệu chưa đủ, dừng ở signal-only, không kết luận nguồn đủ.
- **Sau M6.1:** dòng và tản nhiệt hai motor, per-channel STOP, cơ khí và chiều
  bánh để M6.2/M6.3. Encoder/PI/odometry, E-stop độc lập, IWDG, positive Grant
  commit/ACK/ARM/RUN hardware, timing/stack và Bridge motor control vẫn chưa
  verified. RF stale/availability/monitor observations giữ nguyên ở V5.3.1.

**Một bước triển khai kế tiếp được khuyến nghị:** làm M6.1 profile bench STM32
riêng + module TB6612 safe-init/PWM/STOP tối thiểu sau khi xác minh pin/input;
nghiệm thu output với VM ngắt trước, chỉ thử một motor khi gate nguồn đã đạt.
Không cần hoàn tất tối ưu RF để bắt đầu bước signal-only này.
