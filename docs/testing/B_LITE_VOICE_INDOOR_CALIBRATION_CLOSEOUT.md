# Indoor calibration correction — retained PCM/software verified

Applied in the PC Voice worktree as an uncommitted patch over3cf6a8de/V2.
No firmware, microphone recording, physical UDP, board, gain setting, reset,
flash, build, commit or push operation. Both existing Voice tags/archives retained.
Evidence: `evidence/B_LITE/M9_2_VOICE/vad_indoor_fix_20261216_01/`.

## What the measurement establishes

Original44s/mono16k PCM16 SHA256
`c7225a92de0a1928b2fbb9fd9805f69554277f33d7a7fea9e2ec0e7106fbbb6a`.
Gain queries both show0.19. Previous instructions mentioned27%, but actual gain
at the failed session was not measured in the same way. Do not claim these are
equal-gain observations, that slider percentage is linear, or that changed gain
alone caused the noise difference. No gain setting was changed by Codex.

Cue displays after the initial launch are within0.3ms of requested process-relative
time (initial prompt≈0.6ms after launch); this is host
prompt precision, not sample/word alignment or operator response latency. Natural
speech occurs later than cues (e.g. short-STOP clip34.28–34.96 after cue32).
Labels are supported by the operator sequence and independent file-only ASR,
not by declaring every frame within a4s cue slot speech.

Background4–12s frame RMS P50=.00173058, P95=.00370944, P99=.00447689.
Maximum absolute frame DC106.216 PCM in that background window; no saturated
sample after4s in any background/speech slot. Speech-slot frame RMS peaks:
Forward.08159, Go back.08327, Left.08142, Right.04296, STOP1.05253,
short STOP.05967, STOP3.04945. These show energy separation in this take, not
isolated calibrated acoustic SNR. DC/rail startup transient is real: production
discarded1071 rail samples, then qualified64 warm frames+20 calibration frames.

**Old production already reaches READY at frame84/1.68s in this new take**, with
noise estimate.00202405 and threshold.008. This is not a raw reproduction of the
previous failed calibration (.00740481 median). That prior event has frame stats,
not raw PCM; its regression uses an explicitly synthetic quiet warm prefix and
actual20 calibration statistics. Neither earlier failure is relabeled PASS.

## Segmentation versus ASR

Runtime sensitivity replays keep actual PCM unchanged, explicitly override only
the analyzer threshold after real startup, and never grant physical authority.
File-only Whisper uses existing tiny.en/English, beam5/best5, threads2,2s watchdog,
no prompt. Full transcripts/elapsed/rejections are saved in offline_ASR.json.

| Cue / expected | Original threshold.008 | Sensitivity threshold.018512 |
|---|---|---|
|12 Forward|one complete clip; FORWARD|one complete clip; FORWARD|
|16 Go back|one complete clip; BACKWARD|one complete clip; BACKWARD|
|20 Left|one complete clip; TURN_LEFT|one complete clip; TURN_LEFT|
|24 Right|one complete clip; TURN_RIGHT|one complete clip; TURN_RIGHT|
|28 Stop|capped clip27.20–29.20; STOP|complete28.90–29.50; STOP|
|32 short Stop|complete34.28–34.96; STOP|complete34.44–34.92; STOP|
|36 Stop|complete37.68–38.34; STOP|complete37.84–38.32; STOP|

At.008 a pre-STOP activity event starts before cue28, hits2s cap, and has an
incomplete tail transcribed [BLANK_AUDIO]/rejected. Do not discard that event or
claim all clips are complete. Background4–12 and40–44 generates no clips. At
the proposed maximum.020, all three STOP clips are complete and separately
recognized as STOP offline; short STOP retains120ms consecutive above-onset energy.
This does not simulate overlapping real high background with speech at the old
failed gain. One recording establishes neither statistical recognition reliability
nor live end-to-end/acoustic/physical STOP latency.

Existing worker STOP mailbox behavior includes capped STOP; incomplete movements
remain rejected and nothing auto-confirms. No owner/barrier/audio age or worker
logic was changed to obtain these results.

## Smallest selected correction

Retain `required=max(base,2.5*upper_median)` and the original median estimator.
Change only the default calibration ceiling and the comparison for the peak guard:

- Reject if `required>2.5*base` (default.020, previously2*base=.016).
- Reject any calibration frame RMS `>=required`, previously `>=base`.
- Otherwise select the genuinely computed required value; no cap/clamp/forced READY.

This is a relative bound for configured base values; default.008 is unchanged.
At the default it permits background median≤.008 while every calibration sample
must remain below the chosen onset threshold. The actual previous median requires
.018512; its maximum.014605 is below that threshold. Raising the ceiling alone
still rejects7/20 frames under the old fixed-base peak rule. Changing the peak
rule alone still fails the old ceiling. Both comparisons are therefore necessary.

A broader.024 ceiling adds no benefit for the recorded case and would admit a
synthetic sustained.009 floor rejected by the selected.020 policy. A lower-quantile
noise estimator was not needed: the median already tolerates isolated spikes;
moving its estimate down could reduce noise margin. Any peak reaching the selected
threshold still rejects transient/speech contamination, and sustained excessive
noise rejects at the bounded ceiling. Energy alone cannot prove absence of speech;
this limitation existed before and is not concealed by the change.

DCabs327.68/range262.144/rail32760, full new calibration on stability loss,
absolute120 frames/2.4s, initial2s/app5s watchdog, fail-closed workers, onset/hysteresis/
endpoint/pre-roll/cap, ASR, confirmation/grammar/STOP priority, UDP heartbeat and
all communication/control deadlines are unchanged. No runtime noise learning,
process restart, new VAD dependency, automatic reauthorization or source-cache change.

## Changed PC files and validation

Production logic: only tools/voice/voice_control/interactive_audio.py.
Tests: two old ceiling assertions updated in test_vad_startup.py;7 new cases in
test_vad_indoor.py plus the original PCM/metadata/prior statistics fixtures.
MIC_RUNTIME.md and PROJECT_STATUS.md explain the uncommitted current policy;
old checkpoints are not moved. The WAV fixture is retained even if local Git ignore
rules suppress WAV status; its SHA is pinned in tests/install_manifest.json.

35 startup/indoor cases PASS. **203/203 full PC cases PASS**,196 retained+7 new;
no old cases removed. Boundary/no-clamp/peak contamination/current-stat admission,
real short STOP segmentation, DC/saturation/budget/reacquisition, fail-closed,
confirmation/parser/STOP, fake process and loopback transport tests included.
Initial full run in sandbox failed only because localhost socket creation was
denied; original log retained. Authorized rerun with loopback test access passes.
No physical network/controllers or firmware build used; existing host fixture reused.
Installation hashes match the exact tested candidate, so no redundant suite rerun.

New microphone/integration execution is still pending. All previous ABORT and
FAIL/INTERRUPTED evidence remains. Use the separate prepared
[text-only VM-OFF procedure](B_LITE_VOICE_TEXT_VM_OFF_RUNBOOK.md) to test transport
without making microphone acceptance a prerequisite; that procedure is not live
hardware acceptance and does not authorize powered operation.
