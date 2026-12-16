**Current operator update —17December2026:** both physical sensor modules are
unavailable. Candidate is SOFTWARE-VERIFIED / PENDING PHYSICAL SENSOR VERIFICATION;
physical acquisition/obstacle STOP, electrical/wiring and target build/deployment
are DEFERRED. Preserve this implementation/policy; continue independent M10 system
verification. Remaining physical gates below resume only when components return
and the required approval is obtained. No deployed obstacle protection claimed.

# M10.3 — physical obstacle acquisition and central integration

17December2026 · **Implemented / host-tested candidate; NOT target-built, deployed
or physically verified.** VM remains physically disconnected. No commit/push.
Base develop58669631916e8823651fe96f563121804d02f39d. RF4 deployment images, Voice
indoorV3, previous raw PASS/FAIL/ABORT and archives remain immutable.

The user's M10.3 authorization supersedes the earlier conservative preparation:
front/rear near obstacles restrict only their corresponding linear direction;
pivots do not require the old coverage flag. Explicit `DEMO_DEGRADED` ignores
unavailable sensor restrictions while continuing healthy-peer protection. This
is a supervised riderless demonstration policy, not complete collision protection.
The prior plan is preserved in
[evidence/preimage](evidence/M10_3_OBSTACLE/software_20261217_01/M10_OBSTACLE_INTEGRATION_PLAN.md.before).

## Implemented code and boundary

| Area | Candidate implementation |
|---|---|
| SensorMeasurement | Existing pure validator unchanged: independent IDs/acquisition times, validity, freshness, ordering and last-good history |
| ObstacleMonitor | Revision3: same classification/hysteresis/STOP/proof engine, revised directional mask and explicit availability-policy enum. Zero-initialized policy remains FAIL_CLOSED. Deprecated coverage field is not a turn permit |
| ObstacleAcquisition | Scheduled C register driver derived from pinned Pololu1.3.1/ST sequence; license/source hashes retained. Model/revision read, address assignment and verification, saved stop variable, reference SPAD map, default tuning, VHV/phase calibration, single-shot start/data-ready/result/interrupt-clear |
| STM32 I2C | ST HALv1.8.5 memory-IT,100kHz, independent deadlines. Two BUSY spins replaced by immediate HAL_BUSY. Adapter defers final RXNE while STOP is pending, avoiding HAL's5ms IRQ wait; main polls completion without spinning |
| Central owner | Actual ICR UART admission and B2 owner, shared by HAND/VOICE. Restricted authority is evaluated on a private candidate and never committed as ACCEPTED/START. Active STOP physically inhibits first, retires authority, then stops Motion/PI. Cached final PWM guard rechecks mask/freshness |
| Diagnostics | Separate35-word native `g_obstacle_status` with even/odd publication: policy, availability/reasons/age, last distance, validity, model/revision, sample/error/status and restriction counters. Distance alone never means valid; age is last-good age, latest raw distance can be invalid. Reserved timing fields remain0, not measured timing |
| Visible warning | Existing PA5 heartbeat becomes125ms half-period when either sensor is unavailable;500ms healthy. Independent front/rear detail is in native report. No text injected into the binary UART or frozen Voice process |
| Opt-in preparation | `tools/prepare_m10_obstacle.py` creates a fresh isolated **VM-OFF** source/config copy. Existing .cproject profiles remain unchanged; no default physical thresholds or automatic degraded selection. Tool never builds or deploys |

New code lives under `firmware/stm32_controller/ObstacleAcquisition` and
`ObstacleIntegration`. Hooks are conditional on `STM32_OBSTACLE=1`; existing
profiles remain disabled. The prepared candidate explicitly retains ICR_LITE,
HAND_INTERACTIVE_V2, HAND30s / Voice4s limits and unchanged UART120/160/200ms,
20ms service guard, PI/PWM, encoder/Monitor faults, confirmation and STOP priority.
No Hand/Bridge/common transport, Whisper/VAD/grammar or PI parameter changes.

## Exact operating policy

After any pending STOP has been safely acknowledged:

| Healthy near-obstacle states | Forward | Backward | Left | Right |
|---|---|---|---|---|
| Neither | Allow | Allow | Allow | Allow |
| Front only | Block | Allow | Allow | Allow |
| Rear only | Allow | Block | Allow | Allow |
| Both | Block | Block | Allow | Allow |

Allow means eligible for the **existing independent authority, confirmation,
stationary, communication and motor guards**, never permission by itself.
STOP/release/Neutral/fault always retain priority. Near detection during active
restricted movement trips STOP. Idle prohibited requests are rejected without a
new central START or motor start. A STOP latch temporarily inhibits all movement
until actual outputs/PI off, revoked authority, no queued movement and qualified
stationary proof are current. No clearance or sensor recovery restarts old intent.
HAND requires its existing release/Neutral/press; Voice needs new speech/confirmation.
No autonomous avoidance or alternative direction selection is implemented.

`OM_POLICY_DEMO_DEGRADED` is selected explicitly at monitor initialization/build
configuration. Missing/invalid/read-error/stale sensor is UNKNOWN/SENSOR_FAULT,
**not CLEAR**. Its unavailable restriction is omitted; the healthy peer continues
its corresponding restriction. Both unavailable can leave all directions eligible.
Fresh valid results automatically restore monitoring; hysteresis/clear qualification
still apply. This is never entered automatically because a sensor failed.
`OM_POLICY_FAIL_CLOSED` (default) makes any unavailable sensor inhibit all directions.
Bad configuration, monitor context/time/service/continuity incidents and unrelated
communication/motor faults remain restrictive in both policies. Their latches are
not cleared by sensor recovery or degraded selection.

## Acquisition, failure and recovery

Single main owner; no allocation/RTOS, blocking ranging call, busy wait or concurrent
sensor transfer. Each `oa_step` performs at most one bus start/poll or one bounded
local operation. Initial enumeration keeps both XSHUT LOW, releases Front only,
checks model0xEE/revision, assigns0x30 and verifies identity, then releases Rear
and assigns0x31. Failed init isolates that device LOW and continues with its peer.
Source IDs0/1 and monotonic sample counters are separate from model/revision.

Default candidate budgets: boot3ms; transaction10ms; complete init2s per sensor;
range150ms; inter-sensor pacing cycle_ms/2=50ms. These are finite peripheral
budgets, **not changes to control deadlines or physical/WCET claims**. Runtime
transient failures report READ_ERROR without fabricated sample IDs, retire the
transaction and try only the next scheduled bounded acquisition. Other-sensor
service continues. Invalid results advance sample ordering but never become clear.
Only raw device status11 and a non-sentinel range below8190mm are admitted VALID;
all other status/range combinations remain unavailable. Zero range is valid near
data. This minimal driver does not implement the full ST sigma/DMax estimator or
cover-glass calibration; real range/quality performance remains a hardware gate.

Acquisition time is conservative single-shot sequence start, not delayed dequeue
or result receipt time. Calibration/read-ready polling retains its original overall
deadline. At100kHz the longest12-byte read needs roughly1.4ms wire time before
stretching/scheduling; CPU does not wait for it. IRQ work is bounded transfer
service below UART priority. The HAL DMA/blocking APIs are unused. Stuck BUSY/STOP,
missing callback, NACK or driver error terminate within the main-serviced transaction
budget. Cancellation retires IRQ/buffers and reinitializes only the I2C peripheral;
no MCU reset, bit-banged bus clear or automatic XSHUT retry.

A failed initial enumeration or device power reset/address loss requires explicit
qualified-off re-enumeration, not an endless boot retry. The application maintenance
API `icr_stm32_obstacle_reinitialize()` checks real output registers, PI off,
stationary, no authority/command and no unrelated fault; it invalidates both old
clearances before XSHUT changes, retains monitor lifecycle and sample ordering.
It is never called automatically on failure and adds no UART command or K0 behavior.
Its host test invokes the API directly; an operator-facing maintenance invocation
must be selected in the later approved bring-up procedure, not invented as a shell
command now. Ordinary runtime read/quality recovery needs no such request.

Thresholds and freshness are explicit required candidate inputs: front/rear block
mm, clear margin, stale_ms and verified IO mode. Host values100/150mm and500ms are
**fixtures only**. Select live values from validated speed × worst detection delay
+ measured stop distance + sensor/body-edge offset and uncertainty; clear threshold
must exceed block threshold. Current two-beam mounting cannot establish full pivot
swept-side/corner protection. Turns remain allowed by the approved policy, with
that limitation explicit; no claim of physical90° accuracy or complete protection.

## Proposed wiring — not electrically accepted

| Connection | Front GY-530 | Rear GY-530 | Prerequisite |
|---|---|---|---|
| VCC | Conditional regulated logic3.3V | Same verified rail | Identify actual regulator/input/dropout and IO circuit first; never motor VM |
| GND | Common logic GND | Same | Verify topology/supply return and preserve existing grounding |
| SCL | PB8 / I2C1_SCL AF4 | Shared PB8 | nRF_IRQ/socket branch must have no conflicting load |
| SDA | PB9 / I2C1_SDA AF4 | Shared PB9 | Audit combined external pull-ups and rail/edge levels |
| XSHUT | PC4 | PC5 | Open-drain LOW/release, no internal pulls or push-pull HIGH; PC5 TFT PEN/R17 loading unverified |
| GPIO1 | Unconnected | Unconnected | Scheduled data-ready polling |
| 7-bit address |0x30 |0x31 | Boot default0x29, individual XSHUT sequence |

HAL addresses0x52/0x60/0x62 are shifted once by the adapter. Preserve PA2/3 UART,
PA13/14 SWD, PA0/1 and PA6/7 encoders, PD12/13 PWM, PD0..4 motor and PE4 K0.
Use verified GPIO labels/continuity, not conflicting historical header numbering.
PA5 retains its diagnostic LED role with the obstacle warning pattern above.

PB8/PB9 AF4 is documented for STM32F407; actual board loading is not established
by that alternate-function table. [STM32 datasheet](https://www.st.com/resource/en/datasheet/stm32f407ve.pdf).
The F4VE reference shares PB8/nRF IRQ and PC5/TFT PEN through R17, but actual
population/revision needs inspection. [Reference schematic](https://stm32-base.org/assets/pdf/boards/original-schematic-STM32F407VET6-STM32_F4VE_V2.0.pdf).
ST specifies chip AVDD2.6–3.5V and powered-XSHUT requirements; breakout input and
pull-up rails cannot be inferred from module name. [VL53L0X datasheet](https://www.st.com/resource/en/datasheet/vl53l0x.pdf).
Separate XSHUT/address initialization follows [ST AN4846](https://www.st.com/resource/en/application_note/an4846-using-multiple-vl53l0x-in-a-single-design-stmicroelectronics.pdf).

## Operator inspection checklist — no energizing authorization

Before final wiring approval, provide:

1. Sharp **front/back photographs of both modules**, all IC markings, labelled
   header pads, solder joints and any address/pull-up/regulator components.
2. Board revision and clear photos of STM32 headers, nRF socket, TFT/PEN area,
   existing wires and proposed PB8/PB9/PC4/PC5 routes. Confirm attached socket loads.
3. With all supplies disconnected: continuity GPIO-to-header/net, shared branches,
   shorts and resistance paths for SDA/SCL/XSHUT to likely rails/GND. DMM in-circuit
   readings alone may be ambiguous; identify resistor networks from traces too.
4. For a **separately approved limited logic-power check**: module input and actual
   sensor/internal rails, SDA/SCL/XSHUT HIGH/LOW levels, combined pull-ups/current
   headroom, and bus rise/edge quality if uncertain. No5V or regulator/level-shifter
   assumption. Never drive XSHUT HIGH while its sensor rail is absent.
5. Photos/sketch of front/rear mounts: height, orientation, lens-to-body-edge
   offsets, intended target region, floor/frame/wheel obstructions, cable routing
   and any optical cover. Record dark/small/angled-target and ambient limitations.

These are missing physical facts, not a request for another generic diagnostics
campaign. Current approval covers software only. No numeric physical result exists.

## Consolidated verification gates

1. **Current software review:** inspect source, pinned licenses and results in
   [M10.3 evidence](evidence/M10_3_OBSTACLE/software_20261217_01/). New normal and
   sanitizer native executions cover dual init/address/order/time/error/deadline,
   both policies, all four directions, active STOP/no restart, real ICR/HAND/VOICE
   admission and PWM boundaries, warning/recovery, communication/motor protection.
   Official SDK check is host `-fsyntax-only`, not a target build/executable test.
2. **Electrical/config review, VM off:** resolve checklist; choose measured/reviewed
   operating thresholds/freshness and explicit policy. Prepare an isolated VM-OFF
   candidate with the tested tool. Do not run a firmware build without approval.
3. **Separate build/deployment approval:** one STM32 candidate; warnings/artifact
   identity and UART/service/I2C execution budgets reviewed. Retain exact RF4 image
   and every prior checkpoint. Hand/Bridge/Voice unchanged. No build performed now.
4. **One bounded operator sensor/VM-OFF integration session after approval:** verify
   each identity, dual addresses, near/far reference targets, range quality/cadence,
   independent invalid/stale/disconnect warnings/healthy-peer protection, ordinary
   fresh-data recovery and one necessary explicit off-state reinit if applicable.
   Check blocked idle command creates no START, central masks/STOP/epoch/no restart,
   both-source shared gates and report/LED. Keep output physically inhibited.
   Batch necessary cases in one evidence session; stop on an unexpected behavior.
5. **Review before powered obstacle demonstration:** only missing obstacle-induced
   stopping/recovery and then separately approved no-rider ground stop/coverage/
   angle measurements. Physical cutoff, power/mechanical gates remain mandatory.
   Do not repeat accepted powered direction trials for a cleaner historical label.

Keep English recognition, continuous Forward/Backward under existing limits,
90° odometry turns and two drive encoders without an independent measuring wheel.
Record original-assignment differences honestly. Ground distance/angle verification
uses an external reference. System arbitration/fault/reliability, power/mechanics,
physical obstacle envelopes and final release evidence remain mandatory M10 work.
