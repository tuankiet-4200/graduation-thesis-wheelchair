# OUT+ VM switch — one no-motion check, then conditional first FORWARD

**Superseded next action13December:** j6vuk1qt and zlpwh9aw both failed after the
switch cue (soft/session renewal, fault0, no observed STM32 reset). Do not repeat
this command/configuration or its conditional FORWARD path. Operator requests
[one stable-VM startup/idle-only capture](B_LITE_VM_STABLE_BOOT_IDLE_RUNBOOK.md).
Retain TB VCC before VM; no K0/motion during that capture. Historical instructions
and failed evidence below are preserved.

13December2026. Operator confirms the switch now cuts LM2596 OUT+→driver VM,
the3A fuse remains near battery positive, GND/caps unchanged, and post-change
voltage checks meet requirements. The record retains the earlier numeric readings
as historical; no new numerical readings or discharge time were supplied/invented.
No Hand/baseline milestone retest, firmware change/build/flash or board access by
Codex. The communication effect of the wiring change is not yet Hardware PASS.

## One operator command — same capture for both phases

Start **VM physically OFF**, buck/logic USB power stable, glove at verified Neutral
and Dead-man released. Keep fixture/wheels clear and physical cutoff reachable.
No manual Bridge/Hand/STM32 reset is part of this run. Use an interactive terminal:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b_lite_powered_bench.py vm-on-check --vm-off-confirmed \
  --vm-on-window 60 --then-forward \
  --preflight docs/testing/evidence/B_LITE/hardware/powered_bench/preflight_20261213_01.json \
  --manifest docs/testing/evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/final_manifest.json \
  --session docs/testing/evidence/B_LITE/hardware/powered_bench
```

This command performs exactly **one** observed VM OFF→ON transition. The helper
only writes the existing diagnostic snapshot-request word; it never sends a motor
command, resets/flashes a board, or switches physical power. One current STM32
identity readback at capture start is retained; no ESP or separate baseline readback.

| Cue/phase | Operator action | Bound / evidence |
|---|---|---|
| Live VM-OFF READY/source | Remain released/Neutral; no gesture. K0 once only if an existing hard-fault/fresh-source cue requires it; never reset-loop | Existing live admission≤30s, stable READY≥2s; not a separate historical baseline campaign |
| enable_VM | Close the OUT+ motor VM switch **once**, watch for idle twitch, then Enter while Dead-man remains released | **60s** from cue to switch/Enter; any context/error change is recorded before confirmation too |
| VM_ON_confirmed / no-motion observation | Keep released/Neutral, no Dead-man or gesture; free hand at cutoff |10s after confirmation, no motion cue or authority allowed |
| VM_switch_check_PASS | No operator review pause or second VM toggle. With the explicit `--then-forward` flag, continue in the same capture | Independent no-motion proof saved **before** any PRESS cue |
| Live READY → PRESS → verified intent → FORWARD | Fresh press at Neutral, wait cue, then lower fingertips naturally | Existing30s/≥5s preparation/15s gesture windows; no absolute gesture timeline |
| RELEASE/CUT | Release and physically cut VM, then Neutral | Existing short budget from actual START/feedback; independently cut after about1s actual rotation, sooner on abnormality |

If only a strict no-motion capture is wanted, omit `--then-forward`; the helper
ends normally after the check, cues CUT VM and never initializes the motion phase.
The command above explicitly authorizes the requested immediate conditional
continuation; it does not authorize motion before CHECK PASS or automatic START.

## Check acceptance and termination

From the last live VM-OFF proof through the switch/confirmation/10s observation:

- Same session, monotonic tick/sample/counters, initialized/feedback valid and READY.
- Accepted sequence/RX progresses; no comm_hold, new comm_soft/resync/hard event,
  UART/parser/overflow increase, ICR/backend fault or unexpected intent.
- Command/intent/authority/drive/PI/duties/STBY/CCRs0, START/generation unchanged.
- Physical VM ON is operator-confirmed by Enter, not measured by software.

Any renewal/hold/fault/reset/counter rollback/unsafe output fails the check and
stops before PRESS. No K0/reset/retry while VM is ON, no timeout increase and no
automatic resynchronization attempt to hide an event. Failure: cut VM and return
the printed directory; do not repeat the toggle/recovery loop. Only on PASS does
`--then-forward` initialize the existing fresh-press first-FORWARD sequence.

`--vm-on-window` accepts30..60s (default60), never below30s. These are operator
windows only; firmware freshness,20ms service guard,440ms startup Monitor, PI/PWM,
STOP/fault/no-auto-resume and run limits remain unchanged. Full capture≤240s;
normal completion returns early. Host termination cannot cut VM.

## Evidence and verification levels

New unique `vm-on-check_*/capture_*` stores raw snapshots/CLI logs, full merged
operator events, VM ON cue/confirmation and explicit abort phase/context.
`VM_switch_check.json` is saved immediately after the10s check with pre/post proof
and counter deltas, before motion cues. It remains available independently if the
later FORWARD phase fails. `operator_result.json` distinguishes check proof from
`trial_sequence_complete`; neither is an automatic full powered safety PASS.

Tooling53 focused host tests PASS: previous42 plus11 check-only/chained-flow,
60s preparation/deadline, incident/intent rejection, source progress, CLI bounds
and independent evidence cases. Hardware/terminal inputs mocked. Tooling is
Implemented/Host-tested; the relocated-switch check and new flow are NOT yet
Hardware-verified. No firmware/artifact/manifest changes; source/fuse conditional
acceptance remains scoped with unknown current-limit/fuse characteristics explicit.
Full B2/powered/ground acceptance and MOTOR-STARTUP-01 remain OPEN.

[Preparation records, tests and preservation](evidence/B_LITE/vm_output_switch_check_20261213_01/).
No commit/push, no unrelated milestone or historical communication campaign.
