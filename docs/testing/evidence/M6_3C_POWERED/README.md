# M6.3C powered hardware evidence — 04/12/2026

**CONDITIONAL HARDWARE PASS — POWERED SINGLE MOTOR + REAL ENCODER INTEGRATION.**
User operated all wiring, flash, motor/SWD tests. Codex reviewed saved files
offline; no new hardware operation or M6.4 implementation in this checkpoint.

## Retained originals and reproduction

`archive.json`: exact bytes of **133 original files** from8 supplied helper
directories plus2 flash logs. Binary uploads/snapshots are hex-encoded; JSON and
raw CLI logs retain UTF-8 including ANSI/CR. No ELF/object/build artifact included.
Probe serial in logs is hardware identification. `manifest.json` records original
paths, sizes, SHA256, archive location and archive SHA256. Original pending-review
report labels are preserved; this document records the review classification.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 docs/testing/evidence/M6_3C_POWERED/verify_archive.py
```

Replay requires no `/tmp` originals, probe or CLI. Checks: hashes,88-byte binary
versus JSON, version/VM flags, capture IDs, even sequence and separate readback,
boot mailbox and count/timing results. **10 coherent snapshots,61 helper CLI
logs,2 flash logs verified**. No required evidence missing. The first failed
flash log was additionally found locally and archived.

| Original source | Reports / snapshot IDs |
|---|---|
| /tmp/m63c-user-flash.kCyc8d.log | Initial failed sector0 erase |
| /tmp/m63c-user-flash.1NLzbs.log | Successful program/verify/reset |
| /tmp/m63c_powered_boot_e_9h6brk | boot /1 |
| /tmp/m63c_powered_capture_b80wo9sf | stationary /2 |
| /tmp/m63c_powered_forward_irudbg4u | before/after /3,4 |
| /tmp/m63c_powered_capture_ghbsjryu | stationary /5 |
| /tmp/m63c_powered_reverse_4n3973ai | before/after /6,7 |
| /tmp/m63c_powered_capture_q3qccdpe | post-motion /8 |
| /tmp/m63c_powered_capture_rbcpeopj | post-motion /9 |
| /tmp/m63c_powered_stop_3vfj_5y5 | final STOP /10 |

## Artifact and physical observations

Profile M6_Motor_Encoder_Powered_Bench, version0x00060301, allow_vm1.
User-reported tested ELF SHA256 matches metadata and current working file:
`2eb0cd4c20475e6098ea7ed0bd156cfff13de74fada00c872abd00349f231cb3`.
Symbols for this artifact: input0x20000208, status0x200001b0,
snapshot0x20000158, snapshot_request0x20000150; resolve again for future ELF.

Successful flash log shows powered ELF filename, sector erase/program completion,
`Download verified successfully` and software reset. It does not print the SHA256;
digest association comes from user confirmation and saved metadata/local artifact.
Initial failure root cause is undetermined. **Both** logs show HOTPLUG4000kHz;
no speed-change cause inferred. Helper logs have no flash/reset/halt commands;
connection metadata `Reset mode` is not a reset operation.

User confirms STM32F407VET6/TB6612 A/GA12-N20, real C1→PA0/C2→PA1,
encoder3.3V/common GND, internal pull-ups retained, analyzer removed, motorB rời.
With VM disconnected: STBY/PWMA/PWMB≈0V, C1≈0V/C2≈3.3V, encoder VCC≈3.3V.
Real motor opposite rotations are user-confirmed. RAM data alone does not prove
physical wiring/movement or transient safety. PWM20kHz/20%/100ms and sampling10ms
are configured, not waveform/duration measurements.

## Reviewed functional results

All10 captures: DISABLED, enabled/running/compare0, allow_vm1, delta_count0 at
capture, encoder_error/faults0, valid1, gap10ms. Frozen views are coherent;
live SWD data is not atomic.

| Test | Actual result |
|---|---|
| Boot/stationary IDs1→2 | Boot stop1/request0; ack/sequence0, raw/position0, reason2; samples4104→4295, sample_tick41040→42950:191samples/1910ms |
| FORWARD IDs3→4 | raw/position0→103; ack514/0x0202, sequence2, reason3 EXPIRED;109samples/1090ms |
| Stationary ID5 | raw/position103, delta0, reason2; samples94270, tick942700; position equal to ID4 endpoint322740ms earlier |
| REVERSE IDs6→7 | raw/position103→0; ack1027/0x0403, sequence4, reason3 EXPIRED;104samples/1040ms |
| Post-motion/STOP IDs8/9/10 | raw/position/delta0; ack1027, sequence4, reason2; samples107510/107684/107778, tick1075100/1076840/1077780; publish_seq16/18/20 |

No position reset between directions per user and monotonic capture/session data.
One pair+103/−103 does not prove CPR, repeatability, positioning accuracy or
mechanical return-to-origin. Counts include settling/inertia and CLI intervals;
equal stationary endpoints are not continuous position evidence. Averages10ms
do not bound jitter or establish zero transient debug interruption. Intermediate
PULSE/CCR160/PWM waveform/pulse duration not captured; final STOP was not active-motion STOP.

## Procedural deviation and battery clarification — gate retained

**Powered FORWARD/REVERSE occurred before verified additional source overcurrent
protection was established**, while user supplied `--source-protection-confirmed`
despite that prerequisite remaining unresolved. This is a procedural deviation.
The flag is an attestation, not protection evidence; functional success does not
classify the power system as safe. Helper/source-protection gate remains intact.

User clarification: supplier **advertises integrated overcharge, overdischarge
and short-circuit protection**. These supplier claims are not independently
verified protection tests here. Do not describe the battery as completely
unprotected. Discharge overcurrent protection/threshold and maximum continuous
discharge current remain unverified; **no additional external fuse is installed**.
Adequacy for the complete battery→switch→LM2596→driver/motor/wiring path remains
unverified. Advertised short-circuit protection does not establish the motor-path
overcurrent threshold, remove the deviation or waive the existing source gate.

## Remaining scope limits

Dynamic VM/current, source protection, actual PWM waveform/powered pulse duration,
active-motion STOP, independent E-stop/watchdog, encoder topology/CPR unverified.
No continuous STM32 position waveform, dual motor, PI, odometry or production
integration. Commanded state is not physical feedback. Battery clarification
does not change the functional results or milestone classification. No M6.4 work.
