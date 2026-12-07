> **Checkpoint07/12/2026:** [M6.4C — Conditional Hardware PASS](M6_4C_DUAL_MOTOR_ENCODER_POWERED.md)
> với tám tổ hợp qua nhiều phase, sáu tổ hợp cuối real dual encoders. Final STOP
> ở stationary; current/fuse coordination/PWM timing chưa đo. Thông tin tiến độ
> và các từ future/not run bên dưới là lịch sử lúc chuẩn bị runbook. M7.1 planned,
> source-protection gate và giới hạn20%/100ms/STOP/timeout giữ nguyên.

> **Progress update04/12/2026:** M6.4B checkpoint hoàn thành trong scope đã ghi;
> M6.4C hiện **IN PROGRESS**, powered profile đã flash/verify và boot/stationary
> với VM physically disconnected. Xem [actual progress](M6_4C_POWERED_DUAL_PROGRESS.md).
> Các từ “future/not run” bên dưới mô tả thời điểm chuẩn bị runbook; powered
> motion vẫn chưa thực hiện. Giữ source-protection gate và mọi điều kiện trước
> thử; revision tài liệu không thực thi hoặc cho phép bỏ qua điều kiện phần cứng.
> [Current design](../architecture/SYSTEM_ARCHITECTURE.md) dùng dual drive encoders
> và passive caster; AS5600/independent measuring-wheel plan đã SUPERSEDED.

# M6.4B/C — User-operated dual bench runbook

04/12/2026. **M6.4B reviewed: conditional VM-OFF acceptance; M6.4C not run**.
Originally prepared before hardware testing. Codex has not flashed,
reset/accessed a device or operated either motor. [Audit](../hardware/M6_4_DUAL_MOTOR_ENCODER_AUDIT.md),
[M6.4A implementation/ABI/results](M6_4A_DUAL_MOTOR_ENCODER_BENCH.md).
Procedures below were prepared at M6.4A. User-operated M6.4B VM-OFF results
are now reviewed in [the conditional checkpoint](M6_4B_DUAL_MOTOR_ENCODER_VM_OFF.md);
use that report for actual results and limitations. Codex did not execute hardware
commands. M6.4C remains future work, not authorized/performed by this checkpoint.

## M6.4B prerequisites, VM physically disconnected

1. All power OFF, motor VM physically removed, retain PD2 external10kΩ. Verify
   PA6/PA7 physical header/net with correct board revision and continuity. Header
   numbers/onboard loading remain UNVERIFIED; do not assume USER button mapping.
   Check these inputs are not loaded by onboard peripherals/buttons.
2. Identify motorB winding M1/M2 versus encoder VCC/GND/C1/C2. Disconnect winding
   from driver, measure winding resistance/continuity with DMM and power OFF;
   record actual value, do not invent acceptable resistance/current from motorA.
3. Before GPIO connection, verify actual encoderB supply rating, polarity/common
   ground, LOW/HIGH output levels/topology/pulls at3.3V. Same motor model does not
   prove identical module/interface. If transitions cannot be checked without
   turning the gearbox, record open gate; never force it or automatically power
   a motor. Internal pull-ups are provisional, not guaranteed sufficient.
4. Permanent motor/encoder wiring changes only when power OFF. Connect B C1→PA6,
   C2→PA7 only after electrical/header checks; A mapping remains PD0/1/12 and
   PA0/1. B BIN1/2/PWM PD3/4/13; supply/GND as audit. No encoder back-power into
   unpowered STM32, no5V input assumptions. Secure unloaded motors; chassis not needed.
5. For **simulated GPIO tests**, leave both real encoders' C1/C2 disconnected.
   Stimulate only with temporary1kΩ-to-GND contacts, not shorts to rails/real
   push-pull outputs. Supply/wiring stays fixed; contacts deliberately toggle
   logic inputs under power. Real encoder testing is a separate wiring session.

## Build and ELF discovery (offline)

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair && bash <<'BASH'
set -euo pipefail
python3 tests/dual_motor_encoder/check_profile.py
work=$(mktemp -d /tmp/m64-user-build.XXXXXX)
/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration "$work/config" -data "$work/workspace" \
  -import "$PWD/firmware/stm32_controller" \
  -cleanBuild STM32_GPIO_Register/M6_Dual_Motor_Encoder_Bench \
  -cleanBuild STM32_GPIO_Register/M6_Dual_Motor_Encoder_Powered_Bench > "$work/build.log" 2>&1
tail -n 12 "$work/build.log"
python3 tools/m64_dual.py inspect --profile off
python3 tools/m64_dual.py inspect --profile powered
echo "Build log: $work/build.log"
BASH
```

`inspect` discovers installed nm, verifies ELF name/symbol sizes/range/config VM/
identity, prints SHA256 and addresses from actual ELF. No hardware access.
All actions resolve again; do not rebuild/replace ELF during a measurement session.
Firmware version must60401, off profile_id1/allow_vm0, powered profile_id2/allow_vm1.
Version/address alone does not establish the actual flashed hash; keep verify log.

## Flash VM-OFF profile — only user, after header/electrical checks

VM remains physically disconnected. Close CubeIDE Debug/CubeProgrammer GUI;
one operator/client, no concurrent capture writer. This block explicitly flashes
and resets; later helper diagnostics never halt/reset/flash.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair && bash <<'BASH'
set -euo pipefail
cli=(/opt/st/stm32cubeide_2.2.0/plugins/com.st.stm32cube.ide.mcu.externaltools.cubeprogrammer.linux64_*/tools/bin/STM32_Programmer_CLI)
test "${#cli[@]}" -eq 1
"${cli[0]}" -l stlink-only
read -r -p 'Verified ST-LINK serial: ' serial </dev/tty
test -n "$serial"
elf="$PWD/firmware/stm32_controller/M6_Dual_Motor_Encoder_Bench/STM32_GPIO_Register_M6_Dual_Motor_Encoder_Bench.elf"
python3 tools/m64_dual.py inspect --profile off
log=$(mktemp /tmp/m64-off-user-flash.XXXXXX.log)
"${cli[0]}" -c port=SWD sn="$serial" mode=HOTPLUG -w "$elf" -v -rst 2>&1 | tee "$log"
echo "Flash verification log: $log"
BASH
```

If verify fails, stop, retain log/VM-OFF. Do not silently choose the powered ELF.

## Boot, stationary and frozen snapshots

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair && bash <<'BASH'
set -euo pipefail
read -r -p 'Verified ST-LINK serial: ' serial </dev/tty
python3 tools/m64_dual.py boot --profile off --sn "$serial"
sleep 1
python3 tools/m64_dual.py capture --profile off --sn "$serial"
BASH
```

Expected: version0x60401/profile1/VM0, state/enabled/running/compare_a/compare_b0,
boot mailbox stop1/request0, faults/motor_faults0, a_error/b_error0, a_valid/b_valid1.
Counts establish relative baseline, not absolute wheel zero. Two stationary
captures: raw/position stable, both samples/timestamps advance, gap nominal10ms.
Measure actual STBY/PWMA/PWMB≈0V at disabled; check input levels after interface
verification. Flags alone do not prove output levels or hardware encoder operation.

Helper saves152-byte `.bin`/JSON, CLI logs and ELF hash in `/tmp/m64_*`. Every
capture uses a new ID, even sequence and separate readback at snapshot+148.
No torn64bit positions accepted. Do not use a raw live read as atomic data.
No reset/count-register write between paired captures. Faults latch; record
error/global/per-encoder fault bits, STOP, diagnose before reset in a separate session.

## Independent quadrature simulated inputs

With real C1/C2 disconnected, idle pull-ups give11. Test A via PA0/PA1 or B via
PA6/PA7. Capture before; deliberately apply11→01→00→10→11 (first channel down,
then second down, release first, release second); capture after. Reverse sequence
11→10→00→01→11, capture before/after again **without resetting**.

Standalone paired-capture command (run once for each channel/direction, no automated GPIO):

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair && bash <<'BASH'
set -euo pipefail
read -r -p 'Verified ST-LINK serial: ' serial </dev/tty
python3 tools/m64_dual.py capture --profile off --sn "$serial"
read -r -p 'Perform ONE specified simulated sequence, then press Enter: ' done </dev/tty
python3 tools/m64_dual.py capture --profile off --sn "$serial"
BASH
```

Expected active encoder net+4 or−4 according to the specified ordering; other
encoder position unchanged. Repeat independently for A and B, then return to
baseline by opposite sequence. Do not infer individual edge correctness or
absence of bounce from final count. Real B sign remains uncalibrated. No movement
requirement for geared wheel/manual tests to run this simulated check.
TIM3 raw wraps65535→0, signed position handles that; do not write CNT to simulate
wrap on hardware. Width/overflow/half-range tests are host-only in this stage.

## Logical single-channel and dual-channel commands, VM-OFF only

First verify held STOP priority; sends fresh ENABLE without releasing held STOP:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair && bash <<'BASH'
set -euo pipefail
read -r -p 'Verified ST-LINK serial: ' serial </dev/tty
python3 tools/m64_dual.py held_stop --profile off --sn "$serial"
BASH
```

Expected disabled/PWM0 despite fresh acknowledged ENABLE. Then run this block
once per chosen command from A_FORWARD,A_REVERSE,B_FORWARD,B_REVERSE,BOTH_PP,
BOTH_NN,BOTH_PN,BOTH_NP. **One explicit request/pulse per invocation**, no automatic
list iteration or reversal. Inspect results before choosing the next command:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair && bash <<'BASH'
set -euo pipefail
read -r -p 'Verified ST-LINK serial: ' serial </dev/tty
read -r -p 'ONE electrical command (e.g. A_FORWARD or BOTH_PN): ' command </dev/tty
python3 tools/m64_dual.py "$command" --profile off --sn "$serial"
BASH
```

Before must be healthy disabled. Helper derives fresh sequence, ENABLE then one
direction request, records before/after without resetting counters, ends held
STOP even after attempted cleanup on failure. Terminal EXPIRED, both compares0,
latched requested directions match table, errors/faults0; samples continue.
STBY must remain LOW and VM physically absent even during logic pulse; inactive
channel remains both inputs LOW/CCR0 for single-channel cases. Requested dirs
retained after STOP are not physical feedback. To observe CCR160/actual pulse
timing requires appropriate acquisition within100ms; CLI may miss it entirely.
Do not increase duty/duration or infer waveform/active STOP from terminal views.

After commands, do one more simulated A/B sequence while idle and paired captures
to confirm continued independent acquisition. No actual motion is expected.
Final STOP; `disable` is also supported as fresh DISABLE request:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair && bash <<'BASH'
set -euo pipefail
read -r -p 'Verified ST-LINK serial: ' serial </dev/tty
python3 tools/m64_dual.py stop --profile off --sn "$serial"
python3 tools/m64_dual.py capture --profile off --sn "$serial"
BASH
```

Acceptance only from actual evidence: safe boot/VM0/output inhibition, stationary
both counters, independent simulated counts, all eight logical request ACKs,
post-STOP acquisition/coherent snapshots and final safe outputs. Fault/motor/HAL
mock tests do not establish physical safety. Archive hashes/logs/user voltages
and exact wiring; unmeasured/unperformed cases remain NOT MEASURED/NOT RUN.

## M6.4C — future powered stage, NOT authorized/performed by this task

Prerequisites: motorB winding/interface/header/sign checks, driver suitability,
dual-source continuous/startup capacity/dynamic rails and protection assessed.
Battery supplier-advertised overcharge/overdischarge/short-circuit protection
is not proof of overcurrent threshold or dual current capability; no additional
external fuse exists. Prior single-motor success does not close this gate.

User sequence after a separate controlled hardware plan: power OFF wiring,
VM disconnected → flash exact powered profile (profile2/allow_vm1) → boot/idle
safe check and static measurements with VM absent → establish source/driver
protection and direct VM cut method → secure unloaded motors → logic before
VM → motorA alone, motorB alone, then simultaneous, then opposite electrical
directions, one100ms/20% pulse each. Observe rotation and encoder signs separately;
left/right and chassis normalization are not determined here. Stop fully and
inspect terminal/error before any new ENABLE/direction. Do not compensate missing
motion/count by more duty/time; zero delta is not an established stall fault.

Future powered helper command, **do not run before dual protection/capacity gate**:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair && bash <<'BASH'
set -euo pipefail
read -r -p 'Verified ST-LINK serial: ' serial </dev/tty
read -r -p 'ONE assessed electrical command (A alone, then B, then both): ' command </dev/tty
python3 tools/m64_dual.py "$command" --profile powered --sn "$serial" --source-protection-confirmed
BASH
```

Flag is attestation only, not protection evidence. No automatic powered retries.
Continue capture/STOP with `--profile powered`; off helper must reject powered
firmware. No debugger halt/reset/reflash while VM powered. Any anomaly: STOP and
physical VM cut, do not auto retry. Power-off STOP/disabled → VM OFF → logic OFF.
No independent emergency-stop/watchdog claim. Keep M6.3C procedural-deviation
record and source gate intact. M6.4A remains CODE/HOST/BUILD; later reviewed M6.4B evidence is conditional
VM-OFF acceptance only. No powered dual evidence was generated here.
