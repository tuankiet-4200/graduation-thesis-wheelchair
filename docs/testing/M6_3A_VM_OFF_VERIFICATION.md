# M6.3A — User-operated VM-OFF verification

03/12/2026. Runbook chuẩn bị ban đầu được giữ để tái lập. User sau đó đã thực
hiện test: [reviewed checkpoint và raw evidence](evidence/M6_3A_VM_OFF/README.md).
Kết quả **CONDITIONAL HARDWARE PASS — VM-OFF SIMULATED ENCODER INPUT AND MOTOR TERMINAL STATE**.
Codex chỉ review offline/host tests, không kết nối ST-LINK hoặc flash. Không VM=1.
Firmware giữ nguyên [M6.3A implementation](M6_3A_MOTOR_ENCODER_BENCH.md).

## 1. Điều kiện cố định

- **VM motor tháo vật lý**, real encoder **C1/C2 rời PA0/PA1** trong mọi test.
- Giữ STBY external10kΩ xuống GND, motorB rời, common ground đúng. Thay dây khi
  nguồn OFF. Chỉ cấp logic STM32/driver VCC theo wiring đã kiểm, không nguồn5V vào
  PA0/PA1. Không dùng nút USER hoặc GPIO khác.
- Một operator/client ST-LINK; đóng CubeIDE Debug/CubeProgrammer GUI trước CLI.
  Không rebuild/đổi ELF giữa resolve symbols, flash và test.
- Internal PULLUP chỉ đã kiểm cho input giả. Commanded motor state không phải
  feedback vật lý; không suy ra encoder thật đã đạt gate điện.

## 2. Build working ELF — không hardware

GUI: project `STM32_GPIO_Register` → Build Configurations → Set Active →
**M6_Motor_Encoder_Bench** → Build Project; không Debug/Run hoặc profile motor-only.
CLI độc lập, chạy từ terminal mới:

```bash
bash <<'BASH'
set -euo pipefail
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tests/motor_encoder/check_profile.py
work=$(mktemp -d /tmp/m63a-user-build.XXXXXX)
if ! /opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration "$work/config" -data "$work/workspace" \
  -import "$PWD/firmware/stm32_controller" \
  -cleanBuild STM32_GPIO_Register/M6_Motor_Encoder_Bench > "$work/build.log" 2>&1; then
  tail -n 60 "$work/build.log"
  exit 1
fi
tail -n 12 "$work/build.log"
python3 tools/m63a_vmoff.py inspect
printf 'Build log: %s/build.log\n' "$work"
BASH
```

Working ELF:
`/home/kietnt/Projects/graduation-thesis-wheelchair/firmware/stm32_controller/M6_Motor_Encoder_Bench/STM32_GPIO_Register_M6_Motor_Encoder_Bench.elf`.
Build preparation thực tế0errors/0warnings, text/data/bss7492/12/2048bytes;
SHA256 lúc chuẩn bị:
`0521a5bc72bdecbdbc159aae77a1c92ed234c9c4d272df0b1fcd9019ac8557c4`.
Rebuild có thể đổi ELF hash, luôn inspect lại.

| Symbol working ELF hiện tại | Địa chỉ | Size |
|---|---|---|
| g_m6_me_input | 0x20000208 | 8 |
| g_m6_me_status | 0x200001b0 | 88 |
| g_m6_me_snapshot | 0x20000158 | 88 |
| g_m6_me_snapshot_request | 0x20000150 | 4 |

Không dùng địa chỉ M6.2. Helper luôn resolve từ actual ELF bằng `nm`, kiểm XML
VM=0, symbol size/range và ghi hash. Điều này không chứng minh board đã flash
cùng ELF; user phải lưu flash verification log đúng artifact.

## 3. Flash — chỉ user chạy khi VM và real C1/C2 rời

Lấy serial probe thực, command này **chưa được Codex chạy**:

```bash
/opt/st/stm32cubeide_2.2.0/plugins/com.st.stm32cube.ide.mcu.externaltools.cubeprogrammer.linux64_2.2.500.202603051304/tools/bin/STM32_Programmer_CLI -l stlink-only
```

Sau kiểm mục1, copy block dưới; nhập serial thật, không tự chọn probe. Flash
có ghi flash và reset/gián đoạn CPU, khác diagnostics HOTPLUG sau đó.

```bash
bash <<'BASH'
set -euo pipefail
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/m63a_vmoff.py inspect
read -r -p 'ST-LINK serial đã xác minh: ' serial </dev/tty
test -n "$serial"
elf="$PWD/firmware/stm32_controller/M6_Motor_Encoder_Bench/STM32_GPIO_Register_M6_Motor_Encoder_Bench.elf"
cli=/opt/st/stm32cubeide_2.2.0/plugins/com.st.stm32cube.ide.mcu.externaltools.cubeprogrammer.linux64_2.2.500.202603051304/tools/bin/STM32_Programmer_CLI
log=$(mktemp /tmp/m63a-user-flash.XXXXXX.log)
sha256sum "$elf"
"$cli" -c port=SWD sn="$serial" mode=HOTPLUG -w "$elf" -v -rst 2>&1 | tee "$log"
printf 'Flash log: %s\n' "$log"
BASH
```

Chỉ test sau log verify thành công. Nếu lỗi thì dừng, VM vẫn OFF, không đổi
profile/bypass gate. Không để debugger halt CPU.

## 4. HOTPLUG commands độc lập

Thay **YOUR_STLINK_SERIAL** bằng serial thật trong từng command. Mỗi command
resolve ELF lại, không cần shell functions/biến từ block trước. Chỉ `inspect`
là offline; **user chạy action khác là thực hiện hardware operations**.
Helper không có flash/reset/halt hoặc VM authorization. Chỉ `-u` và `-w32`
mailbox/capture ID qua `-c port=SWD sn=... mode=HOTPLUG`; không ghi CNT/status/
peripheral. Không chạy hai helper đồng thời.

Mỗi action lưu raw CLI logs/uploads, frozen `.bin`/JSON và ELF hash/symbols vào
`/tmp/m63a_vmoff_<action>_*`, in path ở đầu/cuối. Capture ID mới khác0; yêu cầu
ID khớp, publish_seq even và lần đọc lại seq@80 không đổi. Retry tối đa4 lần,
không retry motion. Live read chỉ kiểm invariant version/allow_vm, không atomic.

### Boot trước mọi input/request

```bash
python3 /home/kietnt/Projects/graduation-thesis-wheelchair/tools/m63a_vmoff.py boot --sn YOUR_STLINK_SERIAL
```

Expected frozen: version0x00060301 (JSON393985), allow_vm0, state/enabled/running/
compare đều0; encoder_error0, faults0, position_valid1; raw/position0. Mailbox
stop1/request0. Reason thường2 do held STOP, không buộc phải giữ BOOT reason1.
Profile không có `init_state` M6.2: error0/valid1/faults0 là indicators theo code
rằng TIM2/counter đã init, không calibration/real encoder acceptance.
User đo STBY≈0V, PWMA/PWMB LOW lúc disabled, PA0/PA1≈3.3V rời encoder.

### Stationary — paired captures

```bash
python3 /home/kietnt/Projects/graduation-thesis-wheelchair/tools/m63a_vmoff.py capture --label stationary_before --sn YOUR_STLINK_SERIAL
```

Giữ input11 yên ít nhất1s, không chạm; sau đó:

```bash
python3 /home/kietnt/Projects/graduation-thesis-wheelchair/tools/m63a_vmoff.py capture --label stationary_after --sn YOUR_STLINK_SERIAL
```

Expected position/raw không đổi, fault/error0, valid1, motor disabled/compare0;
tick/sample_count tiến. Δsample_tick_ms/Δsample_count (modulo u32) là observed
average, không jitter bound hoặc đo waveform. Drift/lỗi thì lưu và dừng, không
reset/filter để che lỗi.

### Quadrature giả — không reset giữa hai chiều

Capture trước; dùng **1kΩ tạm kéo input xuống GND**:11→01(PA0 xuống)→00(PA1
xuống)→10(thả PA0)→11(thả PA1). Encoder thật vẫn rời; không short rail.

```bash
python3 /home/kietnt/Projects/graduation-thesis-wheelchair/tools/m63a_vmoff.py capture --label quad_forward_before --sn YOUR_STLINK_SERIAL
```

Thực hiện chuỗi forward vật lý, rồi:

```bash
python3 /home/kietnt/Projects/graduation-thesis-wheelchair/tools/m63a_vmoff.py capture --label quad_forward_after --sn YOUR_STLINK_SERIAL
```

Capture reverse baseline; thực hiện11→10(PA1 xuống)→00(PA0 xuống)→01(thả PA1)
→11(thả PA0), rồi capture lại:

```bash
python3 /home/kietnt/Projects/graduation-thesis-wheelchair/tools/m63a_vmoff.py capture --label quad_reverse_before --sn YOUR_STLINK_SERIAL
```

Sau chuỗi reverse vật lý:

```bash
python3 /home/kietnt/Projects/graduation-thesis-wheelchair/tools/m63a_vmoff.py capture --label quad_reverse_after --sn YOUR_STLINK_SERIAL
```

Expected net position+4 rồi−4 về baseline, error0/valid1, motor disabled. Raw là
u32 nên có wrap khi position âm. Chỉ quan sát final count; chưa chứng minh từng
edge hoặc loại trừ bounce/edge triệt tiêu. Muốn xác minh từng cạnh phải lưu/đo
riêng. Điện trở1kΩ input test không thay STBY pull-down10kΩ.

### Held STOP priority — tự capture before/after

STOP vẫn1 từ boot; nếu chưa chắc dùng action `stop` trước.

```bash
python3 /home/kietnt/Projects/graduation-thesis-wheelchair/tools/m63a_vmoff.py held_stop --sn YOUR_STLINK_SERIAL
```

Helper gửi ENABLE sequence mới khi STOP vẫn1. Expected disabled/compare0,
reason2, acknowledged/last_sequence tiến nhưng không arm. Không release STOP.

### Motor logic và acquisition — đúng một pulse mỗi action

Giữ input11 ổn định, VM và encoder thật vẫn rời:

```bash
python3 /home/kietnt/Projects/graduation-thesis-wheelchair/tools/m63a_vmoff.py forward --sn YOUR_STLINK_SERIAL
```

Chỉ sau disabled, reverse bằng fresh ENABLE/direction mới:

```bash
python3 /home/kietnt/Projects/graduation-thesis-wheelchair/tools/m63a_vmoff.py reverse --sn YOUR_STLINK_SERIAL
```

Mỗi action: frozen `pulse_before` → kiểm healthy disabled/VM0 → release STOP →
ENABLE mới → một hướng mới → host đợi150ms → frozen `pulse_after_timeout` →
hold STOP1 lúc kết thúc/khi lỗi. Không reset count, lặp/rearm/retry tự động hoặc
wrap sequence. ID snapshot riêng. Nếu ENABLE CLI chậm thì dừng, không kéo dài
lease5000ms/pulse100ms/duty20%.

Expected after: state0, enabled/running/compare0, reason3 EXPIRED, acknowledged
đúng request hướng, error0/valid1, tick/sample tăng. Input11 yên nên position
difference0 **đúng dự kiến**, không stall/mất encoder. CLI có thể bỏ lỡ pulse;
after state không chứng minh đã bắt PULSE/CCR160, waveform hay timing100ms.
ENABLE expiry cũng có thể cho EXPIRED; không tự nâng terminal state thành pulse
timing PASS. Commanded state không thay phép đo STBY/PWM.

Chạy thêm quadrature khi idle sau pulse phải tiếp tục đếm, không reset. Muốn
chứng minh count thay đổi **trong chính pulse** cần evidence tương quan thời gian
hoặc snapshot trong PULSE; chưa có. Không kéo dài/lặp pulse để dễ bắt. Active-pulse
STOP chưa hardware-verified.

Explicit STOP độc lập sequence; chụp `stop_before` bằng action capture trước
nếu làm test STOP riêng, rồi:

```bash
python3 /home/kietnt/Projects/graduation-thesis-wheelchair/tools/m63a_vmoff.py stop --sn YOUR_STLINK_SERIAL
```

STOP action giữ STOP1, capture sau và kiểm commanded disable/compare0; lỗi vẫn
latch. Không phải emergency interlock vật lý, vẫn có latency CLI. Không cố ghi
CNT/status hoặc halt CPU để gây lỗi.

## 5. Kết thúc và review

Giữ STOP1, kiểm STBY/PWM LOW; VM vẫn rời, tắt logic khi xong. Không reset giữa
paired captures. Nếu cần reset do lỗi, lưu session mới, không so position qua reset.
Cho các lần test tiếp theo, gửi ELF SHA256 + flash verify log, paired JSON/bin boot/stationary/quadrature/
held_stop/pulse logic, raw CLI logs và số đo chân để review trước phân loại PASS.

Preparation: working build0errors/0warnings;10 offline fake-probe tests PASS:
snapshot ID/sequence, reject VM1/sai version, fresh sequence, final STOP khi lỗi,
write allowlist. Firmware source không đổi. Real encoder topology/HIGH/transitions,
CPR, powered integration, waveform/dynamic supply/protection, independent E-stop/
watchdog vẫn chưa được xác minh. Actual T1–T7 và flash-log limitation đã ghi trong
checkpoint liên kết; không coi mọi expected step của runbook là đã hardware PASS.
