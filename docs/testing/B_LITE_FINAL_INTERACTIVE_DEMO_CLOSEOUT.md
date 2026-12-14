**Hardware addendum14December:** final image now operator-flashed/readback PASS;
scoped interactive HAND rehearsal recorded. See
[HAND closeout](B_LITE_HAND_INTERACTIVE_REHEARSAL_CLOSEOUT.md) for19 fresh sessions,
STOP evidence, unresolved soft incidents and precise unverified gates. The build-
only NOT FLASHED statements below describe the original software checkpoint.

# Final raised-wheel interactive demo —14/12/2026,16:00 Asia/Bangkok

**Software/host validation/one final STM32 powered build PASS. NOT FLASHED/new
hardware NOT VERIFIED.** No board access, microphone access, reset, flash, commit
or push by Codex. Deployment requires separate approval. Primary demo is actual
wearable HAND; persistent real-microphone VOICE is available with keyboard fallback.

[Final manifest](evidence/B_LITE/M9_2_VOICE/interactive_demo_20261214_01/final_manifest.json),
[offline operator runbook](B_LITE_FINAL_INTERACTIVE_DEMO_RUNBOOK.md),
[test receipt](evidence/B_LITE/M9_2_VOICE/interactive_demo_20261214_01/tests.json).

## STM32 policy, approved scope

- Explicit isolated build `B2_HAND_DEMO_MS=30000`; source default4000, bounds4..30
  whole seconds. HAND budget starts at the first Motion START for the authorized
  source session/intent, not at HAND mode selection. KEEP and a same-held-intent
  direction transition cannot renew it. New release/Neutral/press authorizes a new
  intent/budget after normal stationary gates. Mode may stay HAND indefinitely.
- VOICE remains4s with its existing5s PC/Bridge timestamp window/clock model.
  Existing90-degree turn completion is retained for HAND and VOICE; a turn may end
  before its cap. Incomplete VOICE turn at4s retains strict TIMEOUT fault handling.
- Only explicitly opted-in HAND and VOICE F/B normal duration expiry becomes a
  normal terminal after output-off/authority retirement and existing200ms
  stationary/1000ms settle verification. No automatic restart/renewal/replay.
  The legacy Motion API/default profiles retain their old strict TIMEOUT faults.
- Current-sample Monitor fault at a normal expiry boundary is checked using the
  real pre-expiry input/permit, after physical output-off and before disarm. Real
  Monitor, encoder, clock, communication and settle faults retain priority/latches.
  No blanket TIMEOUT suppression, hidden K0 or reset. Bounded-start cannot mint
  authorization; it still requires actual validated owner authority/generation.
- Hand authorization envelope≤31s, Voice≤5s, fixed per intent. All durations below
  uint32 half-range; wrap tested. Freshness120/160/200ms, startup440ms, Monitor
  thresholds, source exclusion, output200permille/CCR160 and explicit confirmation
  unchanged. No Bridge/Hand/common wire code, pins, clocks, gains or PC UDPv2 change.
- Retain the approved A-only/VOICE FORWARD startup assist exactly in behavior:
  first permitted PI cycle200permille, exit at Monitor A confirmation OR valid A
  target-speed first; held integral/current-feedback handover, B/Hand unaffected.
  Hardware efficacy/MOTOR-STARTUP-01 remains OPEN. No cross-coupled/heading tuning.

## Exact HAND interaction

**Holding dead-man through Neutral does not permit the next movement.** The
unchanged Hand firmware revokes its moved intent at valid Neutral and requires
a fresh release. First raw HIGH removes permission immediately; release and new
press qualify with the existing20ms debounce. Startup/revoke/mode-change/expiry/
communication interruption also require released valid Neutral then a new press.

Operator pattern: **gesture → Neutral/stop → release, wait stopped/Neutral → new
press in Neutral → next gesture**. Stay pressed while demonstrating one intended
motion. Existing valid direction-change paths still stop and wait for stationary;
they do not bypass release after Neutral or reset the30s budget. Four successive
directions do not require scripts, application restart, reflash or board reset.

## Persistent microphone PC

Installed in `/home/kietnt/Projects/graduation-thesis-voice`, not only /tmp:
`interactive.py`, `interactive_audio.py`, CLI `__main__.py`, bounded empty-ASR
handling in `audio.py`, and `tools/voice/demo.env`. No UDP codec/DeviceSession/
token/clock/source-age change. English strict grammar remains Forward, Backward,
Turn left, Turn right, Stop. Movement still needs `/confirm ID` within10s and
actual STM32 ACCEPTED; typed direction text is not an interactive movement input.

Continuous PCM capture and blocking whisper inference run in separate processes.
One owner runs UI/UDP KEEP50ms. STOP has a priority serial mailbox independent of
full result queues, including guard checks between ARM and START/after START ACK.
One latest clip/result, keys16/report32, histories/traces bounded. Old capture-start
barriers, sequence order and2s result age prevent queued movement replay. A new
movement heard while ACTIVE stops and discards it; say it again after stopping.

Worker death/failure stops or ceases renewal; capture progress lease500ms, inference
timeout2s default plus250ms busy margin. These are application watchdog assumptions,
not measured physical STOP limits or changes to UDP source300ms. No worker auto-
restart. Console output runs off the UDP owner; blocked/full logging fails closed.
`/pause` performs restrictive STOP before HAND mode; `/resume` only enables fresh
speech and clears no board fault. `/stop`, EOF and Ctrl+C remain restrictive.
Fallback `--keyboard-stop-only` recognizes speech while idle, then pauses ASR
routing during ACTIVE; keyboard STOP and core Voice4s remain available.

Spoken STOP depends on segmentation/inference/recognition latency and is not an
independent emergency stop. Keep the physical VM cutoff reachable. No real
microphone/device was opened during software work; operator VM-disconnected
speech preflight is required before relying on the actual room/microphone.

## Validation, isolation resolution, assets

- 12 HAND30/VOICE4/fault-priority cases,69256 checks each normal+ASan/UBSan;
  final-macro actual UART/output profiles0/1 normal+sanitizer195585/195413 checks.
  Normal expiry/fresh authorization/held no-restart, Neutral/deadman, fixed budget
  through direction changes, uint32 wrap, concurrent faults and settle failure PASS.
- Actual unchanged Hand core/codec688 checks each normal/sanitizer: successive
  four directions, held-through-Neutral rejection and fresh release/press PASS.
- Startup13/3031 checks and actual output gates both profiles normal/san PASS.
  Legacy strict Motion10/1100 each normal/san PASS, including strict TIMEOUT.
  Current backend/Hand/UART gates PASS;33 retained UDPv2 plus6 interactive actual
  STM32 platform integration cases PASS (virtual audio/network/peripherals).
- 27 new PC tests and83 existing PC regressions PASS. Covers STOP during ARM/START,
  stale/duplicate results, active command replacement, failure/timeout, confirmation,
  pause/resume, bounded queues, logging backpressure and no automatic restart.
- 21-versus27 isolation resolved: HEAD and current `.cproject` are byte-identical27
  profiles. The old test's count and allow-list predated M74/ICR PI consumers.
  Updated strict test checks every config against HEAD, exactly8 approved PI
  consumers/19 exclusions;5 negative/mutation tests catch leaks/duplicates/changes.
  Full original `make tests/pi_speed test sanitize` now PASS,20 cases/1956944 checks
  each. No config/source exclusion relaxed; earlier failure records retained.
- Restored pinned whisper.cpp v1.8.2 revision4979e04f… to persistent
  `/home/kietnt/Projects/voice-whisper-deps/whisper.cpp`, one CPU Release build via
  the existing script. CLI execution and tiny.en checksum921e4cf8…920b1f PASS.
  All assets local for wheelchair-b-lite with no Internet.
- Real CPU2 synthetic Stop WAV→“Stop!” and priority mailbox PASS while fake ongoing
  motion owner sent40 KEEP, intervals50.055–52.148ms (mean51.383). No hardware claim.
  Synthetic Forward→“Far away.” was correctly rejected by the unchanged parser.
  Do not call this perfect ASR or real-mic acceptance; no model/engine/grammar change.

One final STM32 powered target build, jobs1/no warnings: **36308 bytes** SHA256
`20640400518ec36a87b76fa3944b1218dc963358ef16aba52cee612309640607`.
Exactly4 STM32 production files changed from startup candidate (ICRMotion and
MotionControl C/H); PI/startup implementation retained. Root27-profile config
unchanged; only isolated target adds approved HAND30 flag. Snapshot remains88words.
No Bridge/Hand target build. New firmware/mic physical acceptance remains pending.

Exact rollback **35820 bytes/c5613f36…ddf2cca**, original startup-assist manifest,
ELF/map and all previous evidence preserved. It is still an unflashed candidate;
its old4s expiry latches after settle. For that fallback, explicitly STOP before4s.
Choose any rollback deployment before the demo under separate approval; never
automatically reflash/reset between modes. Ground/standalone/full B2, active
cross-source STOP, full powered safety, Motor A efficacy remain OPEN/deferred.
