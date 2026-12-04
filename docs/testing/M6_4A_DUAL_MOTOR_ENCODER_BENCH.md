# M6.4A — Dual motor + dual encoder bench

04/12/2026 · baseline `04c5112018419eea79c6ff75346be7425f57ef10`.
**M6.4A — CODE / HOST / BUILD VERIFIED; HARDWARE NOT RUN**.
Historical M6.4A implementation result; no flash/reset/hardware operations in that task.
Later user-operated VM-OFF evidence is recorded in
[M6.4B conditional hardware checkpoint](M6_4B_DUAL_MOTOR_ENCODER_VM_OFF.md).
M6.4A implementation and M6.4B evidence are included in the subsequent checkpoint.
[Hardware audit](../hardware/M6_4_DUAL_MOTOR_ENCODER_AUDIT.md),
[M6.4B/C exact runbook](M6_4_HARDWARE_RUNBOOK.md). Old checkpoints/evidence unchanged.

## Implementation and commands

Profiles `M6_Dual_Motor_Encoder_Bench` (VM0/profile_id1) and
`M6_Dual_Motor_Encoder_Powered_Bench` (VM1/profile_id2), using
`M6_DUAL_ALLOW_VM`, `M6_DUAL_PROFILE`, `STM32_M6_DUAL_BENCH=1`. Header defaults
VM0/profile1 and rejects mismatched permission/identity at compile time.
No flags or source entries added to old profiles. Shared source own TIM2/3/4.

Added firmware under `firmware/stm32_controller/M6DualBench/`:
`Inc/{dual_hw.h,dual_bench.h}`, `Src/{dual_hw.c,dual_bench.c,dual_main.c}`.
Hardware extension uses TIM4 CH1/2 centrally and TIM3 B init. Application caller-
owned context holds two unmodified portable counters; no allocation/RTOS/IRQ.
Main/clock/error handlers follow prior bench. HAL TIM Vendor, TIM2 adapter/read,
counter, constants and state/reason enums reused unchanged. Old single-motor FSM/
driver sources excluded from new builds because they force B LOW; no duplicated
copy patched into existing firmware. Core/.ioc/production/Grant/Epoch untouched.

SWD input `g_m64_input` has stop@0/request@4 (8bytes), one operator/main consumer.
Request word=`sequence<<8|command`, fresh24bit monotonic sequence, no wrap; reset
session at0xFFFFFF. STOP/DISABLE apply even with old sequence. Boot stop1/request0,
both motors/PWM disabled. Must release STOP, fresh ENABLE then fresh movement.

| ID/name | A electrical direction | B electrical direction |
|---|---|---|
| 1 ENABLE | Logical arm only | Logical arm only |
| 2 STOP /3 DISABLE | Off | Off |
| 4 A_FORWARD /5 A_REVERSE | + /− | Inactive |
| 6 B_FORWARD /7 B_REVERSE | Inactive | + /− |
| 8 BOTH_PP /9 BOTH_NN | + /− | + /− |
| 10 BOTH_PN /11 BOTH_NP | + /− | − /+ |

Positive means AIN1 or BIN1 HIGH, negative AIN2 or BIN2 HIGH. These are not
wheelchair forward/turn or normalized left/right wheel/encoder conventions.
No sign calibration until actual installation. Each accepted movement gets one
configured100ms pulse,20% on active channels,20% cap; arm5000ms. Before STBY
release both requested directions and compares are loaded with gate LOW. VM0
never raises STBY even for logical PWM. Unrequested channel inputs LOW/CCR0.
Shared STBY LOW precedes output clearing on STOP/timeout/fault. Actual physical
disable/latency/waveforms are not measured. No auto start/repeat/rearm/reversal.

## Sampling, faults and snapshots

Each loop prioritizes STOP/DISABLE/expiry; expired requests are consumed and
cannot rearm that turn. Then sample both every elapsed≥10ms (no catch-up burst),
before accepting new authorization. Count continues idle/after STOP. A fault
disables both immediately; unaffected encoder keeps valid acquisition, failed
encoder keeps raw diagnostics but freezes last-good accumulated position,delta0/
valid0. Faults latch until reset/re-init after cause resolved, never mailbox ACK.
Unknown state/motor HAL failure/platform fatal stop both. Invalid commands disarm
both; a new direction during pulse disarms instead of live reversal. Fatal main
does not serve new snapshot requests. No HAL delay or stall fault from delta0.

TIM2 uses width32 and TIM3 width16 explicitly. Modulo arithmetic in unmodified
`encoder_count.c` handles signed delta without UB/large unsigned→signed casts:
`65530→4=+10`, `4→65530=−10` for B. Exact half-range rejected; int64 overflow
checked before addition and latched. Absolute count travel between samples must
be strictly<2^31 (A),<32768 (B), with max unambiguous delta±2147483647 /±32767.
Endpoint sampling cannot detect every hidden full wrap. Gap>100ms faults both;
100ms is software guard, not measured speed/jitter bound. No CPR/RPM/PI/odometry.
Separate hardware reads A then B are not exactly simultaneous edge latches.
HAL time/STOP do not guarantee protection during CPU hang/debug halt.

ABI **0x00060401**,152bytes, little-endian. Original single ABI60301 not reused.

| Offset | Type / field |
|---|---|
| 0/4/8 | u32 version/profile_id/allow_vm |
| 12/16/20/24 | u32 state/reason/acknowledged/last_sequence |
| 28/32 | u32 enabled/running (commanded) |
| 36/40 | i32 requested_a/requested_b |
| 44/48/52 | u32 compare_a/compare_b/loop tick_ms |
| 56/60/64 | A raw u32/delta i32/position i64 |
| 72/76/80/84/88/92 | A samples/tick_ms/gap_ms/valid/error/faults, u32 |
| 96/100/104 | B raw u32/delta i32/position i64 |
| 112/116/120/124/128/132 | B samples/tick_ms/gap_ms/valid/error/faults, u32 |
| 136/140/144/148 | u32 global faults/motor_faults/snapshot_id/publish_seq |

Requested directions latch last accepted pulse, retained through STOP, cleared
on new ENABLE; they are not physical feedback. State0disabled/1enabled/2pulse/
3fault; reason0OK/1boot/2stopped/3expired/4invalid/5not-enabled/6hardware-error.
Global fault bits1motor/2encoderA/4encoderB/8platform. Motor bits1HAL/2invalid-state/
4platform. Per-encoder bits1hardware/2gap/4arithmetic/8platform; error1..5 portable
EC enum,0x100 OR SE code (1argument,2clock,3init,4start),0x200gap,0x400platform.
Validity means arithmetic continuity, not electrical/CPR validation.

Live `g_m64_status` is not atomic. `g_m64_snapshot_request` word32 takes distinct
nonzero diagnostic ID (not motion sequence). Main publishes odd seq→field writes
including int64→DMB→even seq; frozen `g_m64_snapshot` unchanged until next ID.
Require ID matches, seq even and same separate readback at+148. Volatile alone
does not make multiword reads coherent. Frozen motor data is current loop, encoder
timestamps identify most recent poll, not host capture time. No concurrent writers.

Both current ELFs (resolve again after rebuild):

| Symbol | Address | Size |
|---|---|---|
| g_m64_input | 0x20000168 | 8 |
| g_m64_status | 0x200000d0 | 152 |
| g_m64_snapshot | 0x20000038 | 152 |
| g_m64_snapshot_request | 0x20000030 | 4 |

Exact ELF paths, relative to `/home/kietnt/Projects/graduation-thesis-wheelchair/`:

```text
firmware/stm32_controller/M6_Dual_Motor_Encoder_Bench/STM32_GPIO_Register_M6_Dual_Motor_Encoder_Bench.elf
firmware/stm32_controller/M6_Dual_Motor_Encoder_Powered_Bench/STM32_GPIO_Register_M6_Dual_Motor_Encoder_Powered_Bench.elf
```

## Helpers, host/build evidence and scope

`tools/m64_dual.py --profile off|powered` uses separate ABI/profile/VM guards;
off rejects powered and vice versa. Reuses old helper raw CLI transport/read/
word, not old captures/guards or writes. Resolve selected ELF symbols/sizes/hash,
use allowlisted mailbox/capture writes only, no reset/halt/flash. New capture IDs
and sequences from firmware state, no hardcoded addresses. Motion actions send
one ENABLE/direction, host wait150ms, capture terminal status, hold STOP on exit
and attempted cleanup after validated ABI failures. No powered retries; source
gate before hardware access for powered motion, specifically requires **dual**
source/driver assessment. Flag is user attestation, not protection evidence.
Evidence goes to `/tmp/m64_<profile>_<action>_*`; no hardware logs existed at the M6.4A implementation stage.
Later M6.4B logs and hashes are retained in the linked hardware checkpoint.

New tests: `tests/dual_motor_encoder/{Makefile,check_profile.py,test_dual.c,
test_helper.py,fake_hal/stm32f4xx_hal.h}`. Modified STM32 `.cproject`, `.gitignore`,
`tests/{m6_motor,encoder_count}/check_profile.py`, status/docs. Original C/H and
helpers/evidence unchanged. IDE-generated metadata retained outside task scope.

Actual commands `make -C tests/dual_motor_encoder test sanitize` plus same for
motor_encoder,encoder_count,m6_motor,protocol,control,stm32_app,demo_runtime.
Normal and ASan/UBSan PASS, no sanitizer finding:

| Host coverage | Actual per run |
|---|---|
| Dual VM0 /fake powered | 2957 /3149 checks |
| Dual helper offline | 10 tests (16 single-pulse combinations across profiles within tests) |
| Existing integrated VM0 /fakeVM1 | 795 /840 checks; old helper10+8 tests |
| Encoder counter/adapter | 60069 /490 checks |
| Motor | 805 checks |
| Protocol/observation | 17tests/1344177 +8tests/401532 checks |
| Control/stm32_app | 25tests/22132 +5tests/150304 checks |
| Demo runtime | 34scenarios/141687 checks |

Coverage includes eight combinations, independent compares/caps, STBY sequencing
instrumentation, held/global STOP, expiry/lease, stale/invalid requests, no repeat/
reversal, 16/32bit wrap/half-range/overflow, independent counters, init/sample-gap/
active arithmetic faults A/B shutting down both, idle acquisition, frozen snapshots.
Context injection for arithmetic overflow is host-only, not a hardware mailbox.

All8 target profiles built0errors/0warnings:

| Profile | text/data/bss bytes |
|---|---|
| Dual VM0 /Dual powered | 8340/12/2336 each |
| M6_Motor_Bench | 6032/12/1708 |
| M6_Encoder_Bench | 6720/12/1928 |
| M6_Motor_Encoder_Bench /Powered | 7492/12/2048 each |
| Demo_Comm | 29708/16/9368 |
| Profile_Os | 35516/16/10232 |

Saved all6 existing loadable images before build; all6 after-build `.bin` are
**byte-identical**, not assumed. Old config nodes canonical-equal, original sources
unchanged. Dual ELF contains its own driver/FSM, TIM2/TIM3 adapters and shared
counter; no old single-motor/encoder-only app or UART/Grant authority. Logs/results/
baseline images temp `/tmp/m64a_verify_k7jop74k/`; no build artifacts committed.

At the M6.4A stage remaining checks were PA6/PA7 header/load, B winding/interface/sign, dual-source/driver/current/
protection adequacy, actual waveforms/timing/STOP, CPU-hang protection. M6.3C one
pair±103 is not dual power evidence. Do not bypass prior source gate, increase
duty/pulse or label electrical commands as verified chassis movements. M6.4B/C
were prepared procedures only at this stage. Later M6.4B confirms VM-OFF
simulated input functionality and winding/static measurements; M6.4C remains
unperformed. No PI/odometry/AS5600/sensors/runtime implementation.
