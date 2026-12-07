# M7.1C-B — Powered Dual Wheel Speed Verification Bench

**Subsequent checkpoint08/12/2026:** [M7.1 final audit](M7_1_FINAL_AUDIT.md)
classifies M7.1 Conditional Hardware PASS in individual unloaded bench scope;
12 accepted powered trials, active STOP/coasting and final stationary audited.
Independent quantitative RPM accuracy remains unestablished. M7.2 is planned only.
The implementation-phase record below retains its original dated verification scope.

07/12/2026 · **CODE / HOST / BUILD VERIFIED; powered speed hardware NOT RUN.**
Branch `feature/demo-runtime`, HEAD `08074c24169aeff5c94ed966697debe69db75fd9`.
M7.1B remains uncommitted; no commit/push, hardware access, flash/reset/halt or
motor command was performed by this task. The powered firmware is prepared for
later user-operated verification; its existence does not authorize physical operation.

## M7.1C-A stationary evidence audit

User-operated VM-OFF stationary observation: **PASS, stationary scope only**.
Real encoders remained connected per user; no direct physical GPIO measurements
were supplied. Manual simulated quadrature speed testing: **NOT PERFORMED**,
proposed skip under demo-first; never classified PASS. This does not add a new
moving-speed, independent RPM or power-path acceptance result.

[Archive/audit](evidence/M7_1C_A_STATIONARY/audit.json) preserves byte-for-byte nine
originals: two240-byte snapshots, their decoded JSON, four request/read logs and
`/tmp/m71c-vmoff-flash.gKDD0h.log`. Snapshot originals came from
`/tmp/m71c_stationary_XkxSnR`. Sizes/SHA-256 and original paths are in the manifest. A local `.gitignore` exception permits only
the two exact snapshot binaries as evidence; firmware/build binaries stay ignored.

| Evidence | Snapshot1 | Snapshot2 |
|---|---|---|
| ID / publication sequence | 1 /2 | 2 /4 |
| Version/profile/allow_vm/init | 0x00070102 /1 /0 /1 | same |
| Motor disabled /CCR1 /CCR2 /faults | 1 /0 /0 /0 | same |
| A and B raw position/delta/error/faults | all0, valid1 | same |
| A and B sample counter | 13350 | 13597 |
| A and B sample timestamp, ms | 133500 | 135970 |
| Speed valid/fresh, RPM/mps | 1/1,0/0 | same |
| Estimation interval /estimate age, ms | 100 /2 | 100 /2 |
| Capture tick, ms | 133502 | 135972 |

Δtimestamp2470ms /Δsamples247 =10ms average **by firmware timestamps**.
Binary decoding matches each supplied JSON exactly; ABI, IDs and even sequences
match. Flash log reports CubeProgrammer2.23.0, download verification and a
user-operated software reset. It names the old VM-OFF ELF but does not embed a
SHA-256: identity attribution uses the user's report and preserved working ELF,
not a fabricated cryptographic readback of MCU flash. Tested VM-OFF ELF remains
`23a8e466b449cc1e0f083b5aa0740263300e200d6761a34f59f3e9ccee23c1f3`.

Offline re-audit:

```sh
cd ~/Projects/graduation-thesis-wheelchair
python3 docs/testing/evidence/M7_1C_A_STATIONARY/verify.py
```

## Integration and files

The new profile is **M7_Dual_Wheel_Speed_Powered_Bench**. It compiles the original
`M7CalibrationBench/Src/calibration_bench.c` unchanged and adds a small wrapper:
`M7PoweredSpeedBench/Inc/powered_speed_bench.h`,
`Src/powered_speed_bench.c`, `Src/powered_speed_main.c`.

The wrapper calls the tested calibration engine first on every iteration, then
maps its validated raw A/B status into the unchanged M7.1B estimator. It never
issues enable/run requests or introduces another motor state machine. It does
not reset position or speed on STOP, deadline, disarm or direction change.
It observes stationary, armed, running, disabled/coasting and fault states;
the inactive wheel remains independently observable. Encoder faults retain the
original latches; gap>100ms invalidates acquisition and disables both motors.

A separate profile preserves all16 old profiles and hardware-tested artifacts.
Only in the new profile, four compile-time bindings rename the old engine's globals:
`g_m71_input → g_m71c_input`, `g_m71_status → g_m71c_execution_status`,
`g_m71_snapshot → g_m71c_execution_snapshot`,
`g_m71_snapshot_request → g_m71c_execution_snapshot_request`.
Old helper symbol discovery therefore cannot mistake this image for M7.1A.
Execution diagnostics are internal; public observations use the new combined ABI.
No old C/H, clock, pin, `.ioc`, Grant/Epoch, production runtime or VM-OFF speed
implementation is edited. The entry uses the existing16MHz HSI/SysTick pattern.

Other changes:

- `.cproject` adds the isolated profile; STM32 `.gitignore` ignores its outputs.
- `tools/m71c_powered_speed.py` provides offline inspect/decode and user-operated
  serialized HOTPLUG commands/captures/trace download. Existing helpers are unchanged.
- `tests/powered_speed/{Makefile,README.md,baseline.json,check_profile.py,test_powered_speed.c,test_helper.py}`.
- Four existing isolation checker allowlists: calibration_bench, encoder_count,
  dual_motor_encoder, encoder_speed. Old expectations remain checked.
- This report; stationary originals/audit/verifier;
  `evidence/M7_1C_B_SPEED/verification.json`; M7.1B report; PROJECT_STATUS; README; roadmap.

## Motor and estimator contracts

Boot/reset defaults: STOP held, outputs disabled, no autonomous movement or
restart. Only individual A_FORWARD/A_REVERSE/B_FORWARD/B_REVERSE are accepted;
BOTH commands remain rejected by the original calibration engine. Electrical
commands retain their existing meaning; they are not chassis commands.

Explicit fresh enable plus metadata-bound run; duration1..4000ms, default100ms,
duty2..200permille, default200. The unchanged5000ms enable lease includes the
run and is never refreshed. Too little remaining lease rejects the run.
STOP is independent of run metadata/encoder health and processed before sampling
and estimator/recorder work. Deadline/fault disables both outputs STBY-first,
then zero PWM/directions. No blocking movement sequence or automatic re-arm.
The new helper requires source-protection and physical-stationary confirmations
before any movement access; firmware cannot verify the physical source gate.

Hardware remains TIM4 PWM20kHz, PSC0/ARR799 at16MHz; CCR160 at20%.
A direction PD0/PD1, B PD3/PD4, shared STBY PD2 with external10k pull-down;
PWMA PD12/TIM4_CH1, PWMB PD13/TIM4_CH2. A TIM2 PA0/PA1 AF1,32bit;
B TIM3 PA6/PA7 AF2,16bit; x4, PULLUP/filter0. No pin reassignment.

Estimator: nominal CPR1400 and43mm each; RIGHT/A sign−1, LEFT/B+1 applied once.
10ms acquisition, configurable100ms window, actual endpoint intervals, signed
float RPM/mps, exact int64 window displacement and explicit validity/freshness.
All [M7.1B lifecycle/numeric rules](M7_1B_DUAL_WHEEL_SPEED_ESTIMATION.md) remain.
Invalid/stale values are NaN in target RAM and null in JSON, not valid zero.
A command STOP never substitutes for physical count input or forces zero speed.
Zero counts alone prove neither stall nor mechanical stop. No PI/odometry/monitor.

## Snapshot and bounded recording ABI

Public version **0x00070103**, profile3, allow_vm1. The underlying execution
module's old profile2 is not the public image identity. Combined frame336 bytes,
little endian:

| Offset | Layout |
|---|---|
| 0..207 | M7.1A calibration layout, public version/profile overridden; all motor state, electrical requests, raw A/B, faults, start/end/deadline and termination fields retained |
| 144 /148 | snapshot_id /publish_seq (within the motor prefix) |
| 208 /256 | RIGHT/A /LEFT/B estimator results,48 bytes each, unchanged M7.1B result layout |
| 304 /308 /312 /316 | init_state,trace_generation,trace_count,trace_complete |
| 320 /324 /328 /332 | trace_capacity,trace_period_ms,trace_dropped,reserved0 |

The helper decodes the existing calibration prefix, so requested motor/direction,
run sequence/start/end/deadline, compares and encoder/motor faults are visible.
`g_m71c_status` is live/non-atomic. Changed nonzero request IDs publish one frozen
`g_m71c_snapshot`; only a subsequent different ID can change it. Publication uses
odd sequence, DMB, payload, DMB, even sequence. Helper verifies equal nonzero even
sequence **before, inside and after** the entire upload plus matching ID. Volatile
alone does not make int64/float/multiword snapshots atomic.

### Why a recorder

Archived M7.1A transaction logs contain412 CLI calls: wall-clock min31.8ms,
median65.3ms, max68.4ms. These are historical CLI durations, not current bench
performance, target CPU stall duration or STOP latency. A coherent capture needs
at least6 serialized CLI transactions (identity, request ID, request write,
sequence-before, frame, sequence-after; plus retries if publication changed).
Typical overhead is hundreds of milliseconds; a100ms run can finish before the
first uploaded snapshot. Multiple CLI snapshots do not by themselves resolve
a100ms estimator response. Future runs log each transaction's actual wall time.

The minimal recorder stores232 fixed144-byte records =33408 bytes, plus64-byte
header: **33472 bytes**. It is observation-only, single-main-owner, no allocation,
IRQ, scheduling task or telemetry streaming. It records once at accepted run
start, at actual intervals≥20ms, immediately at termination/state changes, and
for500ms after termination. A normal4000ms run plus500ms tail uses about226–227
records. It never invents catch-up samples; actual record and encoder timestamps
remain available. Full capacity drops later observations and increments dropped,
never overwrites older records or changes motor control.

Header16u32 at offsets0..60:
version,profile_id,allow_vm,publish_seq,generation,run_sequence,count,complete,
capacity,period_ms,start_ms,end_ms,termination_ms,termination_reason,dropped,reserved.
Record144 bytes: eightu32 at0..31 (tick_ms,state,active_motor,run_sequence,
termination_reason,faults,compare_a,compare_b), raw electrical int64 positionA@32,
positionB@40, RIGHT/A result@48, LEFT/B@96. Full snapshots additionally contain
raw per-sample deltas and separate motor/encoder fault details.

Complete trace stays immutable until the next explicitly accepted run; download
it **before another run**. Each append/header change is sequence-guarded. Helper
reads header, used prefix, header again and requires exact equality/even sequence,
matching count/generation/identity. No concurrent requests/writers are permitted.
For a fatal handler that stops the main loop, the tail may be incomplete;
`trace --allow-incomplete` permits a coherent prefix, explicitly labeled incomplete.
Normal trace download requires complete1. Completion means500ms after termination,
not proof of mechanical rest: coast may last longer. Capture final stationary
snapshots separately. A later reset loses RAM evidence; do not reset to hide faults.

## Host/build verification

| Verification | Actual result |
|---|---|
| New powered-speed fake-HAL integration | 5198 checks PASS normal and ASan/UBSan |
| New helper (synthetic SWD) | 15 unittest cases PASS |
| Old speed core /VM-OFF bench | 15468 /9072 checks PASS normal and ASan/UBSan;8 decoder tests PASS |
| M7.1A calibration | 3573 VM0 /3805 fake-VM1 checks PASS in each target;18 helper tests PASS |
| All host suites | 28/28 normal +sanitizer targets PASS |
| STM32 | 17/17 profiles,0 errors,0 warnings |
| Unaffected images | All16 match clean M7.1B loadable SHA-256 |
| Stationary evidence | 9 originals /2 binary-JSON frames hash/ABI/ID/sequence audit PASS |

Suites: ap_coexist, bridge, bridge_isolation, calibration_bench, control,
demo_runtime, dual_motor_encoder, encoder_count, encoder_speed, espnow, gesture,
grant_link, hand, m6_motor, motor_encoder, mpu6050, observation_rf, powered_speed,
prefault, protocol, runtime, rx_commit, rx_trace, slicing, stm32_app, uart_profile,
usart2, voice_udp. Initial AP/voice sanitizer failures were sandbox LSan/ptrace
restrictions; voice normal tests also needed localhost socket access. Unchanged
suites passed outside sandbox with leak checks retained. Focused motor-style
sanitizers use their existing leak-disabled policy. Actual per-suite output,
retry history, profile sizes/hashes, commands and log hashes are preserved in
[verification.json](evidence/M7_1C_B_SPEED/verification.json).

Tests cover four electrical directions and normalized signs, both channels,
stationary zero, RUNNING, continued counts/nonzero speed after STOP, sufficient
stationary-history zero, invalid/gap/fault/stale values, lease/duty/duration/BOTH
bounds, deadlines, no boot/restart motion, frozen snapshots, trace completion,
capacity/drop/no-overwrite and symbol/profile isolation. Helper tests use fake
SWD only: source/physical gates, one run with multiple serialized captures, STOP,
wrong identity, short lease, torn sequences, upload coherence and offline decoding.

All builds use copied source and an isolated CubeIDE workspace, not working old
output directories. All16 old loadable images match M7.1B verification baseline.
Tested ELF SHA-256 preserved exactly:

- M7.1A VM-OFF `4885306f13098297d79699985fc413bb0d34a78124a2c759a7f0488ccaa097c6`.
- M7.1A powered `cde963a9d78edfc757f72179d27fa43a39380f3bc97c5fded7ca83aa17439892`.
- M7.1C-A VM-OFF `23a8e466b449cc1e0f083b5aa0740263300e200d6761a34f59f3e9ccee23c1f3`.

Unrelated IDE metadata is byte-for-byte unchanged. No old output was overwritten.
New artifacts only are copied to ignored working directory:

`firmware/stm32_controller/M7_Dual_Wheel_Speed_Powered_Bench/STM32_GPIO_Register_M7_Dual_Wheel_Speed_Powered_Bench.elf`

ELF SHA-256 `d79ff01a1e3fa42655106d773aa715728c76e987e72de4cdfb0a0d260858159b`.
Loadable BIN SHA-256 `c2a7ffca0238ab4802baed09f43c03195378d2cc276ca34356f046a51c6a1819`.
text/data/bss=12072/12/41312 bytes. Target context5144 bytes (fake HAL5032);
core pair4272, public frame336, trace33472. No target WCET/CPU-load measurement.

| ELF-specific symbol | Address /bytes |
|---|---|
| g_m71c_input | 0x200001d8 /20 |
| g_m71c_status | 0x20008608 /336 |
| g_m71c_snapshot | 0x200084b8 /336 |
| g_m71c_snapshot_request | 0x200084b0 /4 |
| g_m71c_trace | 0x200001f0 /33472 |

Re-discover after every rebuild; do not reuse old addresses with another ELF.
Offline commands:

```sh
cd ~/Projects/graduation-thesis-wheelchair
python3 tools/m71c_powered_speed.py inspect
make -C tests/powered_speed test sanitize
# Later, decode already captured local files without a probe:
python3 tools/m71c_powered_speed.py decode --binary /path/to/observe_01.bin
python3 tools/m71c_powered_speed.py decode-trace --binary /path/to/trace.bin
```

## Future user-operated hardware procedure

**Preparation only. Physical operations require separate authorization.**
The commands below are not executed by this implementation task. Never change
VM on/off with a movement active. Lift/unload both wheels, secure the assembly,
keep clear of rotating parts and retain an accessible physical power cut.
Do not force manual rotation through the gearbox. No autonomous repeated runs.

1. **Flash/safe boot, VM disconnected.** Keep the old tested ELF files intact;
   verify the new ELF hash and serial from the archived flash log. Close all
   debugger/Programmer sessions. User checks VM physically disconnected, STBY
   pull-down/common ground, A/B encoder and motor wiring. Example flash command
   is explicitly a future user action with a reset, not a HOTPLUG observation:

   ```sh
   cd ~/Projects/graduation-thesis-wheelchair
   CLI="$(python3 -c 'import sys;sys.path.insert(0,"tools");from m63a_vmoff import find_tool;print(find_tool("STM32_Programmer_CLI"))')"
   "$CLI" -c port=SWD sn=37FF71064E57343643E71443 mode=HOTPLUG -w firmware/stm32_controller/M7_Dual_Wheel_Speed_Powered_Bench/STM32_GPIO_Register_M7_Dual_Wheel_Speed_Powered_Bench.elf -v -rst
   ```

   Verify boot/new version/profile3/allow_vm1/init1, STOP held and both compares0.
   allow_vm1 is the compiled profile permission; **VM remains physically OFF**.

   ```sh
   cd ~/Projects/graduation-thesis-wheelchair
   python3 tools/m71c_powered_speed.py boot --sn 37FF71064E57343643E71443 --stationary-confirmed
   ```

2. **Stationary.** After >100ms, capture twice with separate IDs, no reset. Check
   counters/timestamps progress,10ms nominal samples, valid/fresh zero RPM/mps,
  100ms actual interval, no errors and commanded disabled/zero compares. Inspect
   reported phase/tick; software cannot establish physical rest from a flag.

   ```sh
   cd ~/Projects/graduation-thesis-wheelchair
   python3 tools/m71c_powered_speed.py capture --sn 37FF71064E57343643E71443 --label stationary --stationary-confirmed
   ```

3. **Physical pins/source before connecting VM.** Measure PD2/STBY LOW,
   direction pins PD0/1/3/4 LOW and PWMA/PWMB inactive at the driver; compare with
   correct headers/wiring. Confirm VCC/encoders≈3.3V/common ground; nominal5V VM
   from LM2596 measured by meter before connection; correct polarity,3A fuse near
   battery positive, main switch and470µF/16V near driver retained. Verify current
   limits/power-path protection per existing gate. Battery supplier advertises
   charge/discharge/short-circuit protections; discharge overcurrent threshold,
   continuous current and overall adequacy remain unverified. Fuse installation
   alone is not protection coordination. STOP in firmware is not an independent
   emergency interlock. Then user connects VM only after explicit approval/checks.

4. **One short pulse per action, each wheel/direction.** Default100ms/20%, fresh
   enable/run automatically submitted only when this explicit action is invoked.
   Confirm actual direction and automatic stop; do not claim speed from one
   after-submit capture. The RAM trace records the brief run even if uploads miss it.

   ```sh
   cd ~/Projects/graduation-thesis-wheelchair
   python3 tools/m71c_powered_speed.py A_FORWARD --sn 37FF71064E57343643E71443 --duration-ms 100 --duty-permille 200 --captures 3 --source-protection-confirmed --stationary-confirmed
   ```

   Repeat manually with A_REVERSE, B_FORWARD, B_REVERSE only after reviewing each
   result. Download its trace before another run; after at least500ms post-termination:

   ```sh
   cd ~/Projects/graduation-thesis-wheelchair
   python3 tools/m71c_powered_speed.py trace --sn 37FF71064E57343643E71443
   ```

5. **Staged duration.** Review100ms first, then500/1000/2000ms, at most4000ms under
   separate physical approval and power/temperature observations. No stalls or
   forced geared-wheel rotation. Confirm inactive output compare0 and independent
   inactive encoder data. Each helper action is exactly one run; there is no loop
   over directions. Lease can reject4000ms if host overhead consumed the margin;
   do not extend the lease or automatically retry.

6. **Steady observation.** For an approved longer run use e.g. `--captures 4`.
   `--interval-ms` adds host spacing after each completed upload, not a guaranteed
   target sampling cadence. RUNNING classification requires actual captured state
  2/running1; record tick, run sequence, start/deadline/end. Use the complete trace
   to see window startup, steady intervals and tail. Rough40–45RPM from prior run
   counts is only a planning estimate, **not an acceptance band**. Electrical
   A_FORWARD should have normalized RIGHT negative if raw A increases; A_REVERSE
   positive; B_FORWARD LEFT positive, B_REVERSE negative. Preserve original raw signs.

7. **Active STOP.** On a separately approved long single-wheel run,
   `--stop-after-capture 1` submits STOP after the first observation, within the
   same serialized process. Confirm that observation was RUNNING and inspect trace
   termination reason/start/end. If uploads already missed the run, this is not
   active-STOP evidence. Standalone STOP never requires healthy encoders or source
   confirmation:

   ```sh
   cd ~/Projects/graduation-thesis-wheelchair
   python3 tools/m71c_powered_speed.py stop --sn 37FF71064E57343643E71443
   ```

   Do not run it concurrently with an active helper: cooperative M7 serial lock
   rejects another process. Ctrl-C during a run series attempts serialized STOP
   cleanup; CLI timeout/USB failure may prevent it. Use the physical power cut for
   urgent stopping. Firmware handles STOP on its next loop; host upload latency is
   not measured STOP processing latency. Verify disabled/CCR0 while counts/estimate
   can remain nonzero through coasting. Verify subsequent full stationary window0.

8. **Independent RPM reference.** Mark wheels and use timed video/tachometer or
   externally measured rotations over a clearly identified steady interval;
   RPM_ref=60×revolutions/elapsed_seconds. Document timing/angle uncertainty,
   acceleration/coasting exclusion and alignment with firmware run/trace times.
   A4s run at40RPM spans only≈2.7 revolutions, limiting visual accuracy. Compare
   A/B and both directions independently; no arbitrary accuracy tolerance is
   established here. Comparing encoder RPM to its own count formula is an internal
   consistency check, not an independent physical reference. Meters-per-second
   remain nominal because effective rolling diameter is uncalibrated.

9. **Final STOP/stationary/power-off.** Explicit STOP, user confirms rest, then
   separate frozen final captures with advancing samples, full-window valid/fresh0
   RPM and all output compares0. Save logs/ELF hash/trace before any reset. Cut motor
   power first, verify VM off, then disconnect logic; keep ground until power is off.

Expected evidence distinguishes RUNNING, POST_TERMINATION_LT_WINDOW and
POST_TERMINATION_WINDOW_ELAPSED; the latter is only elapsed time, not proof of
stationary history. Require actual speed/raw counts and user physical observation.
SWD HOTPLUG does not prove zero transient CPU interruption; capture gaps/errors
must remain visible. Dynamic current, VM sag, thermal behavior, source-protection
adequacy, STOP processing latency, exact CPR/diameter and RPM accuracy remain open.
No powered Hardware PASS, PI, vehicle motion or final safety acceptance is claimed.
