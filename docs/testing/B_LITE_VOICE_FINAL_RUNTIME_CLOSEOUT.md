# Final PC Voice runtime stabilization —16 December2026

**Installed in `/home/kietnt/Projects/graduation-thesis-voice`;178/178 relevant PC
regressions PASS, including localhost UDP/device simulation.** No actual microphone,
physical UDP/device, firmware edit/build/flash/reset, commit or push by Codex.
Current RF4 HAND checkpoint83314ff9/demo-hand-rf4-observed-v2 stays unchanged.
[One offline operator acceptance command](B_LITE_VOICE_FINAL_RUNTIME_RUNBOOK.md).

## Exact observed failure

Retained original `vad_startup_fix_20261215_01/home_mic_4nEfZL/events.jsonl` remains
FAIL, unchanged. Startup warmup70 frames/1.4s plus calibration400ms reached READY
~2.069s after app STARTUP.41 completed transcripts/7 pending/5 local confirmations,
30 rejects and10 incomplete clips were saved. Four movement intents and spoken
STOP were actually observed by the operator, local MockSink scope only.

First fatal exception: ASR/AudioError/inference timed out. Old Whisper invocation:
`whisper-cli -m tiny.en -f utterance.wav -l en -t2 -bs5 -bo5 -ng -nt -otxt -of ...`.
One fresh child per clip, cancellation/progress polling50ms, deadline2s; output and
stderr go to temporary files, avoiding pipe deadlock. At timeout it killed then
waited for the child and every AudioError ended the ASR worker, triggering owner
fail-closed. Old cleanup wait was not explicitly bounded; old timeout evidence
omitted child PID/exit/stdout/stderr. The exact CPU/backend/OS cause of the slow
last inference cannot be recovered from this log. No proof of a leaked process,
physical network latency, VAD cause or mandatory engine change follows.

Sequences34–40 were seven2s caps with83–98/100 voiced-energy frames. There was no
endpoint quiet interval before the cap; seq36's correctly parsed Forward was
safely incomplete. Actual PCM of that period was not saved: sustained speech,
background sound and other input causes cannot be separated. The pre-roll was
100ms including40ms onset, leaving only60ms before onset. That is a limited
leading-context margin, not proof of truncated phonemes. Byward/Parkwood/to left/
turned right remain strict grammar rejection; no fuzzy repair added. Clearly
non-speech `(clears throat)` joins the existing exact noise-marker whitelist.

## Minimal implemented policy

- Typed InferenceTimeout records PID, argv, elapsed/budget, exitcode and last2KB
  diagnostics after kill/reap. Cleanup wait200ms; failure to reap is unrecoverable.
  Failed output is discarded even if an output file happened to be created.
- Exactly one possible idle-utterance recovery per application lifetime. The ASR
  worker publishes pending before restrictive STOP and waits for owner ACK using
  the original500ms idle-health budget, without refreshing it while waiting.
- Owner decides **before STOP processing/retirement**. Client must be absent (no
  ARM/START/active or unsettled transport), not blocked/paused/failed, healthy,
  first recovery, cleaned-up child, consistent timeout/STOP serial context.
  No current-PC session authority is inferred from a UI label. This is not proof
  of global physical standstill; STM32's central checks remain independent.
- Clear pending, discard queued/failed audio, advance genuine source barrier,
  require a new quiet boundary/fresh utterance/explicit confirmation. Never retry
  the failed utterance or automatically START. Last result/clip slots are bounded;
  source timestamps and sequence barriers cover late Queue feeder delivery.
- After ACK, capture must observe consecutive endpoint quiet200ms within1s;
  discard utterance tails completely. No quiet => fail-closed. An observed late
  voice_since boundary cannot cancel this recovery gate. Waiting is shown in UI.
- ACTIVE, outstanding ARM/START, uncertain/blocked/paused state, concurrent STOP,
  capture/genuine worker failure, unsafe cleanup, missing ACK and any second
  inference timeout remain fail-closed: best-effort STOP/cease renewal/no replay.
- No authority/deadline changes. Inference2s, original idle500ms/busy timeout+.25s,
  startup5s, age2s, confirmation10s, KEEP50ms, Voice4s and transport untouched.

Live UI uses actual capture/ASR flags: LISTENING, RECORDING, RECOGNIZING,
PENDING/current ID, ACTIVE, STOPPED, BLOCKED and recovery/quiet wait. Status only
changes from actual state, sampled/redrawn at most5Hz. PENDING overrides background
activity and retains typed input. Short rejection/stale/incomplete toasts are
limited to one per2s and rendered in place; background markers stay silent. Full
JSON retains every transcript/reject/incomplete event, including previously
invisible incomplete noise windows. No fake spinner, dropped required evidence,
automatic confirmation or blocking status work in the UDP owner.

Pre-roll200ms gives160ms leading context before unchanged40ms onset. Endpoint200ms,
cap2s, startup stabilization and RMS threshold unchanged. A longer pre-roll may
increase clip-start-to-owner time because its timestamp includes more context;
this is not an acoustic latency improvement. Capped clips/tails still cannot
create movement; microphone and keyboard STOP retain priority.

## Offline benchmark and measured scope

Nine installed tiny.en/CPU/thread2 runs on two retained short speech clips and
one retained quiet clip, one trial/config/clip,2s cap; no microphone or network.

| Options | Two speech results | Quiet result | Elapsed seconds (three files) |
|---|---|---|---|
| beam5/best5 baseline |forward / forward|BLANK_AUDIO|1.073 /1.085 /1.116|
| beam1/best1 candidate |forward / forward|BLANK_AUDIO|1.009 /1.026 /1.053|
| beam5/best5 no-fallback |forward / forward|BLANK_AUDIO|1.061 /1.078 /1.128|

Greedy saved~60ms/~5–6% on these files; no-fallback had no clear benefit. Small
unannotated sample/order/runtime variance cannot establish recognition accuracy
or rare timeout behavior. **Keep existing Whisper options**, model, English and
five-command grammar. No new dependencies/downloads.

Retained real-log completed ASR1.005–1.155s, median1.056; end→ASR start.110–.699s,
median.230; end→owner1.123–1.807s, median1.309; clip start→owner1.601–3.434s,
median1.989. Recorded spoken STOP seq3 was~1.643s clip start→local processing.
Those are prior actual **local** measurements, not UDP/STM32/physical STOP latency.
No new human microphone or physical STOP measurement follows from this patch.
The1s-class encoder/inference remains; live feedback is not a promised instant
spoken STOP. Keyboard and independent physical cutoff remain necessary fallbacks
for future separately approved vehicle operation.

## Verification and changed files

Installed complete suite:178/178 PASS in25.828s =153 retained cases +25 new.
Includes all48 previously omitted UDP/device-module cases, using only localhost
simulated peers and existing `tests/icr_lite/build/voice_host_server`; no firmware
or host-binary rebuild. All changed behavior tests pass without actual microphone.

New cases cover isolated/repeated timeout, killed/reaped child, unverified cleanup,
missing ACK, ACTIVE/ARM/START/uncertainty, concurrent STOP, stale/queued speech,
new confirmation, original health bounds, actual status priority/rate, TTY input,
quiet boundary/tail rejection and pre-roll. A full subprocess app uses fake
arecord/Whisper, deliberately injected first timeout and a socket constructor
that raises; it recovers idle, then accepts only fresh explicit LOCAL confirmation.
Existing pending/noise/barrier, startup PCM/saturation, short voiced energy,
capped STOP, fail-closed worker, independent heartbeat, logging and grammar tests
remain. No host result is represented as current vehicle acceptance.

Changed PC files relative to tools/voice: `voice_control/audio.py`,
`voice_control/interactive_audio.py`, `voice_control/interactive.py`,
`voice_control/operator_console.py`; new `tests/test_final_runtime.py`;
`docs/FINAL_RUNTIME.md`, `docs/MIC_RUNTIME.md`, PC PROJECT_STATUS. Existing tests
were not removed or weakened. No UDP/session/protocol/core/grammar file changed.
Main repo adds this closeout/runbook/evidence and essential Voice status notes.

Evidence: `docs/testing/evidence/B_LITE/M9_2_VOICE/final_pc_runtime_20261215_01/`
(namespace retained from task start). Source preimages/diff, original-log hash,
metrics, benchmark, complete test output and installed hashes are retained.
Earlier internal test attempts are preserved separately; the final installed
suite is the authoritative result. All original failures/PCM and HAND checkpoint
are unchanged. Next is one~6-minute operator Home-Wi-Fi offline MockSink run;
powered/physical integration still needs its own review and approval.
