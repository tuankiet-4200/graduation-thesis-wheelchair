# Normal VOICE:10 movement chức năng PASS, intentional mode rejection tách riêng

Review session `voice_normal_W4g3kf` và prior failure `voice_normal_OaBNA3` từ raw
normal app logs. Không pcap/SWD/serial/firmware access, không tạo launcher mới.
[Correlation/files SHA256](evidence/M10_VOICE_TERMINAL_FIX/normal_ten_review_20261221_01/correlation.json)
được tái tạo bởi `review.py` cùng thư mục.12 original files giữ nguyên, archive local
36980bytes full restore/hash PASS theo EVIDENCE_RETENTION; archive không thay file gốc.

## Outcome từng movement

| Confirm | Intent | Actual terminal | PC START→STOP send(ms) | STOP RTT(ms) | Central report interval(ms) |
|---|---|---|---:|---:|---:|
| 1 | Forward | STOPPED |1893.877|40.003|1931|
| 2 | Backward | STOPPED |1837.173|26.717|1860|
| 3 | Left | COMPLETED |—|—|1748|
| 4 | Right | COMPLETED |—|—|1736|
| 5 | Forward | LIMIT / RUN_LIMIT |—|—|4017|
| 6 | Forward | STOPPED |2975.454|25.167|3005|
| 7 | Left | COMPLETED |—|—|1733|
| 8 | Backward | STOPPED |1988.414|23.321|2008|
| 9 | Forward | STOPPED |2335.948|32.246|2359|
| 10 | Forward | STOPPED |2548.376|29.763|2578|

Exactly10 START requests/10 actual ACCEPTED, each preceded by a fresh ARM and
manual confirmation event, distinct client sessions/tokens.5Forward/2Backward/
2Left/1Right;6STOPPED/3COMPLETED/1RUN_LIMIT. Terminal IDLE/active0/empty token.
START RTT19.324–43.805ms; STOP23.321–40.003ms. Central report intervals are elapsed
RESULT/STATUS report values, **not exact physical motor START/STOP durations**.
RUN_LIMIT report~4s agrees unchanged cap; that command is not an explicit STOP PASS.
Expected signed targets/encoders are not independently measured in these PC-only
logs; correct physical directions/stops come from operator observations and retained
previous instrumented scoped acceptance. No ground-angle/current/thermal claims.

## STOP origins và feedback

Six STOP terminals closely follow ASR `Stop.` worker completion and priority mailbox,
with speech audio overlapping the movement.5clips begin entirely after START send.
Confirm6 STOP clip1918.022→1920.022 straddles STARTsend1918.0897 and is capped/
`complete=false`; STOP is deliberately allowed as restrictive even when movement
would be rejected from that audio. Do not label it a complete short utterance wholly
after ACTIVE. ASR complete1921.0618 precedes STOPsend1921.0652 by~3.3ms.

STOP event is logged before TRANSCRIPT because mailbox has priority. Subsequent
DISCARDED_STALE_AUDIO follows retirement barrier, not a missed STOP. Logs strongly
support speech-triggered stopping and operator observations agree, but there is
no raw keyboard-origin record: simultaneous keyboard STOP cannot be excluded as
rigorously as in a proxy-logged campaign. Do not invent such an input inventory.
Shutdown STOP is later, separate session, after confirm11 mode rejection.

570 feedback acceptances across10movements; all wrongsession/source/request/context/
age/nonadvancing/elapsed rejection counters0. Max accepted age122.375ms (<300ms).
No UNCERTAIN or FAIL_CLOSED; no ASR timeout/recovery; worker exceptions/unhandled
null and both workers exit0. App actual exit **2** preserved, because final negative
mode test leaves BLOCKED, not because worker crashed. No overall clean-exit0 claim.

Without pcap/all receive timestamps, exact CENTRAL_STATUS max interarrival is NOT
available here. request_trace stores only first correlated reply, misses repeated
START-id STATUS. Derived first-reply gap max129.366ms is not full feedback cadence
or WCET. Do not copy previous session72.445ms as a measurement for W4g3kf.

## Intentional confirm11 và mode transitions

`/confirm11` response: request1, REJECT/REJECTED/WRONG_MODE, modeHAND, IDLE,
active0/tokenempty. Transport trace exactly **one ARM**, zero START/KEEP. This is
source isolation working, **not ACTIVE feedback silence**. Existing emit catch
also issues best-effort restrictive STOP and CLOSE; these untraced cleanup packets
are not new STARTs and do not prove a fresh central readiness check.

The refusal is Bridge-local (`vbl_receive` mode check), epoch0/report0. It proves
no Voice grant/START, **not fresh central MODE ACK or stationary proof**.10accepted
STARTs independently prove actual centralVOICE at their authorization points.
Final shutdown STOP ACK actually reports **centralHAND/IDLE** with epoch
b2b154ade584bbe7/report1985310. Operator reports stationary switches both ways and
HAND movement. Exact individual transition times/ACKs and reported switch-back to
VOICE are not separately recorded in these normal logs; do not fabricate MODE_RESULT
or claim the final recorded ACK is VOICE. Previously verified stationary switching
scopes remain reusable; no repeat campaign required for this limitation.

Misses:5INCOMPLETE_UTTERANCE (cap/clipped_tail) +3REJECTED_TRANSCRIPT (unsupported
characters), no movement authorized from them. Operator attributes pronunciation;
without retained PCM cannot establish pronunciation vs segmentation/background.
No VAD/Whisper change is justified by this review.

## Comparison with prior OaBNA3

Same normal app, profile/runtime powersaveOFF/readinessSTOP PASS in both. OaBNA3
one Forward ACCEPTED (START RTT138.828ms) then actual UNCERTAIN feedback silence
~1.10s after confirmation; PC last checked1667.196537 vs last accepted1667.046513,
gap **150.024ms**, beyond148ms guard.28acceptedfeedback, discard counters0,
maxacceptedage150.718ms; later speechSTOP returns VOICE/IDLE but **BLOCKED remains**.
OaBNA3 raw failure/exit2 kept. No evidence that mode mismatch caused its silence.
No per-hop pcap/source cause localization in either session. Ten successes cannot
cancel the prior actual active failure or establish statistical reliability.

## Current PC behavior — UX opportunity, not firmware fault

In `Interactive.key('/confirm')`, any nonactive outcome after confirm enters
`blocked=True` and retires the context. This combines known ARM-only mode refusal
with ambiguous START/communication failure. `poll()` has no mode subscription,
so switching boards does not clear PC state. Current `/resume` manually clears
paused/blocked if workers healthy and no active client; it does not itself query
central mode. No auto-recovery code is implemented in this task.

[Small PC-only UX proposal](M10_VOICE_MODE_MISMATCH_UX_PROPOSAL_VI.md) separates the
known no-START case; source/retained-log classifier characterization3tests PASS.
No firmware/deadline/runtime modification, no hardware operation or new launcher.

## Practical thesis demonstration assessment

**Controlled functional demonstration is supported**, with physical cutoff,
operator supervision, no rider and existing limits. VOICE all directions/STOP/
turn completion/RUN_LIMIT and source rejection are evidenced at protocol level;
physical motion and stationary switching/HAND operation are operator-observed.
Do not label communication reliability solved: prior ACTIVE failure remains relevant.
Use known normal startup/mode procedure; on genuine UNCERTAIN/BLOCKED cut VM, review,
no automatic retry/resume. No new exhaustive campaign or powered repetition solely
to obtain a clean final status. Ground90° accuracy, loaded operation, IWDG/WWDG and
obstacle protection (STM32_OBSTACLE=0) remain outside acceptance/deferred scopes.

Recommendation: accept practical VOICE functional scope for controlled thesis demo,
retain intermittent communication risk explicitly; review/approve PC-only mode UX
before implementing it. HAND improvements remain HOLD pending that VOICE decision;
no automatic transition to Hand optimization in this task.
