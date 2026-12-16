**17December latest integration:** reviewed M9.2 Voice is merged into local develop
at5757e4af644f5f14102efea3b86b8dbd51677005. Accepted unloaded-wheel Voice four-direction/
active spoken STOP evidence does not close full-system/ground/safety requirements.
[Current merge closeout](../testing/M9_2_VOICE_DEVELOP_MERGE_CLOSEOUT.md) and
[prioritized M10 plan](../testing/M10_COMPLETION_PLAN.md) supersede older Voice-
deferred/merge-pending next steps below. RF4/V3 unchanged; no new hardware action.

**15December RF4 HAND closeout supersedes earlier pending-deployment advice.**
Hand772608/Bridge811344/STM32 Option C38092 deployment identity PASS; retain exact
firmware. Physical functionality observed; instrumented motor acceptance incomplete;
communication reliability limited. Baseline/rehearsal/passive admission failures
remain failures; no V1 rollback, HAND optimization or automatic hardware operation.
[RF4 checkpoint/restore](../testing/DEMO_HAND_RF4_CHECKPOINT.md), [HAND evidence closeout](../testing/B_LITE_HAND_RF4_WORKSTREAM_CLOSEOUT.md).
Current PC Voice runtime/microphone/VAD changes are outside this HAND checkpoint.

**15December final HAND architecture: RF4 two-stage freshness selected and implemented.**
Hand–Bridge uses issued challenge120ms/4 entries and strict post-challenge samples;
Bridge becomes RF freshness validator, forwards only new source reports with
actual STM32 STATUS proof. UART wire3/Option C38092/deadlines/output/Monitor/V2/
Voice remain unchanged. No callback-dependent TX gate, cached-command KEEP,
clock-offset inference or automatic restart. New Hand772608/f5dfbd47… and corrected
Bridge811344/d17b2971… built, NOT FLASHED;166 focused host executions PASS.
First Bridge build rejected for blocked K0 source proof in FAULT; minimal binding-
marker correction preserves central fault latches and manual fresh-input recovery,
extra Bridge build explicitly approved. Total Hand1/Bridge2/STM320 target builds.
308ms lost-STOP bound assumes timer0.99..1.01 and central service≤20ms; not measured
physical stopping or WCET. Source checks/immutable genuine proof bound queued frames.
Next separate operator Hand+Bridge deployment approval, one VM-OFF baseline then
separately gated raised-wheel rehearsal. Current deployed callback candidate still
failed baseline+7 soft expiries with no new STOP; no physical communication PASS.
No further callback micro-fix/first-incident campaign; V1 fallback preserved.
[Contract and full bound](../protocols/B_LITE_HAND_RF4.md),
[closeout](../testing/B_LITE_HAND_TWO_STAGE_CLOSEOUT.md),
[runbook](../testing/B_LITE_HAND_TWO_STAGE_RUNBOOK.md).
Prior Hand-wire3/Bridge-transparent/pending-trace instructions below are historical.

**15December RF callback correction SOFTWARE COMPLETE, NOT FLASHED.**
First-incident trace proves outgoing STATUS50ms callback timeout -> Bridge STOP,
then central retirement/proof expiry37ms later; physical callback delay cause OPEN.
Keep Option C38092 scheduling improvement/Hand771360/Voice/RF owner intact.
Bridge app only: timeout counters/retained single ticket no longer force STOP on
valid Hand proof; API errors, integrity and genuine central120/160/200ms freshness
remain fail-closed.122 focused host executions and one Bridge build808832 SHA
9c2a7283…3f33df PASS. New candidate needs separate manual deployment approval,
one VM-OFF120s baseline and separately approved raised-wheel HAND rehearsal.
No further first-event diagnostic, deadline tuning or automatic retries.
Powered HAND blocked; Voice physical integration deferred until stable HAND.
[Closeout](../testing/B_LITE_BRIDGE_RF_CALLBACK_CLOSEOUT.md),
[runbook](../testing/B_LITE_BRIDGE_RF_CALLBACK_RETEST_RUNBOOK.md).
Earlier immediate STOP-unresolved/incomplete deployment notes are historical.

**15December stackfix prior write PASS/full identity INCOMPLETE; resume readback only.**
853i38fg write0/all3 hashes PASS,boot25984+app704KiB byte match. Missing app87936
from0xC0000 and partition3072 at0x8000. Preserve both failed transports/raw;
no reflash/build/reset. New no-reset single-existing-stub readback tool9 host
tests PASS, hardware NOT RUN; one live MAC+23 missing reads, stop on error/no
stub. No deployment PASS until all3 regions verify. Hand/STM38092/Voice exact,
powered blocked; startup trace paused pending recovery review.
[Recovery](../testing/B_LITE_BRIDGE_STACKFIX_READBACK_RESUME.md).

**15December diagnostic stack regression correction COMPLETE; NOT FLASHED.**
Failed808832/2da0ad47… deployed then real bridge_trace stack overflow/reset loop;
not original STOP evidence. Confirmed Xtensa1-byte stack type meant1024 not4096
bytes, masked by host shim. New actual4096/static record+line/scalar scratch;
canary enabled, schema/STOP/communication/Voice/STM38092/Hand771360 unchanged.
50 focused evaluations/one Bridge build PASS. New BIN808832 SHAce99b123…69dce2;
size alone cannot distinguish. Next separate manual Bridge-only approval, VM-OFF
startup and one first-event capture; powered blocked, no retry/cold-boot campaign.
[Correction/evidence](../testing/B_LITE_BRIDGE_TRACE_STACKFIX_CLOSEOUT.md),
[updated runbook](../testing/B_LITE_BRIDGE_FIRST_INCIDENT_RUNBOOK.md).
Old artifacts/raw/V1 retained; prior4096-byte claim for failed candidate incorrect.

**15December bounded Bridge first-incident trace COMPLETE; NOT FLASHED.**
67 focused evaluations/one Bridge build808832 SHA2da0ad47…5057d5 PASS. Diagnostic
arm once, first STOP producer/context freeze, post-UART finite checksum export
via static idle logger; transport/Voice/deadlines/safety unchanged. STM38092,
Hand771360/old Bridge806384/V1/raw preserved. Next separate deployment approval,
manual Bridge-only MAC/full readback VM OFF, one automatic first-event trace.
No fast operator reaction/cold-boot/diagnostic loops or powered continuation.
After first hardware record prioritize concrete fix or explicit fallback.
[Closeout](../testing/B_LITE_BRIDGE_FIRST_INCIDENT_CLOSEOUT.md),
[offline runbook](../testing/B_LITE_BRIDGE_FIRST_INCIDENT_RUNBOOK.md).
Older trace-proposal-only notes below historical; powered HAND remains BLOCKED.

**15December Option C38092 deployed/readback PASS; functional baseline FAIL/powered BLOCKED.**
334 verified88+45 pairs: service max4/RX3/residence3ms,64/tail0; retain runtime.
soft/resync/STOP/session each+8; no new UART/parser/overflow/START/hard fault.
Gate line20 at tick172310 is comm_hold1. Seven cached new expiry events follow
Bridge STOP23–56ms; saved-versus-initiating timing cannot be uniquely resolved
without pre-STOP qualification. soft9 overwritten. Need Bridge STOP producer/
RF or UART-parser reason; no justified functional firmware correction.22 core
normal/san characterization evaluations PASS, no production edit/build/device
access. Proposed bounded Bridge first-STOP trace only, not implemented/approved
for deployment. No RX tuning/deadline changes/rollback or powered retry.
[Evidence and scoped next step](../testing/B_LITE_HAND_OPTION_C_FRESHNESS_HARDWARE_REVIEW.md).
Hand/Bridge/Voice/V1/artifacts retained; older deployment-pending advice historical.

**15December approved Option C implemented/76 focused host executions/ONE STM32 build PASS.**
Candidate38092/1bfef681…e5e647 NOT FLASHED; deployed37980 remains rejected powered.
Fixed64 bytes, partial carry with original timestamps; lightweight per-byte
time/error/off-state checks and full restriction at packet/revoke/error/control
boundaries.98-byte two-step host counts200→6 full restrictions,410→22 PI-stop;
models not MCU WCET. Source/mode/dead-man/STOP/rearm/deadlines/Monitor/PI unchanged.
Only3 STM32 files changed; Hand771360/Bridge806384/Voice/common and V1/37524/37980/
raw evidence preserved. Next separate deployment approval then one VM-OFF120s
zero-new-incident gate and conditional raised-wheel HAND rehearsal. No extra cold
boots, hardware/flash/reset/commit/push. Voice hardware and full safety deferred.
[Closeout/artifact](../testing/B_LITE_HAND_RX_RUNTIME_CLOSEOUT.md),
[offline operator runbook](../testing/B_LITE_HAND_RX_RUNTIME_RUNBOOK.md).
Earlier scope-awaiting-approval/NOT IMPLEMENTED statements below are historical.

**15December RX37980 deployed/readback PASS; functional readiness FAIL; powered BLOCKED.**
Raw334 pairs: soft+737/resync+736/session+737; service max23ms/RX max21ms against
whole-loop20ms. Per-byte full motor restriction work amplified by frame extension;
fresh recovery then another service failure churns sessions. No new UART/parser/
overflow or sampled hard fault. Six focused normal/sanitizer characterization
executions PASS, no production change/build. Recommend contained STM32-only C
simplification: fixed64 RX, lightweight per-byte guards, full effects at state/
safety/control boundaries, all existing deadlines/rearm/Monitor retained. Proposal
only; implementation needs scope approval and eventual deployment separate approval.
Hand/Bridge/Voice and V1/37524/37980 artifacts/raw evidence preserved. Console boot
fragment anomaly separate OPEN; no physical reset count inferred. Do not execute
the old37980 powered continuation. Voice hardware deferred.
[Evidence and exact proposal](../testing/B_LITE_HAND_RX_RUNTIME_REGRESSION_REVIEW.md).
Earlier NOT FLASHED/next-powered statements below are historical.

**15December STM32 RX frame-completion candidate: targeted fix/HOST/ONE BUILD PASS; NOT FLASHED.**
Quiet/live comparison raw192+192 verified: quiet8 soft/61084ms, live4/59266ms,
no new Bridge STOP/UART/parser/overflow/fault. Quiet residence event10904ms before
endpoint excludes polling as necessary cause; single pair does not prove polling
helps. Reproduced valid HELLO+Hand98-byte burst cut at64, deferred tail exceeding
20ms under modeled17ms service intervals. Current STM allows only partial-frame
completion, at most49 extra/113 total and only while elapsed RX<20; original
per-byte freshness/CRC/STOP/service/Monitor gates retained. This fixes a demonstrated
scheduler mechanism, not proof of every physical incident or all end-to-end delay.
New frozen45-word companion records queue/tail/phase/proof metrics; snapshot88/wire
unchanged. Only STM runtime/diagnostics +builder metadata changed. Hand771360,
Bridge806384/common/Voice/PI/Monitor/classifier preserved. Core/console14, tail20,
HAND76, shared Voice16/default UART16 host executions and decoder2 tests PASS.
Exactly1 STM32 build37980 SHA3868e2fb…dab505/no warnings; currently deployed37524
candidate/V1/raw preserved. No hardware/flash/reset/commit/push. Mode double input
root remains unverified: mode_seq counts allocations, timeout preserves it;
context rejection/overflow/late-result characterized, no speculative Bridge edit.
Next after separate deployment approval: STM32-only +ONE released-Neutral120s
VM-disconnected gate, then conditional wheels-raised rehearsal. No repeat generic
comparison/cold-boot campaign; Voice hardware remains deferred.
[Closeout](../testing/B_LITE_HAND_RX_FRAME_CLOSEOUT.md),
[manifest](../testing/evidence/B_LITE/HAND_INTERACTIVE_V2/rx_frame_completion_20261215_01/final_manifest.json),
[exact operator runbook](../testing/B_LITE_HAND_RX_FRAME_RUNBOOK.md).

**15December HAND V2 responsiveness deployment/readback PASS; communication readiness remains BLOCKED.**
Operator Hand flash_hand_hgy_qh8r and STM32 flash_drg_bjs1 verify exact771360/
37524 artifacts; Bridge retained. First capture_nc6w_8mp:277 raw snapshots/276
companion/832 CLI verified. Operator tilted with VM disconnected: TURN_LEFT START
291383, FIRST_FAULT291825 (+442ms), B2_MONITOR/MM_STARTUP_FAILURE, both encoders0;
outputs off,22 refreshes, fresh retirement RX11/beacon39ms, comm_soft44 unchanged
through motion. Actual induced Monitor fault, not automatic regression/physical
motion evidence; original FAIL retained. Communication32→44 splits7 residence,
2 initiating proof expiry,3 saved-proof expiry after Bridge STOP;6 Bridge-origin
STOPs need trigger attribution. service_max17 is not byte-residence/WCET. UART/
parser/overflow unchanged; peer IDs stable. Hand serial40 valid calibrated Neutral
rows; no classifier tuning justified. Proof path latency/central queued bytes are
confirmed restrictions; unique physical/Bridge/SWD cause unresolved. No firmware
edit/build/flash/reset/commit/push. Frozen artifacts and906 input files preserved.
Next ONE released-Neutral VM-disconnected quiet60s vs live-polling60s comparison;
no powered continuation until communication gate reviewed. Voice software ready,
hardware remains deferred. Earlier NOT FLASHED/next-powered statements historical.
[Review](../testing/B_LITE_HAND_V2_READINESS_COMM_REVIEW.md),
[targeted operator diagnostic](../testing/B_LITE_HAND_V2_CAPTURE_INFLUENCE_RUNBOOK.md).

**Latest14December HAND V2 stability/responsiveness supersedes old deadline/identity advice.**
No immediate demo deadline. Full live Hand identity PASS; V2 already hardware-
observed held four directions, but readiness soft incidents persist/unique cause
unresolved. New14/12deg +Neutral40ms/direct-transition recovery candidate host/
paired builds PASS, NOT FLASHED. True safety revocation/fresh re-arm retained;
stationary200/UART120/160/200/Monitor/PWM/Voice unchanged. Bridge kept exact.
Next: separate operator deployment approval, targeted cold boots VM-OFF, conditional
raised-wheel rehearsal. No automatic hardware/flash/reset/commit/push or V1 rollback.
Voice remains deferred until HAND stable. Preserve V1/V2/raw artifacts.
[Current closeout](../testing/B_LITE_HAND_V2_RESPONSIVENESS_CLOSEOUT.md). Older UNVERIFIED/17:00 statements are historical.

**Operator update14December: demonstration deadline is17:00 Asia/Bangkok.**
Recover HAND V2; rollback to V1 is NOT approved at this time. Next: one full-live
Hand readback (zero cache reuse), then controlled cold boot of all3 boards with
VM physically disconnected, fresh HAND ACK/calibration/Neutral/dead-man/link/
source readiness. Only after baseline passes: one powered wheels-raised rehearsal.
Use existing diagnostics; no repeated broad host campaign. Any concrete software
fix remains targeted; any new firmware deployment needs separate approval.
No Codex hardware/flash/reset/commit/push. Voice mic rehearsal still outstanding.
Older16:00/immediate-rollback recommendations below are superseded.

**14December V2 hardware blocker:** Hand identity UNVERIFIED; only saved write
PASS plus partial readback/transport failure. Unsupported second PASS withdrawn.
STM32 V2 verified,815 snapshots zero authorization/START; no new hard/Monitor fault.
Mode ACK exists, late UART warning not uniquely attributed. No demonstrated source
logic defect;5 separately compiled retained-Bridge/V2 host cases PASS, RF/boot
coverage gap retained. No firmware changes/build. Next single full-live Hand read
+released-Neutral readiness; otherwise exact V1 rollback for16:00, separate operator
approval. Bridge/PC unchanged; V1/all failed evidence preserved.
[Review](../testing/B_LITE_HAND_INTERACTIVE_V2_HARDWARE_REVIEW.md),
[commands](../testing/B_LITE_HAND_INTERACTIVE_V2_HARDWARE_RECOVERY_RUNBOOK.md).

**14December HAND Interactive V2 — software/host/one paired build each PASS, NOT FLASHED.**
Hand+STM32 opt-in, Bridge image unchanged. Continuous control through genuine
Neutral, separate new motion intent; current fresh direction waits for stationary
200ms, no500ms dwell/queue. Safety revoke/expiry still needs release/new press;
90deg no held auto-repeat. Urgent first-press Neutral marker race fixed; physical
~2s cause OPEN. Source/Monitor/PWM/Voice4/UDPv2/assist unchanged. New STM3236588/
858589eb…ffdb0d +Hand771232/83bc0586…fe1425,64 coupled platform executions and
focused core/classifier/cap/fault/Voice/V1 regressions PASS. Current hardware remains
verified V1; new paired deployment needs separate approval. No hardware/commit/push.
[Closeout](../testing/B_LITE_HAND_INTERACTIVE_V2_CLOSEOUT.md),
[runbook/V1 rollback](../testing/B_LITE_HAND_INTERACTIVE_V2_RUNBOOK.md).

**14December interactive HAND hardware checkpoint:** final36308 image deployed/
readback PASS,19 fresh sessions F6/B8/L2/R3 without script/board restart per operator,
dead-man release STOP confirmed on secured raised-wheel bench. STOP217–3831ms;
no sampled hard fault. Soft incidents+41 unresolved; all saved STOPs before central
160/200ms expiry. Release/Neutral/new press required;~2s initial wait cause OPEN.
30s expiry,90deg completion, new Voice/mic/assist hardware/full safety remain unverified.
Local demo-hand-interactive-v1 checkpoint/tag authorized, no push or new software/
build/hardware work. [Closeout](../testing/B_LITE_HAND_INTERACTIVE_REHEARSAL_CLOSEOUT.md).

# Active implementation roadmap — B-Lite, 12/12/2026

**Latest14December16:00 interactive demo: software/host/final STM32 build PASS, NOT FLASHED.**
HAND30 per intent (direction transition cannot renew), VOICE4/90deg; normal expiry
opt-in only HAND/Voice F/B, off/retirement/settle preserved, real faults win.
Actual Hand needs release/Neutral/press after Neutral/expiry/revoke; no reset/scripts
between directions. Startup assist retained, Bridge/Hand/common/PC UDPv2 unchanged.
Persistent mic app: independent capture/ASR processes, owner heartbeat50, priority
STOP, confirmation/stale-result/failure guards and keyboard fallback. v1.8.2/tiny.en
restored persistent/checksum PASS. Focused current gates PASS;21/27 obsolete
isolation assumptions fixed strictly/full PI PASS. One36308-byte20640400…9640607
build/no warnings; exact35820 c561 rollback retained. No hardware/mic/flash/reset/
commit/push. Primary HAND; real mic/new physical validation pending, deployment
needs separate approval. Ground/standalone/full safety deferred.
[Closeout](../testing/B_LITE_FINAL_INTERACTIVE_DEMO_CLOSEOUT.md),
[offline runbook](../testing/B_LITE_FINAL_INTERACTIVE_DEMO_RUNBOOK.md).

**Latest14December A-only Voice FORWARD assist: software/host/one STM32 powered build PASS, NOT FLASHED.**
First permitted cycle200permille; exit at Monitor A confirmation OR valid A>=target
first. One-shot/held integral/immediate PI handover/no double dt; B/Hand unchanged.
Original440ms/Monitor/UART120/160/200/20percent/4s/STOP/source gates retained.
13 focused cases×normal/san, actual output profiles0/1×2, PI20/1956944 checks×2,
current Hand/backend/output gates and33 UDPv2 tests PASS. Legacy isolation21 vs
existing27 profiles fails/documented; no claim old wrapper passed. One jobs1
35820-byte c5613f36…ddf2cca build/no warnings, no hardware/flash/reset/commit/push.
Bridge/Hand/PC unchanged. Bounded startup candidate, efficacy unverified. Next
after separate deployment approval: powered STM32-only and one FORWARD18, sample
mismatch/A lead/overshoot. Preserve closed loss gate/both-wheel observation;
no transport redesign/PI campaign. Motor A/startup/explicit STOP/full scopes OPEN.
[Closeout](../testing/B_LITE_M9_2_STARTUP_ASSIST_CLOSEOUT.md),
[retest](../testing/B_LITE_M9_2_STARTUP_ASSIST_RETEST_RUNBOOK.md).
Earlier proposal-only directions below are historical.

**Latest14December UDPv2 hardware: Bridge deployed/full-readback PASS, source-loss scoped PASS, both-wheel physical Voice motion observed.**
Exact c8ba16ba…806384-byte Bridge/retained STM32 profile2;533 snapshots/1068 CLI
exit0. Confirmation timeout no requests; real loss START→STOP282ms with47.512s
safe tail/no restart. Gate CLOSED; no repeat VM-OFF batch. Powered authorized
440ms until B2_MONITOR/STARTUP_FAILURE FIRST_FAULT6944387, source still fresh
(RX16ms/beacon32ms, comm_soft unchanged). Both wheels visibly rotated per operator;
A startup delayed in encoder trace. FORWARD18/explicit STOP remains INCOMPLETE,
physical observation is separate. Original fault capture status preserved, not
operator interruption; exact trip wheel mask/speeds unavailable.
Next proposal ONLY, needs separate approval: Voice FORWARD A startup floor at
existing200permille/CCR160 until genuine confirmation/original440ms window ends,
retaining all deadlines/Monitor/STOP/cap4s and Hand/B outputs. No new Voice transport
optimization or PI matching campaign. Review made no production/build/hardware/
reset/flash/commit/push changes. Motor A startup/MOTOR-STARTUP-01 OPEN; physical
explicit STOP/cross-source STOP/microphone/full B2/ground not accepted.
[Fault review/minimum proposal](../testing/B_LITE_M9_2_VOICE_SESSION_HARDWARE_REVIEW.md).
Earlier deployment/next-trial directions below are historical.

**Earlier14December Voice session architecture software PASS; Bridge built once, hardware pending at that checkpoint.**
PC UDPv2 ARM500/source-generation age300 heartbeat50 -> bounded Bridge publisher50
with genuine UART proof, central ACCEPTED/guards/Monitor/4s/source exclusion intact.
STM32/Hand unchanged. Explicit new trust contract, no per-KEEP proof roundtrip.
33 actual platform tests/32 native executions/68 PC and retained regressions PASS.
New Bridge806384 bytes c8ba16ba…47872ba, NOT FLASHED. Logical460/610 plus service/
drift: conservative482/632 Bridge-ms under documented1%/20ms assumptions; not
physical STOP measurements. Next separate deployment approval then one essential
VM-disconnected loss gate and one powered pulse, no old diagnostic campaign/tuning.
[Closeout](../testing/B_LITE_M9_2_VOICE_SESSION_CLOSEOUT.md),
[runbook](../testing/B_LITE_M9_2_VOICE_SESSION_RETEST_RUNBOOK.md).


**Latest14December hardware retest: corrected Bridge deployed PASS; async cadence observed, sustained Voice FAILED.**
Trial1 one actual START162ms/source845757+160, KEEP3 admitted but ACK absent;
KEEP4 not admitted. Trial2 READY/session retired, consistent with source deadline;
START locally STALE_SESSION/no new START, exact retirement cause unsampled.
Profile2/output enabled, no new hard/Monitor fault, neither motor visibly rotating.
Don't repeat current powered trials. Need approval of bounded Voice source-session/
Bridge publisher proposal; PC source age300ms/ARM500ms, central UART160/RX200 kept,
logical loss460ms (conditional610ms after last valid feedback if STOP lost). Target exact STM32/Hand,
no tuning; proposal not implemented. No production change/build/hardware in review.
[Hardware findings/proposal](../testing/B_LITE_M9_2_VOICE_KEEP_HARDWARE_REVIEW.md).
Software Host PASS retained in scope, powered/full B2/MOTOR-STARTUP-01 OPEN.

**Earlier14December KEEP correction Implemented / Host-tested / Bridge-built PASS; hardware pending at build-time.**
Bounded Bridge issued-proof history/pending + PC nonblocking KEEP50ms now complete;
STOP/revocation/no replay/all deadlines retained, STM32/Hand exact source/artifacts
unchanged.17 native cases/824 checks normal+sanitizer,16 PC+C pipeline tests,
68 existing PC/6 legacy, Voice backend/output gates/Bridge recovery/Hand wire PASS.
One Bridge build824432-byte BIN c3a0fd29…24bfc7; NOT FLASHED, no hardware access.
Next only after separate deployment authorization: Bridge-only MAC/flash/readback,
then one powered pulse, A/B/C prepared before Wi-Fi switch. No repeated VM-OFF
batch or motor A tuning. Powered/full B2/MOTOR-STARTUP-01 remain OPEN.
[Software closeout](../testing/B_LITE_M9_2_VOICE_KEEP_CORRECTION_CLOSEOUT.md),
[single conditional retest](../testing/B_LITE_M9_2_VOICE_KEEP_RETEST_RUNBOOK.md).

**Earlier13December KEEP blocker: power-save-off trial203ms source expiry; synchronous ACK bottleneck demonstrated.**
Bridge only accepts one pending transaction, exact token rotates before PC receives
reply: PC-only periodic KEEP pipeline is incompatible (BUSY/STALE_TOKEN).8 C cases/
222 checks normal+sanitizer and6 PC tests PASS characterize contract and safe
failure, not a fix. Need separately approved Bridge bounded issued-proof/pending
handling + PC nonblocking sender; all deadlines/STM32/Hand retained. No production
changes/target build/flash/hardware access. Motor B visibly moved/+67 counts; A
startup issue unresolved. No repeat synchronous trial or motor tuning. VM-OFF PASS
retained; powered Voice/physical STOP/MOTOR-STARTUP-01 remain OPEN.
[Review/minimum proposal](../testing/B_LITE_M9_2_VOICE_KEEP_CONTRACT_REVIEW.md),
[conditional single retest](../testing/B_LITE_M9_2_VOICE_KEEP_RETEST_RUNBOOK.md).
Earlier power-save-only retry/first-powered next actions below are historical.

**Earlier13December first powered Voice:205ms run then160ms beacon expiry, not powered PASS.**
Profile2/full readback and STBY/PWM/PI/encoder-count progression verified; operator
saw no visible rotation. No hard/Monitor/FIRST_FAULT trip, no unexpected restart.
Original logs lack per-RPC host times, so specific host/Bridge/STM32 latency cause
is not established. Laptop device profile inherits Wi-Fi power saving enabled;
next is one PC-profile power-save-off comparison with RPC timing, unchanged50ms/
firmware/deadlines. No VM-OFF repetition or board rebuild/reflash/parameter change.
[Evidence/short continuation](../testing/B_LITE_M9_2_POWERED_VOICE_EARLY_REVOKE_REVIEW.md).
VM-OFF scope retained; powered/physical/cross-source active STOP/microphone/full
B2/ground/MOTOR-STARTUP-01 still OPEN. Earlier first-powered instructions are history.


**Latest13December remaining M9.2 VM-OFF batch CLOSED scoped Hardware PASS.**
840 snapshots, exactly two additional START/generation edges1→2→3, correct FORWARD/
BACKWARD targets, source-expiry revoke then fresh confirmed logical STOP40ms before
expiry; OFF/HAND refusal/idle Voice STOP and final VOICE cause no extra START.
All physical outputs inhibited/fault0; original operator-interrupted capture and
boot-fragment anomaly preserved without firmware-failure/reset-root-cause inference.
Next: operator may progress to one existing powered Voice trial, only with powered
STM32 profile/readback and retained physical/source/VM-OFF+VM-ON-idle/cutoff gates.
No repeated VM-OFF/Hand tests, firmware build/helper expansion, or Codex board work.
[Closeout](../testing/B_LITE_M9_2_VOICE_VM_OFF_HARDWARE_CLOSEOUT.md),
[existing powered section3](../testing/B_LITE_M9_2_VOICE_NEXT_SESSION_RUNBOOK.md).
Powered/physical/cross-source active STOP/microphone/full B2/ground/MOTOR-STARTUP-01
remain unaccepted/OPEN, active Hand-loss DEFERRED. Earlier pending batch is history.


**Latest13December M9.2 operator hardware:** exact VM-OFF STM32/Bridge deploy +
full readbacks PASS, Hand retained. Scoped FORWARD/two KEEP/STOPPED ACK and inhibited
ending PASS, original capture operator-interrupted status unchanged. STOP first
cause overlaps freshness160ms; independent active STOP is not accepted yet.
No FORWARD/Hand/deployment repetition. Next one offline-prepared, three-terminal
Wi-Fi batch: Voice silence/no replay, distinct fresh intent + fresh-proof STOP,
OFF/HAND rejection/Voice STOP under HAND. Return home Wi-Fi once for review, then
conditional first powered Voice trial on the already-built powered image (one
necessary STM32 profile deployment only). No code/helper/build/regression work.
[Hardware closeout](../testing/B_LITE_M9_2_VOICE_VM_OFF_HARDWARE_CLOSEOUT.md),
[complete next-session instructions](../testing/B_LITE_M9_2_VOICE_NEXT_SESSION_RUNBOOK.md).
Active Hand-loss DEFERRED; powered Voice/full B2/ground/MOTOR-STARTUP-01 remain OPEN.


**Latest13December M9.2: Voice adapter Implemented / Host-tested / Target-built.**
Existing English MVP/confirmation is connected through a device PC profile,
UDP→UART Bridge and STM32-exclusive HAND/OFF/VOICE/result contract. DeviceKEEP50ms
is send-based, exact proof echoed, all central deadlines and4s limit retained.
67 PC tests,12 Voice cases normal/sanitizer, both real UART/output profiles and
150 HAND/core/backend/Bridge regression executions PASS. Final three targets
built serial-j1; Hand artifact/wire bytes retained. No flash/hardware/commit/push.
Next: [operator Voice VM-OFF check](../testing/B_LITE_M9_2_VOICE_VM_OFF_RUNBOOK.md),
not new ASR work or Hand4/4/Dead-man retest. Real Voice completion/long continuous/
active spoken STOP remain unaccepted. Active Hand-loss DEFERRED and ground/full B2/
MOTOR-STARTUP-01 OPEN. [Closeout and manifest](../testing/B_LITE_M9_2_VOICE_CLOSEOUT.md).
Older stop/proposal/Voice-planned entries below are retained history.


**Operator-requested M9.1 checkpoint:** local commit/tag only; stop before M9.2
implementation. Hand physical motor motion4/4 and scoped Dead-man STOP Hardware
PASS retained. Raw failed/successful campaigns and selected firmware are preserved
with archive inventory/restore verification. Active loss DEFERRED; ground,
standalone/full B2/MOTOR-STARTUP-01 remain OPEN/not accepted. No new firmware/build/
hardware execution. [Checkpoint and restoration](../testing/M9_1_HAND_BENCH_CHECKPOINT.md).

**Latest Voice review: existing English MVP reused, not recreated.** Voice sibling
repo16db48ab… has tested ASR/grammar/confirmation/UDP baseline72/72; no rerun here.
Next proposed M9.2 software-only adapter: real PC profile/completion glue, shared-
Wi-Fi Bridge UDP→UART and STM32-exclusive HAND/OFF/VOICE/result admission. Current
Lite is HAND-only/UDP-off; old server remains inhibited. Preserve source deadlines,
STOP and no resume; explicitly settle4s bound versus longer continuous semantics,
and preserve channel6/one Wi-Fi owner. No new architecture, Hand/model retest or
firmware implementation/build/hardware action in this review. [Minimum roadmap](../testing/B_LITE_EXISTING_VOICE_INTEGRATION_REVIEW.md).
M9.1 physical4/4/Dead-man STOP retained; active-loss DEFERRED, ground/full B2/
MOTOR-STARTUP-01 OPEN. Prior new-MVP/Vietnamese proposal superseded.

**Latest operator schedule:** scoped physical Dead-man release STOP Hardware PASS
from bib2ze16 raw motion/STOP/inhibition/stationary proof + separate explicit YES YES.
Overall capture FAIL retained for a later idle communication incident; no restart
or output violation. Physical four-direction milestone retained; no repeat needed.
Active loss/reconnect/no-auto-resume PENDING / DEFERRED, not waived/PASS. No new
helper/test now. Future actual5–10s action window must be reconciled with current
4s request/3s host bound without relaxing detection/STOP/Monitor protections.
Next: PC Voice MVP software-only dry-run five intents/STOP tests; B-Lite remains
HAND-only until a separately reviewed Voice integration. Model completion may
proceed; ground/full B2/MOTOR-STARTUP-01 remain OPEN pending essential safety gates.
[Current scoped closeout](../testing/B_LITE_DEADMAN_STOP_HARDWARE_CLOSEOUT.md).

**M9.1 physical-motion milestone: all four directions observed/operator-confirmed.**
Reuse four FORWARD proofs and current B/L/R START/targets/PWM/encoder evidence.
Six matching new traces fail solely on helper's hardcoded Motion state2; corrected
direction states3/4/5 and91 focused tests PASS, no firmware changes/build/flash.
New Monitor samples remain STARTUP; no full powered acceptance inferred. RIGHT-
with-LEFT gesture is operator mismatch.16 captures/1251 snapshots contain no valid
post-START release STOP or active loss acceptance. Next one targeted release STOP,
then active loss/reconnect/no-auto-resume and remaining essential bench gates;
controlled ground Hand only after those pass, then Voice. No four-direction/Hand
retest or USB/boot campaign. [Current closeout](../testing/B_LITE_M9_1_FOUR_DIRECTION_MOTION_CLOSEOUT.md).
Full B2/MOTOR-STARTUP-01 remain OPEN.

**Current simple continuation:** terminal-only first-backward/first-left/first-right
reuse original FirstForward; audio and direction-stop mode retired, no new classes/
helper or firmware changes. Two latest startup logs show native DEV_USB_COMM_ERR
exit1, not Python30s timeout. Surface actual USB error; no timeout increase/identity
bypass. VM OFF: one ST-LINK USB reconnect after closing competing debug sessions,
then [first-backward](../testing/B_LITE_POWERED_DIRECTION_STOP_RUNBOOK.md). Persistent
error means stop, not more resets/captures. Four physical FORWARD proofs retained;
essential bench gates/full B2/MOTOR-STARTUP-01 OPEN before ground, then Voice.

**Latest startup blocker:** six direction-stop BACKWARD captures0 snapshots/0 cues,
first identity CLI subprocess times out5s. No pre-CLI audio; old FORWARD shared
that default. Underlying CLI stall unknown. Tooling separates one VM-OFF identity
budget30s and post-setup capture clock; snapshot5s/firmware protections unchanged.
5 real timed-subprocess tests +87 helper tests and decoder/gate check PASS. No
firmware/build/flash/board access. Next only one bounded BACKWARD attempt via
[current runbook](../testing/B_LITE_POWERED_DIRECTION_STOP_RUNBOOK.md);30s failure
means keep VM OFF/stop, no reset/retry campaign. No new hardware acceptance.

**Latest approved continuation Implemented/Host-tested, hardware pending:** existing
powered helper supports independent BACKWARD/LEFT/RIGHT + release STOP, speech/bell
cues, generous preparation/report windows and separate recorded-motion/STOP/operator
observations. No cue-as-release PASS or auto-resume; safe early STOP retained and
all runtime limits/hard latches intact.87 focused powered-tooling tests PASS;
firmware/artifacts unchanged, no build/flash/Codex hardware access. Next operator:
[audio check and BACKWARD+release case](../testing/B_LITE_POWERED_DIRECTION_STOP_RUNBOOK.md),
then LEFT/RIGHT only on normal case completion; no repeated FORWARD/Hand proof.
Retain original first fault; eligible K0 VM OFF only. Finish independent essential
bench safety/startup/source acceptance before controlled ground Hand demo, then
Voice. Full B2/MOTOR-STARTUP-01 OPEN. Prior review-only next action is superseded.

**Latest13December: physical end-to-end motor milestone observed four times.**
Wireless FORWARD generations1–4 have real PWM/PI, positive normalized encoder
feedback and Monitor confirmation, corroborated by operator wheel rotation.
Complete trial acceptance remains FAIL: operator did not release Dead-man; helper
aborted at2s after release cue with active FORWARD. No released-input firmware STOP
defect is established. VM timing per trial unknown; no invented procedural PASS.
Final generation6 latched Monitor STARTUP_FAILURE440ms is distinct; preserve first
cause, no observed K0 success. Operator reports direct FORWARD before starting that
helper; FIRST_FAULT predates its first snapshot by12325ms, consistent with an
outside-capture startup failure. No helper/Bridge cause or physical trigger proven.
No new firmware fix/build or FORWARD/Hand retest.
Next one step: existing powered-helper tooling continuation for human-friendly
preparation/observed-release verdicts and independent BACKWARD/LEFT/RIGHT; retain
all runtime limits and safe terminal revocation. Then combine missing powered
direction/release cases where valid and finish independent Neutral/INVALID/loss/
reset/recovery on secured bench. Full B2/ground/MOTOR-STARTUP-01 remain OPEN.
[Current review](../testing/B_LITE_POWERED_MOTION_PROGRESS_REVIEW.md).

**Previous input-proof checkpoint:** new cold-boot RAM XnWlcGEf shows READY/fault0,
VALID/release proof3/3 and25 accepted reports over510ms without new counter errors.
No READY firmware correction or Hand retest justified; old tpnov5ld remains FAIL/
unreconstructed. Next separately started phase can use the existing first-forward
live VM-OFF gate, unchanged firmware/USB/current physical preflight; no extra reset/
helper/baseline campaign. [Closeout](../testing/B_LITE_READY_INPUT_COLD_BOOT_CLOSEOUT.md).
Not full baseline/powered safety; full B2/MOTOR-STARTUP-01 remain OPEN.

**Current13December hardware checkpoint:** new Bridge FLASH/MAC/FULL READBACK PASS;
valid VM-OFF tpnov5ld still IDLE/no hard fault, five soft/resync events. Local20ms
service/queued-byte guard class explains at least incidents3/4; other exact callers
unrecorded.13.113s hold-free accepted-source interval still has no sampled READY:
VALID/release proof missing, no Hand log. Next is one existing RAM input observation,
not another helper/reset/power/Hand test or speculative firmware correction.
[Current review](../testing/B_LITE_VM_OFF_READY_SOFT_INCIDENT_REVIEW.md). Extra470uF
removed, VM-GND10kohm bleeder/0V recorded. Hand4/4 retained; powered motion/B2/
MOTOR-STARTUP-01 remain BLOCKED/OPEN; prior next actions below are superseded.

**13December current checkpoint:** Hand Mount V2 logical mapping Hardware4/4 PASS;
STM32 powered deployment and historical VM-OFF baseline PASS. Stable-VM trial and
switch failures remain preserved. Approved Bridge-only UART line-error recovery
now Implemented/Host-tested/Bridge-built757728 bytes, SHA212efe88…7c2; Hand/STM32
images unchanged.35 Bridge scenarios × normal/sanitizer PASS,8 unchanged output-
gate runs and122 tooling tests PASS. New Bridge hardware pending. Use the
[new combined manifest and Bridge-only deployment/live FORWARD runbook](../testing/B_LITE_BRIDGE_UART_RECOVERY_RETEST_RUNBOOK.md).
No new helper/architecture, Hand retest or reset loop. Earlier Hand/boot next
actions below are superseded. Physical UART cause remains unresolved, not claimed
fixed. Full B2/powered safety, independent STOP/loss/reset and MOTOR-STARTUP-01 OPEN.

Operator approved the strategic simplification on develop. Old bootstrap/RF-hold
investigation, Logic Analyzer, controlled Bridge reset and repeated baseline next
actions are canceled. Preserve all M1–M8/B1/B2 results and implementations. Use
[B-Lite architecture](B_LITE.md), [wire3](../protocols/B_LITE.md),
[initial software closeout](../testing/B_LITE_SOFTWARE_CLOSEOUT.md),
[communication recovery closeout](../testing/B_LITE_COMM_RECOVERY_CLOSEOUT.md) and
[active operator runbook](../testing/B_LITE_COMM_RECOVERY_RETEST_RUNBOOK.md).

| Next gate | Current verification / acceptance prerequisite |
|---|---|
| Final rigid Hand mounting, VM-OFF | Old mounting integration/logical directions4/4 Hardware PASS preserved. Final44s/88-row raw orientation verified; Xh=−Ys,Yh=−Xs,Zh=−Zs and Neutral10/enter12/dwell120 correction Implemented/Host-tested/Hand-built770784 bytes, SHAde743027…. Operator Hand-only flash/readback/calibration and new-mount VM-OFF sensor/button/intent/four directions remain pending |
| Powered bench safety preflight | Operator approves changed test order, not immediate VM. Fuse3A/cutoff/frame reported; type/location/coordination/current-limit details plus actual source5V/GND/decoupling/STBY/fixture/cutoff checks and powered-profile VM-OFF baseline must pass |
| One controlled startup | Existing exact34156-byte powered artifact, cap20%, startup440ms/4s bounds unchanged; one short FORWARD attempt, reachable independent cutoff. No repeat/boost on failure; MOTOR-STARTUP-01 OPEN |
| Real wheel direction/encoder feedback | New-mount actual wheel/sign/speed confirmation on secured unloaded bench; no ground/load inference |
| Independent STOP and essential faults on bench | Release STOP PARTIAL, Neutral STOP NOT EXERCISED; INVALID/loss/reconnect/held/reset/recovery remain OPEN. Move the active cases from VM-OFF to the contained bench under the approved exception; do not mark missing tests PASS |
| Ground Hand demo | Only after actual independent bench safety acceptance, source adequacy and MOTOR-STARTUP-01 resolution; no ground operation authorized by this review |
| Voice integration | VM-OFF scope retained; new UDPv2 source session/Bridge publisher host-tested/Bridge-built PASS; new Bridge not flashed, essential source-loss gate then one powered trial after deployment approval; motor A startup OPEN |

First use the [final Hand-only retest](../testing/B_LITE_HAND_MOUNT_V2_RETEST_RUNBOOK.md), then the [powered bench runbook](../testing/B_LITE_POWERED_BENCH_RUNBOOK.md).
The manual two-wheel encoder/assistant arrangement is canceled. No firmware safety
mechanism, threshold, pin, gain or protocol changes; no target rebuild. Current
powered artifact/build/source hashes verified offline; operator wrapper13/13 host
PASS, powered hardware NOT VERIFIED. Full B2/ground acceptance and MOTOR-STARTUP-01
remain OPEN. No board access/flash/reset/VM/commit/push by Codex; evidence preserved.

---

## Retained ICR roadmap snapshot — 11/12/2026 (next actions superseded)

Operator approved Option B / Integrated Control Runtime. `develop` is the active
integration branch; `feature/demo-runtime` preserves Grant/Epoch M9 at
`277d4c2808ea805b6dc410d36273b3fb15e14f79`. No further M2-D1 work/flash.
Reduce communication/command/runtime coupling and complete the thesis model:
**Demo-first, Optimize-later.** Historical milestone definitions below are retained.

| Internal stage | Scope / current verification |
|---|---|
| B1 Communication & Safety | **Conditional Hardware PASS — Core Hand Control (VM-OFF)**; original FAIL/BLOCKED and limitations retained in separate decision record |
| B2 Hand Motor Integration | Persistent ORE repair Implemented/Host-tested/Target-built (2 STM32 targets, serial-j1; ESP images retained). Corrected STM32 Hardware NOT VERIFIED. Prior v3 flash/readbacks PASS but baselines blocked; ORE1/RXNE0 register evidence corroborates recovery loop, original trigger unknown. Next STM32-only VM-OFF flash/RX/READY gate, then RIGHT/independent STOP/loss/active resets. Full B2/powered gates and MOTOR-STARTUP-01 OPEN |
| B3 Voice Integration | Existing PC/Whisper, English, Wi-Fi/UDP,10s confirmation, exclusive HAND/VOICE, STOP/timeout |
| B4 Obstacle & System Integration | Real VL53L0X acquisition, preserved M8 cores, faults, integrated model |
| B5 Final Demo & Closeout | Functional demonstration, measured experiments/evidence, technical documentation and thesis |

[ORE correction closeout](../testing/B2_ICR_ORE_RECOVERY_SOFTWARE_CLOSEOUT.md), [current STM32-only retest](../testing/B2_ICR_ORE_RECOVERY_RETEST_RUNBOOK.md), [Policy C software closeout](../testing/B2_ICR_COMM_POLICY_SOFTWARE_CLOSEOUT.md), [functional action schedules](../testing/B2_ICR_COMM_POLICY_RETEST_RUNBOOK.md), [historical diagnostic closeout/policy proposal](../testing/B2_ICR_COMM_DIAGNOSTIC_CLOSEOUT_POLICY_REVIEW.md), [closed diagnostic runbook](../testing/B2_ICR_BOUNDED_COMM_DIAGNOSTIC_RUNBOOK.md), [communication blocker investigation](../testing/B2_ICR_COMMUNICATION_BLOCKER_INVESTIGATION.md),
[B2 targeted hardware closeout](../testing/B2_ICR_MOTION_FAULT_HARDWARE_RETEST_CLOSEOUT.md), [remaining VM-OFF runbook](../testing/B2_ICR_VM_OFF_CONTINUATION_RUNBOOK.md).
[B2 software integration](ICR_B2.md), [B2 operator runbook](../testing/B2_ICR_HARDWARE_RUNBOOK.md).
[Architecture](ICR_B1.md), [B1 software closeout](../testing/B1_ICR_SOFTWARE_CLOSEOUT.md).
[Conditional operator decision](../testing/B1_ICR_CONDITIONAL_ACCEPTANCE.md): pending-intent
revocation/early LINK_TIMEOUT unexplained; RF callback recovery and exact STOP latency
unverified; no full B1 or powered safety PASS. From B2 use
[software → operator-led hardware → offline closeout](../testing/OPERATOR_LED_HARDWARE_WORKFLOW.md).
Motion/sensor cores and approved engineering parameters remain unchanged. No
powered/ground action without actual safety prerequisites. B1–B5 do not redefine
M1–M10 or convert historical partial acceptance to whole-system acceptance.

---
## Roadmap snapshot before ICR (historical constraints below)

# Roadmap triển khai hiện hành

11/12/2026 · [quyết định thiết kế](DESIGN_DECISIONS.md) ·
[trạng thái/evidence](../../PROJECT_STATUS.md) · [BOM](../hardware/CURRENT_HARDWARE_BOM.md).

Các mốc dưới đây là mốc kỹ thuật nội bộ, không phải số tuần học thuật. M1–M6.4B
giữ nguyên checkpoint và giới hạn đã ghi. M6.4B hoàn thành trong phạm vi conditional
VM-OFF simulated inputs; M6.4C **Conditional Hardware PASS** theo phase bench.
**M7.1 Conditional Hardware PASS**, [final audit08/12](../testing/M7_1_FINAL_AUDIT.md):
M7.1A conditional calibration retained; B portable speed host/build verified;
C-A stationary VM-OFF PASS;12 accepted individual C-B trials, active STOP/coasting
and final stationary audited. Nominal1400CPR/43mm, no independent RPM accuracy.
1474 originals/85 coherent snapshots preserved;28 host suites and17 profiles PASS,
17 old loadable images/4 tested ELF identities unchanged. Excluded/ambiguous and
initialization observations retained. **M7.2A PI core CODE/HOST VERIFIED**,
[design/tests](../testing/M7_2A_PI_CONTROLLER_CORE.md):29 suites PASS,17 old images
unchanged. **M7.2B isolated bench CODE/HOST/BUILD VERIFIED**,
[implementation/ABI](../testing/M7_2B_PI_BENCH.md):30 suites and19 builds PASS;
17 old loadable images/four tested ELFs preserved. Runtime STOP/global faults,
bounded authorization and paired output updates verified on host only. No physical
PI gains,simultaneous loaded-wheel operation or ground-motion acceptance. Next:
**M7.2C-A VM-OFF Hardware PASS**,[full audit](../testing/M7_2C_A_VM_OFF_HARDWARE_VERIFICATION.md):
722 originals/36 frozen frames/7 unique traces522records;zero-feedback logical PI,
STOP and VM0 output invariants verified. No powered PI/gain evidence. Next:
**M7.2C-B Conditional Hardware PASS(single-motor unloaded PI)**,
[full audit](../testing/M7_2C_B_POWERED_SINGLE_MOTOR_VERIFICATION.md):44snapshots,
7 unique traces1054records,865 PI updates and four100-sample tracking windows agree.
Kp4/Ki10 retained provisionally;100ms trial partial,no visible rotation.
C-C completed under operator-accepted readiness as **Conditional Hardware PASS —
dual unloaded PI with known intermittent startup limitation**,
[report](../testing/M7_2C_C_POWERED_DUAL_MOTOR_VERIFICATION.md). Gen9 startup FAIL,
faults0;retry successes do not establish reliable startup.754 records/dual tracking/
STOP verified;gen12 late−2 Bcounts retained. **M7.2D validation complete**,
[final report](../testing/M7_2D_FINAL_VALIDATION.md): M7.2 **Conditional Hardware
PASS (Closed-Loop PI Speed Control, Single and Dual Motor, Unloaded Bench)**.
30 suites normal/sanitized and 19 builds PASS; 17 old + 2 M7.2 loadable images
match baselines; 72 ELF/BINs protected. CLOSED at checkpoint9294c995.
Startup reliability, loaded/ground safety and production integration remain open.

Chiến lược: chức năng chính → tích hợp phần cứng → kiểm thử có evidence → sửa lỗi
chức năng/an toàn → tối ưu khi mô hình ổn định. Có thể chuẩn bị các module độc
lập bằng host simulation khi thiếu phần cứng; không coi đó là hardware acceptance.

| Mốc | Đầu ra chính | Điều kiện trước khi kết thúc mốc |
|---|---|---|
| M6.4C | Powered dual motor + real encoders — Conditional Hardware PASS | Tám tổ hợp qua nhiều phase, sáu phase commands cuối có real dual encoders; terminal STOP, limits/evidence trong checkpoint |
| M7.1 | Conditional Hardware PASS — encoder calibration/speed bench |12 individual C-B trials, STOP/coasting/final stationary; nominal CPR, external accuracy and power/latency limits retained |
| M7.2 | CLOSED Conditional Hardware PASS — closed-loop PI, single/dual unloaded bench | 9294c995; Gen9 failure/Gen12 discrepancy retained, startup/source/loaded ground gate pending |
| M7.3 | CLOSED Conditional Hardware PASS — unloaded bench, encoder-derived motion | ab0494c6; external trajectory accuracy, startup and loaded/ground limitations retained |
| M7.4 | Conditional Hardware PASS — Motion Monitoring & Fault Handling |8 trace/585 record, synthetic + powered startup faults/recovery; MOTOR-STARTUP-01 OPEN, không duyệt ground/full powered integration |
| M8 | Software-first checkpoint: CODE WRITTEN / HOST TESTED; phần cứng/tích hợp pending | Hai core portable đã host-test; dữ liệu thật, vùng phủ/ngưỡng/quãng dừng và Safety/Motion adapter chưa verified |
| M9 | Ưu tiên tiếp theo: HAND/Bridge/STM32 với VM ngắt vật lý | Full Hand/Voice integration và mọi guard vẫn phải kiểm chứng; không được dùng mock CLEAR cấp quyền motor thật |
| M10 | System validation | Dataset, fault injection, sai số/độ trễ, hồ sơ thí nghiệm/báo cáo/demo |

## M6.4C — Powered Dual Motor + Real Encoders

Đã hoàn tất trong scope **Conditional Hardware PASS**07/12/2026:
A-only +96/−106 trước khi B nối TIM3; sau đó B-only và bốn BOTH combinations
với hai encoder thật, signed modular crossings và final STOP khi đã đứng yên.
Không coi tám commands đều có hai encoder thật hoặc STOP này là active-motion test.
[Checkpoint/evidence](../testing/M6_4C_DUAL_MOTOR_ENCODER_POWERED.md).

Giữ20%/100ms cấu hình, STOP/timeout/no-restart và source-protection gate.3A fuse,
switch,470µF/16V được ghi nhận đã lắp; current/sag/thermal/coordination chưa đo.
Topology/CPR/RPM/chassis sign, active STOP/PWM timing còn mở; forward raw và một
số early originals thiếu như report, không bổ sung dữ liệu giả. Các giới hạn
này đi cùng những lượt hiệu chuẩn/thử nghiệm tiếp theo, không coi nguồn đã chứng nhận.

## M7.1 — Encoder Calibration & Speed Estimation

- Xác minh chiều điện của từng motor, dấu encoder; sau lắp khung hiệu chuẩn
  quy ước bánh trái/phải/tiến. Không dùng dấu electrical PP/PN như chassis motion.
- Đếm nhiều vòng bánh thực, cả hai chiều, ghi điều kiện/backlash; đo CPR thực.
  **1400 counts/revolution vẫn là nominal**, được M7.1A củng cố tạm thời bằng
  góc quan sát/count; không là giá trị đo chính xác. Trial A2000 bị loại do nghi
  repositioning, B1000 discrepant được giữ; repeated instrumented calibration chưa làm.
- Giữ acquisition modulo wrap-safe, signed delta/position, encoder validity,
  gap và arithmetic checks; chọn sampling interval theo dữ liệu tốc độ/độ phân
  giải. Absolute travel giữa hai mẫu phải dưới nửa modulus mỗi timer.
- Tính signed RPM và wheel linear speed từ delta, CPR, delta_t và đường kính
  thực. Ghi jitter/độ phân giải ở tốc độ thấp, không dùng tick cấu hình thay đo.

M7.1 đóng Conditional Hardware PASS trong individual bench scope; independent
quantitative speed accuracy/precision calibration vẫn mở.
Mounted A=RIGHT/B=LEFT; command/encoder normalization A−1/B+1 cho tích hợp sau.
Vehicle forward=(A_REVERSE,B_FORWARD), backward=(A_FORWARD,B_REVERSE), pivot-left=
(REVERSE,REVERSE), pivot-right=(FORWARD,FORWARD) là mapping dẫn xuất, chưa thử trên
mặt đất; không thay low-level electrical commands. M7.1B đã triển khai signed
RPM/mps từ cửa sổ configurable 100 ms, timestamp thực, validity/freshness và named
RIGHT/A, LEFT/B. VM-OFF observer70102 giữ nguyên; powered profile70103 gọi engine
M7.1A, chạy từng motor≤20%/4000ms trong lease5000ms, STOP/fault ưu tiên. Final audit
xác nhận12 accepted trials và estimator/coasting behavior; không coi đây là độ chính
xác RPM độc lập. M7.2 dùng valid/fresh feedback và giữ mọi source/STOP/fault gates;
không suy ra PI hoặc ground-motion acceptance từ checkpoint này.100ms window vẫn
provisional; small post-termination count reversals/reset causes remain unresolved.

## M7.2 — Dual PI Speed Control

M7.2A đã triển khai pure C direction-constrained PI, independent instances,
conditional integration, cap≤200permille, explicit enable/reset/fault semantics;
20 cases/1,956,944 checks normal/sanitized PASS. Không gọi motor/HAL, không nằm
trong17 profile STM32 cũ. M7.2B thêm hai profile riêng VM0/VM1, supervisor
DISABLED/ARMED/RUNNING/FAULT,experimental Kp4/Ki10,20..30RPM,≤4000ms trong lease5000ms,
PI20ms actual dt/runtime gap50ms versus core100ms; both-path fresh/age/sample checks.
STOP/fault disarms both,shared STBY shutdown,paired preload update,no implicit
re-enable/lease extension; stationary observation and fresh enable for reversal.
Recorder232×176+96bytes retains500ms tail; helper preserves previous trace before
next run. No production/Grant/Safety changes. [Runbook](../testing/M7_2B_PI_HARDWARE_RUNBOOK.md)
starts VM-OFF with separate review before individual powered trials and before
simultaneous dynamic source trials. No physical PI gain/timing/stability evidence;
M7.2C-A is now VM-OFF Hardware PASS:logical execution and static operator checks,
not energized PI control. Full522record arithmetic/direction/output audit and36
frozen snapshots agree;6 previous-trace acquisitions preserved as duplicates.
STOP reason3 retains prior motion ACK because level STOP is independent of request.
C-B now verifies individual unloaded PI response,active STOP/coasting and final
stationary. Kp4/Ki10/30RPM/cap200 are provisionally accepted in that scope,not loaded
or globally optimized. Four last2s windows satisfy provisional±10% demo criterion;
no independent RPM/physical latency/waveform claim. No simultaneous powered trial was performed
in C-B. Its C-C gate required source/BMS/current/fuse/switch/LM2596/dynamic sag/thermal
review plus lifted wheels/power cut and short bounded evidence plan. No simultaneous
motion was authorized by that C-B audit. C-C subsequently completed as conditional
dual bench verification below;M7.3/M7.4 remain unimplemented.

Hai vòng độc lập, mỗi bánh có speed reference và PI state riêng. Cần PWM
saturation, anti-windup, reset integral khi STOP/fault, đổi chiều có kiểm soát,
inhibit khi dữ liệu không hợp lệ và không tự phục hồi chuyển động sau fault.
Tuning bằng thực nghiệm từng bánh rồi kiểm đồng thời. Không coi gain chưa đo là
tham số cuối. Đầu ra: reference/measured speed/PWM và dữ liệu đáp ứng theo thời gian.

### M7.2C-C and pending ground-motion gate

Eight unique trials754records;gen9 genuine dual startup failure despite near-cap A
command andzero fault flags. PI/deadline/shutdown logic PASS,not detected stall.
Diagnostic A and two dual retry successes do not identify cause or resolve startup.
Four wheel steady windows satisfy provisional±10% demo criterion;speed tracking
is not position synchronization or ground motion. A first5RPM trails B120/220ms
in4s directions,not measured startup instants. Gen12 late B672→670 is an unresolved
out-of-tail count observation. Keep Kp4/Ki10/30RPM/cap200 unchanged.

Before powered ground motion,pending(not implemented):startup resolution/adequate
mitigation,bounded no-motion and persistent wheel-speed mismatch detection where
appropriate,global safe shutdown if one commanded wheel fails,explicit recovery/
rearm,and source/protection/loaded assessment. Source ordinary-voltage reports do
not exclude fast transients or prove current/thermal margin. M7.2D has completed
final offline regression/build/evidence validation; checkpoint pending commit.
No M7.3/M7.4 implementation or ground authorization follows from this validation.

## M7.3 — Differential Drive & Wheel Odometry

Motion Controller đổi FORWARD/BACKWARD/LEFT/RIGHT/STOP thành hai wheel references,
hỗ trợ continuous translation và angle-based turning. Đo đường kính từng bánh
và khoảng cách tâm hai bánh; ước lượng quãng đường và yaw từ displacement hai
bánh. Thực hiện, đo ngoài và hiệu chuẩn quay90°; lưu sai số/repeatability.

Wheel odometry là **ước lượng từ bánh dẫn động**, không đo chuyển động thân xe
độc lập. Wheel slip, sai số đường kính/track width, backlash, biến dạng bánh và
sai số tích lũy giới hạn kết quả. Passive caster chỉ đỡ/hỗ trợ chuyển động.

M7.3F result2026-12-09: **Conditional Hardware PASS — Unloaded Bench,
Encoder-derived Motion Verification**, CLOSED at checkpointab0494c6.
[Closure](../testing/M7_3F_FINAL_VERIFICATION.md).11 traces/1053 records verify logic,
deadline shutdown/reset recovery,active STOP and one encoder-derived automatic90°
completion per direction. Measured120mm physical track,nominal43mm/1400CPR;effective
ground geometry/independent physical90° accuracy,external error/repeatability and
loaded tracking remain unverified,not silently completed by bench closure. Physical
automatic-stop operator confirmation was not explicitly supplied.5/7 powered trials
show later right signed5RPM threshold;M7.2 startup failure/root cause remain open.

## M7.4 — Motion Fault Monitor

**CLOSED — Conditional Hardware PASS**, checkpointc1a8396;
[closeout](../testing/M7_4_MOTION_MONITOR_CLOSEOUT.md). MotionMonitor portable core
và hai isolated bench profiles đã có; startup/no-motion/mismatch/wrong-direction,
global safe-off, latch/recovery được kiểm trong scope closeout. Production
Safety/Motion integration vẫn pending; MOTOR-STARTUP-01 chặn ground/full powered.
Giữ dual-drive encoders, không thêm independent wheel/AS5600/I2C cross-check.

Bảng dưới là yêu cầu chức năng lịch sử để traceability, không phải danh sách
enum/tính năng hiện thực đầy đủ; API và bằng chứng thực tế nằm trong closeout.

| Fault chức năng dự kiến, chưa là enum đã triển khai | Điều kiện cần đánh giá |
|---|---|
| MOTOR_NO_RESPONSE | Có yêu cầu chuyển động nhưng phản hồi encoder không đủ trong thời gian xác định |
| WRONG_DIRECTION | Dấu phản hồi khác yêu cầu sau thời gian chuyển tiếp hợp lệ |
| SPEED_DEVIATION | Sai lệch measured/reference quá ngưỡng, kéo dài đủ thời gian |
| UNEXPECTED_MOTION | Có phản hồi ngoài yêu cầu sau xét quán tính/thời gian dừng |
| ENCODER_DATA_FAULT | Acquisition/validity/sample-gap/arithmetic/counter continuity không hợp lệ |

Cần startup/stopping grace, threshold và persistence từ thực nghiệm. Phân biệt
transient/persistent; không kết luận từ một mẫu đơn, không quy zero counts thành
chắc chắn motor kẹt hoặc encoder bị ngắt. Không so trực tiếp tốc độ hai bánh khi
setpoint khác nhau lúc quay; không suy ra independent slip detection.

Fault nghiêm trọng phải dừng cả hai, inhibit, ghi fault và không tự tiếp tục.
Giữ Grant Engine/Command Manager/Safety FSM; không xây dựng lại kiến trúc authority.

Current handoff10/12/2026: [M7.4 closeout và MOTOR-STARTUP-01](../testing/M7_4_MOTION_MONITOR_CLOSEOUT.md).
M8.1 hardware/model/interface/header audit → M8.2 actual acquisition → M8.3
obstacle/freshness/invalid monitor → M8.4 focused STM32 integration/checkpoint.
VM tháo vật lý; hai GY-530 VL53L0X đã nhận, pin/bus là đề xuất, điện/ngưỡng chưa
verified. Startup blocker không chặn logic/communication VM-OFF, nhưng phải giải
quyết trước full powered/ground tests.

## M8 — Obstacle Monitoring

**Software-first checkpoint — CODE WRITTEN / HOST TESTED**,10/12/2026:
[closeout](../testing/M8_SOFTWARE_FIRST_CLOSEOUT.md). Sensor Measurement14 nhóm/539
checks và Obstacle Monitor22 nhóm/639 checks mỗi mode normal/ASan+UBSan PASS;
regression và23-profile isolation PASS. Hai core độc lập HAL chưa được link vào
profile STM32 hoặc Safety/Motion owner. Không tuyên bố M8 hoàn thành/Hardware PASS.

Giữ định nghĩa: **M8.1 hardware/interface/pin audit; M8.2 real distance acquisition;
M8.3 obstacle/freshness/fault monitoring; M8.4 STM32 integration.** Chuẩn bị phần
mềm offline không đổi số milestone hoặc thay evidence acquisition thực.

Chưa có mỏ hàn; header hai sensor chưa hàn, chưa cấp nguồn/I2C test. Điện áp,
pull-ups/XSHUT, bus/pin loading, dữ liệu thực, FoV/ngưỡng/quãng dừng và Safety/Motion
integration vẫn pending. Tạm hoãn hardware bring-up; sau nhánh HAND và khi có dụng
cụ hàn quay lại M8.1–M8.4 theo gate hiện có, VM vẫn ngắt vật lý trong sensor tests.

## M9 — Full System Integration

11/12/2026 M2 blocked software-only investigation:
[Post-ACK M2 diagnostic/reproduction](../testing/M9_M2_BLOCKED_SOFTWARE_CLOSEOUT.md).
No proven functional correction. Archived D1 + forced clock retries reproduce
11ms M2/3ms physical/ring1/parser27; normal clean atomic closure reaches ARM_GATE.
M2 guard10ms is pre-WB contract; do not reset it at physical clean observation.
M9-only diagnostic tracks post-ACK episode/candidate/RC failures and first fault;
normal+san suites/final build PASS, NOT FLASHED. Four critical bodies unchanged;
ACK80/RX32/Safety5/STOP/Grant retained. Hardware closure cause still unconfirmed.
Next single step: review, then separate VM-OFF M2-D1 hardware diagnostic.
D2/startup framing/DWT/MOTOR-STARTUP-01 OPEN; no Motion/powered integration.

11/12/2026 ACK D1 hardware:
[Frozen ACK / subsequent M2 fault closeout](../testing/M9_ACK_D1_HARDWARE_CLOSEOUT.md).
One verified D1 flash,one K0. Edge144424/basis34ms/mask0; recovery commit144425
toWAIT_NEUTRAL/new epoch,no retry/cancel. First M2 RX_BACKLOG capture144546:
blocked11ms,physical episode3ms,ring1/parser27; UART/HAL/recovery0. ARM_GATE not
verified,stopped before Hand ARM. V5 exact edge failure not retrospectively proven.
No source/build/new candidate; next proposed software-only task targets M2
blocked/clean-cut closure after ACK. All old evidence preserved; D2/startup
framing/DWT/MOTOR-STARTUP-01 remain OPEN. No Motion/powered integration.

11/12/2026 ACK software-only follow-up:
[ACK diagnostic D1 closeout](../testing/M9_ACK_SOFTWARE_CLOSEOUT.md),
IMPLEMENTED/HOST TESTED/BUILT,not flashed. No proven functional bug/relaxed guard:
80ms remains issued-at freshness,staging is not committed neutral. Diagnostic
freezes exact debounced/M2 edge,eligibility and first candidate lifecycle/retry.
New host cases reproduce stale176 reject and distinguish commit/cancel/expiry;
6 related normal/sanitized suites and isolated build PASS.32OFF ARM sections/
2ON atomic functions unchanged,2032 protected hashes/23profiles preserved.
Hardware ACK blocker/D2/startup framing/DWT/MOTOR-STARTUP-01 remain OPEN;
one proposed next task is VM-OFF D1 diagnostic hardware,not Motion integration.

11/12/2026 V5 functional retest:
[Retest closeout](../testing/M9_V5_FUNCTIONAL_RETEST_CLOSEOUT.md).
One K0 press/release/API2 deliveries observed, but203 live samples remainFAULT/
PROBE with unchanged epoch; ACK recovery/ARM_GATE not achieved. Functional FAIL,
stopped before Hand ARM; directions/STOP/reconnect NOT RUN. Communication deltas
healthy, no TIMEBASE/backlog/new UART recovery. First held sample basis age176ms
is a clue, not a captured rejection cause. No firmware edit/build/V6/flash/reset;
next proposed separate software-only review is ACK eligibility/clean-cut/commit,
not Motion integration. D2/startup framing/DWT/MOTOR-STARTUP-01 remain OPEN.

11/12/2026 UART diagnostic, V5 unchanged:
[Diagnostic closeout](../testing/M9_UART_LINK_DIAGNOSTIC.md).
No config mismatch found; STM32 live BRR/clock/8N1/AF7 and V5 readback verified,
both ESP identities/115200 consoles decoded. Initial Hand POSE calibration
failure explains REPORT0; correct Neutral/power restores real REPORT. Failed
SWD after preparation traced to operator-confirmed missing STM32 logic power.
FE+50/recovery+25 in console-open/boot window, then unchanged through129625ms
withREPORT+4963/Grant+6051. Electrical/control-line mechanism not proven;
D2/DWT/MOTOR-STARTUP-01 OPEN. No firmware edits/build/flash/V6/authorization.
Next proposed separate task: V5 VM-OFF functional testing with captures/calibration
settled before ACK. Historical Test A FAIL remains; no powered acceptance.

11/12/2026 functional V5 VM-OFF decision/retest:
[Functional closeout](../testing/M9_V5_FUNCTIONAL_INTEGRATION.md).
Operator approved A while preserving historical DWT Test A FAIL/limitation OPEN.
Current V5 readback verified, no reflash/reset. Preparation HAL FE notifications
+50 and RX_HW recoveries+25 across23782ms,REPORT0; stopped before ACK/ARM.
No TIMEBASE/backlog/overflow,output inhibited; live ESP logs undecodable.
All functional direction/STOP/reconnect tests NOT RUN. No source/build/V6;
next proposed single task is focused UART link verification with existing V5,
not Motion integration. D2/MOTOR-STARTUP-01/DWT limitation remain OPEN.

10–11/12/2026 V5 hardware-only follow-up:
[V5 closeout](../testing/M9_V5_HARDWARE_CLOSEOUT.md).
One flash/exact30996-byte readback PASS. REPORT/Grant progress across60641ms,
backlog/recovery/HAL/overflow0; HAL max5ms and no TIMEBASE, but DWT max81064
cycles=5.0665ms at configured16MHz, over-max1 at Test A stop. **Test A FAIL**
under V5 runbook DWT criterion; Test B NOT RUN. Single INVALID/ACCEL classifier
record also prevents claiming all-Neutral window. No source edits/rebuild/V6;
all prior artifacts/evidence preserved. Stop; one proposed next step is separate
software-only review of cycle-versus-millisecond timing evidence. D2 and
MOTOR-STARTUP-01 OPEN; no motor/Motion/M8 integration.

10/12/2026 Safety timing software-only follow-up:
[V5 candidate closeout](../testing/M9_SAFETY_TIMING_SOFTWARE_CLOSEOUT.md),
IMPLEMENTED/HOST TESTED/BUILT, not flashed. M9 RX32 preserved with bounded
Runtime safe-points and first-deadline phase breadcrumbs; nominal4/max5 and
backlog10 unchanged, no WB.7 focused suites normal/sanitizers and one selective
build PASS; physical V4 gap source and V5 timing acceptance remain OPEN.
Stop for review before separate hardware verification; no Motion/M8 integration.

10/12/2026 V4 hardware-only follow-up:
[V4 Test A closeout](../testing/M9_V4_HARDWARE_CLOSEOUT.md).
One V4 flash/exact BIN readback verified. Real REPORT/Grant progress, no observed
backlog/recovery/HAL/overflow before timing blocker; Safety6ms/TIMEBASE at10709ms.
Test A FAIL, no60s nominal REPORT acceptance; Test B NOT RUN. No source changes,
rebuild/V5 or attempt to bypass fault. Stop for review; full M9 remains incomplete.

10/12/2026 software-only RX follow-up:
[RX32 candidate closeout](../testing/M9_RX_BACKLOG_SOFTWARE_CLOSEOUT.md),
IMPLEMENTED / HOST TESTED / BUILT. M9-only bounded32/one closing candidate;
7 relevant suites normal/sanitizers and selective V4 build PASS, not flashed.
23 historical profile blocks preserved. Prior V3 Safety6ms remains an OPEN MCU
timing limitation; no hardware RX_BACKLOG or full ACK/ARM/RUN acceptance.
Stop for review before a separate VM-OFF hardware task; no Motion/PI/M8 changes.

10/12/2026 hardware follow-up: [three-board partial closeout](../testing/M9_THREE_BOARD_HARDWARE_CLOSEOUT.md).
All3 accepted images FLASHED/VERIFIED, GPIO27/PE4 voltage/input binding and real
neutral RF/UART path observed; physical ACK reaches WAIT_NEUTRAL then RX_BACKLOG
relatches. No ARM/RUN/full control PASS; operator chooses current-firmware
evidence-only closure. Next scoped work is STM32 communication RX_BACKLOG fix /
VM-OFF authorization retest. No Motion/powered integration or full M9 acceptance.

10/12/2026, follow-up working task **Physical Hand Input / STM32 Local ACK**:
[implementation/runbook](../testing/M9_PHYSICAL_INPUT_ACK.md), GPIO27 dead-man
and PE4 K0 ACK, host-tested and built as isolated M9 profiles. Output inhibit
remains permanent; no flash/hardware test, Motion/Voice/obstacle integration or
full M9 acceptance. Next: operator three-board input/authorization/STOP/recovery
verification with VM disconnected;23 old configuration blocks preserved.

Earlier10/12/2026, working task **Hand control input and RF path** (internal breakdown,
not a new milestone): [implementation/runbook](../testing/M9_HAND_CONTROL_INPUT_RF.md)
is IMPLEMENTED / HOST TESTED / BUILT for isolated Hand/Bridge control profiles.
Real gesture samples replace the neutral mock only in the new opt-in Hand profile;
ARM/enable remain false per operator pending physical input decisions. No flash,
RF hardware verification, local ACK binding or STM32 Motion integration yet.
Next single step: operator neutral/RF test with VM disconnected and existing
output-inhibited STM32 as Grant authority. Full M9 remains incomplete.

Ưu tiên tiếp theo sau review checkpoint: HAND + Bridge + STM32, **VM physically
disconnected**. Chưa triển khai M9 trong closeout này; MOTOR-STARTUP-01 và đánh
giá source/load vẫn chặn ground/full powered integration. Sensor chưa có dữ liệu
thực không được giả lập CLEAR để cho phép motor thật.

Tích hợp ESP32 Hand, ESP32 Bridge, STM32F407, PC Voice, HAND/VOICE exclusive mode,
Grant/Epoch/protocol, Motion Controller, dual PI, wheel odometry, Motion Fault
Monitor, obstacle monitoring và Safety FSM. STM32 là authority cuối; Hand/Voice
không bypass validation/STOP/timeout/inhibit. Các bench local hiện có không thay
thế end-to-end authorization/recovery testing. Không đổi module Voice hiện hữu.

## M10 — System Validation

Functional tests, motion/speed/turning accuracy, communication/feedback faults,
obstacle/STOP/recovery, controlled fault injection và end-to-end validation.
Thu dữ liệu, tiêu chí/điều kiện đo, evidence, thesis report và demo. Dùng phép đo
ngoài hệ thống khi đánh giá chuyển động thật; không suy ground truth từ odometry.
Tách host simulation, bench và mô hình hoàn chỉnh; không tạo số liệu chưa đo.

## Phạm vi đã loại bỏ

Independent measuring wheel/AS5600, nhánh I2C/phụ kiện riêng, cơ cấu ép và
independent measuring-wheel discrepancy detection đã **SUPERSEDED**. Không thêm
sensor/MCU thay thế. I2C cho IMU và cảm biến khác được giữ; yêu cầu gốc và evidence
lịch sử không bị sửa để khớp với roadmap mới.
