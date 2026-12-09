# M7.4 closeout — Motion Monitoring & Fault Handling

10/12/2026 · **M7.4 — Conditional Hardware PASS: Motion Monitoring & Fault Handling;
Motor Startup Reliability Blocker Open.**

Scope: unloaded isolated STM32 bench, operator-run Stage A/B, followed by offline
verification only. This is not unconditional motor/ground/full-system acceptance.
Baseline `feature/demo-runtime`, HEAD `ab0494c6877bf87784436733383d42da0b1ad468`.
M7.4A design, B portable core and C/D integration/build reports retain historical
pre-hardware review statuses; this document is the primary current closeout.

## Implementation, configuration and provenance

Unchanged thresholds: startup signed≥5RPM,≥60ms and≥6 directional counts before440ms;
running signed<2RPM/200ms; normalized mismatch>8RPM/300ms with1000ms grace;
wrong signed<−2RPM/100ms plus≥4 reverse counts; recovery stationary≥200ms.
PI Kp4/Ki10, duty cap200permille; no gain/limit/boost/monitor change in closeout.
Fault → shared STBY LOW, CCR1/2=0, both PI/I/effort off, authorization revoked,
Motion Controller fault and monitor reason/wheel latched. CLEAR requires explicit
sequenced action, fresh valid stationary data, outputs/authority off, no other fault,
saved complete trace/ACK; success DISABLED then fresh ARM/START. No automatic resume.
Synthetic injection is VM0-only; production/Grant/Epoch remain separate authority.

Build evidence reused: both C/D profiles0 errors/0 warnings, ABI0x70401, status528B,
record336B, trace header208B, capacity300. No firmware rebuild/flash in E.
Original operator flash logs record verified downloads/software reset for both
profiles; all acquisition ELF hashes match the four archived artifacts. Attribution
uses these exact local files/logs and operator account, not a new target readback.

| Tested artifact | SHA-256 |
|---|---|
|Logic ELF|`912095470242fe6b8de7808bf6c52c8efa29b5361fb48cafa4ddba944099991b`|
|Logic BIN|`e5ce5a6bcbf809fdadc076a8bb7a09c264dbf2b2be807c5d3cc7e990b5f7dddf`|
|Powered ELF|`746de8415f876dcea615eb6b295e1c00d7fed79ba27538ad01bb3a9a36253150`|
|Powered BIN|`12232b1e08e8cc636a7314c59156f443fc0e47579d52c3cba62e1901185d1570`|

Nominal wheel43mm/1400CPR; powered track0.120m operator-measured. Provenance flags
are not independent geometry/power calibration. Operator reports unloaded wheels,
STBY–GND0V during powered-profile boot with VM disconnected, fuse installed **before
Stage B**. No external fuse in M6–M7.3 or M7.4 Stage A. Fuse rating/type/location and
protection coordination were not provided; installation does not establish dynamic
supply/BMS/buck adequacy. See [current power timeline/gate](../hardware/POWER_PROTECTION_STATUS.md).

## Stage A — hardware execution, synthetic feedback, VM OFF

| Generation / selector | Verified result | Trip from START | Mask / confirmed | Records |
|---|---|---:|---|---:|
|A-G1 /2|STARTUP_FAILURE A|440ms|1 /2|48|
|A-G2 /3|RUNNING_NO_MOTION A|1100ms|1 /3|81|
|A-G3 /4|MISMATCH|1321ms|3 /3|92|
|A-G4 /5|WRONG_DIRECTION A|120ms|1 /2|32|
|A-G5 /1|Healthy synthetic TURN_LEFT COMPLETED|—|RUNNING/confirmed3|142|

**5 unique traces /395 records.** All complete, no dropped records and each ACK
verified. At faults both PI disabled, CCR0, driver/STBY off and effective authority0;
trip/off share a software tick, latched throughout every remaining recorded frame.
Four successful explicit CLEARs increment count0→4, preserve generation/ACK and
leave DISABLED/authorization generation+deadline0. Three invalid recovery attempts
are **STOP-blocked**, selectors2,3,5 (generations1,2,4); `clear_rejected` stays0 because
STOP prevents command processing. No separate selector4 denied CLEAR claim.

Healthy synthetic left turn crosses/settles at encoder-derived **90.45°**, with no
monitor fault and final idle STOP/safe state. This demonstrates the firmware path
on the board with injected counts, not real motor/encoder electrical fault validation.

## Stage B — powered unloaded bench, real encoder feedback

Boot/idle: profile2/allow_vm1/injection0, configured geometry, encoder positions
unchanged, init1, faults0, no active authority/PI/CCR. STBY0V is operator measurement;
software off fields alone are not electrical feedback.

| Trial | Motion result | Monitoring/safety result | Records |
|---|---|---|---:|
|B-G1 FORWARD|Both motors rotated; right starts later per operator|RUNNING/confirmed3; active STOP before deadline; no fault|94|
|B-G2 TURN_LEFT|**Motion FAIL:** left rotates, right does not start|STARTUP_FAILURE A; both outputs safely inhibited in software|48|
|B-G3 TURN_LEFT retest|**Motion FAIL again**, same operator observation|STARTUP_FAILURE A; final FAULT_LATCHED, ACK3|48|

**3 unique traces /190 records.** All complete, no drops, ACK1/2/3 observed.

B-G1 START349841, STOP initiation350777: **936ms**, before2000ms deadline. This is
START-to-STOP time, not STOP response latency. At STOP frame counts381/419, later
final411/448, RPM0/0 and CCR0/0. Requested-direction5RPM first observed A220/B80ms;
strong startup confirmed A280/B140ms. These are estimator/record-grid observations,
not exact mechanical startup times. Final encoder position is not independent
physical stop timing; small post-STOP count reversals remain in the unedited trace.

| Powered failure detail | B-G2 | B-G3 |
|---|---:|---:|
|START tick|497845|920357|
|Trip/software off tick|498285|920797|
|Detection|440ms|440ms|
|Reason / wheel / confirmed mask|STARTUP_FAILURE /1 /2|STARTUP_FAILURE /1 /2|
|A/B counts at trip relative to START|+1 /−158|+1 /−158|
|Peak recorded A logical duty|198‰|**197‰**|
|A compare at that peak|158|157|
|A peak integral|78.0000076‰|77.5714340‰|

The full Gen3 raw trace independently shows duty126‰ at20ms, rising to197‰ at260ms,
remaining197‰ through420ms, then0 at440ms. It never records198‰ or200‰. Gen2 records
198‰ by260ms, small duty changes around a one-count A excursion, then0 at440ms.
No inferred unrecorded PWM trajectory or root cause. Both trips are before3000ms
run deadlines. Tiny A count excursions do not establish requested-direction startup
or contradict the operator's no-visible-rotation observation.

Every recorded fault/tail frame shows CCR0, PI disabled/I0, authority/driver/STBY off
and unchanged monitor latch. Software safe-off time equals monitor trip; no electrical
or mechanical shutdown latency measurement is implied. B-G2 CLEAR succeeds at835698:
DISABLED/faults0, authorization generation/deadline0, clear_count1, ACK2, no restart.
B-G3 remains latched through final ACK at1029513, clear_count1. No subsequent archived
CLEAR/START; operator explicitly confirms no further movement or CLEAR. **Neither
powered TURN_LEFT run is successful motion completion.**

## MOTOR-STARTUP-01 — OPEN, blocks powered full integration/ground motion

**Intermittent/reproducible right motor startup failure under current bounded PWM.**
M7.2 Gen9 one-wheel failure, M7.3 repeated A startup delay, M7.4 healthy FORWARD and
two consecutive powered TURN_LEFT failures are preserved. Current200‰ cap,440ms
startup bound and unchanged Kp4/Ki10 can detect and remove asymmetric drive commands; they do not
make startup reliable. Monitoring/function safety response passes conditionally,
while both powered pivot motion attempts fail.

Root cause UNVERIFIED. Possible causes: insufficient initial torque at current cap,
mechanical friction/motor variation, wiring/contact resistance, driver behavior or
dynamic supply voltage/current limitations. These are hypotheses. Next corrective
work must be bounded: characterize motor/driver/wiring/source voltage+current and
startup threshold under reviewed protection; only then review a controlled Startup
Boost if warranted. **No boost, gain, cap or timeout change now.** This blocker gates
full powered system integration and ground movement; it does not block M8 sensor/
logic development with motor VM physically disconnected.

## Evidence, verification and thesis reuse

Combined **8 independent traces /585 records**, not21 acquisition copies. Preserved
69 unique frozen snapshot payloads with publication-counter/cookie proofs, original
trace BIN bytes (stored `.raw`), original decoded JSON/CSV, flash/acquisition logs,
operator account and exact ELF/BINs. Curated package:
[manifest](evidence/M7_4E_CLOSEOUT/manifest.json),
[source/provenance](evidence/M7_4E_CLOSEOUT/sources.json),
[verification](evidence/M7_4E_CLOSEOUT/verification.json).
Full1554-file/6125712-byte archive, including intermediate/duplicate acquisitions,
stays at `firmware/stm32_controller/M74_Motion_Logic_Bench/hardware_evidence_20261209/`.
Its immutable local manifest is in `.../M74_Motion_Logic_Bench/closeout_20261210/`;
path/hash/counts are in sources.json. No unique raw evidence deleted; no sole/tmp copy.

```sh
python3 docs/testing/evidence/M7_4E_CLOSEOUT/verify.py
python3 docs/testing/evidence/M7_4E_CLOSEOUT/verify.py --local
make -C tests/motion_monitor test sanitize replay replay-sanitize
make -C tests/motion_fault_bench test sanitize
make -C tests/control test sanitize
```

Current normal+ASan/UBSan/float-cast-overflow: core16groups/2600checks per mode;
integration VM0 24390 and VM1 fake-HAL3909 checks per mode,5 helper tests; C replay
234cases/936 parity checks per mode. Control25tests/22132checks per mode. Direct PI
units20cases/1956944checks per mode pass. The original PI wrapper first fails its
obsolete21-profile assertion (now23), retained in log; direct binaries plus the new
profile checker provide actual regression coverage. No claim that that wrapper
passed. Two M74 isolation checks now pin accepted M7.3 baseline rather than mutable
HEAD, checking all21 old configuration XMLs/ioc plus only2 authorized additions;
pre-E checker bytes remain in `historical_checkers/`, matching B/CD manifests.
No old requirement is dropped, no firmware behavior changed. M7.3F local preservation
verifier passes all11traces/1053records,2206 originals/four tested ELF/BIN identities.

[585-row timeseries](evidence/M7_4E_CLOSEOUT/timeseries.csv),
[trial metrics](evidence/M7_4E_CLOSEOUT/trial_metrics.csv),
[69-frame recovery/ACK timeline](evidence/M7_4E_CLOSEOUT/snapshot_timeline.csv).
CSV retains recorded grid/order, count signs, failed trials and post-stop tails;
no interpolation, smoothing or independent physical-motion inference.

| Later thesis figure | Actual numeric source / plotting fields |
|---|---|
|Fault detection timing|trial_metrics: trial_id,active_duration_ms,monitor_reason; exclude A-G5/B-G1 as fault trials|
|Forward targets/RPM|timeseries B-G1: elapsed_ms,A/B_target_rpm,A/B_measured_rpm|
|Forward duty/STOP|B-G1 A/B_logical_duty,compare,permit_flags; mark936ms as STOP initiation|
|Failed pivot duty versus RPM|B-G2/B-G3 elapsed_ms,A/B_logical_duty,A/B_measured_rpm; retain440ms trip and tail|
|Both failure count histories|B-G2/B-G3 A/B_delta_counts_from_START; distinguish +1 jitter from established motion|
|Latch/off/recovery|snapshot_timeline: profile,tick,monitor state/reason/trip/off/clear,CCR,permit,ACK; separate boot sessions/stages|

Plot recorded points; any connecting line is presentation only, not extra measurements.
The frozen/periodic record does not prove the entire continuous electrical trajectory.

## Limitations and M8 handoff (proposal only)

Physical fault coverage is **startup failure only**. Running loss/mismatch/wrong
direction are synthetic-on-board plus host verification. No powered successful
pivot completion with M7.4, loaded tracking, trajectory/independent angle accuracy,
formal WCET/peak stack, source dynamic/protection adequacy, stopping distance or
production end-to-end acceptance. Gen12 late count discrepancy remains open.
Monitor cannot independently detect all wheel slip/body-motion discrepancies.

Proposed M8, VM physically OFF initially; no implementation in E:

1. **M8.1 identify/audit:** obtain actual front/rear sensor model/board markings,
   supplier datasheet, receipt/available quantity, supply and output voltage/topology,
   interface/address possibilities, mounting/coverage, board header access/loading.
   Do not assume HC-SR04/ToF model, pins, pull-ups, I2C addresses or distance thresholds.
2. **M8.2 acquisition:** minimal non-blocking driver/timestamps/validity/error reporting,
   then real distance measurements/timeout tests, still VM OFF.
3. **M8.3 monitor:** direction-relevant inhibition, relevant obstacle → safe STOP,
   stale/invalid feedback handled conservatively; threshold/persistence chosen from
   actual coverage/measurements. No automatic restart on clearance, explicit rearm.
   Pivot swept area/front+rear relevance needs a conservative reviewed policy.
4. **M8.4 integrate/checkpoint:** report into existing STM32 Motion/Safety authority,
   preserve STOP/Grant/Epoch and global inhibition; focused host/VM-OFF validation.
   Powered full integration requires MOTOR-STARTUP-01 resolution and source approval.

Reserved resources reviewed from actual `.ioc` plus custom bench drivers (the `.ioc`
alone omits motor/encoder configuration): PD0/1 AIN,PD2 STBY,PD3/4 BIN,PD12/13 TIM4
PWM20kHz; PA0/1 TIM2 encoderA,PA6/7 TIM3 encoderB; PA2/3 USART2 Bridge; PA13/14 SWD;
PA5 remains diagnostic-reserved despite removed external LED. TIM2/TIM3 encoder and
TIM4 PWM must not be reassigned. No STM32 I2C/SPI sensor instance is configured by
current application/ioc. Other buses/pads may be candidates, not physically verified
availability. Select only after sensor electrical/header/conflict audit; bench UART
being idle does not release production USART2. Do not revive AS5600/measuring wheel.

**Closure decision:** evidence supports the conditional monitoring/recovery
classification and focused checkpoint, with motor startup blocker prominently open.
No new hardware operation/flash/SWD/motor command, source tuning or push in E.
No M8 implementation automatically begins; M8.1 audit is the recommended next task.
