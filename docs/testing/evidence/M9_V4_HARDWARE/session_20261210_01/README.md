# V4 hardware-only session — 10/12/2026

**FLASHED / IDENTITY VERIFIED; TEST A FAIL — TIMEBASE. TEST B NOT RUN.**
[Report A–I](../../../M9_V4_HARDWARE_CLOSEOUT.md), [summary](summary.json).

- `preparation.json`: operator VM/wiring/nút/boards confirmation, accepted
  V4 identities/source hashes, preserved Hand/Bridge artifact identities.
- `stm32_preflash*`, `preflash_comparison.json`: HOTPLUG read showed V3 prefix;
  V4 needed one flash. `flash_stm32_v4.*`: exact command, verify success/reset.
- `verify_hand_image.*`: no flash write, app digest matched original M9 image;
  then one explicit calibration boot,51 samples/cal1/neutral/0 restarts.
- `boot_snapshot.*`: tick146ms, correct V4 tag, inhibit1/unarmed/zero outputs.
- `test_A_check01.*`: tick40943, first Safety6ms fault at10709. Actual328 staged
  REPORT,472 Grant TC, backlog/recovery/HAL/overflow0; active TIMEBASE16+GUARD32,
  epoch0/inhibited. No60s valid REPORT acceptance window.
- `stm32_final_identity.*`, `stm32_V4_readback.bin`, `readback_verification.json`:
  exact30812-byte BIN readback match. `final_ring.json`: head=tail39829/occupancy0.
- `V4_symbols.txt`, `V4_layouts.txt`: decoded against actual V4 ELF, not V2/V3 RAM
  addresses. Both CLI and snapshot command records are retained.
- `serial/`: raw, text, timestamped JSONL and metadata. Initial Hand undecodable
  stream preserved. Bridge UART fault3/restart during STM32 programming retained
  in `bridge_boot_events.json`; no exact electrical root cause established.
- `hand_control_progress.json`: sampled counters, not on-wire packet timings.
- `preserve_*`: original2210-file and prior V2/V3/software manifest checks PASS.
- `reproduction/`: exact operational helpers, including flashing capability;
  archived only, **do not rerun without a separately authorized hardware task**.
- `manifest.json`: all session-file SHA256/sizes except manifest itself.
  `verify.py`: offline-only integrity/identity check, no hardware/build access.

All captures closed. No ACK/ARM/RUN, four directions, button release-STOP or
controlled link-loss tests after the timing blocker. Hand watchdog STOP1 is
separate from a physical release test. Live snapshots are not atomic/WCET or
electrical safety measurements. No source fix, rebuild or V5 in this task.
