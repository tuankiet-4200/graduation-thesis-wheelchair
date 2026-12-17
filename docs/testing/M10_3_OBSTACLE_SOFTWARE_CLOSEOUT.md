**Local checkpoint:** `bdb5903bc855f8f55eade0d1c29a154e88c2d406`,
SOFTWARE-VERIFIED / PENDING PHYSICAL SENSOR VERIFICATION. Physical work remains
DEFERRED because modules are unavailable. No obstacle implementation changes after
checkpoint. Subsequent system work uses exact RF4 deployed-source inputs and is
tracked separately in [the system matrix](M10_SYSTEM_VERIFICATION_MATRIX.md).

# M10.3 software candidate closeout —17December2026

**SOFTWARE-VERIFIED / PENDING PHYSICAL SENSOR VERIFICATION.**
Reviewed against base58669631916e8823651fe96f563121804d02f39d for the approved
dedicated local M10.3 checkpoint. Both physical modules are currently unavailable:
wiring/electrical, real acquisition, physical obstacle STOP and target build/
deployment are DEFERRED. This is not deployed obstacle protection. Continue
independent mandatory M10 arbitration/fault verification. No new obstacle code
changes, firmware build, hardware access, flash, reset or push.
[Checkpoint review](evidence/M10_3_OBSTACLE/checkpoint_20261217_01/review.json).

The [current integration plan](M10_OBSTACLE_INTEGRATION_PLAN.md) is the authoritative
candidate behavior, wiring prerequisites, budget review and consolidated bring-up
plan. It replaces the prior conservative preparation with the user's explicitly
approved directional/degraded demonstration policy. Historical raw verdicts and
successful unloaded-wheel scopes are not reclassified.

## Changes

- New scheduled register acquisition, pinned tuning/license/provenance, HAL I2C
  driver dependency and bounded adapter. Both XSHUTs/startup/default-address
  isolation, assigned identities, SPADs, tuning and calibrations are implemented.
- ObstacleMonitor Revision3 directional availability policy; SensorMeasurement
  unchanged. FAIL_CLOSED remains default, DEMO_DEGRADED must be selected explicitly.
- Conditional hooks in actual ICR UART admission, B2 restriction and final PWM
  decision. Shared policy for HAND/VOICE, no source/protocol rewrite or authority
  grant by sensors. Explicit maintenance API requires actual qualified safe-off.
- Separate native health report and PA5 warning heartbeat. No frozen PC Voice
  source or binary UART changes. Warning visibility/timing still needs hardware
  verification.
- Source-only isolated VM-OFF preparation helper, tested before any future build.
  Old .cproject profiles and deployment artifacts remain intact.

## New verification results

Every executable below was freshly compiled for the host, not a cached firmware
or cached native execution. ASan/UBSan variants passed separately. Builds were
performed only for host tests. SDK validation emits no object/ELF.

| Check | Result / provenance |
|---|---|
| Scheduled acquisition |18172 checks per normal/sanitized run; fake bus/register model |
| Central owner |5 cases /3976 checks per mode; actual ICR/HAND V2/VOICE/B2/Motion/Monitor/PI, modeled IO |
| Actual UART/HAL-adapter/PWM paths | Front/rear scenarios × VM=0/1 host profiles × normal/sanitized =8 executions;59295/58781/53404/52962 checks per corresponding profile/scenario |
| Revised monitor |22 groups /631 checks per mode; changed expectations match approved direction-only policy. Historical Rev2.2 results remain untouched |
| SensorMeasurement |14 groups /539 checks per mode; unchanged source |
| Existing B-Lite/B2/HAND V2 |13/13/11/6 core/cap-fault cases per mode;19 HAND V2 UART cases ×2 profiles ×normal/sanitized =76 executions |
| Protocol/observation | Existing normal/sanitized parser/CRC/framing/observation suites PASS |
| SDK/configuration preparation |4 Python tests PASS, including real SDK header syntax and source-only isolated VM-OFF preparation; no target link or device execution |

Receipts: [final candidate tests](evidence/M10_3_OBSTACLE/software_20261217_01/regression_03/results.json),
[revised monitor](evidence/M10_3_OBSTACLE/software_20261217_01/regression_02/results.json),
[existing suites](evidence/M10_3_OBSTACLE/software_20261217_01/regression_01/results.json).
The first preparation pass recorded two test-harness failures (unfiltered XML
metadata nodes and omitted pre-existing M6 vendor include path); both were fixed
and the later four-test result passed. Its FAIL receipt is retained, not overwritten.
Latest targeted rerun covers explicit re-enumeration API additions; unchanged
legacy branches/common engines were already freshly verified in regression_01.

The old M8 isolation script also referenced an obsolete c1a/23-profile baseline.
Its current-source check now pins the reviewed M10 base, verifies all27 retained
profiles/.ioc unchanged and checks pure core dependencies; PASS. Historical test
receipts remain unchanged.

No physical sensor data, measured execution time, electrical acceptance, stopping
threshold or ground-motion/turn accuracy is inferred from these tests. The model
uses fixture distances and synthesized range status. Driver's reference sequence
and valid-status mapping need actual sensor bring-up. Full ST sigma/DMax and
cover-window calibration are outside the minimal candidate.

## Remaining gates

Confirm real module/board circuitry, pin loads, rails/pull-ups/XSHUT and mounting;
choose reviewed physical thresholds/freshness/IO mode; review source and approve
one target build/deployment separately. Then one bounded VM-OFF sensor + central
integration session, review, and only missing obstacle-stop/ground measurements
under separate powered approval. Do not repeat accepted direction trials or tune
VAD/PI/transport to improve old campaign labels. Degraded operation, allowed pivots
without full swept-area protection and unchanged system reliability limitations
must be visible in the thesis/demo and final acceptance matrix.
