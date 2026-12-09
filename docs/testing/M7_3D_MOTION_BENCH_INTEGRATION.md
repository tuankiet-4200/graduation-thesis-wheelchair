# M7.3D — STM32 motion bench integration

Initial integration:08/12/2026. **CODE/HOST/BUILD VERIFIED; integration review approved.**
Updated09/12/2026:physical geometry configured;subsequent E-A stationary-feedback
hardware verification is preserved;completed powered evidence now awaits M7.3F
checkpoint review (see final overlay).
See [current compact verification](evidence/M7_3D_GEOMETRY_READINESS/verification.json)
and the current overlay at the end. Initial34-suite/21-build results below remain
historical; this focused update does not repeat that complete validation.
Branch `feature/demo-runtime`, HEAD `9294c9953d1175d6d5cd53c6bac09caa99a1455a`.
D implementation itself involved no hardware. The subsequent operator E-A result
is recorded separately;subsequent powered evidence and conditional closure are
now consolidated in the F report linked at the end.

[Machine-readable verification](evidence/M7_3D_MOTION_BENCH/verification.json),
[future hardware runbook](M7_3D_MOTION_HARDWARE_RUNBOOK.md),
[approved design](../design/M7_3_DIFFERENTIAL_DRIVE_ODOMETRY_DESIGN.md).

## Scope and files

New firmware files, all under `firmware/stm32_controller/`:

- `M73MotionBench/Inc/m73_geometry_config.h`: immutable geometry/provenance.
- `M73MotionBench/Inc/motion_bench.h`: versioned mailbox/status/trace ABI and context.
- `M73MotionBench/Src/motion_bench.c`: acquisition, supervisor, PI lifecycle, recorder.
- `M73MotionBench/Src/motion_output.c`: private paired-output adapter.
- `M73MotionBench/Src/motion_main.c`: isolated entry point and timing hooks.

New host/tool files: `tests/motion_bench/{Makefile,test_bench.c,test_helper.py,
check_profile.py,README.md}` and `tools/m73_motion.py`. New evidence includes an
offline verifier, raw logs, test/build reports, ABI/source/artifact manifests and
pre-D copies. Exact file inclusion is in `source_manifest.json` and `manifest.json`.

Modified build files: `.cproject` adds only two configurations cloned from the
accepted PI bench structure, with MotionControl/M73MotionBench sources and no
M7PIBench wrapper. Firmware `.gitignore` adds only their output directories.
Eight existing isolation checkers admit these exact names and retain old checks:
`tests/{m6_motor,encoder_count,encoder_speed,dual_motor_encoder,powered_speed,
pi_speed,pi_bench,motion_controller}/{check_profile.py or check_isolation.py}`;
see source manifest for exact paths. No existing C/H, `.ioc`, old configuration,
HAL timer/GPIO/clock, gains/cap, Grant/Epoch or production source was changed.
PROJECT_STATUS and design append the current result. Accepted A/BC evidence and
all unrelated IDE bytes are preserved; A/BC implementation remains uncommitted.

## Architecture, ownership and scheduling

One main-loop context owns counters, normalized paired feedback, speed estimators,
`motion_t` (including its odometry), two accepted PI instances, output adapter and
trace. There are no dynamic allocations or extra timer interrupts. SysTick remains
1ms; actual SYSCLK/HCLK/APB1/APB2 are HSI16MHz despite the copied unused PLL setup.
TIM4 PSC0/ARR799 gives 16MHz/800=20kHz, duty200/1000 gives CCR160. Pin/timer config
is reused from accepted dual hardware; no CubeMX regeneration.

Service order:

1. Inspect STOP/revoke/deadline and turn off first if restrictive.
2. Validate copied immutable configurations and active request binding.
3. Acquire both hardware counters every10ms using actual elapsed time; latch errors
   for >100ms acquisition gaps, ambiguous deltas, overflow or adapter failure.
4. Normalize A/right once by−1 and B/left by+1; pass into speed estimators with
   sign+1/+1, 100ms window. Every acquisition has a paired generation/timestamp.
5. Feed accepted supervisor/odometry once per new sample; duplicates do not advance
   odometry. Freshness20ms, acquisition/odometry gap100ms, supervisor gap50ms remain.
6. Handle explicit ARM/START. On START generation, reset/enable each PI once.
   PI scheduling is independent of acquisition phase: actual elapsed≥20ms, ≤50ms.
   New feedback generations and accepted valid/fresh results are mandatory.
7. Recheck STOP/revoke, request/binding/duration and actual HAL time after PI work,
   before paired apply. A deadline expiring during computation cannot authorize a
   later write. Remove permit and stop both PIs on any restriction.
8. Copy diagnostics/append due trace and publish an even-sequence status. Observe
   off-state coast/settling without updating PI or restoring output.

Main-loop acquisition and PI times are not interrupt-driven hard deadlines. A long
execution delay is detected and disables output; D does not establish a physical
STOP latency or guaranteed scheduling WCET. Diagnostics are bounded fixed copies;
DWT service and publication maxima permit later target observations. The publish
maximum becomes visible on the next publication.

| Intent | Normalized right/left RPM | Electrical A/B duty sign |
|---|---|---|
| FORWARD | +30/+30 | −/+ |
| BACKWARD | −30/−30 | +/− |
| TURN_LEFT | +30/−30 | −/− |
| TURN_RIGHT | −30/+30 | +/+ |

Signed normalized absolute positions and deltas are tested together. No second
normalization is applied in the speed estimator. Hardware adapter maps A once at
the electrical boundary. It reuses unchanged dual init/disable, mirrors accepted
paired CCR preload/UDIS/UG, and limits each compare≤160. Output removal commands
shared STBY LOW first, clears both CCRs and stops both PI controllers. Logic mode
can exercise logical enable/PI while physical STBY stays LOW and CCR1/2 stay0.
Commanded GPIO/register state is not measured physical feedback.

## Geometry, authorization and turns

`m73_geometry_config.h` supplies geometry at build time. ELF contains the64-byte
constant `g_m73_geometry`; helper compares it to running snapshot geometry before
writes. No runtime geometry/gain commands exist. kind0=missing,1=synthetic,
2=operator-confirmed physical. measured_mask bits0..4 mean track/right diameter/
left diameter/right CPR/left CPR. Flags record operator provenance, not an
independent calibration measurement. revision must be nonzero.

Logic default: track0.172m, kind1, confirmed0, mask0, revision1. This is a
**SYNTHETIC fixture**. Powered default after09/12/2026: track0.120m, kind2,
confirmed1, mask1, revision2, based on operator physical measurement. Geometry is
valid but boot/reset and ARM without START keep outputs disabled. Missing-track0
rejection is retained as an explicit host fixture, not the current deployed default.
Both profiles use nominal Dr/Dl0.043m and CPR1400; neither is newly calibrated.
Even forward/backward powered commands require valid confirmed physical geometry.
The operator-reported track is not a loaded effective-track calibration; measurement
uncertainty was not supplied. Provenance and future commands are in the runbook.

ARM requires healthy stationary fresh feedback, disabled state, geometry gate,
monotonic sequence and no unacknowledged completed trace. Lease is fixed5000ms;
no refresh/implicit rearm. START validates a stable request binding, duration1..4000ms
and `duration+1000 <= remaining_lease`. Duplicate/stale/unknown commands cannot
start or silently renew motion. Faulted state has no helper reset/re-reference API;
future operator reset with VM OFF is a separate physical operation.

For nominal30RPM, `v=min(Dr,Dl)*pi*0.5`, ideal90-degree pivot time
`t_ideal=pi*track/(4*v)`. Require duration≥ceil(1000*t_ideal+500ms).
The500ms reserve is provisional software policy, not measured startup performance.
Synthetic fixture gives2500ms minimum; physical0.120m gives1896ms. If geometry/time does not fit4s run
and5s lease/settling limits, reject; do not tune gains or extend limits automatically.

Accepted core records turn-start reference, unwrapped relative heading, crossing,
per-wheel requested-direction travel, final heading and overshoot. Positive heading
means left. Crossing removes both permits first. At least50% of ideal per-wheel
`pi*track/4` travel is required from each wheel; one moving wheel cannot falsely
complete a pivot. No automatic reverse correction. Settling is fresh zero raw deltas
and zero RPM for200ms, bounded1000ms. Record crossing, coast and terminal result;
outputs-off alone is not completion. Explicit STOP, revoke, timeout, pivot-incomplete,
settle-timeout and fault remain distinct core reasons. Bounded straight motion that
reaches its deadline terminates TIMEOUT/FAULT by accepted policy; use active STOP
for an intentionally successful early stop. No new startup/no-motion monitor is claimed.

## ABI and evidence lifecycle

Little-endian fixed-width ABI version `0x00070301`; C compile-time size/offset
assertions and Python decode tests use C-produced fixtures. Right/A precedes left/B.
Full per-field offsets, structs and symbols are in `abi.json` in the evidence archive.

| Structure | Bytes / layout |
|---|---|
| Mailbox |24: six uint32 stop/request/duration_ms/binding/revoke/trace_ack |
| Geometry |64: four doubles, eight uint32 |
| Wheel |72: raw/normalized int64, four float, two int32, six uint32, double travel |
| Record |272:18 uint32, seven double, two wheel records at128/200 |
| Frozen/live status |464:32 uint32, geometry@128, record@192 |
| Trace |81808:32 uint32, geometry@128, four float gains@192, records@208 |

`publish_seq` is@12 in status/trace; snapshot cookie `snapshot_id`@16 in status.
Mailbox boot values are `(1,0,3000,0,0,0)`. request=`sequence<<8 | code`,
monotonic sequence1..0xffffff; codes ARM1,STOP2,REVOKE3,FWD10,BACK11,LEFT12,RIGHT13.
START requires binding=request, set after duration and before the request write.
Separate STOP/revoke words are priority paths independent of normal sequences.

Frozen status publishes only when a new nonzero request cookie is seen. Reader
checks even unchanged sequence before/after and matching cookie. Live status alone
is not atomic; volatile does not make int64/double or a whole structure atomic.
Trace retrieval checks unchanged header/even sequence, identity and exact count.
Compact export is208+count*272 bytes. At20ms recording plus state/reason transitions,
300 slots cover4s run+1s settling+500ms post-terminal tail with room for transitions.
Worst-envelope synthetic tests cover this; overflow is explicit dropped+fault+off,
never silently wrapped. Completed trace cannot be reused until explicit ACK.
Helper stores original bytes+JSON with exclusive-create/fsync, retrieves the previous
trace before ACK/new ARM and refuses incomplete/dropped evidence. ACK updates status,
not the old trace. Recorder mutability while active is not coherent hardware evidence.

Status includes geometry, authorization/deadlines, request/run/sample generations,
raw/normalized counts, speed validity/freshness, targets/P/I/duty/electrical/CCR,
driver/STBY commanded state, center distance/heading, contributions, crossing/final/
overshoot, reasons/faults, gaps/cycles and trace drop/completion. `motor.enabled` and
STBY/CCR fields describe commands/registers, not motor current/physical isolation.

## Helper and verification commands

Offline commands executed during D (no ST-LINK access):

```sh
python3 tools/m73_motion.py --help
python3 tools/m73_motion.py inspect --profile logic --elf /path/to/actual/STM32_GPIO_Register_M73_Motion_Logic_Bench.elf
python3 tools/m73_motion.py inspect --profile powered --elf /path/to/actual/STM32_GPIO_Register_M73_Motion_Powered_Bench.elf
python3 tools/m73_motion.py decode --binary tests/motion_bench/build/logic_status.bin
python3 tools/m73_motion.py decode-trace --binary tests/motion_bench/build/logic_trace.bin
make -B -C tests/motion_bench test
make -B -C tests/motion_bench sanitize
python3 docs/testing/evidence/M7_3D_MOTION_BENCH/verify.py
```

Actual ELF paths/commands/hashes are archived. `inspect` reads symbols and file-backed
geometry from the actual ARM ELF32; no hardcoded deployed addresses. New2 default
ELFs have identical SRAM symbol addresses but distinct flash geometry addresses;
these addresses apply only to those exact hashed ELFs. A rebuild requires rediscovery.
Hardware-capable boot/capture/arm/start/four intents/stop/revoke/trace/ack-trace
commands require explicit ST-LINK serial and one shared serial lock. Movement needs
stationary and, for powered, source/dual-source confirmations plus valid ELF geometry.
Underlying CLI calls retain3s timeouts; no movement retry, reset/halt/flash, unrestricted
RAM write, geometry/gain change or auto fault clear. A motion action performs one
explicit ARM+START workflow. Observations can miss short-lived active states; failed
observation is not PASS. See runbook for the later authorization boundary.

## Actual host and build results

34 suites,68 latest target results PASS. All33 existing suites pass both test and
sanitize targets. New motion_bench: six C variants,51349 checks per configuration:
logic26786, powered fake physical fixture22535, missing/synthetic/unconfirmed/invalid
powered gates507 each;12 Python offline tests per target. C sanitizer flags include
ASan, UBSan and float-cast-overflow; no sanitizer diagnostics in final passing runs.
Python itself is not instrumented by those C sanitizers. Other suites use their
existing applicable sanitizer flags, preserved exactly.

Initial AP sanitizer failed because LeakSanitizer cannot operate in the restricted
sandbox; initial voice test failed because loopback socket creation was denied.
Exact targets passed outside sandbox with original flags. Initial new test fixture
failure was corrected by resetting fake HAL call counters before failure injection;
no accepted firmware/core fix was required. Raw failed/intermediate attempts are
preserved, distinguished from final runs. A final motion suite rerun and new2 rebuild
cover the late HAL-time permission recheck. No accepted core defect was found.

All21 profiles build0 errors/0 warnings with CubeIDE2.2.0, ARM GNU14.3.1, isolated
project/workspace, accepted flags. First build covers21; final rebuild coversnew2
only after integration edits. Report verifies their combined final outputs.
All19 old BIN SHA-256 match accepted M7.2B baselines and contain no new M73/core
activation symbols. Old19 canonical config blocks, old C/H, `.ioc` and accepted
8 MotionControl files are unchanged.72 original ELF/BIN files were copied and
hash-verified before builds;173 working ELF/BIN/MAP/LIST remain unchanged. Debug
paths in rebuilt ELFs can differ: loadable BIN identity is compared separately.
No rebuilt ELF was substituted for a historically hardware-tested original.
The isolated Eclipse background language-settings scanner also logged `Unhandled
option` exceptions for inherited cloned MCU option IDs, including M72/M73 IDs.
This matches the tooling issue documented at M7.2D: launcher exit0 and compiler/
linker/build summaries0/0 remain distinct from scanner errors. Raw workspace logs
are preserved; IDE configuration was not silently repaired. A final whitespace-only
blank line removal in `.cproject` leaves all21 canonical configurations identical
to the built copy; no rebuild is needed for that non-semantic change.

| New profile | GNU text | data | GNU bss (includes reserved heap/stack) |
|---|---:|---:|---:|
| M73_Motion_Logic_Bench |25848|12|90360|
| M73_Motion_Powered_Bench |26000|12|90360|

Linker budget: FLASH524288B, SRAM131072B, CCM65536B (unused). Actual `.bss`88824B,
`.data`12B with4B alignment gap; static end0x20015b08 =88840B from SRAM origin.
Reserved heap512B+minimum stack1024B=1536B, end0x20016108; remaining space calculation:
131072−90376=40696B beyond static data+linker reservation. From static end to initial
MSP0x20020000 is42232B total gap including reservations. No dynamic allocation added.
Compiler `.su` maximum individual frame232B (bench_init), record_status192B; these
are not whole call-chain/interrupt/soft-double peak stack. Default minimum stack
reservation1024B is not proof of adequacy. No target stack watermark was measured.
Software-double helpers include dadd/dsub/dmul/ddiv/comparisons/d2f/l2d. Keep approved
precision; measure DWT service/publication plus interrupts and peak stack before E
acceptance. Host synthetic cycle values are not Cortex-M4 WCET measurements.

## Limitations and stop gate

Gen9 intermittent startup failure, A/B timing mismatch and unresolved cause;
Gen12 late count discrepancy; missing complete bounded startup/no-motion/persistent
mismatch detection; unverified source dynamics, loaded tracking, physical calibration,
ground travel and trajectory accuracy; pending production integration.50% endpoint
contribution does not prove symmetric rotation; equal target RPM does not prove
equal physical travel. Battery supplier advertises overcharge/overdischarge/short
protection; discharge-overcurrent threshold/continuous current and full-path
adequacy remain unverified, no external fuse installed. Preserve the prior procedural
deviation/source-protection gate. No powered ground motion is authorized.

Before E review the reported120mm track/contact assumptions, retain diameter/CPR provenance,
revalidate encoder signs, source voltage/current/sag/thermal and protection adequacy;
review feasibility at30RPM without tuning. Inspect boot/registers/STOP/freshness,
DWT and stack, settle/final stationary evidence under separately approved unloaded
hardware tests. No present build/test establishes those observations.

Index stays empty; branch/HEAD unchanged. Unrelated language.settings.xml remains
unchanged/unstaged. No destructive cleanup, staging, commit, push, flash, hardware
interaction or M7.3E/M7.4 work. Stop at **M7.3D hardware-readiness review**.

## Geometry-configured readiness verification, 09/12/2026

Current artifact identities/symbols and commands:
[compact summary](evidence/M7_3D_GEOMETRY_READINESS/verification.json).
Detailed logs, exact binaries, approved pre-change sources and72 historical ELF/BIN
backups are stored under ignored durable local directory:
`firmware/stm32_controller/M73_Motion_Powered_Bench/readiness_20261209_v1/`.
They are not ordinary source files to stage. `local_manifest.json` hashes the archive;
`SHA256SUMS` verifies the four final ELF/BIN files. No new repetitive logs/BINs are
added to the Git evidence summary. Existing A/BC/D and M7.2 archives are not rewritten.

Independent physical-geometry calculation (nominal43mm/1400CPR):

| Quantity | Calculated value |
|---|---:|
| Track |0.120m operator measurement2026-12-09|
| Target relative heading |π/2=1.570796326795rad|
| Wheel travel magnitude |0.094247779608m|
| Wheel revolution magnitude |0.697674418605|
| Encoder displacement magnitude |976.744186047counts|
| Ideal duration at constant30RPM |1.395348837209s|
| 50% contribution |488.372093023counts-equivalent,0.047123889804m|
| Minimum requested turn with500ms reserve |1896ms|

These calculated values are not observed motion. Ideal time excludes acceleration,
startup delay,coast and load. No physical angle/ground calibration is claimed.

Focused normal+sanitizer suites: differential_drive30107, wheel_odometry200182,
motion_controller1100, motion_bench73859 checks (7 C variants), plus13 offline Python
helper cases per target;total305248 C checks per target. The motion variants retain
logic26906, legacy fake physical fixture22644, actual120mm default22281,
missing/synthetic/unconfirmed/invalid507 each. Tests cover geometry provenance,
minimum1896ms/reject1895ms, boot/ARM without START off, normalization/signs, STOP,
settling/immutability and all existing safety scenarios. Host-HAL data is synthetic,
even when using the actual configured dimensions. No hardware PASS follows.

Only the two motion profiles were rebuilt:0 compiler/linker errors/warnings.
Background Eclipse scanner `Unhandled option` exceptions also occur in this fresh
workspace;raw logs are retained separately from compiler/linker0/0. No IDE fix made.
19 profiles were not rebuilt: `.cproject`, old sources/drivers/core/PI and their
source activation are unchanged; prior D19-BIN identity remains applicable. All173
working artifacts still hash-match, as do historical A/BC/D archive bytes.
The prior temporary M73 ELF files are no longer available; their recorded hashes
remain. Rebuilt Logic BIN matches the approved hash exactly; Logic ELF differs
with new workspace/header debug identity, and non-loadable sections cannot be
compared directly without the old ELF. No historical hardware-tested artifact
was deleted/replaced, and no new ELF is labelled hardware-tested.

Final Logic text25848/data12/GNU bss90360;Powered text26032/data12/GNU bss90360.
Actual bss88824,static SRAM endpoint88840B,heap512+stack1024 reserved,40696B remaining
after reservations in128KiB SRAM;CCM64KiB unused,FLASH512KiB. Maximum individual
compiler frame232B;not call-chain/interrupt peak. DWT timing scopes and software
double precision unchanged. Actual timing,WCET,peak stack remain unmeasured.

The current header is the only firmware source/config change in this focused
step. `.cproject`, `.ioc`, production,PI algorithms/gains/cap and helper are unchanged.
Runbook gives future E-A and E-B commands, source review, emergency-cut workflow,
trace retrieval/ACK and nonintrusive timing observations. No current hardware
operations, staging, commit, push or M7.3E/M7.4 activity. Source-protection gate,
Gen9/Gen12/startup/mismatch/loaded/ground/trajectory/production limitations remain.

## Subsequent M7.3E-A hardware evidence closure, 09/12/2026

[VM-OFF hardware report](M7_3E_A_VM_OFF_HARDWARE_VERIFICATION.md):four stationary-feedback
logical trials,333 unique records,all STOPPED3,correct signs/PI lifecycle,CCR0/STBY
command0,zero feedback/odometry,no false turn completion. Classification is VM-OFF
Hardware PASS (Stationary Feedback,Logical Motion Verification),not powered movement
or physical electrical-output acceptance. Raw acquisitions are operator-generated;
this closure only decoded/verified bytes and created a lean thesis CSV/candidate.
D firmware/gains/geometry unchanged. Cumulative target timing now observed,while
WCET/peak stack remain unmeasured. See E-A report for source-scope definitions and
−pi/2 interrupted-turn shortfall interpretation. E-B/M7.4 not started;source and
startup/no-motion/loaded/ground/trajectory/production limitations remain.

## M7.3F final hardware consolidation

[Final report](M7_3F_FINAL_VERIFICATION.md):11 unique traces/1053 records,including
4 E-A and7 unloaded powered trials. Deadline fault/reset recovery,active STOP,
automatic encoder90° crossings,each-wheel contribution and final ACK/stationary
checks pass within conditional scope. Physical orientation/automatic-stop operator
confirmation,ground accuracy,loaded/source/startup reliability remain unverified.
No F firmware/configuration/gain/artifact changes. Two isolation checker old-profile
comparisons now pin the accepted M7.2 commit so a future21-profile HEAD is not mistaken
for the19-profile baseline. No full regression/build repetition;targeted checks and
offline evidence verifier pass. Historical build/evidence checksums are preserved.
Current stop gate is M7.3 checkpoint review,not permission for staging or ground work.
