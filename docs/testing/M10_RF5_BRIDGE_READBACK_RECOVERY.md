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

# RF5 Bridge incomplete readback — one controlled continuation

17December2026 · **PREPARED / OFFLINE AND MOCK VERIFIED / NOT EXECUTED.** VM remains
physically disconnected. No Codex serial/ST-Link/device access, firmware change,
rebuild, reflash/erase or push. Original deployment FAIL/ABORT remains unchanged.
The current user request authorizes preparation of one readback-only continuation;
subsequent STM32 deployment and the consolidated VM-OFF session retain their prior
operator-only approval, gated on recovered Bridge full identity.

## Evidence verdict

Original: `evidence/B_LITE/hardware/m10_rf5/deploy_20261217_01/`.
[Actual offline review](evidence/M10_RF5/bridge_readback_recovery_20261217_01/actual_review.json)
and [preparation-time immutable inventory](evidence/M10_RF5/bridge_readback_recovery_20261217_01/original_attempt_inventory.json)
record every original file's exact size/SHA256. The recovery rechecks this inventory
without deleting ABORT or adding files to the original deployment directory.

- Hand: actual worker exit0, FLASH_VERIFY_FULL_READBACK_IDENTITY_PASS;198 verified
  chunks/804208 bytes, all3 full images rehashed. No repeat Hand deployment/readback.
- Bridge: actual MAC38:3e:51:cb:11:dc, expected by-path usb0:2, one exact manifest
  write sequence; log has three correct `Wrote … at …` regions and three `Hash of
  data verified.` lines. State has write_returned=true. Programming completed;
  **full readback/deployment identity is still INCOMPLETE**, not a failed flash proof.
- Bridge bootloader25984 and partition3072 bytes have full byte/SHA PASS. App's102
  verified4096-byte chunks cover0x10000 through0x75000 inclusive, totaling417792
  bytes. Joined prefix equals those chunks and the candidate prefix exactly.
  Total reusable chunks110/446848 bytes. No failed/truncated read is reused.
- Next sequential planned request starts0x76000. Original exception
  `FatalError: Packet content transfer stopped (received 3969 bytes)` occurred
  before another verified chunk/file was saved. App joined file remains417792
  bytes, not a full readback. Worker exit1; original resultFAIL/INCOMPLETE and
  Bridge ABORT at2026-12-17T08:47:41.102631+00:00 remain intact. Final application
  reset was not reached in the recorded code/operations. Whether stub survives
  port closure is **not observed**; the recovery must verify this live.
- STM32: no once marker, result or commands; deployment NOT EXECUTED.

**Reflash is not justified:** unique completed programming +all3 MD5 checks,
exact candidate artifacts and byte-verified retained readbacks allow a separate
readback-only completion. Reuse assumes no intervening flash write; the operator
must explicitly attest that. Otherwise stop for review, do not reuse old bytes.
A recovered full image will be classified **prior successful programming +original
verified bytes +new live missing reads**, not an all-live reread or runtime PASS.

## Transport review and bounded adjustment

Installed esptool4.13.0 `loader.py:slip_reader` raises this message when serial read
returns empty with an incomplete SLIP packet;3969 is its received partial packet
count. It is not a verified flash chunk. Existing `read_flash` requests data from
the stub and validates a returned MD5 before returning bytes. This evidence does
not isolate USB corruption, scheduling, bridge firmware, power or flash-cell cause.
No Wi-Fi-interference/root-cause claim or general diagnostic campaign follows.

Use1024-byte **read lengths** instead of4096, leaving the esptool protocol sector
parameter/MD5 verification unchanged. Reading less than one4096-byte sector is a
supported final/only packet in this installed function. Each returned1024-byte
payload is independently compared with candidate bytes/SHA. Keep configured38400
baud,8N1, no flow control; log the actual pyserial settings after connecting rather
than treating old log metadata as a measured baud guarantee. Do not change baud,
serial/runtime timeouts, radio or firmware settings to mask a failure.

One no-reset connection (`attempts=1`) must detect the **existing** RAM stub; no ROM
reset, run_stub/upload or fallback. Physical cable/by-path/free-port checks precede
serial open; live MAC precedes any flash read. A MAC cannot be read before opening
the device: that initial identity exchange is the only prior device traffic.
No Bridge write/erase method is called.387 missing read requests,395936 bytes total,
first0x76000, last672 bytes, within a fixed600s worker budget. No automatic retry,
reconnection or reuse of a failed payload. The recovery port closes after completion,
leaving the stub; it does not start the application in the readback-only step.

If no stub or MAC can be verified, stop. No automatic reset/upload/reflash fallback.
A separately reviewed ROM-entry/read-only recovery might then be needed; that is
not evidence that another flash write is necessary.

## Terminal C — readback-only command, VM disconnected

Close serial monitors/debuggers/captures. Leave Hand powered, stationary Neutral,
dead-man released. Physically trace Bridge cable to its existing USB0:2 socket.
Do not unplug/reset Bridge in preparation: the plan first tries its existing stub.
No reliance on ttyUSB numbering. Keep all motor VM physically disconnected.

Fresh recovery root (already prepared, no consumed markers):
`docs/testing/evidence/B_LITE/hardware/m10_rf5/readback_bridge_resume_20261217_01/`

Optional repeatable offline plan (does not access hardware):

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/readback_bridge_resume_20261217_01/terminal_r0_plan.sh
```

Expected110 retained chunks,387 new reads,395936 new bytes, first missing0x76000,
reset/stub_upload/flash_write=false. To perform the one approved read continuation:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/readback_bridge_resume_20261217_01/terminal_r1_readback.sh
```

At the two prompts type exactly, only after physically checking the statements:

```text
BRIDGE READ ONLY NO WRITES VM OFF
NO INTERVENING FLASH WRITES
```

Required: `Bridge live MAC PASS`,1024-byte read progress, then
`FULL BRIDGE IDENTITY PASS (cached+live)`. New `bridge/worker_exit.json` must have
actual_exit0 and `bridge/result.json` status
`COMPLETE_IDENTITY_PASS_PRIOR_WRITE_CACHED_AND_LIVE`. Full bootloader/partition/app
files must match the manifest, especially application SHA256
`a66b641312f996d4a735352828a28c003242304c665d61fcb60bf1e8523c488c`.
The helper checks these; log output/progress alone is not completion.

New evidence includes worker log/exit, copied cached chunk provenance, live request
operations (including any actual error), returned payloads, all3 assembled full
readbacks and original-source references. Original Hand PASS and Bridge FAIL/ABORT
are neither copied into fabricated results nor modified. New failure latches a
separate recovery ABORT. If any error/timeout/mismatch occurs, **stop here**; no
second read attempt, app reset, STM32 operation or C0. Preserve both directories.

## Only after complete Bridge identity — start its app once, separately

The readback-only step leaves the RAM stub. Starting the already verified app is
an explicit remaining step of the previously approved deployment, not part of
readback or an automatic recovery/reset loop. Keep VM disconnected, Hand released.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/readback_bridge_resume_20261217_01/terminal_r2_start_bridge.sh
```

Type `START VERIFIED BRIDGE VM OFF`. One no-reset existing-stub connection checks
MAC again, then one hard reset requests application start. No flash read/write,
stub upload or Hand operation. Require
`BRIDGE_APPLICATION_START_REQUESTED_AFTER_FULL_IDENTITY` and actual_exit0 in
`bridge_start/`. This proves the reset request completed, **not** app runtime
readiness; later actual VOICE ACK/admission is still mandatory. Failure stops all
further work with no retry/fallback.

## Then Terminal C — remaining STM32 deployment only

Do not rerun old `deploy_20261217_01/terminal_d3_stm32.sh`: its original ABORT must
continue to block it. This new wrapper references original Hand PASS plus the
recovered Bridge identity/start result and uses the unchanged reviewed STM32
programmer procedure and image. Trace ST-Link to STM32F407VET6; keep VM off.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/readback_bridge_resume_20261217_01/terminal_r3_stm32.sh
```

Type:

```text
STM32F407VET6 37FF71064E57343643E71443 VM OFF
```

Same exact prewrite ST-Link/target/UID checks, one BIN programming +verify/reset,
then one HOTPLUG38628-byte full readback at0x08000000. SHA256 must be
`d839cf560dbeee142273c2a742f16621cd583b6a7859db2708b6c2de538b627a`.
The new STM32 worker is bounded90s total (existing CLI5s/30s/5s deadlines unchanged).
Require new `stm32/result.json` FLASH_VERIFY_FULL_READBACK_IDENTITY_PASS and actual
exit0. No erase-all, firmware rebuild, obstacle activation or Hand access.

## Then C0 and the unchanged approved A/B/C session

Do not rerun original failed deployment wrappers or old C0-from-deployment.
Use the new provenance-aware C0 wrapper once, on Home Wi-Fi, after both new Bridge
and STM32 identity prerequisites pass:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/readback_bridge_resume_20261217_01/terminal_c0_recovered_identity.sh
```

Type `VM OFF`, `DEPLOYED RF5`, exact current Home connection name. It inserts the3
original verified Hand readbacks,3 newly assembled Bridge readbacks (cached+live
scope retained) and1 new STM32 readback into the existing C0. No redundant firmware
readback. Require `PREFLIGHT PASS. No device command sent.`

Continue [the existing approved RF5 VM-OFF A/B/C runbook](M10_RF5_VM_OFF_OPERATOR_RUNBOOK.md)
from B; do not run C0 twice. The prepared verification session and its hash pins
are unchanged/unconsumed. B fresh VOICE ACK → A idle → C1 connectivity STOP → C2
zero-START button/pending/held-source checks with `/pause`/`/resume` → A fault new
capture → C3 sole manually confirmed logical START for expected Monitor fault and
restricted/valid K0 recovery → C4 intentional closing → C5 Home/offline review.
Do not connect VM, repeat Hand deployment/direction trials, clear historical ABORT,
auto-retry or infer full hardware acceptance from identity completion.

## Offline verification, preservation and remaining uncertainty

[Mock results](evidence/M10_RF5/bridge_readback_recovery_20261217_01/mock_01/scope.json):
9 tests PASS. Exact shell wrappers use a hash-pinned mock-only backend. Tests cover
actual original-evidence audit,387 bounded reads/full identity, read-only no-reset/
no-upload behavior, wrong MAC, missing/busy USB, unavailable stub, short/corrupt/
exception reads and no retry, premature STM32/start refusal, required no-intervening-
write attestation, helper tamper, separate app start, unchanged STM32 sequence and
C0's mixed-provenance Hand/Bridge/STM32 readback paths. No Codex device call occurred.

The original incident's specific physical cause and current stub availability
remain unknown. Smaller reads reduce per-packet exposure; they do not establish
that the cause was fixed or permit calling a later failure firmware corruption.
Original recorded statuses and all RF4/V3/checkpoints/archives remain preserved.
IWDG/CPU-hang and physical obstacle work remain separately open and untouched.
