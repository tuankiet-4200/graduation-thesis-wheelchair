# V5 functional VM-OFF — 11/12/2026

**PRECONDITION FAIL / BLOCKED: ongoing HAL FE/RX_HW recovery; no ACK/ARM attempt.**
[Decision and closeout](../../../M9_V5_FUNCTIONAL_INTEGRATION.md).

This session implements operator-approved recommendation A; old V5 DWT acceptance
FAIL is unchanged. The current stop is UART recovery, not a DWT over-max decision.

- `preparation.json`: one operator safety/authorization confirmation and accepted identities.
- `current_identity.*`, `current_readback.bin`: HOTPLUG upload, exact accepted V5 BIN; no flash/reset.
- `preparation_state.*`, `preparation_followup.*`: raw and decoded live non-atomic reads.
- `comparison.json`, `timeline.csv`, `summary.json`: observed +50 HAL notifications,
  +25 RX_HW recoveries, no REPORT across23782ms; no causative electrical claim.
- `serial/`: Hand/Bridge raw captures at115200; no LF/decoded lines, residual bytes
  preserved in closed metadata. Cannot verify live MAC/digest/calibration.
- `actual_commands.json`, `reproduction/`: exact host helpers and command records.
  Scripts access devices; **do not replay without separate authorization**.
- `preserve_*`, `preservation.json`: original/V2–V5 offline archive integrity,
  205 unchanged source inputs and2029 protected artifacts/configs.
- `git_status_before.txt`, `git_status_after.txt`: preserved uncommitted work; index empty.

Only the verifier below is offline and does not access hardware:

```sh
python3 docs/testing/evidence/M9_V5_FUNCTIONAL/session_20261211_01/verify.py
```

Raw UTC10/12 23:09–23:10 is local11/12 06:09–06:10 Asia/Bangkok. Firmware tick
and host time are distinct clock domains; sparse samples do not prove transient
states absent. Manifest seals all session files except itself.
