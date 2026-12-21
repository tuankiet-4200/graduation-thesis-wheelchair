**21December — final HAND candidate IMPLEMENTED / HOST-TESTED / BUILT, NOT DEPLOYED.**
[Implementation/build/pins](M10_HAND_FINAL_IMPLEMENTATION_VI.md), [short approval-gated hardware plan](M10_HAND_FINAL_HW_RUNBOOK_VI.md).
Final operator decision retains Triple Click, Four Click CANCELLED.2shortclick+
thirdhold3s manualNeutral/NVS, no bootautocal; thirdshortrelease toggles as before.
Missing/invalidrecord inhibit; failedcal preservesgoodreference; releaseNeutralfresh
press required. Backward13°, Neutral12/F-L-R14/dwell40-120/max60 retained.
ContinuousHAND F/B explicit liveauthority path; oneSTART through35s/wrap; all proof/
deadman/Monitor/PI/STOP/fault guards, VOICE4s and turn90° retained.26 focused normal/
sanitizer native executions PASS; no new hardware. Historical hash-freeze guard
not passed/rewritten as new core proof; executable safety suites PASS.
Bridge source need established: old binding.state alwaysIDLE evenRUNNING. Minimal
READY=output-off/RUNNING=deny metadata, sameRF5/46B, no deadline/authority/layoutchange;
legacyBridge deniesnewcal. AdditionalBridgebuild justified by this safety dependency,
not renewedVoice debug. Pairreview before deploy; marker not encoderstationarityproof.
Hand780592/56f487f3…, Bridge816880/9885f881…, STM39316/98503027… BUILT, no compiler
warnings/errors; existingESP SDK Kconfigwarning retained. STM_OBSTACLE0/VPD1/VMcapable
safeBootoff. Current deployedHandf463/Bridge2a6da/STM2bc850 unchanged +rollback retained.
Source checkpoints3f5c927a (Hand+metadata),ee76e7f8 (STM); docs/test addenda follow.
VOICE functional demo scope CLOSED, intermittentfeedbacksilence remainslimitation.
No hardware/reset/flash/readback/push. Next separate deploymentapproval then VMoff
setup and separatelyapproved secured riderless poweredbench; sensors/IWDG deferred.

**21December — MODE_WAIT hardware FUNCTIONAL PASS; VOICE demo scope closed; HAND HOLD RELEASED.**
[Evidence closeout](M10_VOICE_MODE_WAIT_CLOSEOUT_VI.md), [HAND implementation dependencies](M10_HAND_IMPROVEMENTS_IMPLEMENTATION_PLAN_VI.md).
dR885P:9 authorized STARTs,5STOPPED/3COMPLETED/1RUN_LIMIT;3 intentional HAND ARM-only
refusals/no START,2fresh speech+manualconfirm→actual VOICE stationary ARM grants
(confirm6/11) without /resume.479validfeedback/0reject, no UNCERTAIN/worker failure;
5active Stop audio associations, shutdown separate, exit0. Not a pcap/SWD scope:
complete max STATUS interarrival, exact PWM duration/ground-angle not measured.
DkOXRZ preserved exit1: valid STOPPED/HAND/IDLE ACK45.024ms, only expectedVOICE
predicate false; network/powersave PASS. No microphone/ARM/START. No startup software
bug proven, do not conflate mode mismatch with timeout or all historical startup issues.
Raw10files archived/fullrestore PASS; previous12raw including OaBNA3 real ACTIVE
feedback failure unchanged. Source candidate still matches62softwarePASS identity;
firmware/deadlines/ASR unchanged. No hardware/build/flash/reset/readback by Codex.
Accept functional VOICE for controlled riderless thesis demo per operator decision;
intermittent ACTIVE feedback silence and other startup limitations stay explicitly
OPEN. No additional VOICE campaign required to release HAND improvement HOLD.
Next approved work: manual2click+thirdhold3s/NVS, fourclick stationary toggle,
Backward13° (Neutral12unchanged), continuousHAND F/B with liveauthority/protection.
Review dependencies first; preparation now, no Hand/STM implementation/deployment in
this closeout. Historical pending/HOLD/ABORT statements below retain original scope.

**21December — approved MODE_WAIT PC-only implementation, SOFTWARE PASS; operator UX pending.**
[Implementation, short normal-app procedure and next HAND phases](M10_VOICE_MODE_WAIT_VI.md).
Only explicit first ARM WRONG_MODE/HAND/IDLE refusal with no grant/START and healthy
unblocked owner becomes MODE_WAIT. Old pending/context retired; no background
STOP/CLOSE/polling/ARM. New speech +manual confirmation must obtain actual central
VOICE authorization through unchanged stationary gate before START. Real UNCERTAIN,
feedback silence, faults and ambiguous START remain BLOCKED; no replay/restart.
60 focused methods PASS (13new/33interactive/6protocol/4retained/4cached native);
existing wrapper2methods/6mock cases PASS. No firmware/runtime deadline/ASR changes,
no hardware execution. W4g3kf10-movement results and OaBNA3 ACTIVE failure unchanged;
12raw hashes +archive pair reverified. No new hardware UX PASS claimed.
Latest project decision supersedes older indefinite HAND-HOLD advice below: after
short MODE_WAIT hardware UX verification/review +local checkpoint, accept scoped
controlled riderless VOICE demo and release HAND Phases2–5 implementation HOLD.
Intermittent active feedback silence remains an unresolved reliability limitation;
it does not indefinitely block further development. No HAND implementation/build/
flash now. No push. Historical records below retain their original scope/status.

**21December — normal VOICE10-movement functional PASS; intentional no-START mode rejection distinguished.**
[Evidence/limits and comparison](M10_VOICE_NORMAL_TEN_CLOSEOUT_VI.md), [PC-only UX proposal, not implemented](M10_VOICE_MODE_MISMATCH_UX_PROPOSAL_VI.md).
W4g3kf:10START ACCEPTED (F5/B2/L2/R1),6STOPPED/3COMPLETED/1RUN_LIMIT;570feedback
accepted/0reject, no active UNCERTAIN/ASR timeout/worker exception.6Stop transcripts
associated with active stopping (5complete post-START clips;1capped clip straddles
START), no raw keyboard-origin capture. App exit2 preserved after intentional
confirm11: ARMrequest1 WRONG_MODE/HAND, no START. Not an active feedback failure.
Normal logs have no pcap/SWD/individual MODEACKs: operator stationary switching/HAND
motion accepted as observation;10VOICEacceptances +final actualHAND/IDLE STOP provide
partial protocol corroboration, no invented switch-back timestamp/ACK.
OaBNA3 prior actual ACTIVE UNCERTAIN remains failure:gap150.024ms,28accepted/0reject.
One10-command success does not resolve intermittent reliability. Controlled thesis
functional demo supported with supervision/cutoff/limits; no general safety or
statistical reliability claim. Both raw sessions12files archived/fullrestoreSHA PASS,
originals retained.3offline classifier characterization tests PASS; runtime/firmware/
deadlines unchanged. Proposal MODE_WAIT +fresh speech/manualconfirm/central stationary
ARM check; no background STOP polling or auto-clear of genuine BLOCKED. HAND
improvements HOLD pending VOICE decision. No new launcher/hardware/commit/push.

**21December — practical launcher ABORT reviewed; switch to ordinary VOICE operation, no new campaign.**
[Exact late STOP ACK and minimal normal-operation procedure](M10_VOICE_NORMAL_OPERATION_VI.md).
Resume found tracked/index clean at a6c3b317; no interrupted source edits.90raw hashes
verified; ABORT unchanged. Idle STOP request1 timedout150ms; pcap captured actual
matching STOPPED/VOICE/IDLE ACK at157.272ms (7.272ms late), after restrictive CLOSE.
No mic/newSTART/VM power. Post-console network+ping16.284ms had passed; reset/recovery
causality NOT established. After-mode UART/parser/soft/resync/hard unchanged; no new
firmware regression proven and ACTIVE terminal correction not exercised.
Use existing run_device_mic.sh with minimal network+powersave+single idleSTOP wrapper;
no serial/SWD/trace/pcap/state machine/firmware edit/reset/build/flash/readback. VMoff
until actual VOICE/STOPPED/IDLE and micREADY; operator-led F/B/Left/Right thenoptional
F/B, each manual confirm, immediatecutoff on abnormalities; mode switching separately.
2focused tests/6mock cases+bash syntax PASS; no hardware actions. Keep scoped prior
Forward/spokenSTOP PASS and checkpoints49a12ef8/a5df6edc/a6c3b317; stabilityOPEN,
HAND improvementsHOLD. Historicalraw/evidence preserved; no commit/push.

**21December — practical VOICE/HAND/VOICE sequence prepared; no new hardware execution.**
[One-command operator instructions](M10_VOICE_PRACTICAL_STABILITY_VI.md).
Local checkpoint: source `49a12ef860bd7dcc4eaaad54a70e3b8167314f92`, evidence/docs
`a5df6edc` (full identity in Git). Prior continuation independently PASS oneForward+
active spoken STOP, duration1888ms, STOP33.988ms, pcapstatusmaxgap72.445ms; no
UNCERTAIN/ABORT, but intermittent stability remainsOPEN.119 raw hashes retained;
678member/24,211,084-byte archive full restore PASS;75historicalpayload hashes intact.
Fresh practical session `voice_practical_stability_20261221_01`:6manualconfirmed
VOICE movements F/B/L/R then stationary pause→HAND1Forward/releaseSTOP→stationary
VOICEACK/resume→F/B spokenSTOP; same mic process; actual central COMPLETED for turns,
independent off/stationary checks and exact plannedSTART counts. No mandatory trace,
firmware edit/build/reset/flash/readback. Capture600s only; all runtime deadlines
unchanged.16focused methods PASS (4practical including8assembled flows,12capture/
supervisor regressions). Operator hardware result and review required before closing
practical VOICE blocker; Hand improvements HOLD until then. No push.

**21December — deployed Voice correction: one powered Forward + ACTIVE spoken STOP scoped PASS; stability OPEN.**
[Correlated success and limits](M10_VOICE_CONTINUATION_CLOSEOUT_VI.md), [local checkpoint/restore](M10_VOICE_OPERATIONAL_CHECKPOINT_VI.md).
119 raw hashes verified. Exactly one manual Forward: generation1/+30,+30RPM,
start7947800→stop7949688=1888ms; spoken Stop audio during ACTIVE, STOP ACK33.988ms,
136ms before proof expiry/2112ms before RUN_LIMIT; /quit12s later. No keyboard STOP,
UNCERTAIN, BLOCKED or ABORT. Pcap98 packets/47CENTRAL_STATUS maxgap72.445ms,
35KEEP maxsendgap54.182ms;48acceptedfeedback/0reject. Ending off sample14.344s after
STOP, not a continuous tail capture. Recorder actual124 intentional cleanup retained.
New Bridge deployed2a6da194…dec22c/816864, STM2bc85095/Handf463b1d8 unchanged.
Raw/failure/artifact archive678members/24,211,084bytes full restore/SHA PASS; originals
retained. Selective local checkpoint approved; no push. Latest successful session
has no active fault/terminal-retirement trigger and no first-stop export, so does
NOT prove intermittent issue/root cause resolved. Next one practical6VOICE+1HAND
movement sequence with stationary mode switches, current firmware, no mandatory trace
arm; manual confirmation perVOICE, cutoff on first abnormality. Hand improvements
remain pending until practical result review. No hardware execution by Codex.

**21December — one retained-firmware operational continuation approved/prepared; NOT hardware executed.**
[One-command procedure and trace observability limits](M10_VOICE_OPERATIONAL_CONTINUATION_VI.md).
Session `voice_operational_continue_20261221_01` combines post-console readiness,
post-open network/IP/powersave proof, immediate8765 capture, one idleSTOP request/ACK,
then persistent micREADY; explicit operator permission BEFORE VM connection and fresh
powered-idle guard before exactly one manually confirmed Forward/spoken STOP.
Existing VOICE admission does not require a retired HAND proof; actual HAND mode
still requires released/Neutral proof. MODE ACK must match fresh actual central epoch.
Retain deployed Bridge2a6da194…dec22c/816864 +STM/Hand/Voice identities from saved PASS;
no programming/build/full flash readback/reset. No separate idle campaign.
Trace status query unavailable: no trace arm/re-arm in continuation; correlate boot/
prior receipt, retain passive export, label unavailable/historical coverage honestly.
Diagnostic coverage is separate; all motion/STOP/fault/communication protections
remain mandatory.20 focused test methods PASS, including16 exact continuation mock
flows and explicit power approval failure paths. No hardware actions by Codex.
All prior ABORT/raw104 identities preserved. VM disconnected until operator-approved
connection cue. Actual outcome/stability review remains pending; Hand improvements
HOLD; no commit/push. Do not run consumed deployment or earlier idle-only launcher.

**21December — corrected Bridge DEPLOYED/full readback PASS; combined trial ABORT at pre-mic connectivity STOP.**
[Exact RPC timeline, host corrections and verification-only proposal](M10_VOICE_OPERATIONAL_ABORT_REVIEW_VI.md).
Session `voice_operational_once_20261221_01`: app816864 SHA2a6da194…dec22c,
104 raw artifact hashes verified, original ABORT preserved. Post-open proof/trace arm/
actual VOICE ACK passed. UDP STOP request1 timed out at150ms before mic/START/power.
Wi-Fi admission preceded console-open Bridge boot; AP/IP path was not requalified.
Pcap header only:0 captured/2 received by filter/0 kernel drops; early INT/buffered
capture cannot establish UDP loss. After mode: central VOICE/IDLE/output-off, START0,
STATUS+60/RESULT+1/STOPcounter+1, no new UART/soft/resync/hard/parse/overflow.
Active terminal correction NOT exercised; no new firmware defect or initiating
ACTIVE feedback root cause established. Host only: network after console proof,
one IP probe; immediate capture mode.33 focused tests/mock checks PASS. New idleSTOP
verification-only command prepared, NOT run; requires separate hardware approval.
No serial/MODE/ARM/START/mic/flash/reset in that continuation. Do not redeploy or
rerun consumed combined session. Keep new Bridge/STM/Hand identities; Voice operational
stability OPEN; Hand improvements HOLD. VM remains rời. No commit/push.

**21December — approved Bridge-only operational deployment + ONE Forward/spoken STOP: preparation complete, NOT hardware executed.**
[One-command operator procedure](M10_VOICE_OPERATIONAL_ONCE_RUNBOOK_VI.md).
New session `voice_operational_once_20261221_01`; app816864 SHA2a6da194…dec22c,
38400 app-only/MAC/full-byte SHA readback, no rebuild/STM/Hand programming.
Verified rollback archive and prior full-readback identities retained. Reuses corrected
post-console-open progressing proof, one trace arm, actual VOICE ACK, powersaveOFF,
passive8765 capture before connectivity STOP, micREADY then explicit powered-idle gate.
Exactly one manual Forward confirmation; immediate spoken STOP; physical cutoff on
any abnormality. First trace/raw ABORT/actual recorder exits preserved; no retry.
17 focused tests PASS (including18 exact combined mock flows); file/API preflight
PASS, no device access. Physical runtime result and first causal event still pending;
Voice stability OPEN, Hand improvements HOLD. Prior unrun `_02` is superseded for
this operator execution; do not run both. No commit/push.

**21December — Voice operational blocker stillOPEN; targeted Bridge correction SOFTWARE/BUILD PASS, NOT DEPLOYED.**
[Confirmed defects, corrections, tests and shortestnextstep](M10_VOICE_OPERATIONAL_CORRECTION_VI.md).
Source proves safe_stop discarded active terminalroute; softUARTrecovery additionally
closed8765/resetcontext. Newvbl_restrict immediatelyrevokes/STOPs but retains exactly
one session0 actualcentralterminalquery; repeatedrestriction cannot erase it. Separate
centralavailability blocksnewARM/START/MODE whileUARTunready; socketretainedforSTOP/
terminalonly, hardfaultstillcloses. No fakeACK/health/authority, autoSTART, retry or
communicationdeadlinechange. InactiveHANDcause NOTproven; invalidatedHandproofcannot
expire in actualapphostcheck; genuineHandSTOP/sharedUART remain globalrestrictive.
3Bridgefirmwarefileschanged; STM/Hand/PCVoiceASRunchanged.34newnative regressions
in2configs(base+actualRF5/V2/HAND30s),68executionsPASS,
6normal+6sanitizedretirement, actualBridgehooknormal+san,10adapter+3proofchecksPASS.
Legacyresetreproducesfailure. OneBridgebuildPASS816864B SHA2a6da194…dec22c (+240B),
SDKconfigunchanged/noCwarning; existingBTKconfigwarningretained. Candidate/rollback
archivefullrestoreSHA PASS; deployedca8cc976/STM2bc85095/Handf463b1d8/artifacts/evidence
preserved. Serialadapter nowrequiresactualpostopenreleasedproofprogress beforeonearm,
not300ms sleep. No newhardwareexecution. Recommendreview/approveBridgeapp-only38400
fullreadback thenonecontrolledForward/spokenSTOP; optional correctedtraceoncurrent
firmware prepared separately,_02, onlyifchosen+approved; do notrunbothcampaigns.
PhysicalinitiatingUART/RF/UDPcause and ACTIVE stability remainunverified; do notclose
Voice milestone or startHandPhases2–5. No commit/push. VM remains disconnected.

**21December — ACTIVE first-stop setup ABORT reviewed; no rearm/reset/another hardware attempt.**
[15min review and shortest decision](M10_VOICE_ACTIVE_ARM_FAILURE_REVIEW_VI.md).
Consoleopen→11.731ms POWERONRESET; hostsentarm304.214ms afteropen, beforeBT_READY
794.600ms. Live BT_ARM0 atBridgeuptime290ms confirms freshboot, previousHandREADY
snapshot was beforeopen. Evidence/source supports postboot context guard rejection,
not alreadyusedtrace; exact missing predicate not exported. ZeroBEGIN/DATA/END,
no usefulcapturedrecord toextract; BSS trace reset onfreshboot. No furtherreset
justified. Original30fileinventory/ABORT preserved; firstfailure insetupblocked,
roottracefailure is cleanup. NoMODE/capture/UDPclient/mic/START/VMpowercue. STM
remainsrunning/off/zeroSTART, UARTerrors+49 duringconsoleopen, soft/resync+1,
epoch+2; actual electrical reset cause notuniquelyproven. No newbuild/flash/device
operation/launcheredit byCodex. Do not rerunoldlauncher. Minimal connection-order
correction would require actualpostopenreadiness thenoneapprovedarm, notlongersleep.
Demo-first recommendation: stophardwarediagnosticloop; reviewoffline inactiveHand
ownership versus globalSTOP/sharedUART and terminalreporting; no unsupportedfirmware
patch or timeoutrelaxation. OriginalACTIVEfeedbackrootcauseOPEN. KeepVMdisconnected.

**21December — ONE approved ACTIVE first-stop diagnostic prepared; operator execution pending.**
[Single-terminal procedure and authority semantics](M10_VOICE_ACTIVE_FIRST_STOP_RUNBOOK_VI.md).
Sessionvoice_active_first_stop_20261221_01 reuses deployed diagnostic STM/Bridge and
unchanged Hand/Voice4threads/ASR2s. No build/flash/reset/live readback or hardware IO
byCodex. Existing first-stop trace114words/checksum +8765pcap +STM RAM; no8766reuse.
Reviewed source: ordinary HAND reports filtered outsideHAND; mode change invalidates
HandRFproof; real cross-sourceHandSTOP and sharedUART recovery stay global restrictive.
No speculative source gating/timeouts change. Existing mic/capture supervisor reused
with optional ready/event hooks; one console descriptor, debugarm once +actualVOICE
mode ACK. MicREADY whileVMoff; operator VMconnect/Enter, automatic powered-idle proof,
then exactly1manually typed Forward confirmation→spokenSTOP; immediate physicalcutoff
on UNCERTAIN/abnormal. Manual input adapter never auto-confirms/retries. First trace
immutable through STOP cleanup; preACTIVE first event stops without forced movement.
10focused mocks/checksPASS; original successful supervisor source retained matching
historicalcapture03 pin. All firmware/Hand/PC ASR hashes and historical evidence kept.
Current command is preparation, not ACTIVE hardware PASS; causal correlation pending.
No commit/push; VM remains disconnected until operator follows approved physical gate.

**21December — partial diagnostic observation reviewed: genuine epoch retirement; no more idle retries.**
[Timeline, salvaged metrics and minimal next step](M10_VOICE_DIAG_EPOCH_PARTIAL_CLOSEOUT_VI.md).
Original ABORT preserved; expected160ed050bdaf17a8 matched125STATUS, q126 reportsA9
(+1), READY→IDLE with progressing beacon and Bridge reset331→332. Lastwhy11 may
be stale: new reset cause not established without fresh cause timestamp/detail.
Not initial stale/endian mismatch. Partial4.974s:126socketSTATUS/125pcapSTATUS;
Bridge RX gaps38–42ms, hostmax92.066ms, no8765traffic, observer/control errors0.
Baseline historical detail0x10003 means RF proof-expiry path2.845s BEFORE observation;
new detail/time unavailable, do not attribute it to q126. UART line_error279/gap1478
are lifetime baseline, not current deltas. No final STM/D bank, no exact new STOP
cause/tick or post-output claim. Pcap140complete/kernel0; q126 rawsocket retained but
not captured in INT tail. Recorder raw124 intentional cleanup before75s, not timeout;
rawcapture_okfalse/ABORT kept. Source hashes match deployed diagnostic firmware.
3cached native injections: centralSTOP→REVOKED; Bridge reset→STALE_SESSION; reset+
control unavailable→actual148ms health-silence. Not unique hardware root cause.
No firmware/timeout/launcher change or build/hardware/reset/readback/push in review.
Observer8766 single-use/boot is spent: no rearm/reset/another idle campaign. If ACTIVE
cause remains needed, propose one separately approved raised-wheel Forward/spokenSTOP
with existing Bridge first-event trace+8765pcap+STM RAM, no repeated direction tests.
KeepSTOP, source guards and no restart. VM stays physically disconnected.

**21December — both diagnostic identities PASS; observation blocked by host IDLE-only expectation, corrected offline.**
[Exact predicates and observation-only command](M10_VOICE_DIAG_READY_REVIEW_VI.md).
Snapshot tick6541: icr_state1=READY, output_inhibited1; authorized/STBY/CCR1/CCR2/PI/
drive_permit all0. initialized1/faults0/icr_fault0/command0/starts0. All88raw snapshot
and28diag words match saved decoding; independentdiag READY1. Deployed source permits
safe released-Neutral READY without authorization. No unsafe output or decode defect
shown; host required state==IDLE0 incorrectly. Corrected snapshot+STATUS diagnostic
admission to nonmoving IDLE/READY, retained every output/fault/START/freshness guard,
explicit command0. No firmware/deadline change, reset/K0/fault clearing or hardware IO.
Pre-capture UARTerrors1/soft1/resync1 retained; comm_hold0/hard0, physical cause unknown.
STM164STATUS completions/max43ms gap beforecapture; not ACTIVE/end-to-end proof.
Original session27payload inventory/ABORT/exit1 remains; deployment exit0/readbackPASS.
No OBS1/pcap previously started.5focused testsPASS and exact observation-only mock;
new --observe-only verifies both retained identities from files, no deployment/reflash/
readback chip, then existing one30s observation. Operator execution PENDING; no push.
KeepVMphysicallydisconnected. ACTIVE feedback defect remains OPEN.

**21December — Bridge diagnostic recovery full identity PASS; STM32-only continuation prepared.**
[One-command STM32+30s observation](M10_VOICE_DIAG_STM_RESUME_VI.md).
Actual recovery MAC/write verification/full816624-byte readback byte+SHAca8cc976…6cfe7
PASS/exit0/application-reset receipt reviewed;8inventory payload entries unchanged.
Original115200 checksum failure12files/ABORT/exit1 retained. Successful38400 recovery
is not proof of unique transport root cause. No further Bridge flash/readback/reset.
Existing launcher now has --resume-stm32: verifies retained recovery FILES, programs
unchanged39084-byte STM diagnostic image/full readback, then existing single30s idle
observer with zero control requests.4focused assembled mocks and file-only checkPASS;
no rebuild/device execution byCodex. Actual STM deployment/observation still PENDING.
Hand/Voice/bootloader/partition retained; keepVMphysicallydisconnected. No repeat after
failure and no idle-PASS claim that ACTIVE feedback defect is resolved. No commit/push.

**21December — diagnostic Bridge deployment FAILED before STM32/observation; recovery PREPARED, NOT APPROVED/EXECUTED.**
[Exact failed footprint and one-command recovery](M10_VOICE_DIAG_BRIDGE_RECOVERY_VI.md).
Sessionvoice_path_diag_once_20261221_01 Bridge app write at115200/8N1 failed seq1/C100
bad data checksum before write MD5/full readback. Application footprint0x10000–0xD7FFF
may be partially erased/programmed; previous app bootability UNKNOWN. No claim of old
Bridge operational readiness. Bootloader/partition/NVS/PHY outside submitted write range;
Hand untouched; STM32 only USB preflight, not programmed/reset; observation not started.
All12 original files +root/deployment exit1/ABORT preserved/hash-inventoried. Lower38400
single-ROM/app-write/full supported readback prepared using unchanged diagnostic artifact;
esptool-only timeout10s accommodates low-baud16KiB payload, no firmware deadline change.
8focused recovery mocks +installed config/API checkPASS; no build/device/reset/flash/push.
Recovery requires new explicit approval; no automatic retry/rollback/STM/observation.
KeepVMphysicallydisconnected. Old functional closeouts remain historical, current Bridge
application identity incomplete; active-feedback cause remains OPEN.

**21December — diagnostic deployment + exactly one30s VM-OFF observation approved; operator execution pending.**
[One-terminal procedure](M10_VOICE_PATH_DIAG_ONCE_VI.md).
New wrapper reuses unchanged reviewed deployment helper/images: Bridge app only +STM,
MAC/SN/hash/full readback; Hand/bootloader/partition preserved. No hardware action by
Codex and no firmware rebuild. Exactly one OBS1 subscription, diagnostic UDP8766 only;
no MODE/ARM/START/STOP/K0/microphone or control UDP stimulus. Actual idle/output-off RAM
baseline/end, pcap, STATUS counters/epochs/raw payloads; automatic SoftAP and profile/
runtime powersave admission. Single manual VM-OFF attestation;9assembled mocks PASS.
New fixed30s idle observation supersedes old proposed STOP-onlyload, not a change to
runtime148ms or other communication guards. Recorder independent75s, owned cleanup and
raw exit classification preserved. Fail stops without repeat/redeploy/automatic rollback.
Existing root-cause uncertainty and ACTIVE-only limitations retained; no hardware PASS
claimed before operator evidence. VM remains disconnected; no commit/push.

**21December — diagnostic-only STM32/Bridge candidate SOFTWARE/BUILD PASS; NOT DEPLOYED.**
[Candidate, actual scope and limitations](M10_VOICE_PATH_DIAG_CANDIDATE_VI.md), [future operator deployment/rollback](M10_VOICE_PATH_DIAG_DEPLOY_VI.md).
User approved instrumentation/tests/build only; no device access/flash/reset executed.
STM app39084B SHA2bc85095…49dea; Bridge app816624B SHAca8cc976…6cfe7.
Baseed3eb76 plus exact dirty-source SHA map in M10_VOICE_PATH_DIAG/build_20261220_01;
not a clean-commit firmware identity. One STM buildPASS; Bridge initial compile failure
preserved, one corrected incremental buildPASS; no final C warning (existing BT Kconfig
warning retained). STM_OBSTACLE0/VM-enabled existing profile/HAND30s/VOICE4s, UART wire3,
RF5/UDPv2 and all authority/STOP/communication deadlines unchanged. Hand/ASR unchanged.
RAM-only TX/complete/gap diagnostics, Bridge RX/eligibility/reset/send-error counters;
non-authoritative latest-real-STATUS observer8766 bounded30s, no added logger/task.
34 newly compiled native regressions +4diagnostic tests +8deployment mocks PASS;
84observer assertions normal+ASan/UBSan PASS (no real sockets). Not hardware evidence.
Working applications/bootloader/partition/Hand and historical outcomes preserved;
verified candidate/rollback archive retained without removing originals. Future deployment
writes only Bridge app and STM app, checks physical identities/full readback; approval
still required. VM-OFF observer can test producer/UART/sideband/host, cannot verify ACTIVE
session eligibility/KEEP/PC feedback deadline or motor interference. Root cause OPEN;
no timeout correction justified, no additional powered campaign, Hand Phases2–5 HOLD.
No commit/push. VM remains physically disconnected.

**20December — renewed recurring Voice failure remains operational blocker; Hand improvements HOLD.**
[Focused per-hop review](M10_VOICE_PER_HOP_REVIEW_VI.md), [non-actuating diagnostic design](M10_VOICE_PER_HOP_DIAGNOSTIC_DESIGN_VI.md).
New YJreKq/HxFusM/0RWEx8 each START ACCEPTED then UNCERTAIN after149.533/148.787/
149.951ms accepted-feedback gap; discard counters0. Separate9LIrnO startupVAD
rejection beforeREADY, noARM/START. PowersaveOFF verified. Operator confirms HAND
selection AFTER UNCERTAIN; HAND/IDLE ACK33.483s later is not its initiating cause.
RF5 production sources byte-match reviewed15e72f7; audited STM STATUS40ms gatedby
TXbusy/RESULT priority and Bridge UART/RF/UDP queues/scheduling/suppression/sendto.
No measured end-to-end148ms SLA or unique hardware root cause; no timeout/controller
patch justified. Cached native characterization reproduces identical silence for
UDPdownlink loss, STM TXhold and UARTloss;5fault/control cases +STOP-only200probe
case +2loss-bound checksPASS, no newbuild/network/hardware. Preserve all oldPASS/
FAIL/ABORT; currentfunctionalForward/spokenSTOP PASS is not operational stability.
Supersede prior recommendation to proceedHand: fixVoice blocker first; no more
powered standalone trials and nohardwareSTART whenVMoff. Proposed one30s VM-OFF
per-hop observer/STOP-onlyload uses existingUSB/SWD, noextraanalyzer or rewiring;
diagnostic-onlySTM+Bridge counters needed for sourceTXcompletion versus delivery.
DesignONLY, firmware notedited/built/deployed; explicitapproval required before
build/deployment. No newlauncherframework, hardware/reset/readback/commit/push.

**20December — powered Forward and ACTIVE spoken STOP: scoped FUNCTIONAL PASS.**
[Packet/evidence closeout](M10_VOICE_POWERED_FORWARD_SPOKEN_STOP_CLOSEOUT_VI.md). Session `voice_feedback_once_20261220_03` completed;
operator confirms both wheels rotated on Forward and stopped on Stop. Exactly1START,
38KEEP,52CENTRAL_STATUS;53accepted feedback, all rejection counters0, noUNCERTAIN/
LIMIT/FAULT/ASRtimeout. Pcap ingress STATUS mean40.119ms/max54.854ms;KEEP50.272–55.508ms.
STOP RTT28.984ms packet/29.312ms PC; STARTsend→STOPsend2095.627ms. Stop audio starts
123.106ms afterSTARTACK, ASRcompletion→STOPsend2.676ms; cleanupSTOP25.125s after
firstSTOPACK. Speech onset→STOPACK1.971s, not instantaneous physical STOP latency.
106complete packets/0kernel drops; all20raw inventory entries,36source/artifact pins,
2model/CLI pins verified. Voice exit0/noABORT. Recorder rawexit124 retained with
successful ownedINT/50.154s<120s provenance: intentional launcher cleanup, not timeout.
Rawresult OBSERVATION_COMPLETE unchanged; no fabricated VM disconnection/motor tick.
Existing4direction VOICE functional observations retained. Intermittent feedback
silence cause/reliability remains OPEN; this PASS does not fix or localize failed
runs withoutpcap. No actionable controller defect/new timing correction established.
Demo-first recommendation: close Phase1 functional demonstration with this documented
limitation; no more repetitive campaigns. Next selective localVoice checkpoint, then
previously approved Hand Phases2–5 software; implementation not started in this review,
not contingent on another clean campaign. Keep all runtime protections and separate
future Hand build/deployment review. No hardware/build/flash/reset/readback/commit/push
byCodex. All historicalFAIL/ABORT and deployed identities retained.

**20December — powersave-OFF hardware and mode lifecycle reviewed; active-feedback defect still OPEN.**
[Evidence, actual host fixes and minimal next step](M10_VOICE_TRANSITION_STABILITY_REVIEW_VI.md).
Seven new sessions have profile/runtimeOFF receipts;13accepted =4STOPPED/3COMPLETED/
2LIMIT/4UNCERTAIN. First app7W9msv has8accepted/all4intents/noUNCERTAIN; operator
physical observations retained separately. All13 feedback rejection counters zero;
failed4 admit18–63 valid reports then see no new protocol-valid packet before
148.560–150.343ms guard.13newPCUUIDs/tokens; first later failure uses prior ending
epochaf, so stale-mode/token causal claim unsupported. SaOg5T ARMrequest1 rejected
WRONG_MODE/HAND, noSTARTsent. QmhTLR separate capture/VAD startup failure, noREADY.
UI defect fixed: confirmedSTOP no longer claims Listening while blocked/paused;
mode/state from actualSTOPACK shown. No latch/control/deadline/ASR change.
Recorder02 failure preserved: sudo noninteractive auth beforecapture/UDP/Voice,
zeroSTART; helper detached authenticated terminal session. Retain session and
precheck actual sudo-n shell authorization before marker; no credential bypass.
70focused tests PASS (34cached-native/25owner/11launcher); no newfirmware build,
no hardware/network/mic/ASR execution. RapidCLOSE20ms native probe can be notready
before newSTATUS40ms; retained receipt, not cause of4alreadyACTIVE failures.
Use stationary/pause/actualVOICESTOPACK/resume/fresh-confirm workflow, no automatic
restart. Capture03 prepared/mockonly for one unchanged Forward/spokenSTOP diagnostic;
no new general campaign. Allraw/inventories/ABORT preserved. Root cause notresolved,
no unsupported timing/firmware fix; Hand Phases2–5 remain PENDING. No commit/push.

**20December — recurring Voice feedback silence:10 accepted commands reviewed; underlying cause OPEN.**
[Current investigation and one focused next step](M10_VOICE_ACTIVE_FEEDBACK_REVIEW_VI.md).
Seven new raw logs retained/hash-indexed: F4/B3/L1/R2;7UNCERTAIN,2STOP_CONFIRMED,
1actualLeftCOMPLETED. Exact accepted-feedback H→T gaps148.532–152.262ms; report
reuse under same request correctly refreshes H. KEEP50.214–55.832ms observed;6/7
silence windows have no recorded ASR overlap. No proven firmware/period mismatch:
STM STATUS40ms, UDP latest-slot forwarding per loop, UART publisher50ms, PC KEEP50ms,
PC148ms guard remains explicit. No new pcap/central telemetry: production versus
network versus filtering remains unlocalized; null KEEP RTT is not a lost-ACK proof.
Operator confirms powersave was not checked after SoftAP reconnect. Earlier setup01
was blocked on FPT Telecom (runtimeON), not proof of SoftAP runtime state. Fixed
normal standalone missing network admission: actualSSID +profile/runtime powersave
OFF required before mic; raw network receipt retained. Added diagnostic-only discard
counters, no health/authority synthesis, timeout/ASR/firmware change.61focused host
checks PASS, including33 cached-native C/PC cases (no rebuild). One unused capture
preparation02 pins current host changes; prior blocked01 unchanged. One powersave-OFF
Forward/spokenStop +pcap is the remaining targeted diagnostic, not a broad campaign.
No hardware/build/flash/reset/readback/commit/push. Do not call root cause resolved
or active spokenSTOP accepted in these new logs without packet/origin review.
Hand Phases2–5 remain PENDING; no proven common root with intermittent XSTOP.

**20December — ONE approved powered Voice feedback diagnostic prepared, not executed.**
[One-terminal Vietnamese instructions](M10_VOICE_FEEDBACK_ONCE_RUNBOOK_VI.md). Session `voice_feedback_once_20261220_01`;
VM remains disconnected during setup; actual interface/SSID, disabled profile and
runtime powersave, sudo/capture readiness and full endpoint STOP/VOICE ACK packet
pair required before VM cue. Existing4-thread mic +single manual Forward confirm,
immediate spoken STOP; cut VM on first abnormality/no retry.120s passive capture
budget is independent of unchanged runtime deadlines. Original artifacts/readbacks
and model/CLI/source pinned; no new device read.10 fake assembled-launcher tests
+2 profile tests PASS; file-only identity/bash checks PASS. Actual exit124 only
intentional with owned-signal/timing provenance, never blindly normalized. New
TRANSPORT_END health/check/report fields retained; pcap/clock anchors allow earliest
proven packet-versus-PC-admission boundary review, not a presumed firmware fix.
No hardware/network/mic execution, build/flash/reset, commit/push. Powered Voice
control/active spoken STOP still INCOMPLETE; Hand Phases2–5 remain pending review.

**20December — powered VOICE Forward actuates; feedback silence blocks control closeout.**
[Exact review/next-test proposal](M10_VOICE_POWERED_FEEDBACK_SILENCE_REVIEW_VI.md).
1yw99m raw SHA c7865198…473ec retained: one Forward/manual confirm1, actual ARM
AUTHORIZED41.481ms and START ACCEPTED/ACTIVE20.150ms; operator wheels rotated<1s.
Record operator-observed actuation SUCCESS only; no active spoken STOP before
interruption, powered control verification INCOMPLETE. Three KEEP sends52–53ms
apart, one admitted CONTINUING request2/report723737; PC148ms feedback guard triggers
UNCERTAIN201.071ms after START send. Exact last health timestamp absent in old
trace; gap bounded148..180.921ms, not an invented exact point. Later STOP ACK is
12.198s after UNCERTAIN/idle, not proof of active STOP or original stop cause.
Whisper inference ended4.397s before ARM; next starts4.438s after error, no4-thread
inference overlap. No worker exception/ASR timeout. No pcap/current central/Bridge
telemetry; underlying production/forwarding/UDP/filter cause unlocalized, no proven
common root with idle XSTOP or Bridge STOP. Mic-only XUj0uO PASS remains valid.
Minimal diagnostic-only PC patch adds existing H/T/gap/report scalars to
TRANSPORT_END after restrictive STOP; no control/protocol/filter/deadline/ASR or
firmware change.7fake replay +45focused regressions PASS. Patch remains uncommitted;
no powered-control PASS checkpoint. Earlier proposal (now approved/prepared above): one unchanged4-thread
Forward/spokenStop attempt with existing bounded passive UDP capture and current
interface/powersave provenance before VM, not F-01/logical-start or broad campaign.
VM disconnected; no Codex hardware/capture/build/flash/reset/push. Hand Phases2–5
remain PENDING until this Voice issue is resolved and powered evidence reviewed.

**20December — actual PC4-thread microphone VM-OFF scoped hardware PASS.**
[Raw review/closeout](M10_VOICE_MIC_HARDWARE_CLOSEOUT_VI.md):XUj0uO
35252bytes/68events SHA0f6d1921…2488 unchanged. FORWARD/BACKWARD/LEFT/RIGHT each
produced manual pending;4correlated spoken STOP cancellations with actual central
VOICE/STOPPED/IDLE/active0/empty token ACK. No confirmation/ARM/START in recorded PC
traces (no central START counter capture), no ASR timeout/unhealthy FAIL_CLOSED.
Both workers exit0; closing worker-not-alive label is after workers.close, not
runtime failure. Five discarded results are context-barrier only/age_expired=false;
two incomplete Right clips safely refused before fresh complete Right pending.
Supplementary operator reports idle HAND UDP STOP ACK RTT28.14ms; raw receipt not
in supplied mic file, so recorded separately. M10-XSTOP-ACK-01 intermittent cause
remains OPEN, not active cross-source/reliability PASS. No mic-only repeat needed.
[One powered Forward→spoken Stop proposal](M10_VOICE_POWERED_FORWARD_ONCE_VI.md)
is prepared for separate operator powered approval, wheels raised/riderless/cutoff,
one manual confirmation, same standalone app and all deadlines. No firmware or
runtime changes/build/flash/readback/hardware execution. Keep VM disconnected until
approved powered step. No new commit yet: after supported actual powered result
and offline review, local checkpoint THEN Phases2–5. No Hand/STM32 changes now.

**20December — Final Functional Improvements Phase1: measured PC Voice4-thread candidate.**
[Diagnosis/correction/tests/operator procedure](M10_VOICE_LATENCY_CORRECTION_VI.md).
Preserve4ac29090 physical prototype checkpoint and original indoorV3/RF5 identities.
Only PC changes: Workers default4 instead of2 and standalone run_device_mic.sh
explicit4; ASR2s, freshness2s, VAD/decoder/grammar/confirmation/STOP/communication
unchanged. Sequential retained-PCM median2threads1.607s vs4threads1.131s; max4threads
1.457s. Real ASR worker+owner with fake capture heartbeat/transport and300ms injected
backlog recognizes all5 intents incl3STOP; owner age1.210–1.612s, no timeout in this
sample. 205distinct Python cases have PASS receipts after targeted23-case environment
rerun; original21-error host run retained (socket sandbox/legacy HOST path). No
new native build; cached C host server only. New live microphone/powered result
PENDING, not hardware acceptance. One short VM-OFF pending/STOP then separately
approved raised-wheel one Forward/manual-confirm/spoken-STOP proposal; no campaign.
Do not modify Hand/STM32 until operator-observed powered VOICE result is reviewed.
Phases2–5 queued: stable manual calibration/NVS, mutually-exclusive Four Click,
Backward13/Neutral12/other entry14/max60, then HAND F/B continuous with guards.
Sensors remain physical-deferred/OBSTACLE0; watchdog/CPU-hang deferred. M11 Mobile
App OPTIONAL after core completion, not mandatory or an M10 acceptance dependency.
No firmware/build/flash/reset/device access/push performed in this phase.

**Approved order, supersedes older scheduling below:**
1. Phase1 PC latency candidate →review →one operator powered VOICE result. Stop
   here until actual observations/logs are reviewed; no automatic hardware access.
2. Then review/implement coordinated Hand manual stable reference/NVS +Four Click
   arbitration +Backward13° (Neutral12°, other entry14°, max60°, dwell unchanged).
   Missing/invalid persisted reference inhibits movement; no auto boot redefinition;
   STOP/release/fresh press, actual central ACK and replay guards remain.
3. STM32 HAND Forward/Backward continuous only with live authority/deadman/proof;
   no repeated START workaround; VOICE4s and90° turns remain. Focused host tests
   and one justified coordinated firmware release, no repeated builds/deployments.
4. Short operator unloaded-wheel verification before any further ground scope;
   reuse accepted HAND/Triple/direction observations, preserve all raw ABORTs.
5. Front/rear VL53L0X physical integration uses existing M10.3 when available;
   keep current OBSTACLE0 until acquisition/electrical/physical STOP verification.
6. Consolidate practical measurements/limitations/release. IWDG/CPU-hang deferred.
   M11 smartphone replacement/monitoring remains optional; do not implement now.

**20December — assembled ground prototype: operator-observed HAND and stationary switching work.**
Operator confirms ground HAND Forward/Backward/Left/Right, stationary HAND→VOICE
and VOICE→HAND Triple Click, and PC receipt of actual central VOICE/STOPPED/IDLE ACK.
These are operator-observed functional results, not a new instrumented ground
acceptance, measured90° accuracy, STOP latency or communication-reliability verdict.
Voice STOP was recognized; movement speech failed, with repeated recognition timeout/
unhealthy-worker reports. Ground VOICE movement remains unverified/unreliable.
[Physical checkpoint](M10_PHYSICAL_PROTOTYPE_CHECKPOINT_VI.md).
All historical ABORTs, including assembled powered-idle Bridge-source STOP, remain
unchanged and their causes/limitations are not retroactively resolved. Current
Hand diagnostic/RF5 Bridge/F-01 STM32 OBSTACLE0/PC Voice V3 unchanged; no rebuild,
flash, reset or Codex hardware action. New source proposals (ASR diagnosis, retained
Neutral/NVS/calibration gesture, four-click mode, angle adjustments, HAND cap)
are REVIEW ONLY, pending final design/parameters approval. No implementation.
Local checkpoint follows existing retention: indexed restore-verified raw archive,
originals kept, concise docs/helpers/metadata selectively committed. No push.

**Next priorities:** diagnose the five retained standalone Voice event logs before
changing ASR parameters; review requested Hand usability changes with exact deployed
source values and explicit approval before implementation. Reuse ground HAND and
stationary switching observations; do not open another bench direction campaign.
Then stabilize practical VOICE use and collect minimal ground measurements under
controlled riderless conditions. Existing unresolved STOP/loss, electrical/current,
fault recovery and reliability limitations stay explicit. IWDG/obstacles deferred;
no automatic restart or removal of runtime guards is authorized by this checkpoint.

**20December — assembled HAND attempt ABORT before Forward: actual Bridge-source STOP.**
[Offline review](M10_ASSEMBLED_HAND_IDLE_ABORT_REVIEW_VI.md):83 inventory entries,
25raw snapshot/companion pairs and76 CLI receipts verified; original guard replay
passes rows0–23 and fails row24. At tick4200969 accepted_live1→0/comm_hold0→1;
comm_soft70 unchanged, RX age79<200 and beacon118<160. Central decoded Bridge-source
STOP at4200912, STOP97→98/session+1, zero START/output/fault. Old comm_at4186843
is not this incident. Operator confirms VM connected but cutoff still OFF; no
powered-idle Enter receipt/Forward cue or timestamped VM edge. Real authority
revocation, not a stale decoder/age-threshold failure; Bridge STOP producer and
physical/electrical cause remain unlocalized (no contemporaneous Bridge log).
No calibration-regression evidence. Preserve raw ABORT; no new motor attempt,
firmware/guard/deadline change, build/flash/reset or Codex hardware access. VM stays
physically disconnected. Earlier recovery PASS and completed functional scopes
remain valid; proposed Forward procedure below is now ON HOLD pending cause review.

**20December — HAND input recovered; one raised-wheel Forward/release proposal prepared.**
[Input recovery closeout](M10_HAND_INPUT_RECOVERY_CLOSEOUT_VI.md):26 original hashes,
two raw snapshot/companion pairs and7 CLI receipts verified. Central READY/HAND,
accepted0→372, RX age6ms/proof36ms, released VALID and outputs off; zero START.
Calibration inferred through deployed gate, not direct cal1 log; physical Neutral
operator-reported, not inferred solely from released packet. USB off9.024s; Bridge
epoch unchanged/STM tick continuous. resync+1, no new soft/hard/UART/parser errors;
historical UART51/parser1 retained. Not an active loss/reconnect or motor PASS.
[One assembled Forward→deadman-release proposal](M10_ASSEMBLED_HAND_FORWARD_RELEASE_VI.md)
prepared,6 focused mock checks PASS, no hardware execution. Direct2S VM and secured
raised wheels/reachable cutoff confirmed; TB VCC, idle STBY and VM-feed voltage/
polarity still unmeasured: review before connecting VM. Same USB-only logic, LM OUT+
routed away. RF5/Voice V3 unchanged; no build/flash/reset/serial reopen. Current
RF5 active loss and XSTOP limitation remain before ground; F-01/watchdog/obstacle
stay deferred. No new ground authorization or repeat direction/Triple/Held-source.
Older pending-recovery entries below describe the pre-recovery state.

**20December — operator replaces inaccessible Hand EN with one USB power-cycle.**
[One-command USB procedure](M10_HAND_USB_POWERCYCLE_VI.md) observes Hand by-path disappearance, waits5s,
then cues reconnect to same port, verifies role and opens one new RX descriptor.
Bridge USB stays untouched/continuously watched; Bridge epoch and STM32 tick checked
before/after. No FD held across disconnect, no stale tty assumption, no auto retry.
7small fake lifecycle/assembled checks PASS; actual powercycle still operator-only
pending. Host unplug/replug wait budgets are separate from unchanged calibration,
proof/UART/STOP/motion deadlines. No firmware/build/flash/mode/START/K0 or VM power.

**20December — actual HAND blocker: failed one-shot calibration remains uncalibrated.**
Ordinary capture26-file inventory and5deployed Hand source hashes verified.20live
MPU samples have norm0.981..1.013g (gate0.8..1.2), gyro norm1.02..2.91dps; current
readings do not explain persistent ACCEL. cal0/collecting0/cal_n3 and frozen window
stats show ended startup attempt; owner does not auto-retry. Raw button1 is released;
db0/q0 follows invalid-input revoke. whyINPUT_INVALID instead of RF_HOLD supports
fresh radio/challenge in corresponding loop, but ready=false blocks report generation.
[Review / one proposed Hand-only stationary restart](M10_HAND_CALIBRATION_LATCH_REVIEW_VI.md). No cause assigned to
startup motion versus transient sensor/power anomaly; no firmware/threshold change.
6small new cue/classifier checks PASS; actual restart/calibration/proof recovery
pending operator, VM off. No Bridge/STM32 reset, START, mode, build/flash or F-01.

**20December — input observer stopped prematurely on parser limit; ordinary debug replaces serial gating.**
Failed capture preserved:16442bytes/no CRLF/8-value alphabet, stopped at0.185s.
Not a normal partial ASCII line; buffered burst, sustained live corruption unknown.
No Hand COMMAND root cause established. [One10s ordinary observation](M10_HAND_ORDINARY_DEBUG_VI.md)
resyncs parser without discarding raw; no clean-window/line-length gate. Existing
SWD snapshots plus read-only UART-TX RAM fields (offline exact deployed-ELF layout)
separate missing STM32 STATUS production from downstream Hand/Bridge proof issues.
4 targeted fake-device checks PASS; operator execution pending. No firmware,
MODE/START/reset/flash, Bridge console, F-01 or powered campaign; VM stays off.

**20December — current HAND blocker localized before central Hand-COMMAND receipt.**
Boot observation33-file inventory verified,8paired samples: HAND1/init1/fault0,
UART+931 without parser/errors, but last_hand IDs/received_at and accepted/rejected
all0.34980ms is uptime minus unset timestamp, not an expired previously valid proof.
No decoded Hand COMMAND observed; UART byte progress does not prove reverse path.
[Source trace / one15s input observation](M10_ASSEMBLED_HAND_INPUT_TRACE_VI.md) reads Hand calibration/MPU/button/
RF_HOLD plus central before/after; no Bridge console/MODE/START/K0/reset/flash.
5 focused fake-IO checks PASS; actual input capture pending. No root-cause/firmware
fix claim, no resumed F-01/serial/direction campaign or powered admission.

**20December — assembled prototype HAND nonrotation: current-boot diagnosis prepared.**
Operator reports Bridge USB powers STM32 via5V/GND (no separate STM32 USB), Hand
independent USB, power bank and LM2596 OUT+ disconnected from logic rail, VM off.
Actual blocker not yet established. Exact retained compiled sources default central
and Bridge to HAND; serial MODE/PC not required after a genuine boot. Existing mode
or latched fault may differ now. [One current-state command](M10_ASSEMBLED_HAND_FIRST_BLOCKER_VI.md) uses existing
HOTPLUG paired snapshot reader only; no serial/MODE/START/K0/reset/flash/readback.
Seven retained image identities verified offline;4 targeted fake-SWD checks PASS.
No actual device access, new motion acceptance or ground approval. Earlier migration
wiring remains a proposal until measured/confirmed; current debug supply is USB.

**19December — B wiring consolidated, no per-wire campaign.**
Use [single assembly table and grouped electrical checks](../hardware/M10_POWER_MIGRATION_A_TO_B.md).
Keep VM free and external board5V free until input compatibility is verified; no
movement/ground approval follows wiring alone. No change to firmware or deadlines.

**19December — operator confirms both motors rated12V; begin B rewiring step1.**
Pack Li-ion2S7.4V2000mAh, LM2596 currently set5V and fuse3A confirmed. Historical
6V supplier current/speed specs do not apply to the current12V winding. Only
power isolation/removal of old buck-to-motor-cutoff wire is instructed; no actual
completion, VM connection or external logic feed claimed. Board input/USB isolation
still must be verified before logic power. [Current step](../hardware/M10_POWER_MIGRATION_A_TO_B.md).

**19December — configuration A confirmed; configuration B requested, compatibility review pending physical identities.**
A remains battery→3Afuse→LM2596→motor cutoff→TB VM; STM32/Bridge USB laptop.
Requested B moves motor to direct pack, reuses LM2596 for regulated STM32/Bridge
logic, keeps Hand independent. No rewiring/energization claimed. Existing HS2408V
motor6V reference plus supplier3–12V operating verified; full2S8.4V conditional on
actual4.2V/cell pack/charger. TB VM operating compatible in principle, not module
current/thermal PASS. Actual STM32/Bridge input/USB isolation still unknown; no
external+USB parallel connection or raw-pack board feed. [Migration review](../hardware/M10_POWER_MIGRATION_A_TO_B.md).
Next physical step: all-power-off component/label identification only. VM remains
disconnected; firmware/Voice/deadlines unchanged, no build/flash/reset/hardware IO.
F-01 deferred and RX diagnostic closed; essential safety/electrical readiness
and separate approval still required before ground operation.

**19December — one RX observation completed/reviewed; serial branch closed.**
Raw OBSERVATION_COMPLETE_ONLY/exit0,30.010613s; both ports closed, hostTX0.
10 recorded hashes plus reconstructed raw verified. Bridge4805bytes/0nontext;
Hand28002bytes/121nontext only in first chunk, then readable calibrated Neutral
through ending. Initial bad-prefix recurred; sustained session09 corruption did
not recur.14 settings snapshots stable115200/8N1,14 ownership snapshots ownPID only.
Root cause still UNRESOLVED; no claim reset/wire-level/exclusivity or reliability
PASS. No repeat diagnostic/extended serial work/F-01. F-01 remains DEFERRED /
INCOMPLETE / NOT VERIFIED; historical raw outcomes unchanged.
[Actual review](M10_RX_ONLY_ONCE_CLOSEOUT.md). Operator confirms three boards still USB-laptop powered;
next step is existing motor-power topology confirmation and physical assembly,
then minimum essential STOP/loss/no-restart review. No ground-power admission,
firmware/runtime change, build/flash/reset/readback or new hardware campaign.

**19December — F-01 deferred by operator; exactly one30s RX-only observation prepared.**
Use [approved one-command RX procedure](M10_RX_ONLY_ONCE_RUNBOOK_VI.md). Shared opener/firmware/VoiceV3/runtime
guards unchanged. New tiny observation helper reuses existing RX preflight/opener,
records raw RX +same-descriptor midstream settings +read-only fuser ownership.
One execution marker, no reopen/retry, no MODE/START/UDP/SWD/reset/flash and no
readiness token. Corrupt data is retained; observation completion is not control
PASS.9 focused fake-device/clock tests PASS; actual operator run remains pending.
After review do not start extended serial/F-01 work: prioritize independent physical
assembly/power, existing STOP/loss evidence and minimum missing safety, then separately
approved riderless ground readiness/demonstration. F-01 stays INCOMPLETE/NOT VERIFIED;
no powered ground approval and no waived safety guards. Raw history unchanged.

**19December — F-01 session09 serial admission ABORT; investigation timeboxed.**
35 original files preserved;0MODE/START TX, no VOICE ACK/capture/UDP. Hand09 raw
27592bytes/16996nontext,8-value alphabet, no readable calibration. Bridge becomes
readable after two initial bad chunks. Same single-descriptor57600→115200 edge
was applied/termios checked; initializer pin/final settings match successful
Held-source04. Thus the connection normalization has not resolved recurrence.
Root cause UNRESOLVED; no evidence-backed firmware/baud/timeout/guard correction.
Seven sessions/five old RX windows compared; exact raw replay +5focused tests PASS,
no full campaign repeat or new hardware execution. [Review/proposed next scope](M10_SERIAL_ADMISSION_TIMEBOX_REVIEW.md).
No new F-01 session prepared. Temporarily defer recovery verification while doing
independent power-off assembly/power planning. F-01/XSTOP/essential loss-no-restart
remain open; powered ground NOT approved. Existing accepted functions unchanged.

**19December — fresh F-01 session09 ready; initial VM-only wait120s.**
Session08 initial attestation expiry is user-reported;15 original preparation files
unchanged, no run.once/preflight/USB/serial/UDP receipts or saved ABORT/timeout trace.
Source ordering plus focused actual-run clock replay confirms expiry precedes all
hardware/NetworkManager/cleanup calls. Do not synthesize historical receipts.
Only initial VM OFF timeout is120s, guarded to pre-execution context. Other manual
prompts35s, PC pending10s/text20s, phase240s/capture300s and all runtime protections
unchanged.14 focused host tests PASS; prior full mock campaign reused, not repeated.
Fresh f01_recovery_vmoff_20261219_09 is unexecuted; same deployed images/VoiceV3.
[Current command](M10_INDEPENDENT_VM_OFF_OPERATOR_RUNBOOK.md). No firmware/build/flash/reset/readback/hardware IO/push.

# M10 — roadmap cuối: ưu tiên mô hình chạy thực tế

18December2026. Quyết định phạm vi mới của operator **thay thế** các yêu cầu mở rộng
ở roadmap cũ. Đây là mô hình luận văn không người ngồi; không tuyên bố chứng nhận
xe lăn hoặc độ tin cậy an toàn sản phẩm. Không tự thực hiện hardware/VM-ON.
[Bản roadmap trước quyết định mới, giữ nguyên](evidence/M10_SYSTEM/f01_streamlined_20261218_01/roadmap_before_reprioritization.md).

## Gói offline sẵn có để về nhà dùng ngay

F-01 hardware verification hoãn theo quyết định19December; các session lịch sử giữ
nguyên, không mở campaign tiếp sau diagnostic RX. Không có firmware/runtime change mới.
[Coverage thiết yếu](M10_MINIMUM_SYSTEM_COVERAGE.md),
[XSTOP offline/procedure0START](M10_XSTOP_OFFLINE_FINDINGS.md),
[checklist điện/cơ](../hardware/M10_PHYSICAL_INTEGRATION_CHECKLIST_VI.md),
[ground proposal8movement +measurement sheets](M10_GROUND_DEMO_PREPARATION_VI.md),
[obstacle deferred readiness](M10_OBSTACLE_DEFERRED_READINESS.md),
[technical reference cho LaTeX](../thesis/M10_TECHNICAL_REFERENCE.md).
4XSTOP pure-host checks PASS; fresh native obstacle-owner5cases/3976checks PASS,
không target build. Không có defect buộc đổi deployed source. Chỉ logic-supply/
assembly/current losses/ground measurements còn phải kiểm thật, không tự điền số đo.
Các proposal mới không cấp approval hardware; phase1F-01 vẫn là bước đầu khi về nhà.

## Đã có, không lặp lại bench để làm đẹp verdict

- HAND RF4 và VOICE Forward/Backward/Left/Right, deadman/active spoken STOP đã có
  functional closeout trong phạm vi unloaded-wheel. Giữ raw PASS/FAIL/ABORT riêng.
- Stationary Triple Click hai chiều và Held-source04 đã đóng phạm vi chức năng.
- M10.1 tooling, F-01/Triple Click software, các timeout/authority/STOP protections
  đang có vẫn được giữ. Không đổi VAD/Whisper/PI/transport để tối ưu chung.
- Deployed Hand diagnostic5b6f6d88/f463b1d8…475ee56; BridgeRF5a66b6413…488c;
  STM32F-01d839cf56…627a/STM32_OBSTACLE=0; PC Voice indoorV3 giữ nguyên.

## 1. F-01 hoãn; RX observation đã đóng

Operator19December đã hoàn tất một RX-only30s, không control/UDP/SWD/reset.
[Review raw/settings/ownership hoàn tất](M10_RX_ONLY_ONCE_CLOSEOUT.md);
**không lặp diagnostic, mở extended serial investigation hoặc F-01 campaign**. Không chuẩn bị
lại các session ABORT09/08/07/06; giữ nguyên kết quả và functional scope đã đóng.
F-01 recovery vẫn INCOMPLETE/NOT VERIFIED, không suy PASS vì đã có software tests.

Tiếp tục độc lập theo thứ tự: power/mechanical assembly→rà STOP/loss evidence→
minimum essential missing safety→ground readiness/approval→HAND+VOICE demonstration.
Không đổi STOP/authority/fault/deadline protections; không cấp powered ground khi
readiness điện/cơ và essential safety chưa đủ. F-01 deferral là scope disposition,
không chứng minh K0/Monitor recovery hoặc bỏ qua một fault thực tế đang latched.

## 2. Chỉ xác minh hệ thống tối thiểu còn thiếu

Dùng [evidence matrix có sẵn](M10_SYSTEM_VERIFICATION_MATRIX.md) làm tài liệu tra cứu,
không biến toàn bộ các hàng cũ thành campaign bắt buộc. Phạm vi chuyển mode dự kiến
là **stationary HAND↔VOICE**; active mode switching và full fault matrix không nằm
trong đường hoàn thành hiện tại. Không đổi logic arbitration/runtime đang có.

| Việc thiết yếu | Bằng chứng tái dùng / giới hạn | Bước ngắn nhất, song song lắp ráp |
|---|---|---|
| STOP hiệu lực | Bench deadman và powered spoken STOP đã accepted; không chạy lại các hướng | Chỉ kiểm đường STOP còn thật sự thiếu, tách tác động central khỏi ACK |
| M10-XSTOP-ACK-01 | Direct UDP STOP dưới HAND timeout; chưa chứng minh firmware lỗi hoặc nguyên nhân vật lý. [Review](M10_HAND_UDP_STOP_REVIEW.md) | Một phép kiểm idle VM-OFF,0START/direct STOP, timestamps/payload và telemetry để giải quyết hoặc xác định rõ action/ACK. Không ARM, không tăng timeout. Phải review kết quả trước admission chạy nền |
| Mất liên lạc / reconnect | Host proofs, các baseline/fail-closed hardware cũ và Voice source-loss282ms/off-tail có scope/identity lịch sử | Tái dùng đầy đủ; chỉ bổ sung thiếu hụt thiết yếu của output inhibition và no automatic restart trên đường điều khiển đang dùng. Ưu tiên VM-OFF và không tạo matrix loss/stress/range mới |
| Fault recovery | F-01 deferred, hardware incomplete; software đã verified | Giữ limitation và latching/fresh-authorization protections; không tự mở lại campaign sau RX observation |

Không có root cause đã chứng minh thì không redesign hoặc kéo timeout. Nếu defect
thực sự cản mô hình thì sửa hẹp, review riêng. Không coi một dòng ghi “limitation”
là bằng chứng STOP đã hoạt động; M10-XSTOP-ACK-01 phải được characterize bằng dữ liệu.

## 3. Ưu tiên tích hợp điện, motor và cơ khí

[Power evidence hiện có](../hardware/POWER_PROTECTION_STATUS.md) ghi lịch sử pack7.4V
nominal/~7V measured, buck motorVM nominal5V, fuse3A gần battery+, switch LM2596 OUT+
đến VM, common GND; bleeder10kohm và VM disconnected0V đã được báo trước đây. Đây là
**lịch sử cấu hình**, không tự suy ra wiring/điện áp mới của mô hình lắp hoàn chỉnh.
Đường nguồn logic regulated phải được xác nhận theo đấu nối thực tế; không suy ra
rail logic chỉ từ record của motorVM.

Checklist thực dụng trước khi đề nghị chạy nền: battery/branch distribution và
polarity; main motor cutoff/fuse dễ thao tác; rail logic/VM đúng và không sụt gây
reset khi motor tải; TB6612FNG/STBY default-off, common GND, motor/encoder đúng dây;
khung/bánh/caster/chốt giữ chắc, dây không vướng bánh, mô hình không người ngồi.
Tái dùng ảnh/số đo đã phù hợp; chỉ hỏi/số đo thêm đúng điểm chưa biết hoặc đã thay đổi.
Fuse type/current-limit response chưa đo không được gắn nhãn protection-certified.
Chưa có powered ground approval; xử lý readiness thực tế trước khi đề nghị.

## 4. Mô hình chạy nền, không người ngồi

Sau khi review các thiếu hụt hệ thống thiết yếu và readiness, giữ F-01 hardware
recovery deferred/unverified đúng scope operator chọn, chuẩn bị thủ tục
ngắn rồi xin approval riêng. Khu vực sàn trống, tốc độ/giới hạn motion đang có,
cutoff độc lập trong tầm tay. Không tái bench directions nếu không có thay đổi/lỗi.

1. HAND Forward/Backward/Left/Right và STOP trên mô hình lắp hoàn chỉnh.
2. VOICE các hướng và STOP, giữ manual confirmation, không auto restart.
3. Stationary Triple Click hai chiều trên mô hình, một demo thực tế dùng cả hai mode.
4. Đo ngoài góc quay90°; ghi góc thực/sai số, không gọi encoder odometry là đo độc lập.
5. Thu số liệu luận văn hữu ích với thao tác/thiết bị đo tối thiểu; chỉ công bố giá trị
   thực đo trong điều kiện đã nêu. Không cần nghiên cứu độ tin cậy thống kê.

Giữ quyết định đề tài: nhận giọng English; Forward/Backward liên tục trong cap hiện
có; Left/Right90° theo odometry; hai encoder bánh truyền động, không bánh đo độc lập.
Ghi khác biệt với giao nhiệm vụ gốc trung thực, không gọi là verification tương đương.

## 5. Obstacle sau khi mô hình cơ bản chạy được

Giữ M10.3 SOFTWARE-VERIFIED / PENDING PHYSICAL SENSOR VERIFICATION. Dành vị trí/gá,
dây và giao diện điện đã review cho hai VL53L0X trước/sau. Khi có module mới làm
acquisition, chất lượng/calibration, directional restriction, obstacle STOP/recovery
và build/deployment riêng nếu được duyệt. Hiện STM32_OBSTACLE=0; **không có obstacle
protection đang hoạt động**. Thiếu cảm biến không chặn lắp ráp cơ bản.

## 6. Hoàn tất và giới hạn công bố

Gom closeouts, raw result identities, số đo ngoài, ảnh/video mô hình và luận văn;
checkpoint/release local có chọn lọc, archive raw lớn đã verify, không xóa lịch sử
và không push nếu chưa được yêu cầu.

**IWDG/WWDG, independent CPU-hang protection/verification được HOÃN khỏi scope luận
văn hiện tại.** Không có autonomous CPU-hang hardware PASS; communication/loop
watchdogs không bao phủ CPU ngừng chạy. Ghi rõ giới hạn, không mở task watchdog mới.
Physical obstacle bảo vệ chưa có; ground accuracy, stopping under floor load và
power/mechanics vẫn cần bằng chứng thực tế. Không tuyên bố production safety.

Giữ F-01 deferred; sau kiểm hệ thống thiết yếu, dừng mở rộng software verification để tập
trung lắp ráp/chạy nền theo các bước trên. Optimizations, fault-injection toàn diện,
active switching matrix, stress/range/reliability study không phải điều kiện mới.
