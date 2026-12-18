**Superseded: network dependency removed for this isolated button test. Preserve the failed attempt and use [RF-only one-command procedure](M10_HAND_TO_VOICE_RF_ONLY_RUNBOOK.md). UDP STOP remains a separate OPEN communication item.**

# Remaining HAND-to-VOICE only — single terminal, VM-OFF

Prepared/software-mock verified, actual remaining hardware result PENDING.
Previous natural VOICE-to-HAND943ms is independently accepted; its ABORT/6788ms tail
remain unchanged. No firmware build, flash, reset or new device identity readback.
New Hand timing app, Bridge RF5, STM32 F-01 and Voice V3 retained.

Close old console/SWD/capture processes. Keep motor VM physically disconnected,
dead-man released, IMU stationary on table/Neutral. Do not power-cycle/reset boards.
Use only this new unconsumed remaining-direction folder, not the aborted run.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_to_voice_20261218_01/triple/run.sh
```

1. At prompts type `VM OFF`, then `FPT Telecom` (Home Wi-Fi profile). The script
   verifies retained Hand/Bridge/STM32 readback files and new helper/source pins,
   checks USB ownership and starts one bounded console initialization/capture.
   It does not repeat flash identity acquisition.
2. Require `READY / HAND ACK CONFIRMED`. This is a fresh console **HAND admission
   request/ACK**, not a repeated physical VOICE-to-HAND Triple. No initial console
   VOICE request is sent. Current output-off/zero-START telemetry and connectivity
   STOP are checked automatically. Ignore generic legacy A/B/C/PC instructions;
   the launcher owns those stages and starts no microphone/movement client.
3. Only at `ONE stationary Triple Click to VOICE`, use the other hand to click
   three times naturally. Press about200–300ms, released gaps150–250ms, entire
   sequence within2000ms including final20ms release qualification. Your previously
   observed943ms rhythm is valid; there is no minimum total1s. Do not tilt the IMU.
4. Observe three edge pairs, RELEASE n=3/COMPLETE, one REQUEST, matching Hand/Bridge
   confirmation and actual central selected4/outcome10/state0. Script prints
   `ACTUAL VOICE ACK MATCHED; settling7s...`. **Do not click again.**
5. If host seven seconds elapse before samples cover seven central seconds, it
   prints `WAIT: valid post-ACK telemetry still accumulating; same40s gate deadline,
   no further click.` Continue waiting. Only ≥7000ms sampled post-ACK settled proof
   produces `PASS VOICE ACK +SETTLED`. All safety/freshness guards remain active.
6. At final prompt type `VM OFF`. A/B close automatically, Home reconnects and the
   offline inventory is saved. Require `ISOLATED PROCEDURE COMPLETE`. Stop here;
   no additional Triple, held-deadman, F-01, ASR or powered direction test.

Exactly ONE physical Triple/request HAND-to-VOICE; zero START. Same40s toggle deadline,
300s capture,1s telemetry freshness, mode/ACK/STOP/authority/runtime protections.
Console keeps one open per port and retains all raw bytes/edge logs. The original
291-file deployment/trial, ABORT and source preimages stay untouched; new evidence
is only under `hand_to_voice_20261218_01/triple/`.

On REJECT, missing/wrong ACK, mode/output/fault/telemetry abnormality or expiry:
Ctrl+C, keep VM disconnected, let owned children close. Do not retry, clear markers,
reset or reflash. After closure, if still on SoftAP:

```bash
nmcli --wait 20 connection up id 'FPT Telecom'
```

Return new raw evidence for offline review. A failure here does not erase the
previous independent VOICE-to-HAND result. A normal procedure is still pending
raw-evidence acceptance; no physical movement, obstacle protection or general
communication reliability claim follows.
