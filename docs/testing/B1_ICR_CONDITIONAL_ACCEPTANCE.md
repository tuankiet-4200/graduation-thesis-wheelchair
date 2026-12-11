# B1 — Conditional Hardware PASS — Core Hand Control (VM-OFF)

Operator decision, 11/12/2026, Asia/Bangkok. Active architecture: ICR, branch `develop`.
This decision authorizes the next **B2 Hand Motor Integration — SOFTWARE-ONLY** task,
including preparation for subsequent VM-OFF verification. B2 is not implemented here.

## Scope and evidence

Operator accepts the demonstrated Core Hand Control functionality within VM-OFF:
firmware identities verified on Hand/Bridge/STM32; raw GPIO27/debounce/qualification;
fresh Neutral press and intent creation; all four requested directions RUNNING/auth1;
9 cumulative STARTs; physical release-to-STOP; Neutral-to-STOP; INVALID while RUNNING
revokes authority; genuine Hand source loss produces logical safe-off; held/reconnect
never auto-resumes; a fresh action after reconnect creates a new START; Hand reset
safe-off observed; five successful K0 recoveries; output inhibit maintained.

Source: [original hardware closeout](B1_ICR_FRESHNESS_INTENT_HARDWARE_CLOSEOUT.md),
[verification](evidence/B1_ICR/hardware/session_20261211_04_freshness_intent/verification.json),
[blocker trace](evidence/B1_ICR/hardware/session_20261211_04_freshness_intent/blocker_extract.json).
The original FAIL/BLOCKED verdict and failed attempts remain unchanged. This is a
separate operator acceptance of a narrower scope; no experimental result is upgraded.

## Remaining limitations and gates

- Unexpected pending-intent revocation/STOP: root cause unconfirmed; no correction here.
- Early unexpected LINK_TIMEOUT: not fully explained.
- Bridge reset from RUNNING: PARTIAL; STM32 reset from RUNNING: NOT RUN.
- Detailed RF callback recovery: NOT FULLY VERIFIED.
- Exact logical STOP latency has not been measured; no physical stopping latency claim.
- No powered motor integration or full B1/whole-system/powered safety PASS.
- MOTOR-STARTUP-01 remains OPEN. Historical motor/PI/encoder parameters unchanged.

Essential missing reset-safety tests must be included in **B2 VM-OFF verification
before any powered testing**. Preserve STOP priority, genuine timeout/staleness
protection, new-session validation, fresh release/Neutral/new press and no-auto-resume.
This conditional decision does not authorize powered testing or waive those gates.
Pending intent is recorded as a known availability limitation, not debugged in this task.

## Checkpoint and evidence organization

Operator authorizes local stage/commit of classified source/config/test/docs and
archive manifests. No push, history rewrite, firmware modification, rebuild, regression
rerun, device access, capture, flash/reset or B2 implementation in this closeout task.
Pre-transition history remains rooted at `277d4c2808ea805b6dc410d36273b3fb15e14f79`.
[Archive/restoration](B1_ICR_EVIDENCE_ARCHIVE.md) preserves original paths and hashes;
raw evidence stays on disk, while large generated files are excluded from Git only
after archive read/restore verification. Source/tests/configuration and useful
summaries/manifests/reproduction scripts stay versioned.

From B2 onward use [operator-led hardware workflow](OPERATOR_LED_HARDWARE_WORKFLOW.md).
Next single step: **B2 Hand Motor Integration — SOFTWARE-ONLY**.
