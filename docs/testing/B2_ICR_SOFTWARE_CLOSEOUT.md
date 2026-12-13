# B2 — Hand Motor Integration Software Closeout

12/12/2026, Asia/Bangkok. **IMPLEMENTED / HOST-TESTED / TARGET-BUILT.**
**NOT FLASHED / NOT HARDWARE-TESTED.** Integration verified on host with fake HAL,
not on the physical Hand→motors system. No board/USB/serial/ST-LINK access, VM enable,
flash/reset, B3/B4 or Git stage/commit/push in this task.
Baseline `develop`/`427a7ea2a1d909635b9d1dff4d144895f742d790`, working tree CLEAN at start;
local commits241eeb12/427a7ea2 preserved. Work remains uncommitted for review.
B1 Conditional Hardware PASS scope and historical FAIL/BLOCKED remain unchanged.

## Integration and files

- `ICRMotion/Inc,Src/icr_motion.[ch]`: small single-owner adapter using existing
  Motion/Odometry/Monitor/PI, deterministic four-direction mapping and local IDs.
- `ICRMotion/Inc,Src/icr_motion_hw.[ch]`: real encoder/driver glue, scheduler,
  paired output and frozen diagnostic snapshots; profile-enforced VM-OFF.
- `ICR/Src/icr_stm32.c`: gates after every decoded packet/fault, before output,
  subsystem recovery and diagnostics in the actual UART/superloop owner.
- `common/icr/icr.[ch]`: local downstream STOP/session-renewal API and motion fault
  reason4 in existing STATUS field. Packet layout, timing and existing receive,
  Hand/Bridge publishing/session logic unchanged.
- `Core/Inc/runtime_profile.h`, `.cproject`:2 isolated profiles, no old profile edits.
  Reuse the existing M6Bench HAL TIM vendor include/source entries.
- `tests/icr_motion`: pure/core and actual UART/platform tests, normal/sanitized;
  fake HAL only, including hardware-helper decoding/invariant checks.
- `tools/verify_b2.py`, `check_b2.py`, `b2_hardware.py`: software evidence/build/check,
  plus a separate explicitly operator-run bounded capture/identity/flash helper.
- New architecture/runbook/closeout; PROJECT_STATUS/roadmap/AGENTS updated.
  Historical firmware, evidence and existing motor/feedback cores untouched.

[State transitions/ordering](../architecture/ICR_B2.md). New movement starts Motion,
monitor and PIs once. Refresh keeps all startup/run state. Direction change first
inhibits, then waits actual stationary200ms before new arm/request. STOP/revoke
inhibits synchronously at decode, before feedback/PI work; stale/old tuple cannot
restart. Current clock and IRQ error flag rechecked at paired output commit.

Existing Motion max4s/90° pivot behavior retained: refresh does not extend the run.
Terminal completion/timeout revokes ICR session/intent; no automatic next run.
Motion fault propagates to ICR4, not silently reinitialized. K0 uses a transactional
subsystem+ICR clear and preserves consumed generation watermarks, never START.
Driver/config/ID-exhaustion failures require reset/repair. No new sensor clearance.

## Parameters and hardware assumptions

Verified in existing source: STM32F407VETx,16MHz HSI, TIM4 PSC0/ARR799→20kHz,
PD12/PD13 PWM; STBY PD2; A directions PD0/PD1, B PD3/PD4; TIM2 PA0/PA1 A32bit,
TIM3 PA6/PA7 B16bit. A RIGHT, encoder normalization−1/electrical reverse for vehicle+;
B LEFT,+1/forward. Sampling10ms, speed100ms, PI20ms. Kp4/Ki10, duty cap200permille,
startup440ms, no Startup Boost. Track120mm measured; diameter43mm/CPR1400 nominal.
No motor polarity, timer/pin, PI/encoder/monitor/odometry source parameter changed.
Physical wiring/power still requires operator checks; no new measurements invented.

## Host verification

Final B2: **13 cases /2764 checks**, plus actual UART+driver+encoder/speed+Motion/PI/
Monitor path **21176 VM-OFF checks /21077 powered-profile checks**, all normal and
ASan/UBSan PASS. Tests include boot/off, Neutral intent→START, same-direction startup
continuity, stop/dwell/re-arm direction change, signs, repeated STOP/refresh,
deadman/INVALID, genuine source silence, stale/duplicate/old-session rejection,
fault propagation/recovery/no-auto-start, exact440ms zero-feedback startup fault,
deadline crossing during PI, output-commit transport cause and4s terminal behavior.
Frozen snapshot remains unchanged until next diagnostic request; platform error
repair asserts output is off BEFORE abort/rearm. Tests never drive real motors.

Relevant regressions normal + ASan/UBSan PASS:

| Suite | Result |
|---|---|
| ICR |15 groups/37674 checks, actual STM32 adapter and19 RF cases |
| Actual Hand / Bridge entries |10 /21 cases |
| Existing Motion Controller |10 cases/1100 checks |
| Motion Monitor |16 cases/2600 checks |
| PI |20 cases/1956944 checks, deterministic stress100000 steps |
| Encoder Speed |15468 checks |
| Dual driver/encoder |2957 VM-OFF /3149 powered-mock checks |

No full historical regression campaign. Historical M7 checker expects21 profiles,
already stale at the B1 baseline; initial runner stopped there. Actual original
core binaries were then built/run directly normal+sanitized, and B2 checker pins
all original configurations to HEAD plus exactly2 new profiles. Old checker/evidence
was not rewritten to conceal failure.

Failed attempts retained: test compile misleading-indentation error; incorrect
fixture expectation of nonzero torque at zero PI error; fixture changed a sample's
delta under the same ID, correctly rejected by odometry. Fixtures corrected, no
parameter relaxation. Initial target build lacked existing HAL TIM vendor path;
profile now includes exactly the accepted vendor source/headers. Selected final
builds all PASS/0 warnings. Earlier passed intermediate builds remain unselected
because the final commit-guard cause handling was refined and rebuilt.

## Target builds and identities

STM32CubeIDE2.2.0, GNU Tools for STM32 14.3.rel1, gcc14.3.1.
Isolated copied project/source/workspace; original build directories/artifacts not
rebuilt. Exact compiler/headless commands, inputs, symbols, logs and hashes are in
[final manifest](evidence/B2_ICR/software_20261211_01/final_manifest.json).

| Profile | BIN bytes | SHA256 |
|---|---:|---|
| ICR_Motion_VMOff |32612|`c36e4cf84186821b061c6f573dc17f86f66b910d49c0ee7aff6ef9a54df09c90`|
| ICR_Motion_Powered |32772|`32f689f8e7ae0cf9f7097880e457a2cafef707ade4aedd9ce20c289e9890163a`|
| ICR_Communication compatibility build |9896|`dec469babbc7d3e48e136ec439e7ef29683da8394111cf25bc5596a7f77591eb`|

Artifact subdirectories: `vmoff_xm010ltt/artifacts`, `powered_km7g2tdp/artifacts`,
`communication_prv3vr6g/artifacts` under the new session. Each has ELF/BIN/map.
Compatibility build has no linked B2/Motion symbols; it is not the selected B2 image
and does not overwrite the accepted B1 STM329872 image. Both B2 images link actual
Motion/PI/Monitor/encoder/driver; no Grant/Epoch/Work Budget/Voice/Obstacle adapter.

Hand770640/SHA3ff16a3d69d0 and Bridge757920/SHAe15050e386c2 remain the selected B1
artifacts; full identities/config hashes retained in manifest and B1 evidence.
No ESP functional entry/config/RF changes; added shared API is STM32-only caller,
existing ESP behavior unchanged and host regressions PASS; ESP rebuild unnecessary.

Reproduce software only (each build invocation creates a fresh attempt):

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/verify_b2.py --host
python3 tools/verify_b2.py --build vmoff
python3 tools/verify_b2.py --build powered
python3 tools/verify_b2.py --build communication
```

## Operator handoff, preservation and limitations

[Executable runbook](B2_ICR_HARDWARE_RUNBOOK.md) separates Stage A VM-OFF and Stage B
powered preparation. Each terminal group has cwd/environment/parameters. Helper
verifies full artifacts/readback, freezes bounded snapshots with raw CLI logs,
timestamps/identity/result manifests and terminates on invariant errors. It never
requires an agent to watch continuously. Software checks invoke only local/hash or
fake parser modes; hardware helper flash/capture paths were not executed.

Stage A must complete the missing active Bridge/STM32 reset safety evidence and
new path STOP/deadman/timeout/no-auto-resume before Stage B. With zero real encoder
feedback, startup440ms fault is expected; no fake feedback/bypass is used to make
VM-OFF look powered. Missing RUNNING precondition means PARTIAL, not reset PASS.
Stage B additionally requires operator initiation and actual battery/ground/wiring/
fuse/switch/inhibit/wheels-off-ground checks; purchased parts are not assumed installed.

MOTOR-STARTUP-01 OPEN. B1 pending-intent revoke/early LINK_TIMEOUT cause unresolved;
Bridge active reset PARTIAL, STM32 active reset NOT RUN, detailed RF late/missing
callback recovery not fully verified. No B1 powered safety, physical stopping latency,
real PI/encoder feedback or B2 hardware PASS inferred here. No IWDG is introduced;
software loop-gap checks are not a physical CPU-hang watchdog.

All new attempt logs/results, build identities/source hashes and final source patch/
snapshot are under `evidence/B2_ICR/software_20261211_01`. Accepted B1 artifacts remain
byte-identical. `tools/check_b2.py` checks hashes, unchanged original profiles and
protected reused inputs; `integrity_check.txt` records outcome. Git HEAD unchanged,
index empty, expected uncommitted B2 files only. No commit/push.

Next single operator action: **begin Stage A VM-OFF using the runbook**, starting
with physical preparation and exact firmware identities; no powered test yet.
