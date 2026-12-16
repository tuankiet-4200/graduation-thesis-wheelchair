**16December indoor VAD checkpoint — partial live microphone observations retained.**
Local tag `demo-voice-pc-indoor-v3` resolves the source checkpoint; V1/V2 tags and
archives remain unchanged.203/203 software tests and seven retained PCM utterances
(including3 STOP) PASS. Actual offline mic: READY69 warm/89 total frames,1688 startup
rail samples handled, noise.002408622/threshold.008/ceiling.020. Forward/Left/Right/
Go back each produced a correct pending intent;3 LOCAL MOCK confirmations. Backward
pending4 remained unconfirmed when launcher90s operator budget expired. Actual exit2
and90.094081s preserved; first_exception/unhandled_timeout null, workers exit0.
Only STOP event is shutdown Ctrl+C/EOF, not spoken STOP. Full live spoken STOP
verification INCOMPLETE. Capped/rejected/stale transcripts retained; no statistical
recognition reliability or physical motion acceptance. Retain implementation; no
further VAD optimization/broad recognition rerun. Next is a separate spoken VM-OFF
session with fresh checkpoint hashes/actual ACK/current telemetry and existing
200ms timer STOP, never reuse old ACK/ABORT. See root main-repository handover and
`docs/testing/VOICE_PC_INDOOR_V3_CHECKPOINT.md`. Older states below are historical.

**16December indoor calibration correction — software/retained-PCM verified, not live hardware accepted.**
Actual44s PCM at measured gain0.19 reaches READY84 frames under old and new policy.
Current fix separately admits prior failed ordinary-background calibration statistics:
retain required=max(base,2.5*upper_median), reject required>2.5*base (default.020),
and reject any calibration frame>=required. Never clamp or force READY. Default
base.008, median estimator, DC/saturation,120-frame/2.4s/app5s budgets, full fresh
calibration/reacquisition, onset/endpoint/pre-roll/ASR/confirmation/STOP/UDP unchanged.
203 full PC regressions PASS (196 retained+7 new); only old ceiling assertions
updated, no cases removed. New actual PCM+prior stats fixtures distinguish raw replay
from a synthetic warm prefix for statistics-only calibration testing. Offline saved
PCM ASR recognizes all four directional utterances and three STOP utterances at
base and prior-noise threshold. First base-threshold STOP includes a capped clip;
STOP priority is retained, incomplete motion remains barred. No general accuracy,
physical STOP latency or live integration acceptance inferred. Baseline V1/V2
commits/tags/archives untouched; this is an uncommitted working-tree correction.
Earlier no-more-tuning and 2x calibration-limit advice below is historical.

**16December operator update:** current code is retained without further tuning.
Quieter third session reached READY and correctly parsed Forward/Go back; two
confirmations expired without START. LOCAL STOP/App exit2 followed operator Ctrl+C,
workers exit0/no fatal failure. Two earlier calibration failures stay failures;
operator reports loud conversation during first noisy attempt. Candidate is
software-verified/offline microphone functional-observed with environmental
limitations. Prioritize Voice VM-OFF integration; see root CODEX_HANDOVER.md.

**16December calibration stability reacquisition:** before READY only, losing
DC/saturation stability discards the entire partial calibration and its stability
window. Require10 wholly new stable frames, then20 valid quiet calibration frames.
No process restart or audio reuse. The original absolute maximum120 frames/2.4s
sample time (including all attempts) and5s application startup watchdog remain;
initial stability is still required by frame100. Neither flush nor reacquisition
renews those limits. Persistent invalid input/noise remains fail-closed. This
corrects a reproduced startup-only edge case, not ACTIVE behavior or thresholds.
The original offline checkpoint/tag/archive remains recoverable and unchanged;
current working-tree correction requires a new operator offline verification.
196/196 PC regressions PASS (28 startup cases); no actual microphone or physical
UDP execution. The new failure fixture contains statistics only, not raw PCM.

**16December current runtime:** one safely idle per-utterance timeout may be
discarded after owner verification, fresh quiet boundary and pending invalidation;
ACTIVE/uncertain/repeated/capture/genuine worker failures remain fail-closed.
Actual RECORDING/RECOGNIZING and pinned PENDING status replace silent Listening;
short rejection/incomplete feedback and full JSON evidence retained. Pre-roll200ms;
startup/inference/authority deadlines unchanged. [Current6-minute local-MockSink
acceptance command and limits](FINAL_RUNTIME.md). Older instructions below are
historical where superseded; no actual microphone run by Codex.

**Startup correction15December:** reproduced actual400ms saturation/DC transient
is now excluded before calibration. Keep quiet for1–2s candidate stabilization
plus400ms calibration; READY only after valid input and worker health. Earliest
calibration READY1.4s/sample clock, latest2.4s if stability qualifies by2s; app
startup timeout5s/watchdogs unchanged. DCabs<=327.68 PCM, last200ms DC range<=262.144,
no samples at|PCM|>=32760; calibration instability reacquires only within the
original absolute2.4s budget; incomplete calibration is discarded. Original.008
base and2x/2.5 noise rule unchanged; brief voiced/transient calibration frames
also reject. Warm/calibration audio never reaches Whisper or pre-roll. These are
bounded candidate settings, not measured device settling or physical STOP latency.
Actual driver/hardware origin remains unknown. Do not rerun the old20-frame
startup_capture_proposal.py with this new startup state: retain it as historical
evidence. Next is one operator local-MockSink app run below, no UDP.

# Persistent microphone runtime,15 December2026

PC-only usability correction. UDPv2, authority protocol, grammar, audio age2s,
confirmation10s, KEEP50ms and firmware Voice4s are unchanged. Current deployed
RF4: Hand772608, Bridge811344, STM32 Option C38092. Earlier image identities in
B_LITE_DEVICE.md are historical. No hardware acceptance follows from PC tests.

The operator console owns stdin/redraw and shows only meaningful transitions.
Detailed JSON events go to an exclusive new `--event-log FILE`; do not pipe the
interactive console through tee. Noise/transcripts/normal KEEP do not scroll the
confirmation prompt. Partial keyboard input survives state-message redraws.
`--console json` is retained for machine-driven tests, with the same file evidence.

Blank audio and exact known non-speech markers are diagnostics only, not a new
command/barrier. Unsupported/ambiguous speech cancels a pending movement safely;
a different movement cancels without replacing it. Identical pending commands
neither renew the original10s deadline nor confirm. STOP/cancel/expiry/confirmed
START/resume still establish barriers using original audio/sample timestamps.
Movement cannot come from a capped clip or its tail before endpoint silence.
STOP can still be recognized from a capped clip and needs no confirmation.

Capture and ASR are separate processes. Health reads one atomic ASR deadline,
not a torn pair of busy/tick values; idle500ms and original inference budget
remain. First worker exception, component, monotonic times, process PID/exit
and health deadline are recorded; worker failure stops renewal and blocks motion.
The exact initiating cause of the retained first microphone failure cannot be
recovered retrospectively because the old code did not export its error queue.

Energy gating is not a speech classifier or emergency STOP detector. DC-removed
RMS, onset40ms, hysteresis60%, minimum voiced60ms, pre-roll100ms and startup stabilization before400ms
quiet calibration suppress silent inference. Calibration may raise the base RMS
threshold by at most2.5x; excessive startup noise fails closed before READY. No
adaptive noise learning during motion. Endpoint200ms and clip cap2s are candidates,
not microphone-validated values. Actual short spoken STOP sensitivity and audio
latency remain to be checked by the operator. Tiny.en/English/five intents retained.

One bounded JSON writer queue32 and console queue32 isolate owner timing. Evidence
backpressure or write error latches failure, stops/ceases renewal, and cannot be
reported as successful complete evidence. It cannot guarantee writing to a failed
storage device. The independent keyboard STOP mailbox is not queued behind a
confirmation or transcript. Normal shutdown drains the display and restores TTY.

## Home Wi-Fi local test — operator only

Keep VM physically disconnected. No Terminal A/B, ESP32 connection or mode ACK
is needed. Run from a real interactive Bash terminal, no tee. `--offline-mic`
selects MockSink explicitly and rejects `--udp` before creating workers/socket.
No socket is created; local confirmation is never STM32 ACCEPTED or ACTIVE.

```bash
cd /home/kietnt/Projects/graduation-thesis-voice
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools/voice
source tools/voice/demo.env
(
  set -e
  test -x "$VOICE_WHISPER_CLI"
  printf '%s  %s\n' 921e4cf8686fdd993dcd081a5da5b6c365bfde1162e72b08d75ac75289920b1f "$VOICE_MODEL" | sha256sum --check
  VOICE_HOME_DIR=$(mktemp -d /home/kietnt/Projects/graduation-thesis-wheelchair/docs/testing/evidence/B_LITE/M9_2_VOICE/vad_startup_fix_20261215_01/home_mic_XXXXXX)
  printf 'Evidence: %s/events.jsonl\n' "$VOICE_HOME_DIR"
  set +e
  python3 -B -u -m voice_control --interactive-mic --offline-mic --device-profile MOCK_ONLY \
    --console human --event-log "$VOICE_HOME_DIR/events.jsonl" \
    --whisper-cli "$VOICE_WHISPER_CLI" --model "$VOICE_MODEL" \
    --threads 2 --device default --asr-timeout 2 --vad-endpoint .20 --clip-cap 2
  VOICE_HOME_RC=$?
  printf 'App exit=%s\n' "$VOICE_HOME_RC"
  printf '%s\n' "$VOICE_HOME_RC" > "$VOICE_HOME_DIR/app_exit.txt"
  exit "$VOICE_HOME_RC"
)
```

1. Keep quiet during calibration; require `LOCAL MOCK — NO UDP / NO MOTOR` and
   `VOICE READY — Listening`. Stay silent20s: no transcript/JSON scrolling.
2. Say “Forward”. Require recognized text, FORWARD and `/confirm ID` or `/cancel`.
   Leave pending without confirming: silence/noise must not cancel it; repeating
   “Forward” must not extend its original10s. Observe expiration.
3. Say fresh “Backward”; type the exact current `/confirm ID`. Expect
   `CONFIRMED LOCAL ONLY — no UDP / no motor`, not central acceptance.
4. Fresh “Turn left” then “Turn right” while pending: cancellation, no replacement
   or automatic movement. Say a new command before confirming anything again.
5. Fresh pending command then say “Stop”; require local STOP without confirmation.
   Repeat with `/stop`, `/cancel`, and each of the five English commands. Check
   a naturally short spoken Stop. Do not use this mock as evidence of ACTIVE STOP.
6. While typing a partial `/confirm ID`, wait briefly: no noise scrolling/input loss.
   End with `/quit`. On BLOCKED/uncertainty, preserve the log; no restart/retry loop.

Review events.jsonl for worker first_exception/health deadline, original audio
start/end, ASR start/end, result age and capture-to-owner timing. Separate those
from UDP RTT and physical stop latency: this test contains neither. Note actual
misses/false positives and environment/device/distance; do not infer successful
recognition from synthetic regression PCM. Firmware and RF4 remain unchanged.
