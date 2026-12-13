# VM switch event — software renewal, no observed STM32 reset

13December2026. Offline review only. No device access, reset/recovery, firmware or
tool behavior change, build/flash, motor operation or regression campaign by Codex.
The next step is a bounded physical power-path check, not another first-forward run.

**Operator update:** OUT+ switch relocation is completed; fuse/GND/caps retained,
voltage checks meet requirements by operator report. No new numerical readings
were provided. Do not repeat the wiring/measurement step below. Next is
[one no-motion OFF→ON check, then conditional FORWARD](B_LITE_VM_OUTPUT_SWITCH_CHECK_RUNBOOK.md).
The original event remains a software renewal with no observed STM32 reset; the
communication effect of the hardware change is not yet proven.

## What the raw evidence establishes

`evidence/B_LITE/hardware/powered_bench/first-forward_8wac09wl/capture_bk32g_l4`:
208 frozen snapshots and all CLI/file inventories rechecked, raw dumps re-decoded,
profile2 full readback matches current34156-byte powered artifact. Current combined
manifest SHA256 `12cb340f838e79f7901e06ca31e65174fc0eb06a32e50dc22fb83395ac254204`.

| Field | Last READY sample index206 | Event sample index207 |
|---|---:|---:|
| tick |2606053 |2606185 (+132ms) |
| initialized |1 |1 |
| session high |2053912167 |2053912167 |
| session low |1511111802 |1511111803 (+1) |
| sample_id |242733 |242743 (+10) |
| sample_ms |2606052 |2606184 |
| RX bytes |2069618 |2070006 (+388) |
| accepted sequence |940 |945 |
| recoveries |1 |1 |
| UART/parser/overflow |47/0/0 |47/0/0 |
| comm_soft / hold |0/0 |1/1 |
| comm_hard / resyncs |1/1 |1/1 |
| ICR state / fault |READY1 /0 |IDLE0 /0 |
| snapshot ack |209 |210 |

These continuous reset-sensitive counters and same high/session+1 are consistent
with `icr_comm_interrupt → revoke`, not an STM32 reboot. `initialized1` alone
would not be enough to decide; the monotonic tick/sample/ack and retained counters
are the important evidence. **No observed STM32 reset in this event.**

The snapshot schema has no RCC_CSR/BOR/POR/NRST/reset-cause field, so no reset flags
are available and no brownout or reset-pin cause can be assigned. ESP32 Hand/Bridge
boot identities/console banners are absent, so neither ESP reset is established.
Do not claim a particular ESP reboot or that every board was physically unaffected.

Live VM-OFF READY proof/cue was saved at tick2589246; READY/source progress then
continued for16.78 host seconds before the event. The cue is a request, not the
electrical switch timestamp. Operator confirms immediate error when closing VM,
before Enter/Dead-man/FORWARD and without reset/USB actions. The transition is
localized to the last132ms sampling interval; confirmation remains null.
All208 samples retain zero authority/drive/PI/duties/STBY/CCRs/START/generation;
there is no powered motor START or downstream fault record.

## Trigger narrowing — do not label this a hard timeout or reset

At the event, saved receive2606152 gives age33ms and beacon2606053 gives132ms,
below source liveness200ms/beacon deadline160ms. Those saved pre-revocation proofs
were preserved, with no intervening resync (counter unchanged), so the recorded
incident is not explained by expiration of those liveness deadlines. The120ms
beacon admission limit is distinct: rejecting an over-age command alone does not
increment comm_soft. No parser/standard UART callback/overflow counter increment.

The source paths fitting a soft interruption without those error deltas include
STM32 adapter main-service gap>20ms or queued-byte age>20ms, at
`firmware/stm32_controller/ICR/Src/icr_stm32.c` lines178–181/203–205. An rx_error
path outside the counted callback cannot be fully excluded. The schema does not
record the specific soft-interrupt caller or service duration, so a supply/GND/
switching disturbance cannot be uniquely separated from servicing/SWD polling
disturbance. No timeout is increased, guard disabled, or firmware defect asserted.

The helper's "Runtime/session changed" is a conservative context-loss message,
not proof of physical reset. Its own abort_context records `counter_rollback=false`.
It correctly stopped before PRESS because the source proof was retired.

### Comparison with the earlier failures

`first-forward_8hgo9yhp` and `first-forward_j0rwn_5l` each started in hard TRANSPORT2,
hold0, sequence0, UART/recoveries0 with session2053912167:1511111801. They belonged
to a newly initialized runtime compared with the old baseline3337659186:527527581.
The current recovery successfully cleared that hard latch (K0 session→1802), then
this new event is **same-runtime soft renewal→1803, fault0**, not another observed
STM32 reboot. Do not combine the different episodes into a proven VM brownout story.

## Current physical topology and one practical next action

Operator confirms: the switch cuts **battery positive→LM2596 IN+**; STM32, Bridge
and Hand each get USB logic power from the laptop. Therefore every VM-switch
closure also starts the buck converter; USB grounds are not galvanically isolated
merely because the boards use separate cables. Buck startup/input/ground coupling
is a plausible physical mechanism, not yet a measured root cause. No intentional
motor drive was requested, so this is not evidence of commanded motor startup load.

**One hardware isolation step using existing parts:** keep the buck powered and
move the existing VM switch to **LM2596 OUT+→TB6612 VM**. This separates buck startup
from enabling the driver motor rail; it does not certify that noise has been fixed.
Retain the fuse near battery positive, all local capacitors/pulldown, the common
ground reference and independent physical motor cutoff. No replacement supply.

1. VM OFF; disconnect battery and USB before changing wires. Do not bridge live
   pins or use resistance/continuity range on powered hardware. This is safe wiring
   preparation, not a recovery/reset loop.
2. Keep `battery+ → fuse → LM IN+`, `battery− → LM IN−`. Place the switch only in
   `LM OUT+ → switch → driver VM`; never in GND. Keep `LM OUT− → driver PGND/GND`
   as a direct power return and a continuous common reference to logic. No motor
   supply through STM32/USB power pins; no tying buck OUT+ to USB/3V3.
3. Use existing DMM **DC volts**, black lead at OUT−/driver GND. With the buck
   powered and VM switch OFF, confirm about5V **before** the switch. Measure driver
   VM OFF/ON across one controlled ON/OFF operation, with Hand released, no K0,
   no gesture and no running host capture. Record values and discharge behavior.
   The downstream470µF capacitor may retain voltage after opening the switch;
   do not short it to discharge or assume instantaneous0V. Do not proceed to motor
   testing if cutoff/discharge or polarity is not understood/verified.

Stop there and return the measured before-switch voltage, driver VM OFF/ON and
discharge observation. No new first-forward/recovery/test loop in this step.
The buck remains energized when the new VM switch is OFF; isolate the battery
for maintenance. A normal DMM reading cannot rule out short supply/GND spikes;
MIN/MAX, if present, is still limited by that meter's capture speed.

This targeted layout/measurement removes buck-startup timing as a variable using
the existing hardware. It is not a proven repair, and does not establish a board
reset. Any later motion attempt requires a separately reviewed outcome; runtime
STOP/freshness/Monitor/no-auto-resume and physical containment/cutoff remain intact.

[Offline verifier, exact data and preservation](evidence/B_LITE/powered_vm_switch_review_20261213_01/).
No firmware change/build/flash, no new powered PASS; full B2/MOTOR-STARTUP-01 OPEN.
