# Voice indoor startup — evidence review and one PCM measurement

Current task supersedes earlier instructions to defer microphone work: an actual
blocking failure is now recorded. No firmware, PC Voice/VAD implementation,
gain setting, deadline or checkpoint has been changed. The task stops at a
necessary measured-data boundary, not at another uninstrumented mic retry.

## Latest session: UDP idle STOP observed, microphone calibration rejected

Evidence: `evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01/tooling_continuation_01/`.
Actual central STOPPED/VOICE/IDLE/active0/empty token; RTT28.800842ms. Mic exited2,
ASR sequence0, no READY/START. All original ABORT and capture FAIL/INTERRUPTED
remain;356 session files inventoried in
`evidence/B_LITE/M9_2_VOICE/vad_indoor_review_20261216_01/original_session_inventory.json`.
Operator reports nobody speaking in an ordinarily quiet room. This is context,
not an independently recorded acoustic noise measurement of that attempt.

Warmup69 + full calibration20 =89/120 frames, reacquisitions0. Calibration itself
is unsaturated, DC range182.671875 <262.144 PCM. Large DC/saturation in the first
startup frames was discarded as designed. The actual rejection is the noise policy,
not exhausted budget/DC qualification. Extending warmup is not supported by this failure.

| Current policy | Actual data | Consequence |
|---|---:|---|
| upper median of20 RMS frames |.007404806681|noise estimate, not absolute room loudness|
| required=max(.008,2.5×median) |.018512016702|exceeds ceiling.016|
| median must be≤.0064 |actual.007404806681|first rejection|
| every calibration frame must be<.008 |7/20 frames≥.008, max.014604789990|second rejection even if ceiling alone changes|

The median already resists isolated outliers. Discarding the single largest frame
does not solve the elevated median; this is not just one isolated transient.
Conversely, the any-frame condition rejects ordinary variation regardless of the
median. Speech and background cannot be distinguished reliably from these20 RMS
statistics alone. Blindly deleting that guard or admitting this example is not justified.

## Input gain, bounded thresholds and short STOP

Under ideal uniform PCM scaling only, median rejection would clear at a gain
factor≤.864303; the peak condition needs a factor<.547765. These are not mixer
settings: slider percent is not assumed linear, and speech also changes with gain.
Lower gain alone does not demonstrate better speech-to-noise separation. Measure
the current setting first; do not convert these factors into a proposed27% slider value.

Six retained WAVs were reanalyzed file-only. In the original5s silence recording,
frame RMS median≈.00118655, far below the current.00740481 calibration median.
The old5s speech recording still yields two runtime clips for thresholds.008,
.012,.016,.018512 and.020. At.008 the clips are1.54–2.18/3.24–3.92s; at.018512,
1.54–2.16/3.24–3.90s. This is segmentation sensitivity only: the analyzer explicitly
skips startup, never modifies production VAD, and does not establish recognition.
Earlier clip timing differences reflect retained classifier versions/pre-roll.

The retained samples do not provide labeled natural STOP together with the latest
room background and gain. Two old clips surviving an exploratory threshold is
insufficient to approve that threshold for short STOP. Current runtime onset needs
two consecutive20ms frames, at least3 voiced frames, with pre-roll and endpoint
conditions. Synthetic80ms energy coverage is not natural STOP evidence.

Decision order after the new measurement:

1. Check actual gain, rail clipping/DC, ordinary-noise distribution and speech
   energy separation at the same position. Do not lower gain by prescription alone.
2. Replay bounded threshold candidates through the unchanged runtime Segmenter,
   inspect every natural STOP, onset runs and release/quiet boundary. Choose a
   bounded ceiling only with measured separation and preserved short-STOP clips.
3. Compare robust floor estimates and bounded transient occupancy against both
   labeled background and speech. Do not replace the median merely to fit one run.
   A replacement for the any-frame rejection must still reject sustained unusable
   noise/speech, DC/saturation and expired startup; no forced READY.
4. Consider a different VAD only if measured speech/background overlap defeats
   the minimal energy approach. No new VAD dependency is justified by current data.

No numeric threshold/gain change is selected yet. Startup120 frames/2.4s and app5s,
DC/saturation, fail-closed workers, grammar/confirmation, audio freshness, STOP,
UDP/heartbeat/control deadlines and no automatic restart remain intact.

## One operator-only44s PCM measurement

No Internet, boards, mode command, A/B, UDP or Whisper needed. Home or the current
SoftAP is fine; no Wi-Fi switch required. Close the ended controller/mic processes;
VM remains physically disconnected. Retain the **same actual gain/device/distance**
as the failed attempt. Do not change gain during this one recording or speak louder
to pass. The tool only queries gain; it never sets it. Missing gain-query support
is logged; report the actual current setting manually in that case.

Run once; `measurement_once/` is an exclusive guard, including recorder failures.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
export PYTHONDONTWRITEBYTECODE=1
python3 -B tools/voice_vad_indoor_measurement.py record \
  --session docs/testing/evidence/B_LITE/M9_2_VOICE/vad_indoor_review_20261216_01
```

Visual prompts only, no tones/playback.0–4s retains startup;4–12s is ordinary
background, nobody speaking; natural single utterances start at12 Forward,
16 Go back,20 Left,24 Right,28 Stop,32 one short natural Stop,36 Stop again;
40–44s background. Say each once at normal volume, then pause. Do not whisper or
artificially lengthen STOP. If interrupted, retain the partial file and stop—no retry.

Outputs: original PCM16/mono16k WAV, arecord stderr/actual exit, gain before/after,
prompt clock, per20ms DC/RMS/saturation,20 background400ms windows, exploratory
threshold clips/runs and prompted-window energy contrast. Prompt times approximate
sample positions, not independently annotated word boundaries. Window contrast is
signal+background energy, not isolated acoustic SNR. Inspect/listen and annotate
STOP boundaries before choosing production limits. No statistical accuracy or
acoustic STOP-latency acceptance follows from one recording.

Recorder/cue/output paths were checked with synthetic PCM, fake recorder and virtual
clock; second-take refusal/failure preservation tested. No actual mic or hardware
was accessed by Codex. Production Voice remains clean at3cf6a8de/V2; V1/tag retained.

## Separate text-only VM-OFF transport proposal

Mic acceptance must remain separate. Proposed smallest next hardware scope:
one NEW evidence session with initialized pc parent/exclusive kind guards, fresh
B VOICE ACK/A snapshots and current5s output-off admission. Reuse verified RF4
identities/no readback. One restrictive UDP STOP connectivity action if needed;
then ONE text Forward with an explicit exact pending-ID confirmation, existing
200ms timer STOP, actual central ACCEPTED then STOPPED, settled output-off tail,
raw correlation before scoped acceptance. No calibration/ASR/mic step is required.

The existing CLI supports this unchanged transport invocation (proposal for review;
not an instruction to run it unguarded or in an aborted session):

```bash
cd /home/kietnt/Projects/graduation-thesis-voice
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools/voice
python3 -B -u -m voice_control --text Forward \
  --udp 192.168.4.1:8765 --device-profile B_LITE_DEVICE \
  --udp-timeout .15 --vmoff-check stop
```

In a separately prepared operator launcher, the only plan changes are replacing
the Forward `--mic` acquisition with `--text Forward`, and removing the mic_idle
PASS prerequisite from that text-only step. Retain UDP STOP PASS, current admission,
live B/A interlocks and every per-kind marker. No automatic /confirm or START;
operator cancels incorrect/expired pending rather than retries.
Timer STOP is not guaranteed physical latency; preserve Monitor440ms fault/no clear
and compare START/STOP with proof expiry to avoid misattributing a timeout as active
STOP. This can accept only text→transport→central logical START/STOP, not microphone,
spoken STOP, physical motion or powered safety. No hardware execution or powered
approval is granted by this proposal; the previous aborted sessions stay closed.
