# M10 RF5 — current operator entry point

17December2026: all three deployed firmware identities are now actual full-readback
PASS. **Do not rebuild, reflash, reset or repeat identity readback.** Sessions01/02 remain ABORT/FAIL; do not reuse its execution markers.

Use [the complete fresh session03 A/B/C instructions](M10_RF5_VM_OFF_RESUME_RUNBOOK.md).
They start from the current deployed state, reuse the7 actual identity files,
require fresh VOICE ACK/current telemetry/UDP STOP and preserve all existing safety
limits, zero-START button phase and one declared F-01 logical START.

[Offline session01 reconstruction](M10_RF5_VM_OFF_ABORT_REVIEW.md) distinguishes the
original first-cause ABORT from subsequent guard failures and records why the
original operator-labelled reason cannot uniquely identify its trigger.

The previous full runbook is preserved byte-for-byte in
[evidence preimage](evidence/M10_RF5/vmoff_resume_20261217_02/preimages/docs/testing/M10_RF5_VM_OFF_OPERATOR_RUNBOOK.md).
Its historical deployment/C0/session01 commands are not the current execution path.
Motor VM remains physically disconnected; operator-only, no automatic retry.

Latest sequence correction: [session02 review and tested prerequisites](M10_RF5_VM_OFF_SEQUENCE_REVIEW.md). Required order: P0 → C0 → B → A → C1 → C2 → A fault → C3 → C4 → C5.
