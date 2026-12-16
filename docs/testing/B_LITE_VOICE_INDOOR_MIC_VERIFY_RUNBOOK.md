# One short offline microphone verification — latest indoor VAD candidate

Prepared only; no microphone/hardware execution by Codex. Session:
`evidence/B_LITE/M9_2_VOICE/indoor_offline_mic_verify_20261216_01/`.
Current approved indoor correction stays unchanged. Current PC source/checkpoint/
Whisper binary/model hashes are pinned; both existing Voice checkpoints retained.

## Operator offline check

Home Wi-Fi as already returned; no Wi-Fi action/Internet needed. VM stays physically
disconnected; no Terminal A/B, mode command, USB access, UDP or device authority.
Close ended clients so only this microphone app runs. Retain current device/gain/
position, use ordinary indoor background and natural voice; do not tune or speak
artificially louder. Measured PCM gain was0.19; the launcher records actual gain
before/after read-only and never sets it. Current startup requires a quiet speech
boundary, not an absolutely silent room.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
export PYTHONDONTWRITEBYTECODE=1
python3 -B docs/testing/evidence/B_LITE/M9_2_VOICE/indoor_offline_mic_verify_20261216_01/run_operator.py
```

Require the app's **LOCAL MOCK — NO UDP / NO MOTOR** and READY. The exclusive
run_once directory permits one attempt; failure is retained and never retried.
Microphone process budget90s, plus bounded setup/cleanup; existing app startup5s,
ASR2s, source audio age and all app guards unchanged. No automatic resume/restart.

Perform this one short sequence promptly:

1. Allow READY and3s ordinary background without speaking; no spurious pending.
2. Say **Forward** once. At PENDING, say a **short natural Stop**. Require LOCAL
   STOP and pending cancellation, without typing a confirmation or /stop.
3. Say **Go back**, require BACKWARD pending, then type exact **`/cancel`**.
4. Say **Left**, require TURN_LEFT pending, then `/cancel`.
5. Say **Right**, require TURN_RIGHT pending, then `/cancel`.
6. Say ordinary **Stop** while idle, pause, then one more ordinary **Stop**.
   Require two LOCAL STOP events.
7. Finish **`/quit`** for normal exit0; do not Ctrl+C for the normal completion path.

No movement confirmation is needed for this check. Wrong recognition, missing
short STOP, calibration/worker failure or watchdog timeout: preserve this single
run and stop; do not adjust settings or retry. Operator Ctrl+C/nonzero exit and
supervisor90s interruption stay distinct from a spontaneous worker failure.

Outputs: run_once/events.jsonl, started.json, actual gain metadata, actual exit/
supervisor reason. Human stdin/display stays direct, no tee. Offline review checks
startup stats, exact transcripts/parse/pending IDs and cancellations, three LOCAL
STOPs caused by the spoken utterances including the pending short STOP, separately
from any /quit/Ctrl+C cleanup STOP, exit/worker health and no FAIL_CLOSED.
These are microphone runtime observations, not statistics, acoustic STOP bounds,
central STOPPED or physical-motor acceptance. No automatic acceptance is emitted.

## Subsequent spoken Voice VM-OFF integration — plan only

Only after offline microphone evidence is reviewed, prepare ONE new operator device
session. Do not reopen the completed text session or old ABORT sessions. Reuse
verified RF4 identities/accepted text START-STOP scope without rebuild/readback/
HAND retest; pin unchanged PC source hashes and initialize all evidence parents.

- Prepare all A/B/C commands while Home; one AP visit at most. Fresh actual VOICE
  ACK, fresh snapshot-only capture/current5s output-off admission and existing
  console/source/fault/output guards. No old ACK/tail as fresh authorization.
- A necessary restrictive idle UDP STOP may check the new connection; record it
  as fresh-session connectivity, not another acceptance campaign.
- Persistent microphone on real device UDP: Forward pending→exact /cancel with
  no START, then short spoken STOP while idle requiring actual central STOPPED/
  IDLE/active0/token empty, normal /quit. LOCAL MockSink does not satisfy this step.
- Fresh current admission, then ONE spoken Forward using the existing PTT
  `--mic --vmoff-check stop` path: Enter start/end recording, inspect transcript,
  exact explicit /confirm ID. Require actual ACCEPTED then200ms timer STOPPED.
  Do not wait for spoken ASR STOP while active with VM absent: Monitor440ms and
  all communication/Voice4s bounds stay intact. No persistent-mic timer hack.
- Fresh settled output-off tail, close A/B, return Home and correlate raw proof/
  START/STOP/counters offline. Preserve any genuine fault or interrupted status.

This plan tests spoken acquisition/pending/confirmation and logical device START/
STOP under VM-OFF, plus idle spoken device STOP. It does not accept active acoustic
STOP latency, physical motor behavior, powered or ground safety. Active spoken
STOP/motor rehearsal needs separately reviewed powered scope; no powered approval
or further microphone optimization follows from this plan.
