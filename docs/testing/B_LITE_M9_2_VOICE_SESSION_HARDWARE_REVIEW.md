# M9.2 UDPv2 hardware review — source-loss PASS, two-wheel motion observed

**Subsequent approved implementation:** bounded A/VOICE FORWARD startup assist is
now host-tested and STM32-powered-built once, NOT FLASHED/hardware-verified.
Also exits at valid A target speed if earlier than Monitor confirmation. See
[software closeout](B_LITE_M9_2_STARTUP_ASSIST_CLOSEOUT.md). Review/proposal below
is the preserved hardware checkpoint; raw files/verification remain unchanged.

14/12/2026, Asia/Bangkok. **Offline evidence review only. No production change,
build, board access, reset, flash, commit or push.**

Bridge UDPv2 candidate is now **operator-deployed / MAC+full-readback PASS**.
The new-contract VM-disconnected source-loss gate has scoped **Hardware PASS**.
Operator physically observed **both wheels rotating under Voice FORWARD**, with
A RIGHT slightly slower than B LEFT. Preserve that observation independently:
**FORWARD18/explicit STOP acceptance remains INCOMPLETE**, preempted by the
existing Motor Monitor startup fault. Motor A startup/MOTOR-STARTUP-01 stays OPEN.

[Offline verification](evidence/B_LITE/M9_2_VOICE/session_hardware_review_20261214_01/verification.json),
[saved-data verifier](evidence/B_LITE/M9_2_VOICE/session_hardware_review_20261214_01/verify_saved.py),
[original-file hashes](evidence/B_LITE/M9_2_VOICE/session_hardware_review_20261214_01/originals_before.json).

## Exact candidate and matching evidence

All paths below relative to `docs/testing/evidence/B_LITE/hardware/m9_2_voice/`:

- `deploy_voice_session_bridge/flash_bridge_ruu12t6_`: MAC
  `38:3e:51:cb:11:dc`, bootloader/partition/app complete readbacks verified offline.
  App806384 bytes SHA256
  `c8ba16ba2745a44c7de726d1eb5151787fd882c229d00c41712599c8447872ba`.
  Only Bridge written, exact Hand/STM32 candidates retained in deployment receipt.
- `voice_session_once/capture_hyf2geq0`:533 snapshots/1068 CLI records, all CLI
  exit0, every raw88-word dump equals JSONL. Readback is exact retained powered
  profile2,35556 bytes SHA256
  `63774c7000fbd1647ccc30438ce0e9b09f74ca044db13538947bc91cf7c1cdd3`.
  Capture04:17:24.359–04:18:54.473 local; HOTPLUG/no flash/reset.
- `console/voice_session_x7wa_jfl.log`: correct Bridge ELF prefix07aae15a7,
  readiness, one central `MODE_RESULT request=1 outcome=10 selected=4 state=0
  session=ad8e473b5f4fd3c8`, then laptop192.168.4.2 on wheelchair-b-lite.
  Leading repeated/garbled fragments retained; no inference of repeated resets.
  Wi-Fi leave occurs later in console, not evidence of link loss causing this trip.
- `pc/voice_session_loss_20261214_041745_2ZIWfg.log`: confirmation timed out,
  `outputs=[]`, `request_trace=[]`, transport IDLE. **NOT EXERCISED**, no transmitted
  ARM/START/KEEP and no additional STM32 START. Not a transport failure or a gate retry.
- `pc/voice_session_loss_20261214_041800_juStQD.log`: real loss gate, PC session
  `ef9839ccf6974d00b20cb8440c5186f8`, ARM/START only; no PC KEEP or STOP.
- `pc/voice_session_forward18_20261214_041848_u6L6XE.log`: powered session
  `1c59288af6554a37a6680826b071ee02`; starts/generation1→2 for loss,2→3 powered,
  exactly two new STARTs in entire capture. Central epochs c8→c9→ca match retirement.

Original capture status remains **`FAIL/INTERRUPTED: Unexpected fault; release
Hand, keep VM OFF, preserve evidence`**. This capture ended on an actual firmware
fault, not a recorded operator Ctrl+C. Do not apply the old operator-interruption
classification to this file.1136 relevant originals/5709805 bytes unchanged.

## VM physically disconnected: source-loss gate CLOSED within scope

| Saved STM32 event | Tick ms |
|---|---:|
| Motion START | 6895899 |
| Last saved admitted RX / beacon | 6896167 / 6896124 |
| Motion STOP | 6896181 |
| Hypothetical beacon160 / RX200 expiry | 6896284 / 6896367 |
| Actual terminal report REVOKED | 6896193 |

START→STOP **282ms**. STOP precedes central beacon expiry by103ms and RX expiry by
186ms. STOP counter increases; PC sent no STOP. This supports the intended Bridge
source-expiry→restrictive UART STOP→central REVOKED path; it is not a central160ms
beacon-expiry stop. Exact Bridge source-expiry tick is not separately logged.
`comm_soft97→98` is seen after the stop; saved-proof expiry can account for the
later soft incident without causing that earlier STOP. UART/parser/overflow
remain50548/5/0, no new hard/Monitor/FIRST_FAULT.

Terminal REVOKED/AUTHORITY_REVOKED/IDLE/active0/token empty agrees with snapshots.
Ending authority/command/PI/STBY/CCRs/duty0, output inhibited.278 safe snapshots
from tick6896317 through6943829 span47.512s before the next independently confirmed
intent; no restart. Encoder A0/B56 stay stationary for loss. Active STBY/PWM in
this gate is allowed by profile2 while **motor VM was physically disconnected**.
No physical-motion/physical-STOP latency acceptance follows from this gate.

This closes the required source-loss gate for UDPv2 under the recorded conditions;
do not repeat it or the historical VM-OFF batch. STOP-loss, malicious replay,
active cross-source STOP/reset and other unperformed physical cases retain their
separate prior scope.460/610 and482/632ms remain conditional software envelopes,
not measurements of physical stopping/coast.

## Powered FORWARD: exact first cause and timing

**START6943947 → Monitor trip/output-off call6944387 =440ms.**
FIRST_FAULT tick/evaluation/motion-last/sample/trip all6944387; speed/computed
age0 and sample_id651140. Physical outputs are disabled first in `b2_trip()`.
This is the saved controller fault/inhibit time, not measured wheel standstill.

| Saved field | Value / decoded meaning |
|---|---|
| `faults`, `first_origin` | 8 = B2_MONITOR |
| `first_stage` | 4 = B2_AT_MONITOR |
| `first_monitor_state` / reason / status | 3 FAULT_LATCHED /1 STARTUP_FAILURE /0 MM_OK |
| `first_motion_state` / reason / odom | 2 FORWARD /2 STARTED /0 ODOM_OK |
| `first_pi_right_reason` / left | 0 /0 = PI_OK, no PI validation fault |
| `icr_fault` | 4 = ICR_MOTION, downstream propagation |
| Ending motion state / reason | 7 FAULT /14 EXTERNAL_FAULT, secondary to Monitor |

The **powered `stop_ms` is not updated by this hard-fault path**: snapshot retains
6896181 from the loss case. Do not subtract it from powered START or invent a
normal STOP timestamp. Output-off is supported by first-fault code path6944387
and sampled inhibition at6944512. PC FAULT report6944434 follows the trip by47ms.
Only one postfault snapshot was saved; no long postfault no-restart tail is claimed.

Monitor still requires **≥5 directional RPM for≥60ms with≥6 directed counts** for
each commanded wheel by440ms. It checks wrong direction, startup, running loss,
then pair mismatch. The recorded reason is startup, not wheel-speed mismatch.
The88-word snapshot/first-fault record does **not** include `wheel_mask` or
`confirmed_mask`: exact pending-wheel mask cannot be recovered. A's sparse
counts/zero-speed late in startup strongly implicate delayed A startup; evidence
does not uniquely certify B's internal confirmation or A-only pending mask.

## Both motor outputs and feedback

Both targets were **+30RPM**. Right/A electrical sign is negative by existing
vehicle mapping, so decreasing raw A counts indicate normalized forward progress.
The table is **sampled**, not a full-rate trace or values exactly at fault.

| Snapshot tick / age after START | A raw signed / B raw | RPM A / B | Duty A / B (permille) | CCR1 / CCR2 | PI integral A / B (permille) |
|---|---|---|---|---|---|
| 6943829 / before START | 0 /56 | 0 /0 | 0 /0 | 0 /0 | 0 /0 |
| 6944001 /54ms | −1 /57 | 0.382 /0.382 | 130 /130 | 104 /104 | 11.915 /11.915 |
| 6944169 /222ms | −1 /90 | 0 /14.142 | 185 /122 | 148 /97 | 65.594 /59.423 |
| 6944336 /389ms | −2 /159 | 0 /17.142 | 197 /126 | 157 /100 | 77.509 /75.456 |
| 6944512 /565ms, after fault | −29 /206 | 3.759 /5.263 | 0 /0 | 0 /0 | 0 /0 |

All active samples: STBY1, PI mask3, drive permit1, output_inhibited0, valid
feedback, no prior hard fault. Ending STBY/CCRs/PI/duty0 and inhibited1.
Last active sampled displacement: normalized A+2/B+103 counts from baseline;
postfault A+29/B+150 includes the unsampled final drive interval and coast.
Exact counts/RPM/PWM at6944387 are **not saved**. In particular postfault3.759/
5.263RPM must not be presented as speed at the trip. Operator's “both wheels
physically rotated, A slightly slower” remains the physical observation; sparse
startup estimator samples do not establish steady-state wheel-speed matching.

## Voice transport remained fresh through the motor fault

- Actual central ACCEPTED report6943949; CONTINUING advances through6944355,
  elapsed432ms since Bridge nonce issue (not432ms since Motion START).
- Ten PC KEEP transmissions, intervals50.056–50.366ms, mean50.205ms from START
  send through last KEEP. No synchronous per-ACK blockage; no PC STOP was reached
  because fault preempted the18-heartbeat target. Last two requests have no
  continuing reply before cancellation; terminal does not imply they were renewed.
- Central refreshes7→16 (+9); last sequence20. At fault saved RX6944371 is only
  **16ms old**, beacon6944355 only **32ms old**.160ms/200ms expiry deadlines are
 6944515/6944571, still128/184ms away. `comm_soft` stays98, hard0,
  UART/parser/overflow50548/5/0 unchanged. No saved communication-loss first cause.
- Terminal actual CENTRAL_FAULT/IDLE/active0/token empty retires authority; PC
  state FAULT. IDLE in the UDP reply denotes inactive context, not a cleared
  STM32 fault: core remains ICR_FAULT3/ICR_MOTION4 until legitimate recovery.

**There is no evidence-backed need to redesign/tune Voice communication for this
failure.** Sustained authorization through440ms and visible two-wheel motion are
demonstrated. Longer FORWARD18 and explicit STOP before Monitor preemption remain
unaccepted. Host regression PASS and this short hardware interval do not establish
indefinite transport availability or full powered safety acceptance.

## Minimum demo correction proposal — NOT IMPLEMENTED, needs approval

Strongest motor-side diagnosis: A receives insufficient early drive to meet the
existing startup criterion consistently. Current PI Kp4/Ki10, integral reset0,
starts near120permille plus integral and rises slowly towards200. Recorded A
effort130→185→197 accompanies almost no early encoder motion, then actual movement
in the final unsampled interval/coast. With20ms zero-speed updates, conditional
anti-windup also holds near198 rather than accepting a whole increment above200.
This explains a plausible launch-delay mechanism, **not a uniquely proved
mechanical/electrical root cause**; saved data cannot separate friction/load,
branch supply or encoder pickup. Success of a particular new launch effort is
not already hardware-verified.

Propose one **Voice FORWARD-only, RIGHT/A one-shot startup effort floor** at the
existing **200permille maximum (CCR160)**, starting at the first already-authorized
PI/apply cycle. Normal PI must still execute with real valid/fresh feedback; its
API/state/integral must not be fabricated or seeded. B and every Hand-source path
retain their current PI outputs. Scope to the accepted bench demo direction,
not all commands or global gains.

The floor ends as soon as A is genuinely startup-confirmed by Monitor; it cannot
rearm after later speed loss or a KEEP. It also ends on any STOP/source expiry/
mode/session/reset/revoke/invalid feedback/uncertainty/fault. Bound it to the same
generation and original440ms startup window: the existing Monitor must still
fault/off at the deadline if confirmation fails. No larger PWM, longer startup
deadline, lower5RPM/60ms/6count threshold, skipped Monitor, hidden fault clear,
shortened pulse to evade Monitor or automatic restart. Existing final hardware
commit guards/20% cap/UART120/160/200/4s/source exclusion remain mandatory.

If approved: smallest change in STM32 B2 adapter only, focused startup/cancellation/
cap/handoff/Hand-unchanged host regressions, relevant existing gates, then one
STM32 powered candidate build/manifest. Bridge/PC UDPv2 and ESP32 Hand remain exact.
Deployment/recovery from the current hard latch is a separately authorized
operator action with VM disconnected, fresh confirmation and existing recovery
gates. After software validation and deployment approval: **one powered FORWARD18
retest**, no repeated accepted source-loss batch, no PI matching/tuning campaign.
Accept slight wheel mismatch within existing protections; if launch still fails,
stop at that evidence rather than iterating speculative powered pulses.

No correction implemented or hardware command issued by this review. Preserve
M9.1 Hand motion/dead-man acceptance and its deferred cases. Powered explicit
Voice STOP/cross-source STOP/microphone/full B2/ground and MOTOR-STARTUP-01 stay OPEN.
