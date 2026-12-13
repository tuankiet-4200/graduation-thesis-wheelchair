# B-Lite: physical motor motion achieved; STOP acceptance remains open

13 December2026, offline saved-evidence review on `develop`. No device access,
firmware/tooling change, build, flash, reset or K0 by Codex. This checkpoint
supersedes the earlier pending-first-FORWARD next actions. Preserve all captures,
including failures and interrupted trials; do not repeat Hand4/4 or FORWARD proof.

## Confirmed milestone and scope

**Wireless Hand → ESP-NOW Bridge → STM32 → PI/PWM → physical wheels/encoders is
observed working.** Operator confirms physical wheel rotation in the four trials
below. Each saved capture independently proves fresh intent, one new START and
generation, targets right/left +30/+30RPM, PI enable mask3, STBY1, real changing
encoder counts, positive normalized speeds and Monitor RUNNING2. This is a real
powered integration milestone, not a host simulation or merely a START cue.

All four complete trial acceptances remain **FAIL/incomplete**: the operator did
not release Dead-man, the helper aborted with output/authority still active and
there is no saved safe ending. Some trials began with VM already ON; exact physical
VM timing per attempt is unknown. VM-OFF assertions/Enter events cannot establish
that physical procedure. Do not grant procedural/preflight PASS retrospectively.
The saved readbacks match the unchanged current combined candidate:
[Bridge UART recovery manifest](evidence/B_LITE/BRIDGE_UART_RECOVERY/software_20261213_01/final_manifest.json).
STM32 powered34156 bytes, SHA256
`849f71505b561a0295e77b8e787ff938513d9ef29564fc9482f193ca294b66ff`;
wire3/snapshot v3,88 words. The review does not modify an artifact or manifest.

## Four motion captures

All paths below are under
`evidence/B_LITE/hardware/powered_bench/bridge_uart_recovery_retest/`.
Raw encoder deltas are from the first saved START snapshot to the last snapshot;
RIGHT/A wraps32 bits, LEFT/B16 bits. Negative RIGHT raw counts are expected:
the adapter normalizes RIGHT exactly once; both reported forward speeds are positive.
Speeds shown are the paired samples at first saved Monitor confirmation, not an
independent tachometer calibration or measured physical stopping latency.

| Capture | Samples | START tick / generation | Confirmation after START | Right/left RPM at confirmation | Raw count delta right/left | Peak PI duty right/left (permille) | Peak CCR1/2 |
|---|---:|---|---:|---|---|---|---|
| `first-forward_nzoy17fl/capture_e83c9pw5` |216|879289 /1|454ms|23.142 /18.857|−1394 /+1434|184 /151|147 /120|
| `first-forward_xeglh_la/capture_q8crkea2` |132|936347 /2|423ms|26.142 /18.857|−1404 /+1445|198 /151|158 /120|
| `first-forward_7vv5x67l/capture_ig2i0l6q` |151|973554 /3|443ms|21.857 /19.285|−1433 /+1455|176 /151|140 /120|
| `first-forward_t5w_l7kd/capture_r_brt6l8` |128|1050987 /4|254ms|13.285 /15.428|−1314 /+1335|157 /149|125 /119|

These are first **sampled** confirmation ages. The454/443ms observations do not
mean the440ms firmware deadline was extended; SWD samples occur after internal
confirmation. All four reach Monitor RUNNING without a latched fault in capture.
Peak sampled normalized wheel speeds approach29.6RPM. PI enables increase by2
each trial; controls increase112/112/116/108 between first/last RUNNING samples,
refreshes120/122/124/116, and integrators evolve. Duty≤200permille and CCR≤160
throughout; final sampled duty right/left is163/151,161/151,161/151,157/149.
The full ranges and source hashes are in the derived verification JSON.

## Why all four release checks failed

`tools/b_lite_powered_bench.py`, `Capture` PULSE/WAIT_END:

1. START is saved; first Monitor confirmation (or the1s host pulse budget) emits
   `release_cut_VM` and enters WAIT_END. Confirmation cues occur254–454ms after START.
2. At host elapsed≥2s **after the cue**, active output/authority causes an abort.
   The declared30s ending window does not override that short powered abort gate.
3. Actual aborts are2.047/2.091/2.086/2.094 host seconds after the cue, at target
   START ages2532/2528/2553/2369ms. This is before the4s firmware request bound.
4. Every intervening snapshot retains the same intent, commandFORWARD1,
   authorization/drive1, PI mask3 and active PWM. Accepted sequence advances
   +102/+104/+104/+104 after the cue. STOP counter, session, UART/parser/overflow,
   soft/resync/hard counters do not change during any of these four captures.

**Operator follow-up confirms the button was not released and cues were missed.**
Continued FORWARD is consistent with the held input; the helper correctly refused
to declare a safe ending. No corrupted-frame, communication-loss or released-input
firmware STOP defect is demonstrated here. These attempts do not test a physical
release edge, Neutral STOP, STOP latency or the4s terminal behavior. Without the
follow-up, snapshots alone would not identify the physical button state: v3 has
no raw/debounced GPIO or last_packet flags. A host cue is never a measured release.

Offline replay of the powered subsection of each saved sequence reproduces the
exact helper exception. This is analysis of real saved data, not new hardware data.

## Final interrupted K0 capture: a separate startup fault

`first-forward_bnanngu6/capture_tc4rpu5x`:63 snapshots, tick1140966→1148317.
The first snapshot is **already faulted**; no new START or recovery occurs in this
capture. The fault is ICR4=`ICR_MOTION`, backend bit8=`B2_MONITOR`, Monitor reason1=
`STARTUP_FAILURE`. Motion reason14=`EXTERNAL_FAULT` is downstream propagation,
not an independent clock/transport failure. The immutable first record is:

- Generation6/start tick1128201, trip/first tick1128641: exactly440ms.
- First origin8, stage4 (Monitor evaluation); first Motion reason2=STARTED.
- First speed age/computed age0: acquisition was fresh at the trip. This does not
  prove sufficient wheel motion or available VM; wheel-specific failed criteria
  and physical VM state at that start are not saved in this diagnostic schema.
- Every snapshot retains that original record; outputs, drive, authorization,
  PI, STBY and CCRs are0. UART553/parser1/overflow0/hard0 are unchanged; RX+21413
  and accepted sequence605→969 continue. No current TRANSPORT fault is present.
- Helper issues one eligible VM-OFF K0 cue, then the capture ends by
  KeyboardInterrupt. Recoveries remain0; a successful physical K0/recovery is
  **not established**. Preserve the latch/first record; no remote clearing/reset.

Starts/generation6 are distinct from the four documented generations1–4. Do not
attribute this first fault to those successful-motion starts, to a failed release,
or to a unique power/software cause. Intervening starts are not all covered by the
four listed motion captures. Actual VM timing remains an important limitation.

**Operator clarification after this review:** before starting `first-forward_bnanngu6`,
the operator pressed Dead-man and gestured FORWARD directly without a PC helper.
This is consistent with the recorded chronology: FIRST_FAULT tick1128641 is
**12325ms before the first saved snapshot**, and current generation6 `start_ms`
matches the first record's1128201. The fault is pre-existing when capture begins;
the later K0 cue is a response to that latch, not its origin. The startup trip
is not evidence of a helper or Bridge defect. There is no recorded source/transport
first cause for this event.

The autonomous firmware does not require a PC test command to move:
`Core/Src/main.c` continuously calls `icr_stm32_step()`, and Hand authorization
reaches the existing motion backend. The PC helper records snapshots and provides
operator cues; it is not the motion authority or a physical power interlock.
An unrecorded FORWARD can therefore START and trigger the normal Monitor.

The **confirmed failure condition** is that at least one commanded wheel had not
met startup confirmation by440ms: directed speed≥5RPM with60ms qualification and
≥6 directed encoder counts under `MotionMonitor`. Fresh sample ages0 exclude stale
acquisition as the recorded first cause, but do not prove motor power, actual
rotation or correct feedback magnitude. VM OFF/insufficient VM or missing/insufficient
wheel feedback during that outside-capture attempt remain possibilities; the
saved record cannot choose among them. The particular physical cause and which
wheel failed are unproven. No extra FORWARD, reset, flash or diagnosis is needed
merely to reinterpret the already-saved latch.

## Recurring session changes: bounded assessment

Six adjacent saved failures were checked for context, without a new campaign:
`xppqluip`, `3yk5h5gz`, `tqc5cpn0`, `dniq7vcz`, `1ndpa_oj`, `r70y3xlm`.
All have the same session high, increasing ticks/counters and no counter rollback;
their recorded session-change aborts do not demonstrate an STM32 reboot.

- `xppqluip`, `3yk5h5gz`, `tqc5cpn0`, `r70y3xlm`: low session+1 and soft+1,
  no STOP/UART/parser/overflow increment between the helper reference and abort.
  These are communication revocations, not a new hard TRANSPORT latch. Exact soft
  caller (freshness vs existing local service/queue guard) is not encoded in v3.
  Continuous bytes alone do not exclude source-freshness expiry; no timeout change
  or firmware fix is justified by this trace.
- `dniq7vcz` and `1ndpa_oj`: low session+1, STOP+1, soft unchanged, outputs
  inhibited at abort. This matches the existing STOP→revoke/session-renewal path;
  a session increment is not by itself a communication failure or physical reset.
  `1ndpa_oj` has an intervening generation5; do not silently count it among the
  four accepted motion proofs or infer the human input that caused STOP.
- Within each of the four successful-motion captures, session and all error/
  soft/resync counters are stable. No new communication correction is required
  to explain their release failures.

`comm_rx_ms`/`comm_beacon_ms` retain the proof saved by `save_proof()` at a prior
revocation; when hold is clear they are not live latest-source ages. Their old
values in the final hard-fault capture cannot be interpreted as stalled RX.

## Minimum correction proposal and shortest continuation

**No firmware correction, rebuild or additional communication diagnosis is
justified by these release failures.** Correct the operator orchestration and
interpretation in the existing powered helper/runbook, not the runtime deadlines:

1. Before any activation, explain the entire short pulse/release action while
   outputs are inhibited. Use generous VM/Enter, Neutral press and gesture
   preparation windows. The operator performs a pre-briefed tilt→brief rotation→
   release/Neutral action, without waiting to read a cue shortly after START.
   A live host cue is supplementary; independent physical cutoff remains reachable.
   Do not lengthen the actual powered exposure,4s request/440ms startup limit,
   freshness limits or any output gate to accommodate terminal reading.
2. Distinguish `release requested` from **observed** STOP/revocation and safe
   inhibition. If the operator keeps holding, record `release not performed`,
   retain the failed ending/abort, and do not label it firmware STOP latency.
   Once safely inhibited, allow a normal human window for Neutral/confirmation.
3. Treat a new STOP with fully inhibited outputs after START as a terminal safe
   revocation even if it precedes the helper's release cue. Do not silently
   reauthorize after any session change. Unexpected changes/soft/hard faults still
   revoke the trial; no automatic retry or fault clearing is proposed.
4. Parameterize the **existing** powered helper for one independent BACKWARD,
   LEFT or RIGHT case (right/left targets −30/−30, +30/−30, −30/+30RPM), rather
   than adding a helper or replaying FORWARD. Capture release STOP in the next
   direction trial; use a separate intent for Neutral STOP. Keep individual case
   verdicts and the existing1s host pulse budget/cutoff plan until an explicit
   bounded safety-test procedure is reviewed; a short first pulse alone is not
   independent INVALID/loss/reset acceptance.

**Exactly one next step:** a tooling-only continuation change to that existing
helper, with focused host tests for these cue/terminal-revocation semantics and
direction parameter. This review does not implement it or issue a new hardware
command. Current FORWARD-only command must not be rerun as another proof attempt.
At subsequent operator execution, VM must start OFF, the saved fault must recover
only through the existing fresh-source/stationary/eligible K0 gate, and every new
direction requires release→VALID Neutral→fresh press. No K0 while VM ON.

Then perform the missing powered BACKWARD/LEFT/RIGHT cases and independent
release/Neutral/INVALID/loss/no-auto-resume/reset/recovery acceptance on the secured
bench. Combine compatible motion/release cases, without awarding an independent
STOP on Monitor preemption or physical VM cutoff alone. Ground demo, full B2,
powered safety and MOTOR-STARTUP-01 remain OPEN. The existing scoped source/fuse
unknowns remain recorded; this milestone does not certify their characteristics.

## Evidence and verification

[Verification JSON](evidence/B_LITE/powered_motion_progress_review_20261213_01/verification.json)
and [offline verifier](evidence/B_LITE/powered_motion_progress_review_20261213_01/verify_saved.py):
11 captures checked, main five690 snapshots. All saved file hashes, command-log
hashes, full powered STM32 readbacks, ordered raw snapshot decodes, schema and
sampled output gates PASS. The five reviewed source/helper hashes match the
candidate manifest; no code drift is used to explain the saved trials. Four
existing-helper saved-data replays reproduce the exact release abort. Original
first-fault fields remain identical throughout63 final snapshots.

Rerun offline only:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B docs/testing/evidence/B_LITE/powered_motion_progress_review_20261213_01/verify_saved.py
```

No new firmware/tooling implementation or target build; existing host regression
results retain their prior scope. Git: develop, pre-existing dirty/untracked work
preserved; this review adds derived evidence/docs and updates status/roadmap/runbook.
No stage/commit/push or historical evidence replacement.
