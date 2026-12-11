# Hardware verification workflow — operator-led from B2

Operator decision, 11/12/2026. This replaces default Codex realtime hardware
coordination for B2 onward. Explicit future instructions can authorize a different
workflow; do not infer that a software task authorizes flashing or live board access.

1. **SOFTWARE-ONLY — Codex:** implement; run relevant host tests; build selected
   firmware; prepare hardware scripts and runbook; then stop. Every script must be
   bounded, save raw evidence/firmware identity/timestamps/results, and have suitable
   stop conditions without requiring an agent to monitor continuously. Runbook
   commands must be copy-pasteable from a fresh terminal, with exact working
   directory, environment, parameters, expected results and safety stop conditions.
2. **OPERATOR-LED HARDWARE TEST — operator and ChatGPT:** operator executes terminal
   commands and physical actions test by test. Scripts capture evidence automatically.
   Codex need not maintain live captures or interactive monitoring. Do not change
   firmware during the hardware test; stop affected testing for a blocker or safety
   violation and preserve failed attempts. A correction belongs to a separate
   software task, followed by separately authorized testing.
3. **CLOSEOUT — Codex:** receive the operator summary and evidence, verify it offline,
   record PASS/FAIL/partial/not-run and limitations, update project status. Keep
   measurements distinct from operator observations and hypotheses. Do not claim
   physical safety from logical/VM-OFF results.

B2 VM-OFF must complete essential missing active Bridge/STM32 reset-safety cases
before powered testing. B1 conditional acceptance does not authorize powered motor
work. MOTOR-STARTUP-01 remains OPEN. No B2 hardware scripts are implemented in the
conditional-closeout task that introduces this workflow.
