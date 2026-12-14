# M9.2 Motor A startup assist — software closeout,14/12/2026

**Implemented / focused host-tested / one STM32 powered build PASS. Candidate
NOT FLASHED/HARDWARE-VERIFIED.** Approval covers software/tests/build only.
No board access, reset, flash, commit or push. This is a bounded launch-assist
candidate, not a proven mechanical/electrical fix or completed Motor A tuning.

[Manifest](evidence/B_LITE/M9_2_VOICE/startup_assist_20261214_01/final_manifest.json),
[tests and retained failure logs](evidence/B_LITE/M9_2_VOICE/startup_assist_20261214_01/tests.json),
[retest runbook](B_LITE_M9_2_STARTUP_ASSIST_RETEST_RUNBOOK.md).
Prior [hardware review](B_LITE_M9_2_VOICE_SESSION_HARDWARE_REVIEW.md) remains valid:
UDPv2 source-loss scoped PASS, both wheels physically observed, powered FORWARD18/
explicit STOP preempted by STARTUP_FAILURE at440ms. Do not repeat the accepted
source-loss gate or redesign Voice transport for that motor fault.

## Behavior and implementation

- Motor **A RIGHT only, VOICE FORWARD only**. A boolean is armed only inside
  successful new Motion START after explicit central authority. ARM/KEEP/refresh/
  later speed loss cannot arm it. At first ordinary permitted PI cycle (20ms),
  actual A output is200permille/CCR160, through existing commit/driver gates.
  VM-OFF output gate remains physical STBY/CCR0; no pre-authority output.
- Assist ends at the **earliest** genuine Monitor `confirmed_mask&A` or current
  valid/fresh normalized A speed≥target30RPM. Existing Motion/Monitor feedback
  validation precedes this decision. Target crossing need not wait for60ms startup
  confirmation or B. No speed cap or cross-wheel controller was introduced.
- Consume the one-shot immediately on exit, including between20ms cycles.
  Recompute A PI in that cycle; never retain200 to make a visually smooth handover.
  A can later fall below target without rearming assist. B retains original output,
  20ms schedule and integration dt. Separate last-A-control time avoids double
  integration when normal scheduling follows an early A-only handover.
- While A effort is overridden, a small explicit `pi_speed_update_hold_integral`
  API validates real target/feedback/direction/time and computes P normally while
  freezing the existing integral (zero after normal generation reset). No stored
  startup error, output-tracking seed, fake feedback or forced integral is added.
  Normal PI API/math/Kp4/Ki10 remains unchanged. At handover, resume from current
  error and actual elapsed time. A same-tick proportional recomputation may have
  dt0 with **no integration credit**, only through the explicit hold API; ordinary
  update still rejects dt0. This prevents windup and a residual boost at target.
- Handover can lower duty sharply: boundedness/current feedback takes precedence
  over keeping startup effort. The software does not claim zero physical overshoot,
  perfect A/B matching, sufficient sustaining effort or guaranteed startup success.
  Retest records sampled A/B mismatch, A lead and target overshoot through startup
  and the entire pulse. Inertia and unsampled peaks remain physical limitations.
- STOP/restriction/revoke/mode/session/fault/off consumes assist before any further
  output. Fresh generation required to arm again. Unchanged Monitor startup440ms/
  5RPM/60ms/6counts, UART120/160/200,4s motion cap, output200permille cap and source
  exclusion. Before an assisted commit, retimed real feedback is checked by Monitor
  again so PI computation crossing440ms cannot apply a late boost. No duplicate
  sample earns dwell. No fault auto-clear or restart.
- B and every HAND-source output path are unchanged. ESP32 Bridge, ESP32 Hand,
  PC Voice UDPv2 and common communication code are untouched.161 protected source/
  config files match the task baseline. No cross-coupled/heading control or PI
  matching campaign. Prior evidence and development FAIL logs retained.

Production files changed: `ICRMotion/Src/icr_motion.c`,
`ICRMotion/Inc/icr_motion.h`, `SpeedControl/Src/pi_speed.c`,
`SpeedControl/Inc/pi_speed.h` under `firmware/stm32_controller/`.
Added focused tests `tests/icr_lite/test_startup_assist.c`,
`test_startup_platform.c` and Makefile targets. Snapshot stays v3/88words; pins,
timer/clocks/MCU/SDK/project configuration remain unchanged. Actual STM32F407V(E-G)Tx
LQFP100, current16MHz, STM32Cube F4 V1.28.3/CubeIDE2.2.0 inspected before build.

## Validation and one build

- **13 startup cases/3031 checks each normal+ASan/UBSan**: first cycle/cap,
  A-only/Hand+other Voice directions, Monitor/target/overshoot exits, no rearm,
  held integral, early/zero-time handover, B cadence, no double integration,
  STOP/expiry/mode/driver/transport/feedback/time faults, original440ms and4s.
- **Actual UART/output tests, profiles0/1 × normal/sanitizer**: first permitted
  A duty200/CCR160 and B duty126/CCR100, integralA0, immediate STOP/no restart;
  profile0 always physical CCR0. HAL/encoder/peripherals fake, no physical acceptance.
- Existing PI **20 cases/1956944 checks per normal/sanitizer run**, including
  deterministic100000-step stress PASS. Existing backend13/2764 checks per run,
  current Hand/four-direction UART/output gates both profiles normal/sanitizer
  and33 existing PC+production Bridge+actual STM32 UDPv2 platform tests PASS.
- **Known legacy test limitation:** `tests/pi_speed`'s old `check_isolation.py`
  fails its hard-coded21-profile assumption because the existing project has27.
  That target is not reported PASS; raw failure retained. Direct existing PI test
  binaries, current Hand/output tests, protected hashes and isolated build source
  map supply the stated verification scope. No unrelated script/config relaxation.
- Initial focused fixture failures were exact-float comparison and old fixture
  initialization/feedback scheduling/snapshot publication assumptions; fixed in
  tests, not firmware guards. All logs remain at their original paths.

After all applicable software gates passed, one jobs1 isolated **STM32 powered**
target build PASS, no warnings. BIN **35820 bytes**, SHA256:
`c5613f369e35fb80fd481a7de689a11c4172be856605dc480f9a5e384ddf2cca`.
ELF/map hashes, source map and exact build receipt are in manifest. No further
production edit after freeze/build. No VM-OFF/Bridge/Hand target build.

Exact retained Bridge806384-byte c8ba16ba…47872ba and Hand770784-byte de743027…e62761
records/artifacts are unchanged. VM-OFF artifact retained historically, not rebuilt
with assist; selected next deployment is powered STM32 only. New firmware has not
replaced the old deployed35556-byte STM32. Hardware deployment/retest requires
separate approval. One future secured/unloaded powered FORWARD18 retest includes
identity/idle gates, both-wheel observation, sampled mismatch/overshoot and explicit
STOP; no accepted source-loss batch. Motor A startup/MOTOR-STARTUP-01, powered
explicit STOP, microphone/cross-source STOP/full B2/ground remain OPEN.
