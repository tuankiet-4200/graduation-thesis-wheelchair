# B-Lite — guarded STOP / active safety continuation

**Superseded execution strategy —12 December2026:** operator works alone and
cancels the manual-encoder/assistant arrangement. Follow the conditional
[powered bench plan](B_LITE_POWERED_BENCH_RUNBOOK.md). No powered motion is admitted
until its Hand/physical/source/baseline gates pass. STOP remains PARTIAL; Neutral
STOP NOT EXERCISED. This preserved runbook is historical, not a request to retry.

Prepared offline, 12 December2026. **Do not repeat either preempted STOP attempt.**
Current next action is to arrange feasible real encoder feedback/assistance with
VM physically disconnected, not to start another capture. No firmware change,
rebuild, flash, reset, analyzer or new measurement wiring is requested.

## Entry decision — required before the next hardware phase

Preserve four-direction mapping Hardware PASS4/4 and the two STOP PARTIAL records.
Use the unchanged
[comm_recovery manifest](evidence/B_LITE/software_20261212_02_comm_recovery/final_manifest.json).
Do not repeat accepted directions. Leave current latched fault/first record intact
until an explicitly started operator test; K0 is only at that test's hard-fault cue.

**With the present single-operator, zero-feedback setup: STOP / active loss / manual
active reset remain BLOCKED.** Five-second Neutral preparation fixes the cue/intent
problem; it cannot make a440ms zero-feedback run last longer.

Shortest practical arrangement is one assistant handling **both actual encoder
wheels/shafts** while the operator handles Hand and the later physical test action.
An existing mechanical arrangement that produces actual wheel movement and frees
the operator's hands could substitute. Neither its availability nor back-drive
feasibility is established. Do not fabricate encoder signals, force a non-backdrivable
drive, or power VM to meet an acceptance gate that must precede powered validation.

Before asserting `--active-fixture-confirmed`, the arrangement must be able to:

1. Keep both wheels stationary200ms before each START. Pre-spinning prevents START.
2. Start both real encoders after START and satisfy the unchanged440ms deadline:
   normalized forward speed≥5RPM for60ms and≥6 directed counts on each wheel.
3. Sustain genuine paired feedback until the action cue about2s after the direction
   cue, avoiding wrong-direction, running-low-speed and pair-mismatch trips. These
   are firmware-scaled RPM/count criteria, not new tuning values.
4. Stop manual wheel movement promptly after revocation so stationary settling is
   proved before the existing1s settling limit. Total motion request remains4s.

The Hand operator does not watch the terminal or react to a RUNNING sample inside
440ms. The assistant/mechanical arrangement must handle the stationary→startup
transition; merely having a second person does not guarantee this. START bell is
informational and can arrive late. If coordination cannot meet the criteria, stop
here; there is no demonstrated single-operator workaround in the current equipment.
No reset/retry loop and no change to protections is an approved workaround.

## Local check — device-free

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_policy_retest.py --verify-local \
  --manifest docs/testing/evidence/B_LITE/software_20261212_02_comm_recovery/final_manifest.json
```

Expected full candidate/config hash PASS, snapshotv3/88 words. Firmware readback
from the accepted captures remains valid historical evidence; no new flash.

## One guarded STOP capture — only after the arrangement is actually feasible

VM physically disconnected, existing wiring unchanged, Hand released at calibrated
Neutral, wheels initially stationary. Read the schedule once; audible cues remove
continuous terminal monitoring. Missing a cue or action prerequisite means stop,
release/Neutral and preserve evidence, not accelerate the remaining actions.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_policy_retest.py --case stops --active-fixture-confirmed \
  --manifest docs/testing/evidence/B_LITE/software_20261212_02_comm_recovery/final_manifest.json \
  --session docs/testing/evidence/B_LITE/hardware/comm_recovery_retest
```

The flag records the physical arrangement; it does not generate feedback or bypass
the actual snapshot gates. Without it, CLI rejects `stops` before any device access.
New unique directory; existing evidence is preserved. Nominal schedule at default
15s recovery window (actual cues can be later by a sampling interval):

| Seconds | Audible cue / action |
|---|---|
| 2 | HARD FAULT: released/Neutral, K0 once within12s, then wait. READY or IDLE without hard fault: **no K0**, wait released/Neutral |
| 17 | PRESS DEAD-MAN NOW, hold calibrated Neutral **at least5s** |
| ≥22 | Only after same-session advancing RX/sequence and fresh nonzero intent proof: FORWARD, keep held; real feedback arrangement sustains both encoders |
| 24 | Only after two same-generation MM_RUNNING samples: **release button, keep FORWARD pose2s**; assistant stops wheels |
| 26 | Stay released, return Neutral; wait |
| 33 | New PRESS at Neutral, hold **at least5s**, independently qualified |
| ≥38 | Verified fresh intent → FORWARD held; sustain real feedback |
| 40 | Only after new-generation MM_RUNNING proof: **return Neutral, keep button held**; assistant stops wheels |
| 42 | Tilt FORWARD again still held for1s; must not resume. Then release/Neutral |
| ~55 | Capture ends, release/Neutral; retain logs/assessment |

No reaction to a momentary RUNNING screen is required for STOP. If START/real
feedback arrives too late for an action gate, helper stops and marks incomplete.
Monitor fault ends this case immediately; it never requests the second trial after
a preempted first trial. Missing/old/wrong-session intent stops before direction.

Independent acceptance, using raw snapshots plus the operator's actual actions:

| Case | Required evidence before/cause/after |
|---|---|
| Physical release | New START + MM_RUNNING → released while pose remains FORWARD → STOP/revoke, authorization/drive/PI/duties0, sampled STBY/CCR0, no earlier Monitor/INVALID/timeout/completion cause |
| Neutral STOP | Separate new START + MM_RUNNING → Neutral while button remains held → same safe revocation; no earlier competing cause |
| No auto-resume | After Neutral STOP, direction returns while held; no additional START/generation/authority; only later release/VALID Neutral/new press can start |

Capture completion is not PASS. `icr_stops`/`stop_ms`/generation help correlate;
physical operator timing/Hand classification is not fully recorded in snapshotv3.
If the cause cannot be separated, keep PARTIAL. Report only bounded logical STOP
timing when sampling permits; VM-OFF proves no powered motor stopping latency.

## Shortest continuation after independent STOP acceptance

Reuse the **same real-feedback arrangement**. Do not repeat four directions.
The following are separate operator-led safety phases, not instructions to reset
anything during this offline tooling task.

| Phase | Combine where independent evidence allows | Gate/limitation |
|---|---|---|
| `loss` | Active Hand unplug → source timeout → held reconnect/calibration → no auto-resume → release/Neutral/new press | Actual active RUNNING at loss cue; absence of Monitor/INVALID preemption; source loss soft recovery needs no K0 |
| `bridge-reset` | One actual Bridge reset during active FORWARD → held no-resume → fresh recovery | Same real-feedback/action gate; report exact UART-connected board, never substitute Hand reset |
| `stm32-reset` | Existing automated single reset saves prestate/timing/readback; held boot/recovery | Can sometimes run solo because CLI performs reset, not operator reaction. Only existing ≤150ms fresh-START/sample-delay guard; if actual completion before440ms is unproven, PARTIAL. This does not validate Hand/Bridge resets |
| Hand reset / INVALID | Still require their own cause and active precondition | An unplug/replug may cover Hand power-reset/held boot only if evidence supports it; do not silently count it as all reset types. INVALID is not equivalent to Neutral or dead-man STOP |

For a separately started `loss` or `bridge-reset` phase, use the STOP command above
with the chosen `--case` and retain `--active-fixture-confirmed`. At default timing:
17s Neutral press, ≥22s verified intent/direction, 24s guarded unplug/reset action;
loss reconnect27s held at Neutral, recovery40s (release/Neutral; K0 only for hard
fault), fresh press50s, verified fresh direction≥55s, then release/Neutral. Total
70s for loss /65s Bridge. The helper contains these cues; do not perform an action
early or react to a fleeting RUNNING snapshot. A recovered link never authorizes
the previous held command.

The separate explicit `stm32-reset` case performs one automatic target reset and
is therefore **not** a read-only command. Do not invoke it in this task; read its
existing reset timing limitations before a separately authorized phase.

Stop on new hard/safety fault, missing active precondition, unsafe output, unexpected
START/auto-resume, unclear action/cause or a failed feedback arrangement. Preserve
raw logs and the original first-fault record; no repeated attempt with the same
precondition failure. Full B2 and powered validation remain blocked until all
mandatory independent VM-OFF safety evidence and powered-entry prerequisites pass.
MOTOR-STARTUP-01 remains OPEN.
