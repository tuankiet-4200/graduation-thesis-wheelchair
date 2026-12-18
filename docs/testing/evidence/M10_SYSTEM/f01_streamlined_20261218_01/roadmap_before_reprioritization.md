**Current18December — F-01 session06 ABORT: demonstrated host target expectation defect.**
359 original files unchanged;99 raw snapshot/companion pairs and299 CLI receipts
verified. Sole confirmed Forward: generation1, actual +30000/+30000millirpm,
MOTION_FORWARD at tick5595106 (start5594907,199ms elapsed), same companion ACK415.
RF5 compiled source/default30RPM and previous accepted Forward agree; host/mock
incorrectly expected18RPM. Correct exact host expectation30RPM; no firmware change,
range broadening, timing/STOP/authority/fault guard change. Raw ABORT/exit2/null
incomplete PC receipt and missing fault ending preserved. Cleanup STOPPED report
5595196 is not an observed backend stop_ms. Monitor/K0 remain HARDWARE PENDING.
28 focused tests +four exact assembled F-01 mocks PASS (normal, wrong target,
wrong fault, held-K0 unexpected recovery); no Held-source/Triple/direction repeat.
Fresh f01_recovery_vmoff_20261218_07 pins the same deployed Hand diagnostic/RF5
Bridge/STM32F-01 OBSTACLE0/VoiceV3. Zero actual execution, one planned explicitly
confirmed logical START then restricted recovery +ARM-only/STOP; no auto retry.
[Raw/source review](M10_F01_TARGET_GUARD_REVIEW.md),
[one-terminal command](M10_INDEPENDENT_VM_OFF_OPERATOR_RUNBOOK.md). Current edits uncommitted for review; no push,
firmware build/flash/reset/readback, hardware IO or powered operation. VM stays off.

**Current18December — Held-source04 SCOPED HARDWARE PASS; no repeat.**
167 raw snapshot/companion pairs/502 CLI receipts verified. Explicit ENTER precedes
actual HAND ACK/new epoch; held gate7159ms and release tail7171ms,0START/output.
Capture INTENTIONAL_OPERATOR_CLOSURE, both exits0, final VM OFF receipt, ABORT null.
resync+1 on released Hand proof clears prior comm_hold; no new soft/hard/UART/parser/
overflow. Earlier ABORTs retained. [Closeout](M10_HELD_SOURCE_HARDWARE_CLOSEOUT.md).
Tooling3fa9673c retains automatic physical proofs +explicit mode/START/K0 authorization,
readable prompts/full raw and concise file-backed outcomes. EOF guard7e228321
rejects closed stdin as authorization.34 focused host tests PASS; final exact
simplified F-01 mock PASS. Fresh f01_recovery_vmoff_20261218_06 is unexecuted. Archive
overlays preserve both unused preparations; no fabricated hardware PASS. F-01 remains HARDWARE PENDING, with same diagnostic Hand /
RF5 Bridge /STM32F-01 OBSTACLE0/V3. No firmware/build/flash/reset/readback/hardware IO.
Repository checkpoint uses existing retention policy:16962-file archive full restore/
SHA/mode PASS,75 historical payloads intact, selective Git/source visibility changes
only. [Retention/audit](M10_HELD_CHECKPOINT_RETENTION.md). No push/main merge.
Active arbitration/cross-sourceSTOP/loss-recovery, IWDG, sensors and ground scopes remain.

**Current18December — held-source03 ABORT retained; physical gates now automatic.**
133 raw snapshot/companion pairs/400 CLI verified:0START/generation/output; transport
counters flat. Full7s admission and40 valid local FORWARD observations are evidenced,
but no HAND request/ACK: intended mode-transition scope remains incomplete.35s typed
HELD gate expired despite valid physical input; partial keystrokes are not retained.
Intentional tilt cancels Neutral click eligibility; no Triple firmware defect claimed.
HELD/RELEASED typing removed: existing actual button/gesture predicates use the prior
35s action budget. Each mode request requires explicit fresh ENTER authorization;
K0 remains physical/manual with explicit ENTER confirmation; START/ARM/VM attestations
remain manual. Routine display quiet during prompts; full raw/logging/health unchanged.
Fresh held_source_vmoff_20261218_04 and f01_recovery_vmoff_20261218_04; old03 ABORT/
unused pins intact.9 focused UI/admission tests and both assembled flows +missing
physical proof abort PASS. [Review](M10_AUTOMATIC_PHYSICAL_GATE_REVIEW.md),
[commands](M10_INDEPENDENT_VM_OFF_OPERATOR_RUNBOOK.md). Same firmware,
serial initialization, safety deadlines and V3; VM disconnected. No firmware/build/
flash/reset/readback/hardware execution/commit/push or repeated Triple/directions.

**Current18December — held-source02 early-press ABORT preserved; admission cues corrected.**
Readable startup/calibration and VOICE ACK passed. CLICK PRESS arrived5.457s afterACK,
while16 samples spanned4882ms: no full7s admission, no HELD prompt or START. Guard
correctly rejected raw0/debounced2; operator interpretation of READY remains inferred.
Mode ACK now explicitly says ADMISSION NOT COMPLETE/KEEP RELEASED+NEUTRAL; only the
completed7s gate prints ADMISSION PASS — NOW PRESS AND HOLD DEADMAN, TILT FORWARD.
F-01 keeps released/Neutral through text-fault admission and gives a later recovery
press cue. Serial57600→115200 procedure, guards, deadlines, firmware/V3 unchanged.
Fresh independent held_source_vmoff_20261218_03 and f01_recovery_vmoff_20261218_03;
old ABORT/unused session02 pins retained. [Review](M10_HELD_ADMISSION_CUE_REVIEW.md),
[commands](M10_INDEPENDENT_VM_OFF_OPERATOR_RUNBOOK.md). Hardware scopes
remain pending; no Triple/direction repeat, build, flash, reset, readback, hardware IO,
commit or push. VM stays physically disconnected.

**Current18December — held-source01 startup ABORT retained; shared connection candidate prepared.**
Raw H16208/B15951 bytes are non-text; valid115200/8N1/exclusive settings do not prove
wire baud. No readable reset/calibration, VOICE TX/ACK, STM32 capture or held gesture.
Unique physical/driver cause remains unresolved; not a demonstrated firmware fault.
Shared open_console now requests one57600→115200 baud edge on the same descriptor,
records configuration steps, no flush/reopen; initial5s/clean5s/max30s and all later
corruption/reset/calibration/ACK/freshness/output guards unchanged. Software mock
PASS is not a claim of physical repair. Corrected new review labels held/f01;
original erroneous triple label and all ABORT/unused old pins remain untouched.
Fresh held_source_vmoff_20261218_02 and f01_recovery_vmoff_20261218_02 use the same
connection correction/current seven readbacks.5 focused connection tests +15
freshness/settling tests and both assembled normal flows +exact bad-byte abort PASS.
[Cause/candidate review](M10_SHARED_CONSOLE_CONNECTION_REVIEW.md),
[session02 commands](M10_INDEPENDENT_VM_OFF_OPERATOR_RUNBOOK.md).
RF5/F-01/V3/Triple/direction acceptances unchanged; VM stays disconnected. No build,
firmware edit, reset, flash, new readback, hardware execution, commit or push.

**Current18December — held-source and F-01 independent operator preparation READY; hardware pending.**
Continue local develop9d6f1aaa; no new commit/push or firmware/runtime/build/hardware action.
Two fresh one-terminal scopes: held_source_vmoff_20261218_01 (0START, no UDP/mic/Triple)
and f01_recovery_vmoff_20261218_01 (exactly1 manual logical START, Monitor fault,
restricted HAND/K0, fresh release proof, ARM-only/STOP). Current diagnostic Hand
f463b1d8…475ee56 and seven actual deployment readbacks pinned; Bridge/STM32/V3 unchanged,
STM32_OBSTACLE0. Receipt gate now matches deployed40ms RX/sample and120ms beacon limits,
with uint32 wrap, session/flags and missing/invalid data checks; have_rx alone cannot pass.
8 focused host tests +both final assembled normal flows +stale-proof abort PASS;
prior15 mock branches reused, not broadly repeated. Raw ABORTs/history retained.
[Operator commands](M10_INDEPENDENT_VM_OFF_OPERATOR_RUNBOOK.md),
[preparation/gap review](M10_INDEPENDENT_PREPARATION_REVIEW.md).
Stationary Triple scope remains closed; no F/B/L/R reacceptance. XSTOP ACK/feedback silence/
intermittent eligibility causes remain open; active system/CPU-hang/sensors/ground scopes
remain separate. Both new sessions have no execution markers or fabricated hardware PASS.

**Current18December — stationary Triple Click functional scope CLOSED; raw campaigns remain ABORT.**
Diagnostic Hand5b6f6d88/app776816 SHA f463b1d8…475ee56 deployed/full3-image byte+SHA
identity PASS; unchanged BridgeRF5 a66b6413…488c / STM32F-01 d839cf56…627a / VoiceV3.
HAND→VOICE636ms (press156/129/105,gap146/80), COMPLETE n3, matching Hand/Bridge and
actual central VOICE ACK;23 postACK pairs prove7160ms settled output-off,0START.
82 raw snapshot pairs/247 CLI receipts and7 retained image identities verified;
305 latest files +291 prior files unchanged. Prior943ms VOICE→HAND functional PASS
retained on timing-only Hand06c4…8dea37; its original7s gate remains incomplete.
Latest settled marker/capture intentional closure precede final attestation ABORT;
original console planned=false/exit-2 and ABORT remain. User VM-never-connected
confirmation is a separate addendum, without invented disconnect time/finish receipt.
[Closeout](M10_STATIONARY_TRIPLE_CLICK_CLOSEOUT.md),
[independent remaining scopes](M10_REMAINING_INDEPENDENT_VM_OFF_PLAN.md).
No more stationary Triple/direction repetition or timing/firmware optimization.
Intermittent ELIGIBILITY_LOST and HAND UDP STOP timeout/rootcause remain OPEN.
Next: independent held-source0START and F-01 exactly1 logical START, then missing
active arbitration/cross-sourceSTOP/loss-recovery. Legacy standalone launcher uses
old Hand14c identity: adapt fresh preparation+mock selected scope before execution;
no old consumed-session reuse. Sensors deferred/OBSTACLE0, IWDG/ground/system gaps
remain. Current closeout performs offline evidence work/local checkpoint only;
no Codex hardware, build, reset, flash, runtime change or push. VM stays disconnected.
Earlier NOT DEPLOYED/PENDING stationary-Triple statements below are historical.

**Current18December — diagnostic-only Hand checkpoint/build/operator preparation complete.**
Local5b6f6d88536625b90e866f728d4ce334c7960685; ONE Hand RF5 target buildPASS, app776816
SHAf463b1d8c84b375e578729571a6225a25d3fa5d60c28329279b68e413475ee56. SDK config
identical; functional timing/eligibility/deadmanSTOP/authority/protocol unchanged.
Reject-only log overhead/staticframe656B acknowledged, no WCET/high-water claim.
[Build review](M10_HAND_ELIGIBILITY_DIAGNOSTIC_BUILD.md), [single-terminal
operator commands](M10_HAND_ELIGIBILITY_DIAGNOSTIC_RUNBOOK.md). Approved
Hand-only flashMAC/by-path/full3-image byte/SHA readback; Bridge/STM32 retained.
Then ONE RF-only HAND→VOICE/0START: freshHANDACK,7s off/stationary, correlated actual
VOICEACK+fullsampled7ssettle. No UDP/mic/START/VOICE→HAND repeat.5decoder tests and
3assembled operator mocksPASS;54native source results reused. ELIGIBILITY_LOST
reports current failed bits,RF/IMU ages/mailbox/state/debounce; success preserves
ACK/tail only, neither invents previous cause. NOT DEPLOYED/HARDWARE PENDING.
Prior evidence/archives/checkpoints/V3 preserved; no Codex hardware/reset/flash or
push. VM stays disconnected. Other M10 fault/arbitration/sensor/IWDG/ground scopes
remain separate; old consumed sessions are not to be rerun or repinned.
Earlier pre-approval holds below historical where superseded by this specific approval.

**Current18December — RF-only Triple eligibility failure investigated; no next hardware campaign.**
129failed files/ABORT preserved;29raw pairs/88CLI verified,0START/output/fault,
onlyHANDACK. First186ms click qualifies; secondLOW candidate9ms is canceled by
aggregate eligibility, not a completed9ms press or a timing-threshold rejection.
Exact radio/RF/mailbox/sample-state predicates were not retained at that instant.
[Predicate/main-loop review](M10_TRIPLE_ELIGIBILITY_REVIEW.md): ordinary
hand state/authority is not a direct Neutral predicate. Actual Hand-loop all-valid
HAND andVOICE baselines complete; RF age120 or mailbox loss at secondcandidate9ms
both reproduce the same signature. No unique live cause or HAND-specific firmware
behavior defect established.54/54 focused native normal+san PASS incl per-predicate
injections, releaseSTOP, lostACK/faultquery; not hardware cause/WCET acceptance.
Only Hand app gains reject-only exact predicate mask,RF/IMU ages,button before/after
and hold diagnostics; gate/timings/common/RF/Bridge/STM32/V3 unchanged. Candidate is
NOT TARGET-BUILT/NOT DEPLOYED; deployed Hand6293c410 app06c4…8dea37 retained. No new
hardware procedure, build/flash/reset/commit/push. VM disconnected. Prior943ms
VOICE→HAND PASS retained; reverse/held/F-01 and system communication gaps remain.
Do not run or repin historical scripts against this unbuilt diagnostic overlay.
Earlier proposed continuation commands below are on hold pending investigation review.

**Current18December — HAND UDP STOP unconfirmed; remaining button test decoupled from network.**
Failed hand_to_voice_20261218_01 preserved165files/ABORT;39pairs/120CLI raw/hash/decode
PASS, freshHANDACK/Neutral/powersavePASS,0START/output. PC sent directSTOP only
(noARM/OPEN), no matching reply within150ms, actualexit2/UNCERTAIN. Last pair was
42ms before send; extra unpaired read afterABORT cannot identify UDP STOP cause.
Client/source permit STOP inHAND; no demonstrated WRONG_MODE or unique firmware
rootcause. [Review/open M10-XSTOP-ACK-01](M10_HAND_UDP_STOP_REVIEW.md).
Cross-source UDP STOP confirmation remains OPEN for dedicated communication/
arbitration fault scope; no firmware fix or timeout tuning justified here.
[RF-only one-command HAND→VOICE](M10_HAND_TO_VOICE_RF_ONLY_RUNBOOK.md)
removes unnecessary C1/network/UDP/Voice dependencies. FreshactualHANDACK +7s
independent output-off/stationary admission, continuous0START/fault/freshness guards,
ONE physical Triple toVOICE and corrected postACK7s proof retained. No Wi-Fi switch
or Home prompt/cleanup; no fake UDP PASS.4focused host checks +complete assembled
mockPASS with network/Voice calls forbidden. Original VOICE→HAND943ms functional
PASS retained; reverse/held/F-01/system gaps pending. No firmware change/build/flash/
readback/reset/hardware/commit/push. VM disconnected; prior artifacts/V3 preserved.
Earlier network-coupled runbooks below historical where superseded.

**Current18December — natural VOICE→HAND functional PASS; host settling race corrected.**
Hand timing6293c410/app776240 SHA06c4e9c3…8dea37 actually deployed/full3-image readback
PASS.943ms gesture (press192/187/167,gap148/229) COMPLETE +correlated Hand/Bridge/
central HAND ACK,0START/output accepted independently. Original291-file deployment/
trial ABORT/captureFAIL/actual-2 exits retained.77pairs/232CLI decode/hash PASS.
Host7.029s sinceACK triggered assertion while postACK central proof only6788ms;
latest sample age0.171s, no stale/fault/START. Not a demonstrated firmware defect.
[Closeout](M10_TRIPLE_SETTLING_CLOSEOUT.md). Typed accumulating-duration
state now polls inside unchanged40s budget; genuine safety/ACK/freshness failures
still abort.7focused tests +one actual assembled remaining-direction mock PASS.
[One-command remaining HAND→VOICE](M10_HAND_TO_VOICE_RUNBOOK.md) uses
fresh actual HAND admission, ONE physical Triple toVOICE, complete7s telemetry,
0START/no mic/held/F-01. No repeated VOICE→HAND physical test or new readback.
No firmware edit/build/flash/reset/hardware/commit/push; V3/RF5/STOP/authority/runtime
guards unchanged. VM disconnected. HAND→VOICE/held/F-01 and wider M10 gaps pending.
Earlier combined/two-toggle preparations below historical where superseded.

**Current18December — approved natural Triple Click checkpoint/build/operator preparation complete.**
Local checkpoint6293c410d3f7c0208b3c1bdd29bd5ef328fa6f90; reviewed Hand timing/edge logs
and34native PASS retained. ONE Hand target build PASS, app776240 SHA06c4e9c390f7a43a
979cf3afaae9760d28046f6c4c45482343e8f2d8e18dea37; config identical to deployed Hand.
No Bridge/STM32 build/flash, V3/protocol/STOP/authority/deadlines unchanged. Source+
artifacts archives restore verified; prior RF5/Voice/checkpoints/raw failures retained.
[Build closeout](M10_HAND_TIMING_BUILD_CLOSEOUT.md), [3-command operator
runbook](M10_HAND_TIMING_DEPLOY_RUNBOOK.md). New Hand-only flash uses
actual MAC/by-path0:4,one ROM/stub/write +3supported whole-image readbacks, app reset
only after full identity. Then isolated natural HAND→VOICE/0START with single-open
console/current telemetry/STOP/ACK+7ssettle; no mic/held-source/F-01.8focused mock
cases PASS; actual deployment/hardware switching PENDING. No Codex device access,
push or powered operation. VM remains physically disconnected. Further integration
checks follow review of this isolated result; sensor/IWDG/system/ground gaps open.
Earlier NOT BUILT statuses below historical where superseded.

**Current18December — natural Triple Click timing candidate SOFTWARE-VERIFIED, NOT BUILT/DEPLOYED.**
Latest independent Triple attempt preserved885 files/ABORT;276 raw pairs/829CLI hash+
decode PASS, initial VOICE ACK/readiness/STOP/pause passed,0START/output, allVOICE,
no new comm/error deltas. Unlike06, post-pause input stayed calibratedNeutral;
noHandREQUEST/HANDACK.500ms button logs cannot prove exact physical press/gaps.
[Review](M10_TRIPLE_CLICK_TIMING_REVIEW.md). Hand observer now20ms debounce,
press60–400/gap60–600/total≤2000ms inclusive through third debounced release, no1s
minimum. Neutral/invalid cancellation/deadman first-HIGH STOP/authority/anti-replay/
held/F-01/deadlines retained. Edge-only measured diagnostics after STOP/report;
no periodic flood.3firmware files changed (Hand observer+app); no Bridge/STM32/V3
change.34/34 focused fresh native normal+san executions PASS; target timing/stack/
physical reliability pending. Intermediate test-assertion FAIL/source preserved.
[Isolated VM-OFF plan](M10_TRIPLE_CLICK_ISOLATED_VM_OFF_PLAN.md): after
review+Hand-only build/deployment approval, exactly HAND thenVOICE toggles/0START,
no mic/held/F-01/repeated direction campaign. Old pinned scripts no longer runnable
against source overlay; do not repin historical attempts or execute consumed ones.
No firmware target build/flash/readback/reset/hardware/commit/push this task.
VM physically disconnected; all RF5/V3 artifacts/evidence/checkpoints retained.
Earlier plans below historical where superseded.

**Current18December — session07 preserved; one-terminal independent VM-OFF phases prepared.**
Official B retained26 initial Hand non-text bytes followed by readable POWERON boot/
calibrated Neutral; Bridge0 bad bytes. All32 files/ABORT preserved; no VOICE TX, PC
or SWD stage began. DTR/RTS requestedfalse, kernel115200/8N1/no flow/HUPCLon. Serial-open
transient is consistent with evidence; electrical reset cause not proven, no firmware
fault demonstrated. [Review](M10_RF5_SESSION07_SIMPLIFICATION.md).
[Short current runbook](M10_RF5_SIMPLE_VM_OFF_RUNBOOK.md) replaces separate
RX/reopen/A-B-C orchestration. Single open, initial5s transient allowance,5 clean seconds
+fresh calibrated Neutral/max30s then actual VOICE ACK/unchanged5s. Later corruption/
reset/calibration loss/stale stream aborts; all central/motion/STOP/authority deadlines
unchanged. Triple/held/resume closes independently with0START; F-01 separate1manual
START, expected rawexit2 retained. Session06 pending/negative-click PASS reused.
9focused tests +exact one-terminal mocks of both phases PASS; hardware pending.
No firmware/V3 changes, hardware/build/flash/readback/reset/commit/push. VM stays
physically disconnected. Old sessions01–07 and scoped successes/failures retained.
Physical obstacle tasks deferred; IWDG/system fault/ground/thesis measurements remain.
Earlier workflows below historical where superseded.

**Current18December — session06 scoped functional PASS; Triple Click unrecognized, whole ABORT retained.**
952 CLI/317 raw pairs +console/source hashes verified; zero START/output/fault,
always VOICE4, no new comm/error counters. C1 STOP RTT19.089ms; fresh Forward pending
then pause STOP RTT27.859ms; single/double/hold negative mode gates accepted. Earlier
stale transcript safely discarded; no general recognition acceptance. Long-hold
interval includes FAST_MOTION, so STOP increment is not release-only cause proof.
Raw Hand/Bridge contain zero hand_mode REQUEST/RESULT/UNKNOWN, only initial VOICE
ACK. Hand211002ms FAST_MOTION/need_neutral1 during attempted clicks cancels continuous
Neutral contract. No evidence of ACK-loss/parser defect; exact press/gaps unknown
from500ms/200ms state logs. [Closeout/verdicts](M10_RF5_SESSION06_CLOSEOUT.md).
Session06 raw ABORT/exit2/endings stay unchanged; held-source/VOICE return/F-01 open.
[Remaining-only07 runbook](M10_RF5_VM_OFF_REMAINING_RUNBOOK.md) skips verified
pending and negative clicks; fresh admission/mic pause then stationary Triple HAND,
held transition, Triple VOICE/resume and unchanged sole logical Monitor START/K0/
fresh ARM. Correlated actual ACK +7s post-ACK settled telemetry now has explicit
READY GATE cues. No fake old gate markers. Six focused tests +assembled remaining
mock PASS; first failed mock stream timeout retained, only its test-double wait
corrected, all production deadlines/protocol/authority/F-01/IO unchanged. RF5/V3
source/artifacts/checkpoints preserved; no hardware/build/flash/readback/reset,
commit or push. VM disconnected. Other sensor/IWDG/system/ground gaps unchanged.
Earlier states below historical where superseded.

**Current17December — session05 C1 host powersave-format defect fixed; session06 ready.**
Exact old line36 compared literal2 with observed `disable`; confirmed false rejection
of the same disabled enum. Session05 ABORT C1/network/profile_powersave/exit1 and
all raw files preserved.121 CLI receipts/40 pairs hash/decode PASS, zero counter
deltas; runtime iw/UDP never reached. B UI/calibration/actual VOICE ACK succeeded.
Session01 used the same condition and generic ERR trap, so shared cause is possible
but not proven without its missing profile value. [Closeout](M10_RF5_NM_POWERSAVE_CLOSEOUT.md).
Pure host parser now accepts numeric/symbolic/consistent annotated enums, requires
explicit disable2, rejects default/ignore/enable/unknown/contradictory/multivalue.
Full raw value retained; runtime `Power save: off` and UDP STOP still mandatory.
No setting, firmware, B/V3 runtime, communication/motion deadline or guard changed.
Five focused tests +three assembled symbolic-output mocks PASS: normal full flow,
profile enable rejected, runtime on rejected; negative paths launch no UDP client.
[Session06](M10_RF5_VM_OFF_RESUME_RUNBOOK.md) uses retained7 deployed identity
files, B reduced display/status, fresh VOICE ACK, zero-START button/held/pending
phase and exactly one authorized F-01 logical START/recovery. RX05 PASS remains;
its180s freshness expired, so one fresh30s RX06 window is needed, not a new campaign.
No build/flash/readback/reset, hardware execution, commit or push. VM disconnected.
Physical recovery/arbitration results still pending; sensors/IWDG/ground/system
limitations remain unchanged. Prior statuses below historical where superseded.

**Current17December — session04 operator Ctrl+C; display-only B improvement/session05.**
Actual VOICE ACK16:11:00.317286 UTC, valid Hand calibration and actual115200/8N1
kernel settings retained. ABORT16:11:11.556609 B KeyboardInterrupt unchanged; no A,
UDP or PC phase started. Session04/diagnostic04 roots inventoried unchanged; D2
PASS retained, not recast as failure or full M10 acceptance. [Closeout](M10_RF5_CONSOLE_USABILITY_CLOSEOUT.md).
B now suppresses repetitive MPU/CONTROL_INPUT only on display; immediate readiness/
mode/Triple Click/STOP/fault/recovery events,5s summaries and explicit READY/VOICE
ACK cue. Separate terminal_status.sh reads files only, writes no marker/evidence.
Five focused tests PASS; AST equivalence preserves raw/parser/timestamps/heartbeat/
deadlines after stripping display statements. One complete assembled mock PASS,
including sole manual confirmation/Monitor raw exit2 and planned A/B endings.
Old D2 receipt is older than existing180s limit: one fresh30s RX-only readiness
window is necessary before [session05](M10_RF5_VM_OFF_RESUME_RUNBOOK.md), not
another deployment/investigation. No automatic retry or deadline relaxation.
All RF5/F-01/V3 identities, prior artifacts/archives, zero/one START scopes and
physical VM isolation remain. No hardware execution/build/readback/reset, commit
or push. Remaining sensor/IWDG/communication/system/ground limitations unchanged.
Prior statuses below historical where superseded.

**Current17December — session03 serial corruption; RX-only diagnostic +session04 prepared.**
Session03 preserved30 files/ABORT B empty reason; operator Ctrl+C before5s mode send,
no TX/MODE_RESULT/A/PC. Both Hand13518 and Bridge14642 raw bytes contain only the
same8 byte values and zero newlines; RX reconstruction/source/script hashes match.
Reviewed sdkconfigs console UART0/115200 and intended PC8N1 match. Actual kernel/
USB settings were not retained; unique physical cause remains OPEN, not a firmware
failure. [Serial review/operator diagnostic](M10_RF5_SERIAL_RX_RUNBOOK.md).
Separate RX-only namespace allows at most two manual30s opens, no serial TX/mode/
UDP/reset. Fixed115200/8N1, actual termios/framing, USB driver/ownership metadata,
raw per-role logs; require fresh cal1/Neutral Hand and readable Bridge. Bridge
silence is incomplete; operator SoftAP association may stimulate Wi-Fi logs only.
Seven focused regressions PASS plus normal full mock, corrupt official B/no TX and
missing RX-readiness C0/no marker. No general regression/deployment repeated.
[Session04 runbook](M10_RF5_VM_OFF_RESUME_RUNBOOK.md) pins diagnostic PASS before
C0/B, repeats current Hand quality check then fresh actual VOICE ACK under unchanged
5s deadlines. Official no-retry, zero/one START counts, Triple Click/held/pending/
F-01 scopes and all motion/communication guards remain. No RF5/V3 firmware change,
build/readback/reset, actual hardware execution, commit or push. VM disconnected.
Sensor/IWDG/ground/system fault gaps remain open; await operator evidence.
Earlier statuses below historical where superseded.

**Current17December — session02 operator-order ABORT preserved; session03 ready.**
Session02 C2 ran before C1: pc_idle.once09:58:21.614211 UTC, ABORT09:58:21.614461
`pc-idle / UDP STOP required`. No PC/mic/UDP child launched.103 CLI/34 raw pairs,
console and artifact hashes verified; no sampled counter increase. Entire141-file
session02 and session01 stay unchanged. [Sequence review](M10_RF5_VM_OFF_SEQUENCE_REVIEW.md).
Minimal host orchestration correction checks declared prerequisites before markers/
hardware. Missing prior stage returns NOT STARTED/exit3 without ABORT or marker;
consumed marker/existing ABORT/invalid receipt/runtime or budget failure still
latches fatal and forbids retry. P0 now records pin-bound offline readiness before
C0. Telemetry/authority/IO/UDP/first-abnormality guards and all deadlines unchanged.
Nine focused unit tests +four assembled mock scenarios PASS, including11 harmless
wrong-order invocations then full normal flow, ASR fault, excess START and sticky
ABORT. [Numbered session03 runbook](M10_RF5_VM_OFF_RESUME_RUNBOOK.md):
P0 → C0 → B → A → C1 → C2 → A fault → C3 → C4 → C5. Wait for UDP STOP PASS and
C1 complete before C2; existing40s A-to-C2 limit remains. Retain deployed RF5/F-01/
Voice V3, seven existing identity files, zero-START ordinary phase and exactly one
manually authorized logical Monitor START. No hardware/build/readback/reset,
firmware/V3 edit, commit or push. VM physically disconnected. Hardware functional
scope still pending operator results; sensors/IWDG/system/ground limits unchanged.
Prior statuses below historical where superseded.

**Current17December — RF5 deployed identities PASS; fresh VM-OFF session02 prepared.**
Hand14c539cd…/Bridgea66b6413…/STM32d839cf56… actual full identity PASS, no repeated
readback/deployment/reset/build. Session01 remains ABORT/FAIL: original latch
09:39:26.412701 UTC preceded A/B guard exits.253 CLI receipts/84 raw-decoded pairs
and hashes match; zero START/output/fault and no sampled counter increases in27s.
Exact original trigger is unknown: old C1 ERR trap and manual abort emitted the
same operator reason; no C1 receipts survive. [Review](M10_RF5_VM_OFF_ABORT_REVIEW.md).
Minimal host correction logs C1 network stages/raw output/actual exit, classifies
its own failure as C1/network while retaining first-cause ABORT. No runtime/safety/
firmware changes. Nine complete assembled mock scenarios PASS, including raw
expected Monitor exit2, network exit10/power-save rejection and cleanup/retry guards.
[Session02 runbook](M10_RF5_VM_OFF_RESUME_RUNBOOK.md) reuses7 retained identity
files in fresh C0, then fresh VOICE ACK/current admission/STOP, zero-START button/
pending/held-source phase and exactly one authorized F-01 logical START. Read all
steps before A; C2 must start within40s of A to retain existing260s reserve.
Original285 session files pinned unchanged. No Codex hardware execution, powered
operation, commit or push. VM stays physically disconnected; sensors/IWDG and
remaining system/ground fault scopes remain open. Prior states below historical.

**Current17December — Bridge actual full identity PASS; STM32 preflight correction.**
Fresh-ROM Bridge all3 complete live images byte/SHA PASS, worker exit0, application
reset requested/completed; retain existing Hand PASS. Do not repeat either ESP
readback/deployment. Subsequent STM32 USB preflight created ABORT, but no STM32
once/worker/CLI/write/readback occurred. Old ABORT and all488 historical files stay
unchanged. [Use the STM32-only continuation](M10_RF5_STLINK_SERIAL_RESUME_RUNBOOK.md) in new
`stm32_serial_resume_20261217_01`: corrected strict sysfs UTF-8/Latin-1 or canonical
hex normalization, exact SN37FF71064E57343643E71443, VID0483/PID3748 and unique/free
probe;13 focused offline/mock tests PASS. Existing programming/target/verify/reset/
full-readback sequence unchanged. Then only its C0 wrapper reuses original Hand3,
completed Bridge3 and new STM321 readbacks; continue unchanged A/B/C from B.
Do not run old STM32/C0/ROM/deployment wrappers or alter historical pins. No firmware
source change/build/hardware access/commit/push by Codex. VM remains disconnected.
Older statements below are historical where superseded.

**Current17December — failed no-reset recovery; fresh ROM read-only session prepared.**
Original deployment FAIL/ABORT and no-reset recovery FAIL/ABORT (actual exit1,
invalid head0x77 before live MAC/any new flash read) are preserved. Hand full
identity PASS retained; STM32 NOT EXECUTED. Use only [the fresh ROM procedure](M10_RF5_BRIDGE_FRESH_ROM_RUNBOOK.md)
now: new `readback_bridge_fresh_rom_20261217_01`, one approved Bridge ROM reset,
live MAC38:3e:51:cb:11:dc on USB0:2, standard esptool4.13.0 RAM stub,115200/8N1,
three full-image read_flash calls842784 bytes, SDK MD5 plus complete byte/SHA
comparison. No Bridge programming/erase or old-chunk reuse. Application reset
only after all3 identity PASS; failure stops, no retry.11 offline/mock tests PASS;
470 original/recovery files pinned unchanged. Preparation only, no Codex device
access/build/commit/push. Only then gated existing STM32 deployment and new C0
handoff using original Hand PASS +new Bridge/STM32 readbacks, followed by the
unchanged A/B/C session from B. Do not run old deployment/no-reset/app-start/C0
wrappers. Old descriptions below are historical where superseded. VM stays
physically disconnected; Voice V3 and RF5 artifacts remain unchanged.

**Current17December RF5 deployment gate:** Hand actual identity PASS; Bridge
programming/MD5 complete but full readback INCOMPLETE with original ABORT; STM32
not deployed. [One read-only recovery](M10_RF5_BRIDGE_READBACK_RECOVERY.md) is
prepared/mocked, not executed. Resolve full Bridge identity first; then gated
remaining STM32 deployment and the already approved VM-OFF session. No reflash,
new build, Hand/direction repeat, sensor activation or watchdog implementation
is justified by this transport-read failure. Older preparation states below are
historical where superseded.

# M10 completion plan —17December2026

Current build/checkpoint update: [RF5 build closeout](M10_RF5_BUILD_CLOSEOUT.md)
and [prepared operator runbook](M10_RF5_VM_OFF_OPERATOR_RUNBOOK.md) supersede older
unbuilt/uncommitted/recipe-pending statements below. Current runtime HEAD15e72f78
contains dedicated Triple Click6a2ac153 + minimal Hand proof fix; F-01 eee3941d
remains separate. All3 apps built, no deployment/hardware execution.


M10.1 tooling commit58669631916e8823651fe96f563121804d02f39d is retained. M10.3
checkpoint **bdb5903bc855f8f55eade0d1c29a154e88c2d406** is SOFTWARE-VERIFIED /
PENDING PHYSICAL SENSOR VERIFICATION. Both modules unavailable; physical obstacle
work/build/deployment is DEFERRED without blocking independent M10 progress.

Retained deployed-source host tests reproduce **F-01 Voice hard-fault recovery
deadlock**; the subsequently approved seven-file correction is now implemented
and host-verified, checkpointed as eee3941dc2a6054b10a1feced100c3376dcbcc0c, unbuilt/undeployed. See [system matrix](M10_SYSTEM_VERIFICATION_MATRIX.md),
[correction proposal](M10_VOICE_FAULT_RECOVERY_PROPOSAL.md) and
[operator plan](M10_SYSTEM_REMAINING_HARDWARE_RUNBOOK.md). F-01 source/tests/docs are independently committed; approved Triple Click changes
remain uncommitted for review. No Voice runtime change, target build, hardware,
flash/reset or push. VM stays physically disconnected.

M9.2 secured unloaded Forward, Backward, Left, Right and active spoken STOP scopes
remain accepted as documented. Raw ABORT/FAIL, incomplete endings and reliability/
recognition/startup limitations remain. No direction acceptance is repeated for
cleaner historical results. Every physical step still needs separate approval.

## Mandatory completion work, in order

| Priority | Current state | Smallest remaining work / gate |
|---|---|---|
| P0 — Voice fault recovery F-01 | Retained deployed-source reproductions remain. Approved seven-file software correction now passes36 transition/recovery executions,2 proof groups, existing core/platform regressions and SDK syntax; no target build/deployment. | Retain F-01 eee3941d, Triple Click6a2ac153 and Hand proof fix15e72f78. Three apps are now built; review actual artifacts/configuration before separate synchronized deployment/execution approval, explicitly obstacle-disabled. [Consolidated VM-OFF plan](M10_TRIPLE_CLICK_VM_OFF_PLAN.md) has zero-START idle/button/pending phase plus separately declared single-START Monitor recovery/K0/no-restart phase. Fault remains through recovery HAND selection; no relaxed K0 or movement guard. Gate powered system-fault progression on actual deployed correction evidence. |
| P0 — fault model / trustworthy tooling | M10.1 committed58669631; strict event and recorder provenance rules retained. IWDG/WWDG not configured; loop/freshness watchdogs do not cover a stopped CPU. | Use/hash-pin corrected helpers in new phase-aware campaign preparation and mock complete A/B/C before execution. Follow [watchdog disposition](M10_WATCHDOG_DISPOSITION.md): independent CPU-hang implementation is absent; minimally implement/validate watchdog +safe reset under separate scope or formally narrow the thesis fault model; no invented autonomous-watchdog acceptance or unapproved freeze/reset test. |
| P1 — HAND/VOICE arbitration |24 new native acceptance executions +5 PC cases PASS; no arbitration redesign beyond the separate recovery proposal justified. | [Current matrix](M10_SYSTEM_VERIFICATION_MATRIX.md): coordinated nonmoving VM-OFF mode ACK/pending/no-replay first, zero START; then only missing active transitions/held old source/cross-source STOP under separate approval. Active MODE refusal still revokes and needs a new settled request. /pause remains necessary for idle pending mode coordination. |
| P1 — communication and controlled faults | RF4 conditional source-loss contract and existing host regressions retained; feedback-silence root cause/radio reliability unresolved.8 new tests characterize F-01, not recovery acceptance. | Review only missing current active RF/UDP/UART loss, restored-source no-auto-resume and current owner recovery. [Consolidated operator plan](M10_SYSTEM_REMAINING_HARDWARE_RUNBOOK.md) has7 proposed active START stimuli, not approved now. Keep all runtime limits and distinguish first cause from timer/Monitor/proof expiry/cleanup. Do not repeat generic baselines or direction acceptance. |
| P2 — obstacle physical verification — DEFERRED | SOFTWARE-VERIFIED checkpoint bdb5903bc855f8f55eade0d1c29a154e88c2d406. Both physical modules unavailable. Directional and explicitly selected DEMO_DEGRADED implementation preserved. | Resume actual wiring/rails/pull-ups/XSHUT/mounting, live acquisition/quality/cadence, configuration and physical obstacle STOP when components return, with separate build/deployment/hardware approval. No deployed obstacle protection or R-07 hardware acceptance. This dependency does not block independent M10 work. |
| P3 — power/mechanics and physical measurements | Bench F/B/L/R/spoken STOP accepted within unloaded scope; no ground90° or full stopping/reliability guarantee. | Complete fuse/DC wiring/rails/current/sag/cutoff, wheels/caster/frame/strain relief and standalone-power readiness. Prepare external reference measurements of ground distance/angle/speed/stop/latency/wireless range under separately approved no-rider conditions. A controlled clear-course measurement can be reviewed independently of unavailable obstacle components; never imply obstacle protection. |
| P4 — evaluation/report/release | Historical PASS/FAIL/ABORT and raw status preserved; source/deployment identities pinned. English/continuous F-B/90° odometry/two drive encoders retained. | Declare acceptance criteria and denominators before held-out recognition/latency/accuracy/reliability collection; no tuning on evaluation set. Complete requirement-by-requirement matrix, scope differences, schematics/BOM/operator/evidence archive restore and final scoped release checkpoint. No main merge/push or release acceptance yet. |

Current substantive offline work includes the M10.3 checkpoint, completed retained
transition matrix and independently checkpointed F-01 software correction/tests.
[Triple Click](M10_TRIPLE_CLICK_SOFTWARE_CLOSEOUT.md) is now an approved implemented
optional mode-selection candidate, host-verified and uncommitted; target and physical
verification remain separate. It is not a dependency of mandatory fault-model closure. Hardware remains gated;
VM stays disconnected. No sensor availability wait is imposed on source/fault,
power/mechanical preparation or documentation progress. Old roadmap notes retain
their dates and are superseded by this table.

## Thesis scope decisions that must stay explicit

The repository retains the original requirements mapping in
[REVIEW_CHANGELOG R-01..R-11](REVIEW_CHANGELOG.md#requirements-traceability)
and [current design comparison](REVIEW_CHANGELOG.md#current-design-traceability).
This plan uses that retained mapping; it does not claim to have reopened the
external original assignment sheet.

- R-02: model/no rider and specified wireless range require measured system
  evidence, not a desk-distance or functional motor observation.
- R-03/R-04: original Vietnamese/small-model/UI and six distance commands differ
  from current English/tiny.en/continuous Forward-Backward/default90° design.
  User reaffirmed the current project scope on17December: retain English,
  continuous Forward/Backward under existing limits and90-degree odometry turns.
  Document the original-assignment differences and any formal adviser disposition;
  do not label the old requirements met or add removed language/mission features.
  Confirm the required progress display/logging and held-out/out-of-grammar
  evaluation deliverables for that agreed scope.
- R-05/R-06: wheel encoder/PI/odometry evidence is scoped; independent measuring
  wheel/AS5600 and independent slip-discrepancy detection were superseded by the
  current design. Do not reintroduce them or claim equivalent independent sensing
  without an explicit scope decision. User reaffirmed two drive-wheel encoders
  without an independent measuring wheel; keep that decision. Ground measurement
  uses an outside reference.
- R-07..R-10: front/rear obstacles, source arbitration, STOP/fault recovery,
  externally measured latency/accuracy and controlled validation remain mandatory
  where retained in the agreed thesis scope. No quantitative reliability or
  stopping guarantee follows from a single successful trial.
- R-11: preserve all failed and successful evidence and deliver reproducible
  source/configuration/operator documentation. A Git clone needs the matching
  local payload archives; it is not an independent backup by itself.

## Optional optimization — outside the mandatory path

Further Triple Click/automatic-PC-sync usability changes, VAD/model/gain
tuning, broad ASR benchmarks, new recognition engine, more responsive
UI, PI/speed matching, faster transport, architecture redesign, repeated positive
direction demos and cosmetic evidence cleanup are optional. None is justified
solely to improve historical campaign verdicts. Optimize only after a documented
requirement or measured defect makes it necessary and a separate scope is approved.
Required recognition evaluation is measurement, not permission to tune on the
held-out set. Keep raw failures and the frozen V1/V2/V3/RF4 checkpoints.

References: [accepted Voice scope](M9_2_VOICE_INTEGRATION_SUMMARY.md),
[HAND RF4 limitations](B_LITE_HAND_RF4_WORKSTREAM_CLOSEOUT.md),
[M8 software-first closeout](M8_SOFTWARE_FIRST_CLOSEOUT.md),
[current power record](../hardware/POWER_PROTECTION_STATUS.md),
[M10 roadmap](../architecture/IMPLEMENTATION_ROADMAP.md#m10--system-validation),
[current validation plan](INTEGRATION_TEST_PLAN.md#current-validation-plan).


## Deferred M10.3 completion gates — when components return

The host-tested software candidate is checkpointed locally as bdb5903b. Both
physical modules are unavailable; the following sensor-dependent sequence is
DEFERRED and is not a prerequisite to independent system/power/mechanical work.
Proceed in one sequence: actual module/board inspection → reviewed physical config
and source → separately approved target build/deployment → one bounded VM-OFF
sensor/central session → evidence review → separately approved missing obstacle
stopping/ground measurements. Default strict mode remains fail-closed; explicitly
selected DEMO_DEGRADED has the approved per-sensor warning/restriction behavior.
No acquisition or mock test establishes electrical compatibility, physical stopping
or pivot-side protection. New driver native tests do not close P1 system arbitration,
communication/fault reliability, P3 power/mechanics/ground or P4 final evidence.
Retain English, continuous bounded F/B,90° odometry and two drive-wheel encoders.

## Approved Triple Click candidate — pending source review/build/deployment

[Closeout](M10_TRIPLE_CLICK_SOFTWARE_CLOSEOUT.md) records44 unit groups/242 checks
normal/sanitized,62 actual fake-IO app-loop executions,32 transport/platform native
executions, RF4 lease,5 PC,30 tooling and3 plan-only mock tests PASS. Implementation
is checkpointed6a2ac153 plus Hand fix15e72f78; F-01 eee3941d remains independently recoverable. Hand/Bridge/STM32 builds PASS; no deployment.
Actual hardware click usability/RF5 pairing/mode/F-01 recovery must follow reviewed
candidate configuration and separate approvals; never label RF4 as RF5 deployed.
The [consolidated plan](M10_TRIPLE_CLICK_VM_OFF_PLAN.md) keeps obstacles explicitly
out, uses corrected M10.1 helpers and retains all safety/deadline constraints.
Actual artifact-pinned A/B/C scripts and complete hardware-mocked shell sequence are now prepared in the RF5 runbook; their real session is unexecuted. Deployment identity readbacks/execution approval remain gates.
Voice V3 is unchanged; /pause/actual ACK//resume remains required. Automatic idle
PC notification/audio invalidation is a separate optional feature, not a reason
to retune VAD or transport. R-09 CPU-hang/IWDG scope disposition is mandatory for
whole-system fault acceptance, distinct from optional tuning. No hardware access,
commit of Triple Click, push or powered campaign authorized by this completion.

## Current shortest mandatory path after the RF5 build

1. Review [exact candidate/rollback identities](M10_RF5_BUILD_CLOSEOUT.md). Separately
   approve synchronized deployment, then the prepared two-phase VM-OFF session.
   Keep VM disconnected; no duplicate direction acceptance or redundant identity
   read. Corrected Hand proof fix is part of the eligible candidate.
2. Resolve P0 independent CPU-hang/reset-safe-off gap using the narrowly scoped
   [disposition](M10_WATCHDOG_DISPOSITION.md), not transport/VAD tuning. No full
   R-09/watchdog acceptance while this remains an implementation gap.
3. After reviewed VM-OFF evidence and physical readiness, separately approve only
   missing active HAND/VOICE arbitration/cross-source STOP/communication-loss and
   restoration cases (the retained7 planned START stimuli), preserving all existing
   protections and first-cause attribution.
4. Continue power/mechanics/standalone readiness, then no-rider controlled ground
   reference distance/angle/speed/STOP/latency/range measurements. Unloaded wheel
   directions do not establish ground90° accuracy or system reliability.
5. Physical obstacle modules/wiring/acquisition/obstacle STOP are DEFERRED, not
   closed or implicitly degraded. Resume only when components and separate approval
   exist. Their absence does not block the independent work above.
6. Finish held-out recognition/out-of-grammar/latency evaluation, requirements/scope
   differences, schematic/BOM, evidence restore/report and scoped release checkpoint.
   Keep English, bounded continuous F/B,90° odometry and two drive encoders. No
   optional VAD/PI/transport/UI optimization or cleaner historical-campaign rerun.
