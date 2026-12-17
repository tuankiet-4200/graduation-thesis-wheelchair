# Hand eligibility diagnostic — approved Hand deployment + ONE RF-only Triple

Local checkpoint **5b6f6d88536625b90e866f728d4ce334c7960685**. Hand target build PASS,
NOT DEPLOYED/HARDWARE PENDING. VM physically disconnected throughout. Preserve all
prior failed evidence and the independently accepted943ms VOICE-to-HAND result.

Only Hand is programmed. Keep Bridge RF5 a66b6413…488c and STM32 F-01 d839cf56…627a
unchanged. No UDP, microphone, movement START or repeat VOICE-to-HAND test. One
terminal runs the preparation; it owns console/SWD capture in the background.

## 1. Offline check

Close old serial consoles/SWD/PC/capture processes. Physically trace Hand USB by-path
0:4, expected MAC38:18:2b:2e:e9:d4; do not use ttyUSB numbering alone. Keep dead-man
released and IMU stationary on the table. Leave motor VM physically disconnected.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_eligibility_diag_20261218_01/deploy/check.sh
```

Require `OFFLINE pins/artifacts PASS. No device access.`

## 2. Hand-only flash AND full readback — one command

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_eligibility_diag_20261218_01/deploy/flash_hand.sh
```

At the board/VM prompt type:

```text
HAND 38:18:2b:2e:e9:d4 VM OFF
```

The helper verifies by-path/access/ownership, makes ONE fresh ROM connection at
115200/8N1, verifies actual MAC before stub/write, uploads RAM stub, programs the
three reviewed Hand images once (DIO40m/2MB, no full erase), then performs three
supported whole-image `esptool.cmds.read_flash` reads on that same connection.
It compares complete bytes/length/SHA256, preserving real outputs and exit codes.
Only after all3 PASS does it reset Hand into its application. Fixed600s worker
budget, no automatic retry. Do not press EN/BOOT, unplug or open another console.

| Offset | Image | Bytes | SHA256 |
|---|---|---:|---|
|0x1000|Hand bootloader|25984|8b9c7771b5ca51a541057c7934768b9eb02f42bba9ee9009ac7a2a2c27afacb4|
|0x8000|partition table|3072|7f00b6c042a89b15b0cac534f82ed988caf29278ff5700b0c511eb1b5bb7c820|
|0x10000|Hand diagnostic app|776816|f463b1d8c84b375e578729571a6225a25d3fa5d60c28329279b68e413475ee56|

Require all `FULL_READ_RESULT ... byte_and_SHA_identity: true`, then
`HAND FLASH/FULL READBACK PASS`. Full readback is already included; no second serial
readback invocation. A failure remains FAIL/INCOMPLETE; app reset is withheld.
Stop and preserve evidence; do not automatically reflash/retry/rollback.

## 3. ONE HAND-to-VOICE RF-only diagnostic

Only after full deployment identity PASS, VM still disconnected, IMU stationary and
dead-man released. Leave current PC Wi-Fi unchanged; there is no network prompt.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_eligibility_diag_20261218_01/triple/run.sh
```

1. Type `VM OFF`. The script reuses new Hand deployment readbacks and retained
   Bridge/STM32 files, without new device readback. Single-open console initialization
   and fresh actual HAND ACK run automatically; no separate RX/reopen campaign.
2. Wait `READY / HAND ACK CONFIRMED`, then `HAND ADMISSION PASS`: at least7s current
   paired output-off/stationary telemetry with zero START. This is console admission,
   not a repeated physical VOICE-to-HAND test.
3. Only at `ONE stationary Triple Click to VOICE`, use the other hand for ONE
   natural three-click sequence. Keep IMU still. Press60–400ms, release gaps60–600ms,
   entire sequence≤2000ms including final20ms qualified release; no minimum1s.
   Your previous943ms rhythm is within bounds. Do not repeat the gesture.
4. If it succeeds, require one COMPLETE/REQUEST, correlated Hand+Bridge confirmation,
   actual central VOICE ACK, then `PASS VOICE ACK +SETTLED`. Continue waiting if
   valid telemetry is still accumulating. Same original40s gate deadline and full
   ≥7000ms sampled post-ACK proof are retained.
5. At final prompt type `VM OFF`. Require `ISOLATED PROCEDURE COMPLETE`. Console/
   capture close and offline inventory is saved; Wi-Fi remains unchanged. Stop here.

Success preserves actual current ACK/epoch/gesture records and settled telemetry for
offline functional review. It does not identify or rewrite the previous failure's
cause. No held-source/F-01, microphone, negative-button or movement test follows.

### If ELIGIBILITY_LOST occurs

Do not click again. The existing reject line includes its exact snapshot. Host
prints failed Boolean predicates, RF challenge age, IMU sample age, mailbox read
availability, gesture state and click/ordinary debounce states; saves them in
`triple/eligibility_reject.json` with the raw line and receipt timestamps. It then
latches ABORT and closes owned processes. Source eligibility, STOP and authority
still fail closed; no predicate or timeout is relaxed.

Examples (illustrations from host tests, not hardware predictions):

- `e=3fb ra=120 sa=1 st=2 db=1/1/0 ...`: RF challenge freshness false at120ms.
- `e=3f7 ...`: mailbox unavailable. Snapshot fields may be defaults/untrusted;
  a displayed Neutral field does not prove a successful IMU read.
- Missing/malformed/inconsistent snapshot: exact cause stays unresolved; raw
  evidence is retained and there is no guessed failed predicate or retry.

`db` means click observer / ordinary deadman before / ordinary deadman after;
0=NEED_RELEASE,1=RELEASED,2=HELD. `p=9` while debounce is pending is elapsed candidate
time, not a completed9ms press. Decoder explicitly concerns only this reject;
it never attributes the prior hardware failure from a later result.

Any unexpected fault/reset/corruption, START/output, stale/gapped telemetry or ACK
failure: Ctrl+C, VM stays disconnected, let owned children close. Do not reset,
clear markers, retry or run another campaign. No Wi-Fi cleanup is needed.

## Evidence and rollback

All new raw data is under `hardware/m10_rf5/hand_eligibility_diag_20261218_01/`:
`deploy/hand/` has programming/full readback/result/actual exits; `triple/` contains
raw console/edge records, STM32 CLI/pairs, admission, toggle/settled records and
launcher exits. Return this folder for review regardless of success or ABORT.

Previous deployed Hand timing app06c4e9c3…8dea37 and all earlier RF4/RF5/V3 artifacts,
readbacks/archives/checkpoints remain unchanged. Its three rollback images are pinned
in the new manifest. Rollback is not automatic and is not part of this diagnostic.
