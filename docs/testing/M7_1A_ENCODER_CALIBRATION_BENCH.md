# M7.1A — Hardware Evidence Audit & Conditional Checkpoint

07/12/2026 · branch `feature/demo-runtime` · previous accepted checkpoint
`a91bf3434a2f7b660902b1b94e584a5b48a686e4` (M6.4C Conditional Hardware PASS).

**M7.1A — Conditional Hardware PASS.** Isolated encoder-calibration bench,
software-bounded individual unloaded motor operation, powered motor A active
STOP, approximate CPR corroboration and mounted-wheel direction convention.
Not precision calibration, full vehicle validation or unrestricted power safety.
No new physical STM32 interaction, firmware change or M7.1B implementation in
this audit. Earlier implementation record and test plan retained verbatim below.
[Original evidence/index/manifest](evidence/M7_1A_CALIBRATION/README.md),
[offline verifier](evidence/M7_1A_CALIBRATION/verify_archive.py),
[curated observations](evidence/M7_1A_CALIBRATION/observations.json),
[current software verification](evidence/M7_1A_CALIBRATION/verification.json).

## Tested artifacts and implementation audit

| Profile | Identity / tested working ELF SHA256 |
|---|---|
| M7_Encoder_Calibration_Bench | VM0/profile1; `4885306f13098297d79699985fc413bb0d34a78124a2c759a7f0488ccaa097c6` |
| M7_Encoder_Calibration_Powered_Bench | VM1/profile2; `cde963a9d78edfc757f72179d27fa43a39380f3bc97c5fded7ca83aa17439892` |

ABI0x00070101,208-byte frozen status,20-byte mailbox; symbols input0x200001d8,
live0x20000108, frozen0x20000038, request0x20000030 for these ELFs only. Both tested
ELFs matched expected digests and were copied into an external backup before clean
builds. Working artifacts were never overwritten. Exact output paths/build commands
and ABI offsets remain in the implementation record below.
Flash logs print filenames/verification, not ELF SHA256; identity association
uses the supplied hashes, backed-up working ELFs and retained helper metadata.

Reviewed calibration C/H/main, helper and host/profile tests. No verified defect
requiring runtime changes was found; existing pending implementation is unchanged
through this audit. All13 original configuration nodes and M1–M6.4C C/H/.ioc are
unchanged. New profiles retain TIM2 A32bit/TIM3 B16bit, TIM4 PWM, shared STBY and
source gate, no BOTH commands or communication authority integration. Fresh ENABLE
plus direction,5000ms absolute lease, default100ms/max4000ms, max200permille remain.

Configured20kHz/20%/firmware decision timestamps are distinct from instrumented
PWM/duty/pulse measurements. STM32 terminates runs; host delay is not the stop
mechanism. Per-serial SWD serialization, bounded CLI and source-protection checks
remain in the helper; the raw diagnostic CLI logs do not themselves prove physical
source adequacy or the original helper invocation flags.

## Evidence inventory and findings

All36 explicitly named paths were found. Additional discovery retained two failed
flash logs. **34 directories +4 flash logs =862 original files**, including60
coherent frozen snapshots. SHA256/length/byte comparison to all originals PASS;
258 successful RAM uploads/154 RAM writes and412 host transaction timings audited.
No required file is missing, no partial helper directory found. Original
observation-only labels and stationary flags are unchanged. Approximate angles,
correction and chassis signs are supplied observations, stored as curated metadata,
not invented raw instrument data. No angle/video trace or independent angular
reference is included in these directories.

Two profile sessions are separate: VM-OFF IDs1–11/publish_seq2–22; powered IDs1–49/
seq2–98. Matching capture request ID and separate even-sequence readback protect
full208-byte reads; live multiword struct is not atomic. These are discrete
snapshots, not continuous GPIO or no-interruption proof during HOTPLUG.

| Audit/acceptance item | Actual result and scope |
|---|---|
| VM-OFF flash JKRBQI /powered flash G0EIWT | Expected filenames, download verification, software reset recorded PASS |
| VM-OFF safe boot/stationary | Profile1/VM0, disabled/zero compares, both valid/errors0; counts0 throughout retained session |
| VM-OFF duration | A_FORWARD1000ms: run133127→134127,1000/1000ms; terminal expired/disabled |
| VM-OFF active STOP |3000ms requested,198743→199263=520ms, termination STOPPED; no physical motion with VM disconnected |
| Powered safe boot | Profile2/VM1, VM disconnected per supplied account; disabled/zero outputs, valid/fault-free |
| Powered A_FORWARD100ms | Final A87/B0; logical run160182→160282=100ms, then designated stationary capture |
| Powered B_FORWARD100ms | Final A88/B121; run416370→416470=100ms; after_submit B110, later final121 |
| Powered A active STOP |1000ms requested,943071→943549=478ms, termination STOPPED; motor A rotating then stopping physically observed |
| Individual longer runs | Both motors forward/reverse up to4000ms, software expiry4000/4000ms, final state disabled/errors0 |
| Final STOP/idle | IDs48/49 positions3623/3210 stable, zero deltas, outputs disabled, all errors/faults0; final stationary flag true |

**520ms and478ms are total logical run times, not STOP processing latency.**
Active after_submit snapshots have state2/run_ended0; corresponding stop_after
has run_ended1/termination_reason2 before its run deadline. Powered A before88→
final550 is net462 counts including the before/after observation interval, not
counts proven to occur only inside478ms; B remains121. No active B STOP test is
claimed. Host CLI processes reported31.80–68.40ms, not synchronized physical STOP
response. No independent motor PWM/GPIO/pulse-duration measurement was made.

Final STOP while stationary retains the last B_REVERSE run's termination_reason3
(EXPIRED); base reason2 means STOP currently held. This is correct retained-run
metadata, not a failed active-STOP result. Final samples324569→324812 and sample
timestamps3245690→3248120 give243 samples/2430ms, average10ms. Both latest deltas0,
encoder validity1 and all fault/error fields0. Retained gap fields10ms/averages do
not bound individual sampling jitter or measure mechanical stopping latency.

## Independently calculated CPR and trial selection

`CPR = abs(final_stationary_position-before_position) * 360 / visually_observed_angle`.
All trials at200permille. Counts are independently decoded from original binary/
JSON, using the named final stationary capture, not the active after_submit value.
Angles are approximate visual observations. Decimal places below express arithmetic,
not measurement precision; a single angle value has unquantified uncertainty.

| Electrical command | Duration ms | Before→final | Net counts | Observed angle | Calculated CPR | Treatment |
|---|---:|---|---:|---|---:|---|
| A_FORWARD |1000|550→1509|+959|≈235°|≈1469.11|Retained short visual trial |
| A_FORWARD |2000|1509→3558|+2049|≈495°|≈1490.18|Excluded from parameter selection: possible manual repositioning |
| A_FORWARD |4000|3558→7464|+3906|≈990° corrected|≈1420.36|Long-trial nominal corroboration |
| A_REVERSE |4000|7464→3623|−3841|≈980°|≈1410.98|Long-trial nominal corroboration |
| B_FORWARD |1000|121→1157|+1036|≈225°|≈1657.60|Discrepant; retained, not selected |
| B_FORWARD |2000|1157→3196|+2039|≈510°|≈1439.29|Retained short visual trial |
| B_FORWARD |4000|3196→7261|+4065|≈1020°|≈1434.71|Long-trial nominal corroboration |
| B_REVERSE |4000|7261→3210|−4051|≈1015–1025°, midpoint1020°|≈1429.76|Long-trial nominal corroboration |

B_REVERSE range: `4051*360/1025≈1422.79` to `4051*360/1015≈1436.81`.
This follows only the reported angle band, **not** a statistical confidence interval.
A_FORWARD4000 was initially reported1035° (would calculate≈1358.61), then corrected
by the supplied observation to990°. Both versions are retained in correction history;
only990° is used for current calculations. No raw angle evidence is rewritten.

A2000 contamination is not treated as encoder arithmetic failure. B1000 has
substantial visual-angle estimation uncertainty or an unresolved measurement
discrepancy; its cause is not established. It is not silently discarded. Four4000ms
trials span both motors/directions and yield roughly1411–1435, about+0.78..+2.48%
relative to nominal1400; this is not a validated tolerance or precision estimate.
The planned≥3 independent observations in each direction/instrumented repeatability
campaign was **not completed**. No statistical calibration accuracy is claimed.

| Proposed operational parameter | Value / status |
|---|---|
| Motor A CPR |1400 — nominal, provisionally corroborated by hardware observations |
| Motor B CPR |1400 — nominal, provisionally corroborated by hardware observations |

Nominal origin is7 pulses/channel/motor revolution ×50 gearbox ×quadrature4.
Do not describe1400 as exactly measured CPR or replace it with an unjustified
precise fitted value. These are documented inputs for subsequent demo work;
no CPR constants or speed estimator were added to existing firmware in this task.
1400 is not a fitted value and lies below the B reverse angle-band-derived
interval above. Keeping it as a provisional nominal is not a claim of numerical
agreement within that band or a precision validation; later speed estimates
inherit the unquantified calibration uncertainty.

## Mounted-wheel mapping for subsequent integration

Motor **A=RIGHT**, **B=LEFT**, mounted on opposite chassis sides. Confirmed wheel
observations: A electrical FORWARD rotates in vehicle-backward wheel direction,
A REVERSE in vehicle-forward direction, B FORWARD in vehicle-forward direction.
Low-level electrical command meaning and raw encoder accumulation are unchanged.

| Normalization for future M7.1B/M7.2/M7.3 | A (RIGHT) | B (LEFT) |
|---|---:|---:|
| Command sign |−1|+1|
| Encoder measurement sign |−1|+1|

| Vehicle intent (derived mapping, not a ground-motion test) | A RIGHT electrical | B LEFT electrical |
|---|---|---|
| Forward |REVERSE|FORWARD|
| Backward |FORWARD|REVERSE|
| Pivot left |REVERSE|REVERSE|
| Pivot right |FORWARD|FORWARD|

Wheel-level direction convention is confirmed for the current mounting; complete
vehicle forward/backward/pivot behavior, slip/track-width/turning accuracy remain
untested on the ground. No normalization, differential drive or M7.1B code change
was made. The independent measuring-wheel/AS5600 design remains superseded.

## Diagnostics, discrepancies and unresolved observations

- Additional flash attempts `m71-vmoff-flash.x0Uce5.log` and
  `m71-powered-flash.Bb6RXU.log` report `failed to erase memory`. They are failed
  flash attempts, not PASS. Both probes report3.29V; specific erase-failure cause
  is not established. Later successful verified flashes are separately retained.
- A short pulse after_submit88→final87→next before88 is retained exactly. These
  are different observation times; a one-count change is not silently reconciled
  into one value. Cause of the small intervening changes is unverified. The short
  trial result uses its designated final87; active-STOP baseline88 is from its own
  before snapshot. Zero net movement in any interval would not prove no motion.
- B short pulse after_submit110→final121 illustrates why final stationary capture
  and coast-down accounting are necessary; no exact mechanical cause is inferred.
- Temporary motor A nonrotation after manual wheel repositioning was reported.
  Root cause remains **unresolved**, no unique raw failed-run capture was identified.
  Subsequent4000ms trials succeeded; that does not prove the earlier issue fixed.
- Stationary flags are helper-recorded human confirmations. They do not rule out
  handling or manual repositioning elsewhere in a trial. No synthetic replacement
  capture, angular trace, failed-run file or experimental measurement was created.

## Current regression/build verification

26 host suites normal+ASan/UBSan PASS on this audit run. Calibration VM0 **3573** /
fake VM1 **3805** checks, helper **18 offline tests**; all existing helper/profile
checks PASS. Counts/result lines for every invocation are in verification.json,
not copied from a prior PASS. Actual reported-check sums normal/sanitized:

| Suite | Checks normal /sanitized |
|---|---:|
| ap_coexist |2468/2468|
| bridge /bridge_isolation |69255/69255;841480/841480|
| calibration_bench |7378/7378|
| control /demo_runtime |22132/22132;141687/141687|
| dual_motor_encoder /encoder_count |6106/6106;60559/60559|
| espnow /gesture /grant_link |2210/2210;6155/6155;129883/129883|
| hand /m6_motor /motor_encoder |1878/1878;805/805;1635/1635|
| mpu6050 /observation_rf |197210/197210;254/254|
| prefault |99/245 (sanitized recipe adds variants)|
| protocol /runtime /rx_commit |1745709/1745709;52513/52513;9746/9746|
| rx_trace /slicing /stm32_app |5169/5169;3372/3372;150304/150304|
| uart_profile /usart2 /voice_udp |48/48;56080/56080;6753/6753|

The initial ap_coexist sanitizer and voice_udp sanitizer invocations hit sandbox
LeakSanitizer restrictions, voice_udp normal hit loopback denial. All three were
rerun successfully outside sandbox with **unchanged recipes**, including leak
checks; no ASan/UBSan finding or compiler warning remains. Original outcome plus
successful retry is recorded, not hidden or labeled a firmware regression.

**15/15 STM32 profiles clean-built with0errors/0warnings, exit0** in isolated
source/config/workspace. All13 non-M7 loadable images match the correct M6.4C
clean baseline; both M7 loadable images match the backed-up tested ELFs. Full
ELF hashes differ through isolated debug source/build paths, not loadable code.
Four older working non-M7 artifacts retain the already documented historical
variants, Trace_ON had no old working baseline; no such artifact was overwritten.
Actual commands, current sizes, hashes and comparisons are in verification.json;
full temporary logs at `/tmp/m71_checkpoint_zfdk7osv/`.

## Limits and readiness

Approximate visual CPR corroboration only: no independent angle reference,
precision repeated calibration, measured RPM accuracy, closed-loop speed regulation,
dynamic current/VM sag, quantitative thermal characterization, independent powered
PWM duration/GPIO waveforms or direct STOP processing latency measurement. Active
STOP evidence applies to motor A; B active STOP and fault injection are not newly
verified. Individual unloaded motor bench results are not full vehicle motion,
full communication-authorized integration or production-grade safety certification.
Source protection, physical power-cut requirement and existing limits remain;
software timeout is not protection against MCU hang/power-stage failure.

M7.1A can close in this **Conditional Hardware PASS** scope. Next planned:
**M7.1B — Encoder Speed Estimation**, using nominal1400 A/B and documented wheel
sign convention, with RPM/sampling validation and unresolved observations retained.
No M7.1B implementation here. Repeated precision calibration and investigation of
any recurring nonrotation remain open; successful later trials do not erase them.

---

## Implementation-phase record — historical, before hardware verification

The following implementation/build notes and NOT RUN test plan describe the earlier
implementation task. Their ELF identities, technical interfaces and original limits
are preserved; current hardware scope/results and audit regression are above.

# M7.1A — Encoder Calibration Bench

07/12/2026 · baseline `a91bf3434a2f7b660902b1b94e584a5b48a686e4`.
**CODE / HOST / BUILD VERIFIED — HARDWARE NOT RUN.** No flash/reset/target access,
powered tests, measured CPR, speed/PI/odometry or commit/push in this task.
[M6.4C](M6_4C_DUAL_MOTOR_ENCODER_POWERED.md),
[current design](../architecture/SYSTEM_ARCHITECTURE.md),
[power/BOM](../hardware/CURRENT_HARDWARE_BOM.md).

## Implementation and isolation

Dedicated profiles:

| Profile | Defines / purpose |
|---|---|
| M7_Encoder_Calibration_Bench | M7_BENCH_ALLOW_VM=0, M7_PROFILE_ID=1; default VM-OFF |
| M7_Encoder_Calibration_Powered_Bench | M7_BENCH_ALLOW_VM=1, M7_PROFILE_ID=2; separate later powered artifact |

Both define `STM32_M7_CALIBRATION_BENCH=1`; header defaults VM0/profile1 and
rejects mismatched identity/permission. VM1 availability is not hardware authorization.
Existing configurations and C/H/.ioc remain unchanged; no communication runtime.

New source `firmware/stm32_controller/M7CalibrationBench/`:
`Inc/calibration_bench.h`, `Src/calibration_bench.c`, `Src/calibration_main.c`.
Reuses unchanged `M6DualBench/Src/dual_hw.c` (single TIM4 owner/shared STBY/TIM3),
`M6EncoderBench/Src/{stm32_encoder.c,encoder_count.c}`, original TIM HAL Vendor,
M6 state/reason enums and encoder status types. Old M6 app/main are excluded.
New application owns calibration command/deadline state; it does not stretch the
old M6 FSM's fixed100ms pulses or patch its state from outside.

Other changes: `.cproject`, STM32 `.gitignore`, resource-sharing allowlists in
`tests/{m6_motor,encoder_count,dual_motor_encoder}/check_profile.py`,
`tools/m71_calibration.py`, `tests/calibration_bench/{Makefile,check_profile.py,
test_calibration.c,test_helper.py}`, this document, PROJECT_STATUS.md and the
README/roadmap progress links.
Host tests reuse the old dual fake HAL header, not target hardware.

## Wiring and configuration — no new GPIO

| Function | Existing MCU net |
|---|---|
| AIN1/AIN2 /PWMA | PD0/PD1 /PD12 AF2 TIM4_CH1 |
| BIN1/BIN2 /PWMB | PD3/PD4 /PD13 AF2 TIM4_CH2 |
| Shared STBY | PD2, retain external10kΩ pull-down |
| Encoder A C1/C2 | PA0/PA1 AF1 TIM2,32bit |
| Encoder B C1/C2 | PA6/PA7 AF2 TIM3,16bit |
| Logic/encoder /motor supply | 3.3V /nominal5V VM, common GND, separate logic supply |

No wiring change required from the final M6.4C dual-real setup. Numeric board
header positions are not inferred. Encoder output topology remains unverified;
do not substitute5V signals. Keep provisional PULLUP/filter0 and existing TI12/x4.
CubeF4 V1.28.3/HAL1.8.5 and actual MCU STM32F407VET6 checked in repo.

HSI/HCLK/APB1=16MHz, unchanged. TIM4 PSC0/ARR799 gives
`16000000/((0+1)*(799+1))=20000Hz`. CCR=`floor(800*duty_permille/1000)`;
default/max200 gives160/800=20%. Minimum2 gives CCR1 (1.25permille effective);
1permille is rejected because it truncates to CCR0. These are configured values,
not measured waveforms. Inactive channel directions LOW/CCR0; shared STBY cannot
independently put a single channel into standby. VM0 never raises STBY.

## Authorization, termination and counter semantics

- Boot/reset: held STOP1, request0, default duration100ms/duty200; both disabled.
- ENABLE is logical arm only, no PWM or STBY release. Original M6 window is5000ms
  while armed; M7 uses the same5000ms constant as an **absolute lease across arm
  and run**. It is not renewed by commands/capture and is stricter than the old
  arm-only window followed by a separate100ms pulse.
- Run duration accepts integer1..4000ms, default100. Entire duration must fit the
  remaining5000ms lease when firmware accepts it. Maximum4s deliberately leaves
  host submission margin; it is not a validated safe continuous-load duration.
- Duty accepts integer2..200, default/max200. Negative SWD uint32 encodings,
  zero, malformed binding, out-of-range duty/duration and BOTH8..11 fail closed.
- IDs: ENABLE1, STOP2, DISABLE3, A_FORWARD4, A_REVERSE5, B_FORWARD6, B_REVERSE7.
  CAPTURE uses the independent diagnostic request word, with no movement authority.
- Exactly one motor per run. Each needs a fresh ENABLE followed by a fresh
  direction. No implicit continuous operation/repeat/reversal/restart.
- Request=`sequence<<8|command`, monotonically increasing24bit, no sequence wrap.
  Fresh invalid requests are consumed/disarm. A changed stale word disarms;
  an unchanged held word is ignored and never refreshes/restarts. Identical SWD
  writes cannot be distinguished from an unchanged mailbox, but cannot restart it.
- STOP level, STOP/DISABLE command, invalid motor state and deadlines precede
  movement; encoder faults sampled before authorization disable both and latch.
  STOP works with stale sequence/faults and requires no ENABLE/source flag.
- Disable uses unchanged STBY-first driver procedure, then CCR1/2 and directions
  zero. `run_end_ms` and `termination_reason` latch the first run termination;
  later STOP cleanup does not rewrite it. New runs replace last-run metadata.
- Start/end are firmware decision ticks at logical output transitions, not
  instrumented gate/motor timestamps. End includes scheduling delay if loop late.
  Unsigned elapsed subtraction handles uint32 tick wrap for these short bounds;
  exposed deadlines themselves wrap modulo2^32.
- Acquisition every elapsed≥10ms, no catch-up burst; gap>100ms and arithmetic/
  hardware faults latch. Signed int64 positions persist across ENABLE/runs/STOP,
  including coast-down/idle counts; reset only at initialization, not each run.
- Absolute travel between samples must be<2^31 A/<32768 B. Exact half-range and
  signed position overflow reject/latch. Endpoints cannot detect hidden full wraps.

One main-loop owner, no allocation/RTOS. Software deadlines and host locks do
not protect against MCU hang, debugger halt or a power-stage fault. Physical VM
power-cut must remain reachable; no software-only independent safety claim.

## Mailbox and frozen status ABI

Version **0x00070101**, status **208bytes**. Old M6 helpers/ABI must reject it.
Input20bytes at offsets0 stop,4 request,8 duration_ms,12 duty_permille,16 binding.
Single producer order: binding0 → duration/duty → binding=next direction request
→ request written LAST. Parameters prepared before ENABLE in the helper. Firmware
checks binding/request again and latches parameters; metadata changes cannot
extend an accepted run. Do not edit these fields from multiple debuggers.

Status prefix0..151 uses the [M6.4A field layout](M6_4A_DUAL_MOTOR_ENCODER_BENCH.md),
but new version/full size: raw/delta/position, samples/timestamps/gaps/valid/error/
fault for each encoder, enable/running/PWM, seq/ACK, state/reason and diagnostics.

| Offset | uint32 unless noted |
|---|---|
| 152 /156 | active_motor (0inactive/1A/2B) /requested_motor (last accepted run) |
| 160 /164 /168 | requested_direction i32 /requested_duty /duration_ms |
| 172 /176 /180 | run_start_ms /run_end_ms /run_deadline_ms |
| 184 | enable_deadline_ms |
| 188 /192 /196 | run_started /run_ended /run_sequence |
| 200 /204 | termination_reason /command_result |

Start/end valid flags distinguish timestamp0 after wrap from no run/end. Requested
metadata survives STOP, active_motor becomes0. command_result0accepted/1rejected/
2stale/3STOP-held/4deadline/5fault; base reason remains M6 enum0OK/1boot/2stopped/
3expired/4invalid/5not-enabled/6hardware-error. Encoder/global fault bits unchanged.

Publication sequence remains at **offset148** and guards the **entire208bytes**:
odd→DMB→all fields including int64/suffix→DMB→even. Separate readback at+148 must
equal the frozen even sequence and requested ID must match. Frozen data stays
until next distinct nonzero capture ID; live struct is not atomic. A/B reads are
not simultaneous physical edge latches. One helper/snapshot writer only.

Current symbols (same in both ELFs, resolve again after any rebuild): input
`0x200001d8`/20, live `0x20000108`/208, snapshot `0x20000038`/208,
snapshot_request `0x20000030`/4. Do not use old M6 status length/addresses.

## Helper: asynchronous bounded submission and serialized STOP

Only `inspect`/`calculate` are offline. All other commands below are **future
user-operated steps**, not executed hardware evidence. Set a verified ST-LINK
serial, close other debug sessions/CubeProgrammer, keep physical cutoff reachable.
All M7 helper actions take a nonblocking per-user/per-serial `flock`, held only
for transactions, not the movement duration. Noncooperating IDE/CLI tools are not
locked: do not run them concurrently. Busy STOP exits without competing access;
if urgent, cut VM instead of launching an uncontrolled second SWD process.

Movement action prepares metadata, captures `before`, sends fresh ENABLE and
one direction, captures `after_submit`, then **returns without a run-length sleep**.
No normal automatic STOP on return: STM32 owns termination. Exceptions attempt
held STOP cleanup only after known ABI validation; never repeat a motion.
`after_submit` may be active or already expired; it is not final stationary
calibration evidence. Later capture after physical coast-down is mandatory.

Old M6.4C before/after tick spans were approximately0.65–0.69s for helper operations,
not STOP latency bounds. Current hardware STOP transaction latency is **unmeasured**.
Each new CLI process has3s timeout and logs elapsed wall time to
`transaction_latency.jsonl`; that is not a3s physical STOP guarantee. SWD cannot
reliably be assumed to stop a100ms pulse while active. Separate STOP can be sent
after launch releases its lock, while an adequately long bounded run is active;
confirm this in staged VM-OFF/powered testing. Firmware deadline works if host
exits; physical power cut covers conditions outside software control.

Offline discovery/build preparation:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/m71_calibration.py inspect --profile off
python3 tools/m71_calibration.py inspect --profile powered
```

Standalone VM-OFF examples; replace the serial placeholder before future use:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/m71_calibration.py boot --profile off --sn YOUR_VERIFIED_STLINK_SERIAL
```

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/m71_calibration.py capture --profile off --sn YOUR_VERIFIED_STLINK_SERIAL --label start --stationary-confirmed
```

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/m71_calibration.py A_FORWARD --profile off --sn YOUR_VERIFIED_STLINK_SERIAL --duration-ms 100 --duty-permille 200 --stationary-confirmed
```

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/m71_calibration.py stop --profile off --sn YOUR_VERIFIED_STLINK_SERIAL
```

Repeat explicitly with A_REVERSE/B_FORWARD/B_REVERSE after each run ends and wheel
is stationary. No BOTH action. Standalone `enable` exists for diagnostics, but
ordinary movement action already sends its own ENABLE and requires disabled
state first; use STOP before another fresh authorization if still armed.

After separate hardware review and staged acceptance, powered commands use
`--profile powered --source-protection-confirmed` plus stationary confirmation.
The flag retains the existing dual source/driver/protection gate; it is an
attestation, not measured adequacy. No powered hardware operation in this task.
STOP/capture do not require this flag or movement authority.

## Staged hardware procedure — NOT RUN

1. All power off. Inspect existing pin/header wiring, common GND, external STBY
   pull-down,3A fuse/main switch/bulk470µF/16V, LM2596 and source assessment.
   Existing protections do not prove dynamic source, fuse coordination or stall
   adequacy. Secure unloaded wheels lifted; no prolonged stall. Keep VM rời.
2. User flashes exact **VM-OFF** ELF only after review, with VM physically
   disconnected. Real encoder inputs use established3.3V-compatible wiring.
3. Observe boot/profile1/allow_vm0/ABI70101, STOP1/request0, disabled/CCR0,
   both valid and errors0. Capture stationary start; check expected safe physical
   STBY/PWM levels using a meter. Firmware state is not physical feedback.
4. VM still disconnected: run each single direction at100ms; verify only selected
   direction pins/PWM logic, inactive channel LOW/CCR0, STBY LOW, deadline expiry,
   no repeat. Exercise STOP during longer simulated runs before any powered step.
5. With source/wiring conditions checked and a separate powered hardware review,
   flash powered artifact with VM rời, redo boot/idle checks, connect VM under
   controlled conditions and first try100ms at≤200permille. Check real selected
   motor direction, passive channel and automatic disable/outputs zero afterward.
6. **Active STOP test:** initially use short verified pulses. If100ms expires
   before host STOP can arrive, record NOT VERIFIED; do not call it active STOP.
   After checking the source and shorter-run behavior, increase in small steps
   (e.g.250/500/1000ms) only as physically justified. Select a bounded duration
   long enough for the actual measured helper transaction time, never>4000ms.
   Observe `after_submit` state2/run_ended0, issue separate `stop` immediately once
   launch returns, physically observe movement→stop. Require final run_ended1,
   termination_reason2/STOPPED and wrap-aware elapsed
   `((run_end_ms-run_start_ms)&0xffffffff)<duration_ms`, zero outputs,
   no restart. If termination_reason3/EXPIRED, active STOP was not demonstrated.
   Record operator/transaction/video timing; not a precise stop-latency measurement.
   If lock busy/CLI fails/unexpected motion, physical cutoff; no parallel debug
   workaround or auto retry. Do not use a debugger halt as the STOP mechanism.
7. Only after active STOP/source checks, gradually extend duration for measurement,
   possibly1500/2000/4000ms if physical conditions support it. Software4s bound
   is not continuous-load qualification. Do not bypass the unchanged5s enable
   lease; rejected requests need a new explicit authorization, not retries.
8. Motor A forward: mark wheel relative to a fixed reference, capture stationary
   start, observe actual revolutions through powered motion **and coast-down**,
   wait until stopped, capture stationary end. Keep both positions unreset.
9. Repeat A reverse with its own start/end/observations, accounting for backlash.
10. Repeat B forward independently.
11. Repeat B reverse independently. At least **three observations per direction
    per motor** (≥12 trials), preferably multiple wheel revolutions each. Several
    explicit bounded same-direction runs may share one stationary start/end pair;
    no reset/reflash or mixed-direction interval. Hold STOP between runs.
12. Final explicit STOP, verify disabled/CCR0 and physical stopped state, then
    main VM power cut, wait for discharge before rewiring, finally logic power off.

Coast-down can produce counts after run_end: keep acquisition active. End capture
must follow actual rest, not just firmware expiry. If not at the reference mark,
measure fractional turn with visible angle/reference/video; count full turns and
the actual final fraction relative to the start. Do not round to an integer or
derive turns from1400CPR. `7*50*4=1400` and≈43mm are theoretical/nominal, not measured.
If wheel changes direction or counts cancel, investigate; zero net counts do not
prove no physical motion. Direction convention remains electrical, not chassis.

Capture end (future user operation) and retain the returned evidence folder:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/m71_calibration.py capture --profile powered --sn YOUR_VERIFIED_STLINK_SERIAL --label end --stationary-confirmed
```

Offline calculation, replacing paths and numeric observations with actual values:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/m71_calibration.py calculate --before /tmp/ACTUAL_START/start.json --after /tmp/ACTUAL_END/end.json --motor A --revolutions ACTUAL_MEASURED_TURNS --uncertainty-revolutions ACTUAL_UNCERTAINTY --same-session-confirmed --observed-direction forward --note 'reference mark/video and source observations'
```

Formula: `abs(position_after-position_before)/measured_wheel_revolutions`.
Positive finite revolution input required; fractional values accepted. Decimal
arithmetic avoids lossy int64 conversion. Snapshots must match binary/ABI/hash/
profile, have forward samples/time, and be disabled with explicit human stationary
confirmation. Session confirmation is required because files alone cannot prove
absence of reset/reflash. Missing uncertainty is recorded null, never assumed0.
`measurement.json` separates firmware counts/file hashes from human revolutions,
direction/uncertainty/notes. No automatic calibrated constant or hardware PASS.

For every trial record motor, direction, before/after positions, signed count
difference, actual full+fractional revolutions, CPR, uncertainty, video/reference,
ELF/hash/session, duration/duty/start/end/termination, source/motor observations.
Compare repetitions/both directions before selecting any calibration value; do
not invent measurements or overwrite firmware with a nominal CPR.

## Current build and host verification

New ELF paths, relative to repository root:

```text
firmware/stm32_controller/M7_Encoder_Calibration_Bench/STM32_GPIO_Register_M7_Encoder_Calibration_Bench.elf
firmware/stm32_controller/M7_Encoder_Calibration_Powered_Bench/STM32_GPIO_Register_M7_Encoder_Calibration_Powered_Bench.elf
```

VM0 SHA256 `4885306f13098297d79699985fc413bb0d34a78124a2c759a7f0488ccaa097c6`,
text/data/bss8908/12/2520. Powered SHA256
`cde963a9d78edfc757f72179d27fa43a39380f3bc97c5fded7ca83aa17439892`,8904/12/2520.
All **15** STM32 configurations clean-built **0errors/0warnings**, exit0, in
isolated source/config/workspace with CubeIDE2.2.0/GNU14.3.Rel1. Only two new
profile output directories were copied to ignored working locations; old source,
IDE metadata and working ELFs preserved. All13 old loadable images match the
M6.4C clean-build hashes in its `verification.json`. Eight recent working images
also match; four older working artifacts remain their previously documented
variants, Trace_ON lacked an old working ELF. No new regression inferred from them.

Actual command uses the isolated source tree and repeats `-cleanBuild` for each
name in `.cproject`; logs/commands/results in `/tmp/m71a_verify_ur6kddes/`.
For a later user rebuild of just the new profiles (may update IDE metadata and
change full ELF hashes through debug paths; rediscover symbols/hash afterward):

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
work=$(mktemp -d /tmp/m71-user-build.XXXXXX)
/opt/st/stm32cubeide_2.2.0/headless-build.sh -configuration "$work/config" -data "$work/workspace" -import "$PWD/firmware/stm32_controller" -cleanBuild STM32_GPIO_Register/M7_Encoder_Calibration_Bench -cleanBuild STM32_GPIO_Register/M7_Encoder_Calibration_Powered_Bench > "$work/build.log" 2>&1
tail -n 12 "$work/build.log"
python3 tools/m71_calibration.py inspect --profile off
python3 tools/m71_calibration.py inspect --profile powered
```

**26 host suites normal+ASan/UBSan PASS**. New calibration VM0 **3573** /fake VM1
**3805** checks per run; **18 helper offline tests**, including lock contention,
bounded CLI timeout, source gate before access, active return/no host sleep,
frozen consistency, CPR/fractional/reject/coast-down/session evidence. New firmware
coverage: safe boot, all single commands, BOTH/params/binding/stale rejection,
STOP/deadline/enable-expiry priority, faults/no restart, independent32/16bit wrap,
overflow/half range, timestamps across wrap, frozen extended fields.

Actual recipe: `make -C tests/<suite> test`, `make -C tests/<suite> sanitize`.
Old suite reported checks normal/sanitized (summed across suite outputs, not
distinct unique assertions):

| Suite | Normal /sanitized |
|---|---:|
| ap_coexist | 2468/2468 |
| bridge /bridge_isolation | 69255/69255;841480/841480 |
| control /demo_runtime | 22132/22132;141687/141687 |
| dual_motor_encoder /encoder_count | 6106/6106;60559/60559 |
| espnow /gesture /grant_link | 2210/2210;6155/6155;129883/129883 |
| hand /m6_motor /motor_encoder | 1878/1878;805/805;1635/1635 |
| mpu6050 /observation_rf | 197210/197210;254/254 |
| prefault | 99/245 (sanitize recipe adds variants) |
| protocol /runtime /rx_commit | 1745709/1745709;52513/52513;9746/9746 |
| rx_trace /slicing /stm32_app | 5169/5169;3372/3372;150304/150304 |
| uart_profile /usart2 /voice_udp | 48/48;56080/56080;6753/6753 |

Existing helpers10 dual +10/8 integrated tests and profile checkers PASS. Initial
ap_coexist sanitizer/voice_udp sanitizer hit sandbox LeakSanitizer restrictions,
voice_udp normal loopback denied; rerun the same recipes outside sandbox PASS,
including leak checks. No firmware fixes/test bypass; original logs retained.
No ASan/UBSan findings. Final helper-only rerun18 PASS after report-field refinement.

## Remaining limits / next step

No M7 firmware flashed, no hardware PASS/calibrated CPR/RPM or measured active
STOP response. Encoder topology, final source/thermal/continuous-load adequacy,
fuse coordination and exact motor PWM/duration still open. Physical cutoff is
mandatory for future tests. Ready for **review and VM-disabled verification**;
keep VM disconnected until that stage and later powered review are complete.
M7.1 speed estimation, PI, differential drive/odometry and full runtime integration
remain later work. No commit or push requested/performed.
