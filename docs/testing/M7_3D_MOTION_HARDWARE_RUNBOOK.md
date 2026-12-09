# M7.3D final geometry — future M7.3E runbook

Updated2026-12-09. M7.3D integration review approved. **E-A operator acquisitions
and powered acquisitions are verified;M7.3F conditional closure/checkpoint review
is pending.** Hardware command blocks
below remain instructions requiring separate authorization;this offline closure
executed none of them. Completed E-A evidence is linked at the end.
No powered ground motion. Both wheels must be lifted for every powered test.
[Current verification](evidence/M7_3D_GEOMETRY_READINESS/verification.json),
[integration/ABI](M7_3D_MOTION_BENCH_INTEGRATION.md).

## 1. Exact artifacts, environment and serial selection

The following setup/hash/ELF inspection is offline. It selects actual durable local
artifacts, not expired /tmp paths. In an Ubuntu terminal:

```sh
cd ~/Projects/graduation-thesis-wheelchair
export M73_ARCHIVE="$PWD/firmware/stm32_controller/M73_Motion_Powered_Bench/readiness_20261209_v1"
export M73_LOGIC_ELF="$M73_ARCHIVE/artifacts/logic/STM32_GPIO_Register_M73_Motion_Logic_Bench.elf"
export M73_POWERED_ELF="$M73_ARCHIVE/artifacts/powered/STM32_GPIO_Register_M73_Motion_Powered_Bench.elf"
(cd "$M73_ARCHIVE" && sha256sum -c SHA256SUMS)
python3 docs/testing/evidence/M7_3D_GEOMETRY_READINESS/verify.py --local
python3 tools/m73_motion.py inspect --profile logic --elf "$M73_LOGIC_ELF"
python3 tools/m73_motion.py inspect --profile powered --elf "$M73_POWERED_ELF"
export STM32_CLI="$(python3 - <<'PY'
import sys
sys.path.insert(0,'tools')
import m63a_vmoff
print(m63a_vmoff.find_tool('STM32_Programmer_CLI'))
PY
)"
```

Require hash PASS and exact expected geometry in both inspections. Current build
identities:

| Artifact | SHA-256 |
|---|---|
| Logic ELF |`696631a60c0ecf4523d684da18b9ca42af097476bcec5efc1455a00ec6414f8b`|
| Logic BIN |`364b4258a52426f96e16120e28ed4a00ea7e8c0dec64d7c85406123433d09788`|
| Powered ELF |`7573c507723e712835df0bf50bf3d59f3252308f68c5934249e03194e63e9ecc`|
| Powered BIN |`51d0f13e5e19ddb3a5ef88c4b75e33c939849ef4906f799d58a931f71dc9556a`|

Logic: profile1/allow_vm0, synthetic track0.172m/kind1/confirmed0/mask0/revision1.
Powered: profile2/allow_vm1, physical track0.120m/kind2/confirmed1/mask1/revision2.
Only track has measured provenance (operator2026-12-09);43mm/1400CPR per wheel
remain nominal. Physical geometry flags alone do not authorize motor output.

For later authorized hardware work, enter the verified probe serial manually; do
not auto-select the first probe. Retain acquisitions outside /tmp using TMPDIR:

```sh
printf '%s\n' 'Enter the verified ST-LINK serial, then press Enter:'
IFS= read -r STLINK_SN
export STLINK_SN
export TMPDIR="$M73_ARCHIVE/acquisitions"
mkdir -p "$TMPDIR"
```

Every hardware command uses `--sn` or `sn=...`; empty serial is rejected. Do not run
another debugger/helper simultaneously. Each helper invocation prints its own
evidence directory, saves raw bytes+JSON/ELF identity/CLI transaction logs and uses
a shared serial lock. A busy lock blocks another STOP helper; use the independent
physical VM cut immediately if urgent. No movement retry or automatic reset/clear.

## 2. Wiring and physical prerequisites

Before E-A: VM physically disconnected, real C1/C2 disconnected from GPIO for first
synthetic checks, common ground verified, STBY external10kΩ pull-down retained.
Before any powered step: both wheels clear/lifted, secure mechanics, independent
physical VM cut accessible, operator watching both wheels throughout. Do not rely
on SWD completion as proof of rotation or stopping.

| Resource | Existing MCU assignment |
|---|---|
| Motor A/right |PD0 AIN1,PD1 AIN2|
| Shared STBY |PD2,external10kΩ pull-down|
| Motor B/left |PD3 BIN1,PD4 BIN2|
| PWM |PD12/PD13 TIM4_CH1/CH2 AF2,PSC0 ARR799,20kHz,CCR≤160|
| Encoder A |PA0/PA1 TIM2_CH1/CH2 AF1,32-bit TI12 x4|
| Encoder B |PA6/PA7 TIM3_CH1/CH2 AF2,16-bit TI12 x4|
| SWD |PA13/PA14 preserved|

Actual header positions must come from retained board/continuity evidence, not this
table. Adapters retain GPIO_PULLUP,filter0,rising polarity,no prescaler. Before
connecting real C1/C2 recheck output topology/HIGH/LOW voltage/pull requirements,
3.3V compatibility,VCC/GND,signal transitions and onboard loading. Stationary low
readings alone do not characterize outputs; do not infer wire colors.

## 3. E-A — VM-OFF flash and boot/stationary snapshots

Only after separate authorization, operator verifies VM OFF and real C1/C2 isolated,
then manually flashes the hash-verified Logic ELF. This command changes device state:

```sh
"$STM32_CLI" -c port=SWD sn="${STLINK_SN:?Verified serial required}" mode=UR -w "$M73_LOGIC_ELF" -v -rst
```

After boot, wait at least1s for speed-window/stationary observation, then:

```sh
python3 tools/m73_motion.py boot --profile logic --elf "$M73_LOGIC_ELF" --sn "${STLINK_SN:?Verified serial required}"
python3 tools/m73_motion.py capture --profile logic --elf "$M73_LOGIC_ELF" --sn "${STLINK_SN:?Verified serial required}"
sleep 1
python3 tools/m73_motion.py capture --profile logic --elf "$M73_LOGIC_ELF" --sn "${STLINK_SN:?Verified serial required}"
```

Require ABI0x00070301,init_state1,profile1/allow_vm0,geometry_valid1,
powered_geometry_allowed0,DISABLED0,faults0,boot mailbox `(1,0,3000,0,0,0)`.
Both PI disabled/I0,CCR0,driver/STBY bits0. Measure PD2 LOW/PWM inactive separately.
Two frozen frames must show advancing tick/sample generations, stable stationary
counts,fresh valid paired RPM0 and stationary dwell≥200ms. Cookie/even sequence
proves a coherent software frame, not physical safety or zero SWD interruption.

For these exact ELF identities, actual symbols are:

| Symbol | Logic | Powered | Bytes |
|---|---|---|---:|
| g_m73_input |0x20014368|0x20014368|24|
| g_m73_status |0x20014198|0x20014198|464|
| g_m73_snapshot |0x20013fc8|0x20013fc8|464|
| g_m73_snapshot_request |0x20013fc0|0x20013fc0|4|
| g_m73_trace |0x20000030|0x20000030|81808|
| g_m73_geometry |0x080064a8|0x08006560|64|

Helper resolves symbols from the actual supplied ELF on every invocation. Rediscover
after any rebuild; do not blindly use these addresses. Status header128B/geometry64B/
record272B;trace header208B+300 records272B;publish_seq@12,snapshot cookie@16.
Live multiword SWD reads are not atomic. No raw RAM write commands are provided.

## 4. E-A — stationary-feedback target tests and active STOP

These four examples are **independent trials**, not an unattended movement sequence.
Run one, then complete §5 capture/trace/review/ACK before choosing the next. With
stationary inputs they check target signs and STOP, not wheel movement or completed
90-degree turns. Both physical CCRs and STBY must remain0 for every logic command.

```sh
python3 tools/m73_motion.py FORWARD --profile logic --elf "$M73_LOGIC_ELF" --sn "${STLINK_SN:?Verified serial required}" --stationary-confirmed --duration-ms 1000 --captures 1 --stop-after-capture 1
```

```sh
python3 tools/m73_motion.py BACKWARD --profile logic --elf "$M73_LOGIC_ELF" --sn "${STLINK_SN:?Verified serial required}" --stationary-confirmed --duration-ms 1000 --captures 1 --stop-after-capture 1
```

```sh
python3 tools/m73_motion.py TURN_LEFT --profile logic --elf "$M73_LOGIC_ELF" --sn "${STLINK_SN:?Verified serial required}" --stationary-confirmed --duration-ms 3000 --captures 1 --stop-after-capture 1
```

```sh
python3 tools/m73_motion.py TURN_RIGHT --profile logic --elf "$M73_LOGIC_ELF" --sn "${STLINK_SN:?Verified serial required}" --stationary-confirmed --duration-ms 3000 --captures 1 --stop-after-capture 1
```

Each motion action explicitly submits one ARM+START, takes `before`,`armed`,
`observe_01`, then sends STOP and captures `active_stop_after`. Require an actual
active-before snapshot and off-after snapshot; if SWD is too slow and the bounded
run already ended, the active-STOP result is inconclusive, not PASS. Do not retry
automatically. Without timely STOP, a stationary-encoder pivot cannot complete and
will timeout/fault; firmware has no full no-motion detector. Failure requires review
and a separately authorized VM-OFF reset if faulted. Helper has no fault-clear API.

| Intent | Normalized right/left targets | Electrical A/B signs |
|---|---|---|
| FORWARD |+30/+30RPM|−/+|
| BACKWARD |−30/−30RPM|+/−|
| TURN_LEFT |+30/−30RPM|−/−|
| TURN_RIGHT |−30/+30RPM|+/+|

## 5. E-A — final stationary, completed trace and ACK

Independent priority STOP/revoke commands for the Logic ELF:

```sh
python3 tools/m73_motion.py stop --profile logic --elf "$M73_LOGIC_ELF" --sn "${STLINK_SN:?Verified serial required}"
```

```sh
python3 tools/m73_motion.py revoke --profile logic --elf "$M73_LOGIC_ELF" --sn "${STLINK_SN:?Verified serial required}"
```

STOP/revoke do not require movement geometry/source/stationary confirmations, but
still require correct running identity and serial lock. Do not add a revoke merely
to a normal completion trial: it changes the termination reason. Use it as its own
reviewed restriction test. At STOP require STBY LOW first,CCR1/2=0,PI disabled/I0,
no restored output. Continue to observe settling/final stationary:

```sh
sleep 2
python3 tools/m73_motion.py capture --profile logic --elf "$M73_LOGIC_ELF" --sn "${STLINK_SN:?Verified serial required}"
python3 tools/m73_motion.py trace --profile logic --elf "$M73_LOGIC_ELF" --sn "${STLINK_SN:?Verified serial required}"
```

Review original frozen/trace data:stationary dwell200ms,final reason STOPPED for
explicit STOP,complete1,dropped0,correct run/trace generation,physical output still
inactive. Incomplete/drop/fault cannot be called successful completion. After
preserving and reviewing bytes, explicitly ACK:

```sh
python3 tools/m73_motion.py ack-trace --profile logic --elf "$M73_LOGIC_ELF" --sn "${STLINK_SN:?Verified serial required}"
```

ACK retrieves/saves the completed trace before writing its generation; it does not
erase old trace bytes. The next ARM workflow also saves a previous completed trace
before ACK/reuse. Never delete a failed trial, silently overwrite or auto-retry it.
Raw bytes, meaningful failed/successful traces and time series support thesis plots;
JSON decode/recomputed metrics do not replace originals.

## 6. E-A — separate synthetic movement/completion tests

Keep VM OFF and real C1/C2 disconnected. A temporary1kΩ-to-GND quadrature cycle
can verify final count signs, not produce a full turn: A sequence11→01→00→10→11
previously produced raw+4; reverse produced−4. Recheck both timers; normalized
A=−rawA,B=+rawB. Contact bounce/observed final counts do not prove individual edges.

Full logical pivots need a checked3.3V-compatible quadrature generator and common
ground (or separately approved actual manual encoder movement), not stationary
feedback. Never write TIM CNT/raw-feedback RAM to manufacture completion. Synthetic
logic track0.172m needs1400counts/wheel ideal and≥700 per-wheel contribution.
At30RPM/1400CPR,700counts/s=175 quadrature cycles/s per wheel. Provide opposite
normalized signs for left/right; stop generated movement after crossing, observe
coast/final overshoot and zero-RPM dwell. One-wheel-only input must not succeed.

Future left/right completion example, choose one after its own stationary check:

```sh
python3 tools/m73_motion.py TURN_LEFT --profile logic --elf "$M73_LOGIC_ELF" --sn "${STLINK_SN:?Verified serial required}" --stationary-confirmed --duration-ms 3000 --captures 2
```

```sh
python3 tools/m73_motion.py TURN_RIGHT --profile logic --elf "$M73_LOGIC_ELF" --sn "${STLINK_SN:?Verified serial required}" --stationary-confirmed --duration-ms 3000 --captures 2
```

Then use §5 final capture/trace/ACK, expecting COMPLETED only if the recorded crossing,
both contributions and fresh settling satisfy the core. Without suitable inputs,
leave this test NOT RUN. Do not create an artificial hardware PASS.

## 7. E-B — geometry feasibility and unresolved gates

Track120mm was operator-measured2026-12-09;uncertainty and effective loaded track
were not supplied. Diameter43mm and CPR1400 remain nominal, not precisely calibrated.
Ideal90-degree wheel travelπb/4=0.094247779608m;0.697674418605rev;
976.744186047counts;constant30RPM time1.395348837209s.50% contribution is
488.372093023counts-equivalent (489 integer counts with nominal scale).
TURN_LEFT normalized right+/left−;TURN_RIGHT right−/left+.

Ideal time excludes startup,acceleration,coast and load. Request≥1896ms includes
provisional500ms reserve. Run≤4000ms,lease≤5000ms,settle≤1000ms/dwell200ms unchanged;
request+1000 must fit the *remaining* lease.3000ms is feasible algebraically but not
a startup-reliability guarantee. No automatically increased duration/gain/duty.

**Before connecting VM:** pass/review E-A, verify real encoder electrical levels,
signs/wiring/common ground and stationary stability; secure lifted wheels and
accessible independent power cut; review source/protection and loaded electrical
limits. Battery supplier advertises overcharge/overdischarge/short protection.
Discharge-overcurrent threshold,continuous current and complete path adequacy remain
unverified;no external fuse. LM2596 nominal voltage does not prove dynamic current
capability. Retain prior procedural deviation/source-protection gate. These flags
below require actual operator review, not a command-line bypass.

Power-on:VM disconnected → logic/encoder/wiring checks → operator flash reviewed
powered ELF with VM off → healthy disabled snapshot/electrical off checks → measure
DC-DC voltage/polarity → complete source review → connect VM while wheels lifted →
verify powered idle → one bounded trial. No present authorization to execute this.

Future powered flash, still with VM physically disconnected:

```sh
"$STM32_CLI" -c port=SWD sn="${STLINK_SN:?Verified serial required}" mode=UR -w "$M73_POWERED_ELF" -v -rst
```

```sh
python3 tools/m73_motion.py boot --profile powered --elf "$M73_POWERED_ELF" --sn "${STLINK_SN:?Verified serial required}"
python3 tools/m73_motion.py capture --profile powered --elf "$M73_POWERED_ELF" --sn "${STLINK_SN:?Verified serial required}"
```

Require geometry_valid1/powered_geometry_allowed1 but state DISABLED,permit0,CCR0,
STBY LOW,PI disabled. This explicitly demonstrates geometry alone does not move
motors. After source review and VM powered idle, re-capture stationary before each
independent trial. If either commanded wheel does not move, STOP/cut VM immediately;
do not wait for full turn/deadline or run a prolonged one-wheel powered pivot.

## 8. E-B — short unloaded trials and full encoder-derived pivots

Each example requires separate review and final capture/trace/ACK between trials.
Forward/backward are short500ms requests; slow SWD may miss active state and make
the active-STOP observation inconclusive. No automatic repeat/extension:

```sh
python3 tools/m73_motion.py FORWARD --profile powered --elf "$M73_POWERED_ELF" --sn "${STLINK_SN:?Verified serial required}" --stationary-confirmed --source-protection-confirmed --dual-source-confirmed --duration-ms 500 --captures 1 --stop-after-capture 1
```

```sh
python3 tools/m73_motion.py BACKWARD --profile powered --elf "$M73_POWERED_ELF" --sn "${STLINK_SN:?Verified serial required}" --stationary-confirmed --source-protection-confirmed --dual-source-confirmed --duration-ms 500 --captures 1 --stop-after-capture 1
```

There is no separate short arbitrary opposite-sign target API. A sub1896ms pivot
request is correctly rejected. For a short observation use a valid bounded2000ms
pivot request with explicit active STOP after the first snapshot, physical cut
available. This does not guarantee a fixed short pulse or test90-degree completion:

```sh
python3 tools/m73_motion.py TURN_LEFT --profile powered --elf "$M73_POWERED_ELF" --sn "${STLINK_SN:?Verified serial required}" --stationary-confirmed --source-protection-confirmed --dual-source-confirmed --duration-ms 2000 --captures 1 --stop-after-capture 1
```

```sh
python3 tools/m73_motion.py TURN_RIGHT --profile powered --elf "$M73_POWERED_ELF" --sn "${STLINK_SN:?Verified serial required}" --stationary-confirmed --source-protection-confirmed --dual-source-confirmed --duration-ms 2000 --captures 1 --stop-after-capture 1
```

Only after those checks and review, future encoder-derived90-degree trials use
3000ms bounded requests. No automatic reversal/correction/rearm:

```sh
python3 tools/m73_motion.py TURN_LEFT --profile powered --elf "$M73_POWERED_ELF" --sn "${STLINK_SN:?Verified serial required}" --stationary-confirmed --source-protection-confirmed --dual-source-confirmed --duration-ms 3000 --captures 2
```

```sh
python3 tools/m73_motion.py TURN_RIGHT --profile powered --elf "$M73_POWERED_ELF" --sn "${STLINK_SN:?Verified serial required}" --stationary-confirmed --source-protection-confirmed --dual-source-confirmed --duration-ms 3000 --captures 2
```

Require both wheel responses,crossing correct signed relativeπ/2,both contribution
criteria,off at crossing,no reverse,observed coast/overshoot,final stationary and
COMPLETED terminal result. Equal target RPM/50% contribution do not prove symmetric
physical travel or ground trajectory. Independently measure angle for future physical
accuracy assessment. Capture current/sag/thermal observations;do not prolong stalls.

Independent powered STOP and final evidence commands:

```sh
python3 tools/m73_motion.py stop --profile powered --elf "$M73_POWERED_ELF" --sn "${STLINK_SN:?Verified serial required}"
sleep 2
python3 tools/m73_motion.py capture --profile powered --elf "$M73_POWERED_ELF" --sn "${STLINK_SN:?Verified serial required}"
python3 tools/m73_motion.py trace --profile powered --elf "$M73_POWERED_ELF" --sn "${STLINK_SN:?Verified serial required}"
```

For a completion trial, capture/trace without adding a late STOP that could change
its result. After reviewing/saving final evidence:

```sh
python3 tools/m73_motion.py ack-trace --profile powered --elf "$M73_POWERED_ELF" --sn "${STLINK_SN:?Verified serial required}"
```

Power-off:STOP/revoke → commanded off/mechanical stop → physically disconnect VM →
retain logic power to save evidence → remove logic power. If abnormal,cut VM first.
STOP latency/current protection and SWD interruptions remain unmeasured unless
independent instruments are used. Fault recovery requires separately authorized
VM-OFF reset;no helper clear/reset command exists.

## 9. Nonintrusive target timing and acceptance

Use existing frozen captures/complete traces,no added profiling/reset commands:

```sh
python3 tools/m73_motion.py capture --profile logic --elf "$M73_LOGIC_ELF" --sn "${STLINK_SN:?Verified serial required}"
```

For a later approved powered trial use powered profile/ELF instead. Read
cycle_counter_available,step_cycles_max,motion_cycles_max,pi_cycles_max,
publish_cycles_max;at unchanged16MHz,cycles/16000=milliseconds. `step_cycles`
excludes diagnostic publication;publication has a separate maximum visible on the
next publish. Per-scope observed maxima are not WCET or a simultaneous whole-loop
measurement. Include interrupt effects and debugger observation limitations.
Trace control_dt_ms/step_gap_ms/sample_gap_ms and sample generations show observed
cadence;20ms PI/max50ms gate does not prove measured hard scheduling deadlines.

Static SRAM88840B plus1536B heap/stack reservations leaves40696B;maximum compiler
individual frame232B is not peak call-chain/interrupt stack. Stack watermark/WCET
are not currently measured;obtain a separately reviewed target observation before
claiming adequacy. Retain accepted double arithmetic and software helpers.

For every trial retain exact firmware identity,geometry provenance,supply/load/wiring,
operator notes,original frozen bytes and meaningful complete/failed traces,time
series and reproducible calculations. Use durable local archive/TMPDIR;commit compact
software summaries and selected unique hardware evidence under later authorization.
Never delete/rewrite M7.2 historical evidence. Gen9 startup/timing/root cause,Gen12
late-count discrepancy,full no-motion/mismatch monitoring,source/load/ground/trajectory
and production integration remain open. **Stop at E-A closure review now;do not begin E-B.**

## E-A acquisition result and current stop gate

The operator has completed the stationary-feedback E-A acquisitions. See
[verified closure](M7_3E_A_VM_OFF_HARDWARE_VERIFICATION.md) and
[333-record thesis CSV](evidence/M7_3E_A_VM_OFF/timeseries.csv).
Four logical trials passed active STOP/PI/ACK/output inhibition;no synthetic-moving
or actual90-degree completion is demonstrated. No independent PWM/STBY measurements.
Existing E-B commands above remain future instructions and were not executed by
this closure. Do not repeat hardware operations or start powered tests without a
separately authorized task. Preserve source-protection and all prior limitations.

## M7.3F stop gate after completed acquisitions

[Final closure report](M7_3F_FINAL_VERIFICATION.md) supersedes earlier pending E-B
status above:the operator completed7 unloaded powered trials in2 boot sessions.
Do not repeat them for this closure or execute the historical command blocks.
Evidence gives conditional encoder-derived verification only;physical automatic
stop confirmation was not explicitly supplied. Before ground,M7.4 bounded startup/
no-motion and wheel mismatch detection,global shutdown,explicit recovery/rearm and
source/loaded review are mandatory. No runtime fault-clear command is exposed;
observed recovery was MCU software reset with VM disconnected. Existing source-
protection gate/Gen9/Gen12/geometry limitations remain. Await checkpoint review;
no staging/commit/push,ground motion or M7.4 implementation in F.
