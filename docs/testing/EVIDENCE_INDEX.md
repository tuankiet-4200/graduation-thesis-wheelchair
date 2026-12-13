# Evidence index

**Latest M9.1 local checkpoint:** physical Hand motion4/4 and scoped Dead-man STOP
Hardware PASS; failed/partial campaigns remain unchanged. [Current milestone](B_LITE_M9_1_FOUR_DIRECTION_MOTION_CLOSEOUT.md),
[STOP closeout/addendum](B_LITE_DEADMAN_STOP_HARDWARE_CLOSEOUT.md),
[checkpoint/archive restoration](M9_1_HAND_BENCH_CHECKPOINT.md), and
[current campaign supplement](evidence/M9_1_CHECKPOINT/session_20261213_01/campaign_index.json).
The original machine-readable index below is retained as a historical snapshot;
the checkpoint supplement covers later campaigns without rewriting their results.
No ground/standalone/full B2/MOTOR-STARTUP-01 PASS; active loss remains deferred.

[Machine-readable campaign index](EVIDENCE_INDEX.json) records milestone/case,
available recorded timestamps, firmware identities, outcome, original storage
location and manifest SHA256. Missing experimental timestamps/results remain
explicitly unknown; filesystem mtime is not substituted for experimental time.
Reports below define the precise scope of each result. No historical record was
rewritten, moved or removed; M1–M8 payload is included in the preservation check.

| Milestone/campaign | Source of result and evidence |
|---|---|
| M1–M5 protocol/Hand/communication | Historical milestone records in [PROJECT_STATUS](../../PROJECT_STATUS.md), archived manifests in the JSON index; original paths retained |
| M6 motor/encoder | [Dual hardware closeout](M6_4C_DUAL_MOTOR_ENCODER_POWERED.md), linked original bench campaigns |
| M7 speed/PI/Motion/Monitor | [Calibration audit](M7_1_FINAL_AUDIT.md), [PI final](M7_2D_FINAL_VALIDATION.md), [Motion final](M7_3F_FINAL_VERIFICATION.md), [Monitor closeout](M7_4_MOTION_MONITOR_CLOSEOUT.md) |
| M8 software cores | [Software closeout](M8_SOFTWARE_FIRST_CLOSEOUT.md) |
| B1 ICR | [Conditional decision](B1_ICR_CONDITIONAL_ACCEPTANCE.md), [archive/restore scope](B1_ICR_EVIDENCE_ARCHIVE.md); original FAILs retained |
| B2 Motion correction | [Targeted hardware PASS scope](B2_ICR_MOTION_FAULT_HARDWARE_RETEST_CLOSEOUT.md) |
| B2 communication/Policy C | [Closed Attempt1/policy review](B2_ICR_COMM_DIAGNOSTIC_CLOSEOUT_POLICY_REVIEW.md), [software candidate](B2_ICR_COMM_POLICY_SOFTWARE_CLOSEOUT.md) |
| B2 ORE | [Software](B2_ICR_ORE_RECOVERY_SOFTWARE_CLOSEOUT.md), [limited hardware storm result](B2_ICR_ORE_RECOVERY_HARDWARE_CLOSEOUT.md), [old bootstrap review](B2_ICR_POST_ORE_BOOTSTRAP_REVIEW.md); RX baseline blocked, old diagnostic next actions canceled by pivot |
| B-Lite | [Software closeout](B_LITE_SOFTWARE_CLOSEOUT.md), [new manifest](evidence/B_LITE/software_20261212_01/final_manifest.json), [operator runbook](B_LITE_HARDWARE_RUNBOOK.md); NOT hardware-verified |
| B-Lite communication recovery | [Current closeout](B_LITE_COMM_RECOVERY_CLOSEOUT.md), [new STM32/retained ESP manifest](evidence/B_LITE/software_20261212_02_comm_recovery/final_manifest.json), [combined operator runbook](B_LITE_COMM_RECOVERY_RETEST_RUNBOOK.md); new policy NOT hardware-verified, old communication baseline limited PASS |

[Retention policy](EVIDENCE_RETENTION.md) defines Git versus local payload and backup
requirements. [Hygiene report](B_LITE_REPOSITORY_HYGIENE.md) lists before/after counts
and preservation proof. Candidate images/readbacks remain at manifest paths; a Git
clone without local payload is insufficient to verify/restore those images.
