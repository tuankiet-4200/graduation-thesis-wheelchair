# B1 conditional closeout and local Git checkpoint

11/12/2026. [Operator decision](B1_ICR_CONDITIONAL_ACCEPTANCE.md): **B1 Conditional
Hardware PASS — Core Hand Control (VM-OFF)**. Original hardware FAIL/BLOCKED retained.
No full B1/powered safety acceptance. MOTOR-STARTUP-01 OPEN. Pending intent and early
LINK_TIMEOUT remain unconfirmed; active Bridge reset PARTIAL, STM32 reset NOT RUN,
RF callback recovery/exact STOP latency unverified. Essential reset tests move to
B2 VM-OFF before powered testing.

Local source/config/test/protocol commit: `241eeb12397d8866203ca042f5e447c865fca812` —
`Complete ICR core hand control integration`,47 classified paths. Functional files
are unchanged from the accepted software/hardware checkpoint in this task.
The subsequent `Organize test evidence and document integration checkpoint` commit
contains organization/documentation, evidence summaries/manifests/reproduction and
the new ignore policy. No remote push or historical commit rewrite.

[Archive/restoration and count/byte inventory](B1_ICR_EVIDENCE_ARCHIVE.md) preserves
all18190 mapped payload files at original paths, with two complete archive hashes,
29709 verified member hashes and actual disk restore/re-hash PASS. Existing M9
archive reused; one new B1 archive. No deletion, reset-hard, clean or bulk add-A.
No user changes remain unclassified in the original visible-change inventory.

Changes in this task: decision record, PROJECT_STATUS, roadmap, AGENTS, operator-led
hardware workflow, archive/checkpoint documentation, preservation tools/inventories,
`.gitignore` and25 path-specific immutable-evidence attributes. Existing B1 firmware/tests/configs and older uncommitted documentation
are checkpointed as reviewed inputs; no functional firmware correction is performed.
Builds, host regression and board access/flash/reset/capture were not run.

[Workflow from B2](OPERATOR_LED_HARDWARE_WORKFLOW.md): Codex software/tests/build/
bounded scripts + exact-command runbook → STOP; operator+ChatGPT hardware execution;
Codex offline evidence verification/closeout. No B2 scripts or B2 implementation here.

Initial commit auto-review refused because it interpreted prior task no-commit scope
as current. The latest operator request explicitly authorizes local stage/commit
(section7); this authorization was read and supplied to auto-review, which then
approved the local source commit. No approval bypass or extra operator permission.

Next single step: **B2 Hand Motor Integration — SOFTWARE-ONLY**. Stop after closeout.
