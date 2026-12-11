# ACK D1 hardware — 11/12/2026

**One ACK eligibility/recovery COMMIT PASS → WAIT_NEUTRAL; subsequent M2
RX_BACKLOG blocks continuation. ARM_GATE NOT VERIFIED; no Hand ARM.**
[Full report](../../../M9_ACK_D1_HARDWARE_CLOSEOUT.md).

- `preparation.json`:one operator safety/flash/test confirmation and209 source identities.
- `flash_stm32_D1.*`, `stm32_D1_readback.bin`, `readback_verification.json`:
  one authorized STM32 flash sequence,exact32368-byte D1 readback.
- `boot_snapshot*`, `baseline_01*`, `baseline_02*`, `baseline_result.json`:
  safe/inhibited boot,calibrated real Neutral traffic and delta baseline.
- `operator_K0.json`:one requested press/release and reply; no retry.
- `after_ACK_01*`, `after_ACK_02*`:frozen diagnostic double reads and first M2 fault capture.
- `ACK_analysis.json`:edge144424/mask0/basis34ms,commit144425/WAIT_NEUTRAL,
  first M2 RX_BACKLOG capture144546/blocked11ms/physical3ms. Invalid retry/API
  snapshots are not fabricated events. V5 earlier edge cause remains unknown.
- `neutral_pipeline.json`, `timeline.csv`, `communication_delta.json`:
  live anchors/deltas,not exact staged-at-edge data or continuous transition trace.
- `serial/`, `serial_analysis.json`:raw/text/UTC JSONL,closed capture metadata,
  Hand/Bridge identities/calibration/session logs; no full UART wire trace.
- `preserve_*`, `preservation.json`, `git_status_*`:historical archives and209
  sources/2035 protected artifact/config files unchanged,index empty.
- `actual_commands.json`, `reproduction/`:exact scripts,including FLASH/RESET.
  **Do not replay without separate hardware authorization.** Only verifier is offline:

```sh
python3 docs/testing/evidence/M9_ACK_D1_HARDWARE/session_20261211_01/verify.py
```

Raw UTC timestamps differ from localAsia/Bangkok(+07). Firmware ticks are another
clock domain. HOTPLUG snapshots are non-atomic; first valid-last frozen snapshots
were verified unchanged in two reads. Do not use wrapped app-relative live ages
as ACK edge age. No physical latency,powered motor or full functional PASS.
