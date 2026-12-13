# Powered bench physical preflight — operator record

PREPARATION ONLY. No electrical/physical measurements have been performed by Codex.
Enter actual measurements, component markings, date/operator and evidence paths.
Blank/PENDING items block powered motion. Never infer protection from a3A label.

- Date/operator: PENDING
- Current combined manifest: docs/testing/evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/final_manifest.json
- Hand4/4 admission: docs/testing/evidence/B_LITE/HAND_MOUNT_V2/final_acceptance_20261213_01/hand_hardware_acceptance.json
- Chassis positive restraint, wheels/lead clearance/coast containment: PENDING
- Independent VM cutoff tested with USB/logic powered and existing VM-OFF firmware: PENDING
- Measured motor VM switch ON/OFF and discharge; switch reachable with other hand: PENDING
- Source identity, motor voltage/current rating, buck/driver/wire/connector limits: PENDING
- Fuse marking/type/time curve/DC voltage-interrupt rating/location near source positive and coordination: PENDING (3A installed is historical operator report only)
- Actual current-limiter device, numeric setpoint, response and compatibility with weakest path: PENDING (capability was asserted, no numeric record yet)
- Actual polarity and VM at driver (retain5V buck, no direct7.4V pack feed): PENDING
- Logic/encoder3.3V, common GND and adequate motor power return routing: PENDING
- Existing470uF/16V bulk capacitor polarity/location plus actual local HF bypass at VM/VCC: PENDING
- Existing external10kohm STBY-GND pulldown present/effective, idle STBY LOW measured: PENDING
- Powered-profile flash/readback evidence and VM-OFF stable READY baseline path: PENDING
- Audible cue test and solo plan: Hand controller one hand, other at cutoff; no keyboard/live-screen timing during gesture. Independent abort about1s from actual wheel rotation or earlier on cue/abnormality: PENDING
- Any residual limitations/unavailable essential item (BLOCKED if essential): PENDING

After the one permitted first pulse append actual motor directions, encoder/Monitor
observations, physical VM cutoff/released Neutral ending and saved evidence path.
No powered or STOP acceptance is granted by completing this template.


## Operator confirmation — 2026-12-13

- Chassis fixed, wheels and wiring clear: confirmed.
- Fuse: 3A, positive wire near battery.
- Motor VM: nominal 5V via buck converter.
- Independent VM cutoff: installed.
- Bulk capacitor: 470uF/16V, polarity confirmed.
- External STBY pulldown: 10kohm.
- Common GND: confirmed.
- Source protection: operator reports satisfactory.
- Actual numerical protection details: not yet recorded.
- STM32 powered FLASH/VERIFY/READBACK: PASS.
- Deployment: deployment/flash_zjlx6x42
- Powered VM-OFF baseline: PASS.
- Baseline: baseline-vm-off_00kttptk/operator_result.json


## Operator measurements - 2026-12-13

- VM ON: 5.0V.
- VM OFF: 0.0V.
- VCC: 3.3V.
- Encoder supply: 3.2V.
- STBY idle: 0.0V.
- Buck converter: LM2596, reported 3A.
- Fuse: 3A, near battery positive.
- Bulk capacitor: 470uF/16V.
- Local bypass: operator confirmed.
- Common GND: operator confirmed.
- External STBY pulldown: 10kohm.
- Independent cutoff: operator confirmed.
- Chassis and wheel clearance: confirmed.
- Audible cues and solo cutoff plan: confirmed.
- Powered STM32 flash/readback: PASS.
- Powered VM-OFF baseline: PASS.
- Remaining: fuse coordination and actual current limitation.


## Operator decision —13December2026: conditional first-trial admission

The operator explicitly requested keeping the existing battery/LM2596/3A-fuse
arrangement for the project and proceeding with the bounded unloaded first trial.
Both protection review gates are marked reviewed/operator-accepted for this scope.
This does NOT state that fuse type/DC rating/time curve/coordination or actual
motor-safe current limiting have been verified. LM2596 nominal3A is not a measured
output current limit; actual limit remains UNKNOWN. No measurement was invented.
Original pending notes above remain historical, not retroactively changed to PASS.

Scope: one first-forward fresh START only, secured chassis/both wheels clear,
no occupant, physical cutoff reachable by the free hand. Release/cut on cue or
about1s actual rotation; earlier on abnormality. No K0/retry while VM ON. All
firmware limits/Monitor/freshness/output gates remain unchanged. This operator
risk acceptance does not close powered/full B2/ground acceptance or MOTOR-STARTUP-01.
No temporary replacement source, firmware change or repeated Hand/baseline test.


## OUT+ VM switch relocation — operator confirmation13December2026

- Switch moved from LM2596 IN+ to OUT+→TB6612 motor VM.
- Existing3A fuse stays near battery positive; common GND/capacitors unchanged.
- Three logic boards retain their USB supplies from laptop.
- Operator completed voltage checks after this change and reports requirements met.
- No new numerical voltage/discharge readings were supplied; earlier numbers above
  are historical and are not relabeled new measurements.
- Physical change is operator-confirmed. Its communication benefit is PENDING one
  no-motion VM OFF→ON check. No reset or powered motion PASS is inferred.
- Existing source/fuse conditional acceptance and unverified protection details
  remain unchanged. No temporary source or firmware modification.
