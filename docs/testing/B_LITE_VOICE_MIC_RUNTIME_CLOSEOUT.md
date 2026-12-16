**15December follow-up:** operator offline startup home_mic_svr6X2 FAIL before
READY. Supplied PCM passes the unchanged Segmenter; no warm-up/threshold change
has been justified. Preserve failure and current production code. The proposed
next step is [one bounded capture-worker startup with exact PCM/statistics](B_LITE_VOICE_VAD_PCM_REVIEW.md),
not another full microphone controller rehearsal. This note supersedes the older
next-step guidance below; no new actual microphone acceptance is claimed.

# PC Voice microphone runtime correction —15 December2026

Implemented and installed in `/home/kietnt/Projects/graduation-thesis-voice`.
**Software133 tests PASS; actual microphone not run by Codex.** No RF4 firmware,
UDP transport/authority protocol/grammar changes, build, device operation, commit
or push. Next is operator local-microphone validation on Home Wi-Fi with VM OFF.
[Exact command and procedure](B_LITE_VOICE_MIC_RUNTIME_RUNBOOK.md).

Observed symptom → code cause → correction:

- Alternating stale discards: old owner canceled on every rejected transcript,
  even idle blank/noise, and advanced its barrier. Subsequent audio already in
  capture/inference then preceded that barrier.39 retained transcripts included
  20 stale discards:19 before-barrier cases and one genuine>2s age case. Only exact
  recognized non-speech markers now have no pending/barrier side effect. Invalid
  non-background speech still cancels an existing pending command; no movement
  from fuzzy/substring parsing. Same intent does not change deadline or ID;
  conflict cancels without replacing. STOP/cancel/expiry/START/resume barriers and
  original capture/sample timestamps are retained, not restamped on delivery.
- `[BLANK_AUDIO]` previously canceled `/confirm 1` after4.993s of its10s window.
  Noise now leaves that deadline/prompt intact. Pending expiry remains10s.
- Worker unhealthy: independently read busy_until/asr_tick allowed an inconsistent
  idle/busy health observation. A single atomic progress deadline replaces that
  predicate, preserving idle500ms and inference timeout+.25s budgets. The old
  first unhealthy event's exact initiating exception remains **unknown**: its
  one-slot error queue was not exported. Do not claim that historic failure is
  uniquely proved to be the race. New failure/final diagnostics drain the first
  published exception with component, exception class, message, monotonic times,
  progress deadline and worker PIDs/exit codes. Captured arecord exit messages
  include the child exit code. No watchdog weakening or worker auto-restart.
- JSON/transcript scrolling: bounded JSON writer and separate single-owner TTY
  input/redraw now isolate evidence from operator output. Console shows READY,
  recognized command/current confirmation ID, cancellation/expiry, actual accepted
  ACTIVE, STOP, terminal/fault/uncertainty. Blank/noise/repeated pending/routine
  transport are file-only. Cbreak redraw preserves typed input; Ctrl+C/terminal
  settings restored. Keyboard STOP mailbox bypasses full confirmation queue.
- Silent windows previously often reached2.5s cap (31/39 old transcripts). Capture
  now removes DC before RMS, uses40ms onset/60% hysteresis/min60ms voiced/pre-roll
  100ms and quiet400ms startup noise calibration (bounded2x threshold; too noisy
  fails before READY). Endpoint200ms/clip2s remain **candidate parameters**, not
  human-microphone validated. Capped clips and their tails are incomplete for
  movement until silence, but remain eligible for restrictive spoken STOP.

The exact whitelist contains observed bracket/music/chatter/non-speech markers;
it does not silently ignore arbitrary unsupported speech. This is energy gating,
not a trained VAD. Short actual spoken STOP sensitivity is unmeasured. Synthetic
80ms voiced input is retained in tests; this does not prove real pronunciation
recognition. A missed/slow acoustic STOP needs keyboard/physical fallback.

Changed PC files (relative to its `tools/voice`):

- `voice_control/interactive.py`: pending/barrier, explicit offline MockSink,
  evidence writer, health/console integration and first-cause reporting.
- `voice_control/interactive_audio.py`: health publication, error export,
  segmentation/complete-clip metadata and original stream timing.
- `voice_control/operator_console.py` (new): minimal stdlib TTY/input rendering.
- `voice_control/__main__.py`: human/json evidence options, candidate parameters,
  explicit offline no-network mode and early invalid-config rejection.
- `tests/test_interactive.py`: revised noise policy/health contract, capped STOP
  and ASR failure diagnostic expectations.
- `tests/test_runtime_usability.py` (new):19 focused cases.
- `docs/MIC_RUNTIME.md` (new), `docs/B_LITE_DEVICE.md`, PC `PROJECT_STATUS.md`.

Wheelchair repo: this closeout, new microphone runbook, essential superseding
notes in laptop/physical-integration runbooks and `PROJECT_STATUS.md`. Historical
logs/firmware/manifests are untouched. Pre-existing working-tree changes in both
repositories were preserved; no git restore/reset/commit/tag/push.

Verification:

- Installed production PC suite: **133/133 PASS** (114 retained+19 new),13.567s;
  [full test output](evidence/B_LITE/M9_2_VOICE/pc_runtime_usability_20261215_01/installed_tests.log).
- Pending noise/blank/deadline/identical/conflict/incomplete-utterance cases; true
  barriers/expired/late/reordered recognition and fake pending+ACTIVE STOP.
- Capture/ASR process tests use generated executable stubs, never actual arecord
  or whisper. ASR failure/timeout and capped STOP mailbox stay fail-closed.
- Full app subprocess with timed synthetic PCM, fake English ASR and a socket
  constructor that raises passes local confirmation/STOP/quit. No UDP possible.
  CLI rejects offline+UDP before starting workers. No simulated central ACCEPTED.
- PTY preserves partial `/confirm 1` over state redraw, suppresses noise output,
  priority `/stop` survives full input queue, terminal settings restored.
- Full JSON evidence persists diagnostics/noise; exclusive file refuses overwrite.
  Writer backlog is nonblocking/latches failure; fake ACTIVE KEEP still advances
  every50ms while writer is stalled, then failure ceases renewal. Queue failure
  cannot be reported as successful complete evidence. A failed disk cannot be
  guaranteed to save its own failure record; operator must retain partial files.
- Retained localhost/mock-device regressions use the existing host binary; no C
  or firmware build. This is not new current-RF4 hardware or firmware acceptance.
- Both old mic logs replayed with original timestamps, fake owner clock/no client:
  CJ2QYQ22 transcripts→3 justified stale discards/one pending; GIqFGU17→4/one
  pending. Noise never changes barrier or pending/deadline; remaining discards
  follow genuine boundaries/age. Legacy logs contain no saved PCM or complete
  flag: replay validates owner policy, not the new segmentation/acoustic result.

Latency scope: retained real audio ASR1.105–1.758s (median1.255), clip-end→owner
1.299–2.662s (median1.459), clip-start→owner2.647–4.479s. These are **before-fix
recordings**, distinct from STOP-only UDP RTT21.34ms and any physical stopping
latency. No after-fix human audio, spoken/physical STOP latency or powered Voice
acceptance is claimed. New events retain segmentation, ASR start/end, result age
and capture-to-owner fields for operator review.

Evidence directory:
`docs/testing/evidence/B_LITE/M9_2_VOICE/pc_runtime_usability_20261215_01/`.
It retains preimages, source diff, installed hashes, protected hashes, replay and
latency summaries. Prior mic logs and failed capture statuses stay original.
The historical integration preflight PC hash receipt is superseded for modified
modules; current-source preparation is required before a future approved visit.

Retain deployed Hand772608/Bridge811344/STM Option C38092 and current RF4 manifest.
HAND physical observations remain separate from incomplete instrumented motor
acceptance/limited communication reliability; no further HAND testing requested.
