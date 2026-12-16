# First powered Voice V3 — original ABORT preserved, physical Forward observed

Actual session `evidence/B_LITE/hardware/m9_2_voice/powered_voice_v3_20261216_01/`.
Focused review `evidence/B_LITE/M9_2_VOICE/first_powered_review_20261216_01/verification.json`.
**Overall session remains ABORT/FAIL: Unexpected/repeated START.** Separate positive
observation: operator confirms both physical motors rotated in correct Forward
after /confirm1, supported by sampled output/encoder evidence. Active spoken STOP
not demonstrated. No full powered/safety/reliability acceptance or checkpoint change.

## Integrity and first run

Unchanged PC854c032c/V3, clean source hashes/RF4 artifact+identity receipts verified.
1226 capture file hashes/1225 CLI exit0 logs verified; all408 raw88+45 pairs decoded
exactly, ACK950–1357. No sampled fault/FIRST_FAULT/Monitor/hard/parser/overflow
violation. Empty sample_violations does not erase the separate one-START ABORT.

First live complete Forward → pending1 → manual /confirm1 → central ACCEPTED
10335043, Motion generation3/request3/start10335051, target30RPM both.
Fourteen active samples show authorized/PI3/drive permit; later samples STBY1/
CCR around159,126, signed normalized speeds approximately29–30RPM each. Physical
Forward direction is operator-observed; raw A encoder negative/B positive follows
existing mapping. At settled observation A−2298/B2482 counts; this is encoder
progress, not independent displacement/speed calibration or ground travel.

Operator forgot to speak Stop. No Stop transcript or PC STOP request occurs during
the first run. Motion stop_ms10339051 =start10335051+**4000ms exactly**, reason5
(TIMEOUT) and central LIMIT/RUN_LIMIT/IDLE response10339059. Last accepted RX
10339008/proof10338982 implies proof expiry10339142; normal cap ends91ms before
that expiry. Bridge restrictive STOP at10339073 follows the normal central limit.
Thus first movement ends through the intended central4s limit, not communication
failure or explicit spoken/keyboard STOP. No runtime/deadline correction justified.

Row331 shows STOPPING/off; row332 returns IDLE/settled.75 intermediate settled/off
samples before second START show no spontaneous restart. The app supports a new
explicit speech+confirmation after normal LIMIT by design; it never auto-confirms.

## Second START, guard, cleanup and missing C4 result

The second complete Forward creates pending2, followed by operator /confirm2.
Central ACCEPTED10363004, new generation4/request4/Motion start10363005. Last
snapshot tick10363054 is still ACTIVE, target30000 both, STBY1/CCR160,104/PI3,
49ms after this second start. This is a new manually authorized motion request,
not cached replay/automatic restart; it exceeds this rehearsal's one-START scope.

At09:05:32.758225UTC A detects starts delta2 and records ABORT Unexpected/repeated
START. This guard is observational/sampled, so it cannot stop STM32 accepting
an explicitly confirmed second intent before the next sample. Do not weaken it.
The guard ends A/B and causes the launcher to SIGINT the existing PC process.
PC logs Ctrl+C/EOF, sends STOP09:05:32.779709, obtains actual STOPPED/VOICE/IDLE/
active0/token empty at central result10363205, RTT69.367ms. This is a cleanup/
guard-triggered STOP, not speech. No Stop transcript supports active speech in
either run. first_exception/unhandled_timeout null, workers exit0; PC actual exit2
and guard_error preserved, not spontaneous mic/VAD failure.

**The capture already ended before that STOP result.** Second Motion stop_ms,
exact motion duration and final inhibited/settled tail are not observed. The
interval200ms from Motion start10363005 to STOPPED result10363205 is an envelope
to the result stamp, not an exact Motion stopping duration/physical stop latency.
Proof received after the last snapshot is also missing; do not invent an independent
freshness margin for this second termination. Central STOPPED is valid scoped
cleanup evidence but does not replace the absent final telemetry/physical tail.

Launcher exits with guard_error before review prompt and never writes
pc/forward/result.json. C3's physical observation prompt is not reached either.
C4 checks that result before normal-tail completion and therefore refuses with
missing result file. This is the expected consequence of an aborted trial; creating
a PASS marker, clearing ABORT or retrying C4 would falsify the evidence. Normal
operator_finished/vm_disconnected records are absent. Operator now says keep VM
disconnected; the old session itself has no completed physical-disconnect record.

## Capture deltas and classification

starts/icr_starts+2, generation2→3→4: two distinct manual confirmations.
comm_resyncs+2: fresh ARM/OPEN source for each new intent clears respective old hold.
comm_soft+1: saved first-run proof expires10339142 after cap/off/Bridge STOP.
icr_stops+4 **within capture**: C1 idle connectivity1, persistent idle keyboard-
supported STOP1, central normal duration icr_stop_local1, Bridge terminal-retire
ICR_STOP1. Second-run cleanup STOP occurs after capture, not counted in this delta.
No new comm_hard/UART/parser/overflow; pi_enables+4 is two PI instances per run,
not four physical motion sessions. Existing rejection/background transcripts kept.

Verdict: retain original ABORT and scope breach; record first physical correct
Forward and normal central limit as separate observations. No active spoken STOP,
second-run off-tail or complete successful one-trial rehearsal claim. No demonstrated
firmware/runtime/VAD defect blocks a fresh focused rehearsal; no redesign/rebuild/
flash/reset/timeout change is justified. MOTOR-STARTUP-01 is not globally closed
by one observed success; active spoken STOP and full powered safety remain open.

## Next, proposal only

Prepare one **new** session powered_spoken_stop_v3_20261216_01, separate operator
approval required. Keep the same sampled one-START guard/source/runtime. Focus
operator instructions: next utterance after ACTIVE is **Stop immediately**; after
STOP/LIMIT/revoke/fault, quit/cut VM, never Forward again or /confirm2. One intent
only; full fresh preflight/current powered idle gates and cutoff readiness retained.
[Complete A/B/C proposal](B_LITE_VOICE_FOCUSED_SPOKEN_STOP_RUNBOOK.md).
All original raw/ABORT/checkpoints remain; VM physically disconnected pending review.
