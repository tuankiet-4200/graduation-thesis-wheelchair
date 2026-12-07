# M6.4C — Powered Dual Motor & Real Encoder Integration

07/12/2026 · `feature/demo-runtime` · baseline
`5a5128bf31f660ced3e546d1dfff48016cd7b959`.

**M6.4C — Conditional Hardware PASS.** Powered dual-motor open-loop bench and
real encoder feedback in the phased configuration below, not full wheelchair
validation or power-protection certification. No firmware changes, target
connection/reset/flash/motion or M7.1 implementation in this checkpoint task.
[Evidence/manifest/verifier](evidence/M6_4C_POWERED/README.md),
[dated04/12 progress](M6_4C_POWERED_DUAL_PROGRESS.md),
[M6.4B](M6_4B_DUAL_MOTOR_ENCODER_VM_OFF.md),
[current design](../architecture/SYSTEM_ARCHITECTURE.md).

## Objective, setup and artifact

Two GA12-N20 Hall AB motors on TB6612FNG channels A/B, common GND, VCC3.3V,
VM nominal5V from LM2596. Separate STM32 logic supply during bench testing.

| Net | STM32 resource |
|---|---|
| AIN1/AIN2, PWMA | PD0/PD1, PD12 AF2 TIM4_CH1 |
| BIN1/BIN2, PWMB | PD3/PD4, PD13 AF2 TIM4_CH2 |
| Shared STBY | PD2, external pull-down retained |
| Real encoder A C1/C2 | PA0/PA1 AF1 TIM2,32bit |
| Real encoder B C1/C2, after preliminary analyzer phase | PA6/PA7 AF2 TIM3,16bit |
| Encoder supplies | 3.3V nominal |

Working/tested ELF:
`firmware/stm32_controller/M6_Dual_Motor_Encoder_Powered_Bench/STM32_GPIO_Register_M6_Dual_Motor_Encoder_Powered_Bench.elf`.
SHA256 **`2791af7fed88714e27b207b6a8d0458063c0caf56b37493b19be437f269e2a90`**
matches retained metadata and the unchanged working ELF. Profile_id2, allow_vm1,
ABI0x00060401. Symbols for this ELF only: input0x20000168, live0x200000d0,
frozen0x20000038 (152bytes), request0x20000030.

Configured, not instrumentally measured: PWM20kHz (TIM4 PSC0/ARR799 on16MHz),
duty200permille/20% (active CCR160),100ms pulse,5000ms ENABLE timeout,10ms encoder
poll, TIM2 full32bit/TIM3 full16bit TI12/x4, provisional PULLUP/filter0. Endpoint
compare0 does not measure active PWM/duty/duration. No PI/RPM/CPR calibration.

## Reported source protection and electrical observations

Installed hardware is reported:2S pack, **3A inline fuse on positive near battery**,
main physical switch, LM2596, **470µF/16V near driver VM/GND**, common ground and
separate logic supply. Source-protection confirmation was supplied before powered
commands. This is an updated setup, not a waiver of the existing source gate.

No independent measurement of dynamic current/sag, converter transient response,
fuse time-current coordination, battery threshold or continuous/thermal capability.
Supplier advertises overcharge/overdischarge/short-circuit protection; discharge
overcurrent threshold/continuous current remain unverified. Do not describe the
pack as wholly unprotected or the3A fuse as proven adequate for the complete path.
The earlier M6.3C procedural deviation remains a historical result, not erased.

Encoder B reported C1/C2 LOW≈0.01V, HIGH3.29V each; VCC previously3.28V, corrected
winding11.7Ω (12.1Ω−0.4Ω leads). Dynamic AB and opposite phase relationship in
forward/reverse observed. Four original screenshots plus reverse raw `.sr` are
retained. Output topology remains unverified. Input function/counting after real B
connection is now observed; exact header indices/full onboard loading not inferred.
No final electrical pin-level meter values were supplied for07/12: final firmware
compares0 are commanded state, not final physical pin feedback.

## Method and phased acceptance

User-operated local SWD HOTPLUG helper: distinct frozen before/after ID, even
publish_seq plus separate sequence readback, fresh ENABLE then one command,
terminal capture and held STOP cleanup. Use **position AFTER−BEFORE**, including
settling between endpoints; instantaneous `a_delta/b_delta` may already be0.
Frozen endpoints do not measure each edge or exact active-pulse counts/timing.

| Phase | Evidence and scope |
|---|---|
| Early04/12 boot/idle | Historical reviewed report retained; original boot/stationary directories and flash log now missing |
| Available initial captures | IDs1–4 positions0/0, running/compares/errors0; powered idle observation per supplied experimental account, not inferred from status alone |
| A-only powered | Real A connected TIM2; B not connected TIM3, B physically stationary per observation |
| B preliminary/analyzer | B forward/reverse motion and dynamic signals observed; no B TIM3 feedback in this phase |
| Dual-real boot/stationary | boot_l8nmisxk ID1/seq2 and capture_ohuacvhs ID2/seq4, positions0/0, valid1, faults0 |
| Dual-real powered | B forward/reverse plus four BOTH combinations with real A/B acquisition |
| Final STOP/stationary | STOP while already stationary; positions stable−9/0, acquisition continues; not active-motion STOP |

Session counter/ID restart separates initial and dual-real phases; do not sum
across it. All eight electrical combinations were exercised **across phases**;
A-only tests were not repeated with real encoder B connected. Electrical +/−
directions are not validated installed left/right/chassis directions.

## Motion results

| Command / source suffix | A before→after (net) | B before→after (net) | AFTER sequence / ACK | Physical observation supplied |
|---|---|---|---|---|
| A_FORWARD_l7wjj84u | 0→96 (+96) | 0→0 (0*) | 2 /0x0204 | A forward, B stationary |
| A_REVERSE_qe2xz0r1 | 96→−10 (−106) | 0→0 (0*) | 4 /0x0405 | A reverse, B stationary |
| B_FORWARD_zphoo_qi | 0→0 (0) | 0→121 (+121) | 4 /0x0406 | A stationary, B forward |
| B_REVERSE_i9lm5s9r | 0→0 (0) | 121→−3 (−124) | 6 /0x0607 | A stationary, B reverse |
| BOTH_PP_6f9q_928 | 0→83 (+83) | −3→121 (+124) | 8 /0x0808 | Both forward |
| BOTH_NN_36sw_34c | 83→0 (−83) | 121→0 (−121) | 10 /0x0A09 | Both reverse |
| BOTH_PN_k_zoykti | 0→84 (+84) | 0→−121 (−121) | 12 /0x0C0A | A forward, B reverse |
| BOTH_NP_ujt9xy82 | 84→−9 (−93) | −121→0 (+121) | 14 /0x0E0B | Expected opposite physical directions confirmed |

*B disconnected from TIM3 during A-only: B0 is **not** independent real encoder
feedback evidence. Physical observations are supplied separately, not generated
by the verifier. All eight AFTER snapshots state0/DISABLED, reason3/EXPIRED,
enabled/running/compares0, encoder valid1/errors0 and motor/global faults0.
Eight command combinations in this table are not thirteen successful motion
tests: archive includes preliminary repeats and diagnostic non-motion attempts.

## Hardware counter zero-crossing observations

TIM2 A position−10/raw4294967286 after A_REVERSE; dual-real final position−9/
raw4294967287. TIM3 B121→−3, net−124, raw65533 after B_REVERSE; BOTH_PN position−121/
raw65415. Signed accumulated positions agree with32/16-bit modular raw counters
through these observed zero crossings. This does not verify every full wrap,
half-range/overflow hardware case or maximum-speed ambiguity bound; those edge
cases remain host coverage. Hidden full wraps cannot be reconstructed by endpoints.

## Final STOP and stationary

| Field | stop_dmzdcb22 | capture_bc9wotxp |
|---|---:|---:|
| snapshot_id /publish_seq | 17/34 | 18/36 |
| last_sequence /reason /state | 14/2/0 | 14/2/0 |
| enabled/running/compare_a/compare_b | 0/0/0/0 | 0/0/0/0 |
| position A/B | −9/0 | −9/0 |
| samples each | 61942 | 62183 |
| encoder tick_ms each | 619420 | 621830 |
| encoder valid /delta each | 1/0 | 1/0 |
| encoder error/faults, motor/global faults | 0 | 0 |

Δ241samples/2410ms yields observed average10ms. No per-interval jitter guarantee.
STOP was issued **while already stationary**, not during powered motion. Live
multiword status remains non-atomic; retained results use coherent frozen captures.
HOTPLUG progression does not prove zero transient interruption.

## Diagnostic attempts and missing originals

- B_REVERSE_v36ac46_: logical ACK0x0A07/EXPIRED, no B physical motion because
  VM was not reconnected, subsequently identified/corrected. Preserve as diagnostic,
  not hardware PASS. Successful preliminary repeat8dcdu_kv still has B TIM3
  disconnected; its B0 does not contradict analyzer/physical motion observation.
- B_FORWARD_zcinerhm/t7795u0d: preliminary logical operations with B absent from
  TIM3. Extra t7795u0d physical outcome/cause is not proven by its snapshots.
- B_FORWARD_nh0_pa6h: earlier dual-session command ACK0x0206 with no count change;
  no separate physical cause/result supplied. Do not assign it a movement PASS.
- capture_jh84ewqh: failed core-ID/no-target read; probe reports3.29V, no valid
  target RAM. Supplied account identifies an attempt before STM32 power; log
  alone does not prove that cause. No firmware failure or0V claim inferred.
- Missing original early boot/stationary and flash log paths listed in archive
  README; previous progress hashes/values are preserved, not used to recreate data.
  Forward raw `.sr` missing; reverse raw/settings and four screenshots available.
  Screenshot filenames are not a command-ACK correlation or voltage measurement.

## Current software verification and build results

All25 existing host suites rerun07/12 with `make -C tests/<suite> test` and
`sanitize`. Both PASS, no compiler warnings or ASan/UBSan findings after the
environment retries described below. Counts are **current reported checks**, summed
per suite, not unique tests across overlapping binaries. Detailed result lines,
Python test counts, hashes/paths and build metadata retained in
[`verification.json`](evidence/M6_4C_POWERED/verification.json).

| Suite | Normal /ASan+UBSan reported checks |
|---|---:|
| ap_coexist | 2468 /2468 |
| bridge | 69255 /69255 |
| bridge_isolation | 841480 /841480 |
| control | 22132 /22132 |
| demo_runtime | 141687 /141687 (34 scenarios each) |
| dual_motor_encoder | 6106 /6106 (VM0 2957 +fake VM1 3149); helper10 tests |
| encoder_count | 60559 /60559 (60069 portable +490 adapter) |
| espnow | 2210 /2210 |
| gesture | 6155 /6155 |
| grant_link | 129883 /129883 |
| hand | 1878 /1878 |
| m6_motor | 805 /805 |
| motor_encoder | 1635 /1635 (795+840); helper10+8 tests |
| mpu6050 | 197210 /197210 |
| observation_rf | 254 /254 |
| prefault | 99 /245 (sanitize recipe exercises additional trace variants) |
| protocol | 1745709 /1745709 (1344177+401532) |
| runtime | 52513 /52513 |
| rx_commit | 9746 /9746 |
| rx_trace | 5169 /5169 |
| slicing | 3372 /3372 |
| stm32_app | 150304 /150304 |
| uart_profile | 48 /48 |
| usart2 | 56080 /56080 |
| voice_udp | 6753 /6753; normal Python codec/loopback11 tests |

Initial ap_coexist sanitizer and voice_udp sanitizer hit sandbox LeakSanitizer
ptrace restrictions; initial voice_udp normal loopback listener was denied.
Those three invocations were rerun outside sandbox with unchanged recipes and
passed, including LeakSanitizer; original failure logs/hashes remain recorded.
No tests were bypassed or firmware changed to obtain PASS. Profile checkers and
existing helper offline tests run through suite recipes; no target helper action.

Isolated source/workspace clean builds of **all13 STM32 configurations**:
**0 errors /0 warnings each**, using installed CubeIDE2.2.0/GNU14.3.Rel1 toolchain.
Working source/config/ELFs and unrelated IDE metadata preserved. Text/data/bss:

| Profile | Bytes |
|---|---|
| Dual VM0 /powered | 8340/12/2336 each |
| M6_Motor_Bench | 6032/12/1708 |
| M6_Encoder_Bench | 6720/12/1928 |
| M6_Motor_Encoder_Bench /powered | 7492/12/2048 each |
| Demo_Comm | 29708/16/9368 |
| Profile_Os /Release | 35516/16/10232 each |
| Debug /Profile_O0 | 67480/1048/10376 each |
| Profile_Os_Trace_ON | 41316/1048/14912 |
| Profile_Os_Trace_OFF | 38388/1048/10376 |

Eight recent profiles (all six M6 plus Demo_Comm/Profile_Os) have **byte-identical
loadable images** to the saved working baselines. Full ELF hashes differ because
isolated debug metadata includes different source/build paths; the tested working
powered ELF hash remains exactly the supplied SHA256 and was not overwritten.

Four pre-existing Debug/Release/Profile_O0/Trace_OFF images differ from current
clean builds, including old transport size0xB08 versus current0xB10 and changed
`gl_poll`/UART-post symbols. These old images are not accepted as current source
baselines: their exact build provenance is unknown. Each clean build was repeated
and produced the **same full ELF hash as the first clean build**. No source/config
change during checkpoint; all host regressions pass. Trace_ON had no pre-existing
ELF baseline. Do not claim13/13 images match historical artifacts. No old working
artifact is replaced or committed. Temporary logs at `/tmp/m64c_checkpoint_vzsv1rrh/`.

## Limits and classification

No measured CPR/RPM accuracy, PI control, installed chassis direction mapping or
turning-angle accuracy. No active-motion STOP test, directly measured motor PWM
waveform/exact active duration, dynamic source current/sag, continuous-load/thermal
validation, independently verified protection thresholds/coordination or output
topology. Forward raw waveform/early originals missing as listed; final electrical
pin voltages unconfirmed. Disabled state is commanded, not physical feedback.
Bench is not complete communication-authorized wheelchair validation. Design
continues with dual drive encoders/passive caster, no independent slip measurement.

Evidence plus separate physical observations support **M6.4C — Conditional Hardware
PASS** in this scope. Source gate and previous deviations remain. Next planned
milestone: **M7.1 — Encoder Calibration & Speed Estimation**: direction/sign,
actual counts per wheel revolution, signed speed/RPM, sampling/measurement
validation, then preparation for M7.2. M7.1 not implemented in this checkpoint.
