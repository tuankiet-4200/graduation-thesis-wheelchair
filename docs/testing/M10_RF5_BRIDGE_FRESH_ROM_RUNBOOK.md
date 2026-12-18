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

# RF5 Bridge — one fresh ROM read-only identity session

17December2026 · **OPERATOR-ONLY APPROVED; PREPARED/MOCK-VERIFIED, NOT EXECUTED.**
VM stays physically disconnected throughout. No Bridge flash erase/programming,
Hand redeployment, firmware rebuild or Codex hardware access. This procedure
supersedes the failed no-reset recovery, including its separate app-start command.

## Actual evidence and bounded recovery

The original `deploy_20261217_01` remains FAIL/INCOMPLETE/ABORT: Bridge programming
completed with all three MD5 checks; full readback stopped on a partial SLIP packet
(3969 bytes). The separate `readback_bridge_resume_20261217_01` also remains
FAIL/INCOMPLETE/ABORT, actual exit1: connect `no_reset`, attempts1, invalid head0x77;
no live MAC was verified and no additional flash data was read. This does not
establish a physical serial-noise cause or a firmware mismatch. Hand full identity
PASS remains retained; STM32 deployment has not run.

[Review](evidence/M10_RF5/bridge_fresh_rom_20261217_01/actual_review.json) and
[470-file inventory](evidence/M10_RF5/bridge_fresh_rom_20261217_01/failed_attempts_inventory.json)
pin both attempts, preserving every file, raw exit, readback and ABORT. No reflash
is justified by these failures. Do not rerun the original deployment or no-reset
scripts, delete markers, or reuse their incomplete app image as a full readback.

The installed esptool4.13.0 API has been inspected and exercised offline. One
fresh `ESP32ROM.connect(mode='default_reset', attempts=1)` must establish ROM,
not detect a surviving stub. Verify live MAC before uploading its standard RAM
stub. Use115200 baud (the ROM default),8N1, no software/hardware flow control,
exclusive serial open, configured timeout3s; actual settings are recorded before
and after stub upload. There is no higher-rate baud transition or custom chunk
reconnection/cache mechanism. The supported `esptool.cmds.read_flash` operation
reads each complete image once; esptool handles its native4096-byte packets and
end-to-end MD5. Then compare full output length, SHA256 and every byte against the
approved manifest image. This conservative configuration is a bounded standard
workflow, not a proven remedy for the earlier physical transport failure.

| Image | Flash address | Bytes | SHA256 |
|---|---|---:|---|
| Bootloader |0x1000|25984|`4df3f376f86f151a78264e40b970fa8a31dfcaef199b481c081ecd17f2701678`|
| Partition table |0x8000|3072|`7f00b6c042a89b15b0cac534f82ed988caf29278ff5700b0c511eb1b5bb7c820`|
| Bridge RF5 application |0x10000|813728|`a66b641312f996d4a735352828a28c003242304c665d61fcb60bf1e8523c488c`|

All842784 bytes are live reads in this new session. No old chunks are joined.
`flash_set_parameters(2MiB)` configures the RAM stub's geometry; it does not write
flash. No Bridge write/erase API is invoked. Fixed worker budget600s, parent610s,
bounded interruption/cleanup6s; no automatic reread or retry. A single application
reset is requested **only after all three complete identities PASS**. Failure
closes the port, preserves FAIL/INCOMPLETE/ABORT and never resets into application.
If reset itself fails, the recorded full byte identity remains, but the overall
step fails and STM32 is blocked pending review.

New session (prepared, no actual once/result/ABORT markers):
`docs/testing/evidence/B_LITE/hardware/m10_rf5/readback_bridge_fresh_rom_20261217_01/`

## Terminal C — fresh Bridge ROM identity

Keep A/B closed, VM physically disconnected. Physically identify Bridge and trace
its cable to `/dev/serial/by-path/pci-0000:00:14.0-usb-0:2:1.0-port0` (USB0:2).
MAC must be `38:3e:51:cb:11:dc`. Do not substitute a ttyUSB number. Close all
serial monitors/debuggers/captures. Leave the already verified Hand connected,
released/Neutral; no Hand reset/readback/redeployment. The helper checks by-path,
access, free-port status, source/tool/script/history hashes before device access.
A live MAC necessarily requires opening the named device first; no flash is read
before that MAC matches. The approved ROM-entry reset is performed by esptool;
do not add BOOT/EN/reset trials or an automatic fallback on failure.

Optional repeatable **offline** plan:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/readback_bridge_fresh_rom_20261217_01/terminal_f0_plan.sh
```

Expected `OFFLINE PIN/API PASS`; this command does not probe hardware. Execute the
single approved live read-only attempt:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/readback_bridge_fresh_rom_20261217_01/terminal_f1_bridge_readonly.sh
```

At the physical-confirmation prompt enter exactly:

```text
BRIDGE FRESH ROM READ ONLY VM OFF
```

Require live `ROM_MAC` matching38:3e:51:cb:11:dc, one stub upload, three
`READ_FLASH_RESULT` records with `byte_identity=true`, `FULL_IDENTITY_PASS`, then
`ALL_LIVE_BRIDGE_IDENTITY_PASS_APP_START_REQUESTED` and
`FRESH BRIDGE FULL IDENTITY PASS`. `bridge/worker_exit.json` must record exit0.
The application reset occurs within this command after identity passes; do not
run a separate start/reset helper. Identity PASS does not prove application boot,
VOICE ACK or communication reliability; those are separately gated below.

Evidence: new `bridge/worker.log`, timestamped `operations.jsonl`, serial settings,
USB preflight, launch/actual-exit/result/state files, three complete readback BINs.
The installed API may throw before writing a whole output file; never fabricate
a partial file or identity after an SDK transfer failure.

## Terminal C — remaining approved STM32 deployment, only after Bridge PASS

Keep VM disconnected and Hand/Bridge connected. Physically identify
STM32F407VET6/ST-Link serial `37FF71064E57343643E71443`, SWD and logic supply.
No CubeIDE/debugger/capture may own ST-Link. The helper requires this unique probe,
ST vendor/access/free-port preflight, actual ID0x413/512KiB and nonempty MCU UID.
It reuses the reviewed deployment procedure unchanged: HOTPLUG identity, one
NORMAL download+verify+reset, HOTPLUG full readback. STM32 reset here is the
previously approved deployment action, not an added diagnostic reset.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/readback_bridge_fresh_rom_20261217_01/terminal_f2_stm32.sh
```

Enter `STM32F407VET6 37FF71064E57343643E71443 VM OFF`. Require
`File download complete`, `Download verified successfully`, complete38628-byte
readback at0x08000000, SHA256
`d839cf560dbeee142273c2a742f16621cd583b6a7859db2708b6c2de538b627a`,
`FLASH_VERIFY_FULL_READBACK_IDENTITY_PASS`, actual exit0 in new `stm32/worker_exit.json`.
All raw CubeProgrammer argv/stdout/exits are saved in this session's `stm32/`.
No rebuild, Hand access, obstacle activation or Voice V3 change.

## Terminal C — existing VM-OFF C0, with real retained/new readbacks

After both new steps pass, on Home Wi-Fi with Bridge/Hand USB free and VM still
physically disconnected:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/readback_bridge_fresh_rom_20261217_01/terminal_c0_fresh_identity.sh
```

Enter `VM OFF`, `DEPLOYED RF5`, exact current Home NetworkManager connection name.
This wrapper rehashes and supplies original Hand's3 PASS readbacks, new Bridge's3
all-live readbacks and new STM32's1 readback to the unchanged C0. It does not reread
any device or rewrite either old failed verdict. Require
`PREFLIGHT PASS. No device command sent.` No second C0 or original-deployment C0.

Then follow [the complete existing A/B/C procedure](M10_RF5_VM_OFF_OPERATOR_RUNBOOK.md)
from **B**, in this order: B console → A idle → C1 STOP → C2 pending/pause/button/
held/triple/resume → A fault → C3 exactly one declared Monitor logical START and
restricted/valid K0 recovery → C4 → C5. All existing commands, deadlines, START
ceilings, gate words, V3/runtime/source pins remain unchanged. No START in the
ordinary button phase; no additional movement or direction test. B's actual
central VOICE ACK remains required after the new deployment.

## Failure and preservation

On any error: Ctrl+C in the running command if needed, keep VM disconnected,
stop all subsequent deployment/session steps and preserve the whole new directory.
Do not clear ABORT/once markers, reset into the application after failed readback,
reuse a consumed session or automatically retry. Do not run STM32 on incomplete
Bridge identity. For failure after A/B/C start, use that runbook's `abort.sh` and
bounded shutdown/Home-review procedure; never label ABORT as normal C4 completion.

Transfer/connect failure without complete comparable bytes remains identity
INCOMPLETE; review the saved stage/SDK log and stop. A completed byte/hash mismatch
requires manifest/offset/identity correlation first; only a demonstrated incorrect
flash image could justify a separately approved reprogramming action. Neither
failure branch automatically reflashes Bridge or authorizes another attempt.

## Offline verification

[11/11 tests](evidence/M10_RF5/bridge_fresh_rom_20261217_01/mock_01/scope.json)
exercise generated shell wrappers, all3 whole reads before app reset, retained
Hand→new Bridge/STM32→unchanged C0 provenance, missing/busy USB, wrong MAC/physical
confirmation, connect/transfer/short/mismatched read errors, reset failure,
one-attempt/STM32 gates and pin/history tampering. Additional assertions use the
installed supported command and actual loader's fake packet/ACK/MD5 path. Mock
hardware implements no Bridge flash programming/erase method. This verifies host
control flow, not physical reset, USB transfer reliability or deployed identity.
