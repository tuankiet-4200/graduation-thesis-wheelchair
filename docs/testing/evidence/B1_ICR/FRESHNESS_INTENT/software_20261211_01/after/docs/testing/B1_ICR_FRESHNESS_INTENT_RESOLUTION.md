# B1 ICR freshness & Hand intent — software closeout, 11/12/2026

**IMPLEMENTED / HOST TESTED / BUILT. NOT FLASHED / NOT HARDWARE VERIFIED.**
SOFTWARE-ONLY on `develop`. No board/USB/serial/ST-LINK access, flash/reset,
operator hardware action, Motion/B2 integration, stage/commit/push. Previous B1
hardware verdict remains FAIL/BLOCKED until a separate retest passes.

1. Confirmed defects and limits of the hardware conclusion

Focused paths read: existing hardware session03 verification/raw snapshots/raw
Hand/Bridge consoles; shared ICR codec/runtime/publisher; GPIO27/debounce/session
path; typed classifier mailbox and real classifier filter/dwell; existing RF
interruption behavior. No repository-wide audit or new RF investigation.

| Finding | Certainty |
|---|---|
|Runtime rejected VALID0 before updating sequence/last_rx/beacon|CONFIRMED SOURCE. Gesture validity and source liveness were coupled; new current-session reports could keep arriving while the old valid beacon expired|
|Idle INVALID stream can latch LINK_TIMEOUT despite fresh20ms reports|REPRODUCED HOST against frozen before-source: fault1/accepted1 after180ms|
|A qualified Neutral intent was destroyed by the next ordinary AMBIGUOUS/dwell input|REPRODUCED HOST: Neutral press creates intent1/active1, next invalidated classifier state gives active0/STOP1 before its first direction|
|Stable released Neutral followed by fresh press cannot create intent at all|NOT CONFIRMED. The old host source does create intent1 in that case; no separate GPIO/debounce algorithm defect established|
|Exact reason hardware session03 never STARTed or qualified intent was absent|UNRESOLVED. Raw GPIO27/edge trace was unavailable; FAULT suppression and classifier invalidity are consistent with the captures, not proof of the electrical/operator sequence|

Hardware episode2 retained last_rx7584335/beacon7584280, first fault observation
7584530: receive195ms, beacon250ms. The earlier eligible expiry was beacon+160
at7584440. This confirms the relevant deadline condition at observation, not the
exact latch instruction tick. Episode1 first observation follows both deadlines.
Both correlate with AMBIGUOUS/VALID0, while source reception continues; no Bridge
FIRST_FAULT proves an RF origin. New software tests reproduce the source-policy
problem, not the original physical button/driver episode. No GPIO/operator blame.
Frozen evidence references/hashes and raw read summaries are in investigation.json
and raw_evidence_read.json under the new namespace.

2. Actual correction / files

Six production files changed relative to this task's before snapshot:

- `firmware/common/icr/icr.c`: admit schema-valid current-session increasing-seq
  reports with fresh echoed beacon before separating liveness from eligibility.
  INVALID cannot authorize or qualify release/K0; RUNNING is revoked immediately.
  Keep a never-started pending token only when its identity remains consistent.
- `firmware/common/icr/icr.h`: explicit fresh calibrated-transition input and
  Hand qualification reason diagnostics. No wire layout/flags/commands changed.
- Hand `hand_control_input.[ch]`: typed `transitioning` metadata only for fresh,
  calibrated/mapping-verified AMBIGUOUS dwell/border; legacy ready eligibility
  unchanged. Sensor/calibration/mapping loss never becomes this transition.
- Hand `main/app_icr.c`: feed actual raw GPIO27 and transition metadata; preserve
  RF interruption revoke behavior; one static diagnostic mailbox for existing log.
- Hand `mpu6050_idf.c`: append raw/debounced/reason/qualification/intent/age to the
  existing gesture log. No extra diagnostic-only firmware/task or owner logging.
  Logger reads a value copy; age uses logger time after the mailbox read.

No classifier threshold/filter/dwell, GPIO/UART/channel/peer/clock, motor/PI/encoder,
STM32 HAL adapter or RF adapter source changed. Documentation, focused tests and
`tools/verify_icr_freshness_intent.py` accompany these changes.

3. Freshness and intent semantics

VALID0 means gesture ineligible, not malformed protocol. It can prove the Hand
publisher/link is alive only after schema/CRC, tuple, source, increasing sequence,
and beacon<=120ms checks. It does not refresh a cached movement: any RUNNING
intent is revoked, session changes, and old-session direction cannot resume.
While idle, fresh invalid reports remove release/Neutral eligibility without a
spurious communication fault. Recovery still needs fresh valid disabled Neutral,
local K0 if faulted, a renewed session and a new qualified Hand action.

The160ms bound is retained to prove echoed STM32-origin freshness and limit stale/
delayed publication without synchronized clocks. Admission remains beacon<=120ms;
VALID movement sample age<=40ms. Source expiry remains the earlier of admitted
receive+200ms or echoed beacon+160ms. Fixed/stale beacon, duplicate sequence or old
session cannot keep the source alive. Expiry runs before admission, so a new
arriving packet cannot revive an already expired session. INVALID may update
liveness but cannot extend existing motion authority: motion was revoked first.
The original conservative valid movement sample-age bound is preserved.

Hand press must still follow a newly observed stable release and valid Neutral.
A qualified Neutral press which has **never requested its first direction** may
wait through fresh calibrated AMBIGUOUS/filter/dwell while still held. These
reports carry VALID0, command0, no ENABLE/PRESS; there is no previous motion to
resume. A later fresh eligible sample requests the first direction with that
pending intent. Once a direction was requested, AMBIGUOUS/INVALID revokes and
requires release/Neutral/new press. Stale sample, severe invalid sensor state,
release, fault/session change or RF hold also revoke the pending intent. No
threshold relaxation or timed grant/recovery framework was introduced.

Diagnostics append `btn[ok/raw/db/why/q/intent/age]` to the existing gesture line.
raw1=released/HIGH,0=pressed/LOW; db0=need release,1=released,2=held. Why codes and
expected Neutral press states are documented in the retest runbook. The single
static queue is latest-value/zero-wait; it cannot authorize, renew freshness or
change source state. Logger runs in the existing IMU task, not the RF owner or
Wi-Fi callback. The500ms/transition console cadence is not a complete edge trace.

4. Focused host verification

Final record: `host_eb3mc9a7/verification.json`. All **normal and ASan/UBSan PASS**.

| Suite | Result |
|---|---|
|ICR core|15 groups /37674 checks:120s valid Neutral,120s INVALID, strict stale/duplicate/session rejection, real source silence, invalid RUNNING defense, K0, independent direction/STOP/new-press cycles and pending ambiguity/stale sample|
|Actual STM32 adapter, fake HAL|2441 checks: bounded UART/parser/fault/recovery/inhibit path and local K0|
|Actual RF adapter, fake SDK|Existing19 cases PASS unchanged: late/missing callback, wrong ownership/FIFO, MAC/API errors, recovery and sustained loss|
|Actual Bridge entry, fake UART/RF|Existing21 cases PASS: fault branches, STOP/session fence, interruption recovery and missing callback hold|
|Actual Hand entry + real classifier/capture + real STM32 core, fake GPIO/wire|10 cases PASS: four independent physical-angle fixtures with unchanged12°/6°/120ms config and actual filter/dwell, qualified pending intent to START, invalid after RUNNING to STOP, new press to START again, permanently ambiguous idle plus5 existing RF scenarios|
|Typed Hand input / legacy Hand policy/RF|Normal/sanitized PASS; legacy eligibility behavior preserved; no unrelated historical suites|

The4 real-classifier cases each observe pending intent without START during
initial dwell, then START; invalid after RUNNING stops, a new release/Neutral/press
permits the second START, then physical release STOP. Synthetic calibration is
preset for these angle fixtures; this is not physical calibration verification.
Old-source failures are intentionally retained in baseline/verification.json
(expected exits0,1,1), not counted as final failures. Development harness failures
(outdated INVALID rejection expectation, missing fake queue header) and initial
passing records are preserved; the selected final suites pass. Existing sandbox
sanitizer setting detect_leaks=0 retained; address/undefined checks active.

Legacy STM32 exclusion preprocessed byte-identical; RF source SHA256 unchanged.
Classifier/config/profile hashes unchanged. GPIO27 active-low/pullup, STM32F407VETx
and installed ESP-IDF5.4.1 APIs were checked against actual project/SDK builds.
No physical safety or hardware B1 PASS inferred from these tests.

5. Builds / selected firmware identities

Hand, Bridge and STM32 built successfully in fresh isolated directories. Shared
ICR component changed: Hand/STM32 behavior changes; Bridge forwarding/RF behavior
is unchanged but its shared-component build dependency was rebuilt for the final
artifact set. Old artifacts/evidence were not overwritten. No compiler errors or
warnings; each ESP build retains two existing SDK Kconfig visible-if warnings;
STM32 build has0 warnings. Legacy/motor runtime and PWM-start symbols absent.

| Selected firmware | App BIN bytes | SHA256 |
|---|---:|---|
|hand, `hand_cqjos47a`|770640|`3ff16a3d69d0b189a26249bd222a1cf819e0398cf858f62466ea90b467034278`|
|bridge, `bridge_zrem02f3`|757920|`e15050e386c2af20659dbf2050f3e9aa87974c7b1f8d65f5cb9445d476409d39`|
|stm32, `stm32_hihtv746`|9872|`3350b11a94ee4c5fc87459e479d9f26ce9c00822013ac7bd141ca0120494bf0f`|

hand ELF: `3904812a458ace70d7226ccaa1c176230d4d1ae86015341c45a3dfd8e1530b2e`.
bridge ELF: `b1ea8ff4ed3306b7daf7fbeed01769154b268bc7e177901893c1586cc95212d3`.
stm32 ELF: `aff0d5377829fbfff4896f6625ff50ee62098d4a0676738ce72584cc3df63d74`.

ESP full sdkconfig hashes remain Hand
`473a761e023a8d5dce263f2f8ee3e06161e2157eebba8867827e2db27f534638` and Bridge
`5e6b8b410a218e56ed8477797407358020dfc73e72dd05cbc37253290a0a797c`.
STM32 uses the unchanged CubeIDE `ICR_Communication` profile, copied source/HAL/
linker inputs and isolated workspace. Motor output remains permanently inhibited.
An intermediate Hand build is retained but not selected; the final one samples
log age after its synchronized read. Select only the three rows above via manifest.

6. Evidence / Git / retest preparation

Namespace: `docs/testing/evidence/B1_ICR/FRESHNESS_INTENT/software_20261211_01/`.
[Final manifest](evidence/B1_ICR/FRESHNESS_INTENT/software_20261211_01/final_manifest.json)
contains exact selected images/configs, all command argv/exit/log hashes, snapshots,
task delta, baseline reproductions and preservation check.11218 historical files
(including all previous B1 hardware/software and M9 archive) preserved by hashes.
Task delta compares against this task's before snapshot, not dirty Git HEAD.
Branch `develop`, HEAD `277d4c2808ea805b6dc410d36273b3fb15e14f79`; index empty,
pre-existing workspace modifications preserved. No stage/commit/push.
Only current documentation/status and scoped code/tests/tool are updated.

[Short separate hardware runbook](B1_ICR_FRESHNESS_INTENT_RETEST_RUNBOOK.md):
verify the final firmware set; baseline/calibration and K0 only if faulted; inspect
raw/debounced/qualification/intent at Neutral; then test each direction with a
new release/Neutral/press cycle; release/Neutral STOP; genuine timeout/reset/
reconnect/held-at-boot and no-auto-resume. Never a continuous sweep through
unverified gesture regions under one intent. B1 remains VM-OFF/inhibited.
No hardware action or operator request in this software task. Recheck closeout:

```sh
python3 tools/verify_icr_freshness_intent.py --check
```

7. Exactly one next step

**Perform one separate HARDWARE-ONLY B1 retest using the final firmware set and
new runbook.** This software phase is complete and stops here; no B2/Motion work.
