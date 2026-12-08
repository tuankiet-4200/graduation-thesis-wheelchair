# M7.2B — Prepared PI hardware runbook (NOT EXECUTED)

08/12/2026. Review gate only. These are proposed **future user-operated** steps;
no flash, connection, reset, SWD acquisition/write or motor operation is authorized
or performed by the implementation task. Do not skip gates because binaries exist.
[Implementation/ABI](M7_2B_PI_BENCH.md) · [software verification](evidence/M7_2B_PI/verification.json).
M7.2C requires separate approval and reviewed evidence. Stop before Gate1 hardware work.

## Gate1 — physical source, wiring and power cut

Before any separately approved physical trial, operator confirms both wheels
lifted/unloaded, hands/cables clear, accessible immediate motor-source disconnect,
no prolonged stall. Use exactly existing pin map (report); common ground and3.3V
logic, STBY external pull-down intact, correct A RIGHT/B LEFT/sign convention.
VM is physically disconnected for flash and VM-OFF stages; boot/profile flags
cannot substitute for physical disconnection. Check VM/VCC polarity/voltage and
encoder wiring/signal levels; do not short two driven encoder outputs to ground
for a simulated test. Disconnect real C1/C2 if substituting simulated quadrature.

Battery supplier advertises overcharge/overdischarge/short-circuit protection.
Discharge overcurrent threshold,continuous capacity and protection adequacy of
complete motor path remain unverified. Reported3A fuse/switch/470µF are not proof
of coordination, startup/stall capability or LM2596 module rating. Preserve source
protection gate and M6.3C procedural deviation. Review measured supply/current/
sag/thermal behavior for each trial; unknown source capability blocks expansion,
especially simultaneous powered runs. Software flags are operator attestations,
not electrical validation. Do not describe the battery as wholly unprotected.

## Gate2 — reproduce build and select exact ELF offline

Commands below perform build/ELF inspection only. Isolated copy preserves old
working/tested artifacts and unrelated IDE metadata. Close the IDE before a build
if it would concurrently rewrite project configuration. From repository root:

```sh
cd ~/Projects/graduation-thesis-wheelchair
export M72_BUILD_ROOT="$(mktemp -d /tmp/m72-user-build.XXXXXX)"
python3 - <<'PY'
import os, subprocess, shutil
from pathlib import Path
out=Path(os.environ['M72_BUILD_ROOT'])/'source'
paths=subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','-z']).split(b'\0')
for item in paths:
    if not item: continue
    p=Path(os.fsdecode(item))
    if not str(p).startswith(('firmware/stm32_controller/','firmware/common/')) or not p.is_file(): continue
    dest=out/p; dest.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(p,dest)
print(out)
PY
/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration "$M72_BUILD_ROOT/ide_config" -data "$M72_BUILD_ROOT/workspace" \
  -import "$M72_BUILD_ROOT/source/firmware/stm32_controller" \
  -cleanBuild STM32_GPIO_Register/M72_PI_Logic_Bench \
  -cleanBuild STM32_GPIO_Register/M72_PI_Powered_Bench \
  > "$M72_BUILD_ROOT/build.log" 2>&1
```

Review log: both actual builds0errors/0warnings, not just clean-only sections.
Working artifacts already built in M7.2B are also available under new ignored
profile directories. Select the exact one that will be flashed; current ELF/BIN
identities are in the report/verification JSON. Rebuilding changes ELF identity;
never attribute current static addresses to another ELF without inspection.

```sh
export M72_LOGIC_ELF="$PWD/firmware/stm32_controller/M72_PI_Logic_Bench/STM32_GPIO_Register_M72_PI_Logic_Bench.elf"
export M72_POWERED_ELF="$PWD/firmware/stm32_controller/M72_PI_Powered_Bench/STM32_GPIO_Register_M72_PI_Powered_Bench.elf"
python3 tools/m72_pi.py inspect --profile logic --elf "$M72_LOGIC_ELF"
python3 tools/m72_pi.py inspect --profile powered --elf "$M72_POWERED_ELF"
sha256sum "$M72_LOGIC_ELF" "$M72_POWERED_ELF"
```

To extract exact symbols and matching BINs offline after selecting the ELF paths:

```sh
export M72_ARM_TOOLS='/opt/st/stm32cubeide_2.2.0/plugins/com.st.stm32cube.ide.mcu.externaltools.gnu-tools-for-stm32.14.3.rel1.linux64_1.0.100.202602081740/tools/bin'
"$M72_ARM_TOOLS/arm-none-eabi-nm" -S --defined-only "$M72_LOGIC_ELF" | rg 'g_m72_(input|status|snapshot|snapshot_request|trace)$'
"$M72_ARM_TOOLS/arm-none-eabi-nm" -S --defined-only "$M72_POWERED_ELF" | rg 'g_m72_(input|status|snapshot|snapshot_request|trace)$'
"$M72_ARM_TOOLS/arm-none-eabi-objcopy" -O binary "$M72_LOGIC_ELF" "${M72_LOGIC_ELF%.elf}.bin"
"$M72_ARM_TOOLS/arm-none-eabi-objcopy" -O binary "$M72_POWERED_ELF" "${M72_POWERED_ELF%.elf}.bin"
sha256sum "${M72_LOGIC_ELF%.elf}.bin" "${M72_POWERED_ELF%.elf}.bin"
```

If selecting isolated rebuilt ELF, replace each path with its exact
`$M72_BUILD_ROOT/source/firmware/stm32_controller/<profile>/...elf` first. The helper
uses offline nm and validates five symbol sizes/RAM ranges, profile macros and
ELF naming. ABI0x00070202, logic1/VM0 vs powered2/VM1. Live identity is checked
before writes; this is not a cryptographic flash readback. Preserve flash log,
selected ELF/BIN hashes and later evidence together.

Only after explicit future authorization: flash **logic ELF with VM physically
disconnected**, using the established CubeProgrammer download/verify process and
explicit verified probe serial. No flash command is executed or automated here.
Close all IDE debug sessions/raw CLI sessions before helper use; do not halt core.
Assign the **operator-verified** ST-LINK identity (no discovery command executed):

```sh
export M72_SN='REPLACE_WITH_VERIFIED_HEXADECIMAL_STLINK_SERIAL'
```

## Gate3 — disabled boot and stationary feedback, VM disconnected

Future hardware-facing commands (not run during M7.2B):

```sh
python3 tools/m72_pi.py boot --profile logic --elf "$M72_LOGIC_ELF" --sn "$M72_SN"
python3 tools/m72_pi.py capture --profile logic --elf "$M72_LOGIC_ELF" --sn "$M72_SN" --label stationary_1
python3 tools/m72_pi.py capture --profile logic --elf "$M72_LOGIC_ELF" --sn "$M72_SN" --label stationary_2
```

Boot requires untouched mailbox `{stop:1,request:0,duration:100,target:30,binding:0}`.
Expected frozen state DISABLED0,init1,allow_vm0,profile1,faults0; both PI disabled,
I/duty0,logical/electrical effort0,driver/STBY0,CCR1/CCR2=0. Operator measures STBY
LOW and safe direction GPIOs; check PWM with suitable instrument if available.
The helper/register state does not prove physical voltage/waveform. Both raw
valid/error0 and estimator valid/fresh are required after100ms warm-up; sample
count/tick should advance. Continuous zero valid/fresh RPM/raw delta for200ms
sets stationary1. Compare frozen IDs/even sequences; never use a torn live status
as before/after evidence. HOTPLUG execution-between-accesses does not prove zero
transient interruption, configured periods do not prove instrumental timing.

Stop on wrong profile, faulty counts, unintended output or missing physical
isolation. Do not repair these by automatically resetting or enabling VM.

## Gate4 — VM-OFF logical PI, six commands, STOP and expiry

After human stationary confirmation, helper performs fresh ENABLE then one bound
START. Real encoders may stay connected for stationary logical tests. For manual
simulated counts, disconnect real outputs and keep VM disconnected; inherited
pull-ups allow1kΩ temporary GND pulls. Use prior quadrature procedure, do not
claim encoder output validity from simulated inputs. A/B signs are normalized
once; RIGHT forward feedback needs negative electrical A counts, LEFT positive B.
Slow hand input verifies sign/logic only, not physical20ms speed tracking.

Example individual logical trial (nonzero logical PI; physical compares/STBY stay0):

```sh
python3 tools/m72_pi.py RIGHT_FORWARD --profile logic --elf "$M72_LOGIC_ELF" --sn "$M72_SN" --duration-ms 1000 --target-rpm 30 --stationary-confirmed
python3 tools/m72_pi.py trace --profile logic --elf "$M72_LOGIC_ELF" --sn "$M72_SN"
```

Trace may still be collecting500ms tail when command returns; retrieve only after
completion. Incomplete retrieval fails without retrying motion. Explicitly repeat
trace read later, never rerun movement to obtain missing evidence. Save binary,
JSON and CLI logs from printed `/tmp/m72_*` evidence directories to durable storage.

Repeat one bounded run at a time for RIGHT_BACKWARD,LEFT_FORWARD,LEFT_BACKWARD,
BOTH_FORWARD,BOTH_BACKWARD. Allow physical/software stationary and finished tail
between trials; helper automatically downloads prior complete generation before
any new ENABLE. It refuses unfinished tail/trace. A single completed trace is
preserved in MCU until next accepted START/init, not an unlimited archive.

Verify requested duration/target,ACK/run sequence,active mask and enabled PI match
command; inactive PI and duty remain0. Right electrical duty is negative normalized,
left same sign; compare equivalent only for powered profile. Check START/termination
records,nominal20ms trace,actual control_dt≤50,feedback age≤20 and changing sample
counts,all fault/dropped flags0. During tail disabled PI/I/duty/CCR0; counts and
speed may continue/coast. Speed is never forced0 at STOP.

Active STOP test requires an observed RUNNING frozen snapshot. Suggested logic:

```sh
python3 tools/m72_pi.py BOTH_FORWARD --profile logic --elf "$M72_LOGIC_ELF" --sn "$M72_SN" --duration-ms 3000 --target-rpm 30 --stationary-confirmed --captures 2 --interval-ms 100 --stop-after-capture 1
python3 tools/m72_pi.py trace --profile logic --elf "$M72_LOGIC_ELF" --sn "$M72_SN"
python3 tools/m72_pi.py stop --profile logic --elf "$M72_LOGIC_ELF" --sn "$M72_SN"
```

The stop command works disabled/armed/running/faulted without fresh authorization.
All hardware actions use explicit SN and shared M7 serial lock; a busy lock fails,
not concurrent STOP racing. **Use physical power cut for urgency**; SWD/host latency
is not a safety-rated stop path. CLI failures/interrupt attempt STOP after recognized
identity, never retry START. A short run can expire before host observes RUNNING;
that is not active STOP proof. Test timeout separately: no STOP until bounded expiry,
then inspect termination=deadline4,end-start≥requested duration,disarmed/no restart.
Do not infer measured hardware deadline/STOP latency from host transaction time.

## Gate5 — review VM-OFF evidence before any powered operation

Review before/armed/running/terminated frozen frames, complete trace and physical
measurements. Require VM0physical zero outputs,correct signs/commands,STOP/expiry,
fault-free fresh counts and no recorder drops. Review fault injection on host;
physical wiring fault tests need separate safe plan. Preserve all files/hashes.
Any fault latches globally; no helper reset/clear. Save diagnostics and obtain
explicit recovery approval with VM removed rather than silently resetting.

## Gates6–8 — later approved individual powered trials and gain review

Do not execute without gate5 review and source/protection/stationary approval.
Power off VM,flash exact powered ELF with VM disconnected,inspect powered boot
(profile2,VM1 but disabled0output),check logic power/common ground/power cut,then
connect motor source last. Begin one wheel,30RPM/100ms,other wheel uncommanded,
both lifted. Example for **future approved** operator use:

```sh
python3 tools/m72_pi.py RIGHT_FORWARD --profile powered --elf "$M72_POWERED_ELF" --sn "$M72_SN" --duration-ms 100 --target-rpm 30 --source-protection-confirmed --stationary-confirmed
python3 tools/m72_pi.py trace --profile powered --elf "$M72_POWERED_ELF" --sn "$M72_SN"
python3 tools/m72_pi.py stop --profile powered --elf "$M72_POWERED_ELF" --sn "$M72_SN"
```

Review actual rotation/encoder sign,current/VM sag,noise/stall/temperature and
trace target/measured/P/I/output before increasing bounded duration. Never infer
acceptable current from no-load ratings or low duty; do not hold stall. Repeat
other direction/left wheel only after disabled,stationary and fresh enable. Shared
STBY means inactive channelCCR0 is not established independent high impedance.
Cap remains200permille/CCR160; no automatic reverse or lease refresh.

Only if separate review allows it, extend duration incrementally≤4000ms fitting
remaining5000ms lease. Individual active STOP uses e.g3000ms and
`--captures 2 --interval-ms 100 --stop-after-capture 1` with the same powered gates;
observe actual RUNNING before STOP,physical output disable/coasting afterward.
A500ms tail may be shorter than physical stopping; capture later stationary frames.
No precise settling/overshoot/RPM/latency acceptance without appropriate independent
measurement. Change gains only via documented rebuild/reverification,not SWD writes.
If faulty/unexpected motion,cut VM,save evidence and stop expansion.

## Gates9–10 — dynamic source review, then simultaneous lifted-wheel trials

Require measured dynamic source/current/sag/thermal capability and protection
review for simultaneous starts/operation. Earlier individual runs or installed
fuse do not establish it. Only after separate approval use BOTH_FORWARD/BACKWARD
with additional `--dual-source-confirmed`; start100ms,never pivot. Example template:

```sh
python3 tools/m72_pi.py BOTH_FORWARD --profile powered --elf "$M72_POWERED_ELF" --sn "$M72_SN" --duration-ms 100 --target-rpm 30 --source-protection-confirmed --dual-source-confirmed --stationary-confirmed
python3 tools/m72_pi.py trace --profile powered --elf "$M72_POWERED_ELF" --sn "$M72_SN"
```

Compare both independent efforts,correct signs,target tracking,global shutdown,
no driver re-enable per update,complete trace with0drops. Neither completion nor
saturation proves tracking/stability. No chassis/occupant test in this runbook.

## Gate11 — final STOP, power-off and evidence audit

```sh
python3 tools/m72_pi.py stop --profile powered --elf "$M72_POWERED_ELF" --sn "$M72_SN"
python3 tools/m72_pi.py capture --profile powered --elf "$M72_POWERED_ELF" --sn "$M72_SN" --label final_stationary_1
python3 tools/m72_pi.py capture --profile powered --elf "$M72_POWERED_ELF" --sn "$M72_SN" --label final_stationary_2
python3 tools/m72_pi.py trace --profile powered --elf "$M72_POWERED_ELF" --sn "$M72_SN"
```

Require both PI disarmed,I/duty0,STBY/CCRs0,no automatic restart; operator confirms
mechanical stationary and physical output state. Disconnect VM first,then logic
power; do not change wiring while energized. STOP/disable before normal power-off;
use source disconnect immediately for emergency. Keep original binaries/JSON/CLI
logs/ELF+BIN hashes,source conditions and human observations with rejected trials.
Offline decode commands (no hardware):

```sh
python3 tools/m72_pi.py decode --binary /absolute/path/to/capture.bin
python3 tools/m72_pi.py decode-trace --binary /absolute/path/to/trace.bin
```

Default trace decoder requires completion; `--allow-incomplete` is diagnostic only.
Review snapshot consistency,latency limitations,trace intervals,dropped count and
all physical limits before milestone classification/any future checkpoint.
