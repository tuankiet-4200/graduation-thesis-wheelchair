# M7.3B+C — Differential Drive, Odometry and Motion Supervisor Core

08/12/2026 · **CODE/HOST VERIFIED; standalone Cortex-M4F COMPILE VERIFIED**.
Host-only implementation, pending review. **M7.3D integration NOT STARTED**.
Branch `feature/demo-runtime`, HEAD unchanged:
`9294c9953d1175d6d5cd53c6bac09caa99a1455a`.
M7.2 remains CLOSED / Conditional Hardware PASS for single/dual unloaded PI.
No new M7.3 hardware result, flash, SWD, motor operation or ground authorization.

[Accepted design and implementation appendix](../design/M7_3_DIFFERENTIAL_DRIVE_ODOMETRY_DESIGN.md)
· [verification](evidence/M7_3BC_MOTION_ODOMETRY_CORE/verification.json)
· [test records](evidence/M7_3BC_MOTION_ODOMETRY_CORE/test_results.json)
· [Cortex compile](evidence/M7_3BC_MOTION_ODOMETRY_CORE/cortex_report.json)
· [evidence README](evidence/M7_3BC_MOTION_ODOMETRY_CORE/README.md).

## Files and ownership

New portable source/header pairs, all under `firmware/stm32_controller/MotionControl/`:

| Module | Files | Responsibility |
|---|---|---|
| Feedback | `Inc/wheel_feedback.h`, `Src/wheel_feedback.c` | Checked electrical A−1/B+1 normalization, paired validity/identity |
| Kinematics | `Inc/differential_drive.h`, `Src/differential_drive.c` | Explicit geometry, four demo intents and general twist targets |
| Odometry | `Inc/wheel_odometry.h`, `Src/wheel_odometry.c` | Measured count displacement, unwrapped heading, references, stream validity |
| Supervisor | `Inc/motion_controller.h`, `Src/motion_controller.c` | Authorization/run/settling state, relative turns, logical PI lifecycle contract |

New tests: `tests/{differential_drive,wheel_odometry,motion_controller}/` each
contains `Makefile`, `README.md` and its C test; motion also has
`check_isolation.py`. Shared assertions/clearly synthetic fixtures:
`tests/m73_test_support.h`. Machine-readable records, exact captured logs and
approved original A design are under `docs/testing/evidence/M7_3BC_MOTION_ODOMETRY_CORE/`.
Updated documents: design and `PROJECT_STATUS.md`; this report is new.
[Source/file manifest](evidence/M7_3BC_MOTION_ODOMETRY_CORE/source_manifest.json)
lists exact files, sizes and SHA-256 values. No existing C/H/test/config changed.

No HAL, dynamic allocation, RTOS, outer PID, path planner, planar x/y or motor
adapter. Contexts are caller-owned, single main-loop owner, not IRQ/SWD atomic.
`motion_t` owns its `wheel_odometry_t` to keep references/feedback validation
consistent. It does NOT own PI, speed estimator or output hardware. Standalone
odometry is also available for other consumers; do not separately update the
supervisor's internal odometry. Public struct storage is not a mutation API.

## Exact public APIs

Types/field contracts: [feedback](../../firmware/stm32_controller/MotionControl/Inc/wheel_feedback.h),
[kinematics](../../firmware/stm32_controller/MotionControl/Inc/differential_drive.h),
[odometry](../../firmware/stm32_controller/MotionControl/Inc/wheel_odometry.h),
[supervisor](../../firmware/stm32_controller/MotionControl/Inc/motion_controller.h).

```c
bool wheel_feedback_valid(const wheel_feedback_t *sample);
bool wheel_feedback_normalize(const encoder_speed_sample_t *raw_a,
                              const encoder_speed_sample_t *raw_b,
                              uint32_t acquisition_epoch,
                              wheel_feedback_t *normalized);
bool dd_geometry_valid(const dd_geometry_t *g);
bool dd_from_twist(const dd_geometry_t *g, double v_mps, double omega_radps,
                   float max_rpm, dd_targets_t *out);
bool dd_demo_targets(const dd_geometry_t *g, motion_intent_t intent,
                     float nominal_rpm, dd_targets_t *out);
wheel_odometry_config_t wheel_odometry_defaults(const dd_geometry_t *g);
bool wheel_odometry_init(wheel_odometry_t *o, const wheel_odometry_config_t *config);
bool wheel_odometry_reset(wheel_odometry_t *o, const wheel_feedback_t *reference,
                          uint32_t now_ms);
odom_reason_t wheel_odometry_update(wheel_odometry_t *o,
                                    const wheel_feedback_t *sample, uint32_t now_ms);
bool wheel_odometry_get(const wheel_odometry_t *o, odom_result_t *out);
motion_config_t motion_defaults(const dd_geometry_t *geometry);
bool motion_init(motion_t *m, const motion_config_t *config);
bool motion_arm(motion_t *m, const motion_inputs_t *in);
bool motion_start(motion_t *m, const motion_request_t *request, const motion_inputs_t *in);
void motion_stop(motion_t *m, uint32_t now_ms);
void motion_fault(motion_t *m, uint32_t fault_code);
void motion_step(motion_t *m, const motion_inputs_t *in, motion_output_t *out);
bool motion_reset_fault(motion_t *m, const motion_inputs_t *in);
bool motion_get(const motion_t *m, motion_output_t *out);
```

`motion_get` rejects unconfigured contexts with safe no-permit/PI-stop output.
`motion_get` / `wheel_odometry_get` otherwise copy the last step; they do not prove current
freshness. Owner must update at current time. `motion_stop` is the dedicated,
idempotent restrictive API; STOP input in `motion_inputs_t` wins over START and
completion. STOP is not a request for motor permission through `motion_start`.

## Geometry, units and signs

Geometry is explicit: positive finite diameter R/L and track in **m**, nonzero
CPR R/L in counts/wheel revolution. Circumference=πD. No default/deployed track.
External parsers must reject negative/out-of-range CPR before converting to uint32.
1400 CPR /43mm remain nominal, not calibrated values. Host b=.172m and the
asymmetric b=.16m fixtures are SYNTHETIC. Numeric geometry validation is not
physical calibration certification; future hardware adapter must separately gate
on confirmed geometry, source readiness and operator approval.

+x forward, +y left, positive heading CCW/left; A=RIGHT, B=LEFT.
Feedback normalizes A−1/B+1 exactly once, checking INT64_MIN/INT32_MIN before
negating right fields. Invalid pairs clear output validity; no fabricated fresh
sample or valid zero count. Equal acquisition epoch/timestamp/IDs are required.
Future speed input is normalized position with sign+1/+1; **existing M7.2
wheel_speed_defaults/pipeline stay unchanged**. Electrical output mapping remains
future adapter responsibility, not this core.

Demo targets are normalized signs (+,+), (−,−), (+,−), (−,+) respectively. STOP
is zero references with no supervisor permit. Nominal target defaults to30 RPM;
supervisor accepts20..30 RPM, retaining the accepted unloaded demo envelope.
For different diameters use equal tangential speed
`v0=min(πD_R*n0/60,πD_L*n0/60)`, so RPMs may differ. Supervisor rejects configs
that would require either nonzero demo wheel target below20 RPM.

General helper: `vR=v+omega*b/2`, `vL=v−omega*b/2`, `n_i=60*v_i/(πD_i)`.
When targets exceed max RPM, **one common factor** scales both, preserving ratio
and curvature; `limited=true`. This implements the latest task's preference,
superseding A's proposed reject-only limit. No independent wheel clipping;
NaN/Inf, overflow, unrepresentable/underflowing nonzero float targets reject and
clear both outputs. Mathematical targets never grant authority by themselves.

## Measured odometry and recovery

For consecutive normalized cumulative positions:

```text
Delta_count_i = current_position_i - previous_position_i
Delta_s_i = Delta_count_i * pi * D_i / CPR_i
Delta_s_center = (Delta_s_R + Delta_s_L)/2
Delta_heading = (Delta_s_R - Delta_s_L)/track
```

Heading remains unwrapped. Results contain per-step displacement/heading,
cumulative signed center displacement, center absolute path and mean absolute
wheel path. Pure pivot has zero ideal center path while wheel path grows. No
commanded RPM integration, overlapping estimator-window delta sum or x/y pose.
Integer subtraction is checked before converting small deltas to double. Full
raw CNT wrap decoding remains in the existing `encoder_count`, not duplicated.

Explicit standalone reset captures a fresh reference, zeros local totals and
increments reference epoch; it does not reset hardware counters/speed or authorize
motion. A supervisor's first fresh DISABLED sample establishes its initial local
reference. Active streams are never automatically re-referenced.

Rules: raw flags must be valid, paired epoch immutable, IDs consecutive modulo32,
timestamps forward with max gap100ms default, age≤20ms default, now monotonic
modulo32, and position differences must equal acquisition deltas. Identical
duplicate samples are no-ops with zero per-step deltas; they cannot refresh time
or dwell. Skipped IDs, conflicting duplicates, counter reset/epoch changes,
stale/future/out-of-order samples, overflow and precision loss latch invalidity.
Last-good totals remain diagnostic; no partial pair is committed. Explicit fresh
`wheel_odometry_reset` clears the latch and creates a new local zero. It does not
recover lost displacement. Motion faults require explicit stationary reset/re-arm.

## State machine, authority and PI lifecycle

States: DISABLED → ARMED_IDLE → FORWARD/BACKWARD/TURN_LEFT/TURN_RIGHT →
STOPPING → DISABLED on STOP/success, or FAULT on failed termination. Faults can
also terminate immediately when observations are unusable. Boot/config failure,
null input or invalid state never permit output. Warmup in disabled state cannot
arm. Continuous means no distance goal, not unlimited authorization.

| Policy | Implemented default/semantics |
|---|---|
| Run duration | Explicit1..4000ms, must fit remaining authorization |
| Authorization | Nonzero fresh generation, fixed absolute deadline≤5000ms at ARM; cannot extend or replace during run |
| Time arithmetic | uint32 modulo; all supported intervals/elapsed comparisons <2^31ms; exact deadline expires |
| Active step gap | ≤50ms default, larger gap faults when execution resumes |
| Fresh feedback | Both existing speed results valid/fresh/finite, age≤20ms, IDs/time match raw frame and current age |
| Stationary | Default RPM threshold0 plus both acquisition deltas0, observed on fresh new frames for200ms |
| Settling | Default timeout1000ms, strictly greater than stationary dwell; output remains off |
| Request identity | Nonzero serial uint32, forward distance1..2^31−1; watermarks preserved by fault reset |
| Lifecycle identity | New run_generation once per accepted START; exhaustion faults, no silent wrap |

Stationary200ms/zero RPM follows M7.2's observation policy. Settling1000ms is a
**provisional software observation budget**, two M7.2 recorder500ms tails and room
for100ms estimator lag plus200ms dwell. It is NOT a measured stopping limit or a
new hardware acceptance criterion. Failure to observe settling by this bound
faults while outputs already remain off. Encoder stationarity is not independent
proof that the mechanism stopped or that encoders are healthy.

External STOP/fault/revoke is processed before completion/new requests. Adapter
must physically off synchronously before invoking STOP/cleanup; the portable API
cannot touch hardware. STOP while completion is settling replaces pending success
without extending its timer; existing failure is not hidden by repeated STOP.
Authorization loss while success settles cancels success. Fault/invalid feedback
never produces completion. No active reversal/repeated START, auto renewal,
automatic retry or auto restart; rejected active START disarms into bounded
failure observation. Explicit fault reset requires cleared external fault/STOP,
fresh stationary observations, and re-references odometry; it stays DISABLED,
preserves replay watermarks, and requires new ARM generation and START request.

Future PI owner: a new run-generation edge resets/enables each accepted existing
PI once in the requested sign. Active updates use actual dt. `drive_permit=false`
always means paired off plus `pi_speed_stop` for both; `require_pi_stop=true`
makes that contract explicit. Recheck current restrictions before paired apply.
Core does not alter Kp=4/Ki=10/duty cap200 or own HAL/output/Grant/Safety.
Future adapter must acquire/normalize every10ms, call speed_update once per NEW
sample, and call speed_get at the SAME current now used for motion_step so age
metadata is current. Step motion on each acquisition/main service iteration,
not only on PI20ms ticks: skipping encoder IDs is intentionally a discontinuity.
Schedule actual PI updates separately. Frozen/debug snapshots are observations,
not authority inputs.
A starved main loop is not physically stopped by a host deadline; no independent
watchdog/interlock or M7.4 implementation is claimed.

## Relative90° pivot completion

Capture unwrapped start heading and both normalized count references. q=+1
left, −1 right; `progress=q*(heading−start_heading)`; target π/2 rad. Do not use
absolute progress, wrapped heading difference or RPM*time. First valid crossing
immediately sets both targets0/permit false and starts bounded observation.
Equality is a one-sided floating comparison; discrete count quantization and
roundoff can require the next count, not an invented physical angle tolerance.

Each wheel must have contributed, in its requested direction:

```text
minimum_each_wheel_m = minimum_pivot_fraction * track * pi/4
q * measured_right_travel >= minimum_each_wheel_m
-q * measured_left_travel >= minimum_each_wheel_m
```

Default fraction0.5, configurable in(0,1]. This means each wheel supplies at least
half its ideal individual travel (at least a quarter of target yaw contribution).
It rejects zero/negligible response more meaningfully than A's sign-only check,
as mandated by the latest task. It is a necessary endpoint plausibility rule,
NOT validated straightness/startup synchronization or full persistent mismatch
monitoring. Even unequal75/25 travel can satisfy this provisional rule; no physical
accuracy claim follows. Neither one moving wheel nor a one-count other wheel
passes default criterion. Tests cover50% boundary and asymmetric100% policy.

Incomplete contribution at crossing still removes both outputs immediately;
it never keeps the fast wheel powered waiting for the slow wheel. Pending result
is PIVOT_INCOMPLETE. After coasting, success is rechecked: final progress must
still reach target and both contribution criteria still hold. Backward coast,
invalid feedback, STOP/revoke or observation timeout cannot silently become
successful pivot completion. Record crossing, peak progress, signed final relative
heading, and overshoot=q*final_relative_heading−π/2. No reverse correction.
Timeout before crossing is failure, not completion. Loaded/ground yaw accuracy
cannot be established by wheels-lifted encoder observations.

## Actual tests and compile verification

| New suite | Case groups | Checks normal | Checks ASan/UBSan/float-cast-overflow |
|---|---:|---:|---:|
| differential_drive |4 |30,107 |30,107 |
| wheel_odometry |5 |200,182 |200,182 |
| motion_controller |10 |1,100 |1,100 |
| Total |19 |231,389 |231,389 |

All final commands exit0. Counts are CHECK executions/grouped cases, not unique
assertions/coverage. Core tests include10000 deterministic twists,100000 measured
odometry samples, actual encoder_count16/32 wraps, existing speed sign+1 pipeline,
and existing PI lifecycle. A Gen9-like **synthetic** replay leaves A/right still,
B/left at nominal response and external faults0: supervisor stops at its run
bound but does not detect startup failure early or identify its real cause.

13 existing regression suites PASS normal and their sanitizer targets:
encoder_count, encoder_speed, pi_speed, pi_bench, m6_motor, dual_motor_encoder,
protocol, control, stm32_app, runtime, demo_runtime, grant_link, usart2.
They print4,386,192 checks per configuration; normal also runs34 Python unittest
cases. Python is not ASan-instrumented. PI core retains20 cases/1,956,944 checks
per target; PI bench VM0/fakeVM1 retains21,611/17,319. Combined latest new+
regression checks=4,617,581 per configuration; no repeated development runs are
added to these totals. Exact commands, attempts, logs and sanitizer flags are
recorded in test_results.json. Development warning-as-error findings in the first
new test compilation were formatting fixes; no accepted assertions, old source,
sanitizer configuration or test policy was weakened.

Reproduce host commands from repo root:

```sh
make -B -C tests/differential_drive test
make -B -C tests/differential_drive sanitize
make -B -C tests/wheel_odometry test
make -B -C tests/wheel_odometry sanitize
make -B -C tests/motion_controller test
make -B -C tests/motion_controller sanitize
```

Read-only profile checker verifies19 existing source configurations exclude
MotionControl, `.ioc/.cproject` equal HEAD, old firmware has no new tracked diff
except preserved IDE metadata, and eight new core files have no HAL/allocation.
No full19-profile rebuild: no existing build configuration/dependency changed.

Four standalone GNU ARM14.3.1 objects compile with C11/Os, Cortex-M4/thumb,
fpv4-sp-d16/hard ABI, strict warnings as errors: **0 diagnostics**.

| Object | GNU text bytes | data/bss |
|---|---:|---:|
| differential_drive |1872 |0/0 |
| motion_controller |3178 |0/0 |
| wheel_feedback |274 |0/0 |
| wheel_odometry |1906 |0/0 |

These are unlinked object totals; software math/helper library code is not included.
ARM layout: geometry32, normalized feedback72, odometry232, motion context552
(includes odometry), output88 bytes. No new shared global state allocated by core.
Undefined symbols include `__aeabi_dadd/dsub/dmul/ddiv`, double comparisons,
`__aeabi_l2d`, `__aeabi_d2f`: double uses software on the single-precision F407 FPU.
Compiler `.su` frames are saved, not claimed as measured peak stack or WCET.
No link/firmware execution; timing/admission at16MHz remains M7.3D work.
Exact compile commands/toolchain/hash/size/symbol outputs are in cortex_report.json.

## Preservation, limitations and next gate

3158 entry files outside two authorized current documents remain hash-identical,
including original firmware/tests, historical evidence/manifests and IDE bytes.
All173 existing STM32 ELF/BIN/MAP/LIST hashes match task entry. No tested artifact
was rebuilt/replaced. Original A design is preserved byte-for-byte in this archive;
current design adds implementation decisions/API references. Index stays empty.
Raw objdump layout inspection has one trailing-whitespace line, and toolchain
version output has a blank EOF. Original bytes are retained. New archive-local
`.gitattributes` disables only blank-at-eol for the exact objdump log and only
blank-at-eof for the exact version log, not sources/tests/docs or global settings.
Policy/paths/hashes and two initial findings are recorded in verification.json.

Remaining: measured track and individual wheel geometry/CPR; Gen9 startup failure,
unequal startup/root cause, Gen12 late count discrepancy, full bounded no-motion/
persistent mismatch detection, loaded/current/supply transient/thermal behavior,
independent physical heading/RPM/stop timing and trajectory accuracy. Default
settling/contribution policies require future bench review. Grant/Epoch production
integration and output-driver extraction are NOT implemented. No independent
measuring wheel/AS5600 or distance-based Voice commands restored.

Next recommended task, only after this review: M7.3D isolated VM-OFF motion bench
integration with explicit geometry readiness, safe paired output adapter, PI
lifecycle and frozen diagnostics. No hardware permission follows from host PASS.
No hardware interaction/flash/SWD/motor operation, GPIO/timer/config/gain/cap
change, staging, commit, push or M7.3D implementation in this task.
