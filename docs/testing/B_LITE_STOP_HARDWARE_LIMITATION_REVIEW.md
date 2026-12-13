# B-Lite STOP hardware limitation — 12 December 2026

Four-direction logical mapping remains **Hardware PASS 4/4, VM-OFF**. Independent
release STOP remains **PARTIAL / Monitor-preempted**; the second Neutral STOP cycle
was **NOT EXERCISED** in either STOP attempt. Full B2/powered acceptance remains
blocked. This is a test-precondition limitation, not proof of a STOP firmware defect.

## Saved evidence verification

Offline verifier/result:
[verify_saved.py](evidence/B_LITE/stop_test_review_20261212_01/verify_saved.py),
[saved_verification.json](evidence/B_LITE/stop_test_review_20261212_01/saved_verification.json).
All capture/operator manifest file hashes and command-log hashes verified; every
saved snapshot independently matched an ordered raw CLI dump and passed the
VM-OFF output invariants. Readbacks in all four captures match the current
[comm_recovery manifest](evidence/B_LITE/software_20261212_02_comm_recovery/final_manifest.json):
STM32 33984 bytes, SHA256
`1cb0ccaf792c4ee4208e58b04e4a858d42d173be9fdf0001e39725b74bb98e24`.
Wire3/snapshotv3, firmware, configurations and historical evidence are unchanged.

| STOP capture | Snapshots / target span | Actual START → monitor trip | Result |
|---|---|---|---|
| `stops_e20qhq9u/capture_pn7hwwyg` | 219 / 28951 ms | 4400229 → 4400670, 441 ms | STARTUP_FAILURE; ICR MOTION4 / backend MONITOR8 |
| `stops_0dsigyy2/capture_048oyc_j` | 217 / 28917 ms | 4569725 → 4570165, 440 ms | Same |

Both have a new START/generation, three sampled FORWARD authorized/drive-permit
states, followed by Monitor fault and sampled safe inhibition. `icr_stops` stays
87 and `stop_ms` stays0. No release-driven or Neutral-driven STOP transition was
recorded before the trip. This does not prove that the operator never released;
the sampled evidence cannot assign physical input timing/cause. UART/parser/
overflow error deltas are0 in both; RX advances84231/84133 bytes respectively.
No new communication investigation is justified by these captures.

First attempt: press cue4395726, direction cue4397724, first sampled intent1 at
4398391 — 667 ms **after** the direction cue. Second: first intent4567190,
direction4568286, only1096 ms apart. The old helper did not verify intent and
allowed only2s nominal Neutral press preparation. Changing cue timing is justified;
it cannot eliminate the independent440ms feedback requirement.

Neither attempt reached `press2`/Neutral STOP/no-resume cues. Preserve the original
first-fault record: it predates these generations and is not each trial's cause.
Use current `start_ms`, `monitor_trip_ms`, state/reason and generation instead.

## Direction acceptance retained

| Direction | Independent saved capture | New authorized target observations, right / left |
|---|---|---|
| FORWARD | `forward_l5g5wvls/capture_3k8wp3hg` | 4 snapshots, +30 / +30 RPM |
| BACKWARD | `hand-functional_50hszki2/capture_3tuw5mdg` | 3 snapshots, −30 / −30 RPM |
| LEFT | same combined capture | 3 snapshots, +30 / −30 RPM |
| RIGHT | same combined capture | 3 snapshots, −30 / +30 RPM |

These prove logical mapping/new START, not sustained rotation, physical stopping,
active reset safety or powered acceptance. No mapping repetition is requested.

## Existing host coverage, independently verified

The comm_recovery [test record](evidence/B_LITE/software_20261212_02_comm_recovery/tests/verification.json)
is PASS; all85 recorded source hashes (including test inputs) and all seven log
hashes still match. Early failed attempts00/01 remain preserved; successful02..06
are the final results. No unchanged firmware suite was rerun for this tooling task.

| Requirement | Current host evidence | Hardware status in reviewed captures |
|---|---|---|
| Dead-man release | `tests/icr_lite/test_lite.c`: four fresh cycles/release; `tests/icr_motion/test_motion.c`: synchronous disable | PARTIAL, Monitor preempted both STOP attempts |
| Neutral STOP/no held resume | Lite core four-direction case, fresh release/press only | Second STOP cycle NOT EXERCISED |
| INVALID revoke/no auto-resume | Lite core and B2 backend synchronous revoke | Not independently established by these captures |
| Source timeout/reconnect | Lite core original deadline/comm hold/held reconnect; actual B2 platform `timeout` | Active loss not established here |
| Hand/Bridge/STM32 reset | Lite core three peer resets + stale cache rejection; actual platform peer revoke/safe boot | Active physical reset gates remain OPEN |
| Immediate output inhibition | Actual B2 adapter/platform fake GPIO/TIM and backend off-callback assertions | VM-OFF sampled STBY/CCR invariant PASS; not physical motor-stop latency |

Normal + ASan/UBSan final evidence includes Lite13 cases/5328 checks per mode;
actual Hand3/Bridge7 scenarios per mode; B2 platform14 scenarios ×2 profiles per
mode; backend13 cases/2764 checks per mode, plus relevant retained ICR/B2 suites.
Host-generated encoder samples/fake peripherals are **software evidence only**.

## Small tooling correction

`tools/b2_policy_retest.py` now keeps Neutral press preparation at least5 actual
host seconds. Before every direction cue it requires a nonzero STM32 intent,
READY/no authority/STOP command, no comm hold, same session, advancing sequence
and RX after the released press gate, and unchanged START count. The proof snapshot
is saved with the cue. Missing proof stops before movement instructions; K0 is
never used to invent qualification.

`stops` now requires `--active-fixture-confirmed`, just like active loss/Bridge
reset. It separates physical release from a later Neutral STOP using independent
release/Neutral/press cycles, each5s minimum; action cues require two consecutive
same-generation MM_RUNNING snapshots. A new startup trip ends the case immediately,
without another STOP attempt. START bell is advisory; no automatic hardware PASS.
Recovery fresh-press cues also use the5s/intent gate. Combined mapping (if needed
for another reason) is now114s; already accepted mapping is not scheduled again.

Focused tooling regression: **46/46 PASS**, including preparation/intent/session/
sequence guards, blocked solo STOP, real-feedback action gates, independent cycles,
preemption termination, existing flash/readback and reset authorization guards.
[Final log](evidence/B_LITE/stop_test_review_20261212_01/tool_tests_final_verified.txt).
The earlier45-test PASS is retained; the final46-test suite additionally verifies
failure-evidence preservation when fresh intent is absent. Resume verified the
unchanged helper/test files precede this final log; no firmware suite repetition
or additional hardware capture was needed.
No firmware changes/build/flash/reset/device access occurred.

## Practical decision

The current lone operator/zero-feedback arrangement cannot independently close
these active gates reliably. A feedback arrangement must produce **real movement
of both actual encoder-equipped wheels/shafts** after START, then sustain it until
the test action. If no existing mechanical arrangement frees the operator's hands,
an assistant is necessary; adding an assistant alone is not proof of feasibility.

Source requires200ms exact stationary feedback before START (`motion_arm` and B2
start gate). Pre-spinning is therefore not a solution. Monitor then requires both
wheels' normalized forward speed≥5RPM, maintained60ms with≥6 directed counts before
440ms; confirmed wheels must subsequently avoid sustained speed<2RPM and pair
mismatch/wrong direction. Equal-target pair mismatch>8RPM for300ms after the1s
grace also trips; this is a pair comparison, not a ±8RPM target-tracking rule.
Firmware timestamps/nominal encoder scaling determine acceptance, not an estimate
from the operator. Bounded run is4s; STOP settling timeout remains1s.

A helper/assistant must coordinate actual mechanical movement with START without
requiring the Hand operator to watch a RUNNING screen or release within440ms.
No such fixture/coordination has been demonstrated with the saved evidence. If the
drivetrain cannot safely be back-driven, or the stationary→startup transition
cannot be met, active VM-OFF acceptance stays BLOCKED; do not repeat the same trial,
energize VM to obtain feedback, add synthetic counts or weaken protections.

**One next action:** keep VM disconnected and arrange one assistant to handle both
real encoder wheels (or an already available legitimate mechanical arrangement),
then establish feasibility of the above stationary/startup/sustain/stop conditions
before starting the guarded [continuation runbook](B_LITE_STOP_SAFETY_CONTINUATION_RUNBOOK.md).
No new capture/reset is requested now. MOTOR-STARTUP-01 and mandatory VM-OFF/powered
gates remain OPEN. Git stays develop; no stage/commit/push.
