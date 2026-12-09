# M7.3F — Closure and checkpoint readiness

2026-12-09. Recommended closure: **Conditional Hardware PASS — Unloaded Bench,
Encoder-derived Motion Verification.** Checkpoint review pending;not staged/committed.
Branch `feature/demo-runtime`,HEAD `9294c9953d1175d6d5cd53c6bac09caa99a1455a` unchanged.
[Reproducible verification](evidence/M7_3F_CLOSURE/verification.json),
[trial metrics](evidence/M7_3F_CLOSURE/trial_metrics.csv),
[1053-record time series](evidence/M7_3F_CLOSURE/timeseries.csv),
[data/plotting instructions](evidence/M7_3F_CLOSURE/README.md),
[readiness gate](evidence/M7_3F_CLOSURE/readiness.json).

## Verification levels and artifact identity

A/B+C design/core,host verification,D isolated STM32 builds and E-A VM-OFF hardware
remain their existing accepted results. E powered traces now establish unloaded
encoder-derived control/crossing/settling observations. They do not establish
independent physical angle,ground accuracy,loaded tracking or startup reliability.
F only reads/recomputes evidence and updates documentation/checkpoint tooling.
No firmware behavioral change,PI tuning,startup boost,flash/reset/motion or new
hardware trial. No full regression/rebuild was necessary:the four artifacts and
firmware sources retain their accepted identities. No advisor approval is asserted.

| Artifact | SHA-256 |
|---|---|
|Logic ELF|`696631a60c0ecf4523d684da18b9ca42af097476bcec5efc1455a00ec6414f8b`|
|Logic BIN|`364b4258a52426f96e16120e28ed4a00ea7e8c0dec64d7c85406123433d09788`|
|Powered ELF|`7573c507723e712835df0bf50bf3d59f3252308f68c5934249e03194e63e9ecc`|
|Powered BIN|`51d0f13e5e19ddb3a5ef88c4b75e33c939849ef4906f799d58a931f71dc9556a`|

Exact artifacts remain under the ignored durable local
`firmware/stm32_controller/M73_Motion_Powered_Bench/readiness_20261209_v1/artifacts/`.
ABI0x00070301;Logic1/VM0 uses SYNTHETIC0.172m;Powered2/VM1 uses operator-measured
0.120m/revision2.43mm diameter and1400CPR remain nominal,not calibrated effective
ground geometry.30RPM,Kp4/Ki10,200permille/CCR160 cap,20kHz PWM,10ms acquisition,
100ms speed window and20ms PI are unchanged. Minimum powered turn request1896ms.

## Evidence inventory and trial matrix

E-A's4 existing traces/333 records remain unchanged and are reverified by their
existing verifier. F does not duplicate their raw/decoded evidence. Seven unique
powered traces add720 records:total11/1053. Two powered boot sessions are distinct;
P1-G1 and P2-G1 are not duplicate generation1 trials. Original copies/diagnostics
stay local,with acquisition mapping and integrity manifests.

Counts below are normalized running displacement to the first termination record;
coasting counts are excluded. Durations are firmware START-to-output-termination
intervals,not independently measured mechanical travel or STOP latency.

|Trial|Intent/outcome|Request / active ms|Records|Running A/B counts|First signed5RPM A/B ms|
|---|---|---:|---:|---|---|
|P1-G1|FORWARD,deadline TIMEOUT5→FAULT7|500/500|71|+116/+189|320/100|
|P2-G1|FORWARD,STOPPED3|2000/967|94|+407/+445|240/80|
|P2-G2|BACKWARD,STOPPED3|2000/949|94|−394/−432|260/80|
|P2-G3|short LEFT,STOPPED3|2000/810|87|+335/−353|80/80|
|P2-G4|short RIGHT,STOPPED3|2000/951|94|−407/+433|80/80|
|P2-G5|LEFT90,COMPLETED4|3000/1842|141|+968/−998|260/80|
|P2-G6|RIGHT90,COMPLETED4|3000/1833|139|−967/+994|180/80|

Every record is checked for ABI/geometry,complete/no-drop recording,target and
single electrical mapping,right−raw/left+raw normalization,duty/CCR bounds,paired
valid/fresh encoder data,20ms recorded PI updates and output/PI inhibition after
termination. Raw32/16-bit counter differences agree with accumulated raw counts.
Counts independently reproduce signed center displacement/accumulated heading.
PI enables increment once per wheel/run within each boot session. No commanded
reversal after crossing. STBY/PWM checks concern commanded/register states,not an
independent electrical measurement.

## Deadline protection and recovery

P1-G1 removes output at exactly500ms with STOPPING6/reasonTIMEOUT5. First recorded
both-zero estimator RPM is203ms after termination. At893ms from START the200ms
stationary dwell is satisfied and state becomesFAULT7/reason5/fault512(M73_F_MOTION).
Recorder complete1,dropped0;running counts116/189,coasting15/21,total131/210.
This is **deadline-protection PASS**,not a successful active STOP trial. Its original
fault outcome and failed active-STOP expectation are retained,not relabelled.

The recovery log records MCU software reset. Operator's procedure kept VM disconnected;
the log alone does not prove physical wiring. New boot/capture reset tick,trace
generation and PI enable counts,remain disabled with zero output/faults and valid
physical geometry. Independent recovery checks24/24 PASS. The bench does not expose
core `motion_reset_fault` as an external command;no runtime fault-clear support is
claimed. P2 begins a new counter/odometry/generation namespace after this reset.

## Turn completion,contribution and overshoot

Short LEFT final relative heading+33.7242857143°;short RIGHT−40.6810714286°.
Neither crosses90° or reports COMPLETED. Their negative overshoot fields are target
shortfall after STOP,as already established in E-A.

|Automatic trial|Crossing relative|Final relative|Normalized overshoot|Post-termination counts|Total counts|
|---|---:|---:|---:|---|---|
|P2-G5 LEFT|+90.5764285714°|+93.2946428571°|+3.2946428571°|+29/−30|+997/−1028|
|P2-G6 RIGHT|−90.3460714286°|−93.2485714286°|+3.2485714286°|−31/+32|−998/+1026|

Original radians remain in raw/JSON/metrics:LEFT crossing1.580856903268892,
final1.6282986923293519,overshoot0.05750236553445531;RIGHT crossing−1.5768364126705483,
final−1.6274945942096837,overshoot0.05669826741478712.
Independent calculation uses `scale=pi*D/CPR`,
`relative_yaw=(delta_right*scale_right-delta_left*scale_left)/track`.
This reproduces crossing/final radians and degree conversions. Trial-relative yaw
subtracts captured START heading. RIGHT's final accumulated boot yaw is only
−0.1198106198306537rad;that must not be mistaken for its−1.6274945942096837rad turn.

Minimum each-wheel directional contribution is `pi*track/8`=0.047123889804m,
488.372093counts-equivalent with nominal parameters. At crossing,LEFT contributions
are99.1048%/102.1762% of ideal per-wheel travel;RIGHT99.0024%/101.7667%. At final,
LEFT102.0738%/105.2476%;RIGHT102.1762%/105.0429%. All independently exceed50% for
both wheels at both points. Both traces record crossed1,output removal at crossing,
stationary settling,COMPLETED4,DISABLED0,faults0. This proves the recorded encoder-
derived algorithm result,not independent physical90-degree orientation accuracy.
Only one full completion per direction exists;no statistical repeatability claim.
Physical operator confirmation of automatic stopping was **not explicitly supplied**.

## Startup mismatch and final safety

Right A reaches the recorded signed5RPM estimator threshold later than Left B in
5/7 trials,by220/160/180/0/0/180/100ms respectively. Thresholds are sampled/windowed
speed observations,not exact mechanical startup latency. Root cause is unresolved;
M7.2's intermittent one-wheel startup failure is not invalidated by successful M7.3
trials. No early automatic startup/no-motion protection was added or demonstrated.

Final safety check39/39 PASS:frames50/51 ticks969942/972947,elapsed3005ms,
samples96993→97294 each(+301),feedback ages8/3ms. Inferred sample-time
difference is3010ms;3010+(3−8)=3005ms matches the snapshot tick difference. Normalized positions stay−56/+93,
raw positions/odometry unchanged. StateDISABLED0,live reasonSTOPPED3,faults0,
permit112=odom-valid/turn-crossed/final-heading-valid diagnostic bits only;drive,
logical driver and STBY permits cleared. Trace generation/ACK6,recorder ready1,
PI enables6/6,targets/RPM/duty/CCR0,encoder flags15/errors0.

Trace6 completed before its final capture and the much later safety STOP.
ACK retrieves the same immutable COMPLETED trace. The live STOPPED reason does not
invalidate its saved COMPLETED result. Encoder-zero settling is not an independent
mechanical stopping-time measurement. Software cycle maxima remain cumulative
observations,not WCET/CPU utilization/peak stack.

## Reproduction,retention and checkpoint gate

Executed offline:

```sh
python3 docs/testing/evidence/M7_3E_A_VM_OFF/verify.py --local
python3 docs/testing/evidence/M7_3F_CLOSURE/verify.py --local
python3 tests/motion_bench/check_profile.py
python3 tests/motion_controller/check_isolation.py
```

All pass;no firmware build/full regression/hardware interaction. Two isolation
checkers previously treated moving HEAD as the19-profile pre-M73 baseline,which
would misclassify21 profiles after committing M73. Their old-profile comparison is
now pinned to accepted M7.2 commit9294c995… only. Targeted checker validation passes;
no firmware behavior/configuration or artifact changed. Historical source manifests
remain historical;current documentation/checker evolution is reported separately
from corruption,and their original checksums are not rewritten.

F's compact package adds only seven unique raw+decoded powered traces,48 essential
raw frames,mappings/summaries/verifier and CSVs. E-A is reused by reference. Complete
2206 originals/9048689bytes remain unchanged in the durable local acquisitions root.
Ordinary ELF/BIN/build/CLI/intermediate acquisition files are not proposed for new
Git inclusion. Exact candidate counts/bytes and preserved files are in readiness.json;
existing unrelated IDE metadata stays unchanged/unstaged. No ignore/attribute changes.
Review the eventual complete M7.3 allowlist before staging;do not indiscriminately
add existing repetitive software audit logs or the ignored local archive.

Proposed future commit message:

`M7.3 Differential drive and odometry conditional hardware pass`

**Ready for checkpoint review,not permission to stage/commit/push.** All accepted
A–E implementation/docs/compact evidence dependencies must be included in that
reviewed checkpoint. M1–M7.2 history and existing E-A candidate are preserved.

## Mandatory ground-motion gate

All powered observations are unloaded. No independent physical orientation,
ground-motion accuracy,loaded tracking or effective rolling geometry calibration.
Source transients/dynamic current/loaded capability remain insufficiently measured.
Battery supplier advertises overcharge/overdischarge/short protection;discharge OC
threshold/continuous-current/full-path adequacy remain unverified,no external fuse.
Retain existing source-protection gate and procedural deviation. Gen12 late count
discrepancy,production integration and unmeasured timing/stack limits remain.

Before ground motion,M7.4 must address bounded startup/no-motion monitoring,
appropriate wheel mismatch detection,global safe shutdown and explicit recovery/rearm,
with source/loaded assessment. M7.4 is not implemented here. No independent measuring
wheel/AS5600/I2C cross-check architecture is introduced. No ground motion authorized.
Stop at readiness review;await authorization before staging or committing.
