# M6.4B — Dual VM-OFF hardware checkpoint

04/12/2026 · branch `feature/demo-runtime`; previous committed baseline
`04c5112018419eea79c6ff75346be7425f57ef10`.

**M6.4B — CONDITIONAL HARDWARE PASS — VM-OFF Dual Motor Commands + Independent Simulated Quadrature Encoders.**

User-operated hardware tests, reviewed against retained original evidence.
VM physically disconnected throughout; both real encoder C1/C2 disconnected for
simulation. This checkpoint includes the previously uncommitted M6.4A implementation
and this evidence review. No new runtime changes, flash, reset, hardware commands,
motor activation or M6.4C implementation by Codex during checkpoint preparation.
[Implementation/ABI](M6_4A_DUAL_MOTOR_ENCODER_BENCH.md),
[audit](../hardware/M6_4_DUAL_MOTOR_ENCODER_AUDIT.md),
[procedures and source gate](M6_4_HARDWARE_RUNBOOK.md),
[original evidence/integrity](evidence/M6_4B_VM_OFF/README.md).

## Identity and user-confirmed electrical observations

Profile `M6_Dual_Motor_Encoder_Bench`, profile_id1, allow_vm0, ABI **0x00060401**.
Working/tested ELF SHA256:
`39d92ba6da767cd450564d5729baa8ba16955c4907ce95b6a54e645cf1f64372`.
Retained flash log confirms download verification and software reset; ELF hash
is supplied by user and helper metadata, rechecked against working ELF offline.
Addresses valid for this ELF only: input `0x20000168`, live status `0x200000d0`,
frozen snapshot `0x20000038` (152 bytes), request `0x20000030`.

| User measurement/observation | Recorded result and boundary |
|---|---|
| Motor B | Same GA12-N20 type as A; no powered B movement in M6.4B |
| Meter leads / M1–M2 / corrected winding resistance | 0.4Ω /12.1Ω /11.7Ω; no current capability inferred |
| Encoder B supply | 3.28V |
| Real encoder B C1/C2 static LOW | 0.01V each; HIGH/topology/dynamic transitions still unknown |
| Initial MCU input pads PA0/PA1/PA6/PA7 | Approximately3.3V, internal PULLUP; not real encoder HIGH evidence |
| Initial and final PD2/PD12/PD13 | Approximately0V, user-confirmed measurements |
| Physical configuration | VM disconnected; real AB inputs disconnected; external STBY10kΩ pull-down retained |

MCU mapping remains A PD0/PD1, B PD3/PD4, shared STBY PD2, PWMA/B PD12/PD13
TIM4_CH1/2; encoder A PA0/PA1 TIM2_CH1/2 AF1/32bit, B PA6/PA7 TIM3_CH1/2
AF2/16bit. Simulated counts demonstrate function on the used encoder inputs;
numerical board header positions and complete onboard loading are not documented.

## Hardware acceptance matrix

| Check | Evidence / observed result | Classification in this scope |
|---|---|---|
| Flash verification / software reset | Original flash log | PASS, user operated |
| Safe boot | Profile1/VM0; disabled, running0, compares0; valid A/B, faults0; initial meter checks above | PASS, VM-OFF |
| Dual stationary | Frozen IDs1/2, positions0/0; samples2042→2226, sample ticks20420→22260 | PASS, observed interval only |
| TIM3 B simulated forward/reverse | B0→4→0, A0 unchanged; IDs1–4 | PASS, net endpoint counts |
| TIM2 A simulated forward/reverse | A0→4→0, B0 unchanged; IDs1–4 after power cycle | PASS, net endpoint counts |
| Held STOP | Before/after IDs5/6, sequence1, ACK0x0101, disabled | PASS, no powered active-motion STOP claim |
| Eight electrical command combinations | Table below; all AFTER reason EXPIRED, disabled/compares0/faults0 | 8/8 PASS, logical terminal behavior |
| Post-command independent sampling | A0→4 with B0; then B0→4 with A4; sequence17 retained, no reset per user | PASS, net counts while disabled |
| Final STOP / capture | ID29 STOP then ID30, positions4/4, compares0 and all errors/faults0 | PASS, VM-OFF |
| Final electrical check | PD2/PD12/PD13≈0V per user | PASS, measured endpoint only |

Runbook simulated cycles: forward `11→01→00→10→11`, reverse
`11→10→00→01→11`. Final raw/position changes match signed ±4; individual
edges, contact bounce and each intermediate timer value were not instrumentally
recorded. Do not claim an edge-by-edge waveform verification.

| Command | Requested A/B | Sequence | ACK | AFTER ID /publish_seq |
|---|---|---:|---|---|
| A_FORWARD | +1/0 | 3 | 0x0304 | 8/16 |
| A_REVERSE | −1/0 | 5 | 0x0505 | 10/20 |
| B_FORWARD | 0/+1 | 7 | 0x0706 | 12/24 |
| B_REVERSE | 0/−1 | 9 | 0x0907 | 14/28 |
| BOTH_PP | +1/+1 | 11 | 0x0B08 | 16/32 |
| BOTH_NN | −1/−1 | 13 | 0x0D09 | 18/36 |
| BOTH_PN | +1/−1 | 15 | 0x0F0A | 20/40 |
| BOTH_NP | −1/+1 | 17 | 0x110B | 22/44 |

All eight AFTER snapshots have state0/DISABLED, reason3/EXPIRED, enabled0,
running0, compare_a=compare_b=0, A/B error/faults0 and global/motor faults0.
Requested directions are retained command metadata; they are not measured motor
rotation. Frozen endpoints do not observe active compare160, physical PWM,
exact100ms pulse timing, simultaneous transitions or STOP during active motion.

Final snapshot ID30/publish_seq60: A/B raw and position **4/4**, samples **83498**
each; loop tick_ms **834982**, encoder sample tick_ms **834980** each, gap10,
valid1 each, all error/fault fields0. Sample-counter versus sample-timestamp
differences give an observed **10ms average**, not a bound on individual jitter.

## Provenance, sessions and incident

All requested 26 directories plus flash log are present: **460 original files**,
34 valid frozen snapshots, 148 successful RAM uploads and68 RAM writes in the
retained successful diagnostic logs. `archive.json` retains original bytes;
`manifest.json` lists SHA256/size/location for every file and SHA256 of the archive.
Offline verifier PASS with `--originals`: hashes/byte comparisons, ABI/JSON versus
binary, matching requested IDs and separate even sequence readback, command table
and independent final count results. No supplied evidence was missing.

Initial boot/stationary and TIM3 captures both start ID1; continuity between
these groups is not established. User confirms a power cycle between TIM3 and
TIM2; each direction test is evaluated inside its own session. User confirms
no reset from TIM2 through commands/post-command/final STOP. IDs23/24 are not in
supplied captures; no missing values are recreated or continuous trace claimed.
Live status is not atomic; acceptance uses frozen snapshots and sequence readback.
SWD HOTPLUG progression does not prove zero transient CPU interruption.

`/tmp/m64_off_capture_4vc4ihkk` contains ELF metadata plus failed CLI read only:
`Unable to get core ID` / `No STM32 target found`; probe reports **3.29V**.
User reports having forgotten STM32 power, then restored it and succeeded.
Recorded as a procedural incident, not firmware failure. Log alone does not
independently prove the power cause; it does not report0V or valid target RAM.
No snapshot exists for that failed attempt, and none was fabricated.

## Offline regressions and artifact verification

Re-executed `make -C tests/<suite> test sanitize` for all suites below on04/12:

| Suite | Actual results, normal and ASan/UBSan |
|---|---|
| dual_motor_encoder | VM0 2957 checks /fake VM1 3149 checks; 10 helper offline tests PASS |
| motor_encoder | 795 VM0 /840 fake VM1 checks; helper10+8 tests PASS |
| encoder_count | 60069 portable /490 adapter checks PASS |
| m6_motor | 805 checks PASS |
| protocol | 17tests/1344177 checks +observation8tests/401532 checks PASS |
| control | 25tests/22132 checks PASS |
| stm32_app | 5tests/150304 checks PASS |
| demo_runtime | 34 scenarios /141687 checks PASS |

No sanitizer findings. Profile/source-isolation checkers PASS, including old
configuration equality, unchanged original C/H/.ioc and mismatch permission guard.
Host powered tests are fake HAL only. Logs retained in temporary
`/tmp/m64b_checkpoint_7hy8jyz9/logs/`; not hardware evidence.

M6.4A build results remain **8 profiles, zero errors/warnings**, as recorded in
the implementation report. This checkpoint did not rebuild/change tested firmware:
offline SHA256 verification of all8 current ELFs matches retained build results;
objcopy-derived loadable bytes match all8 M6.4A images, and all6 old profile images
also match pre-M6.4 baseline. Both dual ELFs8340/12/2336 text/data/bss bytes.
Powered ELF SHA256 `2791af7fed88714e27b207b6a8d0458063c0caf56b37493b19be437f269e2a90`;
build identity only, no powered dual test. No build artifacts included in Git.
The checkpoint changes documentation/evidence only beyond existing M6.4A changes;
implementation, STOP/timeouts and source-protection gate are preserved.

## Limits and next milestone readiness

- No real simultaneous dual motor motion or powered dual encoder integration.
- Real B HIGH/dynamic transitions/topology, actual CPR/sign and hardware wraparound
  remain unverified. Simulated input acceptance is not real encoder calibration.
- PWM waveform/duty, active pulse duration and active-motion STOP are unmeasured.
- Dynamic current/rails, motor startup/stall, LM2596, TB6612 module/current/thermal
  and dual-source protection suitability remain unverified.
- Battery supplier advertises overcharge/overdischarge/short-circuit protection;
  discharge overcurrent protection/threshold and continuous current are unknown.
  No additional external fuse; complete power-path protection adequacy unknown.
  Preserve M6.3C procedural deviation and existing source-protection gate.
- Disabled/valid fields are commanded/arithmetic status, not physical feedback.
  Endpoint voltages do not establish continuous safe behavior or CPU-hang safety.

**M6.4C is proposed, not implemented/executed by this checkpoint.** First prepare
a separate dual-source/driver/protection assessment and real encoder B electrical
verification before authorizing powered A-alone/B-alone/both/opposite-direction
bench tests. VM-OFF success, supplier claims or a helper flag cannot waive that
gate. Keep existing20%/100ms limits, STOP/timeout/no-restart behavior and explicit
user hardware operations. No PI/RPM/odometry/chassis/runtime expansion;
AS5600/I2C independent measuring-wheel roadmap retained.
