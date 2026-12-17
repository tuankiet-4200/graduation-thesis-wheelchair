# Triple Click native verification

18December eligibility investigation: actual Hand main-loop, both initial modes,
raw first-click/second-candidate timing and individual predicate injections:

```sh
python3 -B tests/triple_click/run_eligibility.py --out /tmp/triple_eligibility_fresh
```

54 native normal/sanitizer executions; forced causes reproduce the observed
p9/total358/count1 loss but do not identify its hardware culprit. All-valid HAND
and VOICE baselines complete. Reject-only pass-mask/age/deadman-state diagnostics
are an unbuilt Hand candidate; no eligibility or timing behavior is changed.
See docs/testing/M10_TRIPLE_ELIGIBILITY_REVIEW.md. No new hardware campaign.


18December timing candidate:20ms debounce, presses60–400ms, gaps60–600ms,
complete sequence≤2000ms through third qualified release; no1s minimum.
For the focused timing/Hand-only change use:

```sh
python3 -B tests/triple_click/run_timing.py --out /tmp/triple_timing_fresh
```

This compiles six fresh native executables (normal/sanitized observer+mode core,
ordinary Hand, actual Hand gesture loop) and runs34 focused cases. It does not
invoke the broader regression/target build campaign below. `natural` uses300ms
presses/250ms gaps (1420ms total including final debounce); boundary tests include
320ms, exact2000ms and rejected2001ms. Edge diagnostics verify counts/no idle flood
and STOP submission before release logging. Native peripheral/printf stubs do
not establish ESP UART blocking time, stack headroom or physical button reliability.
Evidence: `docs/testing/evidence/M10_TRIPLE_CLICK/timing_20261218_01/`.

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
