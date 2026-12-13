# B-Lite operator hardware acceptance

**Superseded active candidate and timing:** use
[communication-recovery retest](B_LITE_COMM_RECOVERY_RETEST_RUNBOOK.md).
Only new STM32 VM-OFF needs flashing; retain the already-verified ESP images.
The combined102s case replaces the separate90s baseline/four-direction schedule.
The instructions below are preserved as the original candidate's historical runbook.

PREPARED, NOT EXECUTED. VM physically disconnected. New production candidate:
[manifest](evidence/B_LITE/software_20261212_01/final_manifest.json), wire3,
snapshot0xB2000003/88words/352bytes. All three boards must use this candidate set;
old wire2 images cannot be mixed. Old hardware results retain their historical
scope. This is functional acceptance, not a renewed bootstrap diagnostic campaign.

## Verify and flash

First command, device-free, from a fresh terminal:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_policy_retest.py --verify-local --manifest docs/testing/evidence/B_LITE/software_20261212_01/final_manifest.json
```

Expected exact artifact/configuration hashes PASS. Before operator flash, confirm
once: VM physically OFF; three logic supplies connected; existing UART/common GND/
GPIO27 wiring unchanged; glove at calibration Neutral; Hand/K0 released. Close
competing serial monitors. No extra measurement wiring/hardware. Recorded USB paths
are host port4 Hand/MAC38:18:2b:2e:e9:d4 and port2 Bridge/MAC38:3e:51:cb:11:dc;
ST-LINK37FF71064E57343643E71443. If host placement changed, supply the confirmed
`--hand-port`/`--bridge-port`/`--stlink`; exact MAC guards remain mandatory.

Operator-only flash (deliberately resets/programs all three affected boards):

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_policy_retest.py --flash-all \
  --manifest docs/testing/evidence/B_LITE/software_20261212_01/final_manifest.json \
  --session docs/testing/evidence/B_LITE/hardware \
  --esp-baud 57600 --esp-timeout 300 --esp-read-chunk 131072
```

One board/operation at a time. STM32 VM-OFF verify/full readback and all ESP flash
offsets/MAC checks/full SHA256 readbacks are mandatory. ESP chunks are at most128KiB,
concatenated and checked against the entire image; they are not sampled checks.
Timeout300s is per bounded esptool command. No automatic retry. A failure preserves
partial logs/readbacks and stops before the next board. Do not repeat STM32 flash
because an ESP step failed. ESP-only recovery can reference the **new** nested
STM32 flash directory with `--flash-esp-only --stm32-flash-evidence <that directory>`
and the same manifest/session/ESP options, only after reviewing the failed session.
The old B2 STM32 evidence cannot satisfy the new manifest guard. Leave all evidence
intact. Keep Hand Neutral/released at least6s through calibration after flash.

## Baseline gate — one window

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_policy_retest.py --case baseline \
  --manifest docs/testing/evidence/B_LITE/software_20261212_01/final_manifest.json \
  --session docs/testing/evidence/B_LITE/hardware
```

90s max; Neutral/released throughout. At the single~10s cue, K0 once(~0.5s) only
if faulted; no K0 if READY. Script stops if no READY after25s, unexpected intent/
authority/START, or a new hard communication fault. Accept: calibration PASS, fresh
source/sequence and RX progress, stable READY/session, no START/generation increment,
inhibit1/STBY0/CCRs0. Compare UART/parser/overflow **deltas**. Snapshot `beacon_ms`,
`last_rx_ms`, `comm_*`, sequence/session identify freshness/revocation; Hand existing
console diagnostics expose raw/debounced GPIO, qualification/intent when needed.
Do not open consoles mid-case; port-open reset would contaminate evidence.

If RX stays frozen or no valid source reaches READY, stop and return the session.
No analyzer, additional register dump, repeated baseline/K0 or controlled Bridge
reset to chase the old hypothesis. B-Lite does not prove electrical UART recovery.
Naturally occurring soft errors should reject/revoke once, preserve the original
deadline and resynchronize from new valid source, with no auto-START. No incident
means NOT OBSERVED on hardware, not a fabricated policy PASS. Do not inject garbage.
Hard UART/integrity/schema errors and genuine expiry remain latched.

## Directions and STOP — fixed cues, no screen watching

Run the four25s cases sequentially, starting and ending Neutral/released. These
new-runtime checks are needed even though old B2 FORWARD/BACKWARD/LEFT passed.
At~2s recover once only if an existing real fault requires it;~5s press/hold at
Neutral;~7s slowly tilt the requested axis, hold~1s, then release/Neutral. Read this
schedule beforehand; terminal bell/phone timer provides cues. Each invocation
creates a distinct evidence directory; no live review after each correct direction.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
for direction in forward backward left right; do
  python3 -B tools/b2_policy_retest.py --case "$direction" \
    --manifest docs/testing/evidence/B_LITE/software_20261212_01/final_manifest.json \
    --session docs/testing/evidence/B_LITE/hardware || break
done
```

| Case | Gesture | LEFT/RIGHT target RPM |
|---|---|---|
| FORWARD | roll− | +30/+30 |
| BACKWARD | roll+ | −30/−30 |
| LEFT | pitch− | −30/+30 |
| RIGHT | pitch+ | +30/−30 |

Require a new START/generation and matching target pair while output is physically
inhibited. Zero-feedback STARTUP_FAILURE at440ms is expected when stationary;
first origin/stage/reason/speed ages must remain coherent. It does not independently
accept STOP/loss/reset. First-fault records persist through K0; assess current faults
and counter/tick deltas, not an old `first_*` reason as a new event.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_policy_retest.py --case stops \
  --manifest docs/testing/evidence/B_LITE/software_20261212_01/final_manifest.json \
  --session docs/testing/evidence/B_LITE/hardware
```

Fixed40s schedule: at7s FORWARD for~0.3s then physical release/Neutral. At17s cue,
Neutral/released2s → fresh press/Neutral1s; at21s FORWARD~0.3s → Neutral while held.
At25s tilt again while still held (must not resume), then release/Neutral. No human
reaction to a RUNNING snapshot is required. Independently accept release STOP and
Neutral STOP only if observed RUNNING precedes their event and no monitor/INVALID/
timeout preempts them; otherwise PARTIAL, preserve evidence and do not loop.

For INVALID while RUNNING, use the bounded manual capture below with a predetermined
timer sequence: Neutral/released2s → new press/Neutral1s → FORWARD briefly → diagonal
AMBIGUOUS → original direction still held → release/Neutral. Require observed
RUNNING→INVALID STOP/revoke, no restart when VALID returns. At zero feedback the
440ms protection may preempt this case; then it remains PARTIAL, not PASS.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_hardware.py --capture --phase vmoff \
  --manifest docs/testing/evidence/B_LITE/software_20261212_01/final_manifest.json \
  --session docs/testing/evidence/B_LITE/hardware/invalid \
  --stlink 37FF71064E57343643E71443 --seconds 25 --interval 0.05 \
  --allow-fault 1 2 4 --quiet
```

## Loss, held boot and active resets

Mandatory active Hand/Bridge reset/loss gates need actual RUNNING at the action;
a preceding startup trip is not coverage. Manual encoder motion is legitimate
only by physically rotating the actual wheels in both target signs, with valid
measured feedback, VM OFF and model secured. No injected counts, monitor bypass,
gain/timeout change or powered shortcut. A single operator holding the glove cannot
reliably supply two-wheel feedback and unplug/reset simultaneously. Without an
existing mechanically practical arrangement or assistant, mark these cases BLOCKED
and stop before powered validation; no new hardware purchase is assumed.

With a confirmed real-feedback arrangement, the helper verifies sustained monitor
RUNNING at9s before asking for the action. Read the fixed schedule beforehand;
`--active-fixture-confirmed` is a precondition assertion, not a bypass.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_policy_retest.py --case loss --active-fixture-confirmed \
  --manifest docs/testing/evidence/B_LITE/software_20261212_01/final_manifest.json \
  --session docs/testing/evidence/B_LITE/hardware
```

~7s FORWARD held;~9s unplug only Hand logic USB, then Neutral/held;~12s reconnect
Neutral/held6s+ for calibration; no resume. At25s finish held observation, release/
Neutral2s, then K0 once only if faulted; stay released until the fresh cue.
At35s release/Neutral2s → new press/Neutral1s → brief FORWARD → release/Neutral.
Accept genuine source expiry, inhibited outputs, held-at-boot/reconnect cannot START,
and fresh reauthorization only after recovery. For Hand **EN reset** use the same
bounded manual capture command above (change session suffix to `hand_reset`): with
the same valid precondition, EN once instead of unplug/reconnect. Distinct reset
acceptance must identify the actual board; do not count USB loss twice as EN reset.

Bridge case uses the same press schedule, EN once on the UART-to-STM32 board at9s,
then Neutral/held6s; at25s release/Neutral2s, K0 only if faulted, fresh cycle at35s:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_policy_retest.py --case bridge-reset --active-fixture-confirmed \
  --manifest docs/testing/evidence/B_LITE/software_20261212_01/final_manifest.json \
  --session docs/testing/evidence/B_LITE/hardware
python3 -B tools/b2_policy_retest.py --case stm32-reset \
  --manifest docs/testing/evidence/B_LITE/software_20261212_01/final_manifest.json \
  --session docs/testing/evidence/B_LITE/hardware
```

STM32 case is explicitly operator-authorized **one automated real reset** after an
early fresh RUNNING snapshot; no human response window. It saves pre-reset state,
measures sample/reset timing, rechecks image readback and observes held recovery.
If sample age/reset completion cannot establish action before440ms, mark PARTIAL;
no retry/reset loop. Clock reboot invalidates held authorization. At20s release/
Neutral2s, K0 only if faulted; at30s fresh release/Neutral/press cycle. Post-reset safe boot is independent
from proof that reset actually interrupted RUNNING. Non-reset cases never reset.

## Closeout and later gates

Each independent case is PASS/FAIL/PARTIAL/NOT RUN with raw snapshots, firmware
identities and actual operator action recorded. Any unsafe output/auto-resume,
stalled transport, nonrecoverable RF lock or new unexplained hard fault: release/
Neutral, preserve evidence, stop. Do not repair firmware during hardware testing.
No RF100% success criterion; controlled interruption is acceptable, persistent
availability failure is a blocker. No physical stopping-time claim from snapshots.

Only after mandatory VM-OFF safety gates and power-cut/VM prerequisites pass may a
separately authorized powered bench proceed: secured model/wheels raised, verify
direction, real feedback/PI and STOP; resolve MOTOR-STARTUP-01 from measurements.
Controlled ground Hand demo follows bench acceptance. Then integrate the retained
PC Whisper→Bridge UDP Voice path with exclusive mode and command confirmation.
Powered, ground and Voice stages are not executed or accepted by this software task.
