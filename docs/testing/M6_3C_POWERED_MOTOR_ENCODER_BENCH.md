# M6.3C — Powered single motor + real encoder bench

04/12/2026 · `feature/demo-runtime` · [M6.3B](M6_3B_REAL_ENCODER_SIGNALS.md)
checkpoint `81a337e6d9382b7fb510fa68812078d2ebd5dc4f`.
**CONDITIONAL HARDWARE PASS — POWERED SINGLE MOTOR + REAL ENCODER INTEGRATION.**
Actual user-operated results, evidence review và procedural deviation ở mục7.
Codex không flash, ghi hardware, chạy motor hoặc push trong checkpoint task.

## 1. Minimal implementation và artifact isolation

Thêm profile **M6_Motor_Encoder_Powered_Bench** bằng các source entries giống
M6.3A, với `M6_BENCH_ALLOW_VM=1` và marker
`STM32_M6_MOTOR_ENCODER_POWERED_BENCH=1`. Đây là build-time permission cho
artifact riêng; không xác nhận nguồn/wiring/protection đã đạt để nối VM thật.
M6.3A `M6_Motor_Encoder_Bench` giữ **VM=0**, mọi configuration cũ giữ nguyên.
M6.1 motor-only VM=1 vẫn là artifact lịch sử, không bị đổi hoặc dùng thay ELF mới.

**Không thêm/sửa firmware C/H**. Tái dùng nguyên:

- `M6MotorEncoderBench/Src/motor_encoder_main.c`: entry/clock/handlers.
- `M6MotorEncoderBench/Src/motor_encoder_bench.c`: priority loop, gate/fault,
  acquisition/snapshot. Không chạy encoder-only force-safe loop trong motor pulse.
- `M6Bench/Src/{m6_bench.c,tb6612_motor.c}`: safety/state machine và TIM4 driver.
- `M6EncoderBench/Src/{stm32_encoder.c,encoder_count.c}`: TIM2 và portable delta.

Không CubeMX regenerate, Core/`.ioc`/IRQ/Grant/Epoch/UART/production integration.
Không PI, RPM, CPR constant, odometry, dual motor hoặc stall detector theo delta0.
Giữ AS5600/I2C roadmap, không dùng encoder motor thay bánh đo độc lập.

Boot vẫn force-safe, mailbox stop1/request0, disabled/CCR0. Explicit release
STOP → fresh ENABLE → fresh direction mới tạo đúng một pulse configured100ms,
20% (cap20%), arm5000ms. STOP/DISABLE/expiry disarm; không repeat/rearm/auto
reversal. STBY LOW trước clear PWM/direction. Encoder init fail hoặc sample gap/
arithmetic continuity error chốt fault, disable output, không tự clear/resume.
Encoder polling10ms tiếp tục cả khi pulse/idle/after STOP; gap>100ms latch, raw
vẫn đọc nhưng invalid position giữ last-good. Giữ wrap-safe32bit/int64 checked
accumulation; abs travel giữa samples phải<2^31, exact half-range rejected.
Các cơ chế này không chứng minh CPU-hang/debug-halt hoặc independent E-stop safety.

## 2. Wiring và open electrical/power gates

| Chức năng | MCU/net |
|---|---|
| AIN1/AIN2 | PD0/PD1 |
| STBY | PD2, external10kΩ pull-down giữ nguyên |
| PWMA | PD12 AF2 TIM4_CH1 |
| BIN1/BIN2/PWMB | PD3/PD4/PD13 TIM4_CH2 reserved; giữ LOW, motorB disconnected |
| Real C1/C2 | PA0/PA1 AF1 TIM2_CH1/CH2 |
| Encoder VCC/GND | Rail3.3V / common GND; user đo3.29V |

TIM4 clock16MHz/APB1 DIV1, PSC0/ARR799:20kHz configured;
CCR160/800=20% (HIGH10µs calculated), start/STOP CCR0. TIM2 PSC0,
ARR0xFFFFFFFF, TI12/x4, DIRECTTI/DIV1, non-inverted inputs, filter0,
**GPIO_PULLUP provisional** giữ nguyên. Không đổi USART2 PA2/PA3 hoặc SWD PA13/14.

M6.3B xác nhận real outputs≈0/3.3V và transitions khi encoder rời STM32, không
external pull-ups. M6.3C sau đó đã có real TIM2 counts ở mục7; topology,
electrical loading characterization, CPR và complete phase validation chưa xác
minh. Nối C1/C2 chỉ khi mọi nguồn OFF, kiểm đúng net và
common ground; không cấp encoder vào STM32 mất nguồn. Nếu thêm series resistor
thì ghi rõ actual wiring;1kΩ ở M6.3B là dây analyzer, không tự coi external pull-up.

**Source-protection gate vẫn giữ cho các lần thử công suất tiếp theo.** Theo user,
supplier quảng cáo pin có integrated overcharge/overdischarge/short-circuit
protection; đây là supplier claims, chưa independently verified trong checkpoint.
Không gọi pin hoàn toàn unprotected. Discharge overcurrent protection/threshold,
maximum continuous discharge current chưa xác minh; chưa lắp external fuse bổ
sung, complete motor-path adequacy chưa xác minh. Cần thiết lập/đánh giá bảo vệ nguồn phù
hợp (khả năng cấp, giới hạn dòng/fuse/cách cắt VM, dây và module thực tế) trước
VM ON/motion. Không bịa rating hoặc coi duty20% là bảo vệ stall. Dynamic VM/current
và protection adequacy vẫn mở. User đã chạy powered trước khi gate đạt, ghi rõ
deviation ở mục7; functional success không miễn gate hoặc chứng nhận nguồn an toàn.
Không tăng duty/pulse nếu count ít/0 hoặc motor không quay.

## 3. ELF, symbols và telemetry

Exact working ELF:
`/home/kietnt/Projects/graduation-thesis-wheelchair/firmware/stm32_controller/M6_Motor_Encoder_Powered_Bench/STM32_GPIO_Register_M6_Motor_Encoder_Powered_Bench.elf`.
Build hiện tại SHA256:
`2eb0cd4c20475e6098ea7ed0bd156cfff13de74fada00c872abd00349f231cb3`.
User xác nhận artifact này dùng cho test, saved metadata/local ELF khớp hash;
successful flash log archive ở mục7. Resolve lại mỗi lần rebuild.

| Symbol (chỉ ELF hiện tại) | Address | Size |
|---|---|---|
| g_m6_me_input | 0x20000208 | 8 |
| g_m6_me_status | 0x200001b0 | 88 |
| g_m6_me_snapshot | 0x20000158 | 88 |
| g_m6_me_snapshot_request | 0x20000150 | 4 |

ABI và firmware version vẫn **0x00060301** vì reuse source nguyên trạng; version
không phân biệt powered/VM-OFF. Phân biệt bằng exact profile/ELF hash và
`allow_vm`: powered1, VM-OFF0. Trùng address cũng không chứng minh cùng artifact.

| Offset | Fields/type |
|---|---|
| 0 / 4 / 8 | version / motor state / reason, u32 |
| 12 / 16 | acknowledged request / last_sequence, u32 |
| 20 / 24 / 28 / 32 / 36 | enabled / running / allow_vm / CCR1 / loop tick_ms, u32 |
| 40 / 44 / 48 | raw u32 / signed delta i32 / position i64 |
| 56 / 60 / 64 / 68 | sample_count / sample_gap_ms / encoder_error / position_valid, u32 |
| 72 / 76 / 80 / 84 | faults / snapshot_id / publish_seq / sample_tick_ms, u32 |

State0disabled/1enabled/2pulse/3fault. Reason0OK/1boot/2stopped/3expired/
4invalid/5not-enabled/6hardware-error. Encoder errors1..5 portable EC enum,
0x100 OR adapter code,0x200 gap,0x400 platform; fault bits1motor/2encoder/4platform.
`valid1` chỉ mathematical continuity, không xác nhận encoder signals/CPR.
Enabled/running/compare là commanded/register state, không physical feedback.
Before/after position bao gồm inertia và thời gian giữa captures, không count
chính xác trong pulse. Average tick/sample không chứng minh jitter bound.

Frozen protocol giữ nguyên: new nonzero ID riêng motion sequence, even publish
seq và same separate seq readback. Live multiword read không atomic. Không reset
CNT/position giữa pulses. Sequence24bit tăng không wrap, không reuse. Lỗi latch
không clear bởi STOP/ENABLE hoặc snapshot. CLI có thể bỏ lỡ active100ms pulse;
terminal EXPIRED không tự chứng minh đã bắt PULSE, CCR160 hoặc đúng duration.

## 4. Separate powered helper

`tools/m63c_powered.py` chỉ dành powered artifact; không sửa/override safety
checks của `m63a_vmoff.py`. Reuse offline symbol extraction/ABI decoder và
allowlisted RAM transport, dùng riêng live/frozen guard **allow_vm1**. VM-OFF
helper vẫn từ chối allow_vm1; powered helper từ chối allow_vm0.

Only `inspect` offline. Hardware actions user-operated, HOTPLUG only, không
flash/halt/reset/peripheral writes. Boot/capture/stop không tạo movement. Forward/
reverse đòi `--source-protection-confirmed` **trước cả hardware access**. Flag là
user attestation, không tự xác minh protection hoặc thay gate vật lý ở mục2.
Mỗi motion action: coherent before → healthy disabled → release STOP → fresh
ENABLE → đúng một fresh direction → host wait150ms → coherent after → held STOP
kể cả lỗi. Không auto retry/rearm, delta0 không bị coi stall fault. ID capture
tự tăng riêng, sequence lấy từ frozen last_sequence. Logs/bins/JSON/hash vào
`/tmp/m63c_powered_<action>_*`. CLI lỗi thì cắt VM vật lý, không tự gửi motion lại.

## 5. Original sequential bring-up — giữ làm quy trình tái lập

Tất cả command hardware dưới đây **chưa chạy bởi Codex**. Chọn một verified
ST-LINK serial; đóng client debug khác. Không halt/reset/reflash khi VM ON.

**1–2. VM tháo vật lý, mọi nguồn OFF; nối real C1→PA0, C2→PA1, VCC3.3V/common
GND, giữ STBY10kΩ và motorB rời.** Kiểm polarity/net/không short. Cấp logic sau.

Build/inspect, tự discovery tools trong helper (chạy từ terminal mới):

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair && bash <<'BASH'
set -euo pipefail
python3 tests/motor_encoder/check_profile.py
work=$(mktemp -d /tmp/m63c-user-build.XXXXXX)
/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration "$work/config" -data "$work/workspace" \
  -import "$PWD/firmware/stm32_controller" \
  -cleanBuild STM32_GPIO_Register/M6_Motor_Encoder_Powered_Bench > "$work/build.log" 2>&1
tail -n 12 "$work/build.log"
python3 tools/m63c_powered.py inspect
echo "Build log: $work/build.log"
BASH
```

**3. Flash đúng powered ELF, VM vẫn rời.** Flash/reset chỉ trong bước này:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair && bash <<'BASH'
set -euo pipefail
cli=(/opt/st/stm32cubeide_2.2.0/plugins/com.st.stm32cube.ide.mcu.externaltools.cubeprogrammer.linux64_*/tools/bin/STM32_Programmer_CLI)
test "${#cli[@]}" -eq 1
"${cli[0]}" -l stlink-only
read -r -p 'Verified ST-LINK serial: ' serial </dev/tty
test -n "$serial"
elf="$PWD/firmware/stm32_controller/M6_Motor_Encoder_Powered_Bench/STM32_GPIO_Register_M6_Motor_Encoder_Powered_Bench.elf"
python3 tools/m63c_powered.py inspect
log=$(mktemp /tmp/m63c-user-flash.XXXXXX.log)
"${cli[0]}" -c port=SWD sn="$serial" mode=HOTPLUG -w "$elf" -v -rst 2>&1 | tee "$log"
echo "Flash verification log: $log"
BASH
```

**4. Boot/stationary, VM vẫn rời.** Command tự chứa biến, không cần source shell
function từ bước trước. Chạy boot trước mọi request, rồi capture stationary sau1s:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair && bash <<'BASH'
set -euo pipefail
read -r -p 'Verified ST-LINK serial: ' serial </dev/tty
python3 tools/m63c_powered.py boot --sn "$serial"
sleep 1
python3 tools/m63c_powered.py capture --sn "$serial"
BASH
```

Expected boot: VMpermission1 nhưng state/enabled/running/compare0, STOP1/request0,
encoder_error/faults0, valid1. User đo STBY/PWMA/PWMB LOW. Stationary count ổn
định, sample_count/tick tiến; count không nhất thiết là zero cơ khí tuyệt đối.
Nếu drift/error thì dừng và kiểm wiring/interface; không reset để che lỗi.

**5. Chỉ sau source protection phù hợp được thiết lập**: xác nhận VM≈5V, current
path/common ground/cách cắt VM. Logic ON trước, disabled và STBY LOW, bánh nhấc/
không tải; nối VM cuối. Nếu gate chưa đạt thì **không chạy** command sau, không
tick flag để bypass. User quan sát và có thể cắt VM ngay; không chạm/giữ trục.

Single FORWARD (after gate only):

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair && bash <<'BASH'
set -euo pipefail
read -r -p 'Verified ST-LINK serial: ' serial </dev/tty
python3 tools/m63c_powered.py forward --sn "$serial" --source-protection-confirmed
BASH
```

**6. Đợi motor thật dừng, kiểm terminal disabled/compare0 và không fault rồi mới
single REVERSE**, không gọi hai hướng thành automatic loop:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair && bash <<'BASH'
set -euo pipefail
read -r -p 'Verified ST-LINK serial: ' serial </dev/tty
python3 tools/m63c_powered.py reverse --sn "$serial" --source-protection-confirmed
BASH
```

**7–8. So before/after signed position và chiều quay quan sát**, không gán trước
dấu FORWARD hoặc yêu cầu count/pulse cố định. Hai chiều kỳ vọng dấu đối nhau
sau khi wiring/convention xác nhận; inertia/backlash có thể ảnh hưởng pulse ngắn.
Không hardcode1400CPR. Capture thêm sau STOP để kiểm sampling tiếp tục và count
settling, fault0/valid1, terminal disabled/compare0. Không reset giữa captures:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair && bash <<'BASH'
set -euo pipefail
read -r -p 'Verified ST-LINK serial: ' serial </dev/tty
python3 tools/m63c_powered.py capture --sn "$serial"
sleep 1
python3 tools/m63c_powered.py capture --sn "$serial"
python3 tools/m63c_powered.py stop --sn "$serial"
BASH
```

STOP không phụ thuộc sequence, nhưng SWD/CLI có latency; không independent
emergency stop. Nếu CPU/CLI bị treo/lỗi, cắt VM bằng đường vật lý đã chuẩn bị.
Power-off: STOP/disable → xác nhận dừng → VM OFF trước → logic/encoder OFF sau.
Không rút GND hoặc reset/halt debugger khi VM còn cấp.

Save actual ELF hash, flash verify log, helper folders, wiring/protection và số
đo thực. Chỉ review actual evidence mới phân loại M6.3C hardware; không tự ghi
PASS từ flags hay compile. Activity190ms M6.3B không là powered PWM100ms đã đo.

## 6. Verification và files

Firmware source unchanged. Modified: STM32 `.cproject`, `.gitignore`,
`PROJECT_STATUS.md`, `tests/{motor_encoder,encoder_count,m6_motor}/check_profile.py`,
`tests/motor_encoder/{Makefile,test_integration.c}`. Added: tài liệu này,
`tools/m63c_powered.py`, `tests/motor_encoder/test_powered_tool.py`.
Checkpoint thêm docs/evidence ở mục7. Metadata IDE giữ ngoài commit; không push.

Commands actual: `make -C tests/<suite> test sanitize` cho motor_encoder,
encoder_count, m6_motor, protocol, control, stm32_app, demo_runtime. Makefile
integration chạy cả helper offline tests. Mọi normal/ASan/UBSan PASS:

| Host suite | Actual result mỗi run |
|---|---|
| Integrated VM0 / fake VM1 | 795 /840 checks; thêm assertion đúng AIN1/AIN2 cho cả hướng |
| Encoder counter /adapter | 60069 /490 checks |
| Motor | 805 checks |
| Protocol /observation | 17tests/1344177 checks +8tests/401532 checks |
| Control /stm32_app | 25tests/22132 checks +5tests/150304 checks |
| Demo runtime | 34scenarios/141687 checks |
| VM-OFF /powered helper | 10 /8 offline tests PASS; no hardware calls |

Clean build powered và5 profiles cũ đều0errors/0warnings:

| Profile | text/data/bss bytes |
|---|---|
| M6_Motor_Encoder_Powered_Bench | 7492/12/2048 |
| M6_Motor_Encoder_Bench | 7492/12/2048 |
| M6_Motor_Bench | 6032/12/1708 |
| M6_Encoder_Bench | 6720/12/1928 |
| Demo_Comm | 29708/16/9368 |
| Profile_Os | 35516/16/10232 |

Cả5 loadable binaries cũ byte-identical với builds trước M6.3C. Working M6.3A
ELF vẫn SHA2560521a5bc...8557c4 như checkpoint. XML cũ canonical-equal với HEAD,
VM-OFF0, powered1 được check riêng. Powered ELF có driver/state machine/encoder,
không encoder-only loop hoặc UART/Grant authority. Logs/build_results tạm dưới
`/tmp/m63bc_verify_m7uojml9/`. Đây là prior software logs, không hardware logs.
Không rebuild hoặc đổi verified artifact trong checkpoint; prior results giữ nguyên.

## 7. User-operated hardware checkpoint — 04/12/2026

**CONDITIONAL HARDWARE PASS — POWERED SINGLE MOTOR + REAL ENCODER INTEGRATION.**
[Original evidence, SHA256 manifest và offline verifier](evidence/M6_3C_POWERED/README.md).
Tất cả requested files có đủ:8helper directories,10 coherent frozen snapshots,
61helper CLI logs và2 flash logs (initial failure tìm được thêm), tổng133 original
files exact bytes. JSON/binary, capture ID, even seq và separate readback khớp.

User nối real C1→PA0/C2→PA1, encoder3.3V/common GND, internal PULLUP giữ nguyên,
analyzer tháo, motorB rời. Static đo khi VM rời: STBY/PWMA/PWMB≈0V,
C1≈0V/C2≈3.3V, VCC≈3.3V. Static values không chứng minh transient safety.

Flash đầu HOTPLUG lỗi erase sector0; lần sau erase/program/verify thành công và
software reset. Cả hai logs ghi4000kHz, root cause lỗi đầu **undetermined**.
Success log đúng tên ELF nhưng không in digest; SHA256 khớp theo user confirmation,
saved metadata/current file, không bịa hash trong log.

| Test | Actual reviewed result |
|---|---|
| Boot/stationary | VM1, DISABLED/STOPPED, enabled/running/compare0, ack/sequence0, raw/position/delta0, error/fault0/valid1;191samples/1910ms |
| FORWARD | User thấy quay; raw/position0→103,+103, ack514/0x0202/sequence2, DISABLED/EXPIRED/CCR0;109samples/1090ms |
| Stationary sau FORWARD | raw/position103, delta0, STOPPED/error0/fault0/valid1; endpoints cách322740ms có cùng position |
| REVERSE, không reset position | User thấy chiều ngược; raw/position103→0,−103, ack1027/0x0403/sequence4, DISABLED/EXPIRED/CCR0;104samples/1040ms |
| Post-motion1/2/STOP | raw/position/delta0; samples107510/107684/107778, sample_tick1075100/1076840/1077780; IDs8/9/10, seq16/18/20, last_sequence4; DISABLED/STOPPED/CCR0/error0/fault0/valid1/gap10 |

Sampling tiếp tục sau commands/STOP; observed averages10ms không là jitter bound.
Chưa có continuous position waveform, counts chỉ trong active pulse, waveform/
actual duration hoặc active-motion STOP. Before/after gồm settling/inertia;
+103/−103 từ một cặp không chứng minh repeatability, CPR, positioning accuracy
hoặc mechanical return-to-origin. Commanded state không phải physical feedback.

### Procedural deviation và battery clarification

User chạy powered FORWARD/REVERSE **trước khi verified additional source
overcurrent protection được thiết lập**, dù đã truyền
`--source-protection-confirmed` khi prerequisite chưa giải quyết. Flag không
phải evidence của protection. **Giữ nguyên helper/source-protection gate**,
không remove/weaken hoặc coi functional PASS là power-system safe.

Supplier quảng cáo integrated battery overcharge/overdischarge/short-circuit
protection theo user; không gọi pin hoàn toàn unprotected. Discharge overcurrent
protection/threshold, maximum continuous discharge chưa xác minh; chưa lắp thêm
external fuse, complete motor-path adequacy chưa xác minh. Clarification không
xóa deviation, miễn gate hoặc đổi functional results/milestone classification.
Dynamic VM/current, source protection, topology/CPR, powered waveform/STOP và
independent E-stop/watchdog vẫn mở. Không dual motor/PI/odometry/production/M6.4.

Checkpoint chỉ offline evidence/profile/helper checks. Giữ firmware, tests và
exact ELF nguyên trạng; không reflash/reset/hardware access hoặc motor operation
mới. Commit implementation/tests/helper/docs/evidence; loại metadata IDE/build artifacts.
