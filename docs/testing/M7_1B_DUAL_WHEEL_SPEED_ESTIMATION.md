# M7.1B — Dual Wheel Encoder Speed Estimation

**Subsequent checkpoint08/12/2026:** [M7.1 final audit](M7_1_FINAL_AUDIT.md)
classifies M7.1 Conditional Hardware PASS in individual unloaded bench scope;
12 accepted powered trials, active STOP/coasting and final stationary audited.
Independent quantitative RPM accuracy remains unestablished. M7.2 is planned only.
The implementation-phase record below retains its original dated verification scope.

07/12/2026 · **CODE / HOST / BUILD VERIFIED; moving-speed validation NOT RUN.**
Baseline `feature/demo-runtime`, HEAD `08074c24169aeff5c94ed966697debe69db75fd9`.
[M7.1A](M7_1A_ENCODER_CALIBRATION_BENCH.md) remains Conditional Hardware PASS in
its individual unloaded bench/approximate CPR corroboration scope.
[M6.4C](M6_4C_DUAL_MOTOR_ENCODER_POWERED.md), source protection, STOP, timeout,
Grant/Epoch and electrical command semantics are unchanged. No commit, push,
probe access, flash, reset, halt or motor command was performed for M7.1B.

## Subsequent M7.1C status, 07/12/2026

**M7.1C-A stationary VM-OFF hardware observation PASS**, with real encoders
connected per user. [Nine archived originals/audit](evidence/M7_1C_A_STATIONARY/audit.json)
verify two240-byte binary/JSON snapshots, IDs1/2, sequence2/4, ABI70102/profile1/VM0,
initialized/commanded disabled, zero compares/raw positions/deltas/speeds and no
errors. Samples13350→13597, timestamps133500→135970ms give10ms firmware average;
valid/fresh estimates have100ms intervals and2ms ages. No direct physical GPIO
measurements supplied. Simulated quadrature speed test **NOT PERFORMED**, proposed
skip under demo-first; no PASS inferred. Tested VM-OFF ELF retained unchanged.

[M7.1C-B powered observation bench](M7_1C_B_POWERED_WHEEL_SPEED_BENCH.md) is now
CODE/HOST/BUILD VERIFIED in a separate profile using the unchanged M7.1A engine
and this estimator. All28 host suites normal/sanitized PASS;17 target profiles
build0 errors/warnings,16 old loadable images unchanged. No new physical operation
or powered speed acceptance. Original M7.1B results below remain its dated record.

## Architecture and files

`EncoderSpeed/` under `firmware/stm32_controller/` is portable C11: no HAL,
register access, motor API, dynamic allocation or motion authority. This location
keeps it out of the existing `Shared` source tree and all 15 old build profiles.

| Files | Responsibility |
|---|---|
| `EncoderSpeed/Inc/encoder_speed.h`, `Src/encoder_speed.c` | One-wheel bounded-window estimator, configuration, lifecycle and result |
| `EncoderSpeed/Inc/wheel_speed.h`, `Src/wheel_speed.c` | Named RIGHT/A and LEFT/B pair; independently configurable channels |
| `M7SpeedBench/Inc/speed_bench.h`, `Src/speed_bench.c` | Existing acquisition adapters → validated raw samples → estimator; VM-OFF diagnostics/frozen snapshots |
| `M7SpeedBench/Src/speed_main.c` | Isolated HAL entry, existing 16MHz HSI clock/SysTick/fault-handler pattern |
| `.cproject`, STM32 `.gitignore` | Add only `M7_Encoder_Speed_Observation_Bench` and ignore its outputs |
| `tests/encoder_speed/{Makefile,README.md,test_speed.c,test_bench.c,check_profile.py,test_decode.py}` | Mathematical, lifecycle, fake-HAL, isolation and offline decoder tests |
| `tests/{encoder_count,dual_motor_encoder}/check_profile.py` | Explicitly allow new profile to reuse existing encoder/dual hardware sources |
| `tools/m71b_speed.py` | Offline ELF symbols and frozen binary decoding only; no hardware transport |
| This report, evidence JSON, `PROJECT_STATUS.md`, README, roadmap | Current status, verification and next milestone gates |

Existing M6/M7.1A C/H files, Core, `.ioc` and all old configuration XML nodes
remain unchanged. The bench reuses `encoder_count_reset/sample` for signed raw
32/16-bit wrap handling, `stm32_encoder_init/read` for A and `dual_encoder_b_init`
for B. It uses the existing `dual_encoder_status_t` diagnostics and maps them
into the small HAL-independent `encoder_speed_sample_t`; the old bench app's
private sampling function is not exported or changed. No duplicate raw-counter
wrap arithmetic was added. A new profile avoids changing the tested M7.1A ABI,
commands, executable or artifact identities.

## Configuration and API contract

Default pair: A = RIGHT, normalization −1; B = LEFT, normalization +1. Each uses
nominal **1400 CPR**, nominal **0.043m diameter**, 100ms window, 100ms maximum
sample gap and 100ms freshness threshold. CPR is provisionally corroborated,
not calibrated; diameter is not effective rolling diameter. No visual trial was
fitted to produce different CPR values. Raw electrical position/delta remain
unchanged. Normalization is applied exactly once to the window displacement.

- `encoder_speed_init(e, config)` validates and copies configuration; returns false
  for invalid config. `encoder_speed_reset(e)` retains valid config and discards
  all history. Zero-initialized, not-yet-initialized contexts report UNINITIALIZED.
- `encoder_speed_update(e, sample)` accepts cumulative signed `int64_t position`,
  `int32_t delta`, uint32 timestamp/sample count, valid/error/fault fields. Position
  and timestamp determine speed; latest delta/sample count remain diagnostics.
  Supply raw electrical position, not an already normalized position.
- `encoder_speed_get(e, now, out)` updates freshness, expires stale history and
  copies the result. Call on each application iteration, including when no new
  sample arrives. All operations require a serialized single owner; they are not
  interrupt-safe or thread-safe merely because another layer uses volatile.
- `wheel_speed_defaults/init/update/get` applies these APIs independently to
  explicitly named `right_a` and `left_b`; A failure does not invalidate healthy B.
  Pair reinitialization resets both. Per-wheel CPR/diameter/window/sign are
  configurable; there is no STOP or motor-command input.

Configuration requires CPR >0, sign exactly ±1, finite positive diameter and
finite circumference. Window/gap/stale must each be 1..1000ms. Configuration
changes require init/reinit, not mutation of a running context. Sample valid
must equal1, with error=0 and faults=0. The producer must guarantee continuous,
validated position; a hidden producer reset must be accompanied by estimator
reset or an invalid sample. A changed sample counter is diagnostic, not a
substitute for timestamp and validity checks.

## Window, formulas and numerical representation

Each accepted endpoint is appended to a fixed 128-point ring. Starting from the
newest endpoint, choose the **nearest earlier sample at least `window_ms` old**.
Do not interpolate or assume exactly ten samples. Use actual unsigned elapsed
milliseconds between those endpoints. At default 10 ms acquisition, the first
valid output is at 100 ms after the initial accepted baseline. Thereafter output
updates on every accepted sample. Under jitter the selected interval is at least
the requested window and less than window + the permitted intersample gap.

```
d = direction_sign * (position_new - position_old)
rps = (float(d) / elapsed_ms) * 1000 / CPR
RPM = rps * 60
linear_mps = rps * pi * diameter_m
```

The interval represents past displacement, not instantaneous speed. For smooth
changes the effective delay is approximately half the selected interval; reversal
and stopping can take a full window to settle. The initial 100 ms choice is
provisional and must be evaluated on hardware before control tuning. No extra
low-pass filter, observer or Kalman filter is used.

`float` (32-bit on the target) fits the F407 single-precision FPU. Position
subtraction and normalization use checked signed64 arithmetic; subtraction
that would overflow and negation of INT64_MIN are rejected before evaluation.
The exact normalized difference remains int64 in valid results. Float conversion
can lose count-unit precision above 2^24; RPM/m/s are approximate. Finite checks
reject numeric overflow; invalid outputs contain NaN and valid=0. Consumers must
check valid/fresh before arithmetic or actuation. The offline JSON decoder emits
null for invalid RPM/m/s rather than nonstandard JSON NaN. There is no fabricated
zero for an invalid estimate. Stationary, continuous valid samples give valid zero.

| Independent reference case | Host result (float tolerance) |
|---|---|
| 140 counts /100ms, CPR 1400 | 60 RPM, tolerance0.00001RPM |
| 1400 counts /1000ms, CPR 1400 | 60 RPM, tolerance0.00001RPM |
| 1 count /100ms | ≈0.428571RPM, tolerance0.00001RPM |
| 1 count /10ms | ≈4.285714RPM, tolerance0.00001RPM |
| 60 RPM,43mm | ≈0.13508848m/s, tolerance0.0000001m/s |
| A raw−140, B raw+280 /100ms | RIGHT+60 RPM, LEFT+120RPM |

Ring storage is bounded regardless of runtime: 128 points, 2136 bytes per
estimator /4272 per pair on tested host and target ABI. Init/reset clear the
fixed context; update scans at most127 prior endpoints: O(128) bounded work,
no allocation. Get is O(1). The complete observation context is 4800 bytes on STM32 (DWARF/type size and
ELF symbol size), versus4688 bytes with the smaller fake-HAL host handles;
frame240 bytes in both. Too many fast samples can exhaust the retained history before
it spans the configured window (e.g.1ms samples,1000ms window): HISTORY_LIMIT,
invalid speed until retained history spans the window. The estimator does not
silently shorten the configured interval. Default10ms/100ms requires11 endpoints;
10ms/1000ms needs101, both fit128. No target execution-time benchmark was made.

## Lifecycle, freshness and limits

| Status (numeric) | Rule and subsequent behavior |
|---|---|
| UNINITIALIZED0 / BAD_CONFIG3 | No valid configuration; no output until successful init |
| WARMUP1 | Valid baseline/history but insufficient full window; retain history |
| VALID2 | Full window and finite result; may be stationary zero |
| BAD_SAMPLE4 | Missing sample, valid≠1, error or fault; discard history/time anchor |
| TIME_ORDER5 | Duplicate, backwards or ≥2^31ms ambiguous sample/query time; discard history |
| GAP6 | Gap >max_gap or >stale threshold; discard old history, accept current valid sample as new baseline |
| STALE7 | Get age >stale threshold; discard history/time anchor, valid0/fresh0 |
| ARITHMETIC8 | Difference/sign/float overflow; discard history, do not seed from failing sample |
| HISTORY_LIMIT9 | Ring full without window coverage; retain bounded recent history, invalid output |

After invalidation there is no bridging across the event: one fresh baseline
and a full new window are required. A bad sample is not a new baseline; a valid
post-gap sample is. Get alone cannot make an expired estimate valid again.
Timestamp arithmetic supports uint32 wrap when actual forward differences are
strictly <2^31ms; duplicates are rejected even if position is unchanged. `now`
must use the same clock and advance within that contract. Zero timestamp is valid.
Fresh means age≤threshold since last accepted endpoint, not encoder integrity:
a recent estimate can be fresh yet invalid. Error/status disambiguates it.
Timestamp/sample count refer to the newest accepted endpoint, not SWD read time.
After rejected input, diagnostics retain the last accepted timestamp and count.
Invalid results clear interval and displacement; raw diagnostics retain evidence.

The observation adapter preserves existing10ms acquisition, gap **>100ms** latch,
raw arithmetic and hardware error latches. It does not automatically clear raw
producer faults; a later explicit user-authorized reset/reinit would be required.
This is stricter than the reusable core, which can rebuild after a later valid
stream. There are no synthetic catch-up samples. TIM2 travel must be <2^31 counts
and TIM3 travel <2^15 counts between actual acquisitions. Estimator timestamp
wrap is separate from raw counter wrap, already handled by `encoder_count`.

STOP does not force measured speed to zero; coasting counts remain physical
input. A zero speed estimate alone proves neither stall nor mechanical stop.
This module implements no motion fault monitor, odometry or PI controller.

## Isolated STM32 observation bench

Profile **M7_Encoder_Speed_Observation_Bench**, version **0x00070102**, profile 1,
VM=0 only. A VM=1 macro is a compilation error, not a powered profile switch.
No movement/enable mailbox exists; the linked ELF has no `dual_motor_enable` or
`dual_motor_run` symbol. Shared driver initialization uses literal false and each
iteration disables both outputs, STBY first, then zero compares/directions.
There is no automatic movement and no new duty limit. Initial/fault states stay
disabled. Motor_disabled reports commanded state, not physical feedback.

Unchanged hardware resources: TIM2 PA0/PA1 AF1, 32bit A; TIM3 PA6/PA7 AF2,16bit B;
TI12 quadrature x4, prescaler0, PULLUP/filter0. TIM4 PD12/PD13 AF2, PSC0/ARR799,
20kHz from16MHz, CCR1/CCR2=0; PD0/1 and PD3/4 directions LOW, PD2 sharedSTBY LOW.
External STBY10k pull-down remains required. No CubeMX regeneration, new pins,
UART/SWD reassignment or production runtime modification.

### Snapshot ABI

Little-endian,240 bytes. `g_m71b_status` is live and non-atomic. Write a changed,
nonzero ID only to `g_m71b_snapshot_request`; the main loop publishes once into
`g_m71b_snapshot`. It stays frozen until a different nonzero ID. Publication sets
sequence odd, DMB, copies all fields, DMB, sets sequence even. Read matching ID
and a nonzero even sequence before/after the dump, equal throughout. No host
writer may race another snapshot request. Volatile alone is not atomicity;
int64/float/raw fields must not be interpreted from a torn live read.

| Byte offset | Field |
|---|---|
| 0,4,8,12 | version,profile_id,allow_vm,init_state |
| 16,20,24,28 | publish_seq,snapshot_id,tick_ms,motor_disabled |
| 32,36,40,44 | compare_a,compare_b,faults,poll_ms |
| 48,52,56,60 | window_ms,cpr_a,cpr_b,reserved0 |
| 64,104 | raw A RIGHT / raw B LEFT,40 bytes each, unchanged electrical convention |
| 144,192 | RIGHT/A / LEFT/B speed results,48 bytes each |

Raw-relative offsets: raw u32@0, delta i32@4, position i64@8, samples@16,
tick_ms@20, gap_ms@24, valid@28, error@32, faults@36 (remaining fields u32).
Speed-relative offsets: normalized delta_counts i64@0, rpm f32@8,
linear_mps f32@12, timestamp@16, interval@20, sample_count@24, valid@28,
fresh@32, status@36, age_ms@40, reserved0@44 (remaining fields u32).

Offline commands, safe to run without a connected board:

```sh
cd ~/Projects/graduation-thesis-wheelchair
python3 tools/m71b_speed.py inspect firmware/stm32_controller/M7_Encoder_Speed_Observation_Bench/STM32_GPIO_Register_M7_Encoder_Speed_Observation_Bench.elf
# Only after a future user-operated capture:
python3 tools/m71b_speed.py decode /path/to/frozen.bin --snapshot-id 1
make -C tests/encoder_speed test sanitize
```

For the final locally built ELF (SHA-256
`23a8e466b449cc1e0f083b5aa0740263300e200d6761a34f59f3e9ccee23c1f3`):
status `0x20000128`, snapshot `0x20000038`, request `0x20000030`.
Loadable `.bin` SHA-256
`5fa7ed41c811097c150554d04b7d476498f180a84707d85ab8a445ece4c619ba`;
text/data/bss=9848/12/6856 bytes. These symbols/hashes apply only to that ELF.
Discover addresses again after every rebuild.
Actual build hashes/symbols and regression details are in
[evidence/verification.json](evidence/M7_1B_SPEED/verification.json).

## Verification on 07/12/2026

See evidence JSON for actual per-suite output lines, retry history, hashes and
per-profile text/data/bss. All 27 suites (26 existing +encoder_speed) passed normal
and ASan/UBSan targets. Initial sandbox failures: AP LSan ptrace restriction,
voice UDP localhost permission/LSan restriction; unchanged suites passed outside
sandbox with leak checks retained. Encoder profile isolation initially lacked the
new explicit allowlist entry; adding it resolved that check, without changing
old profile expectations. Final tests include:

| Suite | Actual normal /ASan+UBSan result |
|---|---|
| New portable speed | 15468 checks PASS in each target |
| New VM-OFF fake-HAL bench | 9072 checks PASS in each target |
| Offline decoder | 8 unittest cases PASS; plus profile/source isolation and VM1 rejection |
| M7.1A calibration | 3573 VM0 +3805 mock-VM1 checks in each target;18 helper tests PASS |
| Encoder counter/adapter | 60069 +490 checks in each target |
| M6 motor | 805 checks in each target |
| M6 single integration | 795 VM0 +840 mock-VM1 checks in each target;10+8 helper tests PASS |
| M6 dual integration | 2957 VM0 +3149 mock-VM1 checks in each target;10 helper tests PASS |
| Existing protocol | 1344177 core +401532 observation checks in each target |

All suites: ap_coexist, bridge, bridge_isolation, calibration_bench, control,
demo_runtime, dual_motor_encoder, encoder_count, encoder_speed, espnow, gesture,
grant_link, hand, m6_motor, motor_encoder, mpu6050, observation_rf, prefault,
protocol, runtime, rx_commit, rx_trace, slicing, stm32_app, uart_profile, usart2,
voice_udp. Check totals above are per target, not unique tests multiplied by
normal/sanitized runs. Existing mock-VM1 tests are fake HAL only.

16 profiles were clean-built in a copied source tree and fresh CubeIDE workspace,
not in the tested working output directories. All 15 existing loadable binary
hashes match `M7_1A_CALIBRATION/verification.json`; the full ELF can differ because
of temporary DWARF compilation paths. The final new profile was rebuilt after a
review fix to uninitialized-context diagnostics. All builds: 0 errors, 0 warnings.
The new profile output only was copied into its ignored working output folder.
No old output was replaced. Working tested M7.1A ELF identities remain:

- VM-OFF `4885306f13098297d79699985fc413bb0d34a78124a2c759a7f0488ccaa097c6`.
- Powered `cde963a9d78edfc757f72179d27fa43a39380f3bc97c5fded7ca83aa17439892`.

Unrelated `.settings/language.settings.xml` remains byte-for-byte as found.
Host/build results are not hardware speed accuracy, timing or safety acceptance.

## Original M7.1C plan at M7.1B completion

**Ready for preparation/review of user-operated VM-OFF speed observation.**
Moving-speed hardware verification has not been performed; stationary C-A results
are recorded above. M7.1C must explicitly authorize
physical operations and preserve the existing source/STOP/fault/inhibit gates.

1. With VM physically disconnected, real AB initially disconnected, retain STBY
   pull-down/common ground. User verifies actual firmware identity and pin states,
   then flashes the new VM0 profile only under separate authorization. Check
   version/profile/allow_vm/init, zero CCRs and commanded disabled state against
   physical STBY/outputs. This document does not authorize VM-powered operation.
2. Capture frozen baseline, wait >100ms, capture stationary state with a new ID:
   raw samples/tick advance, gap10ms nominal, valid/fresh1, RPM/mps0, no faults,
   disabled1/compares0. Read raw sample timestamps for actual intervals; SWD
   HOTPLUG can transiently interrupt execution, so capture-gap faults are evidence,
   not automatically ignored or cleared.
3. Original proposal, now NOT PERFORMED/proposed skip per status above: use the
   previously established temporary1k-to-GND simulated quadrature method
   only after wiring verification. Test A and B independently, then together,
   each electrical direction, with frozen before/after frames. Expected raw +4
   per complete11→01→00→10→11 cycle and −4 reverse; A normalization is opposite,
   B same. These are expected results, not new observed individual edges. Slow
   manual edges produce intermittent sparse-window estimates; do not infer RPM
   accuracy from hand timing. Wait a full stationary window and verify valid0RPM.
4. After electrical/wiring checks, VM-OFF manual rotation with the real encoders
   may verify sign/count continuity if practical despite gearbox resistance.
   Keep raw counts separate from normalized results; do not recalibrate CPR from
   a brief rotation. Obtain repeatable multi-turn CPR and actual wheel dimensions
   with an external angle/turn reference before precision geometry claims.
5. M7.1C powered observation requires a separately reviewed integration/profile
   using existing explicit enable, STOP priority,≤20% duty, bounded single runs,
   existing5000ms lease, latched faults and no restart. This VM0 observer cannot
   be converted by setting VM1. Preserve source protection gate: installed3A
   fuse/switch/470µF are not proof of protection coordination or current adequacy.
   Dynamic current/sag/thermal/BMS overcurrent thresholds remain unverified.
6. For later speed validation collect both raw data and normalized estimates,
   full-window startup, stationary/reversal/coasting, actual acquisition jitter,
   invalid/gap/recovery and STOP behavior. Compare RPM against an independent
   physical/time reference (e.g. timed wheel rotations/tachometer); encoder-derived
   RPM versus its own count formula only checks internal consistency. Instrument
   timing/quantization and decide whether100ms suits subsequent PI. Do not proceed
   to PI/vehicle-level movement solely from M7.1B build/host PASS.

No powered profile was added in M7.1B; the subsequent separate M7.1C-B profile
is documented above. No PI, differential-drive motion, odometry, monitoring or new
Grant/Epoch authority is implemented here. CPR/diameter uncertainty, low-speed
quantization, window delay, float precision, target execution timing and actual
speed accuracy remain open. A RIGHT/B LEFT mounting and raw signs are inherited
from M7.1A; they do not establish ground vehicle motion. The current design keeps
the passive caster; independent measuring wheel/AS5600 remains superseded per
the approved design revision.
