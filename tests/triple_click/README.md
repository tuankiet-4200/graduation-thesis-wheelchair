# Triple Click native verification

Run from the primary worktree, with a fresh output path each time:

```sh
python3 -B tests/triple_click/run.py --out /tmp/triple_click_fresh
python3 -B tests/triple_click/regressions.py --out /tmp/triple_regressions_fresh
python3 -B tests/triple_click/test_campaign_plan.py
```

These compile native GCC executables using production cores/ESP app entry points
and explicit fake peripherals. No ESP-IDF/STM32 target build, hardware API, socket,
serial, microphone or Wi-Fi operation is executed. cJSON uses the installed
ESP-IDF source as a native dependency; no SDK firmware is built. `O` and log paths
must be fresh. Never overwrite historical evidence or invoke target builders.

- `test_mode.c`: gesture boundaries, restrictive dead-man compatibility, RF5
  correlation/freshness/replay/query ledger, actual central mode/F-01 contract.
- `test_hand_ordinary.c`, `test_bridge_ordinary.c`: retained ordinary RF4-contract
  cases compiled explicitly as RF5 against actual candidate app loops.
- `test_hand_gesture_loop.c`: actual candidate Hand loop through two gestures,
  correct/faked lost ACK paths and held directional input; real central/Bridge
  coordinator, simulated peripherals.
- `test_bridge_gesture_loop.c`: actual candidate Bridge loop with Hand coordinator,
  two selections or failed ACK submission followed by explicit read-only query.
- `regressions.py`: separately fresh RF4 lease, Voice transport/STM32 native VM0/1,
  frozen-PC coordination and corrected M10.1 helper tests.
- `test_campaign_plan.py`: phase-plan and M10.1 policy/provenance walkthrough only;
  does not claim executable future A/B/C/directory/USB preparation is complete.
- `audit.py`: read-only hash checks against original RF4/V3/raw/archive inventories;
  writes a new receipt. Native generated executables are not target artifacts.

Current receipts and all intermediate failures are retained under
`docs/testing/evidence/M10_TRIPLE_CLICK/software_20261217_01/`.
Build/deployment/physical acceptance remains gated in
`docs/testing/M10_TRIPLE_CLICK_VM_OFF_PLAN.md`.
