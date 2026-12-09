# M7.3E-A compact hardware evidence

**VM-OFF Hardware PASS (Stationary Feedback, Logical Motion Verification).**
Closure review pending. No powered movement/90-degree turn/electrical waveform PASS.

Run from repository root,offline:

```sh
python3 docs/testing/evidence/M7_3E_A_VM_OFF/verify.py
python3 docs/testing/evidence/M7_3E_A_VM_OFF/verify.py --local
```

The first command decodes canonical raw data using the existing M73 decoder,
checks all333 records and29 essential frozen frames,and reproduces the saved summary
and CSV exactly. `--local` additionally verifies artifact identity,original acquisitions
and trace/ACK copies. Neither command builds firmware,runs regressions,invokes a
probe/helper action or changes Git. `--write-derived` regenerates only owned
`verification.json` and `timeseries.csv` after raw checks;it does not rewrite originals.

## Candidate contents and provenance

- `traces/`:four unique complete original decoded JSON files plus canonical raw
  trace bytes. `.raw` is an unchanged `.bin` payload with a different extension,
  allowing normal Git inclusion without new ignore/whitespace exceptions.
- `snapshots/`:29 raw464-byte coherent frames:boot+initial stationary pair;
  before/ARM/active/active-STOP/final/ACK for each of four runs;final stationary pair.
- `sources.json`:canonical-to-original mapping,hashes,ELF/BIN identity,operator
  configuration and local manifest reference. Raw bytes and units are preserved.
- `flash_verification.json`:compact successful flash-log extraction and original
  hash;the complete ANSI-decorated log remains local. Probe-reported3.29V is not an
  independent multimeter measurement. Log filename/operator metadata links firmware
  identity;this is not a separately hashed device flash dump.
- `verification.json`:recomputed matrix,PI/timing/stationary results and limitations.
- `timeseries.csv`:333 rows,one per original record,ordered by generation/index.
  No interpolation,deduplication of stationary samples or invented endpoints.
- `verify.py`:reproducible offline extraction/checking;`manifest.json` hashes this
  compact candidate (excluding itself). No firmware edits are part of E-A closure.

Original durable local location:
`firmware/stm32_controller/M73_Motion_Powered_Bench/readiness_20261209_v1/acquisitions/`.
All794 original files/2911638bytes are retained,including34 meaningful frozen frames,
11 trace copies and diagnostics. Those11 copies represent exactly4 unique traces;
7 redundant trace copies and5 later standalone STOP snapshots are not duplicated
in this candidate. They remain referenced/hashed locally. Failed or partial evidence
would be retained;no missing measurements are manufactured. The local manifest is
`../ea_closure_20261209/acquisitions_manifest.json` relative to acquisitions.

## CSV semantics for thesis graphs

`elapsed_ms` is each record tick minus its trace START tick;`record_index` retains
original order,including any event samples. `command` identifies the trial intent,
not physical travel. `state`,`reason`,`pending_result` preserve firmware enum values
(documented in the report). Plot each generation separately or group by command;
do not connect idle gaps between runs as continuously acquired measurements.

`right_a_*` and `left_b_*` carry actual decoded values:target/estimator RPM,P/I and
signed logical/electrical duty (permille),CCR compare counts,raw timer/position and
normalized position counts,sample counters,age_ms,flags/errors and contribution_m.
`measured_rpm` is the firmware estimator output,not an independent tachometer.
SI odometry/heading fields are encoder-derived;all inputs were stationary.
`overshoot_rad`=-pi/2 on the interrupted settled turns denotes normalized target
shortfall,not measured physical overshoot. Signed zero is preserved.

Timing cycles are observed DWT diagnostics. `*_us` is cycles/16 using configured
16MHz;these are conversions,not independent instrument timing. `step_cycles`
excludes diagnostics/publication;motion/PI scopes are nested within step.
Publication maxima are available only in snapshots and the summary,not fabricated
as per-record CSV values. These cumulative maxima are not WCET,CPU utilization or
peak stack. A20ms trace/PI field does not prove every unrecorded execution interval.

State0=DISABLED,1=ARMED_IDLE,2=FORWARD,3=BACKWARD,4=TURN_LEFT,5=TURN_RIGHT,
6=STOPPING,7=FAULT. Reason2=STARTED,3=STOPPED,4=COMPLETED;no record claims COMPLETED.
Permit bit0=logical drive,bit2=logical driver enabled,bit3=commanded STBY;the logic
profile can have logical drive/PI enabled while CCR0 and STBY command0 inhibit
physical output. No physical PWM/STBY measurement was made in this phase.
