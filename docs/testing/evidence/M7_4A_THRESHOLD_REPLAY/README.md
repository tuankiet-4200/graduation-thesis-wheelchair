# M7.4A threshold replay — design evidence only

Run from the repository root:

```sh
python3 docs/testing/evidence/M7_4A_THRESHOLD_REPLAY/replay.py
```

This checks source SHA-256 identities, raw-versus-JSON decoder equality, record
counts, paired sample IDs/ages and fixed active targets; then reproduces saved
JSON/CSV results exactly. It also checks this package's manifest. No hardware,
firmware build, acquisition, staging or commit commands are used.
`--write-results` regenerates only derived JSON/CSV; after an intentional analysis
revision the manifest must be reviewed and renewed separately.

- `sources.json`: 26 unique original trace references and hashes, reviewed firmware
  sources and decoder identities. No duplicate original acquisitions are stored.
- `replay.py`: hypothetical recorded-grid policy evaluation, not firmware.
- `verification.json`: recommended provisional configuration, per-trial diagnostics,
  nine sensitivity configurations and limitations.
- `results.csv`: 234 scenario/trial rows; wheel order A/right, B/left; milliseconds,
  RPM and encoder counts. Empty fault time means no observed eligible trip.
- `manifest.json`: size and SHA-256 of the five package files above.

The 2861 records cover 22 powered traces (21 legitimate controls plus Gen9 startup
failure) and four VM-OFF stationary-input fixtures. No interpolation or extension
past the original termination is permitted. Replay stops at its first hypothetical
fault: the remaining original closed-loop trajectory is not a prediction of what
monitored firmware would do.

Startup timeout 500 ms cannot detect Gen9 before its 500 ms deadline. Proposed
440 ms produces a hypothetical A fault at 440 ms; no trip occurs in 21 legitimate
powered controls, but two short controls are startup-censored and healthy startup
confirmation reaches 420 ms. The 20 ms observed margin is not loaded validation.
Positive hardware examples for running loss, sustained mismatch and wrong direction
are absent. All thresholds and the API require approval and future host/injection
verification; this package makes no new hardware PASS claim.

See [design, latency, integration and acceptance gates](../../../design/M7_4_MOTION_FAULT_MONITORING_DESIGN.md).
