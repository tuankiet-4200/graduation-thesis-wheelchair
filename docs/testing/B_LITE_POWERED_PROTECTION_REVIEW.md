# Existing-source first FORWARD — conditional operator admission

13December2026. The operator explicitly directs keeping the existing LM2596 and
3A fuse, accepting the current configuration and proceeding. The review records
that decision for **one secured, wheels-off-ground, unloaded first-forward trial**.
It is not a fabricated electrical measurement, protection-certification PASS or
approval for all future project operations.

| Gate | Recorded decision | What remains unverified |
|---|---|---|
| fuse_type_rating_location_reviewed | Reviewed/operator-accepted for this trial;3A near battery positive reported | Type, DC interruption rating, time curve, wire/driver coordination |
| source_current_limit_reviewed | Reviewed/operator-accepted for this trial; existing LM2596 nominal3A retained | Actual output-current limit, response and motor-safe protective coordination |

The boolean fields mean completed review/operator acceptance in this record, not
that the missing characteristics were tested. `approval` explicitly retains both
verification flags false and actual current limit null. Do not subsequently cite
this document as measured3A limiting or fuse certification. Previous pending
records are preserved in the review's `before/` directory.

The referenced new baseline `baseline-vm-off_00kttptk` has63 snapshots,2078ms final
same-session READY, fault0, recoveries1, sequence110 and all output/START fields0.
Its manifest, full STM32 profile2 readback and raw dumps match. Hand Mount V2
readback/Neutral/button/logical4/4 PASS remain accepted. Physical measurements and
fixture/cutoff checks are operator-reported, not new observations by Codex.

Offline `verify-preflight` passes current candidate/Hand evidence/baseline hashes
and all recorded review attestations. No runtime protection, firmware source,
build artifact or protocol was changed. No new hardware test/build/reset/reflash
was executed. Full B2, ground/loaded acceptance and MOTOR-STARTUP-01 remain OPEN.

## Operator — exactly one first powered FORWARD

Keep the existing secured chassis with both wheels/lead clearance, no occupant,
Hand released at the verified Neutral, and the free hand at physical VM cutoff.
Start with VM physically OFF and logic power unchanged. Follow the
[continuous recovery/VM ON procedure](B_LITE_FIRST_FORWARD_COMM_REVIEW.md#exactly-one-next-operator-sequence).
The current no-source hard state permits one manual Bridge EN before the command.
K0 is cued only during live VM-OFF recovery. Only enable VM at the in-capture cue,
then press Enter while Hand is still released. Any idle twitch means cut and stop.
No extra Hand/calibration/separate-baseline or temporary-source campaign.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b_lite_powered_bench.py first-forward --vm-off-confirmed \
  --preflight docs/testing/evidence/B_LITE/hardware/powered_bench/preflight_20261213_01.json \
  --manifest docs/testing/evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/final_manifest.json \
  --session docs/testing/evidence/B_LITE/hardware/powered_bench
```

Follow WAIT → PRESS Neutral → verified fresh intent → FORWARD (lower fingertips).
Windows are30/30/15s after the live VM-OFF/VM ON transition; no absolute gesture
timeline or modified target timeout. Do not launch with VM already ON.
The helper records coherent actual START/targets and encoder/Monitor proof when
available, then cues RELEASE/CUT. Independently release/cut after about1s of actual
wheel rotation even if the host is silent, earlier on abnormality. It never
physically switches power. No need to react to a RUNNING snapshot within440ms.

Cut for wrong direction, stalled/struggling wheel, unusual sound/heating/smell,
fixture/wire movement or a fault. Keep VM OFF after the pulse, Hand released and
Neutral; preserve evidence/latched first fault. No K0 or immediate retry. Return
the printed result/raw directory plus actual observed wheel directions/cutoff.
This conditional admission is not a powered test PASS; the outcome needs review.

[Review/baseline verification/preservation records](evidence/B_LITE/powered_protection_review_20261213_01/).
