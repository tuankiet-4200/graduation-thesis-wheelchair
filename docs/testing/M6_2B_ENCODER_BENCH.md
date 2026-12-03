# M6.2B — Encoder motor A, VM-OFF

03/12/2026 · `feature/demo-runtime` · baseline
`62fbb5b195f6f6ac128eee2e1b732d84759489f2`.
**CONDITIONAL HARDWARE PASS — SIMULATED QUADRATURE INPUT.** User đã flash và
thử bench với VM OFF; real encoder C1/C2 rời STM32. Chưa real encoder hardware PASS.
[Audit M6.2A](../hardware/M6_2A_ENCODER_BRINGUP_AUDIT.md) được giữ nguyên. M6.1
Conditional Hardware PASS vẫn chỉ có phạm vi motor đã ghi nhận trước đó.

## 1. Profile và cấu hình thực hiện

Profile **`M6_Encoder_Bench`** có entry riêng `M6EncoderBench/Src/encoder_main.c`.
Không dùng main/mailbox/command manager của M6.1, UART/Grant/Epoch hay production
runtime. `.ioc`, M6Bench C/H và các cấu hình build cũ không đổi. Không CubeMX
regenerate. CubeF4 V1.28.3 / HAL1.8.5 và clock HSI16MHz/APB1 DIV1 giữ nguyên.

| Hạng mục | Cấu hình trong encoder profile |
|---|---|
| Counter | TIM2,32bit, PSC=0, ARR=0xFFFFFFFF |
| Inputs | PA0→TIM2_CH1, PA1→TIM2_CH2, AF1 |
| Mode | `TIM_ENCODERMODE_TI12`, quadrature x4; cả hai `DIRECTTI`, ICPSC_DIV1 |
| Polarity | IC1/IC2 `TIM_ICPOLARITY_RISING` = không đảo input; x4 do modeTI12, không cần BOTHEDGE |
| Filter | IC1Filter=IC2Filter=0; chưa lọc nhiễu số, không phải filter đã tối ưu |
| GPIO | AF_PP, **GPIO_PULLUP tạm thời** trên PA0/PA1; timer dùng input, không phát mức điều khiển C1/C2 |
| Acquisition | Một sample mỗi khi main thấy elapsed≥10ms; không catch-up burst, không blocking delay |
| Gap guard | Elapsed>100ms → sticky `EB_SAMPLE_GAP`, position invalid;100ms là guard phần mềm, chưa đo worst-case |
| Interrupt/DMA | Không EXTI/encoder edge IRQ/update IRQ/DMA; SysTick HAL timebase hiện có |

Theo yêu cầu người dùng, đổi riêng PA0/PA1 từ NOPULL sang internal PULLUP để
ưu tiên không dùng điện trở kéo lên encoder bên ngoài. Internal pull-up đã được
kiểm trong phép thử input mô phỏng ở mục8, nhưng vẫn **tạm thời cho encoder thật**;
không khẳng định pull-up nội đủ cho topology, điện dung
dây và tốc độ cạnh thực tế. Phải đo HIGH/LOW và xác minh topology/pull requirements;
nếu không đạt thì cần đánh giá lại giao tiếp trước khi tiếp tục. Filter0 giữ nguyên;
noise phải đo/giải quyết, không tăng filter để che lỗi.

### Motor luôn disable

- `M6_BENCH_ALLOW_VM=0` ở profile mới; compile-time error nếu đổi thành1.
- Init tái dùng `tb_motor_init(..., false)` để cấu hình safe GPIO/PWM như M6.1,
  rồi cưỡng bức STBY LOW, CCR1=CCR2=0, AIN1/AIN2/BIN1/BIN2/PWMB LOW.
- Mỗi lượt superloop, kể cả chưa đến10ms hoặc có lỗi, gọi force-safe trước.
  Fatal handlers cũng đi safe; init fail giữ diagnostics readable và không retry.
- Encoder profile không có movement mailbox. ELF kiểm không có
  `tb_motor_enable`, `tb_motor_run`, `m6_bench_step` hay `g_m6_bench_input`.
- Không tin vào software disable để nối VM: **VM phải ngắt vật lý** trong toàn
  bộ milestone. Không powered forward/reverse hoặc active-pulse test ở M6.2B.

## 2. Wiring đề xuất và prerequisite

| Nhãn connector | Điểm nối dự kiến | Xác minh còn thiếu |
|---|---|---|
| VCC encoder | STM32 rail3.3V đã đo | Cực/rail thực, không nhầm VM5V |
| GND encoder | Common GND STM32 | Continuity khi OFF, đường return phù hợp |
| C1 / A | PA0, TIM2_CH1 AF1 | Header tiếp cận được theo người dùng; onboard loading, HIGH/topology/pulls chưa xác minh |
| C2 / B | PA1, TIM2_CH2 AF1 | Header tiếp cận được theo người dùng; onboard loading, HIGH/topology/pulls chưa xác minh |
| M1/M2 | Không cấp điện motor trong test này | VM ngắt; có thể tách dây khỏi AO1/AO2 khi OFF để tránh backfeed lúc quay tay |

Không đổi PD0/PD1/PD2/PD12 của motorA hoặc PD3/PD4/PD13 dành motorB. Giữ USART2
PA2/PA3, PA5 diagnostic pin, SWD PA13/PA14. PA0 có WKUP/alternative CTS; chưa
biết có nút hoặc tải onboard. Không đoán số vị trí header/nút USER/màu dây.

Hshop HS2408V nêu encoder3.3–5V,7 xung/kênh/vòng motor, gear50:1: **1400counts/
vòng trục ra ởx4 là tính toán từ supplier**, chưa calibration thực. Code không
chứa counts/rev hay wheel diameter. Output topology, mức HIGH thực, pull-up và
actual CPR vẫn là blocker. Xem nguồn supplier và điều kiện STM32 input trong audit.

### Quan sát phần cứng do người dùng cung cấp — 03/12/2026

| Điều kiện đo | Kết quả báo cáo |
|---|---|
| VCC encoder cấp từ STM32 | 3,29 V |
| C1 và C2 đứng yên, không external pull-up | 0,01 V trên mỗi kênh |
| C1 và C2 đứng yên, có external pull-up 10 kΩ | 0,01 V trên mỗi kênh |
| PA0/PA1 | Header tiếp cận được; chưa xác minh onboard loading |
| Quay bánh bằng tay | Khó do hộp số; không ép cơ khí, không tự chuyển sang powered test |

Các số đo trên là kết quả người dùng cung cấp, không phải phép đo do Codex thực hiện.
Mức LOW đứng yên, kể cả khi có 10 kΩ, chưa xác định topology, mức HIGH hoặc khả
năng chuyển mức; không đủ kết luận encoder hỏng hoặc pull-up nội sẽ giải quyết.
Sau đó user đã flash firmware PULLUP và xác nhận PA0/PA1≈3.3V với C1/C2 rời;
xem checkpoint mô phỏng ở mục8. External **STBY pull-down 10 kΩ giữ nguyên**,
độc lập với lựa chọn pull-up C1/C2. Codex không flash hoặc chạy powered test;
chưa real encoder hardware PASS.

Giữ roadmap bánh đo độc lập **AS5600/I2C**; không dùng encoderA thay bằng chứng
dịch chuyển độc lập. Không implementation encoderB, PI, RPM, odometry hoặc hai motor.

## 3. Delta, position và lỗi

`encoder_count` là C thuần, hỗ trợ16/32bit. Reset lấy raw baseline, position0;
không coi0 là vị trí cơ khí tuyệt đối. `difference=(raw+2^w-previous) mod 2^w`
tính trong uint64, đổi sang delta bằng phép toán int64 trong miền biểu diễn.
Không dùng signed subtraction bị overflow hoặc cast unsigned lớn sang signed.

Với32bit: signed delta hợp lệ **−2147483647..+2147483647**, abs count travel phải
**<2147483648** giữa samples.16bit: **−32767..+32767**, travel<32768.
Đúng half-range không biết chiều → lỗi; không thể phát hiện mọi hidden full wrap
chỉ từ hai raw readings. Bound thực phải bao gồm sample gap và tốc độ/nhiễu;
7000counts/s suy từ supplier300RPM chỉ là điểm danh định, không là max đã đo.

Position int64 cộng có kiểm tra trước với INT64_MIN/MAX. Half-range/position
overflow và lỗi khác latch: giữ last good position, delta0, valid0 cho đến reset
app. Mất continuity không được tự lấy raw mới rồi báo position valid trở lại.
Sampling dùng tick unsigned wrap-safe; CLI đọc chậm không thay chu kỳ nội bộ.
HAL tick bị dừng khi CPU/debugger halt không phải clock đo thực độc lập.

Error code:

| Value | Ý nghĩa |
|---|---|
| 0 | OK về phần mềm, không chứng minh electrical/calibration |
| 1/2/3 | EC_ARGUMENT / EC_NOT_INITIALIZED / EC_RAW_RANGE |
| 4/5 | EC_HALF_RANGE / EC_POSITION_OVERFLOW |
| 0x100 OR adapter error | Adapter:1 argument,2 clock,3 HAL init,4 HAL start |
| 0x200 | Sample gap>100ms |
| 0x300 | Không init được safe motor hardware |
| 0x400 | Platform/fatal handler |

`init_state`:0 BOOT,1 READY,2 INIT_FAILED. Một lỗi sample sau init có thể giữ
init_state1 nhưng error≠0/position_valid0; không chỉ nhìn init_state để đánh giá.

## 4. SWD ABI và snapshot

Symbol live: **`g_m6_encoder_status`**, size **56bytes**. Các offset được cố định
bằng kiểu integer tường minh và static assertions; dữ liệu little-endian.

| Offset bytes | Type | Field / ý nghĩa |
|---|---|---|
| 0 | uint32 | version=`0x00060201` |
| 4 | uint32 | publish_seq: odd trong lúc ghi, even sau publish |
| 8 | uint32 | init_state |
| 12 | uint32 | raw_count từ TIM2 |
| 16 | int32 | delta_count của sample gần nhất |
| 20 | uint32 | tick_ms của sample |
| 24 | int64 | position_count; hai word32 trên ARM/SWD |
| 32 | uint32 | sample_count = acquisition attempts, wrap modulo2^32 |
| 36 | uint32 | error |
| 40 | uint32 | sample_gap_ms |
| 44 | uint32 | position_valid: continuity toán học, không phải calibration |
| 48 | uint32 | motor_disabled=1: trạng thái commanded, không có feedback điện |
| 52 | uint32 | snapshot_id:0 ở view live |

Một block SWD live có thể bị xé, nhất là position64; volatile không làm cả
struct atomic. Không sửa status/timer registers trong debugger để điều khiển test.

Đọc nhất quán bằng hai symbol bổ sung:

- `g_m6_encoder_snapshot_request`: word32 input **chỉ chụp diagnostics**. Ghi một
  ID khác0 và khác ID trước, ví dụ1 rồi2; không reset counter/position, không motor.
- `g_m6_encoder_snapshot`: cùng layout56bytes. Main chụp last sampled data, ghi
  snapshot_id=request và even sequence sau khi hoàn tất; giữ frozen đến request
  mới. Tick là timestamp sample đã chụp, có thể cũ≤một chu kỳ khi main chạy bình thường.
- Đợi ID khớp và sequence even; đọc lại sequence để đối chiếu. Nếu ID chưa khớp,
  odd hoặc sequence đổi thì đọc lại, không dùng vị trí64 đang bị xé. Sau lỗi fatal
  main không chạy tiếp thì request không được phục vụ; xem live fault status.

### Lệnh exact — chỉ user-operated sau xác minh và cho phép hardware

Các lệnh dưới đây là hướng dẫn, không được Codex thực thi lên board. User đã
báo cáo kết quả SWD trong mục8; không có raw CLI log đính kèm. Không dùng NORMAL/
UR, không `-halt`, `-rst`, `-g`, flash/erase. Đóng client debug khác dùng ST-LINK.
HOTPLUG đã có M6.1 user evidence nhưng không chứng minh zero transient interruption.

```bash
# Trỏ đúng ELF encoder đã được phép flash, không dùng ELF M6_Motor_Bench.
ELF='/absolute/path/to/M6_Encoder_Bench/STM32_GPIO_Register_M6_Encoder_Bench.elf'
STLINK_SN='REPLACE_WITH_VERIFIED_STLINK_SERIAL'
M62_NM=(/opt/st/stm32cubeide_2.2.0/plugins/com.st.stm32cube.ide.mcu.externaltools.gnu-tools-for-stm32.*/tools/bin/arm-none-eabi-nm)
M62_CLI=(/opt/st/stm32cubeide_2.2.0/plugins/com.st.stm32cube.ide.mcu.externaltools.cubeprogrammer.linux64_*/tools/bin/STM32_Programmer_CLI)
test -f "$ELF" && test "$STLINK_SN" != 'REPLACE_WITH_VERIFIED_STLINK_SERIAL' || exit 1
"${M62_NM[0]}" -S --defined-only "$ELF" | rg 'g_m6_encoder_(status|snapshot|snapshot_request)$'
symbol_addr() {
  "${M62_NM[0]}" --defined-only "$ELF" | awk -v name="$1" '$3==name {print "0x"$1}'
}
LIVE_ADDR=$(symbol_addr g_m6_encoder_status)
SNAP_ADDR=$(symbol_addr g_m6_encoder_snapshot)
REQ_ADDR=$(symbol_addr g_m6_encoder_snapshot_request)
for addr in "$LIVE_ADDR" "$SNAP_ADDR" "$REQ_ADDR"; do
  [[ "$addr" =~ ^0x200[0-9a-fA-F]{5}$ ]] || exit 1
  (( addr >= 0x20000000 && addr + 56 <= 0x20020000 )) || exit 1
done
SEQ_ADDR=$(printf '0x%x' "$((SNAP_ADDR+4))")
# Live read: best effort, không dựa vào position64 nếu chưa kiểm consistency.
"${M62_CLI[0]}" -c port=SWD sn="$STLINK_SN" mode=HOTPLUG -r32 "$LIVE_ADDR" 56
# Diagnostic-only capture, KHÔNG phải lệnh movement hoặc zero-position.
"${M62_CLI[0]}" -c port=SWD sn="$STLINK_SN" mode=HOTPLUG -w32 "$REQ_ADDR" 1
"${M62_CLI[0]}" -c port=SWD sn="$STLINK_SN" mode=HOTPLUG -r32 "$SNAP_ADDR" 56
"${M62_CLI[0]}" -c port=SWD sn="$STLINK_SN" mode=HOTPLUG -r32 "$SEQ_ADDR" 4
```

Trong block14words, words6/7 là position low/high; word13 snapshot_id phải1,
word1 sequence phải even và bằng lần đọc sequence sau. Không hardcode địa chỉ
ELF của lần build khác. Muốn snapshot kế tiếp ghi ID2. Có thể lưu binary và decode:

```bash
# Sau khi ID1/sequence đã xác nhận; snapshot đứng yên đến request tiếp theo.
"${M62_CLI[0]}" -c port=SWD sn="$STLINK_SN" mode=HOTPLUG -u "$SNAP_ADDR" 56 /tmp/m62_encoder_snapshot.bin
python3 - <<'PY'
from pathlib import Path
import struct
keys = ('version','publish_seq','init_state','raw_count','delta_count','tick_ms',
        'position_count','sample_count','error','sample_gap_ms','position_valid',
        'motor_disabled','snapshot_id')
data = Path('/tmp/m62_encoder_snapshot.bin').read_bytes()
assert len(data) == 56
values = dict(zip(keys, struct.unpack('<4IiIq6I', data)))
assert values['version'] == 0x00060201
assert values['snapshot_id'] == 1 and values['publish_seq'] % 2 == 0
print(values)
PY
```

## 5. Build và host verification

```bash
cd ~/Projects/graduation-thesis-wheelchair
for suite in encoder_count m6_motor protocol control stm32_app demo_runtime; do
  make -C "tests/$suite" test sanitize || exit 1
done
```

Build thực dùng source copy gồm cả file mới dưới `/tmp/m62b_verify_ojridmi8/source/`;
không đè working ELF. GUI: chọn `M6_Encoder_Bench` và **Build Project**, không Debug/Run.
Headless trên bản sao có sibling `firmware/common` và M6Bench:

```bash
M62_PROJECT='/absolute/path/to/copied/firmware/stm32_controller'
M62_WORK=$(mktemp -d /tmp/m62b-build.XXXXXX)
/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration "$M62_WORK/config" -data "$M62_WORK/workspace" \
  -import "$M62_PROJECT" \
  -cleanBuild STM32_GPIO_Register/M6_Encoder_Bench \
  -cleanBuild STM32_GPIO_Register/M6_Motor_Bench \
  -cleanBuild STM32_GPIO_Register/Demo_Comm \
  -cleanBuild STM32_GPIO_Register/Profile_Os
```

Host coverage thực: no movement, positive/negative,16/32bit wrap, half-range,
int64 overflow hai phía, reset/init, repeated samples; fake HAL kiểm đúng PA0/1,
TI12/polarity/filter/PULLUP, init/start/clock failures, motor luôn LOW,10ms/tick
wrap, gap latch, snapshot frozen và fatal trước init. HAL mocks không chứng minh
waveform hoặc mức điện của board. Log `/tmp/m62b_verify_ojridmi8/logs/` chỉ lưu
tạm, không là nơi lưu lâu dài. Kết quả triển khai ban đầu (trước điều chỉnh pull-up):

| Verification chạy trong task | Actual result |
|---|---|
| Portable encoder counter | 60069 checks mỗi run, normal +ASan/UBSan PASS |
| Encoder HAL adapter/app | 490 checks mỗi run, normal +ASan/UBSan PASS |
| M6.1 motor / protocol+observation | 805 checks và17/1344177 +8/401532 mỗi run, normal +sanitizers PASS |
| Control / stm32_app / demo_runtime | 25/22132,5/150304,34scenarios/141687 mỗi run, normal +sanitizers PASS |
| M6_Encoder_Bench | BUILD PASS,0errors/0warnings; text/data/bss6720/12/1928bytes |
| M6_Motor_Bench | BUILD PASS,0/0;6032/12/1708bytes |
| Demo_Comm | BUILD PASS,0/0;29708/16/9368bytes |
| Profile_Os | BUILD PASS,0/0;35516/16/10232bytes |
| Isolation/regression | Encoder ELF không motor enable/run/mailbox; ba loadable image cũ byte-identical với build pre-encoder checkpoint |
| Hardware encoder/flash | NOT RUN; không có encoder hardware PASS |

### Kiểm tra lại sau điều chỉnh internal pull-up — 03/12/2026

- `make -C tests/encoder_count test sanitize`: PASS; counter60069 checks và
  adapter/app490 checks mỗi lượt normal và ASan/UBSan. Test GPIOA yêu cầu PULLUP;
  test GPIOD vẫn yêu cầu PULLDOWN, STBY LOW và PWM zero.
- `make -C tests/m6_motor test sanitize`: PASS,805 checks mỗi lượt.
- Clean build bản sao riêng: `M6_Encoder_Bench`, `M6_Motor_Bench`, `Demo_Comm`,
  `Profile_Os` đều PASS,0errors/0warnings; text/data/bss giữ các kích thước ở bảng.
  Ba loadable binary cũ byte-identical với bản build trước điều chỉnh. Encoder ELF
  không có motor enable/run/mailbox hay production entry symbols như kiểm tra trước.
- Hash trước/sau xác nhận counter, TIM2 ngoài dòng pull, motor source, cấu hình
  profile, `.ioc`, M6.2A audit và metadata IDE không bị sửa trong task này.
- Chỉ sửa sáu file: `M6EncoderBench/Src/stm32_encoder.c`,
  `M6EncoderBench/Inc/stm32_encoder.h` (đều dưới `firmware/stm32_controller/`),
  `tests/encoder_count/test_adapter.c`, `tests/encoder_count/fake_hal/stm32f4xx_hal.h`,
  tài liệu này và `PROJECT_STATUS.md`. Không tạo source/profile mới.
- Source copy/build/log tạm: `/tmp/m62b_pullup_7f0ghkly/`; logs `encoder.log`,
  `motor.log`, `build.log` trong thư mục `logs/`. Không chạy lại các host suite
  protocol/control/stm32_app/demo_runtime trong lần chỉnh này; kết quả ở bảng là
  từ triển khai ban đầu. Không flash, SWD/device command hoặc powered encoder test.

## 6. Manual hardware procedure — encoder thật chưa chạy

1. **Tắt toàn bộ nguồn**, ngắt VM vật lý. Xác minh PA0/PA1 trên schematic/header
   đúng revision và tải/button onboard; không suy ra từ vị trí hàng chân. Không
   nối C1/C2 vào MCU khi chưa đạt electrical gate. Không đổi audit thành PASS.
2. Encoder riêng: VCC3.3V/GND đúng cực, VM vẫn rời; quay nhẹ để đo C1/C2 HIGH/LOW,
   topology/pull-up và pha. DMM dùng DC volts; không đo continuity khi ON hoặc
   thang dòng ngang rail. Scope/LA cho cạnh/pha; chân chỉ có internal PULLUP nhưng
   chưa nối encoder không thay thế test stationary của encoder. Không ép quay hộp
   số khi cơ khí bị cứng; khó quay không cho phép tự cấp VM hoặc chạy motor.
3. Sau xác minh điện/header, **phiên flash phải được cho phép riêng**. Chọn đúng
   encoder ELF, VM ngắt; flash xong boot/reset không được có output motor. Đo
   STBY≈0V, PWMA/PWMB LOW và VCC đúng; debugger status không thay phép đo chân.
4. Đọc snapshot: version đúng, init_state1, error0, position_valid1,
   motor_disabled1. Xác minh tick/sample_count tiến qua hai captures. Các flags
   này chỉ chứng minh phần mềm, không tự chứng minh motor bị cắt nguồn.
5. **Stationary:** giữ trục yên tránh điểm chuyển mức, chụp ít nhất3 captures;
   delta0, position không drift. Có drift thì kiểm điện/noise/pulls/header, không
   force status hoặc lọc tối đa để được PASS. Ghi thời lượng và actual values.
6. **Quay tay hai chiều:** chụp baseline, quay chậm một chiều, chụp lại; lặp chiều
   ngược. Count thay đổi với dấu nhất quán và dấu đảo giữa hai chiều; không áp
   trước dấu FORWARD vì còn phụ thuộc dây C1/C2 và hướng lắp. Không powered test.
7. **Calibration vòng bánh:** đánh dấu vị trí, chụp position đầu, quay K vòng
   nguyên và chụp cuối, lấy `(position_end-position_start)/K`; lặp≥3 lượt mỗi
   chiều, ghi K, counts và độ phân tán/backlash.1400 là supplier/x4 expected,
   không hardcode/scale để ép khớp. Chưa chốt tolerance cơ khí thì báo raw data,
   chưa tuyên bố calibration PASS. Không đo khoảng cách/RPM/odometry ở đây.
8. Kiểm reset khi VM vẫn ngắt: snapshot request về0, position0 theo baseline
   mới, output LOW; count cũ không tồn tại như vị trí tuyệt đối. Lỗi init/sample
   phải hiện error/valid0, không được auto-restore position continuity.

Acceptance: electrical/header gate có bằng chứng; stationary không drift trong
cửa sổ báo cáo; hai chiều có delta nhất quán/đảo dấu; count/vòng lặp lại và so với
supplier; error0/valid1 trong cửa sổ đạt bound; không motor motion hoặc output
enable. Ca chưa đo ghi NOT MEASURED, chưa thử ghi NOT RUN. Không suy ra encoder
PASS từ successful build hoặc từ M6.1 motor quay được.

## 7. Files và giới hạn

Thêm:

```text
firmware/stm32_controller/M6EncoderBench/Inc/encoder_count.h
firmware/stm32_controller/M6EncoderBench/Inc/stm32_encoder.h
firmware/stm32_controller/M6EncoderBench/Inc/encoder_bench.h
firmware/stm32_controller/M6EncoderBench/Src/encoder_count.c
firmware/stm32_controller/M6EncoderBench/Src/stm32_encoder.c
firmware/stm32_controller/M6EncoderBench/Src/encoder_bench.c
firmware/stm32_controller/M6EncoderBench/Src/encoder_main.c
tests/encoder_count/Makefile
tests/encoder_count/check_profile.py
tests/encoder_count/fake_hal/stm32f4xx_hal.h
tests/encoder_count/test_count.c
tests/encoder_count/test_adapter.c
docs/testing/M6_2B_ENCODER_BENCH.md
```

Sửa `.cproject` (chỉ thêm profile mới), STM32 `.gitignore` (bỏ qua output profile),
`tests/m6_motor/check_profile.py` (cho phép đúng profile encoder VM=0 dùng chung
TIM HAL/safe motor init), `PROJECT_STATUS.md` (source/host/build status).
Không chỉnh M6.2A audit hay M6Bench C/H, Core/`.ioc`, SDK, production/RF/protocol.
Giữ metadata IDE đang có ngoài commit. Checkpoint hiện tại commit audit M6.2A,
implementation/tests M6.2B và bằng chứng user-operated dưới đây; không sửa firmware
trong lần ghi nhận này. Codex không chạy SWD/device, flash hoặc push. Header PA0/PA1
đã tiếp cận được và kiểm input mô phỏng; onboard loading/interface encoder thật,
mức HIGH/chuyển mức C1/C2 và actual counts/vòng vẫn cần xác minh.

## 8. Hardware checkpoint — user-operated, 03/12/2026

**CONDITIONAL HARDWARE PASS — SIMULATED QUADRATURE INPUT**. Nguồn bằng chứng là
kết quả user xác nhận; không tạo raw logs hoặc phép đo bổ sung. VM luôn OFF,
**C1/C2 encoder thật luôn rời STM32**, STBY external10kΩ pull-down còn lắp.
Không powered encoder/motor test; không suy ra encoder thật đã hoạt động.

### Firmware, pin và khởi tạo

Firmware `M6_Encoder_Bench`, GPIO_PULLUP, version **0x00060201** đã được user flash.
PA0/PA1 trước flash≈0.8–1V; sau flash≈3.3V khi encoder rời. External encoder
pull-up không cần cho **phép thử input mô phỏng hiện tại**. Đây không là kết quả
HIGH của encoder thật hoặc xác nhận topology/pull-up yêu cầu của nó.

| Symbol đã xác minh | Địa chỉ trong ELF đã thử |
|---|---|
| `g_m6_encoder_status` | `0x20000160` |
| `g_m6_encoder_snapshot` | `0x20000128` |
| `g_m6_encoder_snapshot_request` | `0x20000120` |

Các địa chỉ chỉ áp dụng ELF đã thử, không thay lệnh resolve symbol ở mục4.
Không có ELF hash trong bằng chứng user cung cấp; version/address không định danh
duy nhất một build. Không tự gán chúng cho ELF khác.

| Field khởi tạo | Giá trị báo cáo |
|---|---|
| init_state | 1 |
| raw_count / position_count | 0 / 0 |
| error | 0 |
| sample_gap_ms | 10 |
| position_valid / motor_disabled | 1 / 1 |

Hai lần đọc stationary: Δtick_ms=1110ms, Δsample_count=111 → **trung bình quan sát
10ms/sample**. Không có trace từng sample để chứng minh jitter/max gap hoặc chu kỳ
độc lập bằng thiết bị đo. Không bổ sung số count stationary chưa được user cung cấp.

### Quadrature mô phỏng — kết quả cuối quan sát được

User dùng điện trở **1kΩ tạm thời kéo từng input xuống GND**, mức nghỉ11 từ
internal pull-up. Đây là điện trở kích input test, không phải pull-up encoder
hoặc thay đổi STBY pull-down10kΩ.

| Test | Chuỗi PA0/PA1 do user thực hiện | raw_count cuối | position_count cuối | error |
|---|---|---|---|---|
| Forward simulated | 11→01→00→10→11 | 4 | 4 | 0 |
| Reverse simulated, **không reset** | 11→10→00→01→11 | 0 | 0 | 0 |

Cả hai test báo cáo `position_valid=1`, `motor_disabled=1`. Từ baseline0, kết quả
cuối hỗ trợ net+4 rồi−4 về0. **Không đọc/đo riêng từng edge transition**; không
khẳng định đã quan sát từng bước0→1→2→3→4, không loại trừ bounce/edge bị triệt tiêu
chỉ bằng count cuối. Forward/reverse ở đây là quy ước chuỗi input, không là hướng
quay motor/bánh thật. Không đo waveform/pha/rise-fall bằng oscilloscope.

### Giới hạn và readiness

- Encoder thật: VCC3.29V và LOW đứng yên0.01V đã báo cáo ở mục2; topology, HIGH,
  transitions, pha và actual counts/vòng chưa xác minh.1400 vẫn là supplier-derived.
- Live SWD status không atomic, position64 có thể bị xé; chưa có bằng chứng chuỗi
  kiểm consistency/frozen capture trong dữ liệu báo cáo. Không tự nâng live read
  thành snapshot atomic. Dùng quy trình frozen snapshot ở mục4 cho lần đo tiếp.
- `motor_disabled=1` là trạng thái commanded, không feedback vật lý hoặc bằng
  chứng đo STBY/PWM trong phiên này. VM OFF do user xác nhận là ranh giới test.
- Powered motor/encoder integration chưa implementation/test; không PI, RPM,
  odometry, dual-motor hoặc Grant/Epoch integration. Giữ AS5600/I2C roadmap.
- Sẵn sàng lập bước **xác minh điện encoder thật → nối và kiểm đếm VM-OFF** khi
  topology/HIGH/pull requirements đạt. Khó quay do gearbox không cho phép tự dùng
  VM; powered test cần task và safety review riêng. Không triển khai milestone sau.

### Regression khi đóng checkpoint

Chạy lại `make -C tests/<suite> test sanitize` cho sáu suite dưới đây; tất cả
normal và ASan/UBSan PASS, không sanitizer finding. Mỗi con số là cho một lượt:

| Suite | Kết quả |
|---|---|
| encoder_count | Counter60069 checks; adapter/app490 checks |
| m6_motor | 805 checks |
| protocol | 17tests/1344177 checks; observation8tests/401532 checks |
| control | 25tests/22132 checks |
| stm32_app | 5tests/150304 checks |
| demo_runtime | 34scenarios/141687 checks |

Logs tạm `/tmp/m62_checkpoint_31h_ktes/logs/`. Không rebuild trong task ghi nhận
này: encoder source được đối chiếu byte-identical với bản PULLUP đã build thành
công ở mục5; kết quả build trước được giữ rõ phạm vi lịch sử. Review toàn bộ
source/profile/tests và staged diff trước commit; loại metadata
`.settings/language.settings.xml` và mọi generated build artifacts khỏi checkpoint.
