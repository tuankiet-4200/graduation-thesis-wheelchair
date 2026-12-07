# M7.1 — Final audit and Conditional Hardware PASS checkpoint

08/12/2026 · Branch `feature/demo-runtime` · starting HEAD
`08074c24169aeff5c94ed966697debe69db75fd9`.

**M7.1 Conditional Hardware PASS**, limited to individual unloaded motor/encoder
bench functionality, approximate nominal calibration and encoder-derived speed
observations. M7.1A remains its accepted conditional checkpoint; M7.1B is
CODE/HOST/BUILD VERIFIED; M7.1C-A stationary VM-OFF observation PASS; M7.1C-B
powered single-wheel-at-a-time observations and final STOP/stationary audit PASS
within the qualifications below. Independent quantitative RPM accuracy, PI,
simultaneous loaded operation and vehicle ground motion are not established.

This checkpoint performed offline preservation/verification, host regression,
isolated builds and Git review only. No hardware connection, SWD acquisition,
flash/reset/halt or powered command was executed. Firmware source/configuration
bytes at audit entry were preserved; no estimator/motor/pin/timer/PWM behavior or
M7.2 implementation was added. Demo-first, optimize later remains the strategy.

## Evidence preservation and audit

[Archive/index/verifier](evidence/M7_1_FINAL/README.md),
[original-file manifest](evidence/M7_1_FINAL/manifest.json),
[derived results](evidence/M7_1_FINAL/results.json),
[operator reports/limitations](evidence/M7_1_FINAL/observations.json),
[software verification](evidence/M7_1_FINAL/verification.json).

- 46 acquisition directories and one powered flash log: **1474 original files**,
  3,163,475 original bytes, embedded losslessly as UTF-8 or hex. All SHA-256,
  sizes and directory provenance verified against available `/tmp` originals;
  sources were not changed or deleted. Includes ambiguous/excluded attempts,
  complete traces and empty/incomplete acquisition.
- **85 frozen snapshots** match their binary/JSON representations, ABI70103,
  profile3/allow_vm1, capture IDs and equal nonzero even publication sequences
  before/inside/after upload. 496 original CLI uploads and193 RAM writes were
  audited as saved evidence; these numbers do not represent operations by this
  audit. Command metadata binding, ENABLE/run order, sequence and acknowledgement
  match the source implementation. All accepted trials have coherent complete
  traces, correct generation/run identity, capacity232 and dropped0.
- 13 complete trace files are available:12 accepted trials plus one ambiguous
  generation2 attempt. A separate empty/incomplete trace is retained and not PASS.
  Actual endpoint arithmetic was checked against2400 matching recorded position
  pairs in addition to formula/unit checks; neither is an independent RPM reference.
- Existing C-A archive retains nine originals and its offline verifier. Original
  `/tmp/m71c_stationary_XkxSnR` and `/tmp/m71c-vmoff-flash.gKDD0h.log` are no longer
  available; their prior byte/hash-preserved repository copies remain verified.
  This is a missing temporary source, not lost stationary evidence. No prior
  historical M7.1A/B/C verification manifest was overwritten.
- Initial powered boot/stationary data are retained. Approximate static STBY/PWM/
  direction0V, logic3.3V and VM5V are operator-reported acceptable checks, not
  instrument logs with precise numerical values. CLI flash verification identifies
  the supplied file; live ABI/file hashes do not constitute independent MCU flash
  cryptographic readback.

## Accepted12-trial matrix

All rows use200permille and individual motor commands. Net counts include the
recorded coast interval; actual duration is the firmware RUNNING interval.
Every accepted final snapshot is disabled, enabled/running/compares0, both wheels
valid/fresh zero speed and no motor/encoder/bench fault. Inactive wheel position
is unchanged throughout each trace. Trace completeness1, dropped0 throughout.

| Session /command | Requested /actual ms | Net raw counts | Trace generation /run seq | Records | Termination | Sustained valid-zero ms after termination |
|---|---:|---:|---|---:|---:|---:|
| S1 /A_FORWARD | 100 /100 | +93 | 3 /6 | 31 | 3 | 220 |
| S1 /A_REVERSE | 100 /100 | -85 | 4 /8 | 31 | 3 | 220 |
| S1 /B_FORWARD | 100 /100 | +124 | 5 /10 | 31 | 3 | 240 |
| S1 /B_REVERSE | 100 /100 | -128 | 6 /12 | 31 | 3 | 220 |
| S1 /A_FORWARD | 500 /500 | +486 | 7 /14 | 51 | 3 | 260 |
| S1 /B_FORWARD | 500 /500 | +536 | 8 /16 | 51 | 3 | 280 |
| S3 /A_FORWARD | 4000 /4000 | +3817 | 1 /2 | 226 | 3 | 240 |
| S3 /A_REVERSE | 4000 /4000 | -3733 | 2 /4 | 226 | 3 | 240 |
| S3 /B_FORWARD | 4000 /4000 | +4058 | 3 /6 | 226 | 3 | 240 |
| S3 /B_REVERSE | 4000 /4000 | -4034 | 4 /8 | 226 | 3 | 240 |
| S3 /A_FORWARD | 3000 /830 | +784 | 5 /10 | 68 | 2 | 280 |
| S3 /B_FORWARD | 3000 /819 | +849 | 6 /12 | 67 | 2 | 260 |

Termination3 = deadline expiry;2 = STOP. Sustained valid zero is the first recorded
post-termination sample after which all remaining selected-wheel observations are
valid/fresh zero. It is not independently measured mechanical stopping time or
STOP processing latency. Both counters and estimators continue after termination;
no command-based zeroing or reactivation is observed in the recorded tail.

Short pulses: +93/−85/+124/−128 counts verified. B_REVERSE crosses TIM3 wrap and
ends raw65532 with accumulated position−4. Medium window200–480ms inclusive has15
RUNNING valid/fresh records each: A mean−40.742856RPM (magnitude40.742856),
B+42.942857RPM. All source directory associations are in results.json, scoped by
session; sequence/generation are not globally unique across initialization.

### Long-run statistics

Only the accepted A_FORWARD4000 trial is included. Window500–3500ms relative to
START, inclusive,151 RUNNING valid/fresh records per trial. Population standard
deviation; CV=100×population_std/abs(mean). Overlapping100ms estimator windows are
correlated; these are descriptive encoder-derived statistics, not physical accuracy.

| Command | Signed mean RPM | Population std RPM | CV % | Net counts |
|---|---:|---:|---:|---:|
| A_FORWARD | -40.842004 | 0.278117 | 0.680959 | +3817 |
| A_REVERSE | +39.982025 | 0.343810 | 0.859912 | -3733 |
| B_FORWARD | +43.146641 | 0.206625 | 0.478890 | +4058 |
| B_REVERSE | -42.899716 | 0.169106 | 0.394190 | -4034 |

All four: requested/actual4000ms, termination3,226 records/capacity232, complete1,
dropped0, sustained valid zero240ms after termination, inactive wheel unchanged,
no faults. The approximate40–45RPM planning estimate was not used as an acceptance
band or an independent reference.

### Active STOP and final stationary

| Field | Motor A | Motor B |
|---|---:|---:|
| Generation /run sequence | 5 /10 | 6 /12 |
| Requested /actual RUNNING ms | 3000 /830 | 3000 /819 |
| Before deadline, ms | 2170 | 2181 |
| Last recorded RUNNING RPM | −40.285713 | +42.857143 |
| Selected position before→final | 84→868 | 24→873 |
| Inactive position unchanged | B24 | A868 |
| Recorded position at termination | 808 | 798 |
| Net post-termination counts | +60 | +75 |
| Sustained valid-zero delay, ms | 280 | 260 |
| Trace records | 68 | 67 |

Both had a coherent RUNNING observation before the STOP write; actual STOP
termination2 preceded the deadline. Both compares and active motor are zero at
termination and every later recorded observation. Encoder/speed updates continue,
including coast counts, with complete1/dropped0/no faults and no recorded restart.
830/819ms are total run durations;280/260ms are estimator zero-settling observations.
None of these numbers measures STOP processing latency.

Final STOP capture tick1301369ms; final stationary snapshots1306515 and1309411ms.
Both retain A868/B873, valid/fresh zero RPM/mps, disabled outputs/compares0, no
faults and continued sampling. Capture-tick difference2896ms; raw sample timestamp
difference2900ms with290 new samples on both channels. This distinction reflects
snapshot ages, not a sample-period change. **Final STOP and Stationary PASS**.
The helper asserted the independent STOP bit; last request acknowledgement3078
(B_FORWARD, sequence12) correctly remains unchanged. No new STOP opcode ACK or
sequence increment is invented.

## Excluded, ambiguous and session evidence

- `m71c_A_FORWARD__0_6ij9x`: first100ms accidental trial, final observed net0.
  Its on-target trace was overwritten before download. After-run zero alone does
  not prove stationary VM-OFF behavior during that run.
- `m71c_A_FORWARD_tq0o3z4e` plus `m71c_trace_4jxsbs4s`: second accidental trial,
  generation2/seq4, raw A0→94. This accounts numerically for A94 before the accepted
  A_FORWARD100 trial. The operator reported VM unintentionally off in both
  attempts; the actual94-count observation conflicts with a stationary assumption.
  Physical cause/VM condition cannot be resolved from available evidence; retained
  as ambiguous and excluded from acceptance statistics, not VM-OFF stationary PASS.
- `m71c_A_FORWARD_qlram7fb` is the unique extra A_FORWARD4000 attempt, matching the
  reported tape-interference exclusion. Its four RUNNING observations are retained,
  but no complete terminal trace/final capture is available. Tape interference is
  reported, not independently proven by logs. Do not substitute it for the accepted
  `m71c_A_FORWARD_wmbvp7uh` /`m71c_trace_0drkoa7l` trial.
- `m71c_trace_jrhfhp31` contains only a valid ABI header with generation0/count0/
  complete0 and no trace payload. It is an empty/incomplete acquisition, not a
  successful complete run trace.
- Provenance sessions: S1=initial boot/ambiguous attempts/accepted short and medium
  runs (generations1..8); S2=excluded4000 attempt (before tick58321/seq0, start59915/
  gen1); S3=accepted long/STOP/final series (before tick81849/seq0, start83527/gen1,
  then generations1..6). Relative to the preceding medium run, S2 tick/sequence/
  position reset; relative to S2, S3 again starts at seq0/gen0/position0. These
  establish two initialization boundaries across the saved groups. Reset or other
  initialization causes have not been established; do not merge identically numbered
  generations/commands across sessions.
- Some post-termination traces contain small opposite count steps (1–2counts per
  recorded transition, up to3counts across adjacent opposite steps) and brief opposite-sign speeds up to1.285714RPM. Examples:
  A active STOP870→868→867→868 before final868; B active STOP874→873 before final873.
  All are retained in results.json. They occur after outputs disable and are not
  evidence of commanded reactivation. No backlash/noise/mechanical cause is asserted.
  Net coast counts and valid-zero settling include these observations.
- Phone video was reported for the accepted A_FORWARD4000 trial, motion roughly
  at video2.0–6.5s. No reliable independent revolution/frame count was obtained;
  no video file exists among supplied evidence, so none is claimed archived.

## Source-confirmed configuration and scope

A RIGHT, B LEFT; raw electrical signs unchanged; vehicle measurement signs A−1,
B+1 applied once. Nominal1400CPR each, nominal43mm diameter, acquisition10ms,
estimator100ms, recorder20ms, duty cap200permille. Existing source code, timer/
pin mapping and runtime behavior are unchanged by this audit.

Derived vehicle mapping: forward=A_REVERSE+B_FORWARD; backward=A_FORWARD+B_REVERSE;
pivot-left=BOTH_NN; pivot-right=BOTH_PP. These are future vehicle conventions,
not simultaneous M7.1C tests. The powered speed bench accepts individual motors
and rejects BOTH. No closed-loop/loaded simultaneous or ground-motion test here.

## Regression and isolated builds,08/12/2026

Actual matrix discovered:28 host suites,17 STM32 profiles. All normal and ASan/UBSan
targets PASS. AP and voice sanitizer initially hit sandbox LSan/ptrace restrictions;
voice normal needed localhost sockets. Unchanged targets passed outside sandbox,
with their leak-check settings retained. No hardware was used. Table counts sum
printed executed C check counters per target, not distinct test cases; Python
helper cases are recorded separately in verification.json.

| Host suite | Normal checks | ASan/UBSan checks |
|---|---:|---:|
| ap_coexist | 2468 | 2468 |
| bridge | 69255 | 69255 |
| bridge_isolation | 841480 | 841480 |
| calibration_bench | 7378 | 7378 |
| control | 22132 | 22132 |
| demo_runtime | 141687 | 141687 |
| dual_motor_encoder | 6106 | 6106 |
| encoder_count | 60559 | 60559 |
| encoder_speed | 24540 | 24540 |
| espnow | 2210 | 2210 |
| gesture | 6155 | 6155 |
| grant_link | 129883 | 129883 |
| hand | 1878 | 1878 |
| m6_motor | 805 | 805 |
| motor_encoder | 1635 | 1635 |
| mpu6050 | 197210 | 197210 |
| observation_rf | 254 | 254 |
| powered_speed | 5198 | 5198 |
| prefault | 99 | 245 |
| protocol | 1745709 | 1745709 |
| runtime | 52513 | 52513 |
| rx_commit | 9746 | 9746 |
| rx_trace | 5169 | 5169 |
| slicing | 3372 | 3372 |
| stm32_app | 150304 | 150304 |
| uart_profile | 48 | 48 |
| usart2 | 56080 | 56080 |
| voice_udp | 6753 | 6753 |

New speed core15468 +VM-OFF bench9072 checks; powered bench5198 checks per target,
plus8 speed decoder and15 powered helper cases; calibration3573/3805 +18 helper
cases retained. Prefault sanitizer has additional variants, hence99 vs245 printed
checks. No artificial global unique-test total is claimed.

| STM32 profile | Build | text/data/bss bytes |
|---|---|---|
| Debug | PASS,0 errors/0 warnings | 67480/1048/10376 |
| Demo_Comm | PASS,0 errors/0 warnings | 29708/16/9368 |
| M6_Dual_Motor_Encoder_Bench | PASS,0 errors/0 warnings | 8340/12/2336 |
| M6_Dual_Motor_Encoder_Powered_Bench | PASS,0 errors/0 warnings | 8340/12/2336 |
| M6_Encoder_Bench | PASS,0 errors/0 warnings | 6720/12/1928 |
| M6_Motor_Bench | PASS,0 errors/0 warnings | 6032/12/1708 |
| M6_Motor_Encoder_Bench | PASS,0 errors/0 warnings | 7492/12/2048 |
| M6_Motor_Encoder_Powered_Bench | PASS,0 errors/0 warnings | 7492/12/2048 |
| M7_Dual_Wheel_Speed_Powered_Bench | PASS,0 errors/0 warnings | 12072/12/41312 |
| M7_Encoder_Calibration_Bench | PASS,0 errors/0 warnings | 8908/12/2520 |
| M7_Encoder_Calibration_Powered_Bench | PASS,0 errors/0 warnings | 8904/12/2520 |
| M7_Encoder_Speed_Observation_Bench | PASS,0 errors/0 warnings | 9848/12/6856 |
| Profile_O0 | PASS,0 errors/0 warnings | 67480/1048/10376 |
| Profile_Os | PASS,0 errors/0 warnings | 35516/16/10232 |
| Profile_Os_Trace_OFF | PASS,0 errors/0 warnings | 38388/1048/10376 |
| Profile_Os_Trace_ON | PASS,0 errors/0 warnings | 41316/1048/14912 |
| Release | PASS,0 errors/0 warnings | 35516/16/10232 |

All17 loadable BIN hashes match the prior clean M7.1C-B baseline. Isolated source,
workspace and build logs are identified in verification.json. Rebuilt ELF debug
paths can change full hashes; rebuilt files are not relabeled hardware-tested.
Four tested working ELF files and the powered BIN retain their exact identities;
backups were made before building and no working artifact was overwritten:

| Hardware-tested profile | SHA-256 |
|---|---|
| M7_Dual_Wheel_Speed_Powered_Bench | `d79ff01a1e3fa42655106d773aa715728c76e987e72de4cdfb0a0d260858159b` |
| M7_Encoder_Speed_Observation_Bench | `23a8e466b449cc1e0f083b5aa0740263300e200d6761a34f59f3e9ccee23c1f3` |
| M7_Encoder_Calibration_Powered_Bench | `cde963a9d78edfc757f72179d27fa43a39380f3bc97c5fded7ca83aa17439892` |
| M7_Encoder_Calibration_Bench | `4885306f13098297d79699985fc413bb0d34a78124a2c759a7f0488ccaa097c6` |

Powered BIN SHA-256:
`c2a7ffca0238ab4802baed09f43c03195378d2cc276ca34356f046a51c6a1819`.
Staged source/documentation whitespace checks pass. The full Git whitespace check
reports six trailing-space warnings inside original C-A CLI logs; those original
bytes are deliberately preserved, not normalized or rewritten.
No firmware source/configuration bytes were changed during final audit. Unrelated
IDE metadata remains outside the checkpoint. Exact58 primary checkpoint paths are
listed in `evidence/M7_1_FINAL/checkpoint_files.txt`; exact follow-up paths are in
`post_checkpoint_files.txt`. Post-commit validation found a legacy M6 isolation
checker whose shared-source allowlist omitted the two newly committed speed
profiles. Only the test allowlist was corrected; all28 normal/sanitized suites
passed again. `post_checkpoint_regression.json` preserves the later results and
explanation separately, without overwriting original verification history. No
firmware/configuration or hardware-tested artifact changed for this correction.

## Conditional limits and next milestone

1. CPR1400 remains nominal, supported by approximate calibration, not precise
   independent calibration; effective rolling diameter is also uncalibrated.
2. Independent quantitative RPM accuracy has not been established; formulas and
   encoder-derived statistics are not a redundant physical reference.
3. Reported phone video has no reliable revolution/frame-based RPM measurement
   and is not archived; its rough motion times are not a precision reference.
4. Dynamic power/current, VM sag, thermal behavior and protection adequacy are not
   comprehensively measured. Existing source gate and M6.3C deviation remain.
   Supplier-advertised charge/discharge/short protection, installed3A fuse/switch/
   capacitor do not establish overcurrent threshold/continuous current/coordination.
5. Exact STOP processing latency has not been measured; firmware timestamps and
   HOTPLUG logs do not prove zero transient CPU interruption or PWM timing accuracy.
6. Sustained valid zero describes estimator observations, not independently measured
   physical stopping time. Small post-termination count reversals remain unresolved.
7. Initialization causes remain unknown; session provenance must accompany IDs.
8. Excluded, missing and ambiguous trials are retained, never counted as PASS.
9. Physical visual observations were not separately confirmed for every accepted run.
10. Manual dynamic quadrature speed testing in M7.1C-A was NOT PERFORMED.
11. PI, simultaneous loaded-wheel operation and ground motion remain untested.
12. Encoder-derived movement is not independent redundant/slip measurement.
13. No evidence establishes suitability for a human-carrying wheelchair.

**Next planned implementation: M7.2 — Dual Motor PI Speed Control.** Independent
PI per wheel; signed normalized feedback; saturation/anti-windup; safe integrator
reset; STOP/fault priority; valid/fresh feedback handling; bounded bench tests
before vehicle integration. No M7.2 implementation is part of this checkpoint.
