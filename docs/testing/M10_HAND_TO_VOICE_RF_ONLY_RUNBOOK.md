**ON HOLD: this attempt failed with ELIGIBILITY_LOST. Do not execute another campaign. See [actual predicate investigation](M10_TRIPLE_ELIGIBILITY_REVIEW.md); current diagnostic source overlay is not built/deployed. Historical procedure below retained.**

# Remaining HAND-to-VOICE — RF-only, one terminal

VM physically disconnected throughout. No Wi-Fi switch, UDP, Voice client,
microphone, firmware build/flash/readback or intentional reset. Same verified new
Hand timing/RF5 Bridge/STM32 F-01, Voice V3 untouched. Previous VOICE-to-HAND943ms
functional PASS and all historical ABORT results remain intact.

Close old serial/SWD/capture processes. Leave dead-man released and IMU stationary
on table in its calibrated Neutral position. Do not reset/power-cycle boards.
Leave the PC's current Wi-Fi as it is. Execute this new unconsumed procedure ONCE:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_to_voice_rf_only_20261218_01/triple/run.sh
```

1. Type `VM OFF` after checking physical motor-power isolation. No network profile
   prompt. Retained readback bytes/source/USB checks and background captures are
   automatic. No fresh device identity readback is performed.
2. Wait `READY / HAND ACK CONFIRMED`, then `HAND ADMISSION PASS`: actual central
   HAND admission ACK plus at least7s current output-off/stationary paired telemetry.
   This is a restrictive console admission request, not a repeated physical
   VOICE-to-HAND Triple. No connectivity STOP request or UDP success is required.
3. Only at `ONE stationary Triple Click to VOICE`, use the other hand for ONE
   natural three-click sequence. Press roughly200–300ms, release150–250ms; complete
   within2000ms including the final20ms release qualification. Your943ms gesture
   is valid; there is no minimum1s. Keep IMU still.
4. Require edge count3/COMPLETE, one REQUEST, matching Hand/Bridge CONFIRMED and
   actual central VOICE ACK. Do not click again. Wait through `settling7s...` and
   any accumulating-telemetry WAIT until `PASS VOICE ACK +SETTLED`.
5. Type final `VM OFF`; require `ISOLATED PROCEDURE COMPLETE`. Captures/console
   close and raw evidence is inventoried. Network remains unchanged. Stop here.

Exactly one physical Triple HAND→VOICE,0movement START, no /confirm or other action.
Same40s gesture/ACK/settle budget,300s capture,1s snapshot/heartbeat freshness,
mode/authority/output/fault/sample-gap protections; no safety deadline changed.
The RF-only action guard also rejects UDP, microphone/PC and fault-phase commands.
No C1/C5 or historical deployment/session command is part of this run.

Any rejection, wrong/missing ACK, unexpected START/output, stale/gapped telemetry,
fault/reset/corruption or expiry: Ctrl+C. Keep VM disconnected, let owned children
close, preserve ABORT/raw exits; no retry/reset/reflash/marker removal. There is no
network cleanup command because this procedure never changes Wi-Fi.

Evidence is only in `hand_to_voice_rf_only_20261218_01/triple/` (console, paired
snapshots/CLI, rf_admission, edge/ACK/toggle records and launcher exits). Return it
for offline review. It does not resolve the separate unconfirmed UDP STOP transaction
in HAND (M10-XSTOP-ACK-01), held-source/F-01 or wider system safety/reliability gaps.
