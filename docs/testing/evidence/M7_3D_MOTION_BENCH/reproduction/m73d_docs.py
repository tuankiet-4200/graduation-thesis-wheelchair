from pathlib import Path
R=Path.cwd();W=Path(Path('/tmp/m73d_work_path').read_text())
p=R/'PROJECT_STATUS.md';s=p.read_text();a=s.index('**Current focus:**');z=s.index('**Last closed checkpoint:**');s=s[:a]+'''**Current focus:** **M7.3D — CODE/HOST/BUILD VERIFIED**, pending integration review.
[Integration/results](docs/testing/M7_3D_MOTION_BENCH_INTEGRATION.md),
[future operator runbook](docs/testing/M7_3D_MOTION_HARDWARE_RUNBOOK.md),
[approved design and actual API decisions](docs/design/M7_3_DIFFERENTIAL_DRIVE_ODOMETRY_DESIGN.md).
Two isolated STM32 profiles integrate accepted normalization/odometry/motion cores,
existing speed estimators and PI controllers, with frozen diagnostics and bounded
trace capture. All 34 host suites pass normal/sanitizer targets; the new six-variant
fake-HAL suite passes 51349 checks per target, plus 12 offline helper tests.
All 21 STM32 profiles build with zero errors/warnings; all 19 existing loadable
BINs match M7.2 baselines. The 173 working artifacts and 72 protected ELF/BINs
remain byte-identical. Accepted MotionControl/PI/production sources are unchanged.
Powered default has no configured track and rejects ARM; the logic-only 0.172 m
track is explicitly SYNTHETIC. 1400 CPR/43 mm remain nominal. No hardware timing,
physical geometry, flash or motion verification was performed. **M7.3E NOT STARTED**;
M7.4/Gen9/Gen12/source/loaded/trajectory/production limitations remain open.
No powered ground motion authorized. M7.3A/B+C/D remain uncommitted.

'''+s[z:];s=s.replace('M7.3B+C is host-only; no STM32 motion profile/M7.4 integration\nor ground-motion authorization.','M7.3B+C remains the accepted portable core; M7.3D adds isolated motion profiles\nwithout M7.4/production integration or ground-motion authorization.');p.write_text(s)
p=R/'docs/design/M7_3_DIFFERENTIAL_DRIVE_ODOMETRY_DESIGN.md';p.write_text(p.read_text()+'''
## 14. M7.3D actual isolated STM32 integration, 08/12/2026

[Integration report](../testing/M7_3D_MOTION_BENCH_INTEGRATION.md),
[future runbook](../testing/M7_3D_MOTION_HARDWARE_RUNBOOK.md),
[verification archive](../testing/evidence/M7_3D_MOTION_BENCH/verification.json).
Sections 1–13 retain their historical review status. The accepted A/BC originals
and old isolation checker bytes are preserved in the D archive; historical evidence
is not rewritten to pretend the new 21-profile layout existed at BC time.

- Add `M73MotionBench` and two profiles: `M73_Motion_Logic_Bench` (VM0),
  `M73_Motion_Powered_Bench` (VM1 compiled permission, not hardware authorization).
  Choose an M73-specific paired PWM adapter, reusing unchanged dual HAL init/off.
  Do not extract shared files or change any accepted core/old profile image.
- Build-time immutable geometry with provenance; logic has a labelled synthetic
  0.172 m fixture. Powered has zero/missing track, no fallback and rejects ARM.
  Actual track, electrical/power checks and a separately approved E task are required.
  Nominal diameters/CPR are not promoted to calibrated values by confirmation flags.
- Single main-loop owner; normalized acquisition10ms, speed window100ms,
  PI20ms with actual elapsed time/max50ms, accepted supervisor/odometry own state.
  Late STOP/revoke/mailbox/time checks precede paired register writes.
  Run generation enables each PI once. Output removal is STBY first, CCR0 and
  both PI stopped; no automatic reverse/rearm/fault clear.
- Crossing/50% per-wheel criterion/observation-only settling retain accepted BC
  policy. Run≤4000ms, authorization≤5000ms, settle≤1000ms/dwell200ms unchanged.
  Ideal turn time plus provisional500ms reserve must fit the requested duration;
  run plus settling must fit remaining lease. Reject rather than extend limits.
- Status464B, record272B, trace208B+300 records=81808B. Completed traces require
  explicit retrieval/ACK before reuse. Frozen status uses cookie/even sequence;
  live SWD reads are not atomic. No live gain/geometry RAM writes are exposed.
- All34 host suites pass both targets, new suite51349 checks+12 helper tests per
  target,21 profiles build0 errors/warnings,19 accepted BIN images unchanged.
  DWT counters instrument separate control/publication scopes; no measured WCET
  or peak stack. Software double helpers and roughly89KB static data require
  later target timing/stack observations, not an algorithm precision rewrite.

**M7.3D CODE/HOST/BUILD VERIFIED**, stop at integration review. No hardware access,
flash, motor command, staging, commit, push, M7.3E or M7.4 work. All earlier physical
startup/source/loaded/ground/trajectory/production limitations remain open.
''')
report='''# M7.3D — STM32 motion bench integration

Date: 08/12/2026. **CODE/HOST/BUILD VERIFIED; integration review pending.**
Branch `feature/demo-runtime`, HEAD `9294c9953d1175d6d5cd53c6bac09caa99a1455a`.
No hardware interaction or hardware PASS. M7.3E has not started.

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
**SYNTHETIC fixture**. Powered default: track0, kind0, confirmed0, mask0; initialization
of counters/driver/speed succeeds disabled, geometry_valid0 and ARM rejected.
Both profiles use nominal Dr/Dl0.043m and CPR1400; neither is newly calibrated.
Even forward/backward powered commands require valid confirmed physical geometry.
Future physical configuration procedure and measurement record are in the runbook.

ARM requires healthy stationary fresh feedback, disabled state, geometry gate,
monotonic sequence and no unacknowledged completed trace. Lease is fixed5000ms;
no refresh/implicit rearm. START validates a stable request binding, duration1..4000ms
and `duration+1000 <= remaining_lease`. Duplicate/stale/unknown commands cannot
start or silently renew motion. Faulted state has no helper reset/re-reference API;
future operator reset with VM OFF is a separate physical operation.

For nominal30RPM, `v=min(Dr,Dl)*pi*0.5`, ideal90-degree pivot time
`t_ideal=pi*track/(4*v)`. Require duration≥ceil(1000*t_ideal+500ms).
The500ms reserve is provisional software policy, not measured startup performance.
Synthetic fixture gives2500ms minimum. If actual geometry/time does not fit4s run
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

| New profile | GNU text | data | GNU bss (includes reserved heap/stack) |
|---|---:|---:|---:|
| M73_Motion_Logic_Bench |25848|12|90360|
| M73_Motion_Powered_Bench |26000|12|90360|

Linker budget: FLASH524288B, SRAM131072B, CCM65536B (unused). Actual `.bss`88824B,
`.data`12B with4B alignment gap; static end0x20015b08 =88840B from SRAM origin.
Reserved heap512B+minimum stack1024B=1536B, end0x20016108; remaining407? See below:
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

Before E measure actual track/contact geometry, retain diameter/CPR provenance,
revalidate encoder signs, source voltage/current/sag/thermal and protection adequacy;
review feasibility at30RPM without tuning. Inspect boot/registers/STOP/freshness,
DWT and stack, settle/final stationary evidence under separately approved unloaded
hardware tests. No present build/test establishes those observations.

Index stays empty; branch/HEAD unchanged. Unrelated language.settings.xml remains
unchanged/unstaged. No destructive cleanup, staging, commit, push, flash, hardware
interaction or M7.3E/M7.4 work. Stop at **M7.3D integration review**.
'''
report=report.replace('remaining407? See below:\n','remaining space calculation:\n')
(R/'docs/testing/M7_3D_MOTION_BENCH_INTEGRATION.md').write_text(report)
(R/'tests/motion_bench/README.md').write_text('''# M7.3D integration host tests

Run from repository root:

```sh
make -B -C tests/motion_bench test
make -B -C tests/motion_bench sanitize
```

Six fake-HAL builds exercise the actual new scheduler/output adapter plus unchanged
MotionControl, speed and PI cores. The powered physical geometry is a **host fixture**,
not deployed measurement. Actual powered defaults have missing track and reject ARM.
ASan/UBSan/float-cast-overflow apply to C; Python helper tests are offline mocks.
C-produced status/trace fixtures under ignored `build/` validate the cross-language ABI.
See [integration report](../../docs/testing/M7_3D_MOTION_BENCH_INTEGRATION.md) for exact
counts, source isolation, archived raw attempts and the hardware review gate.
No hardware operations occur in these targets.
''')
