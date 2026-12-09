# M7.3E-A — VM-OFF hardware verification

Offline closure review2026-12-09. **VM-OFF Hardware PASS (Stationary Feedback,
Logical Motion Verification).** Stop at E-A closure review;E-B/M7.4 not started.
Branch `feature/demo-runtime`,HEAD `9294c9953d1175d6d5cd53c6bac09caa99a1455a`.

[Recomputed summary](evidence/M7_3E_A_VM_OFF/verification.json),
[thesis time series](evidence/M7_3E_A_VM_OFF/timeseries.csv),
[method/data dictionary](evidence/M7_3E_A_VM_OFF/README.md),
[offline verifier](evidence/M7_3E_A_VM_OFF/verify.py).

## Scope and identity

Operator-confirmed conditions:STM32F407 at configured16MHz,Logic profile1/allow_vm0,
VM physically disconnected,real encoder C1/C2 disconnected from PA0/PA1/PA6/PA7.
Firmware reports ABI0x00070301,synthetic track0.172m,nominal43mm/1400CPR per wheel,
Kp4/Ki10,target30RPM,cap200permille,acquisition10ms and PI20ms. Physical track0.120m
is operator-measured and reserved for Powered Bench;it was not applied to E-A.
Nominal diameter/CPR and effective loaded geometry are not precisely calibrated.

Artifacts hash-match without rebuilding:

| Artifact | SHA-256 |
|---|---|
| Logic ELF |`696631a60c0ecf4523d684da18b9ca42af097476bcec5efc1455a00ec6414f8b`|
| Logic BIN |`364b4258a52426f96e16120e28ed4a00ea7e8c0dec64d7c85406123433d09788`|

The original `m73-logic-flash.uEw4fa.log` records download and verification success
with CubeProgrammer2.23.0. It names the Logic ELF;operator confirmation and matching
acquisition metadata/current hashes link the artifact. This is not a separate
hashed full-flash device dump. Its3.29V is probe-reported,not an independent voltage
measurement in E-A. Original log stays local,with hash/extraction in the candidate.

No new hardware command/flash/reset/halt or motor command was executed for closure.
All SWD/flash evidence was previously acquired by the operator. Register/commanded
CCR0 and STBY0 are verified;**no independent physical PWM/STBY measurement** is
claimed. `motor.enabled` is a logical driver state,not physical motor feedback.

## Four unique trials

The time column is firmware-recorded logical-run duration `termination_ms-start_ms`,
not observed physical motor travel or measured STOP latency.

| Gen | Intent | Requested ms | Recorded active ms | Records | Peak logical A/B permille | Electrical A/B permille | Result |
|---|---|---:|---:|---:|---|---|---|
|1|FORWARD|1000|943|84|+198/+198|−198/+198|STOPPED3|
|2|BACKWARD|1000|881|81|−198/−198|+198/−198|STOPPED3|
|3|TURN_LEFT|3000|959|84|+198/−198|−198/−198|STOPPED3|
|4|TURN_RIGHT|3000|958|84|−198/+198|+198/+198|STOPPED3|

All333 records were decoded from raw bytes and checked. Correct target signs and
single electrical mapping,zero estimator RPM/raw+normalized counts/odometry,
CCR1/2=0 and STBY command0 throughout. Active PI update records show dt20ms and
P120permille;integral rises to78.00000762939453permille (float value,approximately78),
with logical duty reaching198 within cap200. No faults or dropped records.
This is expected stationary-feedback VM-OFF behavior,not physical speed tracking
or proof that a no-motion fault detector exists.

Frozen before/ARM/active/STOP/final/ACK frames show both PI enable counts increment
exactly once per run:0→1→2→3→4. ARM alone remains off. Active-before snapshots and
trace transition to STOPPING6 then DISABLED0 demonstrate logical active STOP.
At/after recorded termination,targets,P/I,duty,CCR and PI enables are cleared.
All four completed recorders finish with reasonSTOPPED3 and final stateDISABLED0.
Completed recorder does not mean completed motion/turn. ACK matches each trace
generation;the next run sees previous ACK. The11 original trace copies hash to
4 unique traces;retrieval/ACK copies match exactly. Seven copies are redundant,
not extra trials. Five standalone later STOP snapshots add no independent trial.

## Interrupted-turn interpretation

Actual source uses `progress_rad=turn_sign*relative_heading_rad`,then at settling
completion `overshoot_rad=progress_rad-pi/2` for a turn. Both interrupted turns
have relative/crossing/final heading0,turn_crossed0,pending results{0,3} and
overshoot field range[−pi/2,0]. At zero progress,−pi/2 means direction-normalized
remaining target shortfall after STOP. It is not measured physical overshoot,
unintended reverse rotation or a−90-degree movement. No reasonCOMPLETED4 exists
and no actual90-degree turn completion is demonstrated. Firmware is unchanged.

## Final stationary pair

| Field | Snapshot33 | Snapshot34 |
|---|---:|---:|
|Tick ms|966210|969153|
|Publish sequence|66|68|
|A/B sample count|96621|96915|
|Feedback age ms|0|3|
|Stationary ms|109260|112200|
|Trace generation / ACK|4/4|4/4|
|Trace ready|1|1|
|PI enable A/B|4/4|4/4|

Both frames:DISABLED,faults0,targets/P/I/duty/CCR0,zero raw+normalized positions,
zero odometry/heading. Tick difference2943ms,294 new samples per wheel and2940ms
stationary increment are consistent with configured10ms acquisition plus3ms age.
These observations do not establish a measured hard real-time deadline.

## Observed target timing

| Cumulative diagnostic maximum | Cycles | Converted µs at configured16MHz |
|---|---:|---:|
|Main-loop step excluding diagnostics|27531|1720.6875|
|Motion processing|5454|340.875|
|PI processing|766|47.875|
|Diagnostics/publication scope|16096|1006|

Boot-only step maximum10965cycles;two subsequent initial stationary frames10966.
Cumulative step maximum after forward/backward is19706,after left/right27531.
These maxima accumulate since boot;they are not independent per-trial maxima.
Motion/PI scopes are nested within step. `publish_cycles_max` surrounds the entire
`diagnostics()` operation,including status/trace/publication work,not solely a
snapshot copy;its latest maximum is visible on a subsequent publication. Do not
sum overlapping scopes or infer simultaneous total maxima,WCET,CPU utilization
or measured peak stack. Time conversion assumes configured16MHz,not a separately
measured clock frequency. No complex profiling infrastructure was added.

## Compact evidence and reproduction

Candidate contains four original full decoded traces,four canonical raw traces,
29 essential raw frozen frames,firmware/geometry/flash references,a compact summary,
reproducible verifier and333-row CSV. `.raw` preserves original `.bin` bytes and
avoids new ignore/whitespace exceptions. CSV retains actual record spacing,SI units,
counts/RPM/permille and available timing;no interpolation or invented samples.
Its `measured_rpm` field is the firmware estimator output,not independent tachometry.
Publication maxima remain snapshot-level data rather than invented per-row values.

Original durable archive:
`firmware/stm32_controller/M73_Motion_Powered_Bench/readiness_20261209_v1/acquisitions/`.
All794 files/2911638bytes remain unchanged,including detailed read/CLI logs,
34 meaningful frames and11 trace copies. The local closure manifest hashes the
complete originals;the compact manifest hashes only the selected Git candidate.
No broad Git hygiene/reorganization or historical M7.2 evidence change was made.

Executed offline:

```sh
python3 docs/testing/evidence/M7_3E_A_VM_OFF/verify.py --local
```

It independently decodes canonical raw data,recomputes matrix/timing/final continuity,
checks the stored JSON/CSV and hashes selected evidence. All checks PASS. No firmware
changes,builds,comprehensive regressions,staging,commit or push. Repository preservation
and whitespace checks pass;unrelated IDE bytes remain unchanged and unstaged.
Candidate file count/size is reported from the final compact manifest and includes
only E-A evidence plus this report/current documentation updates,not the full future
M7.3 checkpoint or existing unrelated files.

## Remaining scope

Stationary feedback only;no actual motor motion,turn completion or independent
PWM/STBY measurement. No measured WCET/peak stack. Gen9 startup/timing/root cause,
Gen12 count discrepancy,full no-motion/persistent mismatch monitoring,source dynamics,
loaded tracking,ground/trajectory accuracy and production integration remain open.
Battery supplier advertises overcharge/overdischarge/short protection;discharge OC
threshold/continuous current/path adequacy remain unverified,no external fuse.
Retain source-protection gate/prior procedural deviation. No powered ground motion.
**M7.3E-A closure review only;do not begin M7.3E-B or M7.4.**
