# M6.1 — Single-motor bench STM32F407 / TB6612FNG

Cập nhật 03/12/2026 · `feature/demo-runtime` · base `a210db5`.
**CONDITIONAL HARDWARE PASS — single-motor bench functionality**, theo kết quả
người dùng xác nhận trong yêu cầu checkpoint ngày 03/12. Không phải full Hardware
PASS, nghiệm thu safety hoặc tích hợp wheelchair. Codex không flash/truy cập SWD
hay kích hoạt motor trong phiên checkpoint này. Phần triển khai ban đầu ngày
02/12 và [audit M6](../hardware/M6_STM32_MOTOR_BRINGUP_AUDIT.md) giữ giá trị lịch sử.

## Checkpoint hardware user-confirmed — 03/12/2026

### Thiết lập và kết quả thật

| Hạng mục | Bằng chứng người dùng xác nhận |
|---|---|
| Phần cứng | STM32F407VET6, TB6612FNG Channel A, GA12-N20 DC motor |
| Nguồn | Pack Li-ion 2S1P → LM2596 chỉnh nominal 5 V → VM; VCC=3.3 V |
| Wiring đã dùng | PD0=AIN1; PD1=AIN2; PD2=STBY với pull-down ngoài 10 kΩ; PD12=TIM4_CH1/AF2/PWMA |
| Cách ly | Motor B và encoder không nối |
| Build VM-enabled | `M6_Motor_Bench`, `M6_BENCH_ALLOW_VM=1`: PASS, 0 errors/0 warnings |
| Flash và khởi động | Flash với VM ngắt; safe boot/reset logical state PASS; powered idle PASS |
| Local input | STM32CubeProgrammer CLI v2.23.0, SWD HOTPLUG read/write PASS; `tick_ms` tăng giữa các lần đọc |
| Logical commands | ENABLE/FORWARD/REVERSE/STOP PASS; duplicate sequence rejection PASS |
| Duty 10% (`M6_DUTY_PERMILLE=100`) | Không quan sát thấy motor chuyển động; chưa xác nhận nguyên nhân |
| Duty 20% (`M6_DUTY_PERMILLE=200`) | User đổi duty, rebuild/flash thành công, thấy motor quay FORWARD và REVERSE |
| Chiều và kết thúc pulse | User xác nhận hai chiều quay ngược nhau và tự dừng sau mỗi pulse |
| LED ngoài | User đã tháo; không dùng LED làm bằng chứng của lượt hiện tại |

Cấu hình được ghi nhận: PWM **20 kHz configured**, PSC=0, ARR=799,
CCR1=160 **expected** khi pulse20%, pulse **100 ms configured**, ENABLE timeout
5000 ms; cap duty vẫn20%. Đây là cấu hình/tính toán, không phải waveform hay
thời gian được đo. Tự dừng sau pulse là quan sát motor, không chứng minh STOP
giữa pulse hoặc latency ngắt công suất. Không suy ra nguyên nhân không quay10%.

Không có raw capture, số lượt lặp, hash ELF đã flash hoặc số đo tải động được
cung cấp kèm yêu cầu này; không tự dựng lại. Net A đã được dùng theo xác nhận
trên; số vị trí header/schematic board revision vẫn chưa lưu. Nút USER, PD3/PD4/
PD13 và encoder chưa được nghiệm thu. Không suy ra mọi preflight nguồn đã đạt
từ việc motor quay được. Số đo pin≈7 V/6.8 mA qua1kΩ vẫn chỉ là light-load.

### Giới hạn còn mở

- **STOP trong một pulse đang cấp công suất chưa hardware-verified**. Logical
  STOP PASS và host STOP PASS không thay thế phép thử này.
- Chưa đo waveform/tần số/duty thực, pulse duration, latency STOP hoặc WCET.
- Chưa đo dòng motor, startup/stall hay điện áp nguồn dưới tải động; chưa xác
  nhận mức bảo vệ quá dòng phù hợp. Không chứng nhận BMS/LM2596/driver đủ tải.
- Chưa có encoder, dual-motor, PI, odometry hoặc Grant/Epoch motor integration.
- HOTPLUG cho thấy firmware chạy giữa các accesses; không chứng minh không có
  transient interruption. Timeout phần mềm không bảo vệ CPU treo/halt/tick frozen.
- Không nâng kết quả giới hạn này thành full Hardware PASS hoặc physical safety.

### Hồi quy checkpoint 03/12

Duty hiện tại20% cần CCR160 ở test runner; adapter test10%/CCR80 vẫn giữ để
kiểm nhiều duty. Profile checker chấp nhận **VM=1 chỉ ở bench C profile**, đồng
thời kiểm fallback header VM=0, các profile cũ và `.ioc` không đổi về ngữ nghĩa.
STOP/fault/disarm, pulse100ms, ENABLE5000ms và cap20% không bị nới lỏng.

| Verification do Codex chạy lại 03/12 (không phần cứng) | Actual result |
|---|---|
| M6 host | 805 checks mỗi run, normal +ASan/UBSan PASS |
| Protocol / observation codec | 17/1344177 +8/401532 checks mỗi run, normal +sanitizers PASS |
| Control / stm32_app | 25/22132 và5/150304 mỗi run, normal +sanitizers PASS |
| demo_runtime | 34 scenarios/141687 checks mỗi run, normal +sanitizers PASS |
| M6_Motor_Bench VM=1, duty20% | BUILD PASS, 0 errors/0 warnings; text/data/bss6032/12/1708 |
| Demo_Comm / Profile_Os | BUILD PASS, 0/0; text/data/bss29708/16/9368 và35516/16/10232 |
| ELF isolation | M6 có motor/mailbox, không runtime/Grant/UART authority; hai profile cũ không motor |

Build dùng bản sao source riêng, không đè working ELF/config trên board. Logs
`/tmp/m61_checkpoint_2iuu904g/logs/{host_*.log,target.log}` chỉ là lưu tạm;
không suy ra hash firmware của lượt user-flashed từ build mới này.

## 1. Profile và hành vi đã triển khai

- Profile mới `M6_Motor_Bench`, entry `M6Bench/Src/bench_main.c`; không dùng main,
  ISR adapter, FSM hoặc Grant/UART runtime cũ. `.ioc`, Core và các profile cũ giữ
  nguyên. Code HAL pin/TIM nằm riêng trong M6Bench; **không regenerate CubeMX**.
- HAL TIM/TIMEx từ CubeF4 V1.28.3 / HAL1.8.5 cài sẵn, nguyên bản; license/hash
  trong [Vendor](../../firmware/stm32_controller/M6Bench/Vendor/README.md).
  `HAL_TIM_MODULE_ENABLED` chỉ define ở profile M6, không sửa HAL config chung.
- Header fallback `M6_BENCH_ALLOW_VM=0`: **STBY luôn LOW**, boot/reset PWM=0. Có thể phát
  xung direction/PWM để kiểm signal-only sau khi đã xác minh header, VM vẫn rời.
  State `PULSE`/`running=1` trong mode này chỉ là xung logic, không phải motor quay.
- Profile checkpoint hiện có C compiler symbol `M6_BENCH_ALLOW_VM=1`, như
  artifact user đã thử. Muốn quay lại signal-only: bỏ override này hoặc đặt0 rồi
  rebuild riêng profile. ENABLE/hướng mới vẫn bắt buộc; boot/reset không tự chạy.
  Không sửa ELF/RAM để bypass gate. Flag không chứng minh preflight đã PASS.
- `tb_motor_enable()` chỉ arm logic: STBY LOW, CCR=0. Một request hướng mới sau
  ENABLE tạo xung **20%**, tối đa **100 ms**, không tự lặp. API từ chối duty 0
  hoặc >20%, enum sai, run chưa enable hoặc run khi đang chạy; đưa output safe.
- STOP/DISABLE/expiry hạ STBY trước, xóa compare cả shadow preload rồi hạ direction;
  disarm, cần ENABLE mới. Không tự đảo chiều hay tự enable sau reset/timeout.
  Fault latch không clear bằng mailbox; cần sửa nguyên nhân và reset/re-init.
- Idle arm window **5 s** chỉ dành cho thao tác operator SWD; trong cửa sổ này
  STBY vẫn LOW/PWM=0. Đây là điều chỉnh so với lease 200 ms đề xuất trong audit,
  giúp thao tác local thủ công; **thời gian drive vẫn chỉ 100 ms**, không gia hạn
  bằng request trùng hoặc request mới trong khi đang pulse.

Clock giữ cùng `main.c`: HSI SYSCLK/HCLK/PCLK1/PCLK2=16 MHz, DIV1. PLLP 96 MHz
không được chọn làm CPU clock. TIM4 APB1 DIV1 → 16 MHz; PSC=0, ARR=799,
PWM1 active-high: `f=16000000/((0+1)*(799+1))=20000 Hz`, period 50 µs.
Duty hiện tại20%=CCR1 160 (10 µs HIGH theo tính toán); 10%=80 là thử trước đó.
Cap20% giữ nguyên. Start compare=0; chỉ CH1, không IRQ/DMA.
Driver từ chối init nếu core/PCLK1 khác 16 MHz hoặc APB1 không DIV1.
Các con số trên là tính toán từ config, chưa phải phép đo waveform.

## 2. Bảng chân phải xác minh trước flash/đấu dây

Ngày03/12 user xác nhận wiring Channel A đã dùng ở checkpoint phía trên. Bảng
vẫn đánh dấu số vị trí header chưa cung cấp; đây không phủ nhận net A đã hoạt
động. Khi thay board/dây, xác minh lại và không suy rộng sang chân B/encoder.

Tên MCU và PD12 AF2/TIM4_CH1 đối chiếu DS8626. Số header không suy ra từ thứ tự
chân IC; dùng schematic/pinout **đúng revision board** và continuity khi tắt nguồn.
[ST DS8626, pin definitions và AF](https://www.st.com/resource/en/datasheet/stm32f407ve.pdf).

| MCU / chức năng dự kiến | TB6612 / điểm nối | Vị trí header board thực | Mức safe cần đo |
|---|---|---|---|
| PD12 AF2 / TIM4_CH1 | PWMA | **UNVERIFIED** | Boot/idle 0 V, sau pulse về LOW |
| PD0 / GPIO output | AIN1 | **UNVERIFIED** | LOW boot/STOP; HIGH trong forward pulse |
| PD1 / GPIO output | AIN2 | **UNVERIFIED** | LOW boot/STOP; HIGH trong reverse pulse |
| PD2 / GPIO output | STBY + pull-down ngoài10kΩ đã dùng | **UNVERIFIED** | LOW boot/idle/STOP; signal-only luôn LOW |
| PD3 / GPIO output | BIN1 | **UNVERIFIED** | LOW, B chưa nối |
| PD4 / GPIO output | BIN2 | **UNVERIFIED** | LOW, B chưa nối |
| PD13 / GPIO output (future TIM4_CH2 AF2) | PWMB | **UNVERIFIED** | LOW; M6.1 không bật PWM CH2 |
| Rail 3V3 của STM32 đã đo | VCC logic | **UNVERIFIED** | Khoảng 3.3 V so với GND |
| GND STM32 + LM OUT− + driver GND/PGND | GND chung | **UNVERIFIED** | Continuity khi OFF, common reference khi ON |
| LM2596 OUT+ | VM | Không có chỉ số header | Đã nối ở lượt powered, nominal5 V; chưa đo dưới tải động |
| Hai dây cuộn motor A đã nhận dạng | AO1/AO2 | **UNVERIFIED** | Không nối nhầm encoder; BO1/BO2 để trống |

Forward là quy ước điện AIN1=HIGH/AIN2=LOW, không bảo đảm chiều cơ khí thực.
Giữ PA2/PA3 USART2, PA5 diagnostic output, PA13/PA14 SWD; LED ngoài đã tháo.
PD3/PD4 không được dùng CTS/RTS ở
bench. Kiểm pin tải onboard, module STBY jumper/pull-up và external pull-down
STBY; không nối STBY cố định HIGH. Không có sơ đồ board/module thực được xác nhận.

## 3. Kiểm tra bằng đồng hồ, VM và motor còn ngắt

1. Tắt USB/ST-LINK nguồn, tháo pin/LM và driver. Xác định revision board, net
   header theo schematic đúng board. Dùng continuity để đối chiếu từng PD trong
   bảng với điểm net tương ứng đã biết. Không dùng continuity khi cấp điện; nếu
   chưa có điểm đối chiếu/schematic thì ghi UNVERIFIED và dừng trước flash/đấu dây.
2. Kiểm không chạm giữa header/net với chân liền kề/rail; tụ có thể làm số đo
   resistance thay đổi nên không suy ra short chỉ từ tiếng beep thoáng qua.
   Dùng điểm test/header dễ tiếp cận; tránh chọc que đo gây cầu nối giữa chân IC.
3. Khi pin map đạt, mới đến lượt flash **được bạn cho phép riêng**. Chỉ cấp nguồn
   STM32 đã dùng thành công; driver VM/motor vẫn rời. DMM DC volts: đen COM/GND,
   đỏ VΩ. Đo rail3V3, PD2, PD12, PD0/PD1 và PD3/PD4/PD13. Boot/STOP phải LOW;
   rail3V3 khoảng3.3 V. Reset phải về LOW, không có xung tự phát theo phép đo.
4. DMM không chứng minh không có glitch nhanh hoặc đo chính xác pulse100ms/
   PWM20kHz. Có scope/logic analyzer thì kiểm waveform, direction và STBY khi
   reset/STOP; không có thì ghi phần này NOT MEASURED, không tăng thời gian
   xung chỉ để DMM dễ đọc. Scope/host tests cũng không thay phép đo công suất.
5. Tắt nguồn để nối logic/GND TB6612, VM vẫn ngắt; cấp lại STM32+VCC, đo **ngay
   tại module** VCC–GND và STBY–GND. Xác minh STBY không bị module kéo HIGH khi
   reset/MCU chưa init. Đo các net ở hai đầu để bắt nhầm dây/đứt dây.
6. LM2596 thử riêng, driver rời: đo Vin và OUT+/OUT−, chỉnh khoảng5.0 V, kiểm
   cực tính rồi ngắt/chờ tụ xả trước nối. DMM luôn volts khi đo ngang nguồn;
   không đặt thang ampere ngang pin/buck. Tải1kΩ chỉ là light-load check.

Chỉ nối VM khi đã chốt cell/BMS, startup/stall motor hoặc nguồn giới hạn dòng
phù hợp, khả năng module LM dưới tải, dây/connector, bảo vệ quá dòng và điểm
ngắt VM dễ tiếp cận. Số đo pin≈7 V/6.8 mA qua1kΩ không chứng minh các điều kiện đó.
Không đấu pin2S trực tiếp motor6 V. Xem đầy đủ [power preflight/order](../hardware/M6_STM32_MOTOR_BRINGUP_AUDIT.md#4-nguồn-motor-và-điều-kiện-trước-cấp-điện).

## 4. Trigger local SWD, không tự chạy

Hai input **chỉ thuộc bench này**, không phải API production/Grant:

- `g_m6_bench_input.stop`: boot/reset=1; mọi giá trị khác0 là STOP cấp mức,
  ưu tiên hơn request hướng/ENABLE. Giữ1 đến khi status disabled/PWM0. Nhả0
  không tự chạy hoặc khôi phục command cũ.
- `g_m6_bench_input.request`: boot/reset=0, word32 aligned
  `(sequence << 8) | command`. Sequence tăng1..0xFFFFFF; không wrap (reset mở
  phiên mới). Command: ENABLE1, FORWARD2, REVERSE3, STOP4, DISABLE5.
  Mỗi word ghi nguyên tử bằng một SWD write32; không sửa byte/từng field riêng.
- Main không ghi đè request; nó publish `acknowledged`, `last_sequence`, state,
  reason, enabled/running/allow_vm/compare/tick_ms ở `g_m6_bench_status`.
  Status chỉ đọc; snapshot nhiều field không atomic khi CPU chạy.

State0=DISABLED,1=ENABLED,2=PULSE,3=FAULT. STOP/DISABLE command có hiệu lực kể cả
sequence cũ; command thường phải mới. Không queue hay auto-retry; timeout thắng
request cùng lượt. Không gọi hàm trong debugger hoặc sửa FSM/status để chạy.

Để tái kiểm signal-only, **VM rời và rebuild với override allow_vm=0** trước
(profile checkpoint hiện tại là VM=1):

1. Core chạy tự do; đọc status version `0x00060101`, allow_vm0, compare0,
   DISABLED. Dùng tick để quan sát tiến triển; LED ngoài đã tháo.
2. Ghi stop=0. Ghi request `0x101` (seq1 ENABLE), đợi acknowledged=0x101 và
   stateENABLED/compare0; trong vòng5s ghi `0x202` (seq2 FORWARD).
3. Pulse compare160, giới hạn100ms theo config; về DISABLED/compare0, STBY vẫn0. Không ghi lại
   `0x202` để retry; muốn thử lại phải dùng sequence mới và ENABLE mới.
4. Khi rotor đã dừng (về sau lúc motor có nguồn): `0x301` ENABLE rồi `0x403`
   REVERSE. Không tự đảo chiều theo timer. Ghi stop=1 hoặc request STOP/DISABLE
   với word mới để dừng; giữ STOP level đến khi thấy output disabled.

Với VM có nguồn, phải dùng client SWD đã xác minh **không halt/reset core** và
không đặt breakpoint/step/suspend. CubeProgrammer HOTPLUG được ST mô tả cho cập
nhật RAM khi application chạy; help bản cài cũng có HOTPLUG, `-w32`, `-r32`.
User đã xác nhận CLI v2.23.0 HOTPLUG read/write và tick tiến giữa accesses;
không coi đó là phép đo zero transient interruption.
[ST CubeProgrammer CLI](https://dev.st.com/stm32cube-docs/prog/2.23.0/en/docs/markup/CubeProg_Command_Lines.html).

Ví dụ lệnh **user-operated**, chỉ sau cấp phép hardware, không phải lệnh Codex đã
chạy. Lấy địa chỉ từ đúng ELF đã flash; không copy địa chỉ từ lần build khác.
Đóng debugger/client khác trước khi dùng cùng ST-LINK. Tất cả ví dụ ban đầu với
VM rời; không dùng NORMAL/UR hoặc lệnh reset/halt/flash để gửi trigger.

```bash
# Thay ELF và STLINK_SN bằng giá trị bạn đã xác minh, không chạy nguyên placeholder.
ELF='/absolute/path/to/STM32_GPIO_Register_M6_Motor_Bench.elf'
STLINK_SN='REPLACE_WITH_VERIFIED_STLINK_SERIAL'
M6_CLI=(/opt/st/stm32cubeide_2.2.0/plugins/com.st.stm32cube.ide.mcu.externaltools.cubeprogrammer.linux64_*/tools/bin/STM32_Programmer_CLI)
M6_NM=(/opt/st/stm32cubeide_2.2.0/plugins/com.st.stm32cube.ide.mcu.externaltools.gnu-tools-for-stm32.*/tools/bin/arm-none-eabi-nm)
INPUT_ADDR=$("${M6_NM[0]}" "$ELF" | awk '$3=="g_m6_bench_input" {print "0x"$1}')
STATUS_ADDR=$("${M6_NM[0]}" "$ELF" | awk '$3=="g_m6_bench_status" {print "0x"$1}')
test -n "$INPUT_ADDR" && test -n "$STATUS_ADDR" || exit 1
REQUEST_ADDR=$(printf '0x%x' "$((INPUT_ADDR+4))")
"${M6_CLI[0]}" -c port=SWD sn="$STLINK_SN" mode=HOTPLUG -r32 "$STATUS_ADDR" 40
# Nhả STOP, rồi ENABLE. Sau đó phải đọc thấy acknowledged/state đạt như trên.
"${M6_CLI[0]}" -c port=SWD sn="$STLINK_SN" mode=HOTPLUG -w32 "$INPUT_ADDR" 0
"${M6_CLI[0]}" -c port=SWD sn="$STLINK_SN" mode=HOTPLUG -w32 "$REQUEST_ADDR" 0x101
```

Gửi forward chỉ khi đã thấy ENABLE được xử lý và còn trong cửa sổ5s:

```bash
"${M6_CLI[0]}" -c port=SWD sn="$STLINK_SN" mode=HOTPLUG -w32 "$REQUEST_ADDR" 0x202
# STOP cấp mức, không cần sequence và không chờ pulse kết thúc:
"${M6_CLI[0]}" -c port=SWD sn="$STLINK_SN" mode=HOTPLUG -w32 "$INPUT_ADDR" 1
```

Không coi client CLI có latency đủ ngắn để chứng minh STOP giữa pulse100ms.
Nếu chưa inject STOP kịp bằng client không-halt, ghi test đó NOT RUN; cần client
đã kiểm/tín hiệu capture để đo. Mất SWD không refresh pulse, motor tự timeout
khi superloop/tick còn chạy. CPU treo/tick frozen/debugger halt **không được bảo
vệ bằng timeout phần mềm**; PWM có thể tiếp tục/đứng HIGH. Ngắt VM trực tiếp,
không trông chờ STOP mailbox trong trường hợp này. Chưa có IWDG/E-stop độc lập.

## 5. Build/test đã chạy và cách tái lập

Các lệnh build/test dưới đây không flash hoặc gửi local trigger. Bảng805 checks
và size6032 bên dưới ghi lượt triển khai **02/12**, khi duty10%/signal-only.
Checkpoint **03/12** chạy lại normal +ASan/UBSan của `m6_motor`, `protocol`,
`control`, `stm32_app`, `demo_runtime` với duty20% và profile checker đã cập nhật.

```bash
cd ~/Projects/graduation-thesis-wheelchair
for suite in m6_motor protocol control stm32_app demo_runtime; do
  make -C "tests/$suite" test sanitize || exit 1
done
```

Build đã dùng source copy dưới `/tmp/m61_verify_3svbc7bi/source/firmware/`,
giữ nguyên cấu trúc sibling `common`, gồm cả file mới chưa tracked. Không ghi
đè các ELF/SDKCONFIG đang dùng. Để build trực tiếp qua CubeIDE: chọn đúng
`M6_Motor_Bench` → Build Project (không Debug/Run, vì thao tác đó có thể flash).
Headless tương đương trên bản sao riêng:

```bash
M6_PROJECT='/absolute/path/to/copied/firmware/stm32_controller'
M6_WORK=$(mktemp -d /tmp/m61-build.XXXXXX)
/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration "$M6_WORK/config" -data "$M6_WORK/workspace" \
  -import "$M6_PROJECT" -cleanBuild STM32_GPIO_Register/M6_Motor_Bench
```

| Verification thực trong phiên | Kết quả |
|---|---|
| M6 host, fake HAL/time | PASS **805 checks mỗi run**, normal + ASan/UBSan; boot/STOP ordering, lỗi HAL/clock, input/range/state sai, timeout biên/wrap, replay, reset/fault và signal-only |
| Protocol / observation codec | PASS 17/1344177 +8/401532 checks mỗi run |
| Control | PASS25/22132 mỗi run |
| stm32_app | PASS5/150304 mỗi run |
| demo_runtime | PASS34 scenarios/141687 mỗi run |
| M6_Motor_Bench target | BUILD PASS, 0 errors/0 warnings; text/data/bss=6032/12/1708 bytes |
| Demo_Comm / Profile_Os | BUILD PASS, 0/0; text/data/bss=29708/16/9368 và35516/16/10232 |
| Image regression | Loadable binary của hai profile cũ byte-identical với build audit trước M6 |
| ELF isolation | Bench có motor/mailbox, không HAL_UART_Init/Grant/Safety runtime; hai profile cũ không motor/TIM PWM |
| Hardware tại lượt software02/12 | Khi đó NOT RUN; kết quả user-confirmed03/12 xem đầu tài liệu |

Log thực: `/tmp/m61_verify_3svbc7bi/logs/{host_*.log,target.log,target_final.log}`;
`/tmp` không phải kho lưu bền. Chỉ chạy `STM32_Programmer_CLI --help`, không connect
board, monitor, flash hoặc thao tác pin. HAL vendor mới nguyên bản; source/config
của profile cũ giữ nguyên theo check_profile và binary comparison.

## 6. Quy trình tái kiểm motor — expected, không phải biên bản PASS toàn bộ

1. Hoàn tất bảng header/logic và toàn bộ gate nguồn. Build artifact VM-enabled
   riêng sau đó, kiểm `allow_vm=1` đúng ELF/hash khi VM rời, rồi trở về STOP.
2. Tắt mọi nguồn để nối GND chung, VCC3V3, VM từ buck đã đo và chỉ motor A.
   Kê bánh chắc, không tải, encoder/motorB/Bridge rời. Điểm ngắt VM sẵn sàng.
3. Bật STM32+VCC trước: STBY LOW/PWM0; bật VM sau, đo VM/VCC ngay module.
   Không quay trước explicit ENABLE + fresh direction.
4. Một pulse forward20%, config100ms, kiểm chiều, rail/dòng/nhiệt theo phương tiện đo.
   Không quay thì STOP/ngắt VM, không giữ stalled hoặc tăng duty mù quáng.
5. STOP/disable: STBY LOW, CCR0, AIN1/AIN2 LOW ngay lượt poll kế tiếp; mục tiêu
   bench kiểm service≤5ms, **chưa đo/không bảo đảm WCET**. Ghi latency tín hiệu
   riêng với thời gian rotor dừng; STBY disable là coast, không phải phanh tức thì.
6. Đợi rotor dừng thực rồi ENABLE mới + reverse pulse. Test không có request
   tiếp, mất SWD, reset/startup và STOP+direction cùng lượt bằng cách inject đã
   xác minh. Timeout phải disable khi tuổi pulse≥100ms + một lượt service;
   reset xóa mailbox/enable, không tự chạy lại. Chưa thử thì không ghi PASS.
7. Tắt: STOP/disarm → đợi rotor dừng → ngắt VM/pack → đo tụ xả → tắt logic.
   Có chạm/nóng/reset/motion ngoài dự kiến: ngắt VM ngay. Chưa thử fault bằng
   short/stall hay cắt VCC trước VM. Không mở rộng hai motor trong M6.1.

Không tự chạy lại hardware trong task checkpoint. STOP đang powered, đo waveform/
dòng/rail và bảo vệ vẫn là các ca mở; không coi toàn bộ quy trình này đã PASS.

## 7. Danh sách file chính xác

Sửa: `firmware/stm32_controller/.cproject`,
`firmware/stm32_controller/.gitignore`, `PROJECT_STATUS.md`,
`docs/hardware/M6_STM32_MOTOR_BRINGUP_AUDIT.md` (link sang checkpoint triển khai).

Thêm:

```text
firmware/stm32_controller/M6Bench/Inc/tb6612_motor.h
firmware/stm32_controller/M6Bench/Inc/m6_bench.h
firmware/stm32_controller/M6Bench/Src/tb6612_motor.c
firmware/stm32_controller/M6Bench/Src/m6_bench.c
firmware/stm32_controller/M6Bench/Src/bench_main.c
firmware/stm32_controller/M6Bench/Vendor/Inc/stm32f4xx_hal_tim.h
firmware/stm32_controller/M6Bench/Vendor/Inc/stm32f4xx_hal_tim_ex.h
firmware/stm32_controller/M6Bench/Vendor/Src/stm32f4xx_hal_tim.c
firmware/stm32_controller/M6Bench/Vendor/Src/stm32f4xx_hal_tim_ex.c
firmware/stm32_controller/M6Bench/Vendor/LICENSE.txt
firmware/stm32_controller/M6Bench/Vendor/README.md
tests/m6_motor/Makefile
tests/m6_motor/check_profile.py
tests/m6_motor/fake_hal/stm32f4xx_hal.h
tests/m6_motor/test_motor.c
docs/testing/M6_1_SINGLE_MOTOR_BENCH.md
```

Không sửa `.ioc`, Core source/header, firmware common/ESP32, wire protocol hoặc
V5.3.1 evidence. Checkpoint chỉ commit phạm vi M6.1; không push. Metadata IDE
`.settings/language.settings.xml` và formatting các profile cũ trong `.cproject`
được giữ ở working tree, không đưa vào commit.

## 8. Đề xuất tiếp theo — M6.2 Encoder Bring-up, chưa triển khai

Yêu cầu mới03/12 đề xuất **M6.2 Encoder Bring-up**; audit02/12 dùng tên M6.2 cho
hai motor độc lập. Ghi rõ khác biệt tên/ưu tiên này, chưa tự chốt lại toàn roadmap:
giữ mục tiêu hai motor và M6.3 chuyển động mô hình là phần việc còn thiếu.
Không coi conditional M6.1 thay thế các điều kiện safety/nguồn của roadmap.

**Bước tiếp theo được khuyến nghị:** audit đúng biến thể encoder, nguồn nuôi,
kiểu/mức điện áp A/B và pin/timer còn trống trước một encoder bring-up riêng,
ưu tiên kiểm tín hiệu bằng quay trục thủ công khi VM ngắt. Không gán GPIO/timer
hoặc cấp nguồn encoder khi chưa xác minh; không dùng TIM4 encoder-mode đồng
thời PWM CH1. Chưa bắt đầu encoder PI, odometry, motorB hay production runtime.
Các ca powered tiếp theo vẫn phải xử lý giới hạn dòng/nguồn và STOP còn mở.
