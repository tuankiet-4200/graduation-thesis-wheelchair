# V5 functional integration retest — 11/12/2026

**FAIL: one K0 press/release reached API, no recovery/ARM_GATE observed.**
[Full closeout](../../../M9_V5_FUNCTIONAL_RETEST_CLOSEOUT.md).

- `preparation.json`, `current_identity.*`, `current_readback.bin`: one operator
  VM/wiring/Neutral confirmation; verified accepted V5; no flash/reset.
- `serial/`: raw/UTF8/UTC JSONL/closed metadata, two consoles opened once.
- `baseline_01*`, `baseline_02*`, `baseline_result.json`: stable delta baseline;
  accumulated startup HAL100/recovery50, not new test errors.
- `operator_K0.json`: exactly one requested physical attempt and reply.
- `observer/meta.json`, `samples.jsonl`, `00000.txt`…`00202.txt`: actual2Hz HOTPLUG
  command/raw/non-atomic app and selected-bank logic/ACK/timing/communication state.
- `state_changes.json`, `timeline.csv`, `ACK_window_samples.json`,
  `ACK_window_hand.json`, `ACK_basis_observations.json`: edge bracket and stale
  basis hypothesis; no exact edge timestamp or proved firmware defect.
- `after_ACK_final*`, `functional_delta.json`, `summary.json`: final unchanged
  FAULT/PROBE/epoch; ACK input PASS, authorization attempt FAIL, later tests NOT RUN.
- `preserve_*`, `preservation.json`, `git_status_*`: historical archive/source/
  artifact preservation; index empty.
- `actual_commands.json`, `reproduction/`: exact host helpers; they access devices,
  **do not replay without a separately authorized hardware task**.

All streams closed. Raw UTC10/12 23:xx is local11/12 morning Asia/Bangkok.
Firmware ticks differ from host clocks. DWT limitation/historical Test A FAIL
unchanged. No powered motor or physical STOP timing claim. Only this is offline:

```sh
python3 docs/testing/evidence/M9_V5_FUNCTIONAL_RETEST/session_20261211_01/verify.py
```
