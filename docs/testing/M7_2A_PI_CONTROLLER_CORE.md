# M7.2A — Dual Motor PI Speed Controller Core

08/12/2026 · **CODE / HOST VERIFIED; review gate before M7.2B.**
Branch `feature/demo-runtime`, starting HEAD
`a0a2ea8d4508c6de590d3f281aea9c7720b64a6f`.
M7.1 Conditional Hardware PASS and its limitations remain unchanged.

Pure C11 only. No STM32 runtime or bench calls this module; no new build profile,
HAL, scheduler, RTOS, dynamic allocation, motor actuator or singleton is added.
Existing GPIO/timers/PWM limits, estimator, protocol, Grant/Epoch, Command Manager,
Safety FSM and historical evidence are unchanged. No hardware access, ST-LINK,
flash/reset/halt, motor command, commit or push was performed for this task.

## Files and architecture

- `firmware/stm32_controller/SpeedControl/Inc/pi_speed.h`
- `firmware/stm32_controller/SpeedControl/Src/pi_speed.c`
- `tests/pi_speed/{Makefile,test_pi_speed.c,check_isolation.py,README.md}`
- This report and `evidence/M7_2A_PI/verification.json`.
- Current status/roadmap/README/architecture status table updated for core-only scope.

One reusable controller is instantiated twice by its future caller:
`pi_speed_t right_a, left_b`. Each owns independent configuration, integral, enable,
direction and fault state. No dual wrapper is needed for M7.2A. A fault/reset on
one does not mutate the other; this **does not permit one-wheel driving after a
system fault**. M7.2B must globally inhibit both outputs when required by Safety.

Input/output are already vehicle-normalized. Motor A RIGHT and B LEFT use exactly
the same PI implementation. Positive target/feedback/output mean vehicle-forward
wheel direction. Do not apply encoder A−1/B+1 again. Physical electrical mapping
belongs to a future adapter: vehicle-forward right=A_REVERSE, left=B_FORWARD;
backward right=A_FORWARD, left=B_REVERSE. This module contains no motor identities,
GPIO, timer, STBY, PWM compare or electrical direction mapping.

## Configuration, public API and units

`pi_speed_config_t` requires explicit gains; there are **no hardware gain defaults**.
Kp and Ki may be zero but must be finite and nonnegative. Config is copied at init
and is immutable until successful reinitialization. Failed config is replaced by
zeroed/unconfigured state; reset cannot invent valid settings.

| Quantity | Unit /contract |
|---|---|
| target_rpm, measured_rpm, error_rpm | normalized signed RPM; error is directional magnitude error |
| kp | duty permille/RPM, finite≥0 |
| ki | duty permille/(RPM·s), finite≥0 |
| elapsed_ms | uint32 actual elapsed milliseconds,1..configured max_dt_ms |
| max_dt_ms | configurable1..100ms; software timing guard, not experimentally validated |
| integral_permille | bounded0..max_duty_permille, drive magnitude effort |
| p_permille, unsaturated_permille | finite duty permille, may be negative/outside duty range |
| max_duty_permille | uint32 integer1..200; existing bench cap preserved |
| signed_duty_permille | int32 normalized duty,−cap..+cap |
| permitted_direction | int32 −1/+1 when enabled,0 when disarmed |

Public API:

```c
bool pi_speed_init(pi_speed_t *p, const pi_speed_config_t *config);
pi_speed_reason_t pi_speed_enable(pi_speed_t *p, int32_t direction);
void pi_speed_stop(pi_speed_t *p);
void pi_speed_disable(pi_speed_t *p);
void pi_speed_reset(pi_speed_t *p);
pi_speed_reason_t pi_speed_update(pi_speed_t *p, float target_rpm,
    const pi_speed_feedback_t *feedback, uint32_t elapsed_ms);
bool pi_speed_get(const pi_speed_t *p, pi_speed_result_t *out);
```

`pi_speed_feedback_t` contains measured_rpm, uint32 valid and fresh. Both flags
must equal1 and RPM must be finite. Caller copies the M7.1 estimate contract:

```c
pi_speed_feedback_t fb = {estimate.rpm, estimate.valid, estimate.fresh};
```

The future caller must refresh estimator age with its getter/current time, check
upstream error/fault/authority and call the controller only under permitted motion.
No internal timestamp, freshness calculation, sample-counter wrapping or scheduler
is duplicated. A cached fresh flag is not a timing guarantee.

The intended initial update is20ms and proposed bench target magnitude30RPM.
The maximum100ms guard shares the numerical bound of existing encoder acquisition
policy, but is a separate proposed **control** scheduling constraint. It is not
validated stability or a guarantee that100ms-old feedback is suitable for PI.
Future integration owns wrap-safe elapsed-time calculation and feedback age policy.
Zero/oversize elapsed faults before integration; no catch-up integration across a gap.
No exact motor transfer function or gains are inferred from M7.1's single-duty data.

## Exact update and anti-windup

Only an enabled, configured, nonfaulted instance consumes control inputs. Validation
order: config/state → target → feedback → elapsed → zero target → direction → math.
Explicit stop/disable are separate immediate API operations, without feedback/dt
requirements. While disarmed, updates clear effort, consume no inputs and retain
the disarm reason; a target alone cannot enable. During active control, even a
zero target with invalid feedback/timing returns the relevant latched fault,
with zero output/integral. Valid zero target disarms as PI_ZERO_TARGET.

For nonzero target with the enabled direction:

```
direction = sign(target_rpm) == permitted_direction
directional_feedback = direction * measured_rpm
error = abs(target_rpm) - directional_feedback
P = kp * error
dt_seconds = elapsed_ms * 0.001
increment = (ki * dt_seconds) * error
candidate_unbounded = I_previous + increment
candidate = clamp(candidate_unbounded, 0, duty_cap)
candidate_output = P + candidate
block = (candidate_output > duty_cap AND candidate > I_previous)
     OR (candidate_output < 0 AND candidate < I_previous)
I = block ? I_previous : candidate
raw_output = P + I
magnitude = clamp(raw_output, 0, duty_cap)
signed_duty = direction * int32_truncate_toward_zero(magnitude)
```

All intermediate floating calculations are checked for finiteness before results
are stored or converted to integers. The bounded finite magnitude0..200 alone is
converted, so no NaN/out-of-range signed conversion occurs. Fractional magnitude
is truncated, then sign applied (e.g.19.75→19, negative-direction19.75→−19).
Underflow/rounding follows float32; sub-permille effort may produce integer0.
No reverse output is used to brake overspeed. Overspeed lowers effort or clamps
it to0 while retaining the permitted target direction.

Integral bounds are nonnegative because it represents drive magnitude in one
permitted direction; a negative integral is unnecessary for this non-braking PI.
Conditional integration rejects movement further into upper/lower output saturation
and permits recovery. Rejected candidates never change state; output is recomputed
from the retained I. Bounds apply before conditional testing; a large Ki-only step
can clamp directly to cap without becoming stuck at0. Further positive effort cannot
wind I beyond cap. Lower overspeed cannot wind it below0.

When a combined PI step crosses an output boundary, the **whole integration step
is rejected**, rather than partially filling the remaining output headroom.
Example: I185, P10, increment10 → candidate195/raw205. At cap200, reject I increment;
retained I185 gives recomputed raw195/output195. Small gain/step selection matters:
this intentional discrete policy can leave headroom or produce quantized settling;
physical tuning/response remain unverified.

At lower saturation a positive retained integral can freeze: I100, P−200,
candidate0 would move raw further negative, so I100 is retained and output0.
Later error changes can recover; STOP/reset always clears I. Saturation diagnostics
use recomputed raw: ≤0 LOWER, ≥cap UPPER, including exact boundaries. Otherwise NONE.
`integration_blocked` records conditional rejection; `integral_limited` records
candidate clipping, even when final integration was rejected. No derivative,
feedforward, back-calculation, adaptive gains or extra filter is present.

## Lifecycle, direction and faults

| Operation /condition | Result |
|---|---|
| Zero-initialized before init | UNINITIALIZED, no output; call init before use |
| Successful init | DISABLED, fault cleared, direction/I/output0 |
| enable(disabled,−1/+1) | ENABLED, output/I0; only a subsequent usable update computes duty |
| enable while enabled | BAD_STATE fault and disarm; not a keepalive or direction switch |
| Invalid enable direction | BAD_DIRECTION fault and disarm |
| stop /disable | output/I/direction0, diagnostic effort cleared; retained fault is not cleared |
| Valid zero target | ZERO_TARGET, disarm/I0; explicit enable required |
| Target sign differs from enabled direction | DIRECTION_CHANGE, disarm/I0; no opposite output; explicit enable needed |
| Bad target/feedback/dt/arithmetic/state | latched fault, disarm/output/I0 |
| Good data after fault | original fault remains, no automatic output resumption |
| reset with valid config | fault cleared, RESET/DISABLED, I/output0; still requires explicit enable |
| Bad config | unconfigured, BAD_CONFIG; only successful init can repair config |

For latched faults: **reset → explicit permitted enable → fresh valid update**.
STOP/disable cannot bypass the fault latch. For a nonfaulted STOP/zero/direction
transition, explicit enable is sufficient logically; M7.2B must independently verify
physical stationary/reversal authorization before allowing the opposite direction.
Software reset/rearm does not prove that a wheel has stopped.

Nonfinite target/measured values never enter retained float state. Rejected values
use diagnostic0 with target_valid/feedback_usable false; this is not a valid zero
measurement and is never substituted into a control step. Finite but invalid/stale
feedback may retain its numeric value for diagnosis with feedback_usable0.
A genuine valid/fresh measured0 remains usable and can produce startup drive.

`reason` describes the recorded core state/event; `fault` is the retained fault
reason. A refused enable on an existing fault returns that fault without changing
the diagnostics; disarmed updates retain the disarm reason.
Thus STOP on a faulted instance reports STOPPED while fault remains latched; the
next update/enable still refuses control. Getter copies diagnostics without state
mutation or freshness work. Null argument returns PI_ARGUMENT/false or is a no-op
for void APIs; no context exists to update when p is null. Do not use getter output
when it returns false.

Caller serializes init/enable/stop/reset/update/get. Volatile is not synchronization;
no IRQ/thread-safe access or SWD atomic ABI is claimed. Use APIs, not member edits.
Selected state guards fail closed on invalid active direction/enable/I/config;
this is not a general RAM-corruption safety mechanism.

## Numerical tests and results

All gains below are synthetic unit-test values, not hardware tuning.

| Example | Expected result |
|---|---|
| Kp2,Ki5,target30,feedback10,dt20ms | e20,P40,I2,raw42,signed duty+42 |
| Same gains,target−30,feedback−10,dir−1 | e20,raw42,signed duty−42 |
| Kp2,Ki0,target30,feedback−10 | e40,duty80; no second wheel normalization |
| Kp2,Ki5,target30,feedback40,I0 | e−10,raw−20,output0; no reverse drive |
| Ki5 only,e20,dt20 then40ms | I2 then6; actual elapsed scaling |
| Kp1 only,target30,feedback10.25 | raw19.75→integer19 |
| Kp10,Ki5,e30,dt20ms repeated | output200,conditional block,I remains0 |
| Boundary example above | I stays185,raw/output195,blocked1 |
| Ki1000 only,e30,dt20ms,I0 | candidate clips200,output200; bounded on repeats |

**20 deterministic cases /1,956,944 checks PASS** in both normal and
ASan/UBSan/float-cast-overflow builds, including100000 fixed-seed stress steps over
two independent instances. Tests cover valid/invalid config, P/I/PI arithmetic,
positive/negative feedback/targets, dt scaling, saturation/recovery/crossing,
integer truncation, large finite and nonfinite arithmetic, stop/disable/reset,
zero/reversal/repeated-enable, invalid/stale/null feedback, latched recovery,
selected bad states, per-wheel independence and finite/bounded/no-auto-restart
invariants. Numeric comparisons use explicit tolerances, up to0.0001permille for
repeated float accumulation; expected reference values are independently specified.
No optional plant model was added; no simulated tracking result is presented as
experimental evidence.

```sh
cd ~/Projects/graduation-thesis-wheelchair
make -C tests/pi_speed test
make -C tests/pi_speed sanitize
```

[Verification record](evidence/M7_2A_PI/verification.json): **29 suites normal and
sanitized PASS** (28 existing +pi_speed). AP/voice tests initially hit sandbox
LSan/ptrace or localhost restrictions; unchanged targets passed outside sandbox
with leak checks retained. Focused PI suite uses the same leak-disabled policy
as existing no-allocation motor tests. Existing helper/checker and M7.1 archive
verifiers pass. Exact suite outputs/check counters and retry history are recorded.

All17 existing STM32 profiles clean-build in an isolated source/workspace copy,
**0 errors/0 warnings**. All17 loadable images match M7.1 baseline; no pi_speed
symbol is linked into any old profile. Existing `.cproject`, `.ioc`, runtime C/H
and estimator C/H are byte-identical. Four tested ELF and powered BIN SHA-256
identities preserved; historical evidence untouched. No rebuilt ELF is relabeled
hardware-tested and no working tested artifact was overwritten.

The new C file separately compiles for Cortex-M4F/hard-float with STM32 GCC14.3.1,
`-Os -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror`:0 diagnostics.
Standalone object text1314,data0,bss0 bytes; this is not final linked runtime size.
Context88 bytes on tested host,176 bytes for two instances; O(1) work/memory per
update, no allocation or blocking. No target execution-time/stack benchmark.

## M7.2B integration contract and open decisions

Review M7.2A design/code first. No powered closed-loop integration is authorized
or implemented here. Later M7.2B must:

- Own20ms scheduling/actual elapsed and resolve the provisional100ms gap bound;
  refresh M7.1 validity/freshness and choose an experimentally justified age policy.
- Preserve STM32 Safety/Command Manager/Grant authority and independent runtime
  stop/timeout/inhibit. A PI enable is only local mathematical state, not permission
  to drive a motor. Core output0 does not physically change STBY or PWM.
- Stop/inhibit both motors on system faults, handle STOP before PI, clear both
  integrals and prevent automatic rearm/restart. Independent PI instances do not
  provide global shutdown by themselves.
- Authorize each direction/reversal only after physical stationary criteria;
  map normalized duty into existing electrical semantics exactly once and honor
  existing PWM20kHz/≤200permille. Decide deadzone/minimum usable PWM and quantization.
- Establish gains, target/acceleration limits, startup/stopping behavior and response
  using bounded isolated bench tests, with source protection and evidence capture
  before any vehicle integration. Initial30RPM target/20ms update are provisional.
- Evaluate100ms estimator delay/quantization, numeric/truncation effects and tuning
  independently for both motors/directions; decide reversal/rearm and global fault
  policy in the existing architecture. Define a future snapshot ABI only if needed.

No hardware PI test, hardware gain, STM32 closed-loop runtime integration,
independent quantitative RPM validation or ground motion is established. CPR1400
and43mm diameter remain nominal. M7.1's power/current/sag/thermal, STOP-latency,
initialization and post-termination count observations remain open. This core is
not evidence of suitability for a human-carrying wheelchair. No known failing
host/build test remains; software verification cannot establish closed-loop
physical stability or safety.
