# B2 — Targeted Motion Fault Correction

> Subsequent hardware outcome12/12/2026: **targeted FORWARD/VM-OFF Hardware Retest PASS**.
> See [hardware closeout](B2_ICR_MOTION_FAULT_HARDWARE_RETEST_CLOSEOUT.md). The software-phase
> NOT FLASHED/RETESTED statements below are historical; original fault attribution remains limited.

12/12/2026. **IMPLEMENTED / HOST-TESTED / TARGET-BUILT; NOT FLASHED / NOT HARDWARE-RETESTED.**
SOFTWARE-ONLY on `develop`, HEAD427a7ea2 unchanged. Existing uncommitted B2 and all
hardware evidence preserved. No board access, flash/reset/VM, B3, stage/commit/push.

## Symptom and confidence

Original VM-OFF32612-byte image was flashed/verified by the operator. Hardware
confirmed initialization/encoder sampling, Hand→Bridge→STM32, K0→READY without
START, FORWARD→Motion START,2 PIs, periodic refresh with1 START and output inhibit.
This is partial hardware verification, not full B2/powered acceptance.

[Forward evidence](evidence/B2_ICR/hardware/stage_a_forward/capture_6kmpzc_5/):
start631432; RUNNING at631596 (+164ms), controls8/refresh8/PI enables2; fault at
631817 (+385ms), controls17/refresh17/starts1, B2_MOTION4/live EXTERNAL_FAULT14,
monitor_trip0. UART56 unchanged/parser0, feedback_valid1 and source traffic continue.
Fault onset is bracketed by snapshots, not measured exactly at385ms. It was already
present before440ms, so **not an expected startup-monitor timeout**.

Confirmed software defect: input speed results are acquired at `now` with age0.
After PI, `io.now()` can be `now+1`; the second `motion_step()` receives this new
clock but stale age0. Motion deliberately requires `speed.age_ms == now-timestamp`.
It raises FEEDBACK7 even though the unchanged sample is otherwise valid and fresh.
Odometry correctly accepts the identical acquisition as DUPLICATE2; neither the
raw duplicate nor forward clock movement alone is an integrity fault.

Host reproduction after17 successful control updates: clock+1ms yields raw
FEEDBACK7/DUPLICATE2, then old adapter B2_MOTION4/EXTERNAL14, controls17, starts1,
no monitor trip,360ms after START. This matches the observed failure pattern and
explains why frozen-time fake HAL tests missed it. The **software root cause is
confirmed**. The original hardware reason was erased, so this cannot uniquely prove
that episode had the same cause; hardware fix validation remains pending.
[Repro log](evidence/B2_ICR/MOTION_FAULT/software_20261212_01/repro_before.txt),
[hardware extract](evidence/B2_ICR/MOTION_FAULT/software_20261212_01/hardware_extract.json).

## Minimal correction

- `icr_motion.c`: at the second evaluation and explicit recovery, recompute only
  observer `age_ms` for the new clock; `fresh` can only remain1 or be downgraded.
  Preserve original timestamp, sample ID, count, status, validity and limits.
  Do not repair a mismatched original proof. Keep both Motion evaluations and
  the final ICR/IRQ output guard; legitimate stale/clock/sequence errors still stop.
- First downstream fault: physically inhibit FIRST, then latch origin/stage/tick,
  evaluation clock, original Motion/Odometry reasons, sample/age metadata,
  Monitor state/reason/status/start/trip and PI reasons BEFORE secondary cleanup.
  Do not call `motion_fault()` over an already faulted Motion; do not keep feeding
  its propagated external fault back into the core and destroying its reason.
- The immutable first record is **first B2 downstream fault since init**. It survives
  further trips, cleanup, STOP and successful K0; only initialization resets it.
  Earlier ICR-only transport recovery does not consume the record. Live state can
  reflect later restrictions; `first_*` retains the cause.
- `icr_motion_hw.[ch]`: publish these fields in frozen snapshot v2
  `0xB2000002`,78 words/312 bytes; ack still written last. Helper/build records/tests
  use the matching version/layout. Explicit historical manifests still decode v1.
- Test fixtures now support real1ms SysTick movement at each unmasked clock-read
  phase, and source heartbeat uses elapsed time instead of an exact modulo tick.
  `tools/verify_b2.py --evidence-dir` keeps new builds out of old evidence namespaces.

No edits to Motion Controller/Odometry/PI/Monitor/encoder/driver cores, protocol,
configuration/pin/timer mappings, gains4/10, cap200permille, startup440ms/no boost,
4s run cap or90° pivot contract. No B1 intent/RF/early-timeout correction.

## Focused verification

Normal + ASan/UBSan PASS:

- New cause/age/duplicate/recovery regression473 checks: +1ms with the same sample
  succeeds, refresh preserves run/PI/Monitor startup, genuine21ms stale data still
  fails, bad first-evaluation metadata and changed duplicate data still fail.
  First Motion/Odometry/PI reasons survive cleanup/secondary fault; Monitor440ms
  cause survives recovery; recovery never starts a run.
- Existing B2 suite13 cases/2764 checks; actual UART/platform20884 VM-OFF and20785
  powered-mock checks. No physical motor/encoder acceptance inferred.
-300 clock-read phases for each VM profile in both normal and sanitized binaries:
 1200 independent fake-HAL interleavings PASS. No false Motion fault/restart.
- Existing Motion10 cases/1100 checks and Monitor16 cases/2600 checks normal and
 sanitized PASS. Helper parser/profile/version/output guards PASS, including explicit
 schema1 historical compatibility. No full historical regression rerun.

[Focused results](evidence/B2_ICR/MOTION_FAULT/software_20261212_01/focused_final_cleanup.json).
The original expected bug repro and intermediate successful builds are retained;
selected final builds include the final cleanup-order fix and original PI causes.

## Target builds and identities

STM32CubeIDE2.2.0; GNU Tools for STM32 14.3.rel1/gcc14.3.1. Both existing affected
profiles built in new isolated workspaces,0 warnings. No ESP/B1 profile rebuild.

| Profile | BIN bytes | Full SHA256 |
|---|---:|---|
| ICR_Motion_VMOff | 33228 | `489e70fc1ff6a1cf8729fe9fac43064ee1dd70527d52e33c58dd1f2e917168de` |
| ICR_Motion_Powered | 33396 | `eac46560c94985f87038b4c0cd8642f3e40442d6e34ee5d48cb928105e883799` |

[Manifest/ELF/BIN/map paths and commands](evidence/B2_ICR/MOTION_FAULT/software_20261212_01/final_manifest.json).
Selected artifact directories under the correction session:
`vmoff_3_md9cps/artifacts`, `powered_2bytmku6/artifacts`. Not flashed.
Hand/Bridge retained artifacts and all original B2 builds/captures remain intact.

## Handoff, evidence and Git

[One FORWARD VM-OFF runbook](B2_ICR_MOTION_FAULT_RETEST_RUNBOOK.md) explicitly selects
the correction manifest, verifies full hashes/flash/readback in the future operator
phase, obtains a healthy first_valid0 baseline, then performs one fresh FORWARD
cycle. With zero encoder feedback and no earlier legitimate fault, expect Monitor
startup failure not earlier than440ms, first_origin8/stage4/reason1. Any earlier
Motion fault must return original first_* diagnostics, not be relabeled startup.
No powered testing or broader reset campaign in this retest.

1125 original B2 evidence files, including baseline/recovery/ESP readback failures
and successes, and28 reused core files are SHA-preserved. New session holds before/
after inputs, old repro, focused logs, intermediate/final artifacts, source delta,
manifest and integrity receipt. Original strict software checkers describe their
old frozen source/HEAD context; they are not rewritten to accept this correction.
Use the new correction checker for current hashes and preservation.

Git remains `develop`/427a7ea2, index empty; uncommitted B2 + targeted correction only.
Original hardware failure remains recorded. MOTOR-STARTUP-01 and unrelated B1 issues,
missing active reset-safety evidence, powered integration and exact physical stopping
latency remain OPEN. No hardware-fix claim or B2 PASS.

Next single step: operator runs **one corrected FORWARD VM-OFF case** using the
new runbook and returns evidence for offline closeout. Stop software work here.
