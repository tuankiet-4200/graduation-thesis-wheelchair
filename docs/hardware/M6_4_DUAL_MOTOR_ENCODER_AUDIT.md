> **Design revision04/12/2026:** audit M6.4A và addendum M6.4B bên dưới giữ
> làm lịch sử pin/resource/evidence. Quyết định giữ AS5600/I2C riêng trong audit
> đã **SUPERSEDED**; không áp dụng cho thiết kế hiện hành. Xem
> [hardware/BOM](CURRENT_HARDWARE_BOM.md),
> [design decision](../architecture/DESIGN_DECISIONS.md) và
> [M6.4C IN PROGRESS](../testing/M6_4C_POWERED_DUAL_PROGRESS.md).
> Giữ nguyên mapping/nguồn/STOP/source gate; không đổi peripheral hoặc GPIO.

# M6.4 — Dual motor/encoder audit

04/12/2026 · STM32F407VET6 LQFP100 · baseline
`04c5112018419eea79c6ff75346be7425f57ef10`.
Historical M6.4A audit/code verification, **hardware NOT RUN at that stage**. M6.3C conditional single-motor
evidence is not evidence of motorB, dual-source capability or complete motion safety.

## Reuse and isolation decision

M6.1 driver clears PD3/PD4/PD13 on every force-safe/run. Its state machine owns
one motor, so sharing it would suppress channelB. Keep these modules and all old
profiles unchanged. New `M6DualBench` has one dual TIM4 owner and shared-STBY gate;
its local FSM preserves the M6.1 sequence/lease/STOP semantics, with new command IDs.
Reuse constants/state/reason enums from M6Bench headers, original TIM HAL Vendor,
unchanged `encoder_count.c` for16/32bit and `stm32_encoder.c` for TIM2/read adapter.
Only B initialization is extended locally. No encoder-only safe loop included.

## Mapping and ownership

| Net | MCU function | Source evidence vs physical check |
|---|---|---|
| AIN1/AIN2 | PD0/PD1 | Existing M6.1–3 user-confirmed net |
| STBY | PD2 + external10kΩ to GND | Shared gate; retain pull-down |
| PWMA/PWMB | PD12/PD13 AF2, TIM4_CH1/CH2 | A verified before; B net reserved, B hardware not tested |
| BIN1/BIN2 | PD3/PD4 | Existing reservation, B unconnected/uncharacterized |
| A C1/C2 | PA0/PA1 AF1 TIM2_CH1/CH2,32bit | M6.3C real counts observed, no new hardware here |
| B C1/C2 | PA6/PA7 AF2 TIM3_CH1/CH2,16bit | **MCU function verified; physical header/loading UNVERIFIED** |
| Encoder power | 3.3V/common GND | B supply/topology/HIGH/LOW must be measured before GPIO connection |

Official [ST DS8626 Rev12](https://www.st.com/resource/en/datasheet/stm32f407ve.pdf)
Table9 (PortA AF mapping, p64), pin definitions and §3.21.2 support this MCU
assignment and counter widths. Installed HAL has GPIO_AF2_TIM3; CMSIS permits
32bit counters only TIM2/TIM5. Neither fact proves board header connectivity.
The repo's [M6.2A audit](M6_2A_ENCODER_BRINGUP_AUDIT.md) had proposed this same B pair.
No correct-revision board schematic/net proof found; do not invent header numbers.

PA6/PA7 alternatives include SPI1/ADC, timers/DCMI and PA7 Ethernet; none active
in current Core/.ioc. TIM3 startup vector is weak/unclaimed; bench uses no
NVIC/EXTI/timer IRQ/DMA. USART2 PA2/PA3, SWD PA13/14, PA5 diagnostic remain reserved.
No TIM2/TIM4 reuse for unrelated tasks. Preserve PB6/7 and PB8/9 I2C possibilities
and **AS5600/I2C independent measuring-wheel roadmap**; no sensor implementation.

Clock stays HSI SYSCLK/HCLK/APB1/APB2=16MHz DIV1 as existing bench; both PWM
channels share PSC0/ARR799 →20kHz, cap20% →CCR≤160. TIM2/TIM3: TI12/x4,
PSC0,32/16bit ARR, non-inverted DIRECTTI inputs, prescalerDIV1, filter0, provisional
PULLUP. CNT counts quadrature edges, not16MHz automatically. No clock/IRQ changes.

## Electrical and source gates before hardware

MotorB is available, not characterized. With all power OFF, isolate winding
from driver to measure resistance/continuity and identify M1/M2 versus encoder
labels; record actual values, no invented expected resistance. Verify encoderB
supply rating, static HIGH/LOW, transitions/topology/pulls at3.3V before PA6/PA7.
Do not assume motorA electrical direction or encoder sign applies to B.
Secure unloaded motors; chassis not required. Headers/net/loading need physical
confirmation before flash/wiring test. VM-OFF permits software/simulated checks.

Battery supplier advertises integrated overcharge/overdischarge/short-circuit
protection; do not call it wholly unprotected. Discharge overcurrent threshold,
continuous current, dynamic rails and **dual-motor** source/driver adequacy remain
unverified; no additional external fuse installed. Single-motor success and a
helper flag do not prove dual-source protection. Preserve the M6.3C procedural
deviation record and source gate; assess both startup loads before M6.4C. No
new powered operation is authorized/performed by this audit or successful build.

Shared STBY cannot independently place one TB6612 channel in standby. An
unrequested channel is commanded inactive with both direction inputs LOW and
CCR0; do not label that physical high-impedance/standby feedback. Global stop
lowers shared STBY before clearing both compares and directions.

## M6.4B evidence addendum, 04/12/2026

[VM-OFF conditional checkpoint](../testing/M6_4B_DUAL_MOTOR_ENCODER_VM_OFF.md)
supersedes the initial availability/physical-check status above within its scope.
User confirms B winding11.7Ω corrected (12.1Ω−0.4Ω), encoder supply3.28V and
static LOW0.01V each. PA0/PA1/PA6/PA7≈3.3V; independent simulated TIM2/TIM3 net
counts demonstrate the used input connections. Exact numeric header positions
and full onboard loading characterization are not supplied. VM and both real AB
pairs stayed disconnected. Initial/final PD2/PD12/PD13≈0V and logical terminal
command/STOP results do not verify active B PWM or real motor movement.
Real encoder B HIGH/topology/dynamic transitions/CPR and dual power protections
remain open. No new pin assignments, source-gate changes or powered authorization.
