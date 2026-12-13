# B2 — Hand Motor Integration

SOFTWARE-ONLY,11–12/12/2026; Option B/ICR. No target hardware acceptance.

ICR Hand→ESP-NOW→Bridge UART→`icr_stm32`→`b2_motion_t`→existing Motion/Odometry,
Monitor and paired PI→`dual_hw`/TB6612. Real encoder count→normalize A−1/B+1→speed
window100ms feeds Motion/PI/Monitor. No Grant/Epoch/Atomic Closure/Work Budget,
Voice, obstacle integration or mock CLEAR is introduced.

| Event | Adapter action |
|---|---|
| New valid current-session Hand movement | Wait for real feedback/stationary200ms; allocate fresh local32-bit authorization/request IDs, arm/start once; enable2 PIs and begin monitor once |
| Same-direction periodic refresh | Keep request/start/run/PI/monitor generations and accumulated state; evaluate current ICR freshness on every restriction/apply |
| Valid direction change | STBY/CCR off synchronously when decoded, stop PIs/Motion, wait stationary under existing contract, then new request if fresh ICR authorization remains |
| STOP/Neutral/release/INVALID/revoke/session change | Off synchronously, Motion stop/monitor disarm, no retained permission; core session/release/new-press rules apply |
| Source/command timeout | ICR120/160/200ms proof unchanged; off on expiry, no auto-resume |
| Pivot completion or4s duration cap | Terminal local STOP/session renewal, not periodic re-start; existing Motion timeout/fault semantics retained |
| Motion/Monitor/PI fault | Off first; local fault mask and ICR FAULT reason4; K0 recovery only with current disabled valid Neutral, real stationary feedback and eligible cleared subsystems |
| Driver/config/ID-exhaustion fault | Fail closed/reset-or-repair; never auto-reinit driver or reuse IDs |

Fixed backend authorization envelope5s and run cap4s are existing Motion constraints,
not a new transport grant. Full64-bit ICR session is compared, never truncated into
Motion generation. ICR continues to validate sequence, source sample and echoed
beacon independently. Invalid reports can prove liveness, never motion authority.

Runtime ordering: tick/fault gate → bounded UART decode and synchronous restriction
after each packet → acquire real encoders every10ms → Motion/Monitor → PI every20ms
→ actual-clock freshness/backend recheck → IRQ-masked driver commit guard → paired
CCR update with STBY gate. ISR publishes only bytes/error flags. UART fault arriving
at final guard keeps its transport cause, not a false motor-driver failure.

Existing sources/parameters unchanged: clock16MHz/TIM4 PSC0 ARR799=20kHz; PD12/PD13,
PD2 STBY, PD0/1 A,PD3/4 B; TIM2 PA0/1 A32bit,TIM3 PA6/7 B16bit; A RIGHT/electrical
reverse for vehicle+, B LEFT/electrical forward. Kp4/Ki10/cap200permille, no boost,
startup440ms. Track0.120m measured; diameter0.043m/CPR1400 nominal. Odometry remains
encoder-derived, not externally validated ground trajectory.

`ICR_Communication` stays a separate permanently inhibited compatibility profile.
New `ICR_Motion_VMOff` holds STBY LOW/CCRs0 even with logical drive permit/PI duty;
`ICR_Motion_Powered` permits actual output only through all runtime gates. No board
is flashed by building either profile. Existing HAL TIM vendor files are reused.

Snapshot observation uses a diagnostic request/ack: owner copies32-bit-only fields
and writes ack last, retaining the frozen copy until a different request. This
avoids the old mismatched even-publication reads. No motion mailbox or authorization
is exposed by the snapshot request. IRQ counters are observational counters, not a
claim of one simultaneous instant across all peripherals. SWD polling still cannot
measure tight physical release/STOP latency.

Protocol v2 format/timings unchanged. `icr_stop_local` is a downstream-only local
STOP API, not a forged incoming packet. New fault reason4 travels in the existing
STATUS intent/reason field; existing ESP code gates FAULT by state. No ESP entry,
RF ownership policy, GPIO, classifier or functional publishing path changed.
Keep accepted B1 Hand/Bridge artifacts; no unnecessary ESP rebuild.

Known B1 intent/early-timeout/RF/reset gaps and MOTOR-STARTUP-01 remain OPEN.
[Software closeout](../testing/B2_ICR_SOFTWARE_CLOSEOUT.md),
[operator runbook](../testing/B2_ICR_HARDWARE_RUNBOOK.md).

## Communication policy C candidate —12/12/2026

[Software closeout](../testing/B2_ICR_COMM_POLICY_SOFTWARE_CLOSEOUT.md) implements
approved isolated-frame safe revoke at the STM32 UART owner with explicit hard
classes and saved original watchdog proof across session renewal. Resync and
fresh user authorization are separate. Snapshot v3/88 words, wire v2 unchanged.
Host-tested/target-built only; exact artifacts and pending hardware gates are in
[the new manifest](../testing/evidence/B2_ICR/COMM_POLICY/software_20261212_01/final_manifest.json).
All motor/PI/encoder/protection parameters and the B2 powered gate remain unchanged.
