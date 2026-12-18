**Superseded18December: use [one-terminal independent-phase runbook](M10_RF5_SIMPLE_VM_OFF_RUNBOOK.md). Do not execute this historical combined/diagnostic workflow or retry sessions01–07.**

# M10 RF5 — current operator entry point: remaining-only session07

Use [the complete remaining-only session07 runbook](M10_RF5_VM_OFF_REMAINING_RUNBOOK.md).
[Session06 closeout](M10_RF5_SESSION06_CLOSEOUT.md) retains scoped PASS for C1,
mic/Forward pending-pause and negative single/double/hold, preserving its ABORT.
Do not repeat those acceptance cases. Fresh admission and coordinated pause remain
required, then only Triple Click HAND, held-source, Triple Click VOICE/resume,
and the unchanged single-logical-START F-01 phase.

Keep IMU stationary on a table for Triple Click; use the other hand. Wait for
correlated actual Hand/Bridge/central ACK **then** READY GATE after7s post-ACK
settled telemetry, not a fixed delay from clicking. No request/invalid/unknown:
abort, no repeated gesture. No firmware change/build/flash/readback/reset or
powered operation; VM physically disconnected. B stays open; use read-only status.
Historical sessions01–06, all raw failures/checkpoints/identities remain unchanged.
