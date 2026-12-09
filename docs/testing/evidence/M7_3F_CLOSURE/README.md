# M7.3F consolidated hardware evidence

**Conditional Hardware PASS — Unloaded Bench, Encoder-derived Motion Verification.**
Checkpoint review only;not staged/committed. No ground-motion authorization.

From repository root:

```sh
python3 docs/testing/evidence/M7_3F_CLOSURE/verify.py
python3 docs/testing/evidence/M7_3F_CLOSURE/verify.py --local
```

Default verification independently decodes720 powered records plus reuses the
unchanged E-A verifier for333 VM-OFF records;checks48 essential powered frozen
frames,recovery24/24 and final39/39 conditions,then reproduces JSON and CSV exactly.
`--local` additionally hashes2206 originals and four ELF/BIN artifacts,and compares
canonical raw bytes with acquisition sources. No build/probe/motion/Git commands.
`--write-derived` only regenerates this package's owned JSON/CSV after checks.

## Contents and identity

`traces/` contains7 unique original powered decoded JSON files and byte-identical
`.raw` copies of their original `.bin` payloads. `snapshots/` contains48 raw464-byte
frames selected for boot,reset recovery,before/ARM/active/termination/final/ACK.
E-A's4 trace pairs/29 frames remain in `../M7_3E_A_VM_OFF/`;they are referenced,not
copied. Thus11 unique traces/1053 records represent333 VM-OFF+720 powered records.
Combined CSV includes derived E-A rows solely for one uniform plotting schema.

`sources.json` maps every canonical payload to the original directory,records
session/trial identities,parameters,log hashes/artifact hashes and explicit operator
conditions. Full originals stay in the ignored durable local archive:
`firmware/stm32_controller/M73_Motion_Powered_Bench/readiness_20261209_v1/acquisitions/`.
The local closure manifest hashes all2206 files/9048689bytes. Original reset/flash
logs remain local,with extracted success strings and hashes in sources.json.
Do not overwrite the old readiness/EA manifests when adding future acquisitions.

Every powered trial is keyed by **boot_session+generation**:P1-G1 is the500ms
deadline test;P2-G1..G6 follow the operator's VM-disconnected MCU software reset.
Reset is an operator operation supported by the reset log/new boot frames,not an
exposed runtime fault-clear command. Snapshot cookies/generations restart too.

The timeout test is retained as deadline-protection PASS with reasonTIMEOUT5,
finalFAULT7/fault512. It is not labelled active-STOP success. Full-turn traces have
saved COMPLETED4 results before the much later safety STOP changes the live reason
to STOPPED3;ACK copies preserve the original completed trace.

## Reproducible metrics

Active duration is `termination_ms-start_ms`,not mechanical travel time.
Running counts are first post-termination positions minus START positions;
post-termination counts are last trace positions minus that termination position.
Counts/heading are sampled firmware observations,not an independent orientation
measurement. Settled encoder-zero timing is not measured mechanical stopping time.

Per wheel scale=`pi*nominal_diameter/nominal_CPR`.
`delta_heading=(delta_right*scale_right-delta_left*scale_left)/measured_track`.
This independently checks every odometry sample and each crossing/final angle.
Turn-relative heading subtracts captured trial START heading;do not use accumulated
boot-session yaw as trial progress. Directional contribution is requested-direction
count change times wheel scale,checked independently≥`pi*track/8` for each wheel
at crossing and final. At120mm/43mm/1400CPR the nominal threshold is488.372 counts.

`first_signed_5rpm_ms` is the first recorded active estimator sample reaching5RPM
in the commanded direction. It is observation-grid/window dependent,not exact
mechanical startup latency. Right A is later in5/7 sampled powered trials;there is
no repeatability/root-cause or early-failure-protection claim. Two short pivots are
STOPPED,not completed90-degree trials. Negative short-pivot overshoot is normalized
target shortfall. Full-turn overshoot is direction-normalized excess encoder yaw.

`timeseries.csv` retains1053 rows,original order/spacing and values,no interpolation.
`trial_metrics.csv` contains seven powered trial summaries. Vector cells are JSON
arrays ordered rightA,leftB;parse them with `json.loads` when preparing paired
startup/count plots. Units are in column names
(RPM,permille,counts,ms,rad,metres);`*_us` is cycles/16 at configured16MHz. Publication
maxima occur only in snapshots,so are not fabricated as per-row data. Motion/PI
cycles are nested scopes;cumulative maxima are not WCET/utilization/peak stack.
Output/STBY fields are commanded register/software states,not independent electrical
measurements. Raw right position is negated once;left sign remains positive.

## Thesis graph instructions

Load CSV with a standard CSV reader/pandas/LibreOffice;filter **trial_id** and plot
`elapsed_ms` on x. Keep boot sessions separate and do not connect acquisition gaps.
Use original event/periodic points;any presentation line must not imply extra samples.

| Figure | Filter | Fields and interpretation |
|---|---|---|
|Forward/backward response|P2-G1,P2-G2|A/B target and measured RPM;use signed axes|
|Short pivot response|P2-G3,P2-G4|opposite targets,measured RPM,relative heading;STOPPED|
|Automatic left/right|P2-G5,P2-G6|relative heading,turn_crossed,state,outputs;one trial/direction|
|Heading versus goal|P2-G3..G6|relative heading;reference+pi/2 for LEFT,−pi/2 for RIGHT|
|Post-termination settling|each powered trial|retain rows after trial_metrics active duration;RPM,positions,CCR,state|
|Startup mismatch|all7 powered trials|bar pairs from first_signed_5rpm_ms;label estimator threshold rather than physical latency|
|Duty/speed response|any powered trial|signed logical duty and RPM on separately labelled axes;right electrical sign is inverted|
|Deadline protection|P1-G1|state/reason/fault/permit/CCR versus time;mark500ms shutdown and893ms FAULT|

Do not invent a continuous measured target trajectory or aggregate these seven
trials as statistical repeatability. Effective diameter/track are not ground
calibrated;physical automatic-stop confirmation for full turns was not explicitly
supplied. No independent physical90-degree accuracy,loaded tracking or ground motion.
M7.4 must address bounded no-motion/startup and mismatch monitoring,global shutdown
and explicit recovery/rearm before ground tests;it is not implemented here.
