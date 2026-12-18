**18December timing source overlay pending Hand-only build/deployment review. The already-consumed Triple attempt remains ABORT; old script source pins must not be bypassed. Next isolated procedure: [natural timing VM-OFF plan](M10_TRIPLE_CLICK_ISOLATED_VM_OFF_PLAN.md).**

# M10 RF5 remaining VM-OFF — one terminal, independent phases

18December2026. PREPARED / SOFTWARE-MOCK VERIFIED, NOT HARDWARE VERIFIED.
Supersedes the diagnostic/reopen and combined A/B/C sequence. Preserve sessions01–07;
never clear their ABORT/markers. RF5/V3 and motor/authority/STOP/deadlines unchanged.
VM physically disconnected throughout; no powered operation, build, flash, readback
or explicit reset. IMU stationary on table; other hand presses button gently.

One launcher owns B console and A SWD capture in background, checks retained images,
connects SoftAP/validates powersave/sends admission STOP, then runs the existing PC
procedure in this terminal. It closes owned processes and returns Home normally.
No separate RX qualification, P0/C0 command, terminal coordination or cold boot.
All raw serial bytes, PC events, telemetry, actual exits and failures remain saved.

## 1. Triple / held-source / pause-resume — zero START

Close old serial/SWD/PC processes. Leave dead-man released, IMU calibrated Neutral.
Do not unplug/reset boards to start. Execute ONCE:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_remaining_20261218/triple/run.sh
```

At initial prompts enter `VM OFF`, `DEPLOYED RF5`, `FPT Telecom` after checking actual
VM isolation and unchanged boards. Preparation/identity/USB checks are automatic.

The same serial connections stay open. Initial open corruption/POWERON boot records
are retained and may occur only in the first5s. Require5 clean seconds, fresh repeated
calibrated Neutral (maximum30s), then actual central VOICE ACK within unchanged5s.
No readable periodic Bridge log is assumed: the requested actual ACK supplies its
fresh response. After this transition any corruption/reset/calibration loss/stale
Hand stream fails; central freshness/output guards remain active. No reopen/retry.
Expected `READY / VOICE ACK CONFIRMED`, then automatic capture/C1 STOP and mic startup.
Ignore historical A/B/C coordination messages; the launcher performs those steps.

At microphone READY, **say nothing**, type `/pause`; require PAUSED / STOP confirmed.
Do not repeat Forward recognition, pending, single/double/long-hold tests from06.
No `/confirm` is allowed in this phase.

| Step | Action/input in this terminal |
|---|---|
|1|ONE stationary Triple Click to HAND; wait actual ACK chain and `READY GATE /gate triple_hand`, then type `/gate triple_hand`. |
|2|Released/Neutral: type `/gate setup_held`; wait actual VOICE ACK. |
|3|Hold button at Neutral, tilt gently to a valid direction, hold stable≥7s, then `/gate held_ready`. Keep held through actual HAND ACK. |
|4|Keep held≥7s with no START; type `/gate held_checked`. Release, return table/Neutral and stabilize≥7s. |
|5|ONE stationary Triple Click to VOICE; wait actual ACK chain and `READY GATE /gate triple_voice`, then type `/gate triple_voice`. |
|6|`/resume`, wait LISTENING, `/gate resumed`; at DONE type `/quit`. |

Triple contract: each press60–250ms, gaps80–350ms, total≤1500ms, final release≥20ms.
Practical target press100–150ms, gaps150–200ms. Do not knock/move the IMU.
Actual ACK chain: Hand REQUEST +Hand CONFIRMED outcome1/known1/actual1(HAND) or4(VOICE),
matching Bridge RESULT/submitted1 and central MODE_RESULT outcome10/selected1 or4/state0.
READY additionally requires≥7s after ACK and≥7s post-ACK settled output-off telemetry.
Neutral alone or seconds from a click are not acknowledgement.
No REQUEST, INVALID/FAST_MOTION, UNKNOWN/refusal or missing ACK: abort, no second series.

Expected `TRIPLE PHASE COMPLETE`, then final `VM OFF` attestation. Launcher closes
A/B and returns Home. Raw review identifies F-01 as NOT PLANNED, not missing/failure.
Triple evidence can be reviewed/accepted without running F-01.

## 2. F-01 — separate evidence, exactly one manually confirmed logical START

Only when ready to perform this separate scope; it does NOT repeat Triple acceptance
or depend on its completion marker. Verify VM still physically disconnected and no
fault remains from an unreviewed failed attempt. Execute ONCE:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/m10_rf5_remaining_20261218/f01/run.sh
```

Same three initial attestations and single-open admission. No microphone/ASR run here.
The launcher automatically finishes zero-START admission and starts a fresh bounded
fault capture; no dummy Triple-complete marker is created.

1. Type `ONE MONITOR START VM OFF` only at its prompt. At Forward pending type
   `/confirm 1` ONCE. Expected ACCEPTED/ACTIVE then Monitor startup fault440–460ms.
   Actual PC exit2 is EXPECTED_MONITOR_FAULT_STIMULUS, never rewritten as normal exit.
2. At prompt ONE Triple Click while FAULT; require actual recognized request and
   UNKNOWN/refused response, no mode/fault clear; type `FAULT CLICK DONE`.
3. Hold Hand tilted; type `HELD`. Require HAND ACK while original fault remains.
   Press/release K0 once while held; recovery must be rejected; type `K0 BLOCKED`.
4. Release/Neutral, wait fresh released proof; type `RELEASED`. At next prompt
   press/release K0 once; type `RECOVERED`. Require exactly one recovery/no restart.
5. ONE Triple Click to QUERY the unknown gesture, not toggle; require STATUS HAND;
   type `QUERY HAND`. No repeat if response missing.
6. At prompt `ARM ONLY`: fresh authorization then STOP, no new START. Require final
   settled off tail and `F-01 PHASE COMPLETE`; type final `VM OFF` for normal closure.

Firmware Monitor, K0 restrictions, source proof, authorization and one-START guard
are unchanged. An unexpected fault/UNCERTAIN/START is ABORT, not an expected fault.

## Abort / evidence

On any abnormality keep VM disconnected, press Ctrl+C in this one terminal. Launcher
latches ABORT and closes owned PC/A/B with bounded cleanup; PC retains fail-closed STOP.
No retry/reopen/reset/K0 recovery outside the declared prompts. After owned processes have closed, return Home if still on SoftAP:

```bash
nmcli --wait 20 connection up id 'FPT Telecom'
```

No completion gate or marker cleanup is needed after ABORT. Keep the phase folder,
including raw console/capture/PC data and launcher_exit.json, for review.
Do not start the other phase after an abnormality until evidence is reviewed.
Each phase folder contains its raw console/PC/capture records and launcher_exit.json.
A completed phase is not revoked by a later independent phase failure; raw failures
within either phase remain failures. No automatic hardware acceptance is generated.
