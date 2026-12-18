**Later targeted comparison:** session05 conclusively failed the same numeric
powersave condition when nmcli returned symbolic `disable`. This is compatible
with session01's ambiguous C1 ERR trap, but no retained session01 profile value
proves it. Original cause remains uncertain and ABORT unchanged. See
[the formatting closeout](M10_RF5_NM_POWERSAVE_CLOSEOUT.md).

# RF5 VM-OFF session01 — focused offline review and session02 handoff

17December2026 · **Original campaign ABORT/FAIL preserved; no hardware execution.**
Hand RF5, Bridge RF5 and STM32 F-01 actual full identities are PASS. No firmware
defect, identity mismatch or deployment repeat is justified by this session.

## Timeline and raw identity

Times below are host UTC receipt times; central ticks are compared only within
the recorded snapshot stream. No assumption of synchronized MCU/Bridge clocks.

| Host UTC | Retained evidence |
|---|---|
|09:31:35.548951–09:31:37.485800|STM32 deployment/full readback in separate `stm32_serial_resume_20261217_01`, worker exit0; SHA d839cf56… |
|09:32:08.771750|C0 records all7 actual full readback paths and Home `FPT Telecom` |
|09:38:38.464443|First console RX receipt; retained Hand/Bridge startup text, SoftAP initialized; Hand calibrated `cal=1`, NEUTRAL |
|09:38:43.478109|One console `mode voice` transmission |
|09:38:43.519727|Actual central `MODE_RESULT request=1 outcome=10 selected=4 state=0`, epoch bb9675738bbfb7d2 |
|09:38:59.454587|First HOTPLUG CLI receipt |
|09:38:59.578846|First paired telemetry sample, tick446496 |
|09:39:26.412701|First durable ABORT, actor operator, reason `Explicit operator abort; VM remains physically disconnected` |
|09:39:26.432785|B ending `planned=false` |
|09:39:26.562849|Last already in-flight paired sample, tick473590 |
|09:39:26.764215|A ending `FAIL/INTERRUPTED`, `CampaignAbort: ABORT latched; no retry` |

[Reproducible offline review](evidence/M10_RF5/vmoff_resume_20261217_02/review_existing.py),
[structured result](evidence/M10_RF5/vmoff_resume_20261217_02/actual_review.json),
[285-file immutable inventory](evidence/M10_RF5/vmoff_resume_20261217_02/aborted_session_inventory.json).

- All253 CLI receipts (00000–00252) have exit0 and matching raw-file hashes.
  There is one initial request read plus84 request/snapshot/companion triples.
  Each raw dump was decoded using the deployed schema; every field and request/
  snapshot/companion ACK matches the84 saved pairs. The capture ending's own
  referenced artifact hashes also match. The last in-flight read finishing after
  ABORT is consistent with A checking the latch at its next loop, not a new START.
- Console RX reconstruction matches both raw binary streams; exactly one logged
  mode transmission/actual ACK. No recorded crash/reset loop or fault precedes
  ABORT; retained startup boot lines do not prove repeated resets.
- All84 samples are output-off/inhibited, zero starts/icr_starts/generation and no
  sampled fault. No sample guard violations. Delta0 for stops, recoveries, soft/
  resync/hard communication, UART/parser/overflow counters. Initial UART39,
  comm_soft17, resync27 and icr_stops26 are **preexisting totals**, not new events
  attributable to this27-second capture.
- Capture elapsed27.108s at the last pair, not300s budget expiry. No `udp_stop`,
  PC idle/fault, fault capture or finish markers/artifacts. No evidence that this
  session launched the PC client or transmitted connectivity UDP STOP/START.

## Why the abort trigger remains uncertain

The preserved original C1 script's `ERR` trap calls the same `abort` action as
`abort.sh`. Both write identical actor `operator` and generic reason. Thus the
record proves the latch's first cause **as recorded**, but cannot distinguish an
explicit operator abort command from a C1 shell/postcondition failure invoking
that trap. No C1 step/exit/network log was retained. SoftAP connection is an
operator observation without a saved timestamp here; do not fabricate chronology
or blame Wi-Fi, calibration or firmware.

Once ABORT exists, later A/B `CampaignAbort` and C1 admission/UDP refusal are
expected propagation of the original latch, not independent firmware failures.
The original C1 also checks the latch before network work: a later refusal cannot
itself prove an earlier successful C1 path. The exact originating command/failed
postcondition is not recoverable from these artifacts.

## Minimal tooling/runbook correction

Only the session assembler's C1 shell template changes: named stages and network
stdout/stderr receipts; failure JSON preserves stage/exit/line; actor `C1/network`
replaces the misleading automatic `operator` reason. Earlier first-cause ABORT
remains immutable. Real nmcli exit10 and failed power-save postcondition exit1
are preserved in mocks; no UDP client starts after either. Admission checks still
precede Wi-Fi, and all power-save/UDP/time/deadline conditions are retained.
No setting is automatically changed to make admission pass.

The new C0 wrapper uses existing seven readbacks and manual attestations; it
exposes no flash/reset/deployment action. The existing supervisor/runtime guards,
capture300s, PC140s, C2≥260s remaining, STOP priority and F-01 policies are unchanged.
The runbook now explicitly says: prepare/read all commands first; A is often quiet
and raw CLI files are normal; C1→C2 promptly within40s of A start; `abort.sh` is
only for abnormalities. Old layered deployment advice is archived, not executed.

Nine assembled mock scenarios PASS: complete retained-identity C0→B/A/C1/C2→new
A/C3→C4/C5, missing/busy USB, absent ACK, excess START, first ASR timeout, network
exit10, power-save rejection and preexisting operator ABORT. Expected Monitor PC
exit2 stays raw exit2; cleanup, source/identity pins and no-auto-retry are checked.
[Mock scope](evidence/M10_RF5/vmoff_resume_20261217_02/mock_01/scope.json).

Proceed only with [fresh session02](M10_RF5_VM_OFF_RESUME_RUNBOOK.md). Startup
observations do not close button, pending/held-source or F-01 hardware scopes.
No extra powered tests or direction acceptance repetition. Sensors/IWDG and wider
system communication/fault/ground verification remain separate open M10 work.
