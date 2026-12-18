**Deployment completed; natural VOICE-to-HAND accepted independently, original test ABORT retained. Do not repeat deployment or its two-toggle test. Use [remaining HAND-to-VOICE command](M10_HAND_TO_VOICE_RUNBOOK.md).**

# Hand natural Triple Click — approved operator deployment and isolated VM-OFF test

Local checkpoint **6293c410d3f7c0208b3c1bdd29bd5ef328fa6f90**.
Hand build PASS; **NOT DEPLOYED / HARDWARE PENDING**. VM physically disconnected
throughout. No Bridge/STM32 rebuild, flash, reset or readback. Voice V3 unchanged.
No microphone, held-source, F-01 or powered movement test in this procedure.

## 1. One terminal — offline check

Close old serial consoles, capture/PC/debug owners. Physically trace Hand USB cable
to by-path0:4 (do not rely on ttyUSB numbering); Bridge remains0:2. Hand expected
MAC38:18:2b:2e:e9:d4. Dead-man released; IMU stationary Neutral on table; VM unplugged.
Keep existing Bridge/STM32 connected as needed; do not reset them.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_timing_20261218_01/deploy/check.sh
```

Require `OFFLINE pins/artifacts PASS. No device access.` Hashes, configuration,
helper/scripts/installed loader and old RF5 artifact identities are checked.
Do not rerun historical session scripts or prepare another directory.

## 2. Same terminal — Hand flash + full readback in one command

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_timing_20261218_01/deploy/flash_hand.sh
```

The helper checks by-path existence, access and exclusive ownership before claiming
an attempt. At physical-board prompt type:

```text
HAND 38:18:2b:2e:e9:d4 VM OFF
```

ONE fresh ROM connection115200/8N1, one RAM stub, actual MAC before any write, one
reviewed write sequence (DIO40m/2MB, erase_all=false, write attempts1). Programming
uses installed esptool write_flash with its MD5 checks. Same stub then runs three
supported whole-image read_flash operations, no custom chunk/cache/retry workflow.
Each complete read must match size, all bytes and SHA256. App reset only after all
three PASS. Do not press EN/BOOT, reopen console, interrupt or unplug during transfer.
Fixed600s worker budget, actual exit/output/state saved. No separate readback command
is necessary; splitting commands would create another serial session.

| Offset | Image | Bytes | SHA256 |
|---|---|---:|---|
|0x1000|bootloader|25984|d6c3152587d730ab8df50456bccf77f233cc2cabf1043e56cfbafbe4ec319a23|
|0x8000|partition table|3072|7f00b6c042a89b15b0cac534f82ed988caf29278ff5700b0c511eb1b5bb7c820|
|0x10000|Hand application|776240|06c4e9c390f7a43a979cf3afaae9760d28046f6c4c45482343e8f2d8e18dea37|

Require actual MAC match, successful write verification, three
`FULL_READ_RESULT ... byte_and_SHA_identity: true`, then
`HAND FLASH/FULL READBACK PASS`. Only then the test command is eligible.

Evidence: `.../hand_timing_20261218_01/deploy/hand/worker.log`, operations.jsonl,
three full readback BINs, result.json and worker_exit.json. A failed/short read
remains FAIL; preserve it and stop. Do not reflash just to obtain another readback.

## 3. Same terminal — isolated HAND then VOICE, zero START

After Hand full identity PASS, keep VM unplugged and IMU fixed on table. Do not run
microphone or send/confirm any movement command.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_timing_20261218_01/triple/run.sh
```

At prompts type `VM OFF`, then exact Home profile `FPT Telecom`. This reuses new
Hand full readbacks plus existing verified Bridge/STM32 files; no device identity
readback is repeated. It checks USB ownership and runs current zero-START telemetry.

Launcher owns background console/capture and automatically executes C1 network/
powersave/connectivity STOP. No separate A/B/C commands or RX diagnostic/reopen.
Single-open startup requires fresh calibrated Neutral, five clean seconds then
actual central VOICE ACK; late corruption/reset/stale/fault still aborts. Ignore
old generic A/B/C/PC instructions printed by reused helpers; this launcher controls
those stages and does not start a microphone or PC movement client.

1. At `ONE stationary Triple Click to HAND`, use other hand: three natural presses
   about200–300ms each, gaps150–250ms. Example250/200/250/200/250 +20ms final debounce
   is1170ms. Do not knock/tilt the IMU. There is no minimum total1s requirement;
   maximum total2000ms and press60–400/gap60–600 are inclusive.
2. Observe CLICK PRESS/RELEASE with durations/count. Third qualified release must
   show n=3/why=COMPLETE, then one REQUEST. Require Hand CONFIRMED, matching gesture/
   attempt Bridge submission and actual central HAND ACK. Launcher prints
   `ACTUAL HAND ACK MATCHED; settling7s...` then `PASS HAND ACK +SETTLED` only after
   seven seconds post-ACK output-off telemetry. Do not click while settling.
3. At `ONE stationary Triple Click to VOICE`, repeat ONE natural sequence. Same
   actual ACK/settled checks; require `PASS VOICE ACK +SETTLED`.
4. Type final `VM OFF` to attest VM stayed physically disconnected. Launcher closes
   captures/console and returns Home; require `ISOLATED PROCEDURE COMPLETE`.
   Preserve `triple/` raw serial, edge/mode records, CLI/snapshots, toggle_results,
   actual child exits and offline inventory for review. Completion is preliminary
   procedure evidence, not automatic hardware acceptance.

No single/double/long-hold acceptance repeat, held-source, F-01 or direction motion.
Exactly two mode requests/toggles and zero START required. Rejection reason is
saved/displayed (PRESS_SHORT/LONG, GAP_SHORT/LONG/EXPIRED, TOTAL_EXPIRED,
RELEASE_BOUNCE, ELIGIBILITY_LOST). On any reject/missing ACK/extra request/START/
reset/fault: stop and preserve, do not click a second attempt.

## Abort

Keep VM physically disconnected. Ctrl+C in the single operator terminal; launcher
records ABORT, closes owned children with bounded cleanup, preserves actual exits.
During flash, a failure may leave programming incomplete and app reset is withheld;
no automatic retry/reflash/application start. Do not proceed to test without identity
PASS. Do not unplug unaffected boards to recover. Return evidence for review.

After test processes close, if Wi-Fi is still SoftAP:

```bash
nmcli --wait 20 connection up id 'FPT Telecom'
```

Do not remove markers/ABORT or rerun either command after a consumed attempt.
Previous Hand RF5 images/readbacks remain retained for separately reviewed rollback;
no automatic rollback is included. Remaining held-source/F-01 checks await this
isolated result review.
