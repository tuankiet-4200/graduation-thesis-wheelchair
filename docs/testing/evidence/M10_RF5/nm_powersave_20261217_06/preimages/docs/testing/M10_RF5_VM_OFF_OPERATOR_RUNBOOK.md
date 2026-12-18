# M10 RF5 — current operator entry point: session05

Use only [the complete numbered session05 runbook](M10_RF5_VM_OFF_RESUME_RUNBOOK.md).
It contains the one necessary fresh RX window, then P0 → C0 → B → A → C1 → C2 →
A fault → C3 → C4 → C5. All boards are already full-identity verified; no build,
flash, reset or firmware readback. Motor VM physically disconnected throughout.

[Console usability closeout](M10_RF5_CONSOLE_USABILITY_CLOSEOUT.md): repetitive
telemetry is suppressed only on stdout; complete raw serial/parsing/heartbeats/
evidence and every safety deadline remain. Wait for READY / VOICE ACK CONFIRMED
before A. Use terminal_status.sh in another terminal for inspection/copy;
never Ctrl+C B for copying. Official B still has no retry/reopening.

Sessions01/02/03/04 and diagnostic04 D1/D2 retain their actual verdicts unchanged.
D2 PASS remains valid historical evidence, but its180s admission freshness has
expired. Do not execute old/consumed diagnostic or campaign wrappers. The current
runbook lists the separate fresh RX05 command; no second RX opening is part of
this shortest proposed sequence. Return evidence if it does not PASS.

The previous entry point/runbook source is preserved in
[evidence preimage](evidence/M10_RF5/console_view_20261217_05/preimages/docs/testing/M10_RF5_VM_OFF_OPERATOR_RUNBOOK.md).
