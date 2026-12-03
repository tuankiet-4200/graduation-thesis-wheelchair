# M6.2A — Audit encoder quadrature, STM32F407VET6

03/12/2026 · `feature/demo-runtime` · baseline
`62fbb5b195f6f6ac128eee2e1b732d84759489f2`.
**AUDIT / PLAN ONLY. Không sửa firmware/config, regenerate CubeMX, flash, đọc/ghi
SWD hay kích hoạt motor. Encoder chưa nối, chưa có encoder hardware PASS.**

## 1. Repository và nguồn căn cứ

- HEAD đúng checkpoint M6.1: **Conditional Hardware PASS**, một motor A quay hai
  chiều ở20%, tự dừng sau pulse; không phải full safety acceptance. Xem
  [M6.1 evidence](../testing/M6_1_SINGLE_MOTOR_BENCH.md).
- Working tree đầu audit chỉ có `firmware/stm32_controller/.settings/language.settings.xml`
  modified (11 dòng metadata M6). `.cproject` sạch; nhánh ahead origin4 commits.
  Giữ nguyên metadata này và không stage/commit. Không xem generated build là source.
- Đã đối chiếu `AGENTS.md`, `PROJECT_STATUS.md`, [M6 audit](M6_STM32_MOTOR_BRINGUP_AUDIT.md),
  M6.1, architecture/Safety, integration plan/requirements traceability, `.ioc`,
  `.cproject`, Core main/MSP/runtime và toàn bộ custom M6Bench C/H.
- MCU LQFP100 STM32F407VET6; CubeMX6.18.1, CubeF4 V1.28.3, HAL1.8.5. CPU/AHB/
  APB1/APB2 HSI16MHz DIV1, SysTick1ms và DWT đã dành cho runtime.
- `.ioc` có USART2 PA2/PA3 AF7, SWD PA13/PA14 và RNG; motor TIM4 được cấu hình
  bằng HAL riêng trong M6Bench, **không có trong `.ioc`**. Không suy ra pin rảnh
  chỉ từ `.ioc`; production main vẫn dùng PA5 dù LED ngoài đã được tháo.
- Roadmap mới: M6.2A audit này → đề xuất M6.2B encoder bench. Audit02/12 dùng tên
  M6.2 cho hai motor; checkpoint03/12 đề xuất encoder trước. Giữ mục tiêu hai
  motor/M6.3 và yêu cầu bánh đo độc lập, không âm thầm thay đổi thiết kế đã duyệt.

## 2. Phân loại bằng chứng điện và thông số encoder

User xác nhận motor đã mua là **Hshop HS2408V**, bộ GA12-N20 Servo6V/300RPM kèm
bánh. Trang nhà cung cấp đã được mở/đối chiếu trong audit:
[Hshop HS2408V](https://hshop.vn/bo-dong-co-dc-servo-ga12-n20-kem-ga-bat-va-banh-xe-v2-43mm).

| Đại lượng | Supplier specification, không phải số đo board |
|---|---|
| Motor | Nominal6V; no-load300RPM, rated-load250RPM; gear50:1 |
| Dòng motor | No-load50mA, rated95mA, stall400mA |
| Encoder | Hall quadrature AB; VCC3.3–5V |
| Resolution | 7 chu kỳ/xung mỗi kênh mỗi vòng trục motor; 350 mỗi kênh/vòng trục ra |
| Bánh | Đường kính44mm theo bảng thông số |

Trang có mô tả motor rộng3–12V và dòng VCC connector3–5V, trong khi mục encoder
ghi3.3–5V. Giữ nominal motor6V theo variant user xác nhận và encoder3.3V trong
phần giao nhau; không nâng điện áp thử từ các dòng mô tả rộng. Đuôi URL43mm
không thay thế bảng44mm; đường kính thực chưa đo. Supplier ghi14 xung khi gộp
hai kênh không đồng nghĩa28 edge-count ở chế độx4. Các thông số này bổ sung phần
chưa biết trong checkpoint cũ, không biến stall400mA thành dòng đã đo ở bench5V.

| Đại lượng tính toán | Kết quả có điều kiện, chưa hardware-verified |
|---|---|
| x4 counts/vòng trục motor | `7 × 4 = 28` |
| x4 counts/vòng trục ra/bánh gắn trực tiếp | `7 × 50 × 4 = 1400` |
| Tại tốc độ no-load300RPM ở6V | `1400 × 300 / 60 = 7000 counts/s`; mỗi kênh1750 chu kỳ/s |
| Một sample10ms ở đúng tốc độ đó | Khoảng70 counts; không phải giới hạn tốc độ xấu nhất |

Không nhân tiếp gear50 khi đã dùng350 pulses/vòng trục ra. Chưa dùng44mm để
khẳng định quãng đường, PI hoặc odometry. Không kỳ vọng700 counts cho pulse100ms
ở20%/VM5V: tốc độ, tăng tốc và thời gian thực chưa được đo.

### Điều chưa biết trước khi nối GPIO

- Topology C1/C2: push-pull hay open-drain/open-collector, pull-up onboard tới
  rail nào, khả năng sink/source. Nguồn Hall3.3V **không tự chứng minh** output
  HIGH/LOW, rise/fall time và noise phù hợp STM32.
- HIGH/LOW thật tại3.3V, quan hệ pha C1/C2, cực tính, yêu cầu pull-up, resolution
  thực trên từng motor và gear/backlash của bộ đang dùng.
- Số vị trí header, board revision và các tải/nút onboard trên pin encoder đề xuất.
  Không có schematic đúng board trong repo; không dùng pinout của board cùng tên khác.

Ưu tiên encoder VCC từ rail3.3V đã kiểm, GND chung. Trước nối MCU, cấp đúng cực
cho **encoder riêng**, VM ngắt, đo C1/C2 khi quay chậm. DMM kiểm mức tĩnh khi giữ
trục ở từng trạng thái; scope/logic analyzer cần cho pha và cạnh. Một mức HIGH
đứng yên không chứng minh push-pull; không thử topology bằng short output.

| Kết quả xác minh | Phương án điện đề xuất |
|---|---|
| Push-pull3.3V, mức/biên đủ chuẩn | AF digital input, không tự thêm pull-up mạnh |
| Open-drain/collector | Pull-up ngoài tới3.3V sau khi kiểm pull-up onboard; chọn R theo IOL/VOL, leakage và RC cạnh |
| Có pull-up onboard tới5V | Không coi thêm pull-up3.3V là đã hạ mức; phải đánh giá lại interface |
| Push-pull5V hoặc mức chưa rõ | Chưa nối GPIO; kiểm điều kiện pin hoặc dịch mức thích hợp nếu thật sự cần |

Không mặc định internal pull-up đủ mạnh hay chọn trước giá trị R. Các pin ưu tiên
dưới đây được DS8626 đánh dấu FT, nhưng không suy ra mọi AF/power state đều chịu
5V. Kiểm VIH/VIL, absolute maximum, injection và pull configuration; đặc biệt
không để encoder cấp điện kéo input khi STM32 mất nguồn. Với mức >VDD+0.3V, ST
yêu cầu tắt internal pulls. Đây không phải phê duyệt nối output5V chưa biết.
[ST DS8626, pin/electrical tables](https://www.st.com/resource/en/datasheet/stm32f407ve.pdf).

## 3. Audit tài nguyên và pin map ưu tiên

### Giữ nguyên, không tái sử dụng

| Tài nguyên | Tình trạng |
|---|---|
| PD0, PD1, PD2, PD12/TIM4_CH1 AF2 | Motor A user-confirmed: AIN1, AIN2, STBY+10kΩ pull-down, PWMA |
| PD3, PD4, PD13/TIM4_CH2 | Dành motorB: BIN1, BIN2, PWMB; M6Bench đang giữ các GPIO LOW |
| TIM4 | Đã sở hữu PWM20kHz, không chuyển sang encoder-mode hoặc re-init từ encoder |
| PA2/PA3, USART2 AF7 | Production UART1152008N1, không hardware flow control; vẫn reserve dù bench không init UART |
| PA13/PA14, NRST/BOOT0 | SWD/reset/boot; không cấp cho encoder |
| PA5 | Diagnostic GPIO trong cả production/bench; LED ngoài tháo không giải phóng pin trong source |
| SysTick/DWT, RNG/PLL | Timebase/runtime; không đổi clock/IRQ vì encoder |

Không thấy active encoder/I2C/SPI/USART6 hay timer khác trong application hiện
tại. Template external SRAM trong system source không bật; không tính là net đang
dùng. Tuy vậy, board có thể có tải onboard chưa biết: header accessibility luôn
là prerequisite riêng, không phải điều source audit chứng minh được.

### Đề xuất đồng thời, chỉ motor A sẽ triển khai trước

| Vai trò | Timer / width | C1→CH1; C2→CH2 | AF | Header thực / tình trạng |
|---|---|---|---|---|
| **Encoder motor A, ưu tiên** | **TIM2, 32bit** | **PA0; PA1** | **AF1** | **UNVERIFIED / PROPOSED** |
| Encoder motorB, future reserve | TIM3, 16bit | PA6; PA7 | AF2 | UNVERIFIED / PROPOSED |
| Bánh đo nếu dùng quadrature AB được duyệt | TIM8, 16bit | PC6; PC7 | AF3 | UNVERIFIED / CONDITIONAL RESERVE |

Mapping đối chiếu DS8626 bảng9, package LQFP100; macro AF1_TIM2/AF2_TIM3/AF3_TIM8
đã có trong HAL. TIM2/5 là32bit, TIM3 vàTIM8 là16bit. Đây là pin function được
đối chiếu tài liệu MCU, **không phải pin đã đấu hoặc kiểm trên header**.
[ST DS8626](https://www.st.com/resource/en/datasheet/stm32f407ve.pdf).

- PA0/PA1 còn có USART2 CTS/RTS, nhưng UART hiện không flow control. PA0 có
  chức năng WKUP: kiểm nút/tải onboard, không mặc định đây là pin USER của board.
- PA6/PA7 cạnh PA5 nhưng không trùng pin. Chúng có SPI1/ADC alternatives; không
  thể đồng thời dùng cùng pad cho các chức năng đó khi làm encoder.
- PC6/PC7 có USART6, SDIO D6/D7, DCMI alternatives; nếu cần chúng sau này phải
  phân bổ lại, không coi USART6 hay SDIO đã được cấp phát trong repo hiện tại.
- Giữ PB6/PB7 và PB8/PB9 khỏi encoder để còn lựa chọn I2C1 cho sensor/bánh đo.
  GPIO XSHUT/obstacle sensors chưa được chốt. Đây là chừa khả năng, không gán bus.

### Phương án thay thế

| Lựa chọn | Khi cân nhắc | Giới hạn |
|---|---|---|
| TIM5 PA0/PA1 AF2, 32bit | Thay TIM2 cho A nếu cần TIM2 cho vai trò khác | **Cùng pad** với TIM2: không tạo thêm một encoder; không chữa PA0 bị tải onboard |
| TIM1 PE9/PE11 AF1, 16bit | A hoặc bánh AB nếu header PA0/PA1 không dùng được | Kiểm PE header, FSMC/peripheral alternatives và wrap16bit |
| TIM3 PC6/PC7 AF2, 16bit | Thay cặp PA6/PA7 cho B | Trùng pad dự phòng TIM8; phải chọn lại bánh đo AB |
| TIM2 PA15/PB3 AF1, 32bit | Cần TIM2 trên pad khác, sau kiểm debug plan | JTAG/JTDI và SWO/JTDO conflict; không ưu tiên, không tự đổi debug config |

Không chọn PA5 làm TIM2_CH1, PA2/PA3 làm TIM9/2 alternatives, PB6/PB7 TIM4 hoặc
bất kỳ PD motor pin nào để né wiring. Không dùng CH3/CH4 thay CH1/CH2 encoder.

### Bánh đo độc lập và AS5600

[Architecture](../architecture/SYSTEM_ARCHITECTURE.md) và
[requirements traceability](../testing/REVIEW_CHANGELOG.md) nêu AS5600 cho bánh
đo độc lập theo Phiếu. AS5600 cung cấp angle qua I2C/analog/PWM, không phải cặp
AB mặc định để đưa thẳng vào Timer Encoder Mode.
[Nguồn ams OSRAM](https://www.youtube.com/watch?v=Dwc4hFgNP5I).

Vì vậy, ưu tiên giữ phương án AS5600/I2C và chừa PB6/PB7 (hoặc PB8/PB9) cho
I2C1 sau audit module/pull-ups/bus sensor. TIM8 PC6/PC7 chỉ là đáp ứng tài nguyên
**nếu** bánh đo dùng quadrature AB và thay đổi cảm biến được duyệt; không tự thay
AS5600, không kết luận đã có bánh đo. M6.2A chỉ chốt đề xuất A, không phát triển
angle unwrap/odometry/bất nhất bánh đo.

## 4. Cấu hình Encoder Mode và xử lý wrap đề xuất

- TIM2 riêng, clock APB1=16MHz hiện tại; PSC=0, ARR=0xFFFFFFFF, counter UP là
  giá trị init, chiều thật do quadrature. Không đổi clock M6.1/SysTick/TIM4.
- HAL `TIM_ENCODERMODE_TI12` (mode3/x4), cả hai input `DIRECTTI`, IC prescaler
  DIV1, polarity không đảo (`TIM_ICPOLARITY_RISING` trong HAL). Không chọn
  BOTHEDGE để tìm x4: modeTI12 đã giải mã cả hai cạnh của hai tín hiệu.
- Filter ban đầu0 cho kiểm tay với tín hiệu sạch đã xác minh; đo nhiễu/edge rate
  rồi chọn filter cho cả hai kênh, không mặc định filter cao nhất hay debounce
  GPIO. Clock16MHz ảnh hưởng filter, **không có nghĩa counter tự tăng16M/s**.
- `HAL_TIM_Encoder_Init` và `HAL_TIM_Encoder_Start(...,TIM_CHANNEL_ALL)` có sẵn
  trong TIM HAL1.8.5 của M6Bench. Chỉ polling CNT; không cần EXTI, IRQ mỗi cạnh,
  update ISR hoặc DMA trong bring-up đầu. TIM1/TIM8 nếu dùng sau: ARR0xFFFF.
- Sample main-loop dự kiến10ms, đọc CNT một lần, lưu raw/timestamp/delta. First
  sample chỉ lấy baseline; không coi reset count là vị trí cơ khí tuyệt đối.
  Không dùng DIR bit như lịch sử thay cho signed delta giữa hai samples.

HAL source/header và `stm32f407xx.h` đã được đọc; đây là kiểm API/config, không
phải code encoder đã viết hoặc build. Tham chiếu nguyên lý mode3:
[ST RM0090, encoder interface](https://www.st.com/resource/en/reference_manual/rm0090-stm32f407-advanced-armbased-32bit-mcus-stmicroelectronics.pdf#page=619).

**Modulo delta**, tránh signed overflow/ép unsigned lớn sang signed ngoài miền:

1. Với width `w=16` hoặc32, tính `M=2^w` và `d=(cur+M-prev) mod M` trong uint64.
2. `d < M/2` → delta=`d`; `d > M/2` → delta=`d-M`, tính trong int64.
3. `d == M/2` không xác định chiều: sample invalid. Không bịa dấu/quãng đường.
4. Điều kiện tiên quyết: tổng số count có thể xảy ra giữa hai samples `<M/2`.
   Phát hiện sample gap quá hạn theo bound đã xác minh; nếu không đủ bound thì
   không chứng nhận dữ liệu. Nhiều vòng counter có thể mất mà raw vẫn trông nhỏ.

Ví dụ16bit:65534→1 là+3;1→65534 là−3. Ví dụ32bit:0xFFFFFFFE→1 là+3,
1→0xFFFFFFFE là−3. Tại7000counts/s **giả định**, half-range16bit≈4.68s;
đây không phải timeout được phép hay tốc độ cực đại đã đo.10ms cho khoảng70count
ở điểm danh định đó. HAL polling phải tiếp tục độc lập tốc độ người dùng đọc SWD.

SWD ban đầu chỉ cần diag word32: version, raw_count, signed_delta, tick_ms,
sample_gap, valid/error. Giữ `g_m6_bench_status` và mailbox cũ không đổi ABI;
thêm view encoder riêng. Từng word32 dễ đọc, nhưng nhiều field không thành một
snapshot atomic. Nếu cần snapshot, dùng publish sequence và retry; nếu sau này
thêm tổng64bit phải có cơ chế snapshot, không coi volatile là đủ đồng bộ.

## 5. Kế hoạch file và thứ tự tích hợp, chưa triển khai

| File đề xuất | Trách nhiệm |
|---|---|
| `M6EncoderBench/Inc/encoder_count.h`, `Src/encoder_count.c` | Context caller-owned, delta modulo, sample-gap/validity; C thuần, không HAL |
| `M6EncoderBench/Inc/stm32_encoder.h`, `Src/stm32_encoder.c` | HAL TIM2 init/start/read, GPIO AF, lỗi init; không điều khiển motor |
| `M6Bench/Src/bench_main.c` | Hook có compile guard cho encoder init/poll10ms, status riêng; STOP/motor step được xử lý trước |
| STM32 `.cproject` | Profile mới đề xuất `M6_Encoder_Bench`, kế thừa M6.1 và chỉ profile mới thêm source entry `M6EncoderBench` |
| `tests/encoder_count/` | Host tests wrap/sign/half-range/gap/first-sample; fake HAL init-fail và isolation |
| Tài liệu results encoder | Expected vs actual, voltage/waveform/counts, phiên firmware và wiring |

Các path firmware trong bảng nằm dưới `firmware/stm32_controller/`. Chưa tạo
chúng trong task này. HAL TIM/TIMEx hiện có đủ API, không nâng SDK/framework.
Không sửa `tb6612_motor.c`, `m6_bench.c`, mailbox hoặc production runtime để
chuyển quyền từ encoder sang motor. Init fail/invalid không cấp motion; khi
powered phải đi về disable theo đường bench hiện có, không tự recover/re-arm.

Profile encoder đầu tiên **VM=0/signal-only**, motor VM vật lý ngắt. Không clone
VM=1 rồi quên override. Giữ M6.1 profile20%/100ms/ENABLE5000ms/cap20%, STOP và
reset-safe nguyên vẹn. Không regenerate `.ioc` trong audit; bước triển khai sau
chọn cách ghi nhận pin config riêng, không ghi đè cấu hình đang chạy.

## 6. Wiring prerequisites và test matrix đề xuất

| Connector | Nối sau khi gate điện đạt | Điều kiện |
|---|---|---|
| M1/M2 | Motor AO1/AO2 như M6.1 | Không phải nguồn/signal encoder; manual test VM ngắt |
| VCC | Rail3.3V đã đo | Không nối vào VM5V hoặc pack; kiểm cực/rating/module trước |
| GND | Common GND STM32/driver/encoder | Kiểm continuity khi OFF, tránh dòng motor đi qua dây signal ground |
| C1 | PA0/TIM2_CH1 AF1 đề xuất | Header UNVERIFIED, HIGH/LOW/topology/pulls phải đạt |
| C2 | PA1/TIM2_CH2 AF1 đề xuất | Header UNVERIFIED, tín hiệu lệch pha phải kiểm |

Nhận dạng theo nhãn connector và tài liệu, không theo màu/thứ tự ảnh. Tắt nguồn
để thay dây. Xác minh điểm net/header với đúng board trước flash profile encoder.
Giữ VM ngắt khi cấp encoder từ3.3V; không cấp C1/C2 vào STM32 đang tắt nguồn.
Quay nhẹ, không cưỡng bức hộp số. Trong manual test có thể tách M1/M2 khỏi driver
khi mọi nguồn đã tắt để tránh đường backfeed do motor bị quay tay; việc này không
thay đổi hai dây nguồn/signal riêng của encoder.

| ID | Phép thử sau triển khai | Acceptance dự kiến | Actual hiện tại |
|---|---|---|---|
| E0 | Header/net, polarity, encoder riêng3.3V, VM rời | Không chạm/nhầm motor; C1/C2 HIGH/LOW tương thích, topology/pull-up có căn cứ | NOT RUN |
| E1 | Quan sát C1/C2 khi quay chậm | Hai kênh chuyển mức lệch pha, đổi chiều đảo thứ tự; scope/LA nếu có | NOT RUN |
| E2 | Build + host/fake HAL | Wrap16/32 cả chiều, half-range invalid, gap, initfail, firstsample và M6.1 regressions PASS | NOT RUN |
| E3 | Flash được cho phép, boot/reset VM rời | Motor STBY LOW/PWM0, CNT/status có baseline mới, không auto-motion | NOT RUN |
| E4 | Trục giữ yên, tránh điểm chuyển mức | Count không drift; nếu jitter lưu trace/kiểm điện, không tăng filter để che lỗi | NOT RUN |
| E5 | Quay tay hai chiều | Raw/delta đổi; mỗi chiều dấu nhất quán, hai chiều dấu ngược; ghi quy ước C1/C2 thực | NOT RUN |
| E6 | Đánh dấu bánh, quay K vòng chính xác, lặp hai chiều | K×1400 là expected supplier/x4; ghi actual/spread/backlash, không ép scale để đạt | NOT RUN |
| E7 | Wrap trong host và counter preset khi VM ngắt, sau này được cho phép | Boundary +3/−3 đúng, không spike65536/2^32; không gán CNT khi motor đang powered | NOT RUN |
| E8 | HOTPLUG đọc status với VM rời | Tick/publish tiến, count có ý nghĩa; không sửa live status hay kết luận zero transient halt | NOT RUN |
| E9 | Motor20% forward/reverse sau gate powered | Dấu/count tương ứng hướng quan sát, tự dừng; không yêu cầu count/pulse cố định | NOT RUN |
| E10 | STOP/disable/reset và lost-trigger powered có kiểm soát | Encoder không chặn STOP; no replay/auto-run; đo active-pulse STOP riêng nếu thiết bị cho phép | NOT RUN |

Chỉ E0/E1/E3–E8 sau xác minh điện/pin; chỉ E9/E10 sau đánh giá bảo vệ/dòng/rail
và có khả năng cắt VM ngay. M6.1 vẫn chưa đo waveform, current/loaded voltage hay
STOP đang active powered. Supplier stall400mA không chứng minh pack/BMS/LM2596/
driver và wiring đã được bảo vệ đủ. Không stall trục, không tự tăng duty/pulse.
Không cần mua thêm linh kiện nếu interface hiện có đo đạt; chỉ bổ sung pull-up/
dịch mức khi topology/mức điện yêu cầu. Thiếu dụng cụ đo thì ghi phần chưa đo,
không kết luận electrical PASS từ count thay đổi hoặc DMM average.

## 7. Blocker và bước tiếp theo

**Trước nối C1/C2:** header PA0/PA1, tải/button onboard, topology/pull-up và
HIGH/LOW thực tại3.3V. PPR/gear theo supplier đã có, actual CPR vẫn phải đo.
Không còn cần chờ thêm supplier để viết kế hoạch; encoder chưa hardware-verified.

**Đề nghị một task tiếp:** M6.2B — triển khai profile encoder A VM-off, TIM2
PA0/PA1 (sau xác nhận header/interface), polling/SWD diag và wrap host tests;
nghiệm thu quay tay trước mọi powered test. Không encoderB, bánh đo implementation,
PI, odometry hoặc Grant/Epoch integration ở bước đó.

Task M6.2A chỉ tạo tài liệu này. Không build/test firmware hoặc tuyên bố encoder
code written/build/flashed/PASS. Kiểm tra tài liệu, phép tính và nguồn căn cứ là
audit verification; mọi ô hardware/software encoder matrix trên vẫn NOT RUN.
