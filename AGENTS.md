**15December RF4 HAND closeout supersedes earlier pending-deployment advice.**
Hand772608/Bridge811344/STM32 Option C38092 deployment identity PASS; retain exact
firmware. Physical functionality observed; instrumented motor acceptance incomplete;
communication reliability limited. Baseline/rehearsal/passive admission failures
remain failures; no V1 rollback, HAND optimization or automatic hardware operation.
[RF4 checkpoint/restore](docs/testing/DEMO_HAND_RF4_CHECKPOINT.md), [HAND evidence closeout](docs/testing/B_LITE_HAND_RF4_WORKSTREAM_CLOSEOUT.md).
Current PC Voice runtime/microphone/VAD changes are outside this HAND checkpoint.

**Latest15December HAND RF4 option B selected; software/host/build complete, NOT FLASHED.**
Current hardware Hand771360/Bridge9c2/STM Option C38092; quiet baseline FAIL+7
initiating proof expiries, STOP counter flat, service max5ms. No callback debug
campaign/V1 rollback. New RF4 Hand772608/f5dfbd47… and corrected Bridge811344/
d17b2971… one Hand +2 Bridge builds (first rejectedK0 blocker, extra build explicitly
approved); STM no rebuild/edit. Bridge binding-marker preserves released source
in FAULT for original manual K0; real central fault/authority unchanged.
Challenge120ms/4 entries/post-sample/CRC/source/session/seq, latest20/40 no callback
ownership/cache KEEP. UART120/160/200/20, V2 classifier/calibration/Neutral/stationary,
30s/4s/Monitor/PWM/Voice unchanged.166 host executions PASS;308ms conditional bound
not physical STOP/WCET. Next separate manual paired deployment approval only:
Hand-only handoff manifest then final Bridge-only manifest, VM physically off;
one120s baseline unchanged gate; reviewed PASS + separate powered approval.
No automatic hardware/reset/flash/commit/push, new diagnostic helpers or extra builds.
All artifacts/raw/V1 retained; powered HAND blocked; Voice hardware deferred.
[Current closeout](docs/testing/B_LITE_HAND_TWO_STAGE_CLOSEOUT.md),
[contract/bound](docs/protocols/B_LITE_HAND_RF4.md),
[operator runbook](docs/testing/B_LITE_HAND_TWO_STAGE_RUNBOOK.md).
Older pending/identity/architecture notes below historical where superseded.

**Latest15December RF callback correction supersedes old trace/readback pending notes.**
Stackfix808832/ce99 hardware identity/startup/ACK/ARM/export PASS. Checksum114 +502
raw snapshot/companion pairs verified: outgoing STATUS callback50ms timeout causes
Bridge STOP7048697, then proof expiry7048734. Callback physical delay cause OPEN.
New Bridge-only app retains original single TX owner through timeout, services RX/
STOP; no STOP solely for callback timeout while genuine Hand proof valid. API
send-error/integrity and central120/160/200 guards remain. No retry/fake callback/
local proof renewal.122 focused host executions/one Bridge build PASS808832 SHA
9c2a7283…3f33df, NOT FLASHED. STM Option C38092/Hand771360/Voice/common/RF/logger
unchanged. Next separate operator Bridge deployment approval, one VM-OFF120s
baseline, then reviewed PASS + separate powered rehearsal approval. No additional
first-incident campaign. No hardware/reset/flash/commit/push by Codex. Preserve all
candidates/raw/V1; powered HAND blocked, Voice hardware deferred.
[Current closeout](docs/testing/B_LITE_BRIDGE_RF_CALLBACK_CLOSEOUT.md),
[operator runbook](docs/testing/B_LITE_BRIDGE_RF_CALLBACK_RETEST_RUNBOOK.md).

**Latest15December final readback: MANUAL OPERATOR ONLY, no Codex hardware execution.**
Second no-reset o01faaqd opened USB but invalid packet0x46/no MAC/no reads. Stop
no-reset strategy. User permits exactly one Bridge ROM entry/reset+RAM stub,
fresh MAC and only missing reads/reused verified chunks. No flash/erase/build,
Hand/STM reset, powered or retry. Existing helper byte verifier reused unchanged,
exact inline connector/runbook prepared; syntax/mock only, no hardware run.
[Operator commands](docs/testing/B_LITE_BRIDGE_FINAL_ROM_READBACK.md).
All failures retained; identity still incomplete, startup/trace separate after PASS.

**Latest15December stackfix readback incomplete; DO NOT REFLASH.**
g_1ant4d read_mac FAIL/no write;853i38fg prior write exit0/all3 digests PASS,
boot25984+22app chunks720896 bytes match exactce99b123… candidate. App87936 bytes
from0xC0000 and partition3072 at0x8000 missing; no deployment/full-identity PASS.
New Bridge readback-only plan/tool9 offline tests PASS, not executed on hardware.
One no-reset existing-stub38400 connection, fresh MAC,23 bounded missing reads;
no retry/flash/erase/stub upload; if stub unavailable stop INCOMPLETE. Preserve
both FAIL folders, save new recovery separately. No firmware/build/STM38092/Hand/
Voice change, hardware/reset/commit/push. VM physically OFF/powered blocked;
no startup/trace until recovery review. [Recovery runbook](docs/testing/B_LITE_BRIDGE_STACKFIX_READBACK_RESUME.md).
Older NOT FLASHED/deployment-next notes below historical.

**Latest15December diagnostic stack-fix SOFTWARE COMPLETE, NOT FLASHED.**
Deployed808832/2da0ad47… crashes task bridge_trace: actual Xtensa StackType_t1byte
made old1024-entry stack1024 bytes; wrong host shim hid it. New real4096-byte
allocation/assert, private static buffers/scalar helpers; target frames reduced,
HWM unmeasured, canary retained.50 focused evaluations/one Bridge build PASS.
New BIN still808832 but SHAce99b123…69dce2/new manifest namespace stackfix_20261215_01.
Only bridge_trace.c firmware changed; exact STM Option C38092/Hand771360/Voice/
common/RF/control semantics retained. Console stops startup panic/reset loop
immediately. Preserve old806384/failed808832/V1/raw. Next separate manual Bridge
deployment approval; one VM-OFF startup+first-incident session, no powered/retry/
cold-boot campaign. No hardware/reset/flash/commit/push. Original STOP unresolved.
[Closeout](docs/testing/B_LITE_BRIDGE_TRACE_STACKFIX_CLOSEOUT.md),
[runbook](docs/testing/B_LITE_BRIDGE_FIRST_INCIDENT_RUNBOOK.md).
Earlier4096-byte claims about failed candidate are incorrect/historical.

**Latest15December Bridge first-incident trace SOFTWARE COMPLETE, NOT FLASHED.**
808832 bytes/2da0ad47…5057d5;67 focused evaluations/one Bridge build PASS.
Diagnostic-only once-per-boot arm, first producer/context freeze114words,
static idle logger only after STOP UART submission, bounded checksummed export.
No transport/deadline/STOP/recovery/Voice changes. Exact STM32 Option C38092,
Hand771360/common/RF/Voice preserved; no STM32/Hand build. Old Bridge806384/V1/
all evidence retained. Separate operator Bridge-only deployment approval required;
then one VM-OFF released-Neutral automatic first-event capture, no cold-boot loop
or powered operation. After first record choose concrete fix or explicit fallback.
No hardware/reset/flash/commit/push. Powered HAND BLOCKED, Voice hardware deferred.
[Closeout](docs/testing/B_LITE_BRIDGE_FIRST_INCIDENT_CLOSEOUT.md),
[runbook](docs/testing/B_LITE_BRIDGE_FIRST_INCIDENT_RUNBOOK.md).
Earlier trace-NOT-IMPLEMENTED statements below historical.

**Latest15December Option C38092 deployed/readback PASS; communication baseline FAIL.**
334 raw pairs verified, gate line20 snapshot181/tick172310 comm_hold1; zero START/
output/hard fault, soft/resync/STOP/session each+8. Service max4/RX3/residence3ms
confirm scoped scheduling improvement; preserve Option C, no RX tuning/rollback.
Seven cached new expiries have Bridge STOP first, but no interposed sample proves
retirement timing for all; soft9 overwritten. Bridge STOP provenance and immediate
pre-STOP qualification missing.22 focused core normal/san evaluations PASS; no
production fix/build justified. Next proposal bounded Bridge-only first-STOP
diagnostics, NOT IMPLEMENTED, needs scope/deployment approval. Do not repeat
generic baseline or powered continuation. Preserve Hand/Bridge/Voice/V1/all raw.
No hardware/reset/flash/commit/push. Voice remains deferred; powered BLOCKED.
[Current review](docs/testing/B_LITE_HAND_OPTION_C_FRESHNESS_HARDWARE_REVIEW.md).
Older NOT FLASHED/progression statements below historical.

**Latest15December Option C software COMPLETE, NOT FLASHED/hardware-verified.**
Approved fixed64-byte RX, event-driven full effects, per-byte timing/error and
physical CCR/STBY off-state checks; deadlines/CRC/source/dead-man/rearm/Monitor/PI
unchanged.76 focused executions PASS, one STM32 build38092 SHA1bfef681…e5e647,
no warnings. Only3 STM32 firmware files changed; Hand/Bridge/Voice/common retained.
V1/37524/37980/raw/tag/archive preserved. Deployed37980 remains rejected powered.
Next separate operator deployment approval, manual STM32-only VM physically OFF,
full readback, one120s released-Neutral baseline then conditional raised-wheel
HAND rehearsal. No extra cold boots or audits. No automatic hardware/reset/flash/
commit/push or V1 rollback. Voice hardware remains deferred. Host models not WCET.
[Closeout](docs/testing/B_LITE_HAND_RX_RUNTIME_CLOSEOUT.md),
[runbook](docs/testing/B_LITE_HAND_RX_RUNTIME_RUNBOOK.md).
Older NOT IMPLEMENTED/scope approval advice below is historical.

**Latest15December RX37980 hardware regression supersedes progression advice below.**
37980 full deployment/readback PASS; released-Neutral VM-OFF baseline FAIL:
soft+737/resync+736; RX max21ms/service max23ms against unchanged20ms loop guard.
No new UART/parser/overflow or sampled START/hard fault. Powered operation blocked.
Recommend contained STM32-only C simplification, exact scope in
[regression review](docs/testing/B_LITE_HAND_RX_RUNTIME_REGRESSION_REVIEW.md).
Proposal NOT IMPLEMENTED; approval required before this structural change.
Six host characterization executions PASS, no new target build/production change.
Hand/Bridge/Voice and V1/37524/37980 artifacts/raw evidence preserved. No automatic
hardware/reset/flash/commit/push or rollback. Voice hardware remains deferred.
Old37980 powered runbook withdrawn; new deployment requires separate approval.

**Latest14December HAND V2 stability/responsiveness supersedes old deadline/identity advice.**
No immediate demo deadline. Full live Hand identity PASS; V2 already hardware-
observed held four directions, but readiness soft incidents persist/unique cause
unresolved. New14/12deg +Neutral40ms/direct-transition recovery candidate host/
paired builds PASS, NOT FLASHED. True safety revocation/fresh re-arm retained;
stationary200/UART120/160/200/Monitor/PWM/Voice unchanged. Bridge kept exact.
Next: separate operator deployment approval, targeted cold boots VM-OFF, conditional
raised-wheel rehearsal. No automatic hardware/flash/reset/commit/push or V1 rollback.
Voice remains deferred until HAND stable. Preserve V1/V2/raw artifacts.
[Current closeout](docs/testing/B_LITE_HAND_V2_RESPONSIVENESS_CLOSEOUT.md). Older UNVERIFIED/17:00 statements are historical.

**Operator update14December: demonstration deadline is17:00 Asia/Bangkok.**
Recover HAND V2; rollback to V1 is NOT approved at this time. Next: one full-live
Hand readback (zero cache reuse), then controlled cold boot of all3 boards with
VM physically disconnected, fresh HAND ACK/calibration/Neutral/dead-man/link/
source readiness. Only after baseline passes: one powered wheels-raised rehearsal.
Use existing diagnostics; no repeated broad host campaign. Any concrete software
fix remains targeted; any new firmware deployment needs separate approval.
No Codex hardware/flash/reset/commit/push. Voice mic rehearsal still outstanding.
Older16:00/immediate-rollback recommendations below are superseded.

Latest14December V2 hardware blocker review supersedes paired-deployment claims:
STM32 V2 readback PASS; Hand identity UNVERIFIED. Only saved Hand write completed
exit0/all3 digest verified, partial189824 bytes match, later read failed. Operator
withdrew unsupported second PASS.815 snapshots zeroSTART/state0/no new hard fault;
missing effective Hand released-Neutral/source readiness before motion. Repeated
STOP counter not motor sessions. Mode ACK accepted; late UART warning may be
intentional power cut, do not assign spontaneous UART regression. No concrete
software root cause or firmware correction/build. Read B_LITE_HAND_INTERACTIVE_V2_
HARDWARE_REVIEW.md and HARDWARE_RECOVERY_RUNBOOK.md. One all-live read-only Hand
identity gate then15s released-Neutral telemetry/cold boot; no powered admission
without identity/new mode ACK/READY. Preserve16:00 by V1 rollback if not ready,
separate operator deployment approval. Bridge/Voice unchanged; all evidence/V1
artifacts/tag preserved. No Codex hardware/reset/flash/commit/push. Older claims
below are historical where superseded.

Latest14December HAND Interactive V2 software/host/one build per affected board
COMPLETE, NOT FLASHED. Explicit ICR_HAND_INTERACTIVE_V2=1 on paired Hand+STM32:
ordinary fresh valid Neutral retires motion intent/control hold retained; fresh
next direction waits stationary200ms, no500ms dwell/no queue. True invalid/release/
loss/mode/STOP/fault/30s expiry globally revoke; fresh release+Neutral+press required.
90deg turn cannot repeat held; new Neutral required. Urgent initial press Neutral
slot race fixed, physical~2s cause OPEN. Voice4/UDPv2/PC/PI/Monitor/assist unchanged.
STM3236588/858589eb…ffdb0d,Hand771232/83bc0586…fe1425; Bridge exact image retained.
Read PROJECT_STATUS and B_LITE_HAND_INTERACTIVE_V2_CLOSEOUT/RUNBOOK. Current boards
remain V1 (tag demo-hand-interactive-v1) pending separate paired deployment approval.
No hardware/flash/reset/commit/push authorized in this software task. Preserve V1
artifacts/archive/raw/tag; no additional build/regression campaign needed.
Earlier notes below retain historical scopes.

Latest14December operator HAND interactive checkpoint supersedes pending deployment:
36308-byte final STM32 FLASH/VERIFY/READBACK PASS;19 fresh sessions F6/B8/L2/R3,
217–3831ms STOPPED/off/settle, operator release STOP and no script/board restart.
No new sampled hard fault, soft incidents+41 remain unresolved; no30s expiry or
90deg/microphone/startup-assist hardware acceptance. Release+Neutral+press required;
initial~2s Neutral cause OPEN. Read PROJECT_STATUS and
 docs/testing/B_LITE_HAND_INTERACTIVE_REHEARSAL_CLOSEOUT.md. User authorizes local
checkpoint commit and annotated demo-hand-interactive-v1 tag; no push/build/source
changes/flash/device access. Preserve exact artifacts/raw evidence and old failures.
Older status below is historical where superseded.

Latest14December final interactive demo software/host/one STM32 powered build
COMPLETE; NOT FLASHED/hardware-verified. HAND30 per session/intent (no renewal on
direction transition), VOICE4/90deg; opted-in normal expiry off/retire/settle, real
faults priority. Hand through Neutral cannot rearm without release+Neutral+press.
Startup assist retained,35820/c561 rollback untouched. New36308/20640400…9640607,
no warnings. Bridge/Hand/common/PC UDPv2 unchanged. Persistent mic app installed in
real Voice repo with independent workers/single UDP owner50/priority STOP/explicit
movement confirmation and stale/failure guards, /pause /resume/keyboard fallback.
v1.8.2/tiny.en restored persistent at /home/kietnt/Projects/voice-whisper-deps/whisper.cpp.
Focused gates PASS; obsolete21/27 isolation fixed strictly/full PI target PASS.
Synthetic Forward mismatch safely rejected; no actual mic/boards accessed.
Read PROJECT_STATUS and B_LITE_FINAL_INTERACTIVE_DEMO_CLOSEOUT/RUNBOOK. Next needs
separate operator deployment approval. No hardware/mic/reset/flash/commit/push by
Codex. Primary natural raised-wheel HAND, no per-direction scripts/SWD activation/
old VM-OFF batch/tuning. Physical new efficacy/full scopes pending/deferred.
Earlier notes below are historical where superseded.

Latest14December A startup-assist software COMPLETE, bounded candidate NOT FLASHED:
VOICE FORWARD/A RIGHT only,200permille/CCR160 at first permitted PI cycle, one-shot
per generation; exit at genuine Monitor A confirmation OR fresh A speed>=target
first, or any restriction/off. Held integral/immediate current-feedback handover,
separate A dt preserves B schedule.440ms/5RPM/60ms/6counts/UART120/160/200/4s/cap
and source guards retained. Bridge/Hand/PC unchanged; no cross-coupling/tuning.
13 focused normal+san cases,current output/Hand/PI/33 UDPv2 tests PASS. Legacy PI
isolation fixed21/current27 check failed/documented; logic binaries PASS. One
STM32 powered build35820-byte c5613f36…ddf2cca/no warnings, efficacy unverified.
Read PROJECT_STATUS and B_LITE_M9_2_STARTUP_ASSIST_CLOSEOUT/RETEST_RUNBOOK. No
hardware/reset/flash/commit/push. Next requires separate deployment approval:
powered STM32-only, one secured FORWARD18 and sampled mismatch/overshoot. Do not
repeat accepted source-loss gate/VM-OFF batch or modify Bridge/Hand/PC. Motor A/
MOTOR-STARTUP-01 and explicit powered Voice STOP/full scopes remain OPEN.
Earlier review/proposal-only statements below are historical.

Latest14December UDPv2 hardware review supersedes deployment-pending notes below:
Bridge flash_bridge_ruu12t6_ exact806384-byte c8ba16ba… MAC/full readback PASS.
capture_hyf2geq0533 snapshots/1068 CLI exit0. Confirmation timeout sent nothing;
real source-loss STOP282ms,278 safe tail samples47.512s, scoped gate CLOSED.
Both wheels physically rotated per operator, A RIGHT slightly slower; preserve
observation separately from INCOMPLETE FORWARD18/explicit STOP. FIRST_FAULT
6944387=START6943947+440: origin8/stage4/MM_STARTUP_FAILURE1/status0, PI_OK.
Fresh UART RX16ms/beacon32ms at fault, comm_soft98 unchanged; no communication
redesign justified. Exact fault wheel mask and RPM-at-trip not saved. Capture
FAIL/INTERRUPTED is actual unexpected fault, not operator Ctrl+C; no long tail.
Read PROJECT_STATUS and B_LITE_M9_2_VOICE_SESSION_HARDWARE_REVIEW. Next proposal
ONLY: Voice FORWARD A-only one-shot startup floor200permille/CCR160, original
440ms Monitor/5RPM/60ms/6counts and all guards/4s retained, B/Hand unchanged.
Needs separate approval for software implementation/build/deployment. No current
production edit/build/hardware/reset/flash/commit/push. No repeat accepted loss
gate/VM-OFF batch, no PI matching campaign. MOTOR-STARTUP-01 and powered explicit
Voice STOP/cross-source STOP/microphone/full B2/ground remain OPEN.

Latest14December Voice session/publisher task complete: implemented/host-tested/
one Bridge build PASS, voice_session_20261214_01; new candidate NOT FLASHED.
UDPv2 ARM500ms, confirmation/actual central ACCEPTED, PC50ms timestamped source
age300ms, Bridge50ms publisher genuine STATUS proof, no per-KEEP ACK gate. Exact
STM32/common/Hand sources/artifacts and UART120/160/200/Monitor/4s cap retained.
STOP/revoke/reset/mode/expiry invalidates nonce/cache, no automatic START. Clock
ratio<=1.01/STM service<=20ms are explicit model assumptions;460/610 nominal,
482/632 Bridge-ms conservative with service/drift, not measured physical STOP.
33 platform/32 native+sanitizer executions,68 PC/legacy regressions and retained
Hand compatibility PASS. Bridge806384-byte c8ba16ba…47872ba; source frozen after
one build. Read PROJECT_STATUS, B_LITE_M9_2_VOICE_SESSION_CLOSEOUT and session
retest runbook. Approval software/tests/build ONLY: no hardware/flash/commit/push.
Next after separate deployment approval: Bridge-only, one essential new-contract
VM-disconnected loss gate then one secured powered pulse, A/B/C before Wi-Fi.
Do not run old PCv1/Bridge c3a0 combination, old VM-OFF batches or extra diagnostics.
Motor A tuning separate OPEN. Preserve all original evidence/interrupted statuses.
Earlier software-proposal blocker below is historical; powered acceptance OPEN.

# Codex Instructions — Graduation Thesis

Latest14December corrected KEEP hardware retest FAILED sustained authority:
bridge_0bvoti0g exact MAC/flash/full readback PASS, capture_1l26dqaq1060 samples.
Trial1 START845755→STOP845917=proof845757+160,162ms; KEEP3 admitted845803/refresh1,
PC no ACK; KEEP4 send independently50.124ms but no admitted refresh2. Trial2 OPEN
READY source deadline862589 fits sampled retirement; START local STALE_SESSION,
no new start; exact idle revocation tick/cause not directly captured. Profile2/
STBY/CCR/PI enabled trial1, no hard/Monitor fault; neither motor visibly rotated,
A transient1 count/B56 counts not physical-motion acceptance. Read PROJECT_STATUS
and B_LITE_M9_2_VOICE_KEEP_HARDWARE_REVIEW.md. RESULT path loss not localized;
no speculative further patches/powered trials. Current task REVIEW/PROPOSAL ONLY:
no production/deadline edit/build/flash/hardware/commit/push. Proposed Bridge+PC
source session/publisher with age300ms/ARM500ms and logical460ms source-loss bound
(conditional610ms after last valid feedback if STOP lost) needs explicit approval, not implemented.
Retain exact STM32/Hand/Monitor as target; no motor A tuning. Preserve all raw
evidence/statuses and Hand/VM-OFF accepted scope; powered/MOTOR-STARTUP-01 OPEN.
Older candidate-NOT-FLASHED and next-powered permission notes below are superseded.

Latest14December operator-approved KEEP correction complete: Implemented/Host-tested/
Bridge-built PASS, keep_correction_20261214_01. Bridge proof/reply history4,
one awaiting+one queued, PC nonblocking KEEP50ms/max4/150ms timeout; original
proof120/source160/RX200/queue20/Monitor deadlines and source/STOP/confirmation/
no-replay rules retained. STM32/common/Hand source/config/artifacts unchanged.
Read PROJECT_STATUS and B_LITE_M9_2_VOICE_KEEP_CORRECTION_CLOSEOUT.md.17 native
cases/824 checks normal+sanitizer,16 PC+C integration,6 legacy+68 existing PC,
Voice backend/output gates/Bridge recovery/Hand wire compatibility PASS.
Exactly one Bridge build,824432-byte BIN SHA c3a0fd29…24bfc7; new candidate NOT
FLASHED/HARDWARE-VERIFIED. Approval covered software/tests/build only, no hardware
access/flash/commit/push. Next needs separate operator deployment permission, then
one conditional powered trial in B_LITE_M9_2_VOICE_KEEP_RETEST_RUNBOOK. Prepare
A capture/B persistent console readiness5s/C new CLI before one Wi-Fi switch.
No old synchronous retry/VM-OFF batch repetition/helper expansion/motor A tuning.
Preserve original evidence/statuses; powered Voice/full B2/MOTOR-STARTUP-01 OPEN.
Earlier software-approval blocker below is historical; deployment is still pending.

Latest13December KEEP contract review supersedes the power-save-only retry below:
power save off confirmed; capture_kza5vl_7 START2039514→STOP2039717=203ms, exact
beacon2039557+160 expiry. Profile2/output/STBY/PI/CCR enabled; B visibly rotated
and +67 counts, A no visible FORWARD progress. Keep A startup issue separate/OPEN.
PC RTT113.045ms blocked KEEP send113.138ms; physical latency origin unresolved.
Bridge production allows only one pending RPC and rotates exact token at reply:
concurrent KEEP BUSY/old token STALE_TOKEN. No safe PC-only pipelining correction
implemented. Read PROJECT_STATUS and B_LITE_M9_2_VOICE_KEEP_CONTRACT_REVIEW.md.
8 C cases/222 checks normal+sanitizer and6 PC regressions PASS characterize blocker,
not a timing fix. Next requires separate operator approval for software-only bounded
Bridge proof-history/pending + PC event-loop correction; no firmware edit/target
build/flash/hardware access authorized by this review. Preserve deadlines/Monitor,
proof/confirmation/STOP priority/no replay, all raw/interrupted statuses and VM-OFF
PASS. No repeated current powered trial, motor tuning, helper expansion, commit/push.
Conditional one-trial plan: B_LITE_M9_2_VOICE_KEEP_RETEST_RUNBOOK.md; NOT admitted yet.

Latest13December powered Voice early-revocation review: profile2 already deployed
and exact-readback verified. capture_zv89xxx2 START764738→STOP764943=205ms; actual
STBY/PWM/PI enabled and encoder counters progressed, operator saw no visible motor
rotation. Exact cause is saved beacon764783+160 expiry, not Monitor/FIRST_FAULT;
upstream delay location unproven. Read PROJECT_STATUS and
B_LITE_M9_2_POWERED_VOICE_EARLY_REVOKE_REVIEW.md. PC profile powersave=default,
global3(enable) verified read-only; shortest next operator action is profile-only
powersave2(disable) plus one bounded RPC-timed retry, no firmware/timeout/protocol/
Monitor/gain changes. Do not repeat VM-OFF, rebuild/reflash or run hardware/config
changes automatically. Preserve all originals/interrupted statuses/no physical
motion PASS. No source/helper/commit/push changes; existing Hand/B2/ground limits
remain. Older undeployed-powered/next-first-trial notes are historical.

Latest13December remaining M9.2 VM-OFF batch is scoped Hardware PASS:
capture_3zte9zmb840 snapshots; exactly two new STARTs1→2→3, Voice expiry revoke,
new BACKWARD intent/fresh-proof logical STOP40ms before expiry, OFF/HAND Voice
refusal, idle Voice STOP under HAND and return VOICE/no restart. Read PROJECT_STATUS
and B_LITE_M9_2_VOICE_VM_OFF_HARDWARE_CLOSEOUT. Preserve interrupted raw status and
operator Ctrl+C addendum; console duplicated/truncated boot data is an unresolved
log anomaly, not proved repeated physical reset/firmware cause. No test repeat,
build/helper/source change or Codex hardware/flash/commit/push. Operator may progress
to existing first powered Voice runbook section3 with one necessary STM32-only
profile deployment VM OFF, readback and physical/source/baseline/cutoff gates;
powered is not yet PASS. Prepare all3 terminals before Wi-Fi switch. Active
cross-source/physical STOP, microphone/full B2/ground/MOTOR-STARTUP-01 OPEN;
active Hand-loss DEFERRED. Older pending-remaining-batch notes are historical.

Latest13December operator M9.2 hardware update: exact STM32 VM-OFF/Bridge
software_20261213_02 deployed/full-readback PASS; Hand unchanged. Scoped VM-OFF
FORWARD/two KEEP/central STOPPED ACK/inhibited ending accepted; independent active
STOP cause NOT ISOLATED (stop_ms equals last beacon+160; comm_soft increased).
Read PROJECT_STATUS and docs/testing/B_LITE_M9_2_VOICE_VM_OFF_HARDWARE_CLOSEOUT.md.
Preserve capture_4ekhq16r FAIL/INTERRUPTED and separate operator Ctrl+C addendum;
do not repeat successful FORWARD, Hand mapping, deploy/build/regression. Console:
open once VM OFF, wait5s/readiness then mode; keep open across tests. Follow
B_LITE_M9_2_VOICE_NEXT_SESSION_RUNBOOK: prepare all3 terminals before switching
Wi-Fi; one remaining VM-OFF batch, offline review, then conditional powered Voice
session. No firmware/helper expansion or Codex hardware/reset/flash/commit/push.
Powered firmware not yet deployed; full B2/ground/MOTOR-STARTUP-01 OPEN, active
Hand-loss DEFERRED. Earlier software-only/pending-deployment notes are historical.

Latest13December M9.2 separately authorized software task is complete:
Voice-to-B-Lite adapter Implemented/Host-tested/Bridge+both STM32-built, serial-j1.
Read PROJECT_STATUS and docs/testing/B_LITE_M9_2_VOICE_CLOSEOUT.md first. New
candidate B_LITE/M9_2_VOICE/software_20261213_02 is NOT FLASHED/HARDWARE-VERIFIED;
Hand artifact retained, current deployed hardware remains M9.1 below. DeviceKEEP50ms,
central mode/results, original safety deadlines and4s bound. No automatic START
replay or fault clear. Next operator VM-OFF only per its runbook; no Codex board
access, flash, motor operation, commit, tag or push. Active Hand-loss DEFERRED,
long continuous/physical90deg/active spoken STOP/full B2/ground remain unaccepted.
Earlier stop-before-M9.2 instructions below are historical for the prior checkpoint.

Latest13December operator checkpoint: M9.1 B-Lite physical Hand motor motion4/4
and independent Dead-man release STOP are accepted only for the secured unloaded
bench. Current manifest is B_LITE/BRIDGE_UART_RECOVERY/software_20261213_01.
Read PROJECT_STATUS and docs/testing/M9_1_HAND_BENCH_CHECKPOINT.md first. Active
communication loss remains PENDING/DEFERRED; ground, standalone, full B2 and
MOTOR-STARTUP-01 are not accepted. User authorizes this local checkpoint commit
and annotated m9.1-hand-bench-verified tag only, no push. Stop before M9.2 Voice
implementation. Older pending-hardware/next-action statements below are historical
where superseded by this checkpoint and the latest operator-confirmed evidence.

## 1. Project Context

Project: STM32F407-based wheelchair model controlled by
hand gestures and voice commands, with monitoring and
fault handling.

Main components:
- STM32F407: central controller, command processing,
  state machine, motor control and safety.
- ESP32 #1: hand gesture transmitter using ESP-NOW.
- ESP32 #2: ESP-NOW receiver and UART bridge.
- PC: future voice recognition using Whisper/whisper.cpp.

B1 has operator-accepted Conditional Hardware PASS — Core Hand Control (VM-OFF).
B2 targeted Motion Fault Correction has Hardware Retest PASS for bounded FORWARD/
VM-OFF: expected zero-feedback startup440ms, first cause preserved, no unexpected
B2_MOTION reproduced. Full B2 hardware acceptance/powered safety remain OPEN.
Read docs/testing/B2_ICR_MOTION_FAULT_HARDWARE_RETEST_CLOSEOUT.md for historical scope.
The approved B-Lite pivot supersedes its next-action schedule; follow
docs/testing/B_LITE_COMM_RECOVERY_RETEST_RUNBOOK.md for the new candidate. Preserve
historical latched-fault/first-record evidence. Recurring
post-flash UART/session synchronization limitation B2-UART-SYNC-01 remains OPEN.
B1 motor output remains permanently inhibited; no full B1/powered safety PASS. Historical motor/encoder bench
results remain valid only within their recorded scope.

Read PROJECT_STATUS.md for the latest confirmed status.
Do not assume that planned features are implemented.

## Current approved architecture — 12/12/2026

Latest approved implementation13December supersedes the review-only next action:
Bridge FRAME/PARITY/BREAK/DATA_BREAK recovery Implemented/Host-tested/Bridge-built
757728 bytes SHA212efe88…7c2.35 Bridge cases × normal/sanitizer,8 unchanged STM32
gate executions and122 tooling tests PASS. Exact Hand/STM32 retained; no source/
protocol/deadline/Monitor/PI changes there. Read B_LITE_BRIDGE_UART_RECOVERY_CLOSEOUT
and B_LITE_BRIDGE_UART_RECOVERY_RETEST_RUNBOOK in docs/testing. Next: operator VM
OFF flash-bridge-only/MAC/full readback, then one live recovery→VM ON→FORWARD capture.
No Hand/milestone retest, additional helper/reset campaign or Codex board access.
New Bridge not flashed/Hardware-verified; original physical trigger unresolved;
hard latches/fresh press remain mandatory. Full B2/MOTOR-STARTUP-01 OPEN.

Latest13December overrides the idle-test next action below: stable-VM idle FAILED
at first snapshot, TRANSPORT2/seq0 with STM32 UART/parser/overflow0. Stop helper/
power/reset loops. Read docs/testing/B_LITE_VM_STABLE_BOOT_FAILURE_REVIEW.md.
Existing host tests reproduce one UART_FRAME_ERR→Bridge hard latch/report blockade;
unique physical cause remains unconfirmed. Next proposed action is software-only
Bridge recoverable line-event handling with STOP/discard/fresh resync; retain true
hard latches, all deadlines/guards and release/Neutral/new press. Not implemented
or built in this review; no new hardware command, helper or firmware deployment.
Preserve Hand4/4/evidence; powered motion/full B2/MOTOR-STARTUP-01 remain BLOCKED/OPEN.

Current13December next action supersedes the switch-check paragraph below:
OUT+ checks j6vuk1qt/zlpwh9aw failed (soft session renewal, fault0, no observed
STM32 reset). Follow docs/testing/B_LITE_VM_STABLE_BOOT_IDLE_RUNBOOK.md only:
retain all USB/TB VCC before VM, restart Bridge EN once then STM32 RESET/NRST once
after VM settles, run idle-vm-on --vm-on-confirmed. No K0/motion.
65 focused tooling tests PASS; hardware pending; no firmware/manifest change.
No old OFF→ON/--then-forward retry, Hand retest, build/flash or Codex device access.
Review idle evidence before any direct stable-VM first pulse; full B2 remains OPEN.

Latest13December: operator moved VM switch IN+→OUT+ of LM2596; fuse3A near battery
positive and GND/caps retained. Post-change voltage checks reported satisfactory,
no new numeric readings given. Record updated; communication outcome pending.
Run only docs/testing/B_LITE_VM_OUTPUT_SWITCH_CHECK_RUNBOOK.md: vm-on-check starts
VM OFF,60s switch/Enter window,10s released/no-motion observation; explicit
--then-forward permits immediate fresh-press FORWARD only after CHECK PASS in SAME
capture. No Hand/milestone retests, extra baseline, manual resets, build/reflash.
53 focused host tooling tests PASS; no new hardware PASS. Runtime limits and scoped
source acceptance/unknowns unchanged. Failed check: cut VM/stop, no retry loop.
No Codex board access/reset/commit/push; full B2/MOTOR-STARTUP-01 remain OPEN.

13December final Hand V2 update: raw44s/88-row capture verified. Proper mounting
rotation Xh=-Ys,Yh=-Xs,Zh=-Zs applies to both accel and gyro before HG calibration;
Neutral10/enter12/dwell120, all runtime protections intact. Hand-only software
closeout and one-j1 target build PASS; original NOT FLASHED status is historical.
Read docs/testing/B_LITE_HAND_MOUNT_V2_CLOSEOUT.md and its retest runbook. New
manifest docs/testing/evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/final_manifest.json
retains exact STM32/Bridge candidates. Latest acceptance and next action are above. Do not repeat raw orientation capture or old communication/active STOP
campaign. Preserve previous mounting4/4 PASS; no Codex board access/flash/commit/push.

Latest operator execution update: conditional secured wheels-off-ground powered
bench may precede incomplete active VM-OFF STOP/loss/reset cases. Stop the solo
manual-encoder/assistant arrangement. Read docs/testing/B_LITE_POWERED_BENCH_RUNBOOK.md.
Final Hand mounting correction is built; corrected-image control must first be
revalidated VM-OFF before powered admission. Physical fuse/source/current limit/cutoff,
fixture/decoupling/STBY and powered-profile VM-OFF safe baseline are essential.
Powered motion is NOT admitted until these pass. Deferred tests remain OPEN and
must pass on bench before ground/full acceptance; MOTOR-STARTUP-01 OPEN. This
changes execution order only, with all runtime protections and old evidence intact.

Operator approved B-Lite (Simplified ICR) on develop. Read docs/architecture/B_LITE.md,
docs/protocols/B_LITE.md and PROJECT_STATUS.md. Hand publishes current state without
binding/motor permission; Bridge is a latest-report gateway; STM32 retains final
authority, freshness, boot/session proof and fresh release/Neutral/press. Wire3
uses the retained codec/layout with explicit incompatible-version rejection;
legacy wire2 remains selectable with ICR_LITE=0. Snapshot v3 remains 88 words.
Current policy: recoverable framing/source expiry/peer interruption and successfully
repaired PE/NE/FE/ORE revoke motion and automatically restore communication only
after fresh validated source. No K0 solely for transient communication; release/
VALID Neutral/new press remains mandatory. Hard motor/encoder/startup/capacity/
schema/integrity/unrecoverable driver/LINK_FAULT never auto-clear. Failed UART
abort/re-arm is bounded to one attempt and needs explicit repair/reset. Retain the
already-verified Bridge image; the final Hand V2 manifest supersedes the older
Hand image for its operator deployment. Retain the historical policy candidate. Read
docs/testing/B_LITE_COMM_RECOVERY_CLOSEOUT.md; no old hard-fault downgrade.
Stop the old bootstrap/RF-hold diagnostic campaign: no analyzer, extra measurement
wiring, controlled Bridge reset or repeated baseline investigation. Hardware is
operator-led after software closeout. Physical UART cause is unresolved, not fixed
by an architecture claim. All mandatory VM-OFF/powered gates remain in force.
Preserve all M1–M8/B1/B2 work, candidates and failures; follow
docs/testing/EVIDENCE_RETENTION.md. No deletion/move/untracking/commit/push without
explicit approval. No timeout/pin/gain/monitor changes. MOTOR-STARTUP-01 OPEN.

### Retained ICR transition context — 11/12/2026

Integrated Control Runtime (ICR), Option B, is the active architecture on
`develop`. `feature/demo-runtime` preserves the pre-transition M9 checkpoint;
`main` retains development history. Read docs/architecture/ICR_B1.md and
PROJECT_STATUS.md. Grant per REPORT, Atomic Closure, RX Clean Barrier and
Work Budget are not constraints on the ICR path; preserve their historical
source/evidence/profiles. Do not resume M2-D1 diagnostics or flash M2-D1.
B1 is communication/Safety only, HAND only, no real motion or mock sensor
CLEAR authorizing motors. Protocol v2 implementation was authorized for B1;
further incompatible protocol changes still need operator approval.
Operator authorizes a local B1 checkpoint; no remote push. Read
docs/testing/B1_ICR_CONDITIONAL_ACCEPTANCE.md for scope and known limitations.
MOTOR-STARTUP-01 remains OPEN; essential missing active Bridge/STM32 reset-safety
tests must be completed in B2 VM-OFF before powered testing.

## 2. Source of Truth

Priority:
1. Latest hardware and test results confirmed by the user.
2. Official graduation thesis requirements.
3. Approved technical decisions in the repository.
4. Existing firmware and configuration files.
5. Initial design documents.
6. AI-generated suggestions.

If sources conflict, explain the conflict.
Do not silently change an approved design.

## 3. Repository Structure

- firmware/stm32_controller/
- firmware/esp32_hand/
- firmware/esp32_bridge/
- docs/architecture/
- docs/hardware/
- docs/protocols/
- docs/testing/
- tools/

Keep changes within the relevant module whenever possible.

## 4. Development Environment

Target platforms:
- STM32F407 with STM32CubeIDE, STM32 HAL and C.
- ESP32 with ESP-IDF and C.
- Ubuntu Linux development environment.

Before writing platform-specific code:
- Inspect existing project files.
- Verify the actual MCU variant.
- Verify framework and SDK versions.
- Verify peripheral and pin configuration.
- Check API compatibility with the installed SDK.

Never invent GPIO assignments, UART instances,
timer channels, clock settings or electrical parameters.

Do not switch frameworks without explicit approval.

## 5. Embedded C Rules

- Prefer C for firmware.
- Use clear module boundaries and responsibilities.
- Keep interfaces small and testable.
- Avoid unnecessary dynamic memory allocation.
- Avoid blocking delays in time-critical paths.
- Handle timeout, invalid packets and buffer overflow.
- Consider interrupt/main-loop concurrency.
- Use volatile where appropriate, but do not assume
  volatile alone guarantees synchronization.
- Keep interrupt handlers short.
- Use explicit integer types for communication protocols.
- Validate lengths, ranges and packet integrity.
- Avoid undefined behavior and unsafe buffer operations.

Explain important hardware assumptions and tradeoffs.

## 6. STM32 Rules

- Prefer STM32 HAL for peripheral integration.
- Preserve STM32CubeMX-generated configuration.
- Keep custom logic in separate C/H modules where possible.
- If modifying generated files, respect USER CODE sections.
- Do not modify clock, interrupt priority or pin
  assignments without explaining the reason.
- Use non-blocking communication where practical.
- Separate parser, command management, safety logic
  and motor control.

Do not introduce FreeRTOS unless explicitly approved.

## 7. ESP32 Rules

- Use ESP-IDF APIs compatible with the installed version.
- Keep ESP-NOW callbacks short and non-blocking.
- Validate received packet length and contents.
- Handle communication loss and reset scenarios.
- Avoid heavy processing inside Wi-Fi callbacks.
- Use appropriate synchronization between callbacks
  and application tasks.

Do not assume that ESP-NOW transmission success means
the STM32 has received or executed a command.

## 8. Protocol Rules

The communication protocol must be documented in
docs/protocols/ before integration.

Requirements:
- Explicit packet format.
- Defined command IDs.
- Sequence number handling.
- Length validation.
- Integrity checking where specified.
- Timeout behavior.
- Defined STOP and fault behavior.

Do not invent a final packet format without approval.

## 9. Safety Rules

STM32 is the final authority for motion control.

Safety requirements:
- Startup and reset must default to a safe state.
- Invalid packets must not trigger motion.
- Communication timeout must stop commanded motion.
- STOP must receive priority handling.
- Recovery after communication faults must not
  automatically restart motion.
- Unexpected states must be handled explicitly.

Do not claim physical safety based only on simulation.

## 10. Current Hardware Limitations

Motor/encoder hardware has historical bench integration results documented
in PROJECT_STATUS.md. It is not integrated into the ICR B1 execution path; B1 does not activate PWM/STBY.
B2 now has a software integration adapter and distinct VM-OFF/powered build profiles,
with a targeted corrected FORWARD VM-OFF retest PASS; other B2 cases remain pending.
VM-OFF holds STBY LOW/CCR0. Do not generalize
bench or host results to the model.

Allowed:
- Mock commands.
- Mock motor interfaces.
- Parser tests.
- Protocol tests.
- State machine tests.
- Communication tests on available boards.

Not allowed:
- Claiming ICR motor control is hardware-tested.
- Claiming encoder verification beyond the recorded historical bench scope.
- Claiming PI tuning is complete.
- Inventing experimental measurements.

Check PROJECT_STATUS.md for updates before each task.

## 11. Implementation Workflow

For every development task:

1. Inspect relevant existing files.
2. Summarize the intended change.
3. Identify missing hardware or configuration details.
4. Implement the smallest reasonable change.
5. Run available build or software tests.
6. Report results and remaining limitations.

Avoid unrelated refactoring.

Do not overwrite working configurations without approval.
Do not commit or push unless explicitly requested.

Do not flash hardware automatically.
Ask before commands that can change device state.

## 12. Verification Levels

Always distinguish:

- Code written.
- Build successful.
- Firmware flashed.
- Software test passed.
- Hardware test passed.
- Integration test passed.

A successful build does not prove hardware functionality.

Never invent log output, test results or measurements.

When tools or hardware are unavailable, clearly state
what was not verified.

## 13. Response Format

Respond to the user in Vietnamese.

For implementation tasks, include:

1. Objective.
2. Files changed.
3. Important design decisions.
4. Build and test results.
5. Hardware verification instructions.
6. Known issues and next steps.

Be concise but technically precise.

For debugging:
Symptom -> Hypothesis -> Check -> Result ->
Conclusion -> Fix.

Do not report a hypothesis as a confirmed root cause.

## 14. Operator-led hardware workflow — B2 onward

Default workflow is SOFTWARE-ONLY implementation/relevant host tests/firmware build/
bounded hardware scripts and runbook, then STOP. Commands must work from a fresh
terminal with exact cwd/environment/parameters, expected results and stop conditions.
Operator + ChatGPT run hardware tests; scripts save raw evidence, identities,
timestamps/results without continuous agent monitoring. Codex does not coordinate
realtime hardware captures by default. No firmware correction during hardware tests.
Codex receives the report/evidence for offline verification/status closeout; any
correction is a separate software task. Explicit future operator instructions may
change this default. See docs/testing/OPERATOR_LED_HARDWARE_WORKFLOW.md.
