# M7.4A — Motion fault monitoring design

2026-12-09. **DESIGN + OFFLINE EVIDENCE ANALYSIS ONLY; approval required before M7.4B.**
Branch `feature/demo-runtime`, HEAD `ab0494c6877bf87784436733383d42da0b1ad468`.
M7.3 remains CLOSED Conditional Hardware PASS — Unloaded Bench, Encoder-derived
Motion Verification. No firmware/configuration/gain change or new hardware test.
[Replay results](../testing/evidence/M7_4A_THRESHOLD_REPLAY/verification.json),
[scenario/trial CSV](../testing/evidence/M7_4A_THRESHOLD_REPLAY/results.csv),
[reproducible analysis](../testing/evidence/M7_4A_THRESHOLD_REPLAY/replay.py).

## 1. Current architecture and boundaries

| Existing owner/source | Reviewed behavior / consequence |
|---|---|
|`M6EncoderBench/{encoder_count,stm32_encoder}` and `M6DualBench/dual_hw`|TIM2 A 32-bit/PA0, PA1; TIM3 B 16-bit/PA6, PA7; x4/filter=0/pull-up. Counter width/half-range/overflow and adapter errors already latch. No pin/timer change needed.|
|`MotionControl/wheel_feedback`|Paired epoch/timestamp/sample ID/raw validity; A/right position+delta sign−1, B/left+1 once. Monitor receives this normalized boundary.|
|`EncoderSpeed/{encoder_speed,wheel_speed}`|10 ms acquisition, nearest older endpoint≥100 ms, no interpolation; nominal 1400 CPR. Finite RPM/valid/fresh/status/sample clock. M73 downstream estimator sign+1/+1, not raw defaults−1/+1.|
|`SpeedControl/pi_speed`|Two serialized PI contexts; 30 RPM, Kp=4/Ki=10, cap 200; no authority/HAL. Reset/enable once per run; STOP clears effort/I. Direction change while enabled removes output. Do not tune.|
|`MotionControl/{differential_drive,wheel_odometry,motion_controller}`|Signed wheel targets, checked count continuity, encoder yaw; explicit ARM/START, fixed lease≤5 s/run≤4 s. Freshness 20 ms, step gap 50 ms, odometry/acquisition gap 100 ms. STOP/revoke/fault/deadline/crossing remove permit; STOPPING observes 200 ms dwell/1000 ms bound.|
|`M73MotionBench/motion_bench.c`|One main owner. Fast restrictive inputs first, acquire/normalize/speed→motion_service→command→PI→late restriction/time check→paired apply. Private adapter lowers shared STBY first, CCR=0, stops both PI. Fault clears authorization.|
|`common/control/{safety_fsm,command_manager,grant_engine}`|Production/demo Safety remains final authority with mock motor backend; not yet wired to M73 real driver. Fault latch stops, reverts candidates, retires epoch/grants and command authority. Local ACK requires fresh neutral/no active fault; new ARM follows. Bench ARM lease is not production Grant/Epoch authority.|

Sources and SHA-256 are recorded in replay sources.json. Existing live diagnostics
are not atomic; retain frozen snapshots/completed traces. Current bench exposes no
external fault-clear: core `motion_reset_fault()` exists but `b->faults`/mailbox/helper
also gate recovery; calling core reset alone cannot safely recover the bench.
`sf_inhibit_output()` is one-way and survives sf_reset: do not use it as a routine
recoverable motion-fault reset mechanism.

The pure monitor is a **restriction/evidence producer**, never a second command,
Grant or output authority. Both outputs are inhibited by the existing owning adapter.
Its fault-latched state preserves diagnostic evidence; only the owner can coordinate
recovery. No dynamic allocation, new RTOS, ISR, GPIO or independent measurement wheel.

## 2. Evidence and replay method

Read 22 unique powered trials: 7 M7.2C-B + 8 C-C + 7 M7.3. Gen 7 carried into C-C is deduplicated
by raw hash, not counted twice. Add 4 M7.3VM-OFF stationary-input fixtures: 26 traces,
2861 original records. Raw/JSON identity checked using existing M72/M73 decoders;
no archives unpacked, no original data rewritten. Source references/hashes only.

Replay evaluates eligible recorded samples until the first hypothetical fault.
Root STOP/deadline/completion wins: records at/after original termination are excluded.
It does not predict what the real closed loop would have done after an imagined
shutdown. Original TIMEOUT/COMPLETED/STOPPED outcomes are retained in CSV. Command
sign projection uses vehicle-normalized feedback; it is not a second encoder mapping.
No interpolation/extrapolation. Trace grid is generally 20 ms; sample timestamps are
record tick−feedback age. Missing 10 ms acquisitions/unseen condition resets remain
unknown. Thus results are **hypothetical recorded-grid replay**, not firmware/physical
fault detection, continuous-condition proof or validated ground thresholds.

Reproduce from repository root:

```sh
python3 docs/testing/evidence/M7_4A_THRESHOLD_REPLAY/replay.py
```

Default checks exact saved JSON/CSV reproduction. `--write-results` only regenerates
this analysis's derived outputs after checking original hashes; no device/build/Git
operation. Input manifests are compact; no copied time series or duplicate acquisitions.

## 3. Threshold decisions — provisional, not approved configuration

All values below require design approval and host tests. Wheel targets in current
M73 motion are fixed signed 20..30 RPM; equal nominal wheels use±30. Target 0 wheels are
excluded from per-wheel motion checks (needed for legacy single-wheel controls).
Both-zero active requests are invalid; general low-speed/ramped targets require a
separate policy review, not silently rescaled grace periods.

Let `u_i=abs(target_i)`, `q_i=sign(target_i)*vehicle_RPM_i`.

| Detector | Eligible condition and proposed definition | Provisional policy |
|---|---|---|
|Startup failure, each wheel|From accepted START, not ARM/first PWM. Success needs q≥5 RPM for≥60 ms observed new-sample span **and≥6 requested-direction counts gained during that confirmation span**. A rolling-window plateau from one isolated count burst is insufficient.|Timeout **440 ms**, not supplied candidate 500 ms; failure if a commanded wheel has not established. Equality accepts qualifying success first; late success after deadline cannot revive.|
|Running no-motion, each wheel|Only after that wheel established motion, including while other wheel still starts. q<2 RPM continuously over eligible samples; clear candidate at q≥2. No saturation prerequisite.|Persistence 200 ms.|
|Persistent pair mismatch|Both nonzero commanded wheels established; elapsed START≥1000 ms. `m=abs(qR*uL-qL*uR)/max(uR,uL)`; m>8 RPM over eligible samples.|Persistence 300 ms, grace 1000 ms. For equal targets this is abs(qR−qL); healthy opposite pivot signs give 0, not 60.|
|Wrong direction, each wheel|Active startup/running only, q<−2 RPM for≥100 ms **and≥4 net reverse counts during that bad span**. Candidate resets when q≥−2.|No general startup grace; small isolated noise/window carryover cannot pass both conditions. Post-stop/coast excluded.|
|Feedback/timing/configuration|Reuse paired IDs/epoch, valid/fresh, finite RPM and existing 20/50/100 ms owner checks. Defensively reject invalid module inputs without inventing authority.|Immediate owner safe-off; map to existing raw/normalization/timing/config fault paths, not a competing validity watchdog.|
|Recovery|Existing trustworthy fresh zero-delta/zero-RPM stationary observation.|Reuse 200 ms dwell; not new independent monitor timing.|

A positive q is requested-direction progress. Mismatch formula permits unequal target
magnitudes without treating requested asymmetry as a fault; e.g.targets 30/−20 with
measured 30/−20 give 0. Pair mismatch does not detect common proportional underspeed
above 2 RPM or all slip/vehicle blockage; individual absolute tracking/overspeed faults
are not silently added here. Output effort is diagnostic, never a prerequisite for
no-motion detection. Quantization at 1400 nominal CPR/100 ms is≈0.428571 RPM/count;
5 RPM corresponds≈12 window counts, 2 RPM≈5. Nominal CPR is not independently calibrated.

### Actual sensitivity results

| Startup deadline, 60 ms+6 count confirmation | Gen9 hypothetical result | Legitimate powered controls |
|---|---|---|
|400 ms|A startup fault 400 ms|**False positive M72 C-C Gen10 A-only at 400 ms**, confirmation only 420 ms|
|420 ms|A fault 420 ms|No observed trip; healthy worst is exactly 420 ms, zero observed margin|
|**440 ms**|**A fault 440 ms**, 60 ms before original 500 ms shutdown|No observed trip in 21 controls; 19 establish, 2 short 100 ms trials censored|
|450 ms|A fault at first eligible 460 ms record|No observed trip; 50 ms worst accepted scheduling gap can reach 500 ms deadline|
|500 ms supplied candidate|**No early detection**; last active sample 480 ms, termination 500 ms preempts|Cannot claim Gen9 detected at 500 ms or after termination|

Healthy first signed 5 RPM reaches 360 ms in M72 C-C Gen10; 60 ms+6 count success reaches 420 ms.
M7.3's seven powered trials also pass the stronger confirmation. 440 ms gives only 20 ms
observed healthy margin: appropriate only as a **bench candidate**, not loaded approval.
Under 20 ms nominal evaluation the first decision after 440 ms is before 460 ms; under an
accepted gap≤50 ms it is by 490 ms, still before 500 ms **provided the owner is executing
and feedback/time checks hold**. This is not WCET/mechanical stopping certification.
For 4000 ms runs, 440 ms startup bound is still absolute and never extended by retries.

At recommended 1000 ms mismatch grace, only four long dual trials can exercise full
300 ms persistence (M72 Gen13/14, M73 P2-G5/G6). Their largest eligible mismatch is
1.71428489685 RPM. 8 RPM has a large unloaded margin but no positive mismatch example
calibrates sensitivity. 6/8/10 RPM and grace 0/500/1000 ms all produce no observed control
trip in this cohort; the evidence does **not uniquely justify 1000 ms or 8 RPM**. Retain
them provisionally rather than claiming an optimum. Grace cannot catch 500 ms Gen9;
startup detection must provide that coverage separately.

No positive real running-stall or sustained wrong-direction trial exists here.
Negative-control nontrips do not validate those detectors' sensitivity. Four VM-OFF
zero-input traces would intentionally trip startup in replay; they are injection
fixtures, not healthy powered controls or faults actually raised by M7.3 firmware.
Gen9 A's isolated tiny count/RPM excursions never establish motion. No root cause,
false-positive rate statistic or loaded threshold validation is inferred.

## 4. Latency and false-positive budget

All bounds concern a running software owner; absent CPU calls cannot be made safe by
this module alone. A future watchdog is a separate review. `Q=20ms` nominal decision
period,`G=50ms` maximum existing accepted gap; greater gaps use existing timing fault.

| Detector | Earliest/latest decision from qualifying input | Physical-observation delay / remaining risk |
|---|---|---|
|Unestablished startup|From START: 440..before 460 ms nominal,≤490 ms under G. Actual grid Gen9: 440 ms.|Includes estimator/ramp delay; healthy 420 ms leaves little load margin. Cold mechanics, voltage sag or nominal CPR error can cause false startup rejection. 500 ms candidate loses the early-detection race.|
|Running no-motion|First low observation+200..before 220 ms;≤250 ms under G.|With regular 10 ms acquisition and an approximately 100 ms window, physical-halt-to-decision is roughly up to 330–340 ms. Actual endpoint span is ≥100 ms, not a guaranteed ≤100 ms: sparse acquisition can extend this; no unconditional physical bound. No measured mechanical bound. Flicker above 2 resets persistence and may delay/miss intermittent low motion.|
|Pair mismatch|First eligible bad observation+300..before 320 ms;≤350 ms under G. Earliest from START≈1300 ms.|With regular acquisition, estimator/acquisition can add approximately 110–120 ms: roughly up to 430–440 ms after physical onset once grace expires; actual endpoint span must be checked. Cannot catch short runs; common proportional error can evade. Unequal targets must use scaled metric.|
|Wrong direction|First eligible negative observation+100..before 120 ms if 4-count condition already met;≤150 ms under G.|If reverse count condition is later, decision follows it; no unconditional finite bound for intermittent/noisy input. Near 2 RPM sustained reverse needs roughly 4 counts/(CPR*RPM/60000)≈86 ms, plus quantization/window/sample effects.|
|Invalid/stale feedback|Existing freshness 20 ms and owner checks; restrict in same serviced step.|Not an independently measured STOP latency; do not wait for motion persistence.|
|Recovery|≥200 ms fresh zero motion, then explicit operator/owner action.|No automatic motion/authority restoration; cannot prove root cause removed merely by being stationary.|

These are sampled-condition semantics, not assertions that an unobserved condition
was continuously true. Duplicates earn no confirmation/persistence; absolute startup
timeout still expires. Loaded ground data, source conditions, noise and fault-injection
results must precede any ground approval. Keep thresholds immutable during a run.

## 5. Minimal state/lifecycle contract

Global INACTIVE→STARTUP→RUNNING→FAULT_LATCHED. STARTUP has two independent established
bits; RUNNING only when all commanded wheels qualify. Low-motion can begin for an
established wheel before the other establishes. First fault/affected-wheel mask and
trip time are latched diagnostics. Reasons: STARTUP_FAILURE, RUNNING_NO_MOTION,
SPEED_MISMATCH, WRONG_DIRECTION; tie order wrong-direction→startup→no-motion→mismatch.
Pair mismatch uses wheel mask A|B; per-wheel faults OR masks when simultaneous.

| Event | Required behavior |
|---|---|
|New accepted movement generation|Owner first verifies authorization/feedback/geometry. Capture fixed target pair, count baselines and START time once. No monitoring from ARM alone.|
|STOP/revoke/deadline/external fault|Existing immediate safe-off wins. Disarm progress checks; retain an already-latched monitor event. No fresh no-motion trip in STOPPING/settling/completed state.|
|Turn crossing/completion|motion_service removes output first. If permit is gone, do not evaluate a new persistence trip on that step. Previously latched faults remain; never turn a fault into completion.|
|Direction/target change within generation|Current supervisor does not permit active retargeting. Reject through owner config/request path; never renew startup/grace from command traffic. New direction requires stop, stationary, new ARM+START/generation.|
|Duplicate sample|Exact ID/timestamp/payload duplicate does not advance confirmation/persistence or reset a latch. Conflicting duplicate is upstream invalid data. Absolute timeout can still be checked against wall clock.|
|Stale/invalid/gap/reset epoch|Use upstream safe-off; no integration across missing feedback. Don't credit unobserved persistence. Explicit fresh baseline/recovery required.|
|Time wrap|Use uint32 subtraction for durations<2^31. Reject backward/half-range intervals through existing timing path. Use booleans, not timestamp 0 sentinels. Guard int64 count subtraction/negation.|
|Fault reset/rearm|No automatic clear on good RPM, STOP or new command. Explicit coordinated clear leaves INACTIVE/DISABLED and authorization revoked. Fresh ARM/START still required.|
|MCU reset|Existing boot-safe GPIO/PWM, contexts/PI disabled, new local baseline. Existing operator VM-disconnected reset remains the initial bench recovery method; generation 0 is a new boot session, not continuation.|

## 6. Proposed pure-C API and resource envelope

**Proposed files only, not created in A:** `MotionMonitor/Inc/motion_monitor.h`,
`MotionMonitor/Src/motion_monitor.c`,`tests/motion_monitor/`.
Firmware paths above are relative to `firmware/stm32_controller/`; tests are at
repository root. Separate folder avoids automatically adding a C source to accepted M73 profiles.
B implements pure host-tested logic only; C integration requires a separate approval.

```c
/* Sketch,not current ABI or approved implementation. */
typedef struct {
    float startup_rpm, running_min_rpm, mismatch_rpm, wrong_rpm;
    uint32_t period_ms, startup_timeout_ms, startup_confirm_ms;
    uint32_t startup_confirm_counts, running_persist_ms;
    uint32_t mismatch_grace_ms, mismatch_persist_ms;
    uint32_t wrong_persist_ms, wrong_counts;
} mm_config_t;
typedef struct {
    uint32_t now_ms, run_generation, acquisition_epoch;
    uint32_t sample_id[2], sample_ms[2];
    int64_t position[2];             /* Already vehicle-normalized. */
    float target_rpm[2], measured_rpm[2];
    bool drive_permit, upstream_feedback_ok;
} mm_input_t;
/* mm_t owns per-wheel confirmation/bad-condition anchors+times,established bits,
   immutable config+target pair,global state/first fault diagnostics. */
typedef enum {
    MM_INACTIVE, MM_STARTUP, MM_RUNNING, MM_FAULT_LATCHED
} mm_state_t;
typedef enum {
    MM_NONE, MM_STARTUP_FAILURE, MM_RUNNING_NO_MOTION,
    MM_SPEED_MISMATCH, MM_WRONG_DIRECTION
} mm_reason_t;
typedef enum { MM_OK, MM_BAD_INPUT, MM_BAD_TIME } mm_status_t;
typedef struct {
    mm_state_t state;
    mm_reason_t reason;
    uint32_t wheel_mask, confirmed_mask, trip_ms, start_ms;
    float directional_rpm[2], mismatch_rpm;
    uint32_t bad_span_ms[2];
    bool inhibit;
} mm_output_t; /* Fixed-width serialized representation needs its own ABI. */
bool mm_init(mm_t *m, const mm_config_t *cfg);
bool mm_begin(mm_t *m, const mm_input_t *in); /* New generation only. */
mm_status_t mm_update(mm_t *m, const mm_input_t *in, mm_output_t *out);
void mm_disarm(mm_t *m); /* Cancel timers;never clear first fault. */
bool mm_clear_fault(mm_t *m, bool owner_recovery_approved);
```

Input validation/status returns BAD_INPUT/BAD_TIME to owner-existing fault paths;
a defensive rejection recommends inhibition, never ignored motion. `mm_clear_fault`
is a trusted owner API, not a physical acknowledgement or mailbox command. Owner must
verify outputs off, authorization revoked, fresh stationary dwell and permitted reset
procedure; module cannot independently certify hardware or re-reference odometry.

Keep O(1), two wheels, constant storage and no allocation/history ring/trigonometry.
Reuse existing speed window; few float comparisons/products/division only. Estimate
≤384 B context including config/latched diagnostics and≤64 B returned status; not a
measured ABI/RAM/stack figure. Verify sizeof, stack and execution cost in B/C. No
change to accepted double odometry. Require finite nonnegative thresholds, supported target magnitudes, nonzero periods,
positive count guards and durations below half tick range; reject invalid config.
Configuration immutable; future live tuning is
out of scope. Record chosen values in the future ELF/snapshot provenance.

## 7. Exact integration/recovery design

Future bench integration points in `M73MotionBench/Src/motion_bench.c` (new isolated
M74 profile/wrapper, not altering accepted M73 tested artifacts):

1. `command()` after accepted `motion_start()`/new run generation and before any
   PI/output activation: begin monitor once with fresh normalized feedback/current
   targets; trace START remains the common absolute timing origin.
2. `m73_bench_step()` after `acquire→inputs→motion_service`, and before command PI/apply:
   evaluate due 20 ms updates only if still permitted. STOP/revoke/deadline/crossing
   from motion_service preempt. First fault invokes existing `halt()` immediately.
3. `halt()` already commands STBY LOW first, CCR=0, both PI stopped, authorized=false,
   then `motion_fault()`. Proposed dedicated bench source bit 1024 is currently free;
   it must be explicitly approved/defined in integration. Keep detailed MM reason+
   wheel mask separate: core reason `EXTERNAL_FAULT` and `M73_F_MOTION=512` are not enough
   to diagnose which monitor condition failed. First reason must not be overwritten.
4. Recheck monitor restriction in `control()`'s existing final STOP/revoke/time gate
   before `m73_output_apply`. No later PI update may restore output. Observe feedback
   and odometry while off; disarm timers without clearing fault evidence.
5. Add versioned future M74 diagnostics/decoder for state, per-wheel q/confirmation,
   bad timers, reason/mask, trip time and permit removal. Do not silently enlarge
   existing ABI=0x70301 or overwrite M73 raw evidence. No unrestricted RAM tuning.

Initial bench recovery stays VM-off MCU reset. If a later explicit RECOVER command
is approved: retain/save fault evidence, keep outputs/PI off and authority revoked,
require fresh stationary 200 ms and no unresolved raw/clock/config fault, then perform
one owner transaction clearing only its monitor source and calling core
`motion_reset_fault()` plus monitor clear. Any failure stays off/latched. Do not
blindly clear `b->faults`; raw counter/epoch faults need explicit re-reference/reset.
Consumed sequence/authorization watermarks survive runtime recovery. Successful
clear returns DISABLED, never ARMED or moving; new ARM and START are mandatory.
No RECOVER mailbox/wire action is implemented or authorized in A/B design work.

Future production integration is separate: Safety must aggregate a distinct motion
fault source through `sf_set_faults`, retain other sources, rotate grant epoch/revoke
commands, and use existing fresh-neutral/local-ACK/ARM flow. A dedicated Safety bit/
reported reason needs Safety/protocol review; do not overload shared GUARD then clear
another source's fault. Never bypass atomic RX/Grant commit rules or use the one-way
`sf_inhibit_output` as recoverable runtime control. M74B does not wire real motors
into Demo_Comm/Grant/Epoch or introduce a competing authority.

## 8. Verification and acceptance plan

| Future host scenario | Required acceptance |
|---|---|
|Healthy/asymmetric startup|5 RPM/60 ms+6 counts each; include 420 ms successful A and false 400 ms regression case. One sample/burst/window carryover cannot establish.|
|One/both startup failure|Per-wheel mask, one global restriction; Gen9-like zero/noise faults at 440 ms; 500 ms baseline replay remains censored at equal deadline.|
|Running no-motion|First establish, then sustained<2; trip at 200 ms boundary; transient below resets; independent of PWM cap.|
|Persistent/transient mismatch|Signed forward/back/pivots, unequal 20..30 magnitudes and inactive 0 wheel; scaled metric, grace and 300 ms persistence; test 8 equality versus>8.|
|Wrong direction|Meaningful reverse 2 RPM/100 ms+4 counts; quantization/bounce alone insufficient; normal STOP/coast never faults.|
|Invalid/stale/duplicate|Use existing owner faults immediately; duplicates no dwell; conflicting duplicates/epoch/arithmetic/gap rejected; no silent baseline reset.|
|STOP/start/running/completion races|Restrictive owner inputs win, same-step crossing off; no monitor trip while settling; PI cannot restore outputs.|
|Latch/clear/rearm/reset|Good feedback/new command does not clear; explicit clear still disabled/new ARM; MCU reset boot-safe; preserve diagnostics/sequence policy.|
|Time/count boundaries|Tick 0, UINT32 wrap, half-range/time reversal, gap 20/50/51, target NaN/invalid/range, int64 checked subtraction; no UB.|

B: normal+ASan/UBSan/float-cast-overflow pure-C tests and deterministic replay fixtures,
including synthetic positive running-loss, mismatch and wrong-direction cases. They
are synthetic host tests, not hardware PASS. Expected latency/policy boundaries must
be tested rather than copying Python output as the sole oracle. No PI changes.

C first: separately authorized VM-OFF fake-HAL/controlled quadrature injection with
new M74 logic profile. Test one/both zero feedback, wrong-direction, transient/persistent
mismatch, stale input and STOP; measure commanded/electrical STBY/PWM off before any
VM connection. Freeze before/active/trip/off/final+complete trace, record exact ELF,
config, run/boot generation, condition onset, reason/mask, PI/I=0, CCR=0 and revoked authority.
No raw RAM counter writes presented as real encoder performance.

Then separately approved bounded unloaded healthy trials with both wheels lifted,
verified real encoders/source and accessible independent physical cut. Include
cold/warm starts/voltage conditions and explicit operator observations; do not tune
startup boost here. **Do not stall a powered motor by hand**, disconnect encoder on
a live powered trial, or create unbounded blind feedback. Abnormal scenarios should
be injected VM-OFF or in a separately reviewed tightly bounded procedure. Stop/cut
power immediately for one-wheel failure. No ground tests in A/B/C by inference.

## 9. Ground gate and remaining decisions

Before any ground authorization: approve thresholds/semantics, pass host and VM-OFF
fault injection, verify global physical shutdown and explicit reset/rearm, no auto
restart, establish startup reliability under relevant loaded/source conditions,
validate mismatch/no-motion timing and operator power-cut procedure. Measure source
transient voltage/current, protection and loaded margins; confirm permitted ground
geometry/tracking scope. Encoder monitoring cannot independently detect all wheel
slip, vehicle blockage while wheels spin, or encoder-versus-body discrepancies. No
independent wheel/AS5600/I2C/heading correction/obstacle feature is added.

Source-readiness conflict to resolve before future power/ground approval: M7.2C-C
records operator 3 A fuse/main switch; M7.3 closure prose says no external fuse. Do not
assume either describes current wiring. Battery supplier overcharge/overdischarge/
short-circuit advertisement does not establish discharge-overcurrent threshold or
full-path adequacy. No root cause or physical 90°/automatic-stop confirmation is
invented. Gen9, Gen12, loaded tracking/ground accuracy and production integration remain.

**M7.4B readiness:** sufficient architecture/evidence for a minimal pure-C host module
once this design is approved. Specifically approve 440 ms versus supplied 500 ms,
60 ms/6 count startup confirmation, wrong-direction 100 ms/4 count policy and scope of
scaled pair mismatch. Other thresholds remain provisional and need positive
injection/loaded calibration. No firmware implementation, hardware operation, staging,
commit or push in A. Stop at design/evidence review.
