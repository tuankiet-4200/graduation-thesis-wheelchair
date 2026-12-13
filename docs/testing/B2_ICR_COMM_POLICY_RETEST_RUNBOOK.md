# B2 — Communication policy C candidate VM-OFF retest

**Current candidate supersedes the original STM32 artifact:** use the
[ORE correction STM32-only runbook](B2_ICR_ORE_RECOVERY_RETEST_RUNBOOK.md) and its
explicit new manifest. Retain the already verified Hand/Bridge images/evidence;
do not repeat the all-board/ESP flash commands below for that correction. The
functional action schedules below remain applicable with the new manifest/session.
Historical preparation/flash-recovery sections are preserved as recorded.

**PREPARED, NOT EXECUTED.** Software-only task stops before boards. Branch `develop`.
The old bounded diagnostic campaign remains CLOSED after Attempt1. This is a
production-candidate functional retest, not another diagnostic candidate/campaign.

Candidate source: [new explicit manifest](evidence/B2_ICR/COMM_POLICY/software_20261212_01/final_manifest.json).
Use STM32 VM-OFF only, snapshot **0xB2000003 /88 words /352 bytes**, wire v2 unchanged.
Hand/Bridge were rebuilt because common ICR decoder/parser changed; their own app,
RF handling, SDK configuration, GPIO, UART wiring and mapping remain unchanged.
Powered candidate is built for software verification only and must not be flashed here.

## Preparation, verification and flash

Confirm once before operator hardware phase: VM physically disconnected; logic/wiring/
common GND unchanged; glove at calibrated Neutral; Hand/K0 released. Keep glove still
through Hand calibration. Prior fault/first_* is already preserved in old evidence;
programming resets MCU and clears live first_* as expected. K0 later must not clear it.
Do not add/open serial monitors that could reset ESPs during functional cases.

Fresh terminal:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/b2_policy_retest.py --verify-local
```

Expected full hashes/configs PASS. Operator flash phase, VM OFF:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/b2_policy_retest.py --flash-all
```

This deliberately programs/resets STM32 VM-OFF and the rebuilt Hand/Bridge, verifies
STM32 readback and ESP MAC before writing, then full bootloader/partition/app readbacks.
A mismatch/timeout stops, preserving logs; no automatic retry or erasing evidence.
Default USB-by-path values are historical host-port bindings, not assumed current:
Hand USB host port4/MAC38:18:2b:2e:e9:d4, Bridge port2/MAC38:3e:51:cb:11:dc.
If USB placement changed, identify boards physically and supply confirmed paths:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/b2_policy_retest.py --flash-all --hand-port /dev/ttyUSB0 --bridge-port /dev/ttyUSB1
```

Use that alternate command only when those actual paths are confirmed; MAC guard
prevents flashing swapped boards. ST-LINK serial37FF71064E57343643E71443 is recorded;
override `--stlink` only with the intended confirmed probe. No sudo/OS changes required.
After successful flash, hold Neutral/released at least6s for calibration; no K0 yet.

### ESP-only recovery after the recorded STM32 flash

Operator STM32 VM-OFF v3 flash already passed in
[`flash_7p9a8k1u/flash_qfdz19rl/`](evidence/B2_ICR/hardware/comm_policy_retest/flash_7p9a8k1u/flash_qfdz19rl/).
The subsequent Hand `read_mac` failed at460800; the operator independently read the
expected Hand MAC at57600. This does not establish a unique cause of corruption.
**For this recovery, use ESP-only below; do not repeat `--flash-all`.** VM remains
physically disconnected; keep Hand released/Neutral and close competing serial monitors.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/b2_policy_retest.py \
  --flash-esp-only \
  --esp-baud 57600 \
  --esp-timeout 300
```

This validates the unchanged candidate manifest/artifacts, checks the saved STM32
manifest/readback/log hashes offline, then programs Hand and Bridge sequentially.
It makes **no STM32 connection, flash or reset**. Both ESP MAC checks, all original
flash offsets/options and all bootloader/partition/app SHA256 readbacks remain
mandatory. Baud applies to MAC/write/readback; timeout is a positive integer bound
in seconds **per subprocess**, including ESP-IDF environment setup. Defaults remain
460800/120 for both flash modes. At57600 each app's full readback can take minutes;
the helper does not retry or silently switch baud. A timeout, identity/readback
mismatch, interruption or command error stops before further steps/boards. Existing
logs/readbacks remain; partial programming is not a PASS. Return the evidence on
failure rather than repeatedly restarting the flash command.

New evidence goes into a distinct `comm_policy_retest/flash_esp_*/` directory.
`result.json` records baud/timeout, completed boards, candidate hash and the separate
prior STM32 manifest path/hash/identity. For combined hardware acceptance retain
both sessions: the original outer `flash_7p9a8k1u` remains FAIL for its ESP step,
its nested STM32 PASS remains separate, and a new ESP-only PASS covers only ESPs.
These historical checks do not prove current live STM32 identity or full B2 PASS;
the subsequent baseline must confirm the v3 VM-OFF image and safe outputs.
After both ESPs pass, hold released/Neutral at least6s for calibration and proceed
to the existing baseline command below. Codex has not executed this hardware mode.

## Baseline and policy observation (one90s window)

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/b2_policy_retest.py --case baseline
```

Keep Hand released/Neutral throughout. Read the cue at~10s once: K0 once(~0.5s) only
if faulted; otherwise no K0. No READY after the single recovery window, unexpected
authority or a new hard communication fault ends the case. Do not repeat resets/K0.
The helper saves all frozen v3 snapshots quietly and emits only cues/result.

Accept baseline independently: readback/profile/inhibit correct; READY/session and
periodic source path; RX progresses; UART/overflow deltas checked; START/generation
unchanged. Recovered READY is not an automatic motion START. Use delta counters,
not preparation's cumulative UART/parser totals.

For naturally occurring frame incidents, inspect `parse_reason/parse_ms`,
`comm_soft/resyncs/hard`, `comm_hold`, saved `comm_rx_ms/comm_beacon_ms` and session.
Expected isolated soft error: reject/inhibit/revoke, one session renewal, valid
source proof clears hold, no K0 solely for it, no motion resume. Repeated-before-
resync, schema/capacity/driver failures and real expiry still latch. Do not unplug/
short UART or inject bytes to force an error. If no incident occurs, mark policy
hardware observation NOT OBSERVED; host tests remain the proof of injected cases,
not fabricated hardware acceptance. Continue functional cases if baseline is usable;
no open-ended communication optimization. Frequent interruptions remain a blocker.

## Single-operator RIGHT and independent STOP cases

Read this short sequence before starting; no reaction to a RUNNING screen within440ms.
Cues have a terminal bell; if inaudible, use a phone timer for the fixed cue times.
Each case starts Neutral/released. At~2s: K0 once only if the pre-existing fault
needs recovery; at5s: press/hold Neutral; at7s: the planned direction. If not READY
at the press gate, no gesture is requested and the helper stops. Stop/release at DONE.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/b2_policy_retest.py --case right
```

25s capture. Tilt pitch+ at direction cue, hold about1s, then release/Neutral. RIGHT
mapping requires command4/Motion5, RIGHT−30/LEFT+30RPM, drive/PI authorization and
VM-OFF physical inhibit. Zero feedback startup fault at/after440ms is expected;
it is not a communication correction failure or physical direction verification.
Do not repeat accepted FORWARD/BACKWARD/LEFT mapping cases.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/b2_policy_retest.py --case stops
```

40s capture, two independent cycles (FORWARD here is only the necessary STOP trigger):

- At5s press Neutral,7s tilt FORWARD; **release promptly after~0.3s**, then Neutral.
- At17s cue: Neutral/released2s then press/hold Neutral1s. At21s tilt FORWARD briefly
  (~0.3s), return Neutral while held. At25s tilt again while held1s (must not resume),
  then release/Neutral.

A generation/START between polls can be used only with unambiguous termination,
fault/session and operator-action evidence. Monitor or INVALID preemption cannot
be credited as the requested release/Neutral STOP. If protection wins, keep that
independent criterion PARTIAL and stop the affected cycle; do not lengthen440ms,
repeat indefinitely or disable classifier/protection. Return the actual action order.

## Active reset and loss/reconnect gates

STM32: the helper can request one **real** ST-LINK reset automatically after its
own fresh FORWARD START, with VM-OFF gate, early target age<=150ms and a conservative
observation-delay margin. This avoids a human reaction to RUNNING. It archives the
pre-reset first record, records reset timing, verifies image readback and captures
post-reset session/held behavior. A late/missed window sends no reset and is PARTIAL.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/b2_policy_retest.py --case stm32-reset
```

At5s press Neutral,7s FORWARD and hold. At the reset cue return Neutral/held. At20s
K0 once only if faulted; no auto-START while held. At30s release/Neutral2s → new press
Neutral1s → brief FORWARD → release/Neutral. The reset alone clears first_* because
MCU BSS initializes; K0 does not. Pre-reset RUNNING plus bounded reset timing,
new boot/session, safe outputs, restored reception/no stale or held restart and
fresh-action restart must each be assessed. If monitor could have won before the
actual reset, or reception never returns, do not claim active-reset PASS.

Hand USB-loss/held boot and Bridge EN reset need **sustained real encoder feedback**
or a confirmed physical arrangement/assistance. Their9s action cue requires an
observed new-generation Monitor RUNNING, otherwise no action is requested. With
stationary encoders the monitor necessarily wins; do not run these cases blindly.

Legitimate manual motion must follow the stationary200ms START precondition: both
real wheels, correct signed direction, startup>=5RPM/60ms and>=6 directed counts
before440ms; later no-motion/mismatch/wrong-direction and4s/90deg caps remain.
Moving before START can prevent arming. A free-hand chassis roll may support a
short FORWARD/STOP exercise but is not presumed feasible while also operating USB/
reset. No roller, USB power switch, encoder simulator or DTR/RTS actuator is assumed
owned. Without a workable one-operator arrangement, keep these gates NOT RUN/PARTIAL;
use assistance or separately reviewed real fixture, not synthetic feedback.

Only after that physical arrangement is confirmed:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/b2_policy_retest.py --case loss --active-fixture-confirmed
```

5s press Neutral,7s FORWARD with real feedback;9s unplug only Hand logic USB while
held, then Neutral;12s reconnect at Neutral/held; allow calibration;25s K0 once only
if needed while still held;35s release/Neutral2s → new press Neutral1s → brief
FORWARD → release/Neutral.55s capture combines actual source loss, Hand power-reset,
held-at-boot, reconnect/no-auto-resume and fresh restart with separate verdicts.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/b2_policy_retest.py --case bridge-reset --active-fixture-confirmed
```

Same initial cycle,9s reset **Bridge UART-to-STM32** EN once (not Hand/MPU); return
Neutral/held.25s K0 only if needed;35s fresh release/Neutral/press restart.50s capture.
Actual action time/pre-reset RUNNING and communication recovery remain acceptance
preconditions; a checkbox/flag alone is not hardware evidence.

## Termination, results and powered gate

Every case is bounded, one invocation per case; no retry loop. New unexpected hard
fault, unavailable precondition, identity/ack/tool failure or invariant violation:
release Hand, keep VM OFF, preserve latch/evidence and stop affected testing. All
captures ending is observation completion, not a STOP command. Unexpected physical
motion/electrical anomaly: stop immediately with VM disconnected.

Evidence defaults to `docs/testing/evidence/B2_ICR/hardware/comm_policy_retest/`:
raw flash/readback/CLI logs, frozen v3 JSONL, operator cues, pre-reset snapshot,
`assessment.json` and hashed `operator_manifest.json`. Record actual actions and
deviations. Return paths for offline verification; no continuous agent monitoring.
The tool never declares full B2 PASS. Report each case PASS/PARTIAL/NOT RUN separately.
No tight STOP latency or physical motor stopping claim from polling.

After these mandatory safety gates are accepted, only a separate decision can open
powered validation. Full B2 remains pending; MOTOR-STARTUP-01 OPEN; no B3 here.
