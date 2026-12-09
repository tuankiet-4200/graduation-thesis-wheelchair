# M7.4B — Motion fault monitor core

2026-12-09. **CODE / HOST / REPLAY VERIFIED. Not Hardware PASS.**
Branch `feature/demo-runtime`, HEAD `ab0494c6877bf87784436733383d42da0b1ad468`.
The approved [M7.4A design](../design/M7_4_MOTION_FAULT_MONITORING_DESIGN.md)
and its original replay/evidence remain unchanged. No STM32 integration in B.

## Implementation and ownership

New pure-C module:

- `firmware/stm32_controller/MotionMonitor/Inc/motion_monitor.h`
- `firmware/stm32_controller/MotionMonitor/Src/motion_monitor.c`

Public API: `mm_defaults`, `mm_init`, `mm_begin`, `mm_update`, `mm_disarm`,
`mm_clear_fault`, `mm_get`. A serialized owner supplies vehicle-normalized paired
counts, measured RPM, signed targets, acquisition epoch/sample IDs/timestamps and
its current drive permit. No second sign normalization or CPR calibration is added.
No HAL, motor outputs, PI, Grant, interrupt, allocation or RTOS dependency.

Four states: INACTIVE → STARTUP → RUNNING; any detector or input rejection can
latch FAULT_LATCHED. STARTUP tracks each commanded wheel independently; a wheel
already confirmed is subject to running-loss checks while the other still starts.
One wheel's fault requests **global** inhibition; masks A/right=1, B/left=2, pair=3.
`MM_OK` is API status, not permission or absence of motion fault: the owner MUST
inspect `output.inhibit/state/reason` before applying any output. `inhibit=false`
never grants motion. STOP/revoke/deadline/completion must be supplied as permit=false
before output or fault evaluation; ordinary termination cannot create a new detector
fault. Invalid input/time/config rejection latches inhibition with `MM_BAD_*` status,
reason `MM_NONE`; future adapter maps this to existing upstream fault paths.

## Exact approved bench defaults

| Detector/configuration | Definition |
|---|---|
|Service|Nominal20ms owner calls; actual timestamps, no internal fixed-dt assumption; max50ms active gap|
|Startup|q≥5RPM for sample span≥60ms **and** ≥6 signed counts since that confirmation candidate began; timeout440ms from accepted START|
|Running loss|Previously established wheel, q<2RPM for≥200ms; no PWM condition|
|Pair mismatch|Both commanded/established, START elapsed≥1000ms; `abs(qA*abs(tB)-qB*abs(tA))/max(abs(tA),abs(tB)) > 8RPM` for≥300ms|
|Wrong direction|q<−2RPM for≥100ms and≥4 net reverse counts since candidate began|
|Recovery|Owner supplies≥200ms fresh stationary dwell; both current RPM exactly0, permit off, explicit owner-approved clear|
|Feedback|Paired IDs/timestamps, nonzero epoch, upstream valid/finite RPM, age≤20ms; forward sample progression with acquisition gap≤100ms|
|Targets|Zero excludes one wheel; at least one nonzero, each nonzero magnitude20..30RPM; finite, fixed during a generation|

Here q=sign(target)×vehicle-normalized measured RPM. Candidate persistence uses
acquisition timestamps, clamped to START for the initial pre-START acquisition.
Startup deadline uses wall clock. At440ms, qualifying success is considered before
timeout; qualification after440ms cannot rescue a failed startup. Samples at/after
original termination are ineligible in replay. All configurable durations are below
half the uint32 tick range; mismatch grace may be0. Default settings are bench-only.

Exact duplicate ID/timestamp/count/RPM data does not earn persistence; wall-clock
startup timeout still expires. Conflicting duplicates, changed epoch/target/generation,
non-forward sample time/ID, stale feedback and excessive gaps reject and inhibit.
Counter ID/tick wrap use unsigned forward differences below half range. Polling may
skip acquisition IDs; skipped IDs alone do not invent missing samples. Checked
int64 subtraction/negation and finite intermediate mismatch calculations prevent
undefined signed overflow and unusable arithmetic. No interpolation is introduced.

First simultaneous detector priority: **wrong-direction → startup → running loss →
pair mismatch**. Masks of wheels with the winning reason are ORed. STOP and existing
owner restrictions have priority over new detector faults. First trip reason/time
remains latched through STOP, good RPM, repeated commands or new generation attempts.

## Recovery and explicit rearm

The API sketch's trusted `mm_clear_fault(m, owner_approved)` is retained. To make the
200ms owner contract explicit/testable, `mm_input_t.owner_stationary_ms` and a matching
configuration field carry the existing owner's stationary result. The monitor does
not recreate the stationary timer or independently prove zero count delta. The owner
must establish that dwell using fresh validated zero count delta/zero RPM, output/PI
off, revoked authority and no other unresolved faults. A current permit=false update
with valid paired feedback and zero RPM qualifies clear; insufficient dwell, stale
feedback or false approval denies it. Call clear immediately after that update.

A successful clear returns INACTIVE/inhibited, erases progress/old input targets and
retains the consumed generation watermark. It cannot resume the previous movement.
New owner ARM + accepted START/new forward generation is required; the core does not
implement ARM authority. Direct `mm_init` is initialization/reset-only, not a runtime
recovery shortcut. No RECOVER mailbox or wire command is added. The default M7.3
VM-disconnected MCU reset procedure remains unchanged until M7.4C is reviewed.

## Host verification and C replay

Dedicated files in `tests/motion_monitor/`:
`Makefile`, `.gitignore`, `test_motion_monitor.c`, `replay_harness.c`, `replay.py`,
`check_isolation.py`, `verify_evidence.py`. Build products remain in ignored `build/`.
`PROJECT_STATUS.md` records B's current software-only verification level.

From repository root:

```sh
make -C tests/motion_monitor test sanitize replay replay-sanitize
python3 tests/motion_monitor/verify_evidence.py
```

Actual result: **16 scenario groups / 2600 checks per unit-test mode**. Normal and
ASan/UBSan/float-cast-overflow pass with strict warnings as errors; sanitizer
executions use non-PIE host executables and stop on first sanitizer diagnostic.
Tests cover configuration/null/NaN/Inf/unsupported targets, all motion directions,
unequal/single targets, exact time/count/threshold boundaries, asymmetric startup,
isolated noise/window plateau, duplicates/refresh, one/two-wheel loss, grace and
transient mismatch, wrong-direction/count guards, simultaneous priority, ordinary
termination, latch/denied and valid recovery/new rearm, tick/ID/generation wrap,
irregular sampling, stale/invalid/discontinuous feedback and arithmetic overflow.
STOP/auth-loss/deadline/completion are tested at the core's shared permit boundary;
this is not physical integration evidence. Separate existing owner suites verify
their distinct event handling.

The text harness executes the actual compiled C core on decoded original samples;
it does not implement a second detector. A's original raw/JSON identities, source
manifest, saved analysis and outputs are checked first. Each trial is independent;
raw A sign is normalized once through A's existing loader. The harness preserves
acquisition age with a constant clock offset, supplies all records until original
termination or first hypothetical C fault, and never extrapolates after shutdown.

**234 trial/configuration replays, 936 exact reason/mask/time/confirmation parity
checks per mode**, over the same26 unique traces/2861 original records and nine
candidate configurations. Both normal and sanitized C replay pass. Floating-point
intermediate mismatch metrics are not claimed bit-identical to Python doubles;
observable fault and startup-confirmation decisions/timestamps match for this cohort.

- Gen9 A startup failure: actual **host C** trip440ms, original deadline500ms,
  **60ms margin**. This is not a hardware detector observation.
- No trip in21 powered negative controls;19 startup-confirmed,2 short trials censored.
- Candidate500ms remains undetected before equal termination;400ms retains Gen10's
  false-positive case rather than deleting that control.
- Four VM-OFF stationary traces are intentional counterfactual startup-failure
  fixtures, not healthy physical startup controls or new hardware PASS results.

Eight existing suites pass normal and their existing sanitizer targets:
`encoder_count`, `encoder_speed`, `pi_speed`, `differential_drive`, `wheel_odometry`,
`motion_controller`, `motion_bench`, `control`. Reproduce each with
`make -C tests/<suite> test sanitize`. Existing M73 VM1 tests use fake HAL only.
Isolation verifies all21 `.cproject` configurations/ioc and A-reviewed sources/decoders
unchanged; no source entry includes MotionMonitor. No historical STM32 profile rebuild.

## Memory and evidence

Measured host GCC ABI: context296B, configuration64B, input72B, output52B. Context
already embeds config/previous input/output; do not sum them again as separate state.
O(1) work for two wheels, bounded storage, no history ring/dynamic memory. Uses a few
single-precision comparisons/products and one eligible pair division. No trigonometry
or changes to double odometry. These are host size measurements, not STM32 stack,
cycle/WCET or physical stopping bounds; M7.4C must verify target/linkage and timing.

[Machine verification](evidence/M7_4B_MOTION_MONITOR/verification.json),
[C replay JSON](evidence/M7_4B_MOTION_MONITOR/replay.json),
[C replay CSV](evidence/M7_4B_MOTION_MONITOR/replay.csv),
[regressions/log references](evidence/M7_4B_MOTION_MONITOR/regressions.json).
Package manifest hashes core/tests/report/status and compact logs/results. Original
M7.2/M7.3 acquisitions/time series are referenced, never copied or rewritten.
No ELF/BIN firmware artifact is replaced. Full local acquisition archive remains intact.

## Limits and M7.4C readiness

Ready for review of the core and separately authorized **M7.4C isolated integration**.
No active runtime protection exists until that integration is implemented and tested.
Prioritize VM-OFF injection/global safe-off/latch/rearm before separately approved
bounded unloaded trials. Verify owner-provided stationary dwell and final output gate.
No physical shutdown latency, target WCET/stack, loaded tracking, startup reliability
or ground safety acceptance follows from this milestone. Observed healthy startup
confirmation420ms leaves only20ms margin to440ms; no loaded threshold calibration.

Gen9 root cause/startup timing mismatch, Gen12 late count discrepancy, source dynamics,
trajectory accuracy and production integration remain unresolved. Common proportional
underspeed above2RPM, wheel slip and encoder-versus-body-motion discrepancy may evade
these checks. Positive hardware loss/mismatch/wrong-direction evidence is absent.
M7.2C-C's3A fuse/main-switch statement conflicts with M7.3's no-external-fuse prose;
current protection must be reconciled before M7.4C/D powered readiness. Supplier battery
protection advertising does not establish discharge-current/full-path adequacy.

No gains/boost/heading correction/independent wheel/obstacle code; no STM32 contact,
flash/reset, motor command, ground test, staging, commit or push. Stop before C.
