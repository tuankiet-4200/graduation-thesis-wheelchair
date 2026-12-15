# HAND RF4 — current workstream closeout,15/12/2026

**Physical functionality observed; instrumented motor acceptance incomplete;
communication reliability limited.** This closes the current HAND workstream by
operator decision, not full HAND safety/reliability acceptance. Retain deployed
Hand772608/Bridge811344/STM32 Option C38092. V1 rollback/redeployment canceled;
all V1/RF4 artifacts remain preserved. No more HAND optimization, admission
wrapper development, baseline/rehearsal repetition or diagnostic campaign.

## Separate evidence classes

[Operator report](evidence/B_LITE/HAND_INTERACTIVE_V2/rf4_operator_observations_20261215_01.json):
actual F/B/L/R with correct wheel directions, Neutral STOP, four directions under
one dead-man hold and release STOP. Occasional unexpected STOP while tilted/held
remains reported. Informal85–90% impression has no trial denominator or statistical
method; it is NOT a measured success rate. These observations lack synchronized
motion/input logs and cannot become instrumented motor acceptance.

Latest passive capture:
`docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/two_stage_20261215_01/functional_passive_once_20261215_01/capture_once/capture_q6y6f0tb/`.
[Offline verification](evidence/B_LITE/HAND_INTERACTIVE_V2/rf4_workstream_closeout_20261215_01/verification.json):

- Original status **CAPTURE COMPLETE**,289 snapshot88/companion45 pairs matched
  word-for-word to raw CLI;872 file hashes/869 successful CLI records verified.
  Live STM32 identity38092/1bfef681… retained; RF4 manifest6316f535… verified.
- START178→178, generation178→178. Historical start/stop timestamps and counters
  predate this capture; they are not178 verified trials or motion in this session.
- All sampled authorization/intent/command/drive/STBY/CCR/PI/duty/fault/FIRST_FAULT
  fields zero, output inhibited1; no instrumented motion. Encoder raw counts fixed.
- Stops668→674(+6), soft384→386(+2), resync563→569(+6), session+6; all six observed
  retirement transitions have last STOP source2/Bridge. Unique producer unresolved.
  Hard/UART/parse/overflow/recovery deltas0. Boot identities constant during capture.
- Exactly one hold sample: index113/JSONL line114, ACK621, tick12522888;
  accepted_live0, Bridge STOP12522885. Subsequent sample regained READY/fresh source.
  Max service6ms, RX residence4ms; no new STM32 runtime regression inferred.
- Passive admission **FAIL per operator**. No timestamped C admission transcript
  supplied, so no unique assertion/time is invented from the capture alone.

The original zero-incident120s baseline **FAIL**, first rehearsal
`capture_tl44e_53` **FAIL/INTERRUPTED**, and bounded-idle rehearsal
`capture_gk7s9b5h` **FAIL/INTERRUPTED** remain unchanged. No prior failed evidence
is removed, relabeled PASS or used as instrumented physical motion acceptance.

## Next workstream

Proceed to independent VOICE integration with the **current RF4 final manifest**.
HAND zero-incident acceptance is not a prerequisite to preparation or the new
Voice-specific gates. Preserve central authority, source exclusion, fresh ARM/
confirmation/START, STOP, deadlines, Monitor and output gates. Own Voice readiness
and VM-OFF acceptance still precede separately approved powered operation.

[Updated exact operator runbook](B_LITE_VOICE_PHYSICAL_INTEGRATION_RUNBOOK.md).
All hardware commands remain manual/operator-only; VM remains physically
disconnected pending procedure approval. No hardware/build/flash/reset/commit/push
was performed by this closeout. Ground/full safety/reliability scopes remain open.
