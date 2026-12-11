# B1 freshness/Hand intent — separate hardware retest runbook

Prepared software-only,11/12/2026. Do not execute during the correction task.
Use final_manifest.json under evidence/B1_ICR/FRESHNESS_INTENT/software_20261211_01.
No continuous four-direction sweep under one intent. VM physically disconnected;
B1 output permanently inhibited. No code edits/builds during the hardware task.

1. Verify exact selected Hand/Bridge/STM32 hashes/configs; the STM32 image now
   changes and must use the new freshness logic. Flash only in the separately
   authorized hardware task. Use the selected STM32 ELF for addresses/layout,
   not old snapshot addresses. Confirm physical preparation once, open consoles
   once, settle/calibrate in the same Neutral pose. Record counter baselines.
   Source VALID=0 may keep liveness but must never create authority. Baseline
   should show live tuple/20ms command updates and inhibit/STBY LOW/PWM OFF.
   Only if FAULT remains: fresh disabled valid Neutral first, one K0 press/release;
   READY needs no K0. No reset loop to hide an availability problem.

2. Inspect the existing gesture log suffix:
   `btn[ok/raw/db/why/q/intent/age]`. ok=1 means diagnostic mailbox available;
   raw=1 released/HIGH, raw=0 pressed/LOW. db=0 NEED_RELEASE,1 RELEASED,2 HELD.
   q is Hand Neutral/release qualification; intent is the local token (active
   eligibility is assessed with why, protocol flags and STM32 state). age is ms
   since owner sampled/copied diagnostics, not a physical press timestamp.

   | why | Meaning |
   |---:|---|
   |0|Waiting for session/status link|
   |1|STM32 fault blocks Hand activation|
   |2|Invalid/stale acquisition or non-transition invalid input|
   |3|New stable release required|
   |4|Fresh valid Neutral required|
   |5|Released/qualified, waiting for a new press|
   |6|Qualified press, waiting for first eligible direction|
   |7|Direction active|
   |8|RF hold/integrity gating; no active intent allowed|

   After recovery/session sync: release at valid Neutral => raw1/db1/q1/why5.
   Fresh press/debounce at Neutral => raw0/db2/why6/intent>0; STM32 pending intent,
   command0/auth0, never START from Neutral alone. Verify this before tilting.
   During FAULT expect why1/q0; disabled Neutral reception still permits local K0.
   These diagnostic fields cannot authorize anything and are500ms/transition
   console observations, not a full edge trace. Missing ok or raw not changing
   must be reported; do not infer the GPIO level from disabled protocol flags.

3. Test each direction independently: release+Neutral at least2s; press/hold at
   Neutral1s; tilt only to the target and hold4s; release while tilted2s; return
   Neutral released2s. Repeat FORWARD/BACKWARD/LEFT/RIGHT with a new press cycle
   every time. Expected command1/2/3/4 and one START per cycle; output inhibited.
   Initial filter/dwell AMBIGUOUS may wait without motion under the pending
   qualified intent. Ambiguity after START must STOP and invalidate intent;
   do not reuse that hold to continue another direction. Record blocked poses
   and classifier reasons instead of calling the operator-reported pose a PASS.

4. Fresh cycle: START one direction, then return Neutral while holding => STOP;
   tilt again while held => no resume. Release/Neutral/new press is required.
   Exercise invalid/ambiguous input while RUNNING and while idle: RUNNING revokes,
   idle reports remain live without a spurious LINK_TIMEOUT/K0 demand. Release
   always has priority. Use comparable timestamps for logical STOP only when
   available;500ms button logs cannot prove a tight latency or physical stopping.

5. Separate intentional Hand source loss, reconnect/held-at-boot and independent
   Hand/Bridge/STM32 reset-safety cases. Verify real silence/stale-beacon timeout,
   session renewal, no stale authority, and no auto-resume. Restore fresh valid
   disabled Neutral, K0 only if genuinely faulted, then a new Hand action. Keep
   existing RF interruption policy: retained ticket, controlled STOP/session
   recovery, missing callback stays locked. Capture first fault/counters; stop
   affected tests for persistent lock, availability blocker or safety violation.
   No firmware correction or timeout relaxation during retest. Close captures,
   save raw evidence/deltas and issue the B1 verdict before considering B2.
