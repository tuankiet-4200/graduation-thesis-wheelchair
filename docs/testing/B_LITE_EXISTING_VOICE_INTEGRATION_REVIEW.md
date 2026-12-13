# Existing Voice → B-Lite: minimum integration review

13 December2026, `develop`. **Review/proposal only**, no implementation, tests,
build, hardware access or flash. Voice is an existing tested workstream, not a
new MVP. This supersedes the prior proposal to start a Vietnamese dry-run from zero.
Dead-man STOP scoped Hardware PASS and four-direction physical motion remain
accepted. Active communication-loss remains **PENDING / DEFERRED**, not rescheduled.

## Baselines actually inspected

Voice repository `/home/kietnt/Projects/graduation-thesis-voice`, clean
`feature/voice-whisper`, commit `16db48ab75d24496ba17f5bcdaa3c67262192a66`.
Its README/V5_1 docs and source agree with the operator's accepted baseline:

- whisper.cpp v1.8.2 pinned to `4979e04f5dcaccb36057e059bbaed8a2f5288315`, tiny.en;
  English only. Strict five-command grammar and existing audio/WAV/mic adapters.
- FORWARD/BACKWARD have continuous=true and no distance; turns have angle_deg90.
  Movement confirmation10s is consumed before OPEN/START. Recognized STOP and
  local `/stop` bypass confirmation. Parser/ASR/confirmation must be reused.
- V5.1 JSON requests OPEN/START/KEEP/STOP/CLOSE, UDP8765, bound peer/session/request,
  no automatic reconnect/replay; nominal KEEP100ms, UDP response timeout150ms.
- Historical Fake Bridge integration72/72 PASS is documented and operator-accepted;
  AST inspection finds72 test methods. **No rerun or new PASS claim.** Fake lease
  500ms is in `fake_bridge.py`, not a real motor safety guarantee.

The documented external `/tmp/voice-whisper-deps/whisper.cpp` executable/model paths
are not present here at review time. This does not invalidate the completed ASR
work. Locate the existing installed artifacts when preparing execution; do not
automatically download/rebuild/rebenchmark. The setup script's old-j4 recipe is
not invoked, particularly given the prior OOM constraints.

Wheelchair baseline is the current B-Lite/wire3 and retained combined candidate:
`evidence/B_LITE/BRIDGE_UART_RECOVERY/software_20261213_01/final_manifest.json`.
Hand remains the already-verified Mount V2 image. Existing Motion/Monitor/PI,
encoders, UART repair, motor pins/gains/cap and recorded physical results are reused.

## Reuse versus actual integration gaps

| Layer | Reuse | Minimum actual work |
|---|---|---|
| PC Voice | `core.py` parsing/confirmation behavior, `audio.py`, grammar, model, cancellation/STOP | Device transport/profile/UI/output-label glue; no ASR rewrite or retraining |
| PC UDP | `pc_protocol.py`, `udp_transport.py`, peer/request/session validation and no replay | Explicit real-device response profile, truthful completion/revocation handling and KEEP scheduling |
| Bridge UDP | Existing `voice_udp_protocol.c` strict JSON/schema checks and bounded nonblocking `voice_udp_listener.c` | Connect validated requests to B-Lite UART owner and derive replies from STM32, rather than LOCAL_ONLY/INHIBITED |
| Bridge Wi-Fi | Existing STA/networking and ESP-NOW code | One shared Wi-Fi initializer/interface owner, fixed-channel coexistence and bounded socket polling |
| STM32 | ICR session/sequence/freshness/revocation, `icr_mode()`, existing backend/output gate | Explicit source selection/admission, Voice idle/new-confirmed-intent semantics and correlated UART results |
| Motion | Existing four targets, closed-loop90-degree turn, Monitor/PI/encoder protections | Preserve limits; explicitly resolve continuous semantics versus existing4s bound |

### Why this is not just enabling UDP

`firmware/esp32_bridge/main/CMakeLists.txt` selects only `app_b_lite.c` in the Lite
branch. The UDP source files are currently compiled only in the separate inhibited
bring-up branch. That existing server deliberately rejects START/KEEP, reports
modeOFF/active0 and returns STOPPED/LOCAL_ONLY without consulting STM32.

Current `icr.c` schema accepts COMMAND from HAND only; Voice source enum4 exists
but is insufficient. `icr_lite.c` receive/tick, gateway receive and
`ICRMotion/Src/icr_motion.c::eligible()` also explicitly require HAND. Mode function
exists but no active HAND/OFF/VOICE operator selector is wired into this path;
current boot selects HAND with authority inhibited until its release/press proof.
Do not invent GPIOs or assume the mock's physical switch exists.

PC response validation currently requires `kind=MOCK_ONLY`; OPEN requires
AUTHORIZED/token, START requires ACCEPTED/current active ID and KEEP requires
CONTINUING/token. A blind pass-through or Bridge-only ACK will either be rejected
by PC or falsely imply central authorization. Do not copy FakeSTM32 authority into
Bridge or present a local STOP ACK as motor STOP.
Some Session/UI output labels are also hardcoded MOCK_OUTPUT/MOCK_ONLY. Change
only their device-profile presentation as needed, not the tested parser,
confirmation consumption or STOP bypass behavior.

## Proposed smallest integration contract

1. **STM32 is the sole selected-source/motion owner.** One HAND/OFF/VOICE selection;
   nonselected movement reports cannot authorize or refresh the selected source.
   HAND is accepted only from its ESP-NOW ingress; UDP never impersonates HAND.
   STOP from either valid ingress remains restrictive and priority, regardless
   of selected source. No automatic HAND↔VOICE fallback.
2. **Explicit operator mode selection, outside speech grammar.** For the shortest
   demo path, propose a small Bridge USB-console service command, forwarded as a
   mode request to STM32. STM32 first inhibits/revokes and accepts the selection
   only with existing stationary/safe prerequisites; returns its actual selection.
   Mode change retires old intent/context, never clears a hard fault or STARTs.
   This avoids assuming new switch wiring. Preserve current safe HAND boot for
   minimum impact; Voice always needs explicit selection. OFF remains restrictive.
   This is a proposal, not a new approved wire format or implemented selector.
3. **Keep V5.1 request schema and five English commands.** Add an explicit device
   response/client profile while preserving the existing MOCK_ONLY profile/tests.
   New device acknowledgements must correlate to actual STM32 admission/result,
   not UDP receipt. Keep existing token syntax only as a bounded compatibility/
   freshness handle tied to central context; it is not a second motor grant system.
   No Grant/Epoch, Atomic Closure or work-budget architecture is reintroduced.
4. **Small UART additions, documented before coding.** Current STATUS carries
   state/fault/command but not selected mode, request acknowledgement or terminal
   reason. Minimum mode/result reporting must convey selected source and correlated
   intent/request/outcome. Prefer additional UART-only message types in the retained
   codec/layout; keep HAND-facing STATUS unchanged. Exact schema/version compatibility
   needs review before implementation; do not overload sensor-age/unused fields
   silently. No redesigned UART transport or parallel owner.
5. **No cached command renewal.** Only a fresh validated PC START/KEEP with current
   context and advancing request can generate Voice source proof. Preserve the
   original causal beacon/source age; do not keep restamping a cached Voice command
   every20ms. Reconnect, STOP, mode change, reset or timeout requires a new user
   recognition/confirmation/START; OPEN or KEEP cannot restart movement. Voice
   idle readiness is explicit quiescent source proof, not fabricated Hand GPIO.
6. **Truthful terminal events.** Reuse STM32's turn-once completion. PC KEEP must
   handle a correlated normal completion/limit/STOP as terminal, not demand perpetual
   CONTINUING or restart the90-degree target. Keep uncertainty/error behavior for
   missing/mismatched replies. Immediate STOP bypasses confirmation; only central
   inhibition/result justifies confirmed STOP. ASR latency is never a physical
   emergency-stop guarantee; the independent cutoff remains.

This preserves one central runtime and existing paths rather than deploying the
Voice repository's older firmware/complete fake authority implementation.
Keep the two repositories separate; use the existing PC package in its repository,
and change active embedded code only in the wheelchair repository.

## Three compatibility decisions that must stay explicit

**Timing:** nominal KEEP100ms can be retained initially, but the current CLI schedules
the next KEEP100ms *after* the preceding reply, so actual packet period is100ms+RTT.
Minimal PC glue should schedule from send time with no catch-up replay/burst.
B-Lite admits beacon≤120ms, expires at160ms, receive200ms and has20ms queue/40ms
sample limits. Do not replace these with the fake500ms lease. A compatibility
handle can retain the STM32 clock proof issued with a response; an echoed old
proof must not be replaced with the gateway's newer clock when forwarding.
Test actual request/reply budgets and delayed packets before selecting the precise
adapter mapping. If100ms cannot meet the retained limits, report that blocker and
review only the sender cadence; do not increase safety timeouts or hide silence.

**Continuous semantics:** the live Motion backend both config-validates max_run_ms≤4000
and requests4000ms; authorization envelope is5000ms. Therefore forwarding Voice
continuous=true does not produce indefinite forward/backward motion. The shortest
safe first bench integration retains that bound and reports a truthful terminal
limit, without auto-repeating START. That is a scoped integration step, **not full
acceptance of longer continuous Voice operation**. If the final demo requires
continuous movement beyond4s, an explicit separate runtime-policy decision is
necessary before claiming the requirement met. Do not silently change the approved
Voice design, disable the cap or repeatedly restart Motion/Monitor on KEEP.

**Network coexistence:** `rl_init()` and `ap_sta_init()` both initialize Wi-Fi;
do not call both independently. Current Hand/Bridge ESP-NOW is fixed channel6.
Recommend one shared STA initialization and an AP configured on that same2.4GHz
channel for the first integration. The actual AP/channel must be established
before hardware deployment; credentials are local configuration, never evidence.
No channel retune or Hand rebuild is assumed. Nonselected HAND traffic/loss must
not renew Voice liveness; review RF-availability routing so normal absence does
not masquerade as Voice source loss, while true bridge capacity/driver/integrity
faults still inhibit globally. Keep socket work bounded/nonblocking with the one
UART owner and STOP-first queue.

PC CLI currently processes one utterance/invocation and its ACTIVE loop accepts
terminal `/stop`, not another mic utterance. Keep that tested behavior for the
first transport integration; do not claim always-listening spoken STOP during
active motion. If that is required for the demo, reuse its audio worker/parser
with a small active-STOP routing change; keep immediate local `/stop` and do not
add blind background KEEP or implicit movement confirmation.

## Shortest concrete implementation roadmap

**Next single task: M9.2 Voice-to-B-Lite adapter, SOFTWARE-ONLY.**

1. Freeze the small source/mode/result/freshness/device-response contract above,
   explicitly retaining4s for initial bench scope or resolving the longer continuous
   requirement first. Record the operator source-selection entry; no assumed pins.
2. In one focused implementation, connect existing UDP validation/listener to
   Bridge's UART owner; add selected-source Voice admission/result reporting on
   STM32 and the real-device transport/completion glue in the existing PC package.
   Keep ASR/model/grammar/confirmation and Hand unchanged. Do not merge old firmware.
3. Test only affected seams: real PC codec/client↔production Bridge C parser↔actual
   ICR/Motion with output shims. Cover HAND/VOICE competition, STOP from either,
   stale/duplicate/delayed KEEP, source silence, reset/session retirement, held/no
   auto-resume, turn-once/completion and lost ACK. Run relevant C normal/sanitizer
   regressions and affected PC tests; no ASR/model/Android benchmark rerun or new
   fake-controller campaign. Existing72/72 baseline remains recorded separately.
4. Build Bridge + both STM32 profiles sequentially-j1 when that software task passes.
   Retain exact Hand artifact if HAND wire/RF compatibility is verified. Otherwise
   report the demonstrated dependency before rebuilding it. Produce one combined
   manifest with both repository identities and changed-source provenance.
5. Then prepare a short operator-led Voice VM-OFF integration check before any
   approved powered bench: exclusive modes, confirmed START, STOP, timeout/no-replay,
   reset and completion. Reuse Hand physical4/4/Dead-man STOP evidence; target only
   changed arbitration/transport safety, not repeat the old mapping campaign.

No hardware action is scheduled by this review. Active-loss remains deferred;
software Voice integration may proceed without it, but deferred essential safety
cannot be marked PASS or waived for ground/full acceptance. MOTOR-STARTUP-01 and
full B2 remain OPEN. Physical90-degree accuracy still needs appropriate model/
geometry validation later; the existing software turn target alone is not that proof.

Review evidence/source hashes:
`evidence/B_LITE/VOICE_INTEGRATION_REVIEW/review_20261213_01/source_review.json`.
No Voice repository files, firmware, runtime parameters or original evidence changed.
