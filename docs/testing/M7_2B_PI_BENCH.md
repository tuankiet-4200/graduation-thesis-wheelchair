# M7.2B — STM32 Dual Motor PI Bench Integration

08/12/2026 · **CODE / HOST / BUILD VERIFIED**. Physical PI hardware NOT RUN.
Branch `feature/demo-runtime`, starting/current HEAD
`a0a2ea8d4508c6de590d3f281aea9c7720b64a6f`. Accepted M7.2A is intentionally
uncommitted. No hardware access, ST-LINK connection, SWD acquisition/write,
flash/reset/halt, motor activation, M7.2C testing, commit or push in this task.

[Verification matrix/hashes](evidence/M7_2B_PI/verification.json) ·
[Future operator runbook](M7_2B_PI_HARDWARE_RUNBOOK.md) ·
[Accepted core](M7_2A_PI_CONTROLLER_CORE.md) · [M7.1 evidence](M7_1_FINAL_AUDIT.md).
Existing M7.1 Conditional Hardware PASS does not establish PI stability or tuning.

## Files and integration boundary

New isolated firmware:

- `firmware/stm32_controller/M7PIBench/Inc/pi_bench.h`: supervisor, explicit wire ABI,
  fixed experimental configuration, driver boundary declarations.
- `M7PIBench/Src/pi_bench.c`: authorization, acquisition/PI scheduling, global
  shutdown, snapshots and bounded trace recorder.
- `M7PIBench/Src/pi_driver.c`: minimal isolated changing-duty adapter.
- `M7PIBench/Src/pi_main.c`: standalone HAL main/SysTick/fault entry points,
  same HSI clock configuration as existing benches.

New tools/tests: `tools/m72_pi.py`; `tests/pi_bench/{Makefile,test_bench.c,
test_helper.py,check_profile.py,baseline.json,README.md}`. Baseline captures accepted
firmware source hashes and the17 original canonical profile configurations.
New documentation: this report, runbook and `evidence/M7_2B_PI/verification.json`
plus saved host/build logs. Updated status/reference documents:
`PROJECT_STATUS.md`, `README.md`, architecture roadmap and architecture status.

Build configuration: `.cproject` appends only `M72_PI_Logic_Bench` and
`M72_PI_Powered_Bench`; `.gitignore` excludes their outputs. Existing profile
checkers in `tests/{m6_motor,encoder_count,dual_motor_encoder,encoder_speed,
powered_speed}/check_profile.py` and accepted uncommitted
`tests/pi_speed/check_isolation.py` allow the two isolated profiles.
`tests/dual_motor_encoder/fake_hal/stm32f4xx_hal.h` adds CR1/UDIS for the new adapter.
This is a host fixture extension, not a change to target HAL or old driver behavior.

Accepted `SpeedControl`, `EncoderSpeed`, all existing firmware C/H and `.ioc` are
byte-identical to task entry. No CubeMX regeneration, production runtime,
communication protocol, Grant/Epoch, Command Manager or Safety FSM change.
Pre-existing `.settings/language.settings.xml` bytes are preserved. M7.2A source,
unit tests and historical evidence remain; only its profile isolation checker is
extended to recognize this authorized integration.

The old `dual_motor_run()` refuses a running output and establishes open-loop
run timing. It cannot safely be called every20ms. The new adapter reuses
`dual_motor_init/enable/disable` and safe pin policy, sets direction once at START,
then updates paired PWM preloads without refreshing authorization. Old driver
source is unchanged. This is the demonstrated integration reason for the adapter.

## Interfaces, configuration and mapping

Public runtime: `pi_bench_init(context, now_ms)`, `pi_bench_step(context, now_ms)`,
`pi_bench_fatal(context, now_ms)`. Driver boundary: `pi_driver_arm`,
`pi_driver_apply(right_signed_permille,left_signed_permille)`, `pi_driver_off`.
The runtime owns two independent unchanged `pi_speed_t` instances and one unchanged
`wheel_speed_t` pair. No allocation, communication input, RTOS or control ISR.

| Parameter | Both controllers / runtime |
|---|---|
| Kp |4.0 permille/RPM, independent RIGHT/LEFT definitions |
| Ki |10.0 permille/(RPM·s), independent definitions |
| Core duty / integral cap |200permille; core conditional anti-windup unchanged |
| Core max_dt |100ms validation limit |
| Runtime nominal PI / maximum gap |20ms /50ms |
| Commands |Integer target magnitude20..30RPM, default30RPM; duration1..4000ms, default100ms |
| ENABLE lease |5000ms from accepted ENABLE; never refreshed by PI |
| Feedback |Nominal1400CPR,43mm; 10ms acquisition /100ms estimator window |
| PWM |HSI/APB1/TIM4 clock16MHz; PSC0, ARR799:16MHz/(1×800)=20kHz |
| Compare |floor(800×abs(duty)/1000), maximum160; resolution1CCR=1.25permille |

Gains are provisional and **not hardware-tuned**. To change later, edit only the
four `M72_{RIGHT,LEFT}_{KP,KI}` constants in `pi_bench.h`, rerun tests and clean
build both profiles, inspect/hash the new ELF and perform a separately approved
VM-OFF review before powered use. No gain mailbox, unrestricted writes or online
adaptation. Runtime checks the native configuration against the compiled constants;
an unexpected configuration change latches a global fault.

| Wheel | Motor pins | Encoder | Normalize feedback | Positive /negative normalized duty |
|---|---|---|---|---|
| RIGHT/A |PD0 AIN1, PD1 AIN2, PD12 TIM4_CH1 AF2 |PA0/PA1 TIM2 CH1/2 AF1,32bit |−1, only in existing estimator |A_REVERSE /A_FORWARD |
| LEFT/B |PD3 BIN1, PD4 BIN2, PD13 TIM4_CH2 AF2 |PA6/PA7 TIM3 CH1/2 AF2,16bit |+1 |B_FORWARD /B_REVERSE |

PD2 shared STBY retains external pull-down. Encoder pull-ups/filter0 and x4 TI12
are inherited unchanged. USART2 PA2/PA3 and SWD PA13/PA14 stay reserved.
Raw cumulative positions are electrical; normalized speed is calculated once by
the estimator. Duty mapping is applied once at the driver boundary. Positive
both targets mean vehicle-forward convention; negative both mean backward. No
pivot, live target change, odometry, RPM calibration or ground-motion claim.

## Authority, ordering and failure behavior

States: DISABLED0 → ARMED1 → RUNNING2 → DISABLED0; critical failure → FAULT3.
Boot overwrites stale mailbox with STOP=1,request0,duration100,target30,binding0;
all GPIO direction outputs LOW, STBY LOW, compares0, both PI disarmed. Warm-up is
allowed only disabled. Accepted ENABLE requires healthy stationary observations
and finished previous recorder; it does not enable the driver or PI.

START requires fresh sequence, bound immutable parameters, ARMED, stationary,
1..4000ms duration fitting **remaining** 5000ms lease and one of six commands.
Only selected PI instances are enabled, once, with fixed direction. Both PI
instances reset before each accepted START. Inactive PI remains disarmed. First
control update is due20ms after START; START itself leaves compares0/STBY LOW.

Each loop: handle STOP/disable first → poll encoder if due → update/get both speed
paths → validate both observations/configuration/state → fault shutdown → runtime
gap/lease/deadline expiry → normal command or PI update → diagnostics/trace/frozen
publication. After calculating both PI results, recheck pending STOP/disable and
request/parameter binding before any paired output write. A failure on either
side stops both even during a single-wheel trial; no new right duty is applied
when the left calculation fails in that cycle. Host injection verifies this.

Unsigned elapsed subtraction handles tick wrap. Encoder polling performs one
acquisition at actual elapsed≥10ms, no catch-up; inherited raw gap limit100ms.
Both valid/fresh finite speeds are required while ARMED/RUNNING. Runtime adds age
≤20ms relative to the latest encoder sample (not the beginning of100ms window),
and both sample generations must change since the previous PI cycle. Thus a
20ms PI step may use overlapping100ms windows, but cannot repeatedly integrate
an unchanged sample generation. Nonzero raw/estimator fault remains critical.

PI uses actual elapsed20..50ms once;25ms and50ms are tested. A RUNNING gap>50ms
faults even before PI is due again or expiry handling. Core100ms does not relax
this runtime50ms guard. STOP and deadlines are processed on every loop regardless
of PI due status. These are configured software rules; no physical WCET, jitter
or STOP latency has been measured. CPU stall/disabled interrupts cannot be
bounded by a cooperative software-only supervisor; retain physical power cut.

Stationary: both valid/fresh finite RPM exactly0, age≤20ms and latest raw deltas0
continuously≥200ms after full estimator warm-up. Typical boot readiness≈300ms.
This is software observation, not mechanical proof. Require operator confirmation,
outputs disabled, fresh authorization and reset/disarmed controllers before any
new direction. A command during RUNNING is rejected and terminates; it never
silently changes direction/target or restarts.

STOP level is independent of authorization/sequence; STOP/DISABLE codes also
terminate. Any termination lowers shared STBY **before** clearing PWM/direction,
disables both PI instances, clears integral/duty and active mask. Counts/estimator
are not reset and measured RPM is not forced to0. `run_reason` retains the first
termination reason; ordinary `reason` may later reflect STOP. Fault bits latch;
there is no fault-clear command. Later valid feedback/ENABLE never restarts a
faulted run. Any future reset/reinitialization is an explicit physical operation
outside this task, with VM removed and diagnostics saved first.

The powered adapter fixes direction while CCRs0/STBY LOW, enables logical driver
once, validates both duties ±200 and allowed direction, suppresses TIM4 update
events with UDIS during the two preload writes, then releases UDIS/issues UG.
Existing HAL enables OC1PE/OC2PE. This avoids latching one new compare before the
other. STBY rises once on first nonzero pair, never re-enabled every PI cycle.
There is no direction reversal, lease extension or PWM frequency change. UG can
rephase the PWM cycle; waveform/transients still require instrumentation.

VM-OFF has a compile-time gate in addition to driver permission: direction outputs
and STBY always LOW, CCR1/CCR2 always0 despite nonzero logical PI duty. The powered
inactive wheel remains uncommanded/CCR0, but shared STBY can be HIGH: **do not call
it independently high impedance**. `stby_commanded`/`driver_enabled` and CCR values
are commanded/register state, not physical feedback. `applied_permille` is signed
normalized CCR-equivalent (`direction×CCR×1.25` when commanded STBY high), not
measured PWM waveform, motor current, terminal voltage or mechanical effort.

## Mailbox and frozen ABI

ABI **0x00070202**; logic profile1/allow_vm0, powered profile2/allow_vm1. Compile
rejects mismatched identities. Little-endian fixed-width integers, IEEE754 float32.
Native PI enum size differs ARM/host; public wire PI uses explicit uint32 enums
and field-by-field marshaling. Initial new-profile build failed these size asserts;
this was corrected in the new bench ABI only. Accepted PI code/compiler enum flags
were not changed. Final19-profile build is clean.

Mailbox20 bytes: offset0 STOP level,4 request,8 duration_ms,12 target_rpm,
16 binding. Request=(monotonic24bit sequence<<8)|code. Codes ENABLE1,STOP2,
DISABLE3,RIGHT_FORWARD10,RIGHT_BACKWARD11,LEFT_FORWARD12,LEFT_BACKWARD13,
BOTH_FORWARD14,BOTH_BACKWARD15. Parameter binding must equal START request;
write parameters/binding before request, single serialized operator. Changed
stale/duplicate sequence rejects/disarms; unchanged request word is not a new
command. No sequence wrap within a session. Acknowledgement is observation, not
proof of motion; inspect state/fault/run identity/parameters and outputs too.

| Snapshot536-byte offset | Content |
|---|---|
|0..124 |32uint32 fields in declaration/decoder order; version0,profile4,allow_vm8,publish_seq12,snapshot_id16,init20,tick24,state28,reason32,faults36,ACK40,last_seq44; duration48,target_mag52,command56,active_mask60; run_seq64,start68,end72,deadline76,lease80,started84,ended88,control_dt92; stationary96,stationary_ms100,trace_gen104,count108,complete112,dropped116,driver120,STBY124 |
|128 /168 |A/B raw40 bytes: raw,delta,signed64 position,samples,tick,gap,valid,error,faults |
|208 /256 |RIGHT/LEFT existing speed48 bytes |
|304 /372 |RIGHT/LEFT explicit wire PI68 bytes |
|440 /448 /456 /464 |Pairs of logical i32 duty /electrical i32 duty /CCR-equivalent float /CCR uint32 |
|472 /488 |PI configuration16 bytes each: kp,ki,float; cap,max_dt,uint32 |
|504 /512 /520 |Pairs target float /last-control sample uint32 /PI failure uint32 |
|528 /532 |Latched run_reason /reserved |

Wire PI68: six floats target,measured,directional error,P,I,unsaturated; two i32
signed duty,permitted direction; nine u32 enabled,target_valid,feedback_usable,
elapsed,integration_blocked,integral_limited,saturation,reason,fault. Backward
error/P/I/unsaturated are direction-constrained core diagnostics, not simply signed
vehicle-frame subtraction. Speed48 ABI remains as documented M7.1B.

`g_m72_status` live multiword fields are **not atomic**. Set a new nonzero snapshot
request ID; firmware publishes a frozen frame with odd/even sequence and DMB.
Helper requires sequence before/frame/after identical, nonzero/even, matching ID,
ABI/profile and selected ELF. Frozen frames remain unchanged until a new ID.
A single aligned32bit read is not a complete snapshot guarantee; no host mutex
can make live target writes atomic. Do not run IDE/debugger/CLI concurrently.

## Recorder and target RAM

Trace header96 +232 records×176 = **40928bytes**, statically allocated. Each record
has32-byte prefix(tick,runseq,generation,state,reason,faults,authorization,control_dt)
and two72-byte wheels(position i64; six floats target,measured,error,P,I,unsaturated;
three signed duties requested/logical/electrical; applied float; compare,feedback
flags,age,sample_count,PI flags,PI reason+fault). Duration,lease/run deadlines,
targets and gains are stored once in header. Formats: header `<18I6f>`, record
`<8I` +2×`<q6f3if6I>`; exact field names in Python decoder/header.

Authorization bits:1 supervisor ARMED/RUNNING,2 logical driver enabled,4 commanded
STBY. Feedback bits:1 raw valid,2 speed valid,4 fresh. PI bits:bit0 enabled,bit1
integration blocked,bit2 integral limited,saturation at bits8+. PI reason low16,
fault high16. Global fault bits Araw1,Braw2,Aspeed4,Bspeed8,Api16,Bpi32,timing64,
driver128,platform256,state512. Reason boot0,armed1,start2,STOP3,deadline4,lease5,
rejected6,fault7. State/reason values are recorded independently.

START and termination explicitly recorded; nominal20ms periodic records plus
≥500ms observation tail. Normal maximum4s trial requires226–227 records including
phase adjustment, leaving spare slots in232; host verifies zero drops. Tail
continues encoder/speed observations, without artificially zeroing RPM/counts.
It does not prove physical standstill after500ms. Hardware fatal handler first
shuts down and publishes, then halts its loop: a fatal-path trace may be incomplete.

Capacity exhaustion does not allocate/wrap/overwrite: count remains232, saturating
dropped increments, safety loop continues. Repeated extra state events can consume
spares; reject dropped traces for quantitative acceptance. Completed trace remains
immutable until next accepted START/init. Firmware blocks rearm during active
tail; **helper downloads/saves the previous completed generation before ENABLE**.
Direct unauthorized debugger writes could bypass host evidence preservation, not
firmware authorization; use helper only. Trace upload checks header/payload/header
identity and even publication; incomplete prefix requires explicit diagnostic flag.

Target linker: RAM128KiB,CCMRAM64KiB unused,FLASH512KiB. Both new images:
`.data`12bytes, actual `.bss`47360bytes, reserved heap512/stack1024;
GNU size bss48896 includes heap/stack. Alignment makes allocated end offset48912,
leaving82160bytes above reserved end in RAM. Target supervisor5296bytes; host5200
because HAL/native layout differs. Trace dominates storage; two published536-byte
frames are separate from context status. Largest new compiler-reported individual
stack frame232bytes(trace_record); no41KiB automatic trace temporary. These are
linker/compiler results, not measured peak stack, RAM corruption proof or WCET.

## Verification and artifacts

30 host suites, normal+sanitizer PASS. PI core20 cases /1,956,944 checks per target
unchanged. New runtime VM0 **21611**, fakeVM1 **17319** checks each in normal and
ASan/UBSan/float-cast-overflow. Helper **16 offline tests PASS**, including real
C-generated wire fixtures, all six commands/both profiles, pre-access gates,
active STOP, identity/ID/torn snapshot rejection, trace transport coherency,
previous-trace preservation, bounds/lease/cleanup, allowed writes and M7 lock.
No synthetic input is physical plant or stability evidence; no plant model added.

| Host integration coverage | Result |
|---|---|
| Boot/stale mailbox, disarmed PI, VM0 gate |PASS |
| Four individual/two dual commands, signs, independent effort, STBY only once |PASS |
| STOP/expiry/fault clears both, left failure prevents any new pair, no recovery |PASS |
|20/25/50ms actual dt,51ms fault,wrap,deadline/STOP while not PI due |PASS |
| Both/inactive raw and speed path failures, age21ms, generation guard |PASS |
| Target/duration/remaining lease/sequence/live-target rejection |PASS |
|4s capacity+500ms tail, events,generation/frozen consistency,overflow/no overwrite |PASS |
| Coasting count/speed preservation, eventual synthetic stationary |PASS |

All29 old suites plus `pi_bench` passed. AP coexist sanitizer initially hit LSan
ptrace restrictions; voice UDP normal hit localhost permission and sanitizer LSan.
The same three targets passed outside sandbox, retaining leak checks. New bench
sanitizers use no heap allocation and disable LSan as existing bench convention;
ASan/UBSan/float conversion checks remain enabled. Final logs retain the initial
sandbox failures and successful retries, not fabricated first-run success.
Offline historical verifiers: M7.1final1474 originals/85snapshots/12accepted trials,
M7.1A862originals/60snapshots, C-A9originals/2frames all PASS; no acquisition.

All **19 STM32 profiles PASS, zero errors/warnings**. All17 old rebuilt loadable
BIN hashes exactly match M7.2A verification. Existing tested calibration VM0/VM1,
speed VM0/VM1 ELF hashes and powered speed BIN remain byte-for-byte unchanged.
Isolated headless builds used STM32CubeIDE2.2.0/GNU14.3.1 and temporary source/
workspace; no old working ELF replaced. Four new ELF/BIN copied only into ignored
new-profile output directories. ELF debug paths make fresh ELF hashes potentially
workspace-dependent; compare loadable BIN for old-profile equivalence.

| Profile | text/data/GNU bss bytes | ELF SHA-256 | BIN SHA-256 |
|---|---|---|---|
|M72_PI_Logic_Bench |13848 / 12 / 48896 |`aedaa60a477ad53b802436915426f31a9916559357a0bb858b3e852e10383df9` |`a47cfe75d0abce5f3741b9b2002606d94779f45757fbd68f4f9e39cb581e2503` |
|M72_PI_Powered_Bench |14080 / 12 / 48896 |`12a1b882f21ec2ad1dcd97ece66fda44ebeadce9382770685685bc2d8c9a6638` |`708045088042119b048e63d4d9a8e565cbc18a883c4ef2d27b2aba44d954834e` |



| Existing profile (all PASS,0 errors/warnings; BIN unchanged) | text /data /GNU bss bytes |
|---|---|
|Debug |67480 / 1048 / 10376 |
|Demo_Comm |29708 / 16 / 9368 |
|M6_Dual_Motor_Encoder_Bench |8340 / 12 / 2336 |
|M6_Dual_Motor_Encoder_Powered_Bench |8340 / 12 / 2336 |
|M6_Encoder_Bench |6720 / 12 / 1928 |
|M6_Motor_Bench |6032 / 12 / 1708 |
|M6_Motor_Encoder_Bench |7492 / 12 / 2048 |
|M6_Motor_Encoder_Powered_Bench |7492 / 12 / 2048 |
|M7_Dual_Wheel_Speed_Powered_Bench |12072 / 12 / 41312 |
|M7_Encoder_Calibration_Bench |8908 / 12 / 2520 |
|M7_Encoder_Calibration_Powered_Bench |8904 / 12 / 2520 |
|M7_Encoder_Speed_Observation_Bench |9848 / 12 / 6856 |
|Profile_O0 |67480 / 1048 / 10376 |
|Profile_Os |35516 / 16 / 10232 |
|Profile_Os_Trace_OFF |38388 / 1048 / 10376 |
|Profile_Os_Trace_ON |41316 / 1048 / 14912 |
|Release |35516 / 16 / 10232 |

Exact new working-ELF symbols (both builds currently happen to share addresses;
**rediscover from the selected ELF after every build**, never reuse old addresses):

| Symbol | Address | Size bytes |
|---|---|---|
|g_m72_input |0x2000a448 |20 |
|g_m72_status |0x2000a230 |536 |
|g_m72_snapshot |0x2000a018 |536 |
|g_m72_snapshot_request |0x2000a010 |4 |
|g_m72_trace |0x20000030 |40928 |

Artifact paths use prefix `firmware/stm32_controller/<profile>/STM32_GPIO_Register_<profile>`
with `.elf`/`.bin`. All SHA-256 values and each old profile size/hash are retained
in the verification JSON. Outputs are ignored build artifacts, not source/evidence
for future hardware tests. Save actual flashed ELF/BIN identities in future trial evidence.

## Remaining review gate

Review runtime/driver adapter, target ABI/memory and runbook before any physical
operation. No PI Hardware PASS, tuned gains, simultaneous prolonged power-path
validation, independent RPM accuracy, physical stationary/STOP latency, watchdog
coverage or human-carrying suitability is established. Source advertised battery
protections and reported fuse/switch/capacitor do not establish dynamic current,
sag,thermal or coordination adequacy. Retain M6.3C deviation/source-protection gate
and all M7.1 excluded/unresolved observations. M7.3/M7.4 and production PI integration
remain unimplemented. Proposed next task: separately approved M7.2C staged hardware
verification beginning VM-OFF, followed by reviewed individual powered trials;
no stage executed or authorized automatically by this document.
