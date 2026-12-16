# Left/Right only — one persistent microphone, proposal for separate approval

New session: `evidence/B_LITE/hardware/m9_2_voice/powered_turns_persistent_v3_20261216_01/`.
**NOT APPROVED/NOT RUN. Keep VM physically disconnected.** C0 requires a separate
explicit approval record for exactly this session/two planned STARTs. Previous
remaining-direction campaign approval is consumed; its ABORT remains intact.

[Backward closeout](B_LITE_VOICE_POWERED_BACKWARD_CLOSEOUT.md) supports no repeat
Backward. Retain deployed RF4, clean indoor V3854c032c/tag, all old evidence,
artifacts/checkpoints. No firmware or Voice/VAD changes, build/flash/reset/readback,
commit/push. No actual device/microphone/network/hardware execution by Codex.

## Feasible existing runtime, one acquisition

Unchanged `--interactive-mic --console human` starts capture_worker/arecord and ASR
workers once. On Left central COMPLETED, explicit **/pause** disables command
admission, issues restrictive idle STOP and clears pending context. Capture and
worker health continue; no process restart/recalibration. After an independent
live settled gate, explicit **/resume** restores listening with a fresh audio
boundary; it does not ARM or replay movement. Right needs a NEW spoken intent and
its own explicit displayed `/confirm ID`. No stdin injection, automatic confirmation,
automatic resume or device START is implemented by the operator supervisor.

The observer rejects wrong/repeated intent, early resume (including queued events
with pre-gate timestamps), unaccepted/repeated confirmations, any non-COMPLETED
turn ending, worker error/timeout/recovery, repeated READY/startup and extra START.
A keeps per-stage count/target/generation guards: zero START before C3, at most one
Left, then only after Left COMPLETED/paused/settled at most one Right; total2.
This is a sampled guard, not prevention of every prohibited manual input reaching
central before detection. Follow the sequence; never confirm an additional command.

One READY avoids a second startup/calibration exposure; it does not guarantee that
the initial calibration passes or establish the physical source of the previous
noise estimate. The same bounded calibration/DC/saturation checks still apply.
If the initial READY fails, cut VM/end; no retry or tuning in this campaign.
Persistent capture is software process lifetime, not motor motion persistence.

RIGHT/A and LEFT/B are vehicle sides, viewed from the rider position. Turn Left:
RIGHT/A+30RPM forward, LEFT/B−30RPM reverse. Turn Right: RIGHT/A−30RPM reverse,
LEFT/B+30RPM forward. Existing A raw/electrical sign normalization remains.
Existing90deg encoder/odometry completion and pivot-contribution checks must report
actual central **COMPLETED**; STOP/LIMIT/fault do not establish completion. Raised
wheels do not prove a90deg physical ground turn, odometry calibration or slip.

## Unchanged safety and timing

Secured stable fixture, both wheels raised/unloaded, no rider/ground travel,
cables/hands/clothing clear, independent physical motor-power cutoff immediately
accessible. Keep reviewed source/fuse/wiring/protection; changed/unknown setup
blocks power. USB/logic can remain supplied when VM is cut.

Explicit confirmation10s, mic startup/ASR and health bounds, STOP priority,
heartbeat50ms, UART120/160/200/queue20, source proof/age, Monitor440ms, PWM160,
Voice4s and90deg turn rules remain unchanged. One fixed600s/3000sample host capture,
no extension. One fixed180s app operator budget for BOTH turns; require210s capture
budget before app,110s before permitting Right. These are host evidence bounds,
not motor deadline increases. Each settled check retains7s off plus current5s
inhibited/stationary admission. No long notes until after VM disconnect/A+B close.

Any unexpected behavior, fault, wrong wheel direction, one-wheel failure, non-
COMPLETED result, microphone failure, stale telemetry or ABORT: **cut/disconnect
motor VM immediately**, use `/stop` if possible/Ctrl+C PC if needed, end A/B,
return Home, preserve raw first cause/actual exits. No /resume recovery after an
error, additional movement, reset, retry, re-arm or original ABORT deletion.
The sole planned /resume is after successful Left PAUSED and RIGHT GATE PASS;
it is never a fault recovery permission. Do not run normal ending to disguise abort.

## Complete A/B/C command order — only after separate powered approval

Keep all commands available before Wi-Fi switch. Run each block separately and
read expected output. All scripts set the Voice cwd, demo.env, PYTHONPATH, model/
Whisper binary and exact session themselves. Sources62/RF4 receipts/artifacts,
model/binary, scripts/configuration are pinned; do not alter them or use old markers.

**C0 — Terminal C, Home, VM disconnected.** Verify physical fixture/cutoff/source.
Metadata-only Bridge by-path usb0:2→ttyUSB1, Hand distinct usb0:4→ttyUSB0, fuser
free, source/model/tool paths and empty pc/once guards. No serial open or ST-Link
probe/reset/readback. Enter PREPARED; require SOURCE/USB PREFLIGHT PASS.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_persistent_v3_20261216_01/terminal_c0.sh
```

**B — Terminal B, VM still disconnected.** One console open/readiness5s/one mode
request; require FRESH ACTUAL VOICE ACK PASS and heartbeat. Leave B open.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_persistent_v3_20261216_01/terminal_b.sh
```

**A — Terminal A, VM still disconnected.** Start fixed capture, wait at least6s
fresh off/settled samples. Leave A running through disconnection/tail.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_persistent_v3_20261216_01/terminal_a.sh
```

**C1 — Terminal C, VM disconnected.** Fresh admission, one AP connection and
powersave off check. Actual idle STOP must return STOPPED/VOICE/IDLE/active0/empty
token/exit0. Enter PASS only after checking it.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_persistent_v3_20261216_01/terminal_c1.sh
```

**C2 — Terminal C, manual VM ON only at prompt.** Recheck fixture/raised wheels/no
rider/cutoff. Connect VM manually once; no twitch/motion allowed. Enter VM_ON;
require POWERED IDLE PASS (at least3s live idle plus existing admission).

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_persistent_v3_20261216_01/terminal_c2_powered_idle.sh
```

**C3 — Terminal C, ONE persistent application for both turns.**

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_persistent_v3_20261216_01/terminal_c3_turns.sh
```

1. Wait the single READY. Say **Turn left** once. Require TURN_LEFT/90deg pending;
   confirm the actual displayed ID once within10s (normally `/confirm 1`).
2. Observe A forward/B reverse. Require actual central COMPLETED and both wheels
   stopped. Keyboard /stop/cutoff always available; if used, abort and record fallback.
3. **Type `/pause` once after COMPLETED.** Require PAUSED with confirmed STOP.
   Remain quiet and wait. Do not say Right, confirm or resume during the gate.
4. Supervisor requires a fresh post-pause snapshot within the unchanged1s freshness
   bound,7s off tail, existing current5s settled gate, exactly one generation/START,
   no fault/new error and sufficient capture budget. Wait **RIGHT GATE PASS**.
5. **Type `/resume` manually once**, wait LISTENING. Same microphone stays open;
   there is no second READY/calibration. Say **Turn right** once, require TURN_RIGHT/
   90deg pending; confirm the actual displayed ID once (normally `/confirm 2`).
6. Observe A reverse/B forward. Require actual central COMPLETED and both wheels
   stopped. Then **`/quit`**. No third intent or confirmation.
7. Require app exit0, second fresh off snapshot/7s off/settled gate and exactly2
   STARTs/generations. Enter a short PASS only if BOTH physical directions/stops
   were correct and no abnormality occurred. Expected TWO TURN SESSION FINISHED.
   Long physical descriptions wait until C6 below, after capture closure.

If Left succeeds but Right fails, preserve Left evidence independently; do not
finish/retry Right in this campaign. Cut VM and end. Any resumed-after-error path
invalidates the planned sequence; never use /resume to bypass a failed gate.

**C4 — Terminal C, immediately after C3.** Script checks both central COMPLETED/
settled artifacts and aggregate operator PASS, retains off tail and current gate.
At Settled output-off PASS, **physically disconnect motor VM**, check both stopped,
enter VM_DISCONNECTED. Keep3s post-disconnection telemetry. Require
TAIL/DISCONNECTION RECORDED; acknowledgement time is not an instrumented cutoff.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_persistent_v3_20261216_01/terminal_c4_disconnect.sh
```

Then **Ctrl+C A, followed by Ctrl+C B**. Preserve raw interruption status; normal
operator_finished marker distinguishes planned closure. Budget/fault ABORT stays ABORT.

**C5 — Terminal C, VM remains disconnected.** Return Home.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_persistent_v3_20261216_01/terminal_c5_home.sh
```

**C6 — Terminal C, after A/B closed, normal ending only.** Record actual wheel
observations/COMPLETED or fallback cause for each turn; do not invent timestamps.
After an abort, preserve an honest separate note instead of bypassing this guard.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_persistent_v3_20261216_01/terminal_c6_observations.sh
```

**Offline inventory — Terminal C**, including after abort; exclusive output,
no automatic hardware verdict:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_persistent_v3_20261216_01/offline_review.sh
```

Review raw hashes/source identity, both intended speech/manual confirmations,
ARM/START/KEEP/COMPLETED per session, exactly2 STARTs/generations, target/encoder/
PWM signs, pause/settled/resume chronology, no wrong/out-of-gate intent, proof/
terminal timing, counters and final off/disconnection tail before further tests.
Do not infer general recognition, loaded motion or physical ground angle.

## Offline preparation evidence

Focused tests exercise the retained V3 Interactive owner with fake workers/device
transport for Left COMPLETED, explicit pause,7s simulated settled interval, manual
resume, fresh Right speech/confirmation, Right COMPLETED; same workers throughout,
no automatic ARM/START during pause/resume. Segmenter boundary flush retains its
calibration. Observer tests cover early/queued resume, wrong/repeated intent,
angle/confirmation/START, non-COMPLETED results and worker failure/timeout.

The full mocked operator sequence uses real scripts with serial, programmer CLI/
decoder, Voice Popen, Wi-Fi tools, physical power and tty inputs simulated; sockets
forbidden. Exactly one fake microphone app/READY and2 fake STARTs/COMPLETED events.
No microphone recording or hardware acceptance from mock tests.
[Mock receipt](evidence/B_LITE/hardware/m9_2_voice/powered_turns_persistent_v3_20261216_01/mock_dry_run_final.json).
