**Current state17December:** all three firmware identities have actual full-readback
PASS. Do not repeat these deployment/readback/reset commands. Session01 VM-OFF
ABORT is preserved; use [fresh session02 A/B/C](M10_RF5_VM_OFF_RESUME_RUNBOOK.md).
The procedure below is historical completed deployment context.

**Current17December — Bridge actual full identity PASS; STM32 preflight correction.**
Fresh-ROM Bridge all3 complete live images byte/SHA PASS, worker exit0, application
reset requested/completed; retain existing Hand PASS. Do not repeat either ESP
readback/deployment. Subsequent STM32 USB preflight created ABORT, but no STM32
once/worker/CLI/write/readback occurred. Old ABORT and all488 historical files stay
unchanged. [Use the STM32-only continuation](M10_RF5_STLINK_SERIAL_RESUME_RUNBOOK.md) in new
`stm32_serial_resume_20261217_01`: corrected strict sysfs UTF-8/Latin-1 or canonical
hex normalization, exact SN37FF71064E57343643E71443, VID0483/PID3748 and unique/free
probe;13 focused offline/mock tests PASS. Existing programming/target/verify/reset/
full-readback sequence unchanged. Then only its C0 wrapper reuses original Hand3,
completed Bridge3 and new STM321 readbacks; continue unchanged A/B/C from B.
Do not run old STM32/C0/ROM/deployment wrappers or alter historical pins. No firmware
source change/build/hardware access/commit/push by Codex. VM remains disconnected.
Older statements below are historical where superseded.

**Current17December — failed no-reset recovery; fresh ROM read-only session prepared.**
Original deployment FAIL/ABORT and no-reset recovery FAIL/ABORT (actual exit1,
invalid head0x77 before live MAC/any new flash read) are preserved. Hand full
identity PASS retained; STM32 NOT EXECUTED. Use only [the fresh ROM procedure](M10_RF5_BRIDGE_FRESH_ROM_RUNBOOK.md)
now: new `readback_bridge_fresh_rom_20261217_01`, one approved Bridge ROM reset,
live MAC38:3e:51:cb:11:dc on USB0:2, standard esptool4.13.0 RAM stub,115200/8N1,
three full-image read_flash calls842784 bytes, SDK MD5 plus complete byte/SHA
comparison. No Bridge programming/erase or old-chunk reuse. Application reset
only after all3 identity PASS; failure stops, no retry.11 offline/mock tests PASS;
470 original/recovery files pinned unchanged. Preparation only, no Codex device
access/build/commit/push. Only then gated existing STM32 deployment and new C0
handoff using original Hand PASS +new Bridge/STM32 readbacks, followed by the
unchanged A/B/C session from B. Do not run old deployment/no-reset/app-start/C0
wrappers. Old descriptions below are historical where superseded. VM stays
physically disconnected; Voice V3 and RF5 artifacts remain unchanged.

**Actual deployment update17December:** Hand identity PASS; Bridge prior write
completed but readback FAIL/INCOMPLETE, original deployment ABORT preserved; STM32
not executed. Do not rerun original deployment/C0 wrappers or clear ABORT. Follow
[the separate readback recovery](M10_RF5_BRIDGE_READBACK_RECOVERY.md), then its
identity-gated app-start/STM32/C0 handoff. Only after recovered identities PASS
continue the A/B/C steps below from B. Verification session itself remains unused.

# RF5 operator deployment → consolidated VM-OFF verification

17December2026 · User approved ONE operator-only synchronized deployment and ONE
consolidated VM-OFF session. **PREPARED / MOCK VERIFIED / NOT EXECUTED.** Codex has
not accessed a device, flashed, reset, read back device flash or rebuilt firmware.
The unchanged reviewed manifest still says candidate/not deployed: authorization
is recorded separately; do not rewrite that artifact provenance into a hardware PASS.

Use primary worktree:
`/home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01`

Firmware HEAD15e72f781694528d7d95ac03d8ff646de6bb00b1. Exact manifest:
`docs/testing/evidence/M10_RF5/build_20261217_02/deployment_manifest.json`
SHA256 `3fb5b497c8bc0e74fdad86eb5dd695d7f4d6a050127c5e2429372711ce1232a1`.
STM32_OBSTACLE=0, RF5 paired Hand/Bridge, UART3/UDP2, Voice V3 and all runtime
protections unchanged. Initial rejected Hand build is excluded by its exact hash.
No new firmware/source/build or IWDG/obstacle change belongs to this operation.

## Before starting — physical setup

- Physically disconnect **motor VM** and leave it disconnected through every step.
  No motor-power switch-on anywhere. Retain logic USB supplies/common GND and
  existing verified wiring. Secure fixture/wheels; no rider.
- Close all serial consoles, Arduino/IDF monitors, CubeIDE/debug sessions and old
  capture/PC processes. A and B remain unused until all three board identities PASS.
- Trace the actual cable to each board; do not trust ttyUSB numbering. Keep Hand
  stationary in its calibrated Neutral mounting, dead-man released; K0 released.
  Keep all logic USB devices connected at their known physical sockets throughout;
  the helper only opens/programs the named board. Never test the intermediate
  RF4/RF5 mixed pair. Do not unplug/replug/reset peers between successful stages.
- Hand expected by-path usb0:4, MAC38:18:2b:2e:e9:d4; Bridge usb0:2,
  MAC38:3e:51:cb:11:dc. ST-Link expected SN37FF71064E57343643E71443, physically
  connected SWD to the STM32F407VET6 board. Wrong/missing/busy identity stops before
  programming. There is no port remapping, auto-fallback or retry.
- Stay on Home Wi-Fi until verification C1. Read the whole procedure before A's
  bounded capture starts. No long notes while capture budgets run.

Actual deployment evidence root:
`docs/testing/evidence/B_LITE/hardware/m10_rf5/deploy_20261217_01/`

All commands below have a complete cwd and independent environment. They invoke the
installed pinned IDF Python, not an ambiguous `python`. The helper's offline plan
checks all7 image sizes/SHA, flash offsets, tooling hashes and verifies the esptool
image-header transform changes **zero bytes** with dio/2MB/40m settings.

## D0 — Terminal C, offline artifact plan (no device command)

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/deploy_20261217_01/terminal_d0_hashes.sh
```

Required: `OFFLINE HASH/HEADER/API PASS`, followed by the following exact images.
Paths are printed in full; all are selected from the reviewed deployment manifest,
even though Bridge artifacts reside under its earlier build_01 directory.

| Board/image | Flash offset | Bytes | SHA256 |
|---|---|---:|---|
|Hand bootloader|0x1000|25984|c878974b6ada86bf79d421df5a4ba9e52729004665a45a9a5b5f016dcebf15a3|
|Hand partition|0x8000|3072|7f00b6c042a89b15b0cac534f82ed988caf29278ff5700b0c511eb1b5bb7c820|
|Hand application|0x10000|775152|14c539cdf42470a90496082415f8bdb4c13a45ccb0337eab391f8017dc2c7d31|
|Bridge bootloader|0x1000|25984|4df3f376f86f151a78264e40b970fa8a31dfcaef199b481c081ecd17f2701678|
|Bridge partition|0x8000|3072|7f00b6c042a89b15b0cac534f82ed988caf29278ff5700b0c511eb1b5bb7c820|
|Bridge application|0x10000|813728|a66b641312f996d4a735352828a28c003242304c665d61fcb60bf1e8523c488c|
|STM32 application|0x08000000|38628|d839cf560dbeee142273c2a742f16621cd583b6a7859db2708b6c2de538b627a|

Stop if anything differs. No firmware is rebuilt or inferred from current checkout.

## D1 — Terminal C, Hand only

Physically identify the Hand board at its existing usb0:4 cable. Leave other logic
USB connected, VM disconnected, all buttons released. Do not open A/B yet.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/deploy_20261217_01/terminal_d1_hand.sh
```

At its physical confirmation prompt enter exactly:

```text
HAND 38:18:2b:2e:e9:d4 VM OFF
```

The helper checks by-path access/free port; opens38400 once, DTR/RTS false before
open; performs one default-reset ROM connection (`attempts=1`), reads actual ROM
MAC before RAM stub or flash. Wrong MAC means no write. It uploads the standard
RAM stub once and writes the three regions once, dio/2MB/40m/compressed, with
built-in MD5 verification. `WRITE_FLASH_ATTEMPTS=1` and `WRITE_BLOCK_ATTEMPTS=1`:
no automatic reconnect/block/write retry. No erase-all or force option.

It then reads all required bytes live in≤4096-byte chunks, compares each chunk and
joins full images with exact SHA256 checks. This is not cache reuse or a partial
readback. Only after all3 full identities pass does it reset Hand once into the
application and close the port. Maintain stationary Neutral for≥8s after that
app start/calibration; no button/gesture testing while Bridge is still RF4.

Required before D2:
`HAND: FLASH/VERIFY/FULL READBACK IDENTITY PASS` and worker exit0.
Evidence `deploy_20261217_01/hand/`: worker.log, operations.jsonl, state/result,
authorization/USB/worker-exit records, chunks and these full readbacks:
`hand_0x1000_readback.bin`, `hand_0x8000_readback.bin`, `hand_0x10000_readback.bin`.

## D2 — Terminal C, Bridge only

Physically trace Bridge's cable to usb0:2. No other console may own it. Keep Hand
powered/stationary/released; VM disconnected. Proceed only after D1 identity PASS.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/deploy_20261217_01/terminal_d2_bridge.sh
```

Enter exactly at its prompt:

```text
BRIDGE 38:3e:51:cb:11:dc VM OFF
```

Same one-connection/stub/write/live-chunk/full-SHA procedure, but using Bridge's
three manifest images and actual MAC. Only after full identity PASS: one Bridge
app reset, then port close. No manual EN/BOOT/reset fallback if connection fails.

Required before D3:
`BRIDGE: FLASH/VERIFY/FULL READBACK IDENTITY PASS` and worker exit0.
Evidence `deploy_20261217_01/bridge/`, with
`bridge_0x1000_readback.bin`, `bridge_0x8000_readback.bin`,
`bridge_0x10000_readback.bin` plus all raw logs/chunks/records.
Do not issue mode/movement commands until STM32 is also verified.

## D3 — Terminal C, STM32 only via its recorded ST-Link

Check the ST-Link SWD cable actually goes to STM32F407VET6, SN
`37FF71064E57343643E71443`; normal target logic supply, VM disconnected. Keep
CubeIDE/debugger closed. Existing Hand/Bridge remain powered, buttons released.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/deploy_20261217_01/terminal_d3_stm32.sh
```

Enter exactly:

```text
STM32F407VET6 37FF71064E57343643E71443 VM OFF
```

Helper requires the STMicroelectronics USB probe with exact SN, device-node access
and no current owner, then executes the following fixed CLI operations, once each:

1. HOTPLUG `-r32 0x1FFF7A10 12` reads MCU UID only. Check CLI SN, device ID0x413,
  512KiB NVM and valid3 UID words before writing. This is identification, not an
   extra firmware readback/diagnostic campaign.
2. NORMAL/SWD4000, exact SN, `-d <reviewed 38628-byte BIN> 0x08000000 -v -rst`.
   Required output: `File download complete`, `Download verified successfully`;
   the approved post-flash reset starts the app. No full-chip erase, option-byte
   edits, unlock or extra reset command.
3. HOTPLUG, same SN, `-u 0x08000000 38628 <new readback>`; exact length and SHA256
   must match d839cf56… . No repeat read or reset after this readback.

Each CLI argv/raw output/actual exit is saved. Target preflight/readback deadlines5s,
programming30s; fixed board worker budget600s. ESP worker also has600s total. These
are host deployment bounds and do not change runtime deadlines.

Required before verification:
`STM32: FLASH/VERIFY/FULL READBACK IDENTITY PASS` and worker exit0.
Evidence `deploy_20261217_01/stm32/cli_00.txt`..`cli_02.txt`, commands.jsonl,
result/worker-exit/USB/authorization records and
`stm32_0x08000000_readback.bin`.

## C0 — automatically reuse these exact readbacks, then existing A/B/C

Do **not** run both C0 methods. Use this wrapper instead of manually supplying7
paths to the standalone verification C0. It validates all3 real deployment results,
actual worker exit0, board identity, board-local readback provenance and all7 hashes;
then invokes the unchanged prepared C0 with those paths.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/deploy_20261217_01/terminal_c0_from_deployment.sh
```

You still type the physical attestations yourself: `VM OFF`, `DEPLOYED RF5`, then
exact current Home NetworkManager profile name. Readback path insertion is automatic,
not fabricated verification or automated operator approval. Expected
`PREFLIGHT PASS. No device command sent.` Both Hand/Bridge serial ports must be free.
No additional identity flash read is performed. Keep all USB cables in place.

Continue **in the exact order and with every interactive gate** in
[the full A/B/C verification runbook](M10_RF5_VM_OFF_OPERATOR_RUNBOOK.md), starting
at B (skip its original standalone C0 because the wrapper already completed it):

1. B console → fresh actual VOICE ACK.
2. A idle capture → C1 connect/UDP STOP → C2 one persistent microphone phase,
   no confirmation/START; pending `/pause`, clicks, held-source, `/resume` and `/quit`.
3. After A idle exits, same A terminal starts fault capture; B stays open.
4. C3 exactly one explicitly confirmed text Forward for expected Monitor440ms
   fault; preserve exit2, fault restriction, manual recovery HAND, rejected held
   K0 then valid released-proof K0, explicit same-ID QUERY, fresh ARM-only/STOP.
5. C4 VM-never-connected attestation and planned closure → C5 Home/offline review.

No manual reset/cold boot after successful deployment is part of this flow.
No extra direction or powered trial. IWDG and sensor limitations remain open.

## Any error — stop this visit, preserve evidence

Deployment helpers latch `deploy_20261217_01/ABORT.json`; failed board result stays
FAIL/INCOMPLETE with actual worker exit. On missing device/permission/busy port,
wrong MAC/target, timeout, interrupted write, short/corrupt read or hash mismatch:
**do not run the next board, retry, reset, delete markers or attempt rollback.**
Ctrl+C stops the running helper; leave VM disconnected. ESP does not perform its
final app reset after failure; it may remain in ROM/stub or have partial programming.
Keep that state/evidence for review; do not manually recover it in this session.

After all3 identities PASS, verification uses its own durable ABORT and unchanged
6s PC cleanup. Follow the existing verification abort command/runbook; close all
A/B/PC owners before returning Home. An expected Monitor fault alone is not an
ordinary successful movement, an IWDG test or permission to retry.

RF4 rollback artifacts/manifests/checkpoints and prior evidence are untouched.
This approval does not trigger automatic rollback; any recovery from deployment
ABORT needs review. Final deployment and functional verdicts require actual raw
operator evidence; neither preparation nor mock PASS marks a board deployed.

## Retained offline verification

`evidence/M10_RF5/deployment_preparation_20261217_03/scope.json`:8 tests,0 failures/
errors, exact assembled shell deployment wrappers +existing C0 wrapper with a
pinned mock-only backend. Tests cover both ESP full readbacks/resets after identity,
STM32 preflight/program/readback, wrong MAC, missing/busy USB, physical confirmation,
board order, write failure, short/corrupt read, wrong ST-Link/chip, STM32 mismatch,
helper tamper and no retry. Initial fixture path error remains preserved in `_01`;
`_02` and final `_03` PASS. Original full VM-OFF A/B/C mocks/5 guard tests are
unchanged and retained; no completed suites were repeated in this resumed turn.
