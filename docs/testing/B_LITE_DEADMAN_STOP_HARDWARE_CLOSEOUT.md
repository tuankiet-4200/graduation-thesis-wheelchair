# Dead-man release STOP: scoped Hardware PASS

**Subsequent Voice context correction:** an existing English Voice MVP is now
confirmed in the sibling `graduation-thesis-voice` repository (V5.1,72/72 historical
PASS). The earlier new-five-Vietnamese-command/dry-run proposal below is superseded;
reuse its ASR/parser/confirmation/UDP components and implement only the actual
[B-Lite integration adapters](B_LITE_EXISTING_VOICE_INTEGRATION_REVIEW.md). This
does not change this STOP acceptance or the deferred active-loss status.

13 December2026, `develop`, offline closeout. No firmware/helper changes, build,
flash, reset, board access or new motor test. Capture:
`evidence/B_LITE/hardware/powered_bench/bridge_uart_recovery_retest/first-backward_bib2ze16/capture_armf7ans`.

**Independent BACKWARD motion and physical Dead-man release STOP: Hardware PASS
within the secured unloaded wheels-off-ground bench scope.** Operator explicitly
confirms YES YES after the capture: both wheels ran backward; button released
while keeping the gesture pose; VM stayed ON until both wheels stopped, then cut.
That statement is stored separately, not inserted into raw stdin/events/results.

**Original complete capture result remains FAIL**, exactly
`RuntimeError('New communication incident: RELEASE and CUT VM; no retry')`.
Original operator_report/ending remain null and trial_sequence_complete false.
Independent STOP acceptance does not rewrite that failure or accept the late
communication incident as a completed active-loss test.

## Verified motion → STOP → stationary sequence

246 saved snapshots matched to ordered raw CLI dumps and all saved file hashes.
Full powered STM3234156-byte readback SHA256
`849f71505b561a0295e77b8e787ff938513d9ef29564fc9482f193ca294b66ff`
matches the unchanged Bridge UART recovery combined manifest. Wire3/snapshot
v3/88 words. Existing sampled output/duty gates PASS throughout.

| Event | Target tick | Evidence |
|---|---:|---|
| New BACKWARD START |6524601, first sampled6524604|Starts/generation/request13→14; command2/Motion BACKWARD3; targets−30/−30RPM |
| Confirmed physical-feedback run |6524839|Monitor RUNNING2, PI mask3, authorization/drive/STBY1; speeds−15.857/−15.857RPM; duty−104/−100‰; CCR83/80 |
| Source STOP/output inhibit |6524961|STOP248→249; command/intent/authorization/drive/PI/duty/STBY/CCR all0; output_inhibited1; session low536859503→504 |
| Zero sampled speeds |6525080|Both speeds0, accepted source/READY return, outputs remain inhibited |
| Stationary qualification |6525322|stationary_ms242; encoder counts stable |
| CUT VM / report cue |6529224|READY/fresh accepted source, stationary4144ms, no authority/output; operator cuts only after actual stop |
| Later idle communication incident |6540731|WAIT_REPORT; soft130→131/hold1/session low504→505; no hard fault or restart; outputs still0 |

Raw encoder movement START→first inhibit is R/A+88,L/B−103, correct for normalized
BACKWARD (RIGHT/A is reversed exactly once by the retained adapter). Peak sampled
running duty is125/112‰ magnitude and CCR100/89, below existing caps200/160.
STOP has no concurrent soft/UART/parser/overflow/hard counter increase or
Motion/Monitor fault. It is therefore not Monitor/communication preemption.

After STOP, **all132 sampled frames** retain full inhibition and starts/generation14,
command/intent0, no faults, unchanged encoder positions and no automatic restart.
The original first downstream fault record remains immutable. Fresh reports
resume in the retired/new session; this does not restore old motion authority.

122ms is the spacing from the last sampled active output to the first sampled
inhibited output. The physical release edge and VM edge were not timestamped;
**do not label122ms as measured GPIO-to-PWM or physical stopping latency**. Encoder
stationary proof plus the operator's VM-on/held-pose statement supports the
independent physical release test. Operator confirmation is observation evidence,
not invented GPIO/VM telemetry.

## Late communication incident and original failure

The new incident occurs15770ms after first inhibit and11507ms after the cut/report
cue, after motion has already stopped. UART553/parser1/overflow0 and hard0 stay
unchanged. The last frame has hold1, soft+1 and one further session retirement,
ICR fault0/backend fault0, all motion outputs0 and no new START. The helper's
existing new-incident guard aborts during WAIT_REPORT before yes yes can be typed.

Keep that overall FAIL and unresolved availability issue. Its exact soft caller
or physical trigger is not uniquely encoded; no firmware defect or power cause is
claimed. This idle event is not an intentional active-source-loss/reconnect test.
No recovery/diagnostic campaign or software fix is scheduled from this closeout.

## Latest operator decision and next work

- Four-direction physical motion and this sufficient release STOP must **not** be
  repeated for acceptance. Prior four-direction/STOP-next-action instructions
  are superseded.
- Active communication-loss/reconnect/held-no-auto-resume is **PENDING / DEFERRED**,
  not PASS. No new hardware command or loss-helper extension now.
- On returning to that test, plan an actual5–10s operator action window on the
  secured bench, without rapid1s reactions or relaxed detection/STOP/Monitor gates.
  Current motion requests end at4s and the host observation guard at3s, so merely
  increasing a helper wait cannot supply5–10s of active motion. The practical
  arrangement/approved bounded execution must be resolved separately; no limit
  change is made or falsely claimed prepared here.
- **Shortest next implementation: Voice MVP, SOFTWARE-ONLY, PC dry-run.** Recognize
  five intended commands (tiến/lùi/trái/phải/dừng), normalize to an intent log,
  reject unknown input and verify STOP priority without sending motion packets.
  Then review the minimal actual B-Lite Voice admission/transport integration.
  Current `icr_lite.c` and protocol explicitly accept HAND only; the retained UDP
  codec/listener/tests do not establish an integrated B-Lite Voice motion path.
  Do not restore the legacy control architecture or assume ASR/Voice authority is
  already implemented. No board firmware changes are part of this closeout.

Continue model completion/Voice preparation while deferred safety remains visible.
Deferral does not admit controlled ground motion or full B2/powered acceptance;
remaining essential Neutral/INVALID/loss/reset/recovery/source/startup gates and
MOTOR-STARTUP-01 remain OPEN. Voice dry-run can proceed without motor admission.

## Evidence and provenance

[Post-capture operator confirmation](evidence/B_LITE/DEADMAN_STOP/closeout_20261213_01/operator_confirmation.json),
[verification/metrics](evidence/B_LITE/DEADMAN_STOP/closeout_20261213_01/verification.json),
[offline verifier](evidence/B_LITE/DEADMAN_STOP/closeout_20261213_01/verify_saved.py).
The confirmation pins original result/capture manifest hashes. Original raw tree
is checked before/after verification and left untouched. Git: develop; existing
dirty/untracked work preserved, no stage/commit/push. No unnecessary host suites
or firmware builds: only offline evidence verification and focused source reads.
