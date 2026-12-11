# M9 RX_BACKLOG investigation and software candidate

10/12/2026. [Full closeout](../../M9_RX_BACKLOG_SOFTWARE_CLOSEOUT.md).
Verdict **IMPLEMENTED / HOST TESTED / BUILT** only. No V4 hardware PASS.

- `session_20261210_01/`: sealed71-file prior mixed-phase investigation, including
  baseline/V2 hardware evidence and V3 Safety6ms result. Captures closed.
- `prior_firmware_archive/`:290-file exact V2/V3 sources+ELF/BIN/map archive.
- `software_20261210_01/`: verifier preparation failure, no tests/build/hardware.
- `software_20261210_02/`: final software-only tests, V4 build, source snapshots,
  identities, matrix and preservation. No serial/ST-LINK/reset/flash commands.

Original M9 three-board2210-file evidence remains in the separate
`../M9_THREE_BOARD_HARDWARE/session_20261210_01/` and still verifies.
All directories have offline SHA manifests. Operational scripts in the prior
session are archived provenance, not instructions to execute during software-only.

`verify_archive.py` checks only archive files/source snapshots/artifacts on disk.
It neither builds firmware nor opens devices. Run from repository root:

```sh
python3 -B docs/testing/evidence/M9_RX_BACKLOG/verify_archive.py
```
