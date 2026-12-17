**Build/operator deployment now approved and Hand-only candidate built at6293c410. Use [exact deployment and isolated test commands](M10_HAND_TIMING_DEPLOY_RUNBOOK.md). Original pre-build review below remains historical.**

# Isolated natural Triple Click VM-OFF check — pending build/deployment approval

**REVIEW PROCEDURE ONLY. DO NOT RUN consumed sessions or old pinned scripts against
this source overlay.** No target build or new artifact exists yet. Actual deployment
and operator launch commands must be pinned to the approved Hand BIN/readback after
review. This document does not authorize build, flash, reset or hardware execution.

Affected component: Hand only. Retain current Bridge RF5 and STM32 F-01 obstacle0
identity/readbacks, Voice indoor V3 and all previous scoped functional results.
Do not reflash/readback the unaffected boards. Preserve old Hand image for rollback;
future approved deployment uses Hand MAC38:18:2b:2e:e9:d4, USB by-path0:4, never ttyUSB
number alone. Candidate app SHA cannot be known until an approved actual build.

## Short operator sequence after approved Hand deployment

Use the existing single-open console approach (no separate RX/reopen), raw serial
capture and current STM32 zero-START/output-off telemetry guard. One terminal owns
background captures. A fresh isolated folder/markers will be assembled after the
artifact exists; do not regenerate a full integration campaign. About one minute
of button work after admission; no microphone process or F-01 stimulus.

1. VM physically disconnected; released deadman, IMU fixed on table/verified
   calibrated Neutral. Reuse unaffected firmware identities and verify new Hand
   approved deployment identity from its own retained result. One bounded console
   initialization: initial5s transients retained,5 clean seconds/fresh Neutral,
   actual initial central VOICE ACK; current idle output-off admission and one STOP.
2. Other hand: ONE natural triple, each press about200–300ms and each release gap
   about150–250ms. Three250ms presses plus two200ms gaps plus20ms final qualification
   is1170ms. This target is optional rhythm, not an added minimum total duration.
   IMU stays Neutral; do not tilt or authorize movement.
3. Observe exactly three CLICK PRESS/RELEASE pairs, release n=3/COMPLETE, then ONE
   REQUEST query0. Require Hand CONFIRMED, matching gesture/attempt Bridge submission,
   actual central HAND ACK and selected HAND in output-off telemetry. Wait the
   existing≥7s settled gate AFTER actual ACK. Do not advance on Neutral text alone.
4. Released/Neutral: ONE natural triple back to VOICE. Same diagnostics and correlated
   actual ACK; wait≥7s output-off tail. Exactly two mode toggles, **zero START**.
5. Close normally, retain raw/logs/actual exits and return Home automatically.
   Review durations/rejections/ACKs and unchanged START/output/error counters offline.
   This closes only natural Triple Click; held-deadman and F-01 remain independent.

Single/double/long-hold rejection and invalid/timing boundary cases are covered by
focused host tests, and earlier hardware negative scopes remain historical. Do not
repeat them in this isolated two-toggle trial merely for a clean combined verdict.

On a reject, missing request/ACK, invalid IMU, unexpected mode/START/reset/corruption
or other guard failure: Ctrl+C, keep VM disconnected, preserve ABORT and stop. Do not
click again, reopen console, reset, clear K0 or automatically retry. Edge reason is
now actionable evidence for review, not a reason for an expanded diagnostic campaign.
