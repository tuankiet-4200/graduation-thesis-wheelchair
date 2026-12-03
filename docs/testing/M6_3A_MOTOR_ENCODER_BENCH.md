# M6.3A — Single motor + encoder bench

03/12/2026 · `feature/demo-runtime` · baseline motor
`62fbb5b195f6f6ac128eee2e1b732d84759489f2`, encoder
`fff70077e83f4ffdfb120b5d15c971e164109673`.
**CONDITIONAL HARDWARE PASS — VM-OFF SIMULATED ENCODER INPUT AND MOTOR TERMINAL STATE.**
User đã test với VM và encoder thật C1/C2 rời. Không powered integration evidence.

Chuẩn bị user-operated VM-OFF tiếp theo: [runbook build/flash/HOTPLUG độc lập](M6_3A_VM_OFF_VERIFICATION.md).
Firmware giữ nguyên; actual hardware scope được review tại mục8 và evidence archive.

[M6.1](M6_1_SINGLE_MOTOR_BENCH.md) chỉ Conditional Hardware PASS cho một motor;
[M6.2](M6_2B_ENCODER_BENCH.md#8-hardware-checkpoint--user-operated-03122026)
chỉ Conditional Hardware PASS cho input quadrature mô phỏng, VM OFF, encoder thật
rời STM32. Không biến hai kết quả riêng thành integration PASS. Tên M6.3A theo
task mới là tích hợp bench một motor/encoder, không thay thế M6.3 model-motion
hoặc yêu cầu hai motor và bánh đo độc lập AS5600/I2C trong roadmap.

## 1. Module reuse và profile

Profile mới **M6_Motor_Encoder_Bench**, entry
`firmware/stm32_controller/M6MotorEncoderBench/Src/motor_encoder_main.c`.

| Module giữ nguyên | Reuse |
|---|---|
| M6Bench/Src/tb6612_motor.c | TIM4/GPIOD, cap20%, disable STBY-first |
| M6Bench/Src/m6_bench.c | ENABLE, sequence/STOP priority, pulse/lease, fault state |
| M6EncoderBench/Src/stm32_encoder.c | HAL TIM2 init/start/read, PA0/PA1 PULLUP |
| M6EncoderBench/Src/encoder_count.c | Delta16/32bit, int64 accumulation, sticky errors |
| M6MotorEncoderBench/Src/motor_encoder_bench.c | Chỉ điều phối, acquisition10ms, fault gate, diagnostics |

Không compile `bench_main.c`, `encoder_main.c` hoặc `encoder_bench.c` vào profile
mới. Không gọi vòng force-safe của encoder-only app trong hoạt động motor tích
hợp; chỉ dùng adapter/counter bên dưới. Không sửa các driver/application cũ,
Core, `.ioc`, SDK, clock/IRQ, Grant/Epoch, UART hoặc ESP32. Entry mới giữ nguyên
clock HSI16MHz/APB1 DIV1 của entry M6.1/M6.2; không thêm IRQ/DMA/RTOS.

Profile mới định nghĩa **M6_BENCH_ALLOW_VM=0** và
`STM32_M6_MOTOR_ENCODER_BENCH=1`, `HAL_TIM_MODULE_ENABLED`. Header M6.1 cũng
fallback VM=0. M6.1 profile vẫn giữ VM=1 theo checkpoint đã duyệt; nó là artifact
khác, không dùng ELF đó cho task này. Không bật VM trong cấu hình mới.

## 2. Runtime và safety contract

Boot: force-safe → init motor → init encoder/counter → publish. Mailbox khởi
tạo `stop=1, request=0`. User phải release STOP, gửi ENABLE mới, rồi hướng mới.
Encoder init fail chốt fault trước khi có thể tiếp nhận authorization; không retry.

Một lượt loop, không delay/blocking sequence:

1. Đọc mailbox một lần. Nếu STOP/DISABLE/level-stop hoặc hết pulse/lease thì
   gọi state machine M6.1 **trước** acquisition; sequence mới vẫn bị tiêu thụ.
2. Nếu elapsed≥10ms, đọc CNT một lần; không catch-up burst. Tiếp tục lấy count
   khi motor idle, đang pulse và sau STOP. Raw/status vẫn cập nhật khi continuity
   đã lỗi nhưng accumulated position giữ last-good, delta0/valid0.
3. Nếu sample gap>100ms, half-range/arithmetic/adapter error, disable STBY-first
   và chốt encoder fault; không chấp nhận ENABLE/hướng trong lượt đó. Gap100ms là
   software guard, chưa phải worst-case/speed bound được đo.
4. Nếu chưa xử lý ưu tiên, gọi state machine M6.1 một lần. Không xử lý lần hai
   sau expiry: ENABLE/hướng đến cùng thời điểm expiry không thể rearm/replay.
5. Publish live status, phục vụ snapshot request riêng nếu ID mới.

Motor A giữ 20% duty, cap20%, một pulse100ms mỗi hướng hợp lệ sau ENABLE,
arm5000ms. Không live reversal, repeat, auto-enable/rearm/resume. STOP/DISABLE
disarm; sequence24bit tăng đơn điệu, không wrap: reset session khi đến0xFFFFFF.
Request cũ không gia hạn pulse/lease; STOP/DISABLE vẫn được ưu tiên dù sequence cũ.
Fault latch chỉ reset/re-init application sau xử lý nguyên nhân, không bằng ACK,
STOP, ENABLE, snapshot hoặc sample tốt trở lại. Không có mailbox reset-position.

Mỗi loop xử lý safety trên thời gian HAL tick; không bảo vệ CPU halt/hang hoặc
tick đứng. SWD input đến sau lần đọc mailbox chỉ được thấy ở lượt sau; không
claim latency hay zero interruption của HOTPLUG. Không stall detection theo count0
vì tín hiệu và threshold chưa xác minh. Không PI/RPM/odometry hoặc dual motor.

Ở VM=0, STBY luôn LOW nhưng pulse **logic** vẫn đặt direction/CCR160 để kiểm
đường điều khiển. Enabled/running/compare chỉ là commanded/register state,
không chứng minh quay hoặc feedback công suất. Safe init/STOP/expiry/fault đưa
STBY LOW trước, CCR1/CCR2=0 và giữ B inputs/PWMB LOW. External STBY10kΩ giữ nguyên.

## 3. GPIO/timer và electrical gates

| Net | MCU/config | Hardware evidence và giới hạn |
|---|---|---|
| AIN1 / AIN2 | PD0 / PD1 | Net motorA đã dùng ở M6.1; số vị trí header chưa lưu |
| STBY | PD2, external10kΩ xuống GND | Giữ nguyên; đo LOW trước VM |
| PWMA | PD12 AF2 TIM4_CH1 | PSC0 ARR799; start CCR0; pulse CCR160 |
| B reserved | PD3/PD4/PD13 | Giữ LOW; motorB rời, không chiếm cho encoder |
| C1 / C2, chỉ sau gate | PA0/PA1 AF1 TIM2_CH1/CH2 | Header accessible; simulated0→4→0 đã có, real interface chưa đạt |
| Encoder VCC/GND | STM32 rail3.3V / common GND | User đo3.29V, không nối VCC vào VM5V |

TIM4: `16000000/((0+1)*(799+1))=20000Hz`, CCR160/800=20%, duty HIGH10µs
theo tính toán; không waveform measurement. TIM2:32bit, PSC0, ARR0xFFFFFFFF,
TI12/x4, DIRECTTI/DIV1, polarity không đảo, filter0, provisional GPIO_PULLUP.
Input pull-up đã phù hợp **input mô phỏng**, chưa chứng minh đủ cho encoder thật.
USART2 PA2/PA3, SWD PA13/PA14, PA5 diagnostic và roadmap AS5600/I2C giữ nguyên.

Không hardcode1400counts/vòng. Đây chỉ là `7×50×4` theo supplier HS2408V, chưa
calibration. Counter32bit yêu cầu abs travel<2147483648 giữa samples; exact
half-range bị từ chối. Không thể phát hiện mọi hidden full wrap chỉ từ hai CNT.
int64 overflow bị kiểm trước phép cộng; fault giữ position last-good.

**Trước nối C1/C2 thật:** xác minh topology, HIGH/LOW và chuyển mức với nguồn3.3V,
pull requirements/onboard loading và common ground. Số đo user: C1/C2 đứng yên
0.01V có/không external10kΩ không chứng minh hỏng/topology hay HIGH. PA0/PA1 rời
encoder sau firmware PULLUP≈3.3V không phải HIGH của encoder. Không ép quay hộp
số và không yêu cầu quay tay để cho phép build firmware; nếu không đo được tín
hiệu thì gate điện vẫn mở, chưa đấu input hoặc thử powered integration.

## 4. SWD ABI và frozen snapshot

Symbols mới: `g_m6_me_input` (8bytes: stop@0, request@4), `g_m6_me_status`,
`g_m6_me_snapshot` (88bytes mỗi struct), `g_m6_me_snapshot_request` (word32).
Không dùng địa chỉ/symbol M6.1/M6.2 cho ELF mới. Snapshot ID và motion sequence
độc lập; snapshot không reset count hoặc cấp quyền motor.

| Offset | Type | Field |
|---|---|---|
| 0 | u32 | motor.version=0x00060301 |
| 4/8 | u32/u32 | motor.state / reason, enum M6.1 |
| 12/16 | u32/u32 | acknowledged request / last_sequence |
| 20/24/28 | u32/u32/u32 | enabled / running / allow_vm (commanded) |
| 32/36 | u32/u32 | TIM4 CCR1 / loop tick_ms |
| 40/44/48 | u32/i32/i64 | raw_count / delta_count / position_count |
| 56/60 | u32/u32 | sample_count / sample_gap_ms |
| 64/68 | u32/u32 | encoder_error / position_valid |
| 72/76/80/84 | u32 each | faults / snapshot_id / publish_seq / sample_tick_ms |

State:0disabled,1enabled,2pulse,3fault. Reason:0OK,1boot,2stopped,3expired,
4invalid,5not-enabled,6hardware-error. Encoder error:0OK,1..5 portable EC enum;
0x100 OR SE enum (1argument/2clock/3init/4start),0x200 sample gap,0x400 platform.
Fault bits:1motor,2encoder,4platform; sticky. Encoder error/fault bit remains even
if a later STOP changes motor reason. `position_valid` is arithmetic continuity,
not real electrical/calibration validation; sample_count wraps modulo2^32.

Live data is non-atomic, especially position64. Main sets seq odd, writes fields,
DMB, sets even; volatile alone does not make a whole read atomic. Frozen request
is a distinct nonzero ID: main captures current data, commits matching ID/even
seq, keeps it unchanged until a new ID. After platform fatal main no longer
serves capture requests; inspect live error, keep VM OFF. Sample timestamp can
precede loop/capture timestamp by a polling interval; CLI read time is not sample
time. No claim that SWD is zero-interruption.

### Lệnh hướng dẫn cho user, chưa thực thi lên hardware

Chỉ user-operated sau cho phép hardware riêng. Đóng client ST-LINK khác; không
halt/reset/flash/erase bằng các lệnh này. Chọn đúng ELF mới, VM vật lý rời.

```bash
ELF='/absolute/path/to/M6_Motor_Encoder_Bench/STM32_GPIO_Register_M6_Motor_Encoder_Bench.elf'
STLINK_SN='REPLACE_WITH_VERIFIED_STLINK_SERIAL'
M63_NM=(/opt/st/stm32cubeide_2.2.0/plugins/com.st.stm32cube.ide.mcu.externaltools.gnu-tools-for-stm32.*/tools/bin/arm-none-eabi-nm)
M63_CLI=(/opt/st/stm32cubeide_2.2.0/plugins/com.st.stm32cube.ide.mcu.externaltools.cubeprogrammer.linux64_*/tools/bin/STM32_Programmer_CLI)
test -f "$ELF" && test "$STLINK_SN" != 'REPLACE_WITH_VERIFIED_STLINK_SERIAL' || exit 1
"${M63_NM[0]}" -S --defined-only "$ELF" | rg 'g_m6_me_'
addr() { "${M63_NM[0]}" --defined-only "$ELF" | awk -v n="$1" '$3==n {print "0x"$1}'; }
IN=$(addr g_m6_me_input)
LIVE=$(addr g_m6_me_status)
SNAP=$(addr g_m6_me_snapshot)
CAP=$(addr g_m6_me_snapshot_request)
for a in "$IN" "$LIVE" "$SNAP" "$CAP"; do
  [[ "$a" =~ ^0x200[0-9a-fA-F]{5}$ ]] || exit 1
  (( a >= 0x20000000 && a + 88 <= 0x20020000 )) || exit 1
done
REQ=$(printf '0x%x' "$((IN+4))")
SEQ=$(printf '0x%x' "$((SNAP+80))")
cli() { "${M63_CLI[0]}" -c port=SWD sn="$STLINK_SN" mode=HOTPLUG "$@"; }
# Hold STOP; live is only best-effort.
cli -w32 "$IN" 1
cli -r32 "$LIVE" 88
# Frozen baseline, ID1; do not issue another ID before finishing this read.
cli -w32 "$CAP" 1
cli -r32 "$SNAP" 88
cli -r32 "$SEQ" 4
```

Kiểm word19=ID1, word20 even và giống lần đọc SEQ sau. Nếu chưa khớp/odd/đổi,
đọc lại, không dùng torn position. Sau khi xác nhận:

```bash
cli -u "$SNAP" 88 /tmp/m63_before.bin
# VM-OFF ONLY, simulated input test, AFTER baseline snapshot captured:
cli -w32 "$IN" 0       # release STOP
cli -w32 "$REQ" 0x101  # seq1 ENABLE
cli -w32 "$REQ" 0x202  # seq2 FORWARD: logical pulse only, allow_vm MUST be0
# Repeat this read until DISABLED/EXPIRED before proceeding (or STOP immediately
# if a problem is observed). CLI may miss the entire configured100ms pulse.
cli -r32 "$LIVE" 88
# Emergency logical STOP is independent of motion sequence:
cli -w32 "$IN" 1
# Frozen post-pulse capture, ID2, WITHOUT reset/CNT/status writes:
cli -w32 "$CAP" 2
cli -r32 "$SNAP" 88
cli -r32 "$SEQ" 4
# Verify ID2/even/unchanged SEQ, then export:
cli -u "$SNAP" 88 /tmp/m63_after.bin
python3 - <<'PY'
from pathlib import Path
import struct
def read(name, expected_id):
    data = Path(name).read_bytes()
    assert len(data) == 88
    v = struct.unpack('<11Iiq8I', data)
    assert v[0] == 0x00060301 and v[18] == expected_id and v[19] % 2 == 0
    assert v[16] == 1 and v[17] == 0 and v[15] == 0  # valid, faults, error
    assert v[7] == 0  # VM-OFF procedure only
    return v
before = read('/tmp/m63_before.bin', 1)
after = read('/tmp/m63_after.bin', 2)
print('before/after position:', before[12], after[12], 'difference:', after[12]-before[12])
PY
```

Request word=`sequence<<8|command`, commands1ENABLE/2FORWARD/3REVERSE/4STOP/
5DISABLE. Tiếp theo dùng sequence3ENABLE (`0x301`),4REVERSE (`0x403`) sau xác
nhận đã stopped và release STOP. Không dùng lại seq1/2 trừ session reset. Cửa sổ
ENABLE5000ms: nếu operator/CLI quá chậm, request hướng sẽ bị từ chối/expired;
không kéo dài lease/pulse để né. Acknowledged request không tự chứng minh chấp
nhận: đối chiếu state/reason/last_sequence/faults. CLI có thể bỏ lỡ toàn bộ
pulse100ms; không coi đọc sau pulse là active-pulse STOP test.
ID1/2 trong ví dụ cũng dành cho session mới; nếu đã dùng, chọn capture IDs mới
khác0 và khác ID trước, kiểm đúng ID trong file decoder. Không reset chỉ để lấy
lại ID vì sẽ mất continuity position giữa các captures.

## 5. Exact VM-OFF hardware procedure — NOT RUN

1. Mọi nguồn OFF, VM tháo vật lý. MotorB rời, STBY10kΩ còn lắp, kiểm GND và net
   motor theo M6.1. Real C1/C2 **rời** cho input mô phỏng. Không thay dây khi ON.
2. Chỉ sau quyền flash riêng: user build đúng integrated VM=0 ELF, resolve/store
   ELF hash/symbols, flash khi VM rời. Task này không flash. Boot/reset phải
   disabled, allow_vm0, CCR0, STBY LOW, stop1; đo chân thật, không chỉ xem flags.
3. Với C1/C2 rời, PA0/PA1 nghỉ≈3.3V như PULLUP; đo rail encoder nếu cấp3.3V.
   Không suy ra output HIGH thật. Capture ID1 baseline, version60301, faults0,
   encoder_error0, valid1; hai captures mới phải có tick/sample tiến.
4. Giữ input mô phỏng11: quan sát position ổn định, lưu khoảng thời gian/giá trị
   thật. Kéo input bằng1kΩ xuống GND như test M6.2:11→01→00→10→11 rồi ngược.
   Capture sau mỗi chuỗi: net+4,−4 (tùy quy ước dây); muốn xác nhận từng cạnh phải
   lưu từng trạng thái và waveform, không suy ra từ final count.
5. Gửi ENABLE/hướng mới theo mục4. VM vẫn OFF và real encoder vẫn rời. Khi pulse
   logic, tạo chuỗi mô phỏng; so sánh frozen position trước/sau không reset. Kiểm
   CCR logic≤160, STBY vẫn LOW, tự về disabled; count vẫn tiếp tục ở idle sau STOP.
   Count khác0 không phải stall/motor detection. Không cần quay tay gearbox.
6. STOP/disable và duplicate sequence: held STOP từ chối ENABLE/hướng, release
   không replay; expiry disarm; chỉ ENABLE mới + hướng mới tạo pulse mới. Nếu
   cần chứng minh STOP lúc đang pulse100ms, cần capture/script timing được review
   và cấp quyền riêng; không tăng duration/duty. Test fault/gap/overflow đã có ở
   host, không tự ghi CNT/status để gây fault trên board.
7. Kết thúc hold STOP1, kiểm commanded disabled và đo STBY/PWM LOW; tắt nguồn
   logic/encoder sau khi VM đã rời. Reset ở VM-OFF không auto-run, position trở
   baseline mới. Lưu actual logs/counts/timestamps/ELF hash, không ghi PASS ca chưa thử.

Acceptance chỉ cho VM-OFF logic/simulated input: boot/STOP/expiry đúng, STBY LOW,
fresh sequence không replay, snapshot coherent, count cả khi pulse/idle và không
reset giữa captures. Real encoder acceptance là phép thử riêng sau electrical
gate; không ép cơ khí, không block software build vì chưa quay tay được.

## 6. Future controlled powered verification — chưa được cho phép

Không dùng quy trình này để tự bật VM. Chỉ sau task/phê duyệt powered riêng:

1. Xác minh điện encoder thật tại3.3V, topology/HIGH/LOW/transitions/pulls và
   onboard loading; đảm bảo không back-power khi STM32 OFF. Nối C1/C2 chỉ sau
   gate điện đạt, lúc mọi nguồn OFF. CPR chưa biết không ngăn raw count test,
   nhưng không scale thành quãng đường/RPM hoặc đặt stall thresholds.
2. Đánh giá pack/BMS/LM2596/module driver/wiring, current limiting/fuse và cách
   cắt VM trực tiếp; đo DC-DC output trước VM, common GND. Dòng qua1kΩ trước đây
   không chứng minh startup/stall capability. Chưa chứng nhận bảo vệ quá dòng.
3. Chỉ sau quyền riêng mới đổi build-time flag của **profile tích hợp** sang1,
   rebuild/review đúng ELF; các profile khác không đổi. Không patch RAM/ELF để
   bypass gate. Kiểm VM-OFF boot/idle/STBY/PWM trước khi nối công suất. Nguồn
   motor nominal5V hiện tại không được nâng vì encoder khó quay tay.
4. Bánh nhấc khỏi mặt bàn, motor không tải; encoder/logic ON và trạng thái
   disabled trước, nối VM cuối. Không giữ trục/stall, không tự tăng20%/100ms.
   Capture baseline trước ENABLE; fresh ENABLE+hướng, chờ dừng/disable, capture
   sau bằng ID mới. Đợi rotor dừng, kiểm không fault rồi mới enable+đảo hướng.
5. Đối chiếu raw signed counts với chiều motor quan sát, count tiếp sau STOP;
   before/after gồm cả inertia/thời gian giữa captures, chưa là count đúng trong
   pulse. Đo dòng/rail dưới tải và PWM/pulse/active STOP nếu có thiết bị phù hợp;
   không coi zero delta là fault/stall khi encoder chưa đủ bằng chứng.
6. Nếu lỗi/mất tín hiệu/nghi ngờ nguồn: STOP và cắt VM trực tiếp, không auto retry.
   Power-off: STOP/disable → kiểm stopped → VM OFF trước → logic/encoder OFF sau.
   Không rút common ground khi VM còn cấp.

Không có independent hardware emergency-stop, watchdog, CPU-halt protection hoặc
physical safety claim. Powered active STOP, dynamic supply/current/protection,
scope waveforms và actual counts/vòng vẫn chưa được kiểm chứng. Count input giả
và mock VM=1 host tests không thay thế bất cứ điều kiện powered nào.

## 7. Files, build và host evidence

Added: `M6MotorEncoderBench/Inc/motor_encoder_bench.h`,
`Src/motor_encoder_bench.c`, `Src/motor_encoder_main.c` dưới STM32 project;
`tests/motor_encoder/{Makefile,check_profile.py,test_integration.c}`; tài liệu này.
Modified: STM32 `.cproject`, `.gitignore`; hai profile-checker hiện có
`tests/{m6_motor,encoder_count}/check_profile.py`; `PROJECT_STATUS.md`.
Không sửa driver/application M6.1/M6.2 hoặc production firmware. Metadata IDE
được giữ nguyên các thay đổi IDE tự sinh, không dùng làm source evidence.

Commands host: `make -C tests/motor_encoder test sanitize`, và cùng command cho
encoder_count, m6_motor, protocol, control, stm32_app, demo_runtime. Test tích hợp
VM=1 **chỉ compile HAL/register giả**; firmware profile vẫn VM=0. Không hardware
operation. Coverage: safe boot/default inhibit, pulses+sampling, signed/wrapped
counts, idle counting, STOP/expiry/sequence/reversal, encoder init fail, gap và
half-range fault/no resume, frozen capture, no count reset qua nhiều pulse.

Build dùng source copy riêng `/tmp/m63a_verify_s6lon4ta/source/firmware/`, có cả
sibling common, không đè ELF user đã flash. Headless command mẫu:

```bash
M63_COPY='/absolute/path/to/copied/firmware/stm32_controller'
M63_WORK=$(mktemp -d /tmp/m63a-build.XXXXXX)
/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration "$M63_WORK/config" -data "$M63_WORK/workspace" -import "$M63_COPY" \
  -cleanBuild STM32_GPIO_Register/M6_Motor_Encoder_Bench \
  -cleanBuild STM32_GPIO_Register/M6_Motor_Bench \
  -cleanBuild STM32_GPIO_Register/M6_Encoder_Bench \
  -cleanBuild STM32_GPIO_Register/Demo_Comm \
  -cleanBuild STM32_GPIO_Register/Profile_Os
```

CubeIDE2.2.0/GNU14.3.rel1, CubeF4 V1.28.3/HAL1.8.5 như baseline.
Logs tạm `/tmp/m63a_verify_s6lon4ta/logs/`; không là log hardware hoặc lưu lâu dài.
Kết quả thực tế mỗi lượt normal và ASan/UBSan (không sanitizer finding):

| Suite | Actual result |
|---|---|
| motor_encoder, default VM0 | PASS786 checks |
| motor_encoder, mock VM1 | PASS831 checks, fake HAL only |
| encoder_count | PASS60069 counter +490 adapter checks |
| m6_motor | PASS805 checks |
| protocol / observation | PASS17/1344177 +8/401532 tests/checks |
| control / stm32_app | PASS25/22132 +5/150304 tests/checks |
| demo_runtime | PASS34scenarios/141687 checks |

| Clean build | errors/warnings | text/data/bss bytes |
|---|---|---|
| M6_Motor_Encoder_Bench, VM0 | 0/0 | 7492/12/2048 |
| M6_Motor_Bench | 0/0 | 6032/12/1708 |
| M6_Encoder_Bench | 0/0 | 6720/12/1928 |
| Demo_Comm | 0/0 | 29708/16/9368 |
| Profile_Os | 0/0 | 35516/16/10232 |

Bốn loadable `.bin` cũ byte-identical với builds trước tích hợp ở
`/tmp/m62b_pullup_7f0ghkly/`. Các config XML cũ canonical-equal với HEAD;
M6.1/M6.2 C/H, Core/.ioc và vendor code không đổi. Integrated ELF có motor state
machine/driver và encoder adapter/counter; không encoder-only loop/mailbox cũ,
UART/Grant production entry. Host kiểm decoder format/offset88bytes bằng dữ liệu
tổng hợp, không phải SWD read. Metadata IDE có thay đổi tự sinh được giữ ngoài
phạm vi triển khai. Kết quả build/host trên thuộc triển khai ban đầu, trước hardware
checkpoint. Các expected procedure ở mục5/6 không tự trở thành actual PASS.

## 8. Reviewed VM-OFF hardware checkpoint — 03/12/2026

**CONDITIONAL HARDWARE PASS — VM-OFF SIMULATED ENCODER INPUT AND MOTOR TERMINAL STATE.**
[Retained original evidence, session map và offline verifier](evidence/M6_3A_VM_OFF/README.md).
Review đủ13directories/204files/92CLI logs và16 frozen captures: hash, binary↔JSON,
capture ID, even sequence và separate sequence readback đều khớp. Không hardware
operation do Codex thực hiện trong checkpoint. VM=0 và safety architecture giữ nguyên.

User xác nhận VM physically OFF, C1/C2 thật rời STM32, STBY10kΩ vẫn lắp; static
STBY/PWMA/PWMB≈0V, PA0/PA1≈3.3V, không có số đo chính xác từng chân.
Tested local ELF SHA256 `0521a5bc72bdecbdbc159aae77a1c92ed234c9c4d272df0b1fcd9019ac8557c4`,
version0x00060301. **Flash verification log missing** trong evidence đã review;
local ELF metadata không chứng minh nội dung flash bằng readback/verify.

| Test | Actual reviewed result |
|---|---|
| T1 boot + boot sau power cycle | VM/state/enabled/running/compare0, reason2, error/fault0, valid1, raw/position0; mailbox stop1/request0 |
| T2 stationary | raw/position0; sample_tick65840→68520, count6584→6852:268samples/2680ms |
| T3 simulated AB | raw/position0→4 forward rồi4→0 reverse, không reset giữa chiều; individual edges chưa đo |
| T4 held STOP | ENABLE ack257/0x0101, sequence0→1; disabled và compare0, reason2 |
| T5 forward terminal | ack770/0x0302, sequence3, EXPIRED reason3, disabled/CCR0; position delta0;105samples/1050ms |
| T6 reverse terminal | ack1283/0x0503, sequence5, EXPIRED reason3, disabled/CCR0; position delta0;109samples/1090ms |
| T7 acquisition sau commands | Không reset sau T5/T6; raw/position0→4, ack1283/sequence5/reason2 giữ nguyên; sample_tick190750→402200, samples19075→40220:21145samples/211450ms |

All16 captures error/fault0, valid1 và VM/state/enabled/running/compare0. Average
observed10ms/sample không là jitter bound. T5/T6 chỉ là terminal snapshots, không
quan sát PULSE/CCR160, waveform, pulse100ms hay motor movement. T7 là count sau
commands, không phải count trong active pulse. STOP trong active pulse chưa kiểm.

User power-cycled logic sau T3 để tháo input wiring rồi boot lại: T4–T7 là session
mới, không so accumulated position qua power cycle. Boot đầu và stationary đầu
cùng ID1/seq2 nên boundary giữa chúng chưa rõ; không suy continuity giữa hai lần
đó. IDs3–6 củng cố chuỗi T3, IDs1–9 củng cố session sau power cycle theo user.

Checkpoint host rerun: integrated786checks VM0 +831checks fake-HAL VM1, encoder
60069+490, motor805, protocol17/1344177 +observation8/401532, control25/22132,
stm32_app5/150304, demo_runtime34scenarios/141687 đều normal+ASan/UBSan PASS.
Helper10 offline tests PASS. Không rebuild hoặc đổi firmware; working ELF hash
vẫn đúng artifact user báo cáo, prior build results ở mục7 giữ phạm vi lịch sử.

Real encoder topology/HIGH/transitions/CPR, powered integration, active-pulse
counts/STOP, dynamic supply/overcurrent protection và E-stop/watchdog độc lập
vẫn chưa xác minh. Static voltages không chứng minh transient safety, commanded
state không feedback, live SWD không atomic. Chỉ sẵn sàng **lập bước xác minh điện
encoder thật**; không triển khai M6.3B/C hoặc authorize VM=1. Giữ AS5600/I2C roadmap.
