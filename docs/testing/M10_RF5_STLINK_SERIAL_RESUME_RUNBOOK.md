**Current state17December:** all three firmware identities have actual full-readback
PASS. Do not repeat these deployment/readback/reset commands. Session01 VM-OFF
ABORT is preserved; use [fresh session02 A/B/C](M10_RF5_VM_OFF_RESUME_RUNBOOK.md).
The procedure below is historical completed deployment context.

# RF5 STM32 — corrected ST-Link enumeration and pre-programming continuation

17December2026 · **PREPARED /13 OFFLINE TESTS PASS / OPERATOR-ONLY.** Keep motor VM
physically disconnected throughout. No Hand/Bridge deployment/readback, firmware
source change/rebuild or Codex hardware access. No commit/push.

## Actual retained evidence

Hand full identity PASS remains in `deploy_20261217_01/hand/`. Bridge fresh ROM
identity in `readback_bridge_fresh_rom_20261217_01/bridge/` is actual PASS, worker
exit0, all three live readbacks matching the approved images; application reset
requested/completed in the recorded helper. This is identity/start-request evidence,
not an invented application boot or central ACK.

The fresh-ROM session's subsequent STM32 USB preflight created `ABORT.json` at
2026-12-17T09:18:04.301658+00:00, actor `stm32`, error
`Expected ST-Link SN not uniquely present`. Its STM32 folder is empty: **no
stm32.once, worker.once, worker launch/exit/result or CubeProgrammer commands**.
No programming occurred. There is no saved STM32 worker exit code to invent.
The entire session/ABORT stays unchanged; its Bridge identity PASS remains valid
within its own recorded scope. Both earlier Bridge failures also remain failures.

[Offline review](evidence/M10_RF5/stlink_serial_resume_20261217_01/actual_review.json)
and [488-file inventory](evidence/M10_RF5/stlink_serial_resume_20261217_01/historical_attempts_inventory.json)
preserve all three historical sessions. All approved readback files are rehashed
offline before continuation; no new ESP access occurs. Old helper bytes are saved
as `m10_rf5_deploy_before_serial_fix.py` in that review directory, preserving the
source identity referred to by historical pins. Do not edit old session pins.

## Exact correction and verification

The previous enumeration compared `read_text().strip().upper()` with canonical
hex. The observed USB string is UTF-8 for12 Latin-1 bytes, not24 textual hex digits:

```text
Raw hex: 37C3BF71064E57343643C3A71443
UTF-8 decode → Latin-1 encode → uppercase hex: 37FF71064E57343643E71443
```

`normalize_stlink_serial` removes one terminal LF only. It accepts either exactly
24 ASCII hex digits (case normalized) or a strict reversible UTF-8→Latin-1 sequence
of exactly12 bytes. No replacement decoding, serial truncation or identity bypass.
Malformed unrelated serials are skipped during enumeration; zero matches fails.
Exactly one matching SN is required even across the two representations; duplicate
matches fail. The selected probe must have **VID0483/PID3748**, access permission
and no process owner. Its raw serial bytes/sysfs path are logged. CubeProgrammer
still selects `sn=37FF71064E57343643E71443` and checks target ID0x413/512KiB and UID
before the unchanged programming sequence.

[13 focused tests](evidence/M10_RF5/stlink_serial_resume_20261217_01/mock_01/scope.json)
cover the actual raw bytes and canonical hex, wrong/duplicate/malformed serials,
exact VID/PID, permissions/busy handling, STM32-only shell sequence, C0 readback
provenance, wrong target/full-readback failure, ABORT/retry and source/history pins.
AST comparison verifies all existing helper functions except `Hardware.preflight`
are unchanged; only normalization/enumeration helpers were added. Tests use fake
sysfs/USB files, mocked transports and the existing C0 mock; no real device access.

## Terminal C — one remaining STM32 deployment and full readback

Keep A/B/serial monitors/CubeIDE/debuggers closed. Keep VM physically disconnected.
Leave verified Hand and Bridge unchanged; dead-man released/Neutral. Physically
identify STM32F407VET6, its SWD connection and ST-Link SN
`37FF71064E57343643E71443` (verified VID0483/PID3748, reported sysfs `1-1`). The
helper enumerates identity, not a permanently assumed bus/device number. STM32
logic power and correct SWD wiring must be present. No manual diagnostic reset.

New session:
`docs/testing/evidence/B_LITE/hardware/m10_rf5/stm32_serial_resume_20261217_01/`

Optional repeatable **offline** plan:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/stm32_serial_resume_20261217_01/terminal_s0_plan.sh
```

Require `OFFLINE PASS: retained Hand/Bridge full identity`. The plan probes no USB.
Then the single approved STM32 attempt:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/stm32_serial_resume_20261217_01/terminal_s1_stm32.sh
```

When prompted, type exactly:

```text
STM32F407VET6 37FF71064E57343643E71443 VM OFF
```

The helper performs corrected USB preflight, read-only HOTPLUG target/UID check,
one NORMAL download at0x08000000 with verify/reset, then one HOTPLUG full38628-byte
readback. This is the previously approved STM32 deployment reset, not a new reset
campaign. Existing command budgets5/30/5s and worker90s/parent100s are unchanged.
Only the reviewed F-01 artifact is used, `STM32_OBSTACLE=0`, Voice V3 unchanged.

Required PASS: correct ST-Link SN, target ID0x413/512KiB, valid UID,
`File download complete`, `Download verified successfully`, full readback SHA256
`d839cf560dbeee142273c2a742f16621cd583b6a7859db2708b6c2de538b627a`,
`FLASH_VERIFY_FULL_READBACK_IDENTITY_PASS`, then `STM32 FULL IDENTITY PASS`.
`stm32/worker_exit.json` must report `actual_exit=0`.

Evidence: `stm32/usb_preflight.json`, `worker.log`, `commands.jsonl`, raw
`cli_00.txt`…`cli_02.txt`, launch/actual exit/state/result and full readback
`stm32_0x08000000_readback.bin`. No reconstructed PASS or changes to prior evidence.

## Terminal C — C0 after STM32 full identity PASS only

On Home Wi-Fi, with both existing ESP USB ports free and VM still disconnected:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/stm32_serial_resume_20261217_01/terminal_c0_retained_identity.sh
```

Enter `VM OFF`, `DEPLOYED RF5`, then exact current Home NetworkManager connection
name at the corresponding prompts. The wrapper supplies all7 verified readback
paths automatically: original Hand3 +already completed fresh-ROM Bridge3 +new
STM321. It rehashes files only, never repeats Hand/Bridge flash readback.

Require `PREFLIGHT PASS. No device command sent.` The unchanged RF5 VM-OFF session
must still be unused/no ABORT; C0 cannot bypass its existing one-attempt guard.
Then continue [the existing A/B/C runbook](M10_RF5_VM_OFF_OPERATOR_RUNBOOK.md)
**from B**, not another C0: B → A idle → C1 → C2 → A fault → C3 → C4 → C5.
All pause/resume, button/mode gates and the separately declared single logical
Monitor/F-01 START remain unchanged. No powered motor test or direction repeat.

## Abort

On any error, keep VM disconnected, Ctrl+C if needed, stop and preserve the entire
new session. No subsequent C0, automatic retry, extra programming/reset or ESP
operation. Do not clear either old or new ABORT/once files. A new preflight failure
is logged as such; a programming/readback failure retains actual worker/CLI exits
and full failure evidence. Review the actual failed stage before proposing action.
After A/B/C starts, use that runbook's existing abort/cleanup procedure.
