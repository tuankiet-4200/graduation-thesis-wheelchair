**24 December — checkpoint HAND/VOICE now; no higher-speed implementation.**
Operator chooses to retain30RPM/cap30%/Kp4/Ki10 and defer obstacle integration.
Preserve deployment identity PASS, scoped operator HAND/mode/VOICE/ground results
and all old failures. [Checkpoint](docs/testing/M11_HAND_VOICE_CHECKPOINT_VI.md) describes
exact images, measured-vs-observed scope and remaining reliability/current/thermal/
ground-angle limits. Verified local archive6541members/463059514bytes,30prior archives
and75historical payloads intact; narrow ignores leave manifests/PASS/ABORT reviewable.
No firmware/build/flash/device action or push in checkpoint. Next M12 only when user
starts it; do not resume speed/PWM tuning or repetitive acceptance campaigns.

**24 December — ground cap30 observed working better; requested more speed, design pending.**
Operator crossed small uneven floor features and found modest speed improvement;
no new RPM/duty/current/thermal measurement. [Report](docs/testing/evidence/M11/final_regression_20261223_01/operator_ground_cap30_20261224.json).
Exact current target30RPM/cap30%, Kp4/Ki10, nominal20ms PI; nominal43mm wheel at30RPM
is0.0675m/s, not a measured ground speed. Existing cap40/50 builds still target30.
Motion/Monitor reject target above30; review those contracts before any higher-RPM
candidate. No approved new target/cap/gain values, no implementation/build/flash.

**24 December — latest operator functionality report; next is cap30 ground readiness.**
HAND movement and both stationary HAND/VOICE transitions now work per operator;
VOICE recognition works. [Report/scope](docs/testing/evidence/M11/final_regression_20261223_01/operator_functional_update_20261224.json).
Do not claim all directions, measured release STOP, fresh instrumented ACKs or
powered VOICE/ACTIVE spoken STOP from this brief report. Earlier idle proof absence
is historical measured data, not contradicted/rewritten by later movement report.
No further flash needed. Reuse electrical/mechanical/cutoff checks; confirm essential
release STOP before short controlled riderless level-ground HAND cap30 test. VOICE
execution/STOP and ground measurements only within actual evidenced scope. Keep
current/thermal and intermittent VOICE limitations; no40/50 escalation, commit/push
or obstacle integration from this operator update.

**24 December — corrective deployment complete; do not reflash any board.**
STM32cap30 `final_regression_deploy_20261223_01` full live40196byte identity PASS;
Hand `final_regression_hand_20261224_10` full784128byte identity PASS. SHA256
`98f1ba93…56b0527` / `df235263…7d1c9`; Bridge unchanged. Final Hand verification
assembles198 retained SDK post-write chunks +11fresh; full856064byte desired-span
comparison preserves boot/partition/NVS/tail. Final session read-only; application
reset requested after PASS. [Acceptance/receipt inventory](docs/testing/evidence/M11/final_regression_20261223_01/deployment_acceptance_20261224.json).
All11previous Hand ABORTs/partial writes and rollback retained. Do not use old40188byte
deployed ELF layout: `deploy_m11_final_regression.py idle` now needs corrected cap30
layout and Hand session10, see latest `M11_FINAL_REGRESSION_CLOSEOUT_VI.md` preface.
Stop on fault; no automatic K0/reset. Reverse short3/HAND movement hardware retest
pending, identity PASS does not authorize powered motion. Keep scoped Android VOICE
operator success and reliability/current/thermal limitations; no commit/push or M12.
Older deployment-pending advice below is historical.

**23 December — Android powered logs analyzed; output-only ASR defect corrected, APK1.5 built NOT INSTALLED.**
22pulled files/7008177bytes preserved and rehashed. Main session1798039213090 has28
actual START ACCEPTED (12STOPPED/7COMPLETED/9RUN_LIMIT);10active spokenSTOP and2ASR-
triggered STOP. Max app-logged active feedback gap96ms/KEEP79ms; no ACTIVE feedback
silence or central fault in that session.99ASR jobs:65normal (median252ms),34JNI
oversized transcripts (median1219.5ms/code0), queue0–4ms;2additional startup-noise
errors. Not a2s inference timeout in this main session. Raw clips/text unavailable,
so exact acoustic/repetition cause not uniquely proven. [Analysis/APK/install/test](docs/testing/M11_ANDROID_BOUNDED_SPEECH_VI.md):
bounded16token/single-segment decode with natural EOT mandatory; NEVER authorize a
truncated command prefix. Completed unusable speech is rejected without idle worker
recovery; ACTIVE still STOP, ambiguous ARM/START/transport/FAULT/real worker failures
stay protected. All deadlines/manual-free automatic execution/continuous listening/
strict grammar unchanged.73JUnit executions +exact JNI boundary mocks +native safety
PASS; retained PCM6/7matches (Left Lars safely rejected), no phone performance claim.
APK1.5 arm64/same cert/model/grammar,73818839bytes SHA f6bb42fa…f3073e28, not installed
or hardware-verified. Existing Hand/STM32 corrective builds unchanged, no Bridge or
further firmware rebuild. Separate redSTOP timeout followed176773ms absent host RX;
retain genuine BLOCKED and unresolved communication limitation. M11/physical/PWM50
acceptance pending; no automatic deployment/hardware/commit/push, M12 remains deferred.

**23 December — new deployed current RAM capture healthy; Android log export not yet connected.**
`mode_postdeploy_fault_50_hgfib`: actual HAND/READY1, ICR/backend/Monitor0,
output inhibited/authority/STBY/CCR/PI/permit0, START/icr_starts0. Released accepted
Hand flags9=VALID+mode-input, fresh20/39ms/current epoch; accepted+35/RX+2086,
no new UART/parser/overflow/comm/recovery errors. No K0/reset needed. Uptime182823ms,
recoveries0/peer IDs differ from prior K0 capture: do not call this same-boot
continuity or proof of original hard-fault cause. Normal-source candidate corrections
still BUILT/NOT DEPLOYED; no powered validation from idle proof. Android ADB pull
reported no devices found; empty android_final_review_gfnDz9 retained, no phone logs
collected or analyzed. Next connect/unlock phone with USB debugging/authorization,
pull existing sessions only; no app reinstall/board reset/rebuild. Current raw/ABORT
preserved and reviewed under final_regression_20261223_01/current_readiness_review.json.
No hardware action, commit or push by Codex.

**23 December — final M11 regressions reproduced/corrected; Hand+STM32 candidates built, NOT DEPLOYED.**
Full Hand RX69980bytes/679lines:7 VOICE press3 PREVIEW→FAILED GYRO→click eligibility
cancellations before any reverse REQUEST. Calibration stability failure incorrectly
cancelled a raw-valid short mode gesture. Hand now separates short-mode eligibility
from failed calibration candidate; raw-invalid/identity/freshness/STOP/NVS guards
unchanged. Actual central+Bridge-loop reproducer also proves flags28 (PRESS plus
new input metadata) missed old exact flags4 transitional-pause branch and revoked
HAND intent before START. Central now masks only3motion bits while retaining intent/
current-control checks. Last HAND powered failure has no post-trial snapshot yet;
do not claim physical root cause uniquely established or hardware correction PASS.
Only2firmware files differ deployed Mode Release. [Findings/artifacts/operator steps](docs/testing/M11_FINAL_REGRESSION_CLOSEOUT_VI.md)
and final_regression_20261223_01 manifest retain prior raw/ABORT/rollback.80fresh
native normal/sanitizer +2manual/NVS executions and6deployment mock methods PASS;
3baseline reproducers fail as expected. Built Hand784128/df235263…, STM3240196,
cap30/40/50 variants; default remains30. Bridge819472/2a948daf… and APK1.4 unchanged,
no Bridge build/deploy. Android powered Left/Right failure cause still unknown:
new APK1.4 session logs/current RAM requested, not yet supplied; no speculative ASR/
grammar/deadline patch. Known VOICE feedback limitation remains. No hardware/reset/
flash/commit/push by Codex. VM disconnected; M11 still pending physical regression
and Android review, M12/sensors deferred; PWM50 requires current/thermal readiness.

**23 December — mode-release K0 recovery hardware PASS; reverse physical Triple under investigation.**
Retained recovery02 rechecked: actual READY/fault0, recovery+1, output OFF,
START/icr_starts0, fresh released proof18/48ms and mode witness observed. Operator
reports Android outside-Neutral switching both ways and held refusal/released retry
PASS; physical HAND→VOICE PASS, VOICE→HAND fails. Keep these scoped operator results
separate from instrumented recovery and preserve all prior ABORTs. [One short Hand
RX command/source review](docs/testing/M11_TRIPLE_VOICE_HAND_RX_VI.md): mode_safe has no
pose-Neutral check; mode cache/calibration admission,600ms cooldown and query-only
UNKNOWN recovery need actual trace. REQUEST log is intent, not proven RF TX. No
firmware defect/cause established; no firmware edit/build/flash/reset by Codex.
2focused RX evidence mocks PASS, not reverse-mode hardware PASS. VM stays rời;
no movement or powered approval, no commit/push. Obstacle work remains deferred.

**23 December — K0 session01 aborted before ACTION due to historical epoch guard; continuation02 reviewed.**
No physical K0/reset, no operator-K0 receipt. New RAM still HAND/ICR_TRANSPORT2,
backend/Monitor0, output OFF, current released proof1/23ms and binding IDs unchanged.
Uptime+500511ms, sample/RX counters continue; epoch4e501dff6795a427→…a436 (+15)
exactly matches ICR STOP39→54 (+15), recovery0/START0/error counters unchanged.
No immutable central boot-ID is exposed; mutable session epoch is not boot identity.
Evidence supports same boot with authority retirement, not STM32 reset. Original
hard-latch cause remains unknown. [New baseline/one K0 continuation](docs/testing/M11_K0_EPOCH_CONTINUATION_VI.md)
preserves original verifier/ABORT; checks current UID/peer IDs/accepted proof and
counter continuity, only permits explained STOP epoch progression. If current healthy
IDLE/READY, no K0; otherwise one explicit manual press and existing post-checks.
3focused regression/mock methods PASS; not hardware recovery PASS. Both captures
hash-inventoried intact; no firmware/build/flash/reset/hardware/commit/push by Codex.
VM remains disconnected and powered admission closed.

**23 December — current mode-release transport latch captured; one manual K0 recovery prepared.**
`mode_postdeploy_fault_yjepajbe`: actual HAND/FAULT, ICR_TRANSPORT2, backend/Monitor0,
output OFF, starts/icr_starts0, recoveries0. Fresh accepted released Hand proof is
healthy (RX8–18ms/beacon52–60ms/current epoch, accepted+36); UART2807/parse39/hard1
are cumulative and unchanged during capture. First downstream record0 does not
exclude a historical ICR transport fault or establish its time/provenance. Mode
witness absent during FAULT matches Bridge's fault guard; K0 uses separate ordinary
released/source proof. [One operator K0/PE4 command and checks](docs/testing/M11_K0_POSTDEPLOY_RECOVERY_VI.md)
prepared: fresh precheck, exactly one manual press, post-read recovery+1/epoch retired/
FAULT0/output-off/zero START/fresh released proof; no automatic retry/reset/movement.
4focused software/mock tests PASS, not hardware recovery PASS. All raw fault/deploy/
ABORT receipts retained; no firmware edit, build, flash, device access, commit or
push by Codex. VM stays physically disconnected; powered admission remains closed.

**23 December — M11 mode-release3-board deployment accepted; current HAND/FAULT needs preserved RAM review.**
Offline verified full bytes/SHA: Hand session11, STM32 PWM30 and Bridge paired03;
Hand783824/1d1458ab…, Bridge819472/2a948daf…, STM3240188/3e9563f0…. APK1.4 installed
per operator. FAULT appeared at app open before any movement/mode request; later
VOICE REJECT is a guard response, not demonstrated fault origin. Deadman released,
Hand powered. No live numeric first-fault/Monitor/binding proof received yet; do not
assume harmless deployment stale state or a firmware regression. [RAM-only command
and recovery policy](docs/testing/M11_MODE_POSTDEPLOY_FAULT_VI.md): existing HOTPLUG
reader/current ELF, save first cause before any K0/reset, separate mode-input release
witness from K0 released/Neutral proof.3focused host/mock tests PASS; no actual target
read or recovery by Codex. No source firmware edit, build, reflash, reset, commit/push;
all prior ABORTs retained. VM physically disconnected, powered operation blocked
pending fault review/recovery/current readiness. Existing STOP/fault guards unchanged.

**23 December — Hand06/07 ROM connection ABORT preserved; manual-only continuation08 ready.**
Both attempts stopped at READ_FIRST_ROM_MAC with write_may_have_occurred=false,
written_sectors=[] and zero new durable chunks. No flash erase/write established.
[Operator BOOT/EN command](docs/testing/M11_HAND_MANUAL_SESSION08_VI.md) uses manual
Hand-only ROM115200/no_reset/MAC → supported19200 at EVERY connection, including
16chunk read groups and read→write handoff; no automatic reset fallback/retry.
110chunks/450560bytes from04→05 retained; first unread0x6e000. Frozen sector/phase
helpers, full byte/SHA256, SDK digest/parser, NVS/boot/partition preservation and
post-write READ-ONLY resume unchanged.5focused software/mock tests PASS; not hardware
PASS. STM32/Bridge accepted receipts reused without IO; no firmware build, device
access, commit or push by Codex. VM physically disconnected throughout continuation.

**23 December — Hand session05 pre-write ABORT; phase-aware resume06 ready.**
Validated110chunks/450560bytes (04+05), first missing0x6e000; no Hand erase/write.
[One continuation command](docs/testing/M11_HAND_PHASE_RESUME_SESSION06_VI.md) uses16fresh
4KiB reads per planned ROM connection in both read phases. Post-write transport
resume now verification-only after ALL prior sector ROM digest proofs; original
preservation baseline retained, no repeated writes. Full byte/SHA/NVS/boot/partition
checks unchanged.5focused mocks PASS including two consecutive post-write resumes;
not hardware PASS or proven transport root-cause fix. Prior helpers/evidence/ABORT
unchanged; no STM32/Bridge IO, firmware build, hardware execution or push by Codex.
VM stays disconnected; no powered approval.

**23 December — Hand session04 pre-write ABORT;83durable regions verified, resume05 prepared.**
83×4096=339968bytes through0x52000 validated; first missing0x53000. Hand erase/write
still false. Original session04 inventory178files and original helper SHA retained.
[One Hand-only resume command](docs/testing/M11_HAND_RESUME_SESSION05_VI.md) reuses scoped
STM32/Bridge PASS receipts; no other board IO/reflash/reset. Fresh ROM115200→19200,
then at most64new successful4KiB reads per planned read-only connection. Parser,
full-byte/SHA and NVS/neighbor checks unchanged; error still ABORT/no automatic retry.
4focused software/mock tests PASS; grouping is a mitigation, not a proven root-cause
fix. No new firmware build or hardware action/push by Codex; VM stays disconnected.

**23 December — M11 mode-release STM32/Bridge accepted; Hand-only continuation ready.**
Operator session03 has full application readback PASS for STM32 cap30 and Bridge.
Hand ROM115200→19200/stub passed, then whole-span read failed with4096/16byte
transport error; written_sectors=[]/write_may_have_occurred=false, no Hand erase/write.
Session01/03 ABORTs retained,64files rehashed unchanged. [Hand-only command](docs/testing/M11_HAND_ONLY_CHUNK_CONTINUATION_VI.md)
uses existing scoped PASS receipts despite overall Hand ABORT; no STM32/Bridge IO,
reset or reflash. Existing sector algorithm/ROM connector retained; SDK4KiB reads
with durable per-region digest/size/SHA receipts, full span/byte/SHA acceptance and
NVS/boot/partition preservation unchanged.8focused mocks PASS, not hardware PASS.
No firmware source change/build or hardware action/push by Codex. Hand target still
783824/1d1458ab…; VM remains physically disconnected. No mode/ARM/START/K0 stimulus.

**23 December — M11 released-only mode change candidate; hardware deployment pending.**
Operator confirms APK1.3 installed and original STM32 PWM30% full identity PASS at
`docs/testing/evidence/B_LITE/hardware/m11/pwm30_deploy_20261223_01/`; saved pre-flash
first-fault valid/origin/monitor_reason/tick=0. Bridge/Hand remain prior accepted images.
[Review and exact VM-OFF deployment steps](docs/testing/M11_RELEASED_MODE_CHANGE_VI.md).
New candidate removes pose/Neutral from stationary mode admission, both physical
short3 and Android; fresh debounced-release proof is independent of motion/Neutral.
Central still requires physical stationary/output-off/no authority/no fault; HAND
still needs release→Neutral→fresh press after switch. No calibration/NVS/mapping,
PI/PWM/target/deadline changes. Source-only extension affects Hand, Bridge and STM32;
retain30/40/50 variants, default30 as deployed. New firmware/APK1.4 NOT DEPLOYED by
Codex. Reuse STM32→Bridge→Hand app-only identity/readback and existing Hand selective
sector method; no NVS erase or hardware campaign. Current source is uncommitted for
review; all historical PASS/FAIL/ABORT and rollback artifacts remain. VOICE intermittent
feedback limitation/Hand-powered SoftAP precondition unchanged. No powered approval,
obstacle integration, reset/flash/device access or push in this offline task.

**23 December — M11 Android/PWM: đã checkpoint source, chưa deploy candidate.**
Android `716c989f`; PWM `72cebfab`. APK1.3 và STM32 cap30/40/50% đã build;
50 JUnit executions và 34 host helper checks PASS trong đúng IDF Python env.
[Hướng dẫn cài/deploy và kiểm tra ngắn](docs/testing/M11_FINAL_ANDROID_PWM_RUNBOOK_VI.md).
Bridge/Hand giữ nguyên; STM32 target30RPM, PI gains, startup200permille và các guard
không đổi. Chưa có số đo dòng/nhiệt đúng motor nên chưa xác nhận powered50%.
Raw evidence/rollback ở nguyên đường dẫn; archive mới78,244,055bytes,184files,
actual extract+rehash PASS, originals184/184 còn khớp. Metadata được giữ trong Git;
payload local ignored, không phải remote backup. FAULT thực tế sau START463ms cần
đọc first-cause trước flash; không quy lỗi cho VM rời. Chưa install/flash bởi Codex.

**23 December — M11 final software candidates ready; hardware validation pending.**
[Complete install/deploy/practical steps](docs/testing/M11_FINAL_ANDROID_PWM_RUNBOOK_VI.md). Local commits716c989f Android,
72cebfab PWM. Android1.3:continuous mic after normalSTOPPED/COMPLETED/LIMIT, NEWoffproof
beforefreshARM; serializes explicitmode behindQUERY, shows missingreleased-Hand proof,
prioritySTOP invalidates oldquery route; actualcentralFAULT withadvancedepoch now
classifiedFAULT/latch, notgenericinvalidtransport. PCautomaticexecution unchanged.
Phonefollowup15files pulledread-only:3spokenSTOPACK32/36/34ms;2softwareVOICE→HANDACK,
44MODErefusalswithprecedingHANDreleasedprooffalse. ForwardARM/STARTaccepted thenreal
CENTRAL_FAULT after463centralms/464hostms; maxactivefeedbackgap88ms, notfeedbacksilence.
Operator statesVMON; subtypeUNKNOWN untilretainedRAMfirstcauseread, noVMoff assumption.
APK13 fullSHA7eea3a1c…f4f51,50JUnitexecutions/28uniquecasesPASS. Three39788byteSTM32
builds30/40/50% no warnings; default20% oldimage61bf144c… retained. PI cap only;
startupA200permille/Kp4/Ki10/30RPM/440msMonitor/STOP/deadman/deadlines/90deg unchanged.
20freshcandidate-nativeexecutions +PI/B2/startup/control regressions +3deploymentmocks
PASS. NoBridge/Hand change/build. STM32tool saveslatchedRAMfault beforewrite, strict
STLinkSN/UID/fullreadback; noESPaccess/autoretry. Notyetflashed orpoweredaccepted.
Motorcurrent/stall/thermaldata unknown; userrequests50% candidate, notproof ofpowered
suitability. VMoffinitialvalidation; securedriderlessraised-wheel30→40→50 onlyafter
current/thermalreadiness andseparateapproval. No newfaultthreshold/PI tuning.
Handalwayspowered operationalcondition accepted; internalWiFirootcause andintermittent
feedbacksilence remainlimitations. Android1.2had2/7localASRexpiry;2s guard retained.
Next:preserveoldfirstfault, normalAndroid13VMoffmode/Stop/continuouslistening; minimal
approvedpoweredcompatibility afterfault/currentreview; closeM11 thenVL53front/rear.
No obstacleactivation now; independentCPUhangwatchdog/ground90deg measurements remain
deferred/limited perprojectdecision. CodexonlyADBdevice-list/logpull; noinstall,
boardaccess/reset/flash/microphone/motion, nopush. AlloldrawFAIL/ABORT retained.

**23 December — Operator reproduces Hand-power/SoftAP dependency; M11 restore ready.**
[One Bridge restore command and Android1.2 VM-OFF procedure](docs/testing/M11_HAND_POWER_RESTORE_ANDROID_VI.md). HandOFF hidesAP;
HandON restoresit includingindependentpower, observedinM10/M11. Shared fixedchannel6
ESP-NOW/SoftAP; noexplicitAP-off gate found. Unicastchallenge/retry/sharedradio driver
is plausible, not provenmechanism; noRFhardwaredefect/NVSerase or firmwarefixclaim.
AcceptcontinuousHandpower asoperationalprecondition; stopfurtherdiagnosticcampaigns.
M10ABactualwrite/full816880readback/exit0 rehashedoffline; unchangedHand/STM32 remain.
Newrestore818288/72e4c6b7… usesretainedROM115200→38400/MAC+fullbytereadback, Bridgeonly.
5focusedmock testsPASS/offlineplanPASS, notyetdeployed. Noautretry/otherrollback/build.
Afteroperatorrestore, keepHandpowered andVMrời foractualmode/rebind/idleSTOP then
Android1.2profile/READY/spokenStoplogs. NoARM/START/poweredtest; intermittentVOICE
feedbacklimitation retained. M11closeout/checkpoint thenobstacles, notbeforephonePASS.

**23 December — Approved Bridge-only M10 SoftAP B deployment prepared, not executed.**
[One operator command and phone-only AP/DHCP check](docs/testing/M11_SOFTAP_AB_OPERATOR_VI.md). Newfixed launcher reuses
successfulknownESP32 ROM115200→38400/MAC and app-onlywrite/fullreadback; pinsM10
816880/9885f881… only. NoHand/STM32deviceaccess, NVS/boot/partitionwrites orautomatic
M11restore.6assembledlauncher+4connector focusedmocktests PASS, offlineplanPASS;
freshsoftap_ab_m10_deploy_20261223_01 notcreatedyet. VMmustremainrời, Android/PCVoice
closed. ObserveSSID+onephoneassociation/DHCP only; review outcome before anynext
change. M11artifacts/checkpoints/rawABORT preserved; nohardware/build/push byCodex.

**23 December — Stop repetitive SoftAP diagnostics; one Bridge-only A/B proposed.**
[Concrete recovery proposal, awaiting explicit approval](docs/testing/M11_SOFTAP_AB_RECOVERY_PROPOSAL_VI.md). Directedscan
uFB9r1 exit0 returned only associated5320MHzBSS, not effectivechannel6 coverage;
operator rg-filter missing, manualgrep/raw noBridge but RFabsence not established.
No further scans/restarts/captures proposed. A=currentM11 alreadyobserved; B=one
retainedM10 Bridge816880/9885f881… app-only substitution, MAC/fullidentity verified,
VMrời. STM32M11/Hand/NVS untouched; nofirmwarebuild/eraseNVS/autorollback. Legacywire
source-compatible forAP-only test; AndroidM11 QUERY/mode unsupported onM10 so app
closed duringB. Check ordinarySSID+onephoneassociation/DHCP, thenreview; no automatic
restoreM11 or poweredmovement. Artifactpins/plan preserved; hardware not accessed.

**23 December — Bridge DC measurements do not demonstrate a supply/EN fault.**
Operator reports5V4.70V,3V3=EN=3.21V; EN HIGH and3V3 in operating range at measurement.
Transient not ruled out. Keep wiring/firmware unchanged; no more blind reset/serial
capture. [One directed channel6 kernel probe, if operator proceeds](docs/testing/M11_SOFTAP_CORRELATED_REVIEW_VI.md) can
separate NM result/cache visibility from AP RF unavailability, with no boardaccess,
UDP,ARM/START or profile change. Syntax/help checked only; scan not executed byCodex.
VM remains disconnected; AndroidASR/powered readiness still pending AP recovery.

**23 December — Correlated SoftAP capture reviewed; no repeat capture/restart.**
[Exact timings and next electrical check](docs/testing/M11_SOFTAP_CORRELATED_REVIEW_VI.md). o_kcg9pw hashes/RX reconstruction
PASS:4914 clean bytes, one boot2286e14d139fd3d9. POWERON line+23.7ms afterserialopen;
BT_READY+803.2ms. Strong open-associated boot evidence, electrical trigger unmeasured.
No more RX/reset/panic throughclose20.018s. APSSID/BSSID missing beforeopen, during
held-open scan6.019–10.824s, and afterclose22.019–26.825s. Thusclose alone cannot
explain absence; no sustained corrupt/reset storm reproduced. Boundary remains AP
init reported but RF discovery absent; runtime/power/EN not uniquely isolated.
Do not rebuild/reflash/eraseNVS or reset again. Request only accessible Bridge5V,
3V3 andEN DC readings withVMrời and no serial; normalDC would not exclude transients.
Raw results/deployment identities/M11 APK remain intact. AndroidASR/powered admission
paused until actual link/binding/off readiness. No hardware execution byCodex.

**23 December — SoftAP recovery unsuccessful; no further blind restart.**
[One correlated Bridge RX/Wi-Fi observation](docs/testing/M11_SOFTAP_FAILURE_OBSERVATION_VI.md). Operator EN then USB reconnect
failed to restore SSID. USB Bridge also supplies STM32, so STM32 may have power-cycled.
Reported POWERON_RESET fragments then complete AP/DHCP/ESP-NOW/BT_READY startup do not
prove brownout, sustained resets, or continued AP operation. Operator supplied decoded terminal paste: one complete startup/boot571801eefcb4af98
through761ms, matching pinned M11 ELF prefix/build/segments; AP BSSID38:3e:51:cb:11:dd.
No original bytes/read timestamps/constructor; reset count and post-close cause
remain undetermined. Retained scan has no SSID. M10/M11/current AP init and app loop sources byte-identical. No demonstrated
firmware defect. Prepare only one115200 Bridge RX20s descriptor +before/held/after
Wi-Fi scans; no baud staging/UART TX/reset/UDP/Hand/SWD.6 focused mocks PASS; actual
measurement pending. VM stays disconnected; AndroidASR validation paused until link
and actual central binding/off readiness return. Firmware/APK/evidence unchanged.

**23 December — SoftAP recovery priority; Android1.2 installed/hash operator PASS.**
[Short non-console recovery and binding/readiness checks](docs/testing/M11_SOFTAP_RECOVERY_VI.md).
SSID absent on phone/laptop; cause unestablished without new Bridge boot/power logs.
Preserve M11 deployments/ASR logs; no firmware/app rebuild or flash. Prepare one
read-only scan, then only if still absent one operator Bridge EN restart, VM rời;
keep Hand/STM32 powered and untouched (Bridge USB supplies STM32). No serial/SWD or
USB unplug. AP allows one station: phone only. Actual HAND→VOICE software ACK checks
fresh released Hand proof/new binding and stationary/noauthority/nofault; explicit
idle STOP before microphone. Refusal/stale/fault stops before audio/power; no reset
loop, K0, ARM/START or auto retry. Android1.2 phone ASR pending; feedback limitation
retained. No new framework or hardware execution by Codex.

**23 December — M11 deployed identities PASS; Android local ASR correction candidate.**
[Android-only ASR/recovery findings and install/test steps](docs/testing/M11_ANDROID_ASR_RECOVERY_VI.md).
Sessiondeploy03 Bridge818288/72e4c6b7… +STM39788/61bf144c… full actual readback hashes
verified offline; Hand unchanged. Operator VM-OFF actualstatus/softwaremode/TripleClick
sync scoped PASS retained. android_asr_ACoM2F:8sessions,5 ASR2s failures, zeroARM/START;
actual centralVOICE/IDLE/off/noauthority ACKs continue around each. Old APK lacks
queue/native metrics; no claimed unique inference/queue cause or phone-speed PASS.
Android-only1.2 uses short encoder context/greedy, warm local2/4/6-thread selection,
explicit ASR_ERROR recovery only after worker drain +new central off proof; genuine
transport ambiguity/fault stays protected. ASR2s/resultage2s and motor/network guards
unchanged. Updated APK1.2:73818127byte/SHA147b0222…0dff97;33 testexecutions/22 distinct cases
PASS, JNI safety smoke PASS; phonevalidation pending.
LaterWiFi-lost/noRX sessions do not explain SSID disappearance: noscan/Bridge logs;
keepVMoff, noreset/reflash/firmware patch claimed. No powered admission or obstacle
implementation before actual corrected-phone readiness. Priorintermittentfeedback
silence remains open. No hardware access or push byCodex; historical evidence intact.

**22 December — M11 session02 stopped at Bridge ROM connect, before programming.**
[One manual ROM115200→38400 continuation03](docs/testing/M11_BRIDGE_ROM_CONTINUATION_VI.md).
ST-Link preflight PASS; Bridge write_may_have_occurred=false, no MAC/stub/write;
STM32 no UID/write. Both flashes unchanged by attempt;21 historical files rehashed.
Current loader was already ESP32ROM, but its inherited generic chip-ID/security-info
probe lost the stream then raised StopIteration. New M11-only connector: one manual
BOOT/EN, SDK sync115200, strict ESP32 magic+MAC, SDK baud38400+MAC, then retained
stub/app-write/full-readback; no auto detect/reconnect/fallback, security or identity
bypass.14 focused host tests +offline plan PASS; actual connection pending. No Hand
access, firmware/runtime change, build, hardware action or push by Codex. Session03
remains fresh; VM rời. Do not infer physical root cause or deployment PASS from mocks.

**22 December — M11 deployment01 stopped before either board programming.**
[Actual USB error and one continuation command](docs/testing/M11_STLINK_PREFLIGHT_CONTINUATION_VI.md).
CubeProgrammer list exit0 contains DEV_USB_COMM_ERR and SN='-'; sysfs SN matches,
but CLI probe identity unavailable. Secondary Malformed-serial message corrected in
host classification; no serial normalization/identity relaxation. No Bridge ROM or
STM UID/write/reset was reached. Original7-file session/ABORT rehashed unchanged.
10 focused tests PASS; candidate/rollback/manifest/firmware unchanged, no rebuild.
Fresh operator session02 uses exact reviewed parser pin and same Bridge→STM32 flow.
Operator reconnects only ST-Link USB once; Hand/Bridge logic power retained, VM rời.
If probe error persists, stop before programming; no retries/bypass. No hardware
execution or push by Codex. Practical VM-OFF/phone validation still pending deployment.

**22 December — M11 paired operator deployment approved; hardware results still pending.**
[One-terminal deployment, APK installation and minimal practical checks](docs/testing/M11_DEPLOY_PRACTICAL_VI.md).
Rechecked pinned existing Bridge818288/72e4c6b7… and STM39788/61bf144c… plus APK and
rollback files; offline plan PASS, fresh deployment session available. No rebuild,
Hand access/reset/flash, console/SWD observation, hardware execution or push by Codex.
Initial mode/status/STOP/mic checks remain VM physically disconnected, no direction
utterance/START. Request powered approval only after actual readiness evidence review;
proposed raised-wheel scope is one PC Forward→spoken STOP and one Android Forward→
spoken STOP, with separate clients and independent cutoff. Existing feedback-silence
limitation remains open. Hardware milestone checkpoint and front/rear obstacle work
follow supported practical hardware results, not preparation alone.

**22 December — M11 PC automatic voice + offline Android SOFTWARE-VERIFIED/BUILT, NOT DEPLOYED.**
M11 implementation checkpoint: `4278ef70` (software candidate only).
Baseline checkpoints: `1fedeb6d` source and `65c4f691` documentation/evidence;
verified18139-file archive and75 historical payloads preserved. Latest Neutral4.3/−1.9
is operator-reported; historical raw calibration and all ABORTs retain original labels.
[Implementation, commands and short validation](docs/testing/M11_ANDROID_AUTO_VOICE_VI.md),
[exact candidate/rollback manifest](docs/testing/evidence/M11/software_20261222_01/candidate_manifest.json).
Normal PC mic now starts PAUSED, explicit `/listen`, fresh final utterance auto-dispatches
through unchanged ARM/START/KEEP/STOP. No per-command `/confirm`/manual-auto UI.
Offline arm64/API26+ Kotlin Wheelchair Control APK bundles pinned tiny.en/whisper.cpp,
actual central query/mode UI, independent UDP/audio/inference, fixed red STOP and
foreground-only listening. Query is non-actuating; actual mode ACK, stationary/off,
source qualification and single Voice ownership remain. Mode/epoch boundaries discard
old audio; genuine UNCERTAIN/fault remains restrictive. No automatic restart.
Bridge818288/72e4c6b7… and STM39788/61bf144c… require paired operator deployment approval;
Hand783168/3e8efccb… and its NVS/calibration/TripleClick unchanged. STM obstacle0,
continuous HAND and all existing motor/STOP/authority/freshness deadlines retained.
216 PC tests,11 Android owner tests,28 new native control executions with sanitizer,
existing Voice/Hand/output regressions,3 deployment mock tests PASS. Linux JNI retained
Forward/cache/cancellation smoke PASS; Android phone/AudioRecord/performance/network
and new firmware are NOT hardware-tested. Target builds complete; warning dispositions
retained in test_results.json. APK signature/bundled model/ARM ABI verified.
Manual-confirmation removal is an explicit original-assignment deviation pending
supervisor acceptance, limited to riderless prototype. Intermittent ACTIVE feedback
silence, startup/network reliability and prior incomplete fault scopes remain open;
YMRL6R and older successes do not prove those defects resolved. No new hardware
execution, reset/flash/readback, powered test, obstacle work or push by Codex.
Next: review paired deployment, then short VM-OFF actual status/mode/STOP and separate
approved raised-wheel speech-auto/STOP/lifecycle check. No START with VM disconnected.
Obstacle integration follows necessary M11 hardware validation, not this software build.

**22 December — HAND/VOICE scoped baseline checkpoint approved; M11 Android/auto-VOICE work begins afterward.**
[Honest hardware scope and operator addendum](docs/testing/M10_HAND_VOICE_BASELINE_FOR_M11_VI.md).
Hand783168/3e8efccb… full readback accepted in session03. Recalibration/NVS and actual
HAND transition functionally confirmed; latest ref4.3/−1.9 is operator-reported, while
retained raw supplied here shows earlier32.8/11.1 and outcome1/known1/actual1. Keep all
observer/captureABORTs and both failed no-write connect sessions unchanged. YMRL6R
practicalVOICE PASS retained, intermittent feedback-silence reliability issue unresolved.
User authorizes local baseline commits, then automatic PC voice and standalone offline
Android implementation. No hardware/flash/powered operation or push automatically.
Manual confirmation removal is deliberate assignment deviation pending supervisor
acceptance; all central authority/freshness/STOP and no-replay protections remain.
Obstacle implementation is excluded from M11 and deferred until app validation.

**22 December — Hand ROM connection continuation03 prepared; no hardware/rebuild.**
[One operator command](docs/testing/M10_HAND_RECALIBRATION_ROM115200_VI.md). Sessions01/02
bothABORT/no flash modification;16rawfiles inventoried/rehash preserved. Installed
esptool4.13 Linux default_reset chooses UnixTight first; attempts1 means no Classic
fallback was tried. Previous sector recovery confirms retained bulk method but not
current sync root cause. New connector uses installed ClassicReset.reset once,
ROM115200 identity/MAC, supported clock-corrected ESP32 change_baud19200, then fresh
MAC check before returning to unchanged read-first/sector/full-readback helper.
No unsupported CLI flag, host-only baud change, strategy search or automatic retry.
Bounded16KiB RX/TX sync trace/settings capture boot/sync evidence; trace disabled
before bulk. Every identity failure stops before flash; sector writes still need
explicit operator authorization. Source-supported method, not hardware-verified yet.
4focused mock methodsPASS (5connector outcomes +actual ROM baud packet +entrypoint/
plan guards); previous8sector/observer mocks retained. No target build/flash/reset
or Bridge/STM access by Codex. Same783168/3e8efccb…candidate, NVS/boot/partition
preserved. Actual session03 absent until operator command. If PASS, observe must
name session03; do not use default01. No commit/push, hardware closeout pending,
VOICE limitations preserved and obstacle staysHOLD.

**22 December — Hand recalibration session01 PRE-FLASH connect ABORT; firmware/NVS unchanged by attempt.**
[Short continuation command](docs/testing/M10_HAND_RECALIBRATION_CONNECT_CONTINUE_VI.md).
Original8files inventoried/rehash preserved. ROM default_reset19200 sync failed with
head0x20 before MAC/stub/SPI/read/erase/write: write_may_have_occurred=false, no written
sectors, exit1. No cause inferred beyond failed ROM handshake; fuser free at preflight.
Do not mark candidate deployed or require rollback. Same verified783168/3e8efccb…
artifact/helper/manifest retained, no source/baud/config change. Operator Hand-only USB
power-cycle once with VM physicallyOFF, then fresh session hand_recalibration_20261222_02
using same automatic entry and read-first/only-differing-sector strategy; no BOOT/EN,
extra reset experiment, cable purchase, rebuild or Bridge/STM access. Stop on failure,
no automatic retry/rollback. Exact same-error pre-flash mock PASS (one connection,
no flash IO, repeated execution blocked). Future VM-OFF observer commands must name
session02 explicitly after identityPASS; default01 remains ABORT. No hardware by Codex,
commit/push; HAND recalibration hardware validation remains PENDING, obstacle HOLD.

**22 December — Recalibration Hand-only target BUILD PASS; operator deployment prepared, NOT EXECUTED.**
[Commands and concise VM-OFF actions](docs/testing/M10_HAND_RECALIBRATION_DEPLOY_VI.md).
One isolated jobs1 ESP-IDF5.4.1 Hand build:783168bytes, SHA256
3e8efccb416ac3da8e8026c6e5e3bb1d74bcc0ec48e949b843bdb2e8b0301ac9.
Exact compiled source map matches reviewed dirty Hand snapshot (not a new commit);
effective sdkconfig values match accepted HAND-final, partition bytes unchanged.
No C warning/error; retained BT Kconfig visible-if warning only. app partition free
265408bytes; static app_main frame752/stack3584, not measured high-water/WCET.
Previous accepted780592/56f487f3… retained as rollback; Bridge/STM not built/modified.
Candidate+rollback/config/source/tool manifests archived,169member stream-restore/hash
verified. No existing raw success/failure/ABORT altered; YMRL6R six raw files rehashed.
Reuses supported esptool4.13 ROM writer/no-compress19200 and stub readback, read-first
4096byte sector planning, explicit sector-count authorization, only mismatching-sector
writes and per-sector MD5, full app byte/SHA256 AND outside-region preservation before
Hand app reset. Preserve bootloader/partition/NVS/PHY/final tail/guard, no erase-all.
Historical recovery helpers/pins unchanged; new thin adapter handles new candidate size
and consolidated acceptance. No automatic retry, rollback or extra board operation.
8focused operator mock methods PASS (real SDK writer over fake devices; RAM/RX mocks),
including wrongMAC/shortread/writefail/overerase/collateral corruption, zero-write match,
rollback separation and no-newSTART/cross-phase baseline. No hardware result inferred.
Next operator sequence: Hand deploy identityPASS → VM-OFF old-ref/cal1 +fresh actual
VOICE MODE with PC Voice/UDP closed → outside-old-Neutral2short+hold3s →SUCCESS STORED →
newNeutral/release →stationary3short both ways →closeRX →Hand-only power-cycle →same new
NVS ref restored. Existing cumulative START compared by delta, no VM-OFF movement.
No commit/push or obstacle work. Practical VOICE and intermittent reliability limits retained.

**22 December — Approved HAND recalibration correction SOFTWARE-VERIFIED; Hand-only candidate, not built/deployed.**
[Implementation, limits, tests and minimal VM-OFF procedure](docs/testing/M10_HAND_RECALIBRATION_CORRECTION_VI.md).
Local reference_valid distinguishes restored reference from missing calibration; replacement
requires correlated central-confirmed VOICE MODE +matching Bridge/epoch +fresh output-off/raw
proof. Reserve HAND before first raw click edge, retain hold through cancel/release, no ENABLE
or direction during admitted prefix. First-ever safe path retained; failed candidate preserves
old reference; successful store/apply still requires release/new Neutral/fresh press. New
transition-only admission/failure/NVS logs. Triple Click timing, Backward13/Neutral12, ordinary
HAND latency/STOP, RF/protocol and all deadlines unchanged. Six Hand firmware files changed;
no Bridge/STM/Voice runtime changes in this task. Existing unrelated dirty changes preserved.
34 host executions PASS (includes sanitizer and8groups/812input checks);4Xtensa translation
units -fsyntax-only/-Werror PASS, no linked target artifact. Main-loop mailbox/peripherals and
NVS are simulated: actual replacement/power-cycle hardware remains PENDING. No flash/reset/
hardware execution by Codex, no local commit/push in this task.
Current RF lacks live ARM-token/encoder-stationary fields: actual MODE proves revocation/
stationary at admission; PC Voice/otherUDP producers must be CLOSED before that mode change,
VM physically disconnected throughout calibration. Do not claim RF marker alone or a cached
mode continuously proves no independent Voice authorization. Future firmware-enforced cross-
producer lock would need separate metadata/protocol review, not silently assumed here.
Retained mixed-method deployment acceptance/rollback file hashes and6YMRL6R raw files rechecked
PASS unchanged. Practical VOICE compatibility remains accepted; intermittent feedback-silence/
batching limitations retained. Next: review candidate, separately approved Hand-only build and
app deployment/full readback, one short VM-OFF replacement/NVS-restore check. HAND improvement
closeout/integration checkpoint still pending; obstacle stays HOLD. No repeated VOICE campaign.

**22 December — YMRL6R practical VOICE compatibility PASS; HAND recalibration replacement remains OPEN.**
[VOICE scoped closeout](docs/testing/M10_VOICE_YMRL6R_CLOSEOUT_VI.md): preserved6 raw files,
7actual accepted START (2STOPPED/2COMPLETED/3RUN_LIMIT),2HAND ARM-only MODE_WAIT refusals,
2fresh-speech/fresh-confirmation recoveries;507accepted feedback/rejection counters0,
max estimated accepted feedback age115.197ms, exit0/workers0. Two active STOPs correlate
with ASR Stop clips; final idle cleanup STOP separate. Smooth physical operation is
operator observation, not instrumented PWM/encoder/ground-angle acceptance. Prior
intermittent feedback silence, batching and startup limits remain unresolved.
[HAND recalibration proposal](docs/testing/M10_HAND_RECALIBRATION_PROPOSAL_VI.md): source does
NOT require old Neutral in manual click recognition. Raw/RF/freshness/!hand.moved and
output-off/candidate stability gates can deny; no Hand trace of latest failed attempt
establishes its precise predicate. Actual main-loop HOST characterization: stable
outside-old-Neutral permits PREVIEW/COMMIT/noSTART; pressing at old Neutral then tilting
during click1 produces central START1 before third-press reservation and calibration
denial. This is existing prefix-intent ambiguity, NOT fixed or a safety PASS.
Proposed replacement admission: central-confirmed stationary VOICE, PC Voice closed,
VM rút; Bridge/epoch-bound fresh eligibility, reserve whole calibration gesture BEFORE
click1, preserve STOP and require release/new Neutral/fresh press afterward. Keep safe
first-ever/no-reference path distinct from restored-but-not-ready. Workflow must be
reviewed before firmware implementation. Only focused native tests/docs changed;
no target build/deployment/hardware/deadline changes. HAND improvements/integration
checkpoint remain OPEN, obstacle deferred. Preserve all success/failure/ABORT evidence.
No push.

**22 December — Normal-operation recovery prepared; practical HAND/VOICE results pending.**
[Operator recovery and normal-app procedure](docs/testing/M10_NORMAL_OPERATION_RESTORE_VI.md). Latest priority supersedes the
previous no-continuation schedule: restore legitimate Bridge binding VM-OFF, practical
HAND/VOICE, focused reliability corrections if needed, then reviewed local checkpoint;
only afterward physical obstacle integration. No hardware operation by Codex.
Reuses deployed HAND-final acceptance (Hand/STM full byte+SHA256; Bridge approved
full-region ROM MD5+write verification+393216 exact readback bytes, not SHA256 readback).
Existing authority supports actual stationary MODE/released HAND source reconciliation
after Bridge boot ID changes. QUERY/STOP selectedVOICE alone is not binding proof.
Existing observer gains --binding-only: RAM HOTPLUG only, operator TripleClick toHAND
if needed; two progressing accepted released proofs/current epoch, output-off/fault0,
zero START delta. No serial/network/ARM/START/reset/reflash; no direct authority writes.
Actual current readiness remains UNMEASURED until operator runs it. Snapshot mode/proof
is not a captured correlated wire MODE_RESULT, and released VALID is not a Neutral
angle measurement. Retained calibration/NVS acceptance and fresh-press guards remain.
Powered HAND uses corrected existing observer; sustained >30s conditional on fixture/
motor/driver suitability. VOICE uses unchanged run_ready_device_mic.sh, actual idle
STOP VOICE ACK, network profile/runtime powersaveOFF, normal microphone and manual
confirmation. No fixed campaign engine. Stationary mode checks use explicit operator
STOP while cutoffOFF, never polling STOP during HAND motion. Genuine fault/UNCERTAIN/
unexpected BLOCKED ends powered work immediately, no retry/resume/deadline extension.
All historical ABORT/failures retained. Feedback silence/batching unresolved; F-01
hardware incomplete and independent CPU-hang watchdog deferred remain limitations.
No acceptance/checkpoint inferred from preparation. Commit only after actual practical
results reviewed. No firmware/Voice runtime edits, build/flash/push or sensor work.

**22 December — Non-HT hardware experiment ABORT reviewed; host restored, binding prerequisite missing.**
[Offline closeout and recovered packets](docs/testing/M10_VOICE_NO_HT_ABORT_REVIEW_VI.md). Original root49entries/nested31
rehash PASS, no raw changes; bothABORT preserved. Kernel20MHz(no HT) verified twice,
profile disabled/runtimeOFF during measurement. ARM received real CENTRAL_REJECTED/
VOICE/IDLE at19.818ms (kernel19.425), NOT timeout/active silence/incorrect TripleClick.
Reconstructed failing authority predicate: current Bridge bootc8631ce59b1f76ab differs
from old bound2e8a39ec43492535. Accepted93441/seq59/epoche4204157869925a3 unchanged;
query/STOP can expose actualVOICE without binding new Bridge. Generic wire reason
has no detailed subcode; r.bridge/rawUART OPEN not directly sampled. Existing guard
is legitimate; launcher equated selected mode with fresh binding after restart.
One rehashed cached nativeHOST characterization reproduces VOICE+STOP/ARM refusal
across changed fixture identity and actualMODE rebind; no build/physical reset/IO.
ZeroSTART/output; soleSTOP confirmed139.679ms. Six observer packets complete,5gaps:
34.531/40.852/144.994/0.482/0.754ms; q4..6 span79Bridge-ms but1.236host-ms.
Batching still occurs under non-HT;0.222s live data cannot establish mitigation
improvement or compare P95/frequency with full12s baseline. No expanded campaign.
Host disable_ht restored0 with reassociation, wireless profile unchanged; runtime
restoredON matching original ON (not currentlyOFF). No post-restore HT-width proof.
Setup recordedSTM UART+48/parse+1(LENGTH); no new errors within capture, nofault.
Step4 HAND gate NOT REACHED; RF callbacks+5 is not released-proof hardwarePASS.
No hardware commands, reset/retry, source/deadline changes,build/flash,commit/push
by Codex. VM staysOFF. No continuation prepared; preserve unresolved ACTIVE
reliability and require review before any further hardware or firmware action.

**22 December — Host-only non-HT experiment +one Bridge-only EN approved; operator command ready, NOT RUN.**
[Single command and physical actions](docs/testing/M10_VOICE_NO_HT_OPERATOR_VI.md). Glue reuses current host helper,
existing <=20s observer/RAM request-ACK/pcap recorder and retained baseline calculator.
No new observation engine, firmware change/build/flash/readback, serial, microphone,
START, Hand/STM reset or deadline edit. Restart Bridge EN BEFORE temporary override;
never unplug Bridge USB supplying STM32 logic. Operator explicitly authorizes actions.
Actual non-HT gate requires supplicant SignalPoll kernel width exactly20MHz(no HT)
and channel6, in addition to live disable_ht1/fresh association; ordinaryHT20 or low
rate alone cannot pass. NetworkManager wireless profile is read/checked, never modified;
profile disabled/runtimeOFF required. OneARM->STOP only in capture; no automaticMODE.
After capture, operator stationary TripleClick toHAND; two fresh released proofs,
advancing accepted/seq +correct epoch and output-off/zeroSTART; RF callbacks progress,
no new RF submission/UART error in measurement. This is not powered HAND acceptance.
Root closes/restores HT and original runtime powersave after bothPASS/FAIL, verifies
profile unchanged; restoration failure remains explicit ABORT/NOT_CONFIRMED. Actual
mode after endingHAND. No powered continuation: review effect before new approval.
22 focused methodsPASS (12host +10 exact-glue mocks), plus realGio ABI/variant checks
without D-Bus connection. Prior reviewed helper archived with exact originalSHA256;
raw evidence and accepted firmware/rollback inventories retained. Preparation only:
voice_vmoff_no_ht_20261222_01 has NOT been created/run. No commit or push.

**22 December — No-HT latency mitigation prepared HOST-FIRST; pending operator review.**
[Focused proposal, host rollback and VM-OFF comparison](docs/testing/M10_VOICE_NO_HT_PROPOSAL_VI.md). Verified retained
accepted artifact/source maps: safe_stop vbl_restrict terminal retention, soft UART
recovery preserving UDP socket while revoking authority, WIFI_PS_NONE +PC profile/
runtime-off checks, MODE_WAIT and unchanged feedback/authority guards remain present.
Bridge Voice/UDP/ESP-NOW source and SDK config equal old successful2a6da194; current
9885f881 changes RF metadata projection only. W4g3kf10/570feedback and dR885P9/
479feedback functional successes retained; no pcap/all receive timestamps there to
claim their max STATUS interarrival. Intermittent reliability is NOT resolved.
Host identified mt7921e/mac80211 PCI14c3:7961, NM1.54.3/supplicant2.11/kernel7.0.
Verified supported configuration route: temporary supplicant disable_ht=1 -> kernel
NL80211_ATTR_DISABLE_HT; NM band=bg is only frequency band, no invented htmode option.
Prepared small operator-only apply/restore helper, no NM profile/module/firmware edit.
10 focused fake-D-Bus/comparison tests +24 MODE_WAIT/retained-feedback/network tests
PASS; real Gio serialization checked without bus connection. Actual setter/radio
association/latency effect NOT EXECUTED/VERIFIED (operator sudo needed).
Comparative plan reuses retained20s ARM->STOP baseline and unchanged measurement
entry point, fresh directory, same pcap metrics incl gap/batching frequency and
rollback host override. OBS1 is once/boot and baseline consumed it: require next
normal boot or separately approved Bridge-only restart; never automatic reset or
re-arm. No new hardware campaign run. Bridge SoftAP-only b/g remains a one-API
fallback proposal, NOT applied/built/flashed. Hand/STM/PC runtime/deadlines and
all original raw verdicts/rollback artifacts unchanged; no commit or push.

**22 December — Approved single VM-OFF measurement reviewed; downstream latency/batching observed.**
[Offline packet/counter/source review](docs/testing/M10_VOICE_VM_OFF_BOUNDARY_REVIEW_VI.md). Raw31file inventory rehashed PASS;
328packets/295observer q1..295 complete, no reorder/loss observed in that mirror.
One ARM->STOP only, starts unchanged/output-off ending. Original measurement COMPLETE
and actual recorder exit124/intentional signal provenance retained unchanged.
Max host ingress gap215.349ms at q119->120 versus Bridge/UART40ms: differential
delay +175.349ms, NOT absolute one-way latency. q120..124 span160ms in Bridge but
share one host pcap timestamp. Ten host gaps>=148ms. Bridge loop max12ms/RF call2ms
unchanged; UART RX38..42ms in this window, no new UART/parser/UDP send error. STM
STATUSdone+300, BridgeRX+294 have unsynchronized counter windows, not six lost frames.
Historical Bridge line errors206/max STATUSgap1512ms remain, ACTIVE untested; entire
UART path NOT ruled out. Strongest supported boundary: Bridge software snapshot/send
path -> host kernel ingress, unable to split Wi-Fi queues/air versus NIC/driver.
Observer Python receive at q120 adds~0.152ms; no ASR/motor power in this measurement.
No new mode/epoch/context event accompanies largest gap; reset+2 is STOP context
cleanup, not MCU reset. Existing source/config hashes match accepted Bridge build.
No concrete application logic defect established; no runtime/deadline edit or new
hardware campaign. Optional review-only mitigation: SoftAP-only11b/g to remove HT
aggregation; hypothesis, NOT implemented/verified/root-cause claim. No build,flash,
reset,hardware execution,commit or push. Stop this diagnostic investigation here;
intermittent ACTIVE reliability and all historical limitations remain OPEN.

**22 December — One approved VM-OFF ARM→STOP measurement prepared; NOT RUN.**
[Single operator command and limits](docs/testing/M10_VOICE_VM_OFF_BOUNDARY_ONCE_VI.md).
Reuses accepted Hand780592/Bridge816880/STM39316; Bridge acceptance remains approved
write +independent full-region ROM MD5 +393216-byte partial exact readback, NOT full
SHA256 device readback. Exact retained ELF/map fixes diagnostic RAM layout at
0x2000000c/112bytes. File-only acceptance/layout checks PASS; 12 focused exact-entry
mock tests PASS, including timeout,20s expiry, malformed reply,epoch change,unsafe
outputs/START/fault/error guards, recorder exit124 and pcap timing classification.
Operator-only <=20s observation: immediate pcap8765/8766 +two current RAM snapshots,
one OBS1, one ARM then one STOP; no START/KEEP/MODE/CLOSE,mic,serial,reset or build.
Retain actual epoch changes after STOP; no fixed-epoch assumption or deadline change.
All historical raw results/deployment receipts/rollback unchanged. No hardware access,
commit or push. Session voice_vmoff_boundary_20261222_01 has NOT been created/run.
Only generic STATUS/ARM/STOP paths can be observed; ACTIVE publisher,KEEP,motor/EMI
remain unverified. If observer unavailable or no useful boundary, preserve result and
STOP investigation here; no automatic retry/reset or expanded diagnostic campaign.
VOICE reliability remains OPEN; do not infer a feedback fix from idle PASS.

**22 December — Post-HAND-final VOICE review: ARM timeout separated; active reliability still OPEN.**
[Three-session/source comparison](docs/testing/M10_VOICE_POST_HAND_FINAL_REVIEW_VI.md).
9V9oMf and KhQm4F: one START accepted each, physical wheels operator-observed;
feedbackaccepted8/19, discard counters0, receipt gaps149.999/150.554ms exceed
unchanged148ms guard (~413/~858ms after START ACK). PNLyMW times out ARM request1
at150ms: NO START sent, no KEEP, not an ambiguous transmitted START. KhQm4F first
two VM-OFF pending commands canceled via STOP with no ARM/START, RTT143.180/79.938ms;
non-actuating latency already near budget. All3 later STOP/VOICE IDLE, actualexit2
and raw events preserved; no synthetic ABORT.json. 18 rawfiles inventoried.
Compared actual old/new candidate source/build maps and SDK configs: Bridge SDK/
Voice/UDP/ESP-NOW unchanged; RF metadata projection changed; Hand manual/NVS only
explicit gestures; STM continuous predicate HAND F/B only, VOICE4s stays finite.
No proven operational source defect or unique per-hop/electrical cause. Older
OaBNA3 had same failure before update; new timing regression cannot be excluded by
source equality. No inference overlap in failing gaps, no four-thread ASR tuning.
Only PC diagnostic reporting corrected: pending ARM/no START now says ARM not
confirmed; authority remains uncertain, BLOCKED/STOP/retirement/no-replay unchanged.
15 focused PC tests PASS (retained3sessions, prior failure and MODE_WAIT safety).
12 historical native receipts for26 earlier executions rehashed, not new native
build/execution. This is NOT an operational feedback fix. Firmware/artifacts/
deadlines/rollback untouched, no hardware or push/commit.
Next PROPOSAL/pending operator approval: one<=20s VM-OFF per-hop OBS+pcap8765/8766,
one explicit ARM->STOP, NO START/mic/serial/reset; current STM diagnostic snapshots.
No more ordinary powered reproduction trials. Idle PASS cannot close ACTIVE-only
publisher/KEEP/electrical behavior. Keep prior accepted functional scopes and
IWDG/obstacle0/ground/thermal/reliability limitations; do not speculate rollback.

**22 December — Powered review: HAND observer defect corrected; VOICE feedback limitation recurred.**
[Focused review and one normal-app procedure](docs/testing/M10_HAND_FINAL_POWERED_REVIEW_VI.md).
HAND s0erumvj:53 frozen pairs, offending tick3100250/ACK55 decoded from raw CLI;
Forward target+30/+30RPM, authorized/STBY/PI/permit valid, fault0, source RX7ms/
beacon28ms, physical movement operator-observed. Host wrongly required released0:
companion publishes r.released, a retained release/rearm latch required1 for active,
not physical button state. Packet flags7 =VALID|ENABLE|PRESS; current control/command
match. Only passive observer corrected (latch1+flags7), firmware/deadlines untouched.
9focused tests PASS, including exact raw/frozen replay and negative current-input
cases. Original ABORT unchanged, old producer source frozen. Two actual STARTs:
first31ms Hand-origin STOP before later proof expiry; exact first trigger unresolved.
Second ACTIVE sampled89ms after START; no final off-tail or35s proof. No new all4
powered-direction, release-latency, Backward13 or sustained acceptance claimed.
VOICE9V9oMf: one Forward ACCEPTED/physical actuation; eight KEEP sends53.127–53.843ms,
feedbackaccepted8/discards0, last-feedback gap149.999ms trips unchanged148ms guard
~413ms after START ACK. Same symptom as OaBNA3, no per-hop root cause established.
PowersaveOFF; Forward ASR correct, Stop speech began~48ms after ACK but ASR finished
AFTER UNCERTAIN, so active spoken STOP not closed. Stop inference did not overlap
failing gap. Later STOP ACK/VOICE IDLE and normal worker exit do not cancel exit2/
BLOCKED. Retain raw failure, no synthetic ABORT.json for normal app (none existed).
15raw files rehashed/preserved. No Voice source/timing or firmware/build/flash/reset/
readback/hardware/commit/push action. VMoff review only. One optional short secured
unloaded-wheel VOICE Forward→spoken STOP via existing normal wrapper, no observer/
serial/SWD overlap, no retry/resume. If abnormal, physical cutoff and end that trial.
VM-OFF/NVS/stationary-switching PASS and earlier scopes remain valid; reliability,
firstHandSTOP, obstacle0/IWDG/ground/thermal limitations remain explicit.

**22 December — HAND final VM-OFF scoped hardware PASS; powered validation prepared.**
[Closeout](docs/testing/M10_HAND_FINAL_VM_OFF_CLOSEOUT_VI.md): initial tick969350/final1618490
raw snapshots decode exactly; output-off/stationary/fault0/START0 throughout cumulative
counters. Manual calibration second PREVIEW succeeds at Hand28710ms (first failure
retained), NVS committed; operator Hand power-cycle then NVS RESTORED, unchanged
refP−1.2/refR−3.0, cal1/no boot calibration. Four actual central-correlated mode
results HAND→VOICE→HAND→VOICE→HAND, matching gesture/attempt. Three RX closures keep
actualexit130/INTENTIONAL_OPERATOR_CLOSURE; raw equals timestamped chunks. RX
rruf_mmm unreadable/inconclusive remains preserved; no false RX PASS. 29 rawfiles
inventoried. Short-click PREVIEW FAILED messages and all historical ABORTs retained.
Endpoint deltas icr_stops+75/comm_soft+59/resyncs+62, no new hard/UART/parser/overflow;
no continuous RAM trace attributes each idle incident. No communication reliability
PASS or root-cause claim. Fresh source admission still required before powered work.
[One-terminal powered procedure](docs/testing/M10_HAND_FINAL_POWERED_FUNCTIONAL_VI.md): HAND4
short directions/release STOP, conditional sustainedF/B35s same START, stationary
mode ACKs, then existing normal VOICE one manual-confirmed Forward/spoken STOP.
Small passive HandRX/RAM observer (no control commands/flash readback/reset) records
actual roll/state, generation/counters/proof/PI/Monitor; no fixed campaign state
machine or auto restart. Close observer before Whisper. 7 focused tests/mock entry
checks PASS, not powered hardware PASS. Backward13°/Neutral12° compiled policy;
console/filter/dwell observations are not exact mechanical threshold metrology.
Three accepted application identities/Bridge revised MD5 method unchanged. No
Codexhardware/firmware/build/flash/reset/readback/commit/push. Powered candidate,
>30s endurance/thermal, ground90° remain pending; Voice intermittent feedback/
startup/XSTOP limitations and obstacle0/IWDG deferred scope remain explicit.

**21 December — Final HAND deployments ACCEPTED; consolidated VM-OFF admission ready.**
Hand sector recovery: full780592B byte/SHA256 PASS. Bridge: explicitly approved
full816880B ROM MD5 `7aa443c4158b568cdeb03ef360ccc419` +write verification +393216B
exact retained readback; NOT full byte/SHA256 readback. STM32 session07: exact UID,
write/verify and full39316B byte/SHA256 PASS, all CLI exits0; no new ESP action.
[Current commands and acceptance](docs/testing/M10_HAND_FINAL_ACCEPTED_VM_OFF_VI.md): default idle/listen now use a separate
hand_final_vmoff_20261221_01 functional area, not the original ABORT deployment.
Immutable reviewed record/inventory protects251 historical files; original ABORTs
and rollback archive11285270B/SHA d81d4748…ade952 remain intact. Frozen338e9b89…
producer preserved; no historical repinning or fabricated Bridge readback status.
7 focused file-only/mock tests PASS; output/state/fault/zero-START/stationary guards
unchanged. No Codex hardware/build/flash/reset/readback/commit/push. Calibration,
NVS commit and stationary Triple Click functional checks are PREPARED, not hardware
PASS. Per current no-reset constraint, restore of the newly saved reference across
power loss remains PENDING a later operator-authorized Hand startup. No NVS erase.
Next: short VM-OFF checks, evidence review, then separate powered approval. Voice
reliability limitations, obstacle0 and deferred watchdog scope remain unchanged.
Earlier deployment/recovery instructions below are historical where superseded.

**21December — Hand/Bridge acceptance retained; STM32-only continuation07 PREPARED.**
ActualCubeProgrammer2.23 error: Serialnumbernotfound/wrongparameterSN, beforetargetUID
orflashwrite. One-r32command/exit1/0.105s; statewrite_mayfalse. STM flash unchanged.
[One STM-only command](docs/testing/M10_HAND_FINAL_STM32_ONLY_VI.md): close debugger/replugonlyST-LinkUSB, keep targetlogic
power fromBridge and no extra targetpower. CLI-STLink-only enumeration/uniqueSN
before UID, then unchangedHOTPLUG4MHz/exactUID/appwrite/full39316B byte/SHA readback.
No index/SNbypass, no ESP APIs or repeatedBridgeMD5/readback. Handfullidentity and
approvedBridgeMD5+partialreadback accepted; still no fullBridgeSHAreadback claim.
6focused host/mock tests PASS. Source06/ABORT20files preserved; no Codexhardware,
firmwareedit/build/commit/push. VMoff; actualsession07 notrun.

**21December — Stop Bridge bulk-read campaign; independent deviceMD5 acceptance PROPOSED/pending approval.**
Source05 retains393216exactreadbytes;423664unread/next0x70000; originaltransportABORT
preserved. LocalcandidateSHA9885f881… andMD5 7aa443c4158b568cdeb03ef360ccc419 checked.
[ROM-only MD5 +explicit approval before STM32](docs/testing/M10_HAND_FINAL_MD5_ACCEPTANCE_PROPOSAL_VI.md): opcode13,address10000,size816880,
noStub/bulkread/Bridgeerase/write orHandIO. InstalledSDK4.13 ROM/stub supportverified.
Method proposes writePASS+newfullregiondeviceMD5+retainedpartialbytes, NOT fullbyte/
SHA256readbackPASS. No methodapproval inferred from this preparation task.
6focused mocktests PASS; matchingMD5 alone cannot startSTM. Exactoperatorapproval
phrase required, then existingSTMfullreadback; pendingreview exit2/noSTM accurately
classified. Legacyfullreadbackadmissionguard unchanged, session06usesdistinctstatus.
No Codexhardware/build/firmwareedit/commit/push, VMoff. DeviceMD5 stillnotmeasured.

**21December — Bridge04 partial readback preserved; resumable16KiB continuation05 PREPARED.**
Five65536B regions independently byte/SHAverified (327680B), next0x60000. Region6
transportshort16, no actualflashmismatch/fullBridgePASS; originalABORT stays.
[One manual resume command](docs/testing/M10_HAND_FINAL_BRIDGE_RESUME_VI.md). No reread of five verifiedhardware regions;
validate producer/candidate/device/provenance/filebytes before reuse. New16KiBregions
persist via fsync+atomicjournal perPASS; parentchain validated for future resumes.
NativeSDK parser short16 failclosed/terminalMD5 accepted tested; rawframecause unknown,
no parser/timeout/firmware changes.7focused tests PASS including interruption/resume
at0x68000. Handretained/noHandIO, Bridgeonlyread; STM only after completebyte/SHA PASS.
No Codexhardware/build/commit/push, VMoff. Actualsession05 notrun. Earlierfullreread
instructions superseded; allhistoricalABORT/artifacts preserved.

**21December — Bridge03 write/hash PASS, independent readback ABORT; read-only continuation04 PREPARED.**
Manualentry/MAC/stub and816880bytewrite100%/built-inhashPASS retained. Readstream
38400 shortframe0x10 vs0x1000 at~25%, no independentfullidentity; STM notstarted.
[One manual readback-only Bridge→STM command](docs/testing/M10_HAND_FINAL_BRIDGE_READBACK_VI.md).
19200,13supportedSDKregions<=64KiB, noBridgeerase/write/retry. Wholebytes/SHA PASS
beforeappreset/STMdeploy; mismatchregionreport stops before any recoverywrite.
HandsectorPASS retained/noHandIO; artifacts/rollbacks/ABORTs unchanged.7focused
mock methods PASS. No Codexhardware/build/firmwareedit/commit/push. VMoff; actual
continuation04 notrun. EarlierBridgewritecontinuation commands superseded; do not reflash.

**21December — Bridge01/02 pre-write ABORT preserved; manual continuation03 ready.**
Both failed before MAC/stub/erase/write; STM32 not programmed. Hand identity retained.
Use existing manual BOOT/EN branch with explicit freshsession03; no helper/firmware
change or auto-reset experiment. Existing manual adapter test +exact assembled argv
mock PASS, no Hand IO. All29Bridgefailedfiles preserved. No Codex hardware/build/push.
Current command and button timing: [runbook](docs/testing/M10_HAND_FINAL_CONTINUATION_VI.md).

**21December — Bridge continuation01 ABORT before ROM sync; fresh continuation02 PREPARED.**
Actualreceipt ROM_CONNECT_ONCE/write_may_have_occurredfalse/noMAC/stub/erase/write;
Bridgeby-path0:2 resolvedttyUSB0/fuser1. STM32 onlypreflight, no programming.
Original14files/ABORT retained; HandsectoridentityPASS unchanged/no newHandIO.
[Shortest session02 command +optional manualBOOT/EN](docs/testing/M10_HAND_FINAL_CONTINUATION_VI.md).
One installed-SDK ClassicReset then no_reset sync, attempts1; defaultUnixTight had
failed, rootcause NOT established. Manual selected before run only if accessible;
port opened before operatorBOOT/EN, then no-reset sync, no automaticfallback.
Same Bridge38400 artifact/fullreadback and STM32 procedure, no Handrecoverymethod
applied.5focused host/mock tests PASS. No Codex hardware/build/firmwareedit/commit/
push. Existingrollbacks/evidence kept; VMoff. Actualsession02 notrun. Earlier
session01 continuationinstructions superseded; do not delete markers/retry it.

**21December — Hand final sector deployment IDENTITY PASS; Bridge/STM continuation READY.**
Actualsource `hand_final_sector_recover_20261221_01` exit0/noABORT;155matchingkept,
36repaired0xAB000..CE000/ROMMD5PASS. Full780592byte/56f487f3… candidate identity
and boot/partition/NVS/tail/neighbors before-after preservation independentlychecked.
Handfunctionalcal/NVS/switching verification stillpending; no claim transportrootcausefixed.
[One continuation command +existing VM-OFF calibration/persistence](docs/testing/M10_HAND_FINAL_CONTINUATION_VI.md).
Existinglauncher minimally accepts actualsectorreceipt, reuses current Bridge816880/
9885f881… andSTM39316/98503027…; onlyBridge/STM IO, retainedHandreceipt/fullfilecopy,
no newHandreadback/reset/write. Fullidentity bothremainingboards required beforeVMOFF.
5focused host/mock tests PASS including exactBridge→STM flow/noHandIO andabortpaths.
89Handsuccessfiles inventoried, all3ABORT/32historicalfiles/checkpoints/rollback kept.
No Codex hardware/build/firmwareedit/commit/push. VMoff; actualcontinuation notrun.
Earlier HandINCOMPLETE/recoverypending statements below superseded by thisactualidentityPASS.

**21December — third Hand write ABORT; read-first sector recovery PREPARED, hardware pending approval.**
ROM19200 uncompressed failedseq621/0107 at0xAB400; displayed81% is NOT verifiedprefix.
All3attempts/32files preserved with originalABORTs; Handapp INCOMPLETE, Bridge/STM
notprogrammed. [Current single-command partial recovery](docs/testing/M10_HAND_FINAL_SECTOR_RECOVERY_VI.md).
Readactualflashfirst, compare191aligned4KiB sectors; onlydifferentsectors written
withsupportedESP32ROM1KiB/no-compress; final2352app+1744tail preserved fromread.
Fullreadbefore/after also protects boot/partition/NVS and all neighboring bytes.
No fullrewritefallback ifall191differ, no writesonmissingread, no automaticretry.
10focused installed-SDK-over-fake-device tests PASS. Actualsectorcounts UNKNOWN;
no hardware/build/firmwareedit/reset/readback/commit/push byCodex. Allartifact/
rollback/checkpoint hashes retained. VMoff; Bridge/STM blocked untilrealHandPASS.
Earlierfullrewritecommands below superseded; do not rerun failedsessions.

**21December — both Hand flash attempts ABORT; ROM/uncompressed recovery PREPARED, not approved/run.**
38400 SLIP0xFF at9%;19200 stubC100 compressedseq11 at38%; neitherMD5/fullreadbackPASS.
Handapp INCOMPLETE, Bridge/STM untouched. Both22historicalfiles hashed/preserved.
No proven USBreset, competingwriter, power or decompressor rootcause; receiptslack
kernelUSB/powertrace, ownershippassed only atpreflight. Firmware runtime not exercised.
[One current-cable ROM/no-compress recovery command](docs/testing/M10_HAND_FINAL_ROM_RECOVERY_VI.md):
19200 unchanged, supported ESP32ROM1KiB write instead of stub16KiB/compression;
RAMstub only after provenROMMD5 for full780592B readback, appreset only afterSHA PASS.
ActualMAC/by-path/chip/revision checked, oneattempt, no wholeerase/boot/partition/NVS.
7focused native-SDK-over-fake-device testmethods PASS, including missingMD5failclosed.
No hardware operations, firmware source edits/builds/commit/push. VM physicallyoff;
Bridge/STM continuation blocked until actual HandidentityPASS+review. Earlier recovery
commands/assumptions below historical where superseded; do not rerun failed sessions.

**21December — Hand final deployment ABORT; Hand application INCOMPLETE, recovery pending operator approval.**
Original `hand_final_deploy_20261221_01` preserved unchanged: correct HandMAC,
38400 ROM/stub/write; SLIP0xFF at9%, no MD5/fullreadback PASS or appreset request.
Only Handapp erase/write scope0x10000–0xCEFFF; Bridge/STM onlyUSBpreflight, notprogrammed.
Do not assume Handapp bootable. No proven unique physical cause or firmware defect.
[Hand-only19200 recovery, then Bridge/STM without reflashing Hand](docs/testing/M10_HAND_FINAL_RECOVERY_VI.md).
Same780592/56f487f3… candidate; freshROM/MAC, app-only write, fullbyte/SHAreadback,
boot/partition/NVS kept. Bootloader-only25s/1200s transfer budgets, no runtime deadline
change. Continuation requires retained actual Hand identity before Bridge/STM IO.
7focused host/mock tests PASS including installed SDK/API configs, actual serial
adapter settings using fakes, failure/no-retry/provenance and assembled continuation.
No Codex hardware, firmware edit/build/reset/readback/commit/push. Existing checkpoints,
archives and all ABORT evidence retained. Powered remains blocked pendingVMOFF+approval.
Earlier preparation/not-deployed descriptions below are historical where superseded.

**21December — final HAND deployment preparation READY FOR REVIEW, execution NOT approved/not run.**
[App-only combined command and numbered VM-OFF procedure](docs/testing/M10_HAND_FINAL_HW_RUNBOOK_VI.md).
All3candidate sizes/SHA +retainedrollback/archive verified without rebuilding.
New operator adapter reuses successful38400/8N1 ROM/stub +supported fullread_flash,
MAC/by-path +uniqueSTLinkSN/MCUsiliconUID before writes; only app0x10000/0x08000000,
boot/partition/NVS retained, no retry/auto rollback.10exact-entrypoint mock methods
PASS, including failures, partialread, selectedrollback, RXclosure and zeroSTART gate.
ActualUSB/ownership/device presence not accessed; only checked when operator executes.
VMOFF helpers: plainHandRX/noUARTcommands, frozenRAM snapshot/profile2 outputoff +
encoderstationary200ms +starts/icr_starts0, no MODE/ARM/START/K0/reset/readbackrepeat.
RFmarker alone not physicalstationary proof; operator VMdisconnect/stillness required.
First2clicks remain ordinarydeadman: fixed pose required; thirdreserved/NVS/modewait
cannot fallthrough movement. Existing3f5c927a/ee76e7f8/68f9a974 unchanged. No hardware,
firmware edit/build/flash/reset/readback, push or new deployment session. Powered
bench only after VM-OFFreview +separateapproval. SOURCE candidate still NOTDEPLOYED.

**21December — final HAND candidate IMPLEMENTED / HOST-TESTED / BUILT, NOT DEPLOYED.**
[Implementation/build/pins](docs/testing/M10_HAND_FINAL_IMPLEMENTATION_VI.md), [short approval-gated hardware plan](docs/testing/M10_HAND_FINAL_HW_RUNBOOK_VI.md).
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
[Evidence closeout](docs/testing/M10_VOICE_MODE_WAIT_CLOSEOUT_VI.md), [HAND implementation dependencies](docs/testing/M10_HAND_IMPROVEMENTS_IMPLEMENTATION_PLAN_VI.md).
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
[Implementation, short normal-app procedure and next HAND phases](docs/testing/M10_VOICE_MODE_WAIT_VI.md).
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
[Evidence/limits and comparison](docs/testing/M10_VOICE_NORMAL_TEN_CLOSEOUT_VI.md), [PC-only UX proposal, not implemented](docs/testing/M10_VOICE_MODE_MISMATCH_UX_PROPOSAL_VI.md).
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
[Exact late STOP ACK and minimal normal-operation procedure](docs/testing/M10_VOICE_NORMAL_OPERATION_VI.md).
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
[One-command operator instructions](docs/testing/M10_VOICE_PRACTICAL_STABILITY_VI.md).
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
[Correlated success and limits](docs/testing/M10_VOICE_CONTINUATION_CLOSEOUT_VI.md), [local checkpoint/restore](docs/testing/M10_VOICE_OPERATIONAL_CHECKPOINT_VI.md).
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
[One-command procedure and trace observability limits](docs/testing/M10_VOICE_OPERATIONAL_CONTINUATION_VI.md).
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
[Exact RPC timeline, host corrections and verification-only proposal](docs/testing/M10_VOICE_OPERATIONAL_ABORT_REVIEW_VI.md).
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
[One-command operator procedure](docs/testing/M10_VOICE_OPERATIONAL_ONCE_RUNBOOK_VI.md).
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
[Confirmed defects, corrections, tests and shortestnextstep](docs/testing/M10_VOICE_OPERATIONAL_CORRECTION_VI.md).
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
[15min review and shortest decision](docs/testing/M10_VOICE_ACTIVE_ARM_FAILURE_REVIEW_VI.md).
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
[Single-terminal procedure and authority semantics](docs/testing/M10_VOICE_ACTIVE_FIRST_STOP_RUNBOOK_VI.md).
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
[Timeline, salvaged metrics and minimal next step](docs/testing/M10_VOICE_DIAG_EPOCH_PARTIAL_CLOSEOUT_VI.md).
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
[Exact predicates and observation-only command](docs/testing/M10_VOICE_DIAG_READY_REVIEW_VI.md).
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
[One-command STM32+30s observation](docs/testing/M10_VOICE_DIAG_STM_RESUME_VI.md).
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
[Exact failed footprint and one-command recovery](docs/testing/M10_VOICE_DIAG_BRIDGE_RECOVERY_VI.md).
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
[One-terminal procedure](docs/testing/M10_VOICE_PATH_DIAG_ONCE_VI.md).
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
[Candidate, actual scope and limitations](docs/testing/M10_VOICE_PATH_DIAG_CANDIDATE_VI.md), [future operator deployment/rollback](docs/testing/M10_VOICE_PATH_DIAG_DEPLOY_VI.md).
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
[Focused per-hop review](docs/testing/M10_VOICE_PER_HOP_REVIEW_VI.md), [non-actuating diagnostic design](docs/testing/M10_VOICE_PER_HOP_DIAGNOSTIC_DESIGN_VI.md).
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
[Packet/evidence closeout](docs/testing/M10_VOICE_POWERED_FORWARD_SPOKEN_STOP_CLOSEOUT_VI.md). Session `voice_feedback_once_20261220_03` completed;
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
[Evidence, actual host fixes and minimal next step](docs/testing/M10_VOICE_TRANSITION_STABILITY_REVIEW_VI.md).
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
[Current investigation and one focused next step](docs/testing/M10_VOICE_ACTIVE_FEEDBACK_REVIEW_VI.md).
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
[One-terminal Vietnamese instructions](docs/testing/M10_VOICE_FEEDBACK_ONCE_RUNBOOK_VI.md). Session `voice_feedback_once_20261220_01`;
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
[Exact review/next-test proposal](docs/testing/M10_VOICE_POWERED_FEEDBACK_SILENCE_REVIEW_VI.md).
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
[Raw review/closeout](docs/testing/M10_VOICE_MIC_HARDWARE_CLOSEOUT_VI.md):XUj0uO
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
[One powered Forward→spoken Stop proposal](docs/testing/M10_VOICE_POWERED_FORWARD_ONCE_VI.md)
is prepared for separate operator powered approval, wheels raised/riderless/cutoff,
one manual confirmation, same standalone app and all deadlines. No firmware or
runtime changes/build/flash/readback/hardware execution. Keep VM disconnected until
approved powered step. No new commit yet: after supported actual powered result
and offline review, local checkpoint THEN Phases2–5. No Hand/STM32 changes now.

**20December — Final Functional Improvements Phase1: measured PC Voice4-thread candidate.**
[Diagnosis/correction/tests/operator procedure](docs/testing/M10_VOICE_LATENCY_CORRECTION_VI.md).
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

**20December — assembled ground prototype: operator-observed HAND and stationary switching work.**
Operator confirms ground HAND Forward/Backward/Left/Right, stationary HAND→VOICE
and VOICE→HAND Triple Click, and PC receipt of actual central VOICE/STOPPED/IDLE ACK.
These are operator-observed functional results, not a new instrumented ground
acceptance, measured90° accuracy, STOP latency or communication-reliability verdict.
Voice STOP was recognized; movement speech failed, with repeated recognition timeout/
unhealthy-worker reports. Ground VOICE movement remains unverified/unreliable.
[Physical checkpoint](docs/testing/M10_PHYSICAL_PROTOTYPE_CHECKPOINT_VI.md).
All historical ABORTs, including assembled powered-idle Bridge-source STOP, remain
unchanged and their causes/limitations are not retroactively resolved. Current
Hand diagnostic/RF5 Bridge/F-01 STM32 OBSTACLE0/PC Voice V3 unchanged; no rebuild,
flash, reset or Codex hardware action. New source proposals (ASR diagnosis, retained
Neutral/NVS/calibration gesture, four-click mode, angle adjustments, HAND cap)
are REVIEW ONLY, pending final design/parameters approval. No implementation.
Local checkpoint follows existing retention: indexed restore-verified raw archive,
originals kept, concise docs/helpers/metadata selectively committed. No push.

**20December — assembled HAND attempt ABORT before Forward: actual Bridge-source STOP.**
[Offline review](docs/testing/M10_ASSEMBLED_HAND_IDLE_ABORT_REVIEW_VI.md):83 inventory entries,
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
[Input recovery closeout](docs/testing/M10_HAND_INPUT_RECOVERY_CLOSEOUT_VI.md):26 original hashes,
two raw snapshot/companion pairs and7 CLI receipts verified. Central READY/HAND,
accepted0→372, RX age6ms/proof36ms, released VALID and outputs off; zero START.
Calibration inferred through deployed gate, not direct cal1 log; physical Neutral
operator-reported, not inferred solely from released packet. USB off9.024s; Bridge
epoch unchanged/STM tick continuous. resync+1, no new soft/hard/UART/parser errors;
historical UART51/parser1 retained. Not an active loss/reconnect or motor PASS.
[One assembled Forward→deadman-release proposal](docs/testing/M10_ASSEMBLED_HAND_FORWARD_RELEASE_VI.md)
prepared,6 focused mock checks PASS, no hardware execution. Direct2S VM and secured
raised wheels/reachable cutoff confirmed; TB VCC, idle STBY and VM-feed voltage/
polarity still unmeasured: review before connecting VM. Same USB-only logic, LM OUT+
routed away. RF5/Voice V3 unchanged; no build/flash/reset/serial reopen. Current
RF5 active loss and XSTOP limitation remain before ground; F-01/watchdog/obstacle
stay deferred. No new ground authorization or repeat direction/Triple/Held-source.
Older pending-recovery entries below describe the pre-recovery state.

**20December — operator replaces inaccessible Hand EN with one USB power-cycle.**
[One-command USB procedure](docs/testing/M10_HAND_USB_POWERCYCLE_VI.md) observes Hand by-path disappearance, waits5s,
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
[Review / one proposed Hand-only stationary restart](docs/testing/M10_HAND_CALIBRATION_LATCH_REVIEW_VI.md). No cause assigned to
startup motion versus transient sensor/power anomaly; no firmware/threshold change.
6small new cue/classifier checks PASS; actual restart/calibration/proof recovery
pending operator, VM off. No Bridge/STM32 reset, START, mode, build/flash or F-01.

**20December — input observer stopped prematurely on parser limit; ordinary debug replaces serial gating.**
Failed capture preserved:16442bytes/no CRLF/8-value alphabet, stopped at0.185s.
Not a normal partial ASCII line; buffered burst, sustained live corruption unknown.
No Hand COMMAND root cause established. [One10s ordinary observation](docs/testing/M10_HAND_ORDINARY_DEBUG_VI.md)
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
[Source trace / one15s input observation](docs/testing/M10_ASSEMBLED_HAND_INPUT_TRACE_VI.md) reads Hand calibration/MPU/button/
RF_HOLD plus central before/after; no Bridge console/MODE/START/K0/reset/flash.
5 focused fake-IO checks PASS; actual input capture pending. No root-cause/firmware
fix claim, no resumed F-01/serial/direction campaign or powered admission.

**20December — assembled prototype HAND nonrotation: current-boot diagnosis prepared.**
Operator reports Bridge USB powers STM32 via5V/GND (no separate STM32 USB), Hand
independent USB, power bank and LM2596 OUT+ disconnected from logic rail, VM off.
Actual blocker not yet established. Exact retained compiled sources default central
and Bridge to HAND; serial MODE/PC not required after a genuine boot. Existing mode
or latched fault may differ now. [One current-state command](docs/testing/M10_ASSEMBLED_HAND_FIRST_BLOCKER_VI.md) uses existing
HOTPLUG paired snapshot reader only; no serial/MODE/START/K0/reset/flash/readback.
Seven retained image identities verified offline;4 targeted fake-SWD checks PASS.
No actual device access, new motion acceptance or ground approval. Earlier migration
wiring remains a proposal until measured/confirmed; current debug supply is USB.

**19December — B assembly consolidated at operator request.**
One complete wiring table and three essential check groups replace per-wire gates:
unpowered net/input/cutoff verification, isolated buck5V check with VM lead free,
then logic-only loaded rails/STBY. Actual STM32/Bridge5V input compatibility remains
unverified; keep those5V connectors free until resolved and no USB parallel supply.
No physical completion, VM connection or ground approval claimed. [Current table](docs/hardware/M10_POWER_MIGRATION_A_TO_B.md).

**19December — operator confirms12V motors and authorizes stepwise B rewiring.**
Both GA12-N20 rated12V, Li-ion2S7.4V2000mAh, LM2596 set5V, fuse3A. This supersedes
current-use6V assumptions; old supplier6V current/speed specs are historical and
not transferable. First instructed step only isolates power and removes buck OUT+
from motor-cutoff input; no completion/VM or external-board connection claimed.
[Current physical step](docs/hardware/M10_POWER_MIGRATION_A_TO_B.md). Actual board
input/USB isolation and12V-winding current/thermal readiness remain unverified.
Firmware/encoder/GPIO unchanged; no build/flash/reset/device access or ground approval.

**19December — configuration A confirmed; configuration B requested, compatibility review pending physical identities.**
A remains battery→3Afuse→LM2596→motor cutoff→TB VM; STM32/Bridge USB laptop.
Requested B moves motor to direct pack, reuses LM2596 for regulated STM32/Bridge
logic, keeps Hand independent. No rewiring/energization claimed. Existing HS2408V
motor6V reference plus supplier3–12V operating verified; full2S8.4V conditional on
actual4.2V/cell pack/charger. TB VM operating compatible in principle, not module
current/thermal PASS. Actual STM32/Bridge input/USB isolation still unknown; no
external+USB parallel connection or raw-pack board feed. [Migration review](docs/hardware/M10_POWER_MIGRATION_A_TO_B.md).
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
[Actual review](docs/testing/M10_RX_ONLY_ONCE_CLOSEOUT.md). Operator confirms three boards still USB-laptop powered;
next step is existing motor-power topology confirmation and physical assembly,
then minimum essential STOP/loss/no-restart review. No ground-power admission,
firmware/runtime change, build/flash/reset/readback or new hardware campaign.

**19December — F-01 deferred by operator; exactly one30s RX-only observation prepared.**
Use [approved one-command RX procedure](docs/testing/M10_RX_ONLY_ONCE_RUNBOOK_VI.md). Shared opener/firmware/VoiceV3/runtime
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
no full campaign repeat or new hardware execution. [Review/proposed next scope](docs/testing/M10_SERIAL_ADMISSION_TIMEBOX_REVIEW.md).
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
[Current command](docs/testing/M10_INDEPENDENT_VM_OFF_OPERATOR_RUNBOOK.md). No firmware/build/flash/reset/readback/hardware IO/push.

**18December — offline physical-integration preparation complete; F-01 unchanged/pending.**
Current basefa56d1d5; no hardware IO/build/flash/reset/readback and no deployed-code
or VoiceV3 change. Existing F-01 session08 pins/scripts/empty directories retained,
no new execution marker. Concise [essential coverage](docs/testing/M10_MINIMUM_SYSTEM_COVERAGE.md),
[XSTOP source findings/procedure](docs/testing/M10_XSTOP_OFFLINE_FINDINGS.md), [Vietnamese electrical/mechanical
checklist](docs/hardware/M10_PHYSICAL_INTEGRATION_CHECKLIST_VI.md), [conditional8-movement ground sequence](docs/testing/M10_GROUND_DEMO_PREPARATION_VI.md),
[deferred obstacle checklist](docs/testing/M10_OBSTACLE_DEFERRED_READINESS.md) and [thesis technical reference](docs/thesis/M10_TECHNICAL_REFERENCE.md)
prepared. Blank CSV sheets contain no fabricated measurements.4 existing XSTOP
Python checks freshly PASS with in-memory sockets; one fresh native obstacle-owner
compatibility run on current shared core PASS5cases/3976checks, fake IO only.
Acquisition/full platform suites reused by verified historical log hashes; no
unnecessary rerun or speculative thresholds. No actual firmware defect established,
so no runtime/host-control source changes were needed. Whole prototype assembly,
logic-supply topology and ground measurements remain physically unconfirmed.
Next home order: existing F-01→review→essential XSTOP/loss/no-restart gaps only→
physical readiness→separately approved riderless ground demo. No new comprehensive
fault campaign, active switching, watchdog implementation or obstacle activation.

**Local host checkpoint7cf2afed:** F-01 bounded-input/settled-proof corrections and
focused regressions committed locally; hardware session08 still unexecuted.

**18December — current: F-01 simplified session08 READY; prototype-first scope approved.**
Session07 ABORT retained:87 raw pairs/263 CLI verified,0 new START/output; typed
`/confirm 1` hit a redundant Enter gate before Forward PC launch. That gate is
removed. Sole START authorization is `/confirm 1` after cue[2/7]. Queued input is
rejected; harmless input corrections keep the original deadline; EOF/timeout never
authorize. Post-transition settled proof retains full7s and all live/off/counter
checks, without pulling pre-transition samples from an8s lookback. Boot/raw logs
remain complete in files; Home profile read automatically; unused Whisper assets
excluded only for non-audio scopes.34 focused host checks +10 final assembled
mock branches PASS. Session08 is PREPARED, NOT EXECUTED, one logical START/manual
K0/fresh ARM-only/STOP; same deployed Hand diagnostic/RF5 Bridge/STM32F-01 OBSTACLE0/
VoiceV3, no build/flash/reset/readback/hardware IO. [Seven steps](docs/testing/M10_INDEPENDENT_VM_OFF_OPERATOR_RUNBOOK.md),
[full review](docs/testing/M10_F01_STREAMLINED_REVIEW.md). Session06/07 and earlier PASS/ABORT/FAIL remain unchanged.

**Confirmed roadmap supersedes older mandatory matrices below:** finish F-01,
then reuse existing evidence for only essential STOP/loss-output-off/no-restart
checks; resolve or characterize M10-XSTOP-ACK-01 before ground admission. Switching
scope stationary only; no comprehensive active-transition campaign. Prioritize
power/motor/mechanical assembly, riderless ground HAND+VOICE and measured90° turns.
IWDG/WWDG/CPU-hang protection and verification are deferred from current thesis
scope and explicit limitations, not autonomous-watchdog PASS. Physical obstacle
after basic ground functionality; deployed OBSTACLE0 has no obstacle protection.
No further broad optimization/test framework. Hardware needs separate operator
approval. [Authoritative six-phase roadmap](docs/testing/M10_COMPLETION_PLAN.md). Historical plans below retain
old decisions/evidence, not new prerequisites. Local selective checkpoints allowed;
no push/main merge or powered action performed.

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
[Raw/source review](docs/testing/M10_F01_TARGET_GUARD_REVIEW.md),
[one-terminal command](docs/testing/M10_INDEPENDENT_VM_OFF_OPERATOR_RUNBOOK.md). Current edits uncommitted for review; no push,
firmware build/flash/reset/readback, hardware IO or powered operation. VM stays off.

**Current18December — Held-source04 SCOPED HARDWARE PASS; no repeat.**
167 raw snapshot/companion pairs/502 CLI receipts verified. Explicit ENTER precedes
actual HAND ACK/new epoch; held gate7159ms and release tail7171ms,0START/output.
Capture INTENTIONAL_OPERATOR_CLOSURE, both exits0, final VM OFF receipt, ABORT null.
resync+1 on released Hand proof clears prior comm_hold; no new soft/hard/UART/parser/
overflow. Earlier ABORTs retained. [Closeout](docs/testing/M10_HELD_SOURCE_HARDWARE_CLOSEOUT.md).
Tooling3fa9673c retains automatic physical proofs +explicit mode/START/K0 authorization,
readable prompts/full raw and concise file-backed outcomes. EOF guard7e228321
rejects closed stdin as authorization.34 focused host tests PASS; final exact
simplified F-01 mock PASS. Fresh f01_recovery_vmoff_20261218_06 is unexecuted. Archive
overlays preserve both unused preparations; no fabricated hardware PASS. F-01 remains HARDWARE PENDING, with same diagnostic Hand /
RF5 Bridge /STM32F-01 OBSTACLE0/V3. No firmware/build/flash/reset/readback/hardware IO.
Repository checkpoint uses existing retention policy:16962-file archive full restore/
SHA/mode PASS,75 historical payloads intact, selective Git/source visibility changes
only. [Retention/audit](docs/testing/M10_HELD_CHECKPOINT_RETENTION.md). No push/main merge.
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
physical proof abort PASS. [Review](docs/testing/M10_AUTOMATIC_PHYSICAL_GATE_REVIEW.md),
[commands](docs/testing/M10_INDEPENDENT_VM_OFF_OPERATOR_RUNBOOK.md). Same firmware,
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
old ABORT/unused session02 pins retained. [Review](docs/testing/M10_HELD_ADMISSION_CUE_REVIEW.md),
[commands](docs/testing/M10_INDEPENDENT_VM_OFF_OPERATOR_RUNBOOK.md). Hardware scopes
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
[Cause/candidate review](docs/testing/M10_SHARED_CONSOLE_CONNECTION_REVIEW.md),
[session02 commands](docs/testing/M10_INDEPENDENT_VM_OFF_OPERATOR_RUNBOOK.md).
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
[Operator commands](docs/testing/M10_INDEPENDENT_VM_OFF_OPERATOR_RUNBOOK.md),
[preparation/gap review](docs/testing/M10_INDEPENDENT_PREPARATION_REVIEW.md).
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
[Closeout](docs/testing/M10_STATIONARY_TRIPLE_CLICK_CLOSEOUT.md),
[independent remaining scopes](docs/testing/M10_REMAINING_INDEPENDENT_VM_OFF_PLAN.md).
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
[Build review](docs/testing/M10_HAND_ELIGIBILITY_DIAGNOSTIC_BUILD.md), [single-terminal
operator commands](docs/testing/M10_HAND_ELIGIBILITY_DIAGNOSTIC_RUNBOOK.md). Approved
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
[Predicate/main-loop review](docs/testing/M10_TRIPLE_ELIGIBILITY_REVIEW.md): ordinary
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
rootcause. [Review/open M10-XSTOP-ACK-01](docs/testing/M10_HAND_UDP_STOP_REVIEW.md).
Cross-source UDP STOP confirmation remains OPEN for dedicated communication/
arbitration fault scope; no firmware fix or timeout tuning justified here.
[RF-only one-command HAND→VOICE](docs/testing/M10_HAND_TO_VOICE_RF_ONLY_RUNBOOK.md)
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
[Closeout](docs/testing/M10_TRIPLE_SETTLING_CLOSEOUT.md). Typed accumulating-duration
state now polls inside unchanged40s budget; genuine safety/ACK/freshness failures
still abort.7focused tests +one actual assembled remaining-direction mock PASS.
[One-command remaining HAND→VOICE](docs/testing/M10_HAND_TO_VOICE_RUNBOOK.md) uses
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
[Build closeout](docs/testing/M10_HAND_TIMING_BUILD_CLOSEOUT.md), [3-command operator
runbook](docs/testing/M10_HAND_TIMING_DEPLOY_RUNBOOK.md). New Hand-only flash uses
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
[Review](docs/testing/M10_TRIPLE_CLICK_TIMING_REVIEW.md). Hand observer now20ms debounce,
press60–400/gap60–600/total≤2000ms inclusive through third debounced release, no1s
minimum. Neutral/invalid cancellation/deadman first-HIGH STOP/authority/anti-replay/
held/F-01/deadlines retained. Edge-only measured diagnostics after STOP/report;
no periodic flood.3firmware files changed (Hand observer+app); no Bridge/STM32/V3
change.34/34 focused fresh native normal+san executions PASS; target timing/stack/
physical reliability pending. Intermediate test-assertion FAIL/source preserved.
[Isolated VM-OFF plan](docs/testing/M10_TRIPLE_CLICK_ISOLATED_VM_OFF_PLAN.md): after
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
fault demonstrated. [Review](docs/testing/M10_RF5_SESSION07_SIMPLIFICATION.md).
[Short current runbook](docs/testing/M10_RF5_SIMPLE_VM_OFF_RUNBOOK.md) replaces separate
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
from500ms/200ms state logs. [Closeout/verdicts](docs/testing/M10_RF5_SESSION06_CLOSEOUT.md).
Session06 raw ABORT/exit2/endings stay unchanged; held-source/VOICE return/F-01 open.
[Remaining-only07 runbook](docs/testing/M10_RF5_VM_OFF_REMAINING_RUNBOOK.md) skips verified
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
but not proven without its missing profile value. [Closeout](docs/testing/M10_RF5_NM_POWERSAVE_CLOSEOUT.md).
Pure host parser now accepts numeric/symbolic/consistent annotated enums, requires
explicit disable2, rejects default/ignore/enable/unknown/contradictory/multivalue.
Full raw value retained; runtime `Power save: off` and UDP STOP still mandatory.
No setting, firmware, B/V3 runtime, communication/motion deadline or guard changed.
Five focused tests +three assembled symbolic-output mocks PASS: normal full flow,
profile enable rejected, runtime on rejected; negative paths launch no UDP client.
[Session06](docs/testing/M10_RF5_VM_OFF_RESUME_RUNBOOK.md) uses retained7 deployed identity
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
PASS retained, not recast as failure or full M10 acceptance. [Closeout](docs/testing/M10_RF5_CONSOLE_USABILITY_CLOSEOUT.md).
B now suppresses repetitive MPU/CONTROL_INPUT only on display; immediate readiness/
mode/Triple Click/STOP/fault/recovery events,5s summaries and explicit READY/VOICE
ACK cue. Separate terminal_status.sh reads files only, writes no marker/evidence.
Five focused tests PASS; AST equivalence preserves raw/parser/timestamps/heartbeat/
deadlines after stripping display statements. One complete assembled mock PASS,
including sole manual confirmation/Monitor raw exit2 and planned A/B endings.
Old D2 receipt is older than existing180s limit: one fresh30s RX-only readiness
window is necessary before [session05](docs/testing/M10_RF5_VM_OFF_RESUME_RUNBOOK.md), not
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
failure. [Serial review/operator diagnostic](docs/testing/M10_RF5_SERIAL_RX_RUNBOOK.md).
Separate RX-only namespace allows at most two manual30s opens, no serial TX/mode/
UDP/reset. Fixed115200/8N1, actual termios/framing, USB driver/ownership metadata,
raw per-role logs; require fresh cal1/Neutral Hand and readable Bridge. Bridge
silence is incomplete; operator SoftAP association may stimulate Wi-Fi logs only.
Seven focused regressions PASS plus normal full mock, corrupt official B/no TX and
missing RX-readiness C0/no marker. No general regression/deployment repeated.
[Session04 runbook](docs/testing/M10_RF5_VM_OFF_RESUME_RUNBOOK.md) pins diagnostic PASS before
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
session02 and session01 stay unchanged. [Sequence review](docs/testing/M10_RF5_VM_OFF_SEQUENCE_REVIEW.md).
Minimal host orchestration correction checks declared prerequisites before markers/
hardware. Missing prior stage returns NOT STARTED/exit3 without ABORT or marker;
consumed marker/existing ABORT/invalid receipt/runtime or budget failure still
latches fatal and forbids retry. P0 now records pin-bound offline readiness before
C0. Telemetry/authority/IO/UDP/first-abnormality guards and all deadlines unchanged.
Nine focused unit tests +four assembled mock scenarios PASS, including11 harmless
wrong-order invocations then full normal flow, ASR fault, excess START and sticky
ABORT. [Numbered session03 runbook](docs/testing/M10_RF5_VM_OFF_RESUME_RUNBOOK.md):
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
same operator reason; no C1 receipts survive. [Review](docs/testing/M10_RF5_VM_OFF_ABORT_REVIEW.md).
Minimal host correction logs C1 network stages/raw output/actual exit, classifies
its own failure as C1/network while retaining first-cause ABORT. No runtime/safety/
firmware changes. Nine complete assembled mock scenarios PASS, including raw
expected Monitor exit2, network exit10/power-save rejection and cleanup/retry guards.
[Session02 runbook](docs/testing/M10_RF5_VM_OFF_RESUME_RUNBOOK.md) reuses7 retained identity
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
unchanged. [Use the STM32-only continuation](docs/testing/M10_RF5_STLINK_SERIAL_RESUME_RUNBOOK.md) in new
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
identity PASS retained; STM32 NOT EXECUTED. Use only [the fresh ROM procedure](docs/testing/M10_RF5_BRIDGE_FRESH_ROM_RUNBOOK.md)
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

**17December — RF5 Bridge READBACK INCOMPLETE; READ-ONLY RECOVERY PREPARED.**
Actual Hand RF5 FLASH/VERIFY/FULL READBACK identity PASS (worker exit0); preserved,
no repeat Hand work. Bridge actual MAC/by-path matched; exact3-region programming
and3 MD5 checks completed. Boot/partition full readback PASS and app417792 bytes
through0x75000 verified;110 chunks446848 bytes total. Next planned read0x76000
failed SLIP transfer (received3969); actual worker exit1, original FAIL/INCOMPLETE
and deployment ABORT retained. STM32 NOT EXECUTED. No reflash justified by evidence.
[Read-only recovery plan/commands](docs/testing/M10_RF5_BRIDGE_READBACK_RECOVERY.md):
new separate session, one existing-stub/no-reset connection, actual MAC before flash
reads,387 missing≤1024-byte reads395936 bytes, full assembled SHA, no write/erase/
RAM upload/app reset in readback step. Original cached bytes rehashed; operator
must attest no intervening write. Failure/missing stub stops; no automatic fallback.
Separate gated app-start then remaining STM32 deployment/C0 use original Hand PASS
and new Bridge identity evidence, never overwrite old ABORT or fabricate new Hand
PASS.9 focused actual-evidence/mock tests PASS. No hardware operation, source
firmware edit/build, reset/readback by Codex, commit or push. VM remains physically
disconnected. Identity recovery is not communication/runtime hardware acceptance.

**17December RF5 deployment preparation resumed and completed — OPERATOR ONLY.**
Firmware HEAD15e72f781694528d7d95ac03d8ff646de6bb00b1 unchanged; no new firmware
source/build/flash/reset/readback, hardware access, commit or push by Codex.
User approved the exact final RF5 deployment and one consolidated VM-OFF session.
[Deployment +C0 handoff](docs/testing/M10_RF5_OPERATOR_DEPLOYMENT_RUNBOOK.md) uses
Hand USB0:4/MAC38:18:2b:2e:e9:d4 → Bridge USB0:2/MAC38:3e:51:cb:11:dc →
STM32/ST-Link37FF71064E57343643E71443, with actual prewrite identity checks,
explicit physical confirmations, one programming sequence and all-live full
readback hashes. No ttyUSB numbering assumption or automatic retry. Both actual
prepared sessions remain unexecuted, no once/ABORT/PASS/deployment result markers.
Retained8 deployment/C0 mock tests PASS and prior complete A/B/C mocks preserved;
resumed work verifies their source pins/results rather than repeating suites.
Existing RF5 verification runbook now records the received operator approval.
C0 wrapper inserts7 validated deployment readback paths, retaining manual VM/
deployment/Home attestations and the unchanged verification script pins. All final
images, RF4 rollback, Voice V3 and archives preserved. One isolated expected
Monitor-fault START only in F-01 phase, no START in ordinary button/mode phase.
VM remains physically disconnected; IWDG/CPU-hang and sensors remain separate open
scope. Preparation is not deployment or hardware acceptance; await operator logs.

**17December — M10 RF5 CANDIDATE BUILT, NOT DEPLOYED.**
Triple Click dedicated checkpoint **6a2ac153321c699207802cdc02bcae3203993537**;
concrete Hand UNKNOWN/released-proof compatibility fix **15e72f781694528d7d95ac03d8ff646de6bb00b1**
is current local develop HEAD. Separate F-01 eee3941d remains preserved. The new
review reproduced UNKNOWN-in-FAULT blocking K0 source proof; minimal Hand fix keeps
movement blocked while allowing fresh released-Neutral.6 targeted +24 ordinary
Hand normal/sanitized executions PASS; retained completed suites hash-verified.

Final built apps: Hand RF5 **775152 bytes /14c539cd…**, Bridge RF5 **813728 bytes /
a66b6413…**, STM32 F-01 **38628 bytes /d839cf56…**. No C warning; one known SDK BT
Kconfig warning per ESP, STM320 warnings. Bridge build is at6a2ac153; complete
input comparison shows only unused Hand app differs from15e72f78. All actual
Bridge/common/header inputs match final checkpoint; artifact reused transparently.
First Hand build retained but NOT deployment eligible. No extra STM32/Bridge build.

Actual compile flags prove RF5 paired Hand/Bridge, UART3/UDP2 compatibility,
HAND V2/30s, Voice4s and **STM32_OBSTACLE=0**. No physical obstacle code compiled/
linked or DEMO_DEGRADED enabled. Voice indoor V3 stays exact62 files. RF4 deployment
identities/artifacts/archives remain unchanged; no candidate deployment claim.

[Build closeout](docs/testing/M10_RF5_BUILD_CLOSEOUT.md) records full hashes,
configuration/toolchains, flash/RAM/stack and remaining runtime-measurement limits.
[Prepared VM-OFF runbook](docs/testing/M10_RF5_VM_OFF_OPERATOR_RUNBOOK.md) supplies
all A/B/C commands: zero-START ordinary/pending/button/held-source phase, new bounded
capture for exactly one declared Monitor/F-01 START, restricted K0, same-ID QUERY,
fresh nonmoving ARM/STOP and final settling. Current pause/resume remains mandatory.
Exact assembled scripts pass mock normal/USB missing/busy/no-ACK/excess-START/
ASR-timeout/retry/cleanup cases plus5 guard tests. Real session has no execution
markers; execution requires separately approved deployment and retained identity
readbacks. No Codex device, serial, mic, ST-Link, network or motor execution.

[Watchdog disposition](docs/testing/M10_WATCHDOG_DISPOSITION.md): independent STM32
CPU-hang protection remains absent. Cooperative deadlines are not that protection.
A minimal separately reviewed watchdog/safe-reset path is required for full claimed
R-09 system-fault closure unless formal scope exclusion is approved; not optional
tuning, and not silently added to this candidate. Sensors remain deferred; powered
system-loss/arbitration, power/mechanics/ground/reference measurements and evaluation
remain open. No repeated accepted direction trials, push or main merge. VM remains
physically disconnected. Subsequent build/operator tooling and final documentation
are uncommitted for review; runtime firmware is clean at15e72f78. Older notes below
remain historical where superseded by this entry.

**17December checkpoint/build authorization:** Triple Click source and retained
regressions reviewed for a dedicated local checkpoint, SOFTWARE-VERIFIED / PENDING
HARDWARE VERIFICATION. F-01 eee3941d stays separate. Synchronized RF5 Hand/Bridge
and F-01 STM32 compilation is approved with STM32_OBSTACLE=0; deployment, reset,
readback and hardware execution remain unapproved. Updates below retain prior stages.

**17December — F-01 CHECKPOINTED; TRIPLE CLICK SOFTWARE CANDIDATE HOST-VERIFIED.**
Primary develop worktree remains `.integration-worktrees/develop_20261217_01`.
HEAD **eee3941dc2a6054b10a1feced100c3376dcbcc0c** is the dedicated approved F-01
local checkpoint (parent M10.3 bdb5903b); software-verified, UNBUILT/UNDEPLOYED,
hardware recovery pending. No completed F-01 regression suite was needlessly repeated.

Approved Triple Click is now implemented **uncommitted** in paired Hand/Bridge +
shared RF5/button helpers.20ms debounce,60–250ms press,80–350ms gaps,≤1500ms series,
Neutral throughout, third qualified release, immediate existing dead-man STOP.
Ordinary movement gets no extra click-wait. Actual central STOP/context→one absolute
MODE/result; dedup/replay ledger and explicit same-ID query after UNKNOWN, no retry,
optimistic selection, F-01 bypass or automatic movement. Default feature OFF retains
RF4 schema; RF5 is a paired candidate, NOT the deployed firmware.

New native results:44 unit groups/242 checks each normal+ASan/UBSan;62 actual Hand/
Bridge fake-IO loop executions PASS;32 Voice transport/STM32 host regressions,
RF4 lease normal/sanitized,5 frozen-PC coordination tests,30 M10.1 helper tests and
3 plan-only mocked policy/cleanup tests PASS. All new binaries are native host,
not target builds. Retained F-0136 transitions/2×114 proof/76 platform results remain
separately classified. Intermediate candidate/harness failures retained with fixes.

Voice V3 remains exact62 files unchanged: automatic idle-mode/pending/audio sync
would need a separate protocol/runtime feature. Coordinated **/pause → actual ACK
→ /resume → fresh speech + confirmation** remains mandatory. No claim of automatic
pending cancellation if the operator skips pause. Existing actual directional/
spoken-STOP functional closeouts and raw campaign ABORT/FAIL remain unchanged.

[Implementation/results](docs/testing/M10_TRIPLE_CLICK_SOFTWARE_CLOSEOUT.md),
[future candidate/VM-OFF plan](docs/testing/M10_TRIPLE_CLICK_VM_OFF_PLAN.md).
Future combined build must explicitly exclude obstacles (STM32_OBSTACLE=0), retain
HAND V2/30s and Voice4s/Monitor/communication limits, and opt both ESPs into RF5.
Existing builder does not select that pair; reviewed isolated recipe, separate
build/deployment approvals and actual artifact pins must precede executable A/B/C
preparation/full-script mocks. No target configuration/build or hardware operation.

M10.3 stays checkpointed SOFTWARE-VERIFIED/PENDING PHYSICAL SENSOR VERIFICATION;
sensors unavailable, obstacle module source/policy unchanged and not deployed.
IWDG/CPU-hang disposition remains mandatory for whole-system fault acceptance;
cooperative freshness guards are not independent CPU-hang protection. Seven missing
active system stimuli remain a separate powered approval scope, not direction retests.
No push, reset/flash/readback, microphone/device/network operation or powered action.
VM remains physically disconnected. Older dated notes below are historical where
this update supersedes their implementation/commit/next-step status.

**17December F-01 SOFTWARE CORRECTION IMPLEMENTED / HOST VERIFIED — UNCOMMITTED.**
Recovered HEAD bdb5903bc855f8f55eade0d1c29a154e88c2d406 unchanged. M10.3 remains
SOFTWARE-VERIFIED / PENDING PHYSICAL SENSOR VERIFICATION; both sensors unavailable,
physical obstacle work/build/deployment DEFERRED. All interrupted work preserved.
F-01 seven-file STM32-side candidate adds recovery-only HAND mode selection after
physical STBY/CCR/driver/PI off + fresh paired zero-speed/stationary proof. Existing
Motion qualification runs on a COPY; actual fault/Monitor/first cause remain
latched. Normal mode/Voice ARM gates unchanged. Fresh released-Neutral HAND and
explicit K0 still required; held/stale input fails. New mode ACK/authorization
required afterward; no automatic movement, reset or queued retry.
New candidate results:36 normal/sanitized transition/recovery executions PASS;
114 proof checks each normal/sanitized PASS; existing B-Lite/B2/HAND V2 core and
76 platform executions PASS;5 frozen-PC fake-client tests PASS; one real-SDK
syntax-only check PASS. Retained deployed baseline24 acceptance +8 defect
reproductions +5 PC results are separate. Candidate7-file overlays are explicitly
UNDEPLOYED and obstacles disabled, not claims about the retained38092 binary.
No Hand/Bridge application, Voice V3, VAD, PI parameter, transport deadline or
obstacle-module implementation change. Deployed RF4 bins,62 V3 files and archives
retained. F-01 target build/stack/WCET/deployment/physical recovery remain pending.
Triple Click is DESIGN ONLY: preserve20ms button debounce and immediate release
STOP; candidate60–250ms presses/80–350ms gaps/1500ms total, Neutral throughout.
Needs paired Hand/Bridge/shared-RF control request/result extension; obtain actual
central mode through existing STOP/result then one absolute MODE, per-ID dedup.
Never infer mode from RF4 IDLE marker or Bridge boot default. PC pause/resume
remains mandatory; automatic pending cancellation is not available in frozen V3.
No Triple Click code/protocol implementation. Separate feature review required.
[Correction closeout](docs/testing/M10_F01_SOFTWARE_CLOSEOUT.md),
[system matrix](docs/testing/M10_SYSTEM_VERIFICATION_MATRIX.md),
[Triple Click design](docs/testing/M10_TRIPLE_CLICK_MODE_SWITCH_DESIGN.md),
[operator plan](docs/testing/M10_SYSTEM_REMAINING_HARDWARE_RUNBOOK.md).
No new commit, target build, flash, reset/readback, hardware execution or push.
VM remains physically disconnected. Earlier proposal-only notes are historical;
deployed firmware still has F-01 until a separately approved correction deployment.

**17December M10 system verification — M10.3 CHECKPOINTED / SENSOR WORK DEFERRED.**
Local M10.3 commit bdb5903bc855f8f55eade0d1c29a154e88c2d406 (parent58669631),
SOFTWARE-VERIFIED / PENDING PHYSICAL SENSOR VERIFICATION. Both VL53 modules
unavailable; preserve the candidate/policy and defer wiring/electrical/acquisition/
physical obstacle STOP/build/deployment. No deployed obstacle protection claim.
New source-transition tests compile exact deployed Option C source from58669631,
176 C/H receipt matches; all62 V3 files pinned. No M10.3 source enters those native
executables.6 acceptance cases x2 host profiles xnormal/sanitized =24 PASS;
2 recovery-defect characterizations xsame =8 reproductions;5 fake-only PC tests PASS.
Active MODE revokes immediately but can refuse selection until a NEW request after
settling. Stale/held source and old pending/audio cannot auto-start under coordinated
pause/resume; cross-source STOP and HAND hard-UART/K0 recovery modeled PASS.
**F-01 REPRODUCED:** selected VOICE hard UART/Monitor fault safely inhibits, but
cannot select HAND or form released-Neutral proof needed by K0. Fault and no-start
remain intact; recovery is blocked. Small STM32-only recovery-mode/proof correction
PROPOSED, not implemented. Keep fault until existing K0; no source/deadline redesign.
Before further powered fault verification, review this real recovery blocker.
Independent IWDG/CPU-hang response remains unimplemented/unverified; cooperative
freshness/service guards are not autonomous CPU-hang protection. Resolve required
fault scope rather than pretending a watchdog test passed.
Next eligible hardware scope: separately approved nonmoving VM-OFF mode/pending/
no-replay session, zero START. Actual powered profile2 would hit Monitor440ms with
zero encoders, so do not schedule slow manual active VM-OFF fault tests or weaken
Monitor/use timer STOP as another cause. A later consolidated7-START active system
plan is review-only and gated by F-01 disposition, power/cutoff and approval; these
are missing fault/source scopes, not repeated direction acceptance. M10.1 helpers
are pinned for future new campaign preparation; old scripts/raw failures unchanged.
No firmware/runtime changes, target build, flash, reset, hardware execution or push.
VM remains physically disconnected. New system tests/docs are uncommitted for review.
[System evidence matrix](docs/testing/M10_SYSTEM_VERIFICATION_MATRIX.md),
[F-01 correction proposal](docs/testing/M10_VOICE_FAULT_RECOVERY_PROPOSAL.md),
[remaining operator plan](docs/testing/M10_SYSTEM_REMAINING_HARDWARE_RUNBOOK.md).
Earlier no-defect/preparation-only notes are historical where superseded.

**17December M10.3 local software checkpoint approved; physical sensor work DEFERRED.**
Review confirms exact candidate source and retained regression receipt identities;
classification SOFTWARE-VERIFIED / PENDING PHYSICAL SENSOR VERIFICATION. Both
VL53L0X modules currently unavailable. Preserve directional and explicit
DEMO_DEGRADED implementation; no new obstacle code or build/deployment. Wiring,
electrical, real ranging and physical obstacle STOP are outstanding. No deployed
obstacle protection claimed. Continue mandatory M10 source-transition, communication
and fault verification using exact deployed RF4/Voice V3, not this unbuilt candidate.
Local checkpoint approval only; no hardware/flash/reset/push. VM stays disconnected.
Historical software-candidate notes and all raw PASS/FAIL/ABORT remain retained.

**17December M10.3 obstacle candidate IMPLEMENTED / host-tested, NOT target-built or deployed.**
Base develop58669631916e8823651fe96f563121804d02f39d; M10.1 remains committed.
New ObstacleAcquisition + ObstacleIntegration implement bounded physical VL53
register initialization/calibration/ranging, front0x30/rear0x31 XSHUT enumeration,
independent timestamps/quality/error handling, actual ICR HAND/VOICE admission,
B2 restrictive STOP and final output guard. Revision3 monitor policy supersedes
prior conservative preparation: front blocks ONLY Forward, rear ONLY Backward;
near obstacles do not block pivots. Explicit DEMO_DEGRADED ignores unavailable
sensor restrictions with warning, preserves healthy-peer protection, never fakes
CLEAR; default FAIL_CLOSED and global/context/time/communication/motor guards
remain restrictive. Pending STOP still requires genuine safe-off/stationary proof
and fresh manual authority; clearance/recovery never restarts movement.
New health report + PA5 warning pattern, guarded explicit off-state re-enumeration
API, and source-only isolated VM-OFF preparer are implemented. Existing .cproject
profiles disabled for obstacles; no automatic degraded entry, XSHUT retry, mode
change, movement or timeout relaxation. No new UART maintenance command/K0 behavior.
Fresh normal/sanitized host results: acquisition18172 checks, owner5/3976,8 actual
UART/HAL-adapter/PWM model executions, monitor22/631, SM14/539; existing B-Lite/B2/
HAND V2 cap/fault/arbitration/platform and parser/CRC regressions PASS.4 SDK/source-
preparation tests PASS (syntax-only, no target object/link); first harness failure
receipt retained. Host profiles/mocked ranges are not physical measurements/WCET.
RF4/Voice V3 checkpoint artifacts and all historical raw verdicts retained; candidate
STM32 source changes are uncommitted for review. Hand/Bridge/common/Voice/VAD/PI
parameters/deadlines unchanged. No firmware build, flash, reset, hardware or push.
Motor VM remains physically disconnected. Wiring PB8/PB9/PC4/PC5 and conditional
logic3.3V remain electrically unverified; photos/rails/pull-ups/shared loads and
mounting/coverage inspection required. Actual range quality/cadence, live thresholds,
target build/link, obstacle STOP and ground measurements remain pending. Turns
allowed by policy do not imply complete swept-area protection or ground90° accuracy.
[Candidate closeout](docs/testing/M10_3_OBSTACLE_SOFTWARE_CLOSEOUT.md),
[current hardware/integration plan](docs/testing/M10_OBSTACLE_INTEGRATION_PLAN.md),
[M10 roadmap](docs/testing/M10_COMPLETION_PLAN.md).
Earlier preparation-only and conservative obstacle-policy notes below are historical.

**17December M10.1 CLOSED by local58669631916e8823651fe96f563121804d02f39d; obstacle preparation next.**
Dedicated commit contains only reviewed host tooling/tests/closeout/retention, parent
62840410; no push.30 tooling tests rerun PASS, prior8 arbitration host+8 CACHED RF4
native PASS retained, no new compilation. Frozen tools/voice V3 and deployed RF4
sources/artifacts unchanged. Original PASS/FAIL/ABORT/raw exit124 remain immutable.
M10.2 review remains separate: no arbitration redesign justified; active transition/
cross-source STOP and physical reliability coverage gaps remain.
Obstacle audit: SensorMeasurement and ObstacleMonitor Rev2.2 pure cores reusable,
source hashes still match7/11 relevant historical source/test entries. Synthetic
sensor/mock_provider only; no real provider, VL53 driver, I2C HAL source/enabling,
or current ICR/B2 obstacle admission/PWM gate. Core tests' distances/coverage flags
are not operating parameters or hardware acceptance.
Retain existing PROPOSED I2C1 PB8/PB9 AF4/100kHz, Front XSHUT PC4/Rear PC5 open-drain,
GPIO1 unused, default0x29->Front0x30/Rear0x31 (HAL0x52/0x60/0x62 shifted once).
Actual breakout regulator/IO/pull-up rails and PB8 nRF_IRQ/PC5 TFT PEN loads still
unverified;3.3V module input is conditional, not completed safe wiring. No new
assembly/rail/I2C measurements supplied since recorded10December readiness.
Both UNKNOWN/fault/stale inhibit all; Front BLOCKED inhibits Forward/pivots, Rear
BLOCKED Backward/pivots; STOP always allowed. Pending STOP persists until genuine
safe-off/revoked/PI-off/stationary/current-proof ACK then fresh manual authorization.
Two fixed front/rear beams do not prove pivot swept coverage: retain false coverage
flag until reviewed physical proof; integrated turns otherwise inhibited. Do not
set synthetic true to make demo work. No numeric live thresholds/cadence selected.
Shortest candidate: pinned VL53 platform + bounded sampler; real ordered event
handoff; reuse exact cores; restrictive admission/start/final-PWM guard at ACTUAL
ICR/ICRMotion owner (not legacy mock safety_fsm); preserve deadlines/first faults/
limits/protocol and no auto-resume. Then targeted host tests, separately approved
VM-OFF electrical/sensor bring-up and reviewed missing integration/ground tests.
User reaffirmed English/continuous F-B/existing limits/90deg odometry turns/two drive
encoders without independent measuring wheel. Document assignment differences;
no removed features reintroduced or equivalent verification claimed.
[Obstacle implementation/hardware/test plan](docs/testing/M10_OBSTACLE_INTEGRATION_PLAN.md),
[M10.1 closeout](docs/testing/M10_1_HOST_TOOLING_CORRECTION.md),
[current M10 plan](docs/testing/M10_COMPLETION_PLAN.md).
Current work is preparation only: no firmware edit/build, flash, reset, sensor/
board access, powered trial or push. VM remains physically disconnected. Planning
and current status updates remain uncommitted, separate from dedicated M10.1.
Earlier uncommitted-candidate or unresolved-project-scope notes below are historical;
raw failures, missing system measurements and source/fixture limitations remain.

**17December M10.1 host-tool correction candidate and M10.2 gap review — UNCOMMITTED.**
Starting/current HEAD62840410febbb45ca69d70dcf818a3d0b0f2a915; new primary worktree
only. New tools/voice_campaign package, outside frozen tools/voice, supplies future
strict TurnSequence and recorder lifecycle classification. ASR_TIMEOUT/ASR_RECOVERED
now fail immediately under abort-on-first-abnormality; first anomaly latches and
cannot release gates/recover. Historical timeout counters remain a policy failure,
not a fabricated new shutdown crash. Existing sequence/START/confirmation/gates
retained. Recorder preserves actual124, requires owned/live process + successful
explicit operator INT + ordered monotonic request/signal/end before deadline +
complete pcap/zero drops/no prior failure to classify an intentional capture ending.
Elapsed host budget is TIMEOUT/failure; early unrequested error unexpected; missing
provenance/failed signal/deadline race UNKNOWN/failure. Original independent600s/
INT/+3s KILL/packet/byte/admission bounds remain caller requirements, no retry.
30 new targeted host tests PASS;8 existing arbitration Python/C cases and8 CACHED
RF4 Bridge normal/sanitized cases PASS, no compilation or device/network/mic run.
Two tiny GNU timeout/Python fake children reproduce external INT124 and real timer124;
sudo signal command is mocked. Existing shared C fixture adapter provenance limit
retained. All consumed scripts/raw ABORT/FAIL/old exit124 unchanged. Any future
campaign must import/hash-pin helpers and mock its caller; no new runbook/execution
approval or automatic reinterpretation of old endings.
M10.2 source/evidence review finds no demonstrated arbitration defect requiring
redesign: selected-source/epoch/nonce/seq guards and restrictive mode/STOP present.
Old VM-OFF actual mode cycle/refusal/idle off-source STOP is historical hardware
scope; current fresh VOICE ACK/individual functions not full transition acceptance.
Missing current system evidence: active source switches, late/held source across
return, actual active cross-source STOP and stationary/MODE_RESULT boundary.
PC pending before device session cannot observe external console mode roundtrip;
retain coordinated /pause->STOPPED/off/settle->actual mode ACK->/resume->fresh
speech/manual confirmation. Automatic pending mode notifications are a separate
unimplemented feature, not silently added here.
Largest mandatory code gap remains M8 real front/rear acquisition/provider and
restrictive Safety/Motion-owner integration; software-first cores alone insufficient.
Official R01..R11 mapping retained; adviser disposition still needed for original
Vietnamese/small/UI/six-distance/independent-wheel differences from agreed current
design, no claim original sheet reopened. Required physical power/mechanical/
fault/ground/external-angle and recognition evaluation remain separate from tuning.
[Correction/tests](docs/testing/M10_1_HOST_TOOLING_CORRECTION.md),
[arbitration/scope/short path](docs/testing/M10_2_ARBITRATION_AND_SCOPE_REVIEW.md),
[updated M10 plan](docs/testing/M10_COMPLETION_PLAN.md).
No firmware/Voice/VAD/deadline/PI/transport changes, hardware execution, build/flash/
reset, commit, push or main merge. VM remains physically disconnected. Original
preservation checkout, refs/tags and historical payloads stay untouched. Earlier
M10 defects-OPEN notes below describe consumed tools and are superseded only for
this software-tested future-tool candidate, not any historical campaign verdict.

**17December M9.2 Voice merged into local develop — M10 preparation next.**
Reviewed no-ff merge5757e4af644f5f14102efea3b86b8dbd51677005, parents
83314ff9d1d7a6675589f1b7210e2d74cf1ffd78 +0188691477fc012f37ae15492c3de85a290fd09c;
merge tree exactly reviewed integration72e5dafbf77e6c3fe4c59dbfeb029a9292e8a3f2.
Branch develop primary checkout:
/home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
Original checkout preserved on preservation/pre-m9-2-voice-20261217 at SAME83314ff9,
original dirty diff/staged index bytes unchanged. Do not develop/clean there.
Reviewed integration branch01886914 and clean feature854c032c unchanged; no old
branch/tag/archive deletion/movement, no main merge or push.247298 inventoried
original/feature/integration files rehashed unchanged; original206581 baseline
also rechecked.75 restored historical payload files retained/hash-indexed.
Post-merge260/260 Python tests (203 Voice,48C compatibility,2process,7tooling) and
102/102 CACHED native executions PASS; zero host/target compilation or hardware.
Explicit Python imports from merged develop. Legacy14December shared fixtures'
two adapter-source provenance differences remain documented, not a newly built
RF4 joint-platform claim. Exact62-file V3 tree894a3414220f5585ee30f1dc3450298f8e872c4b;
RF4 firmware source/deployed identities/22 artifacts unchanged, full18284-member
restore PASS. Voice raw11709-member and30 retained test-input restores PASS.
All raw campaign ABORT/FAIL/exit−2/recorder124/incomplete C4 and timestamp unknowns
remain. Accepted unloaded-wheel F/B/L/R and active spoken STOP functions do not
establish ground/load/physical90deg/statistical ASR/communication/full safety PASS.
Supervisor event-name/late timeout rejection and recorder124 cleanup classification
remain OPEN, characterized rather than fixed. No runtime/VAD/deadline/firmware
change, powered repetition, flash/reset or device execution. VM remains disconnected.
Necessary documentation commit follows the actual merge; no new checkpoint tag.
[Merge closeout](docs/testing/M9_2_VOICE_DEVELOP_MERGE_CLOSEOUT.md),
[M10 priorities](docs/testing/M10_COMPLETION_PLAN.md).
M10 mandatory: separately reviewed host-tool corrections; HAND/VOICE arbitration
and no restart; bounded communication/fault matrix; actual M8 front/rear sensing/
owner integration and supervisor disposition of official scope differences; power/
mechanical gates before separately approved ground measurements; final evidence/
release review. Optional VAD/model/PI/transport/UI tuning is outside that path.
Earlier review-pending/merge-proposal statements below are historical and
superseded by this recorded local merge, not by extra hardware acceptance.

**17December M9.2 Voice controlled local integration READY FOR REVIEW; develop NOT MERGED.**
User accepts scoped unloaded-wheel Forward/Backward/Left/Right and active spoken
STOP evidence; all raw ABORT/FAIL, incomplete C4 and recognition/communication/
ground-angle/full-safety limitations remain. VM stays physically disconnected.
Isolated integration/m9-2-voice-v3-20261216, based on develop83314ff9. Source33
paths committed5bd98991; tests/fixtures/support24 committedf3ef65ae; documentation/
evidence follows as review tip. Final tools/voice tree exactly62 V3854c032c files,
blobs/modes unchanged. Only additional test adaptation: old process harness now
passes required V3 --event-log and --console json, retains structured test events.
260/260 selected Python tests (203 Voice+48C compatibility+2process+7tooling) and
102/102 retained native normal/sanitized executions PASS. Python imports point
explicitly to this checkout. Initial sandbox UDP denials and V3 harness-argument
failures preserved, then only affected groups rerun. No runtime/VAD/deadline/
firmware changes, no target or host compilation, no hardware/flash/reset/push.
Cached14December shared C fixtures have two adapter-source provenance differences;
not a fresh RF4 joint C build. Separate15December RF4 native72 executions/current
unchanged source+22 artifacts/accepted operator evidence supplement that limit.
206581 original tracked/untracked/ignored files fully rehashed unchanged, main
original diff identical/index empty, feature worktree clean. Old heads/tags and
all archives unchanged. Local Voice payload11709 members/full restore verified;
RF4 full restore18284 members/22 artifacts;30 retained test inputs restored.
Git retains code/tests/docs/manifests/verdicts; indexed large raw payload and
cache inputs stay local. A clone alone needs matching local archives restored.
Supervisor event-name/late timeout rejection and recorder124 cleanup-classification
issues remain open, characterized rather than patched. Earlier148ms feedback
silence root cause remains unresolved; no completed direction test repetition.
[Integration review](docs/testing/M9_2_VOICE_GIT_INTEGRATION_REVIEW.md),
[archive/restore](docs/testing/M9_2_VOICE_GIT_ARCHIVE.md),
[functional scope](docs/testing/M9_2_VOICE_INTEGRATION_SUMMARY.md).
Original dirty develop checkout is preserved, not cleaned. Review-tip tracked
state clean; residual restored local payload explicitly inventoried. Later merge
requires review/approval and a clean develop merge worktree after preserving the
original dirty checkout on a same-base preservation branch. No such merge or
branch switch has occurred. M10: integration review; separately scoped host-tool
fixes; outstanding system fault/safety plan; ground/load/angle/reliability scope
needs separate procedure/operator approval. Historical notes below superseded
only where this latest result explicitly applies.

# CODEX HANDOVER —16December2026 — Voice integration next

**16December M9.2 Voice four-direction unloaded-wheel functions CLOSED; raw campaigns remain ABORT/FAIL.**
Latest powered_turns_feedback_once_20261216_01:519 raw88+45 pairs/1558 CLI exit0/
1559 capture hashes/1635 inventory hashes/62 V3 source hashes verified. Exactly2
manual-confirmed STARTs: Left gen2/intent3 targets+30/−30RPM4484167→4486097=1930ms,
COMPLETED4486110; Right gen3/intent45 targets−30/+30RPM4539912→4541833=1921ms,
COMPLETED4541867. Correct physical directions/stops reported by operator; PWM/
encoder signs agree. Same mic lifetime, manual pause/independent7s settling+
current5s admission/RIGHT GATE PASS/manual resume precede Right. No extra START.
Left170 settled samples52.978s; Right53 settled16.327s; no sample violations.
soft+2 are POST-completion proof expiries4486172/4541926; resync+2 fresh ARM;
stops+7 = C1idle1+Leftcompletion/Bridge2+pause1+Rightcompletion/Bridge3, final quit
outside last snapshot. Exact individual Right UART STOP producer ordering not
retained; extra restrictive stop consistent with existing Bridge retirement/query
paths, not extra motion. No new hard/UART/parser/overflow; historical UART559.
Pcap195 complete packets/61003bytes/0kernel drops, SHA a796d8c5…89bbbda, payloads
match PC. KEEP median53.451/53.114ms, max advancing feedback gaps71.278/87.039ms;
central CONT report40–44ms. Prior148ms UNCERTAIN root cause remains UNRESOLVED;
current success is not a communication-reliability fix. Later retained prior
start218505/stop218695 confirms190ms logical stop, no prior physical/COMPLETED PASS.
Campaign ABORT preserved: earlier idle2s ASR timeout killed/reaped then recovered;
supervisor misses real ASR_TIMEOUT/ASR_RECOVERED names and rejects historical
asr_timeout_serial1 only at final WORKER_DIAGNOSTICS/phase COMPLETE. first_exception/
unhandled_timeout null; both workers0, no separate shutdown worker failure shown.
Actual PC−2 retained, missing right/result/settled and final C4 remain incomplete.
No fabricated completion/disconnection markers or VM-cutoff timestamp.
Recorder actual124/non-normal retained: stop_request/end at375.28/375.46s from
spec, not evidenced600s expiry. Host-only GNU timeout test reproduces manual INT
return124 before deadline; timing/source support cleanup classification mismatch,
without retained exact signal-success/monotonic provenance.7 characterization tests
PASS; no production/script mutation. Future host tools need event-name alignment/
first-abnormality enforcement and precise recorder signal/deadline classification;
no blanket124 acceptance, runtime timeout/VAD/firmware correction or extra test run.
Forward/Backward/active spoken STOP prior independent closeouts retained; all4
unloaded-wheel directions now supported. Not ground/physical90deg/statistical ASR/
communication reliability/full fault-safety acceptance. No repeat powered directions
solely for clean campaign. RF4 and indoor V3854c032c/checkpoints unchanged; VM stays
physically disconnected. No hardware/build/flash/reset/commit/merge/push performed.
[Turn closeout](docs/testing/B_LITE_VOICE_POWERED_TURNS_CLOSEOUT.md),
[consolidated scope](docs/testing/M9_2_VOICE_INTEGRATION_SUMMARY.md),
[Git proposal](docs/testing/M9_2_VOICE_GIT_INTEGRATION_PROPOSAL.md).
Shared repo: develop83314ff9 dirty/current index empty, clean feature854c032c;
33/6 divergence, feature3 ahead cached origin. Read-only file preview conflicts
.gitignore and PROJECT_STATUS; README text merges but needs semantic review;
main untracked CODEX_HANDOVER collides with feature tracked addition. Propose
isolated integration branch, selective exact62 tools/voice files + tests/fixtures +
reviewed docs/raw successes AND failures; generated executables/models/cache/work
excluded from new commits and retained locally. Preserve all refs/tags/archives.
Commit/merge/push await review. Earlier approved-not-run/remaining-turn advice
below is historical and superseded by this completed functional closeout.


**16December ONE Left/Right powered campaign with passive UDP capture APPROVED, NOT RUN.**
powered_turns_feedback_once_20261216_01 prepared/approval recorded, exactly2 ordered
STARTs Left then Right, one mic lifetime/manual confirmation/central COMPLETED each,
manual pause -> independent settled gate -> RIGHT GATE PASS -> manual resume/new
Right speech. RF4/V3854c032c/VAD/all runtime deadlines/guards/4s/90deg unchanged.
New passive recorder only wlo1/device192.168.4.1 UDP8765/full timestamped payloads,
no promiscuous mode; fixed root600s+3s cleanup grace/20000packets, supervised64MiB
trip. C0 operator sudo auth/tool/USB preflight; C1 AP/check/start capture BEFORE
connectivity STOP; matching bidirectional C1 payload/file/interface proof mandatory
before C2 VM ON/powered idle. Capture liveness gates active sequence, persists
across ABORT for cleanup evidence. C4 VM disconnect/tail, close A then B; C5 refresh
sudo/stop-flush/hash/drop stats/return Home; C6 notes/offline pcap+PC+STM correlation.
[ALL A/B/C commands](docs/testing/B_LITE_VOICE_TURNS_UDP_CAPTURE_RUNBOOK.md).
25 focused offline tests/full mock including fake sudo/timeout/tcpdump PASS; pins,
62 clean V3 sources/checkpoint/tag/RF4 artifacts/model/tools verified, original1065
files unchanged; pc empty, network/execution markers absent. No actual sudo,
USB/network/capture/mic/board execution by Codex. Secure fixture/raised unloaded
wheels/no rider/cutoff ready. First abnormality disconnect VM/end/preserve raw,
no automatic retry/extra movement/resume recovery. If both turns have supported
functional completion, close those scopes without further diagnostic campaigns;
preserve any separate recorder/procedural status. No firmware/timeout/VAD edit,
rebuild/flash/reset/readback/commit/push. Review actual evidence before further
powered actions; old ABORTs and F/B/spoken STOP closeouts retained unchanged.


**16December persistent Left/Right campaign FAILED: PC feedback silence, no turn acceptance.**
336 raw88+45 pairs/1009 CLI exit0/1010 capture hashes/1064 inventoried files verified;
62 V3854c032c sources/clean checkpoint and RF4 artifacts/receipts unchanged.
One manually confirmed TURN_LEFT/gen1/intent3: ACCEPTED218501, Motion start218505,
only ACTIVE sample218674 (169ms), targets+30/−30RPM, STBY1/PI3/CCR131,78. Raw A32−1
normalizes+1count/speed0 (not sustained A rotation); B16raw65495 means−41counts/
−16.714RPM, supports reverse encoder rotation. Operator did not observe wheels;
no physical Left PASS/COMPLETED/heading progress/off tail; Right not launched.
PC last admitted CONTINUING request2/report218512/elapsed31; receive timestamp
unlogged because START first-reply trace already populated. KEEP3/4/5 sent53ms
apart, no first trace replies; asynchronous heartbeat protocol needs no per-KEEP
ACK.148ms health_received guard triggers UNCERTAIN15:11:34.759307Z; exact H/check
clock/gap not retained (conservative gap148–169.849ms, not an exact170ms claim).
Later STATUS218632 reached Bridge and was republished/acceptedRX218668/refresh3,
so whole central STATUS outage not supported; publisher autonomous/cache means
PC KEEP delivery still unproven. Bridge UDP-send, packet arrival/PC filters versus
scheduling not localized.8 focused fake-only retained-source tests PASS.
PC fail-closed STOP/owner STOP/CLOSE attempts precede supervisor ABORT15:11:34.800070Z;
SIGINT cleanup actual STOPPED218737. Motion stop_ms not retained; conditional
source-based central bound218674–218737, not exact duration/physical stop time.
STOPPED55ms before earliest known proof expiry218792 and3768ms before4s cap222505;
proof expiry/limit not initiating stop. Counters stop+1 is C1 idle only, resync+1ARM;
no soft/hard/UART/parser/overflow increments within truncated capture only.
Initial STOP RTT114.730ms <150ms; later ARM/START/cleanup22/19/29ms. No hop timing
or Wi-Fi-interference diagnosis from one spike. Prior Forward/Backward/spokenSTOP
functional closeouts and original ABORTs remain; no resets/tuning/rollback justified.
[Review/timeline](docs/testing/B_LITE_VOICE_TURN_FEEDBACK_SILENCE_REVIEW.md).
No demonstrated production defect; do not patch or increase deadlines. Propose
ONE fresh separately approved Left/Right campaign with unchanged single mic and
manual confirmations/COMPLETED/pause-settled-manual-resume, plus one bounded passive
host UDP pcap covering idle STOP and turns. tcpdump present, NOT EXECUTED. This
records the missing arrival/payload boundary, not a blind retry/general diagnostic
series. [Proposal](docs/testing/B_LITE_VOICE_TURN_FEEDBACK_NEXT_PROPOSAL.md).
Fresh preparation/approval still required; VM remains disconnected. No Codex
hardware/network/mic, firmware/Voice/VAD edit, rebuild/flash/reset/commit/push.
This supersedes approved-not-run notes for the consumed persistent campaign below.


**16December ONE persistent Left/Right powered operator campaign APPROVED, NOT RUN.**
powered_turns_persistent_v3_20261216_01 explicit approval recorded: exactly Turn
Left then Turn Right, separate manual confirmation/central COMPLETED per turn,
one microphone lifetime. Left COMPLETED -> manual /pause -> independent live
settled gate -> RIGHT GATE PASS -> manual /resume -> NEW Right speech/confirmation.
No automatic input/ARM/confirmation/resume/restart or additional movement permitted.
Prepared runbook/scripts/RF4/V3854c032c/VAD/safety guards/deadlines/4s/90deg unchanged.
19 preparation pins/final full mock receipt/15 fake-only software tests,62 V3
source hashes/clean checkpoint/tag, RF4 artifacts/receipts/model/binary reverified;
original965 files unchanged, fresh pc empty, execution markers absent. No new mock
campaign needed for unchanged scripts. C0 actual USB/live gates remain operator-only.
[All A/B/C commands](docs/testing/B_LITE_VOICE_PERSISTENT_TURNS_RUNBOOK.md):
C0/B/A/C1 VM disconnected; C2 manual VM ON/powered idle; C3 same mic Left/PAUSE/
gate/manual RESUME/Right/QUIT; C4 physical VM disconnect/tail, close A then B,
C5 Home, C6 observations/offline review. Secure fixture/raised wheels/no rider/
independent cutoff ready. Any unexpected behavior: cut/disconnect VM/end/preserve
raw; no retry, recovery/resume after error, extra movement, firmware/runtime/VAD
changes, rebuild/flash/reset/readback/commit/push. No Codex hardware/mic/network
execution. Review actual evidence before further powered tests. Frozen proposal
labels below/in preparation snapshots are superseded only for this exact approval.


**16December powered Backward/active spoken STOP supported independently; remaining-direction campaign ABORT retained.**
301 raw88+45 pairs/904 CLI exit0/905 capture hashes/964 inventoried files verified;
V3854c032c sources62 and RF4 retained identities/artifacts unchanged. Exactly one
BACKWARD starts5→6/generation6/targets−30RPM both, PWM/encoder response; operator
reports successful Backward/motors stopped. Motion13162234→13164609=2375ms;
STOPPED13164616/RTT30.201ms,86ms before proof expiry13164695 and1625ms before4s cap.
ASR Stop sequence5/clipped_tail restrictive STOP supported, distinct /quit6.894s
later; shared mailbox no raw keystroke audit.87 off samples26.751s/85 settled26.115s;
7s gate/operator PASS/PC exit0. No repeated Backward needed.
Left FIRST_EXCEPTION capture/AudioError 'VAD calibration too noisy; lower input
gain/quieter room; no READY': warmup50/startup70of120/cal20of20/reacq0/saturation0,
DCrange257.671875<262.144; noise0.008772369034750559, required0.021930922586876397>
cap0.020. No budget exhaustion/ASR timeout; workers clean exit0, app actual exit2.
Physical energy/noise/gain cause unisolated; no firmware/VAD defect assumed or
threshold change. No Left/Right READY/confirmation/START; Right directory absent.
Original C/left ABORT09:52:15.665274Z remains and subsequent calls blocked.
stops+4=connectivity1+active Voice/Bridge2+quit1; soft+1 post-stop expiry/resync+1ARM,
no new hard/UART/parser/overflow/sample violations. No final normal disconnect
artifact or invented cutoff time. [Closeout](docs/testing/B_LITE_VOICE_POWERED_BACKWARD_CLOSEOUT.md).
New powered_turns_persistent_v3_20261216_01 proposal ONLY Left/Right, exactly2
manually confirmed STARTs; one unchanged persistent mic/calibration lifetime.
Left COMPLETED -> explicit /pause -> independent live off/settled gate -> explicit
/resume -> fresh Right speech/confirmation -> central COMPLETED -> quit/tail/VM
physical disconnect. Supervisor observes only, no input injection/auto ARM/restart.
Focused15 fake-only observer/retained-runtime tests and complete single-mic A/B/C
mock sequence PASS; executable/configuration pins retained, fresh pc empty and
no approval/execution markers. Real initial mic admission remains unverified.
[Complete A/B/C proposal](docs/testing/B_LITE_VOICE_PERSISTENT_TURNS_RUNBOOK.md).
Initial calibration still must pass; no weakening/optimization or automatic retry.
Retain RF4/V3/runtime safety deadlines/4s/90deg/Monitor/PWM. New powered approval
required; VM stays disconnected. No Codex hardware, firmware/runtime/VAD edit,
build/flash/reset/readback/commit/push. All prior failures/checkpoints preserved.
This supersedes approved-not-run notes for the consumed3-trial campaign below.


**16December ONE remaining-direction powered Voice operator campaign APPROVED, NOT RUN.**
powered_remaining_directions_v3_20261216_01 explicit approval recorded: exactly
three ordered trials Backward/Turn Left/Turn Right, one manually confirmed START
and individual fresh settled-state gate per stage. Prepared runbook/scripts,
RF4 artifacts and indoor V3854c032c retained unchanged. Reverified18 preparation
pins/final full-sequence mock receipt,62 V3 sources/clean checkpoint/tag, RF4
artifacts/identity receipts, model/binary and original2958 files; pc parent empty,
execution markers absent. Actual C0 USB/live admissions remain operator-only.
Follow [unchanged complete A/B/C runbook](docs/testing/B_LITE_VOICE_REMAINING_DIRECTIONS_RUNBOOK.md):
C0/B/A/C1 with VM disconnected; C2 manual VM ON/powered idle; C3 Backward/spoken
Stop, C4 Left/central COMPLETED, C5 Right/central COMPLETED; one confirmation each,
settled gates between. C6 physical VM disconnect/tail, close A then B, C7 Home,
C8 observations/offline review. Secure fixture/raised wheels/no rider/cutoff ready.
Any unexpected behavior: cut/disconnect VM/end/preserve raw; no additional movement,
resume/rearm/automatic retry. Fixed600s host capture/90s app budget, motor4s/turn90/
Monitor/communication safety limits unchanged. No Codex hardware, firmware/runtime/
VAD changes, rebuild, flash, reset, readback, commit or push. Review this campaign
before further powered tests. Historical proposal/NOT APPROVED metadata below and
in frozen preparation snapshots is superseded only for this exact approval scope.


**16December focused powered Voice: Forward and ACTIVE spoken STOP functional scope supported; session ABORT preserved.**
969 raw88+45 pairs/2908 CLI exit0/2909 capture hashes and2957 inventoried files verified;
62 indoor V3854c032c sources/RF4 artifacts/receipts unchanged. Exactly one manually
confirmed Forward, generation5/intent3/targets+30RPM both, sampled PI/STBY/PWM and
encoder progression; operator both wheels rotated Forward then stopped on spoken Stop.
Motion11325026→11327697=2671ms; STOPPED11327703, STOP RTT28.913ms. ASR Stop sequence2
publishes priority mailbox immediately before PC STOP; later pre-barrier discard
is owner replay prevention. /quit cleanup ~14.87s later is distinct. Mailbox shares
speech/keyboard enum; speech origin supported by ASR/code/operator correlation,
not a raw keystroke audit. STOP101ms before saved proof expiry11327798 and1329ms
before4s cap. stops+4=C1 idle1+active Voice/Bridge2+quit1; soft+1 post-stop expiry,
resync+1 singleARM; no new hard/UART/parser/overflow/sample violation.
722 off samples223.877s/720 settled samples223.260s. Original fixed300s budget
ABORT/FAIL remains; C4 incomplete, operator reports VM disconnected before C4 but
no measured cutoff timestamp/disconnection marker. Do not invent it or repeat
Forward solely for that procedural gap. [Scoped closeout](docs/testing/B_LITE_VOICE_POWERED_SPOKEN_STOP_CLOSEOUT.md).
No demonstrated blocking runtime/firmware/VAD defect. Remaining Backward/Left/Right
prepared as ONE ordered3START proposal, one independent confirmation/settled gate
per direction; fixed600s host capture/90s app operator budget, no extension/retry,
all motion4s/turn90/Monitor/communications unchanged. Long notes after VM disconnect/
A+B closure. Fresh source/USB/hash preflight and complete mocked script verification;
[all A/B/C commands](docs/testing/B_LITE_VOICE_REMAINING_DIRECTIONS_RUNBOOK.md).
New powered approval NOT granted; keep VM disconnected. No Codex hardware/build/
flash/reset/readback/source optimization/commit/push. Prior ABORT/checkpoints retained.
This supersedes historical approved-not-run/active-spoken-STOP-pending notes below.


**ONE focused powered_spoken_stop_v3_20261216_01 operator rehearsal APPROVED, NOT RUN.**
Explicit user approval recorded in this exact session operator_powered_approval.json;
approved_preparation_review.json reverified62 V3 hashes/clean854c032c, RF4 artifact/
receipt hashes, empty pc parent/absent execution markers, syntax and unchanged
passing full mock sequence. Prepared runbook/scripts/one-START guard remain unchanged.
Manual operator only: follow existing C0→B→A→C1→C2→C3→C4→close A/B→C5→review.
Exactly one Forward/one confirm then say Stop immediately at ACTIVE; after any
STOP/LIMIT/revoke/error quit/cut VM, never Forward again/confirm2/resume/retry.
Fixture secured/wheels raised/no rider/cutoff accessible; powered idle before motion,
physical VM disconnection at end. No Codex hardware/source/VAD/build/flash/reset/
readback/commit/push; this approval covers only this session. Review evidence before
further powered proposals. Historical NOT APPROVED notes below superseded.

**First powered Voice reviewed: original ABORT preserved; first physical Forward observed.**
powered_voice_v3_20261216_01:408 raw88+45 pairs/1225 CLI exit0/1226 capture
hashes verified, V3/RF4 unchanged. Operator confirms both motors correct Forward
after /confirm1; generation3/targets30RPM/PWM/encoder progression supports. No Stop
spoken; Motion10335051→10339051=4000ms, LIMIT/RUN_LIMIT10339059, proof expiry
10339142 later. Expected central cap, not active spoken STOP.75 intermediate
settled samples23.127s. Second fresh Forward/manual /confirm2 -> generation4/
start10363005/ACCEPTED, last capture10363054 ACTIVE. A abort09:05:32.758225 for
deltaSTART2; launcher interruption→PC STOP→central STOPPED10363205. Exact second
Motion stop/tail/freshness margin unrecorded;200ms to result stamp not exact duration.
C4 absent pc/forward/result.json is expected after aborted launcher, not a prep
bug or reason to make PASS. Original ABORT/exit2/status preserved; no final normal
tail/disconnect marker. No spoken STOP transcript in either movement.
stops+4 within capture=idle connectivity1+idle keyboard1+first cap terminal1+Bridge
retireSTOP1; second cleanup STOP post-capture. soft+1 after cap proof expiry,
resync+2 two ARM sessions. Guard correctly detected extra manual intent; runtime
normal LIMIT allowing fresh explicit intent is by design, not automatic restart.
[Review and limits](docs/testing/B_LITE_VOICE_FIRST_POWERED_REVIEW.md).
No demonstrated firmware/runtime/VAD defect warrants change. One fresh focused
proposal powered_spoken_stop_v3_20261216_01 prepared, full mocked C0/B/A/C1–C5/
review PASS, USB/parents/once guards checked; A/client guard source identical apart
from path. NO powered approval present. [Complete A/B/C proposal](docs/testing/B_LITE_VOICE_FOCUSED_SPOKEN_STOP_RUNBOOK.md).
Exactly ONE Forward/one confirm then STOP IMMEDIATELY at ACTIVE; after any terminal
quit/cut VM, never Forward again or /confirm2. No new retry/rearm/guard weakening.
Keep VM physically disconnected pending separate approval; no Codex hardware/build/
flash/reset/commit/push, V3/checkpoints/raw unchanged.

**ONE powered_voice_v3_20261216_01 operator rehearsal APPROVED, NOT RUN.**
Explicit user approval recorded in session operator_powered_approval.json; offline
source/script/artifact/parent/once-marker verification PASS, Voice854c032c clean,
exact RF4 unchanged. Same passing mocked script sequence retained, no rerun needed.
Manual operator only: VM OFF USB/source/B ACK/A/admission/UDP STOP, then one VM ON
powered idle gate, persistent mic ONE confirmed spoken Forward/active spoken STOP
goal, keyboard/cutoff fallback distinguished from expiry/loss/shutdown, settled
output-off/physical VM disconnect/Home/offline review. Secured raised-wheel unloaded
fixture/no rider/independent cutoff immediately accessible required. No auto retry/
rearm, firmware/VAD/build/flash/reset/readback/Codex hardware/push. All power actions
manual; no further powered test before this evidence review.
[Complete approved A/B/C runbook](docs/testing/B_LITE_VOICE_POWERED_V3_REHEARSAL_RUNBOOK.md).

**Spoken indoor V3 VM-OFF CLOSED scoped PASS; one powered proposal prepared/NOT APPROVED.**
spoken_indoor_v3_vmoff_20261216_01 raw1487 capture hashes/1486 CLI exit0/495
88+45 pairs ACK455–949 verified. C2:3 speech-supported Stop/ASR→UDP sequences
(one cancels Forward pending, no confirm/START in130 samples), fourth STOP is
shutdown/keyboard not counted as speech. Shared mailbox reason lacks isolated
keyboard audit; exact transcripts/timing strongly support speech origins, limitation
retained. C3 one PTT spoken Forward confirmed: generation2/targets30RPM both,
STBY1/CCR160,144 sampled; VM absent, no physical motion. Motion8847392→8847596
=204ms; actual STOPPED8847602 before proof expiry8847693, margins97/91ms.
stops+7=idle connectivity1+C2 speech3/shutdown1+active Bridge/RPC2; soft+1 later
saved-proof expiry, resync+1 fresh ARM.140 settled/off samples43.068s. Raw
KeyboardInterrupt retained/intentional operator closure, no ABORT/fault. No VM-OFF
repeat justified. [Precise closeout](docs/testing/B_LITE_VOICE_SPOKEN_VM_OFF_CLOSEOUT.md).
Persistent mic default remains enabled during ACTIVE; PTT C3 did not. Six focused
fake owner tests/default ACTIVE-mailbox check PASS. RF4 and Voice854c032c/V3 clean
and unchanged. Active powered spoken STOP/physical wheel response remain open.
Fresh powered_voice_v3_20261216_01 prepared: USB/source/approval gate, VM-OFF ACK/
telemetry/connectivity then manual VM ON/powered idle, one persistent mic Forward/
explicit confirm/active speech STOP, keyboard fallback/unchanged4s cap, physical
observations, settled tail/manual VM disconnect. Full mocked C0/B/A/C1–C5/review
PASS; proposal preparation defects/mock errors retained/corrected before delivery.
Separate operator_powered_approval.json ABSENT, real hardware markers absent;
[complete powered runbook for review](docs/testing/B_LITE_VOICE_POWERED_V3_REHEARSAL_RUNBOOK.md).
No rider/secured raised-wheel fixture/cutoff required. No source/VAD/firmware/build/
reset/flash/readback/hardware/push; powered needs separate operator approval.

**Indoor VAD checkpoint V3 CREATED; live spoken STOP incomplete; spoken session prepared.**
Voice commit854c032c00259d170a1801d14dff66258f049f2e/tag demo-voice-pc-indoor-v3,
clean worktree. Source archive1020227bytes/101members SHAcd18c6a2…f62f6f4, exact
Git-blob restore/CLI help PASS. V1/V2 tags/archives unchanged; main develop83314ff9
and mixed work/index retained, no push. [Checkpoint/classification/restore](docs/testing/B_LITE_VOICE_INDOOR_V3_CHECKPOINT.md).
Latest live mic actual exit2/90.094081s/operator_budget_expired=true preserved:
intentional supervisor interruption, not spontaneous runtime failure. First exception/
unhandled timeout null, workers exit0; READY69warm/89total/1688 startup rail samples,
noise.002408622/threshold.008/ceiling.020. Correct Forward/Left/Right/Go back pending;
3 LOCAL confirms, Backward pending4 unconfirmed. Sole STOP Ctrl+C/EOF is shutdown,
not spoken STOP.203 software PASS and retained PCM7 utterances/3 STOP retained;
full live spoken STOP INCOMPLETE, no statistical reliability/physical acceptance.
Retain implementation; no extra VAD optimization or broad recognition rerun.
New spoken_indoor_v3_vmoff_20261216_01 pins V3/62 source hashes, fresh pc parent
and once guards; C0 metadata-only Bridge USB stat/fuser before any open, no remap/
ST-Link probe. Full C0/B/A/C1 STOP/C2 live pending→short spoken STOP(no confirm)/
idle spoken device STOP/C3 one PTT spoken Forward+explicit confirm+timer200ms STOP/
C4 tail/C5 Home/review MOCK dry-run PASS, including missing/busy USB/missing parent/
duplicate guards/closed telemetry/unexpected mic-idle START. NOT RUN on hardware.
[Complete operator A/B/C commands](docs/testing/B_LITE_VOICE_SPOKEN_V3_VM_OFF_RUNBOOK.md).
Do not repeat accepted text Forward scope or reuse its old ACK. Preserve deadlines,
VM physically disconnected; powered requires separate approval. No Codex hardware/
recording/firmware/build/flash/reset/readback execution.

**Text VM-OFF session CLOSED: scoped logical text→transport→central START/STOP PASS.**
text_vmoff_20261216_01 actual evidence:866 capture file hashes/865 CLI exit0,
288 raw88+45 snapshot/companion pairs re-decoded exactly, ACK167–454, no ABORT.
One Forward/generation1/targets30RPM both, central START result3463166/Motion
start3463174; stop_ms/Bridge stop_at3463368, actual STOPPED3463374, genuine proof
expiry3463477. Independent STOP109ms before expiry, ACK103ms before expiry;
PC timer send200.399ms, logical Motion interval194ms (not physical STOP latency).
icr_stops+3 = idle RPC STOP1 + active Bridge ICR_STOP/RPC STOP2; comm_resync+1
from fresh ARM/source clearing inherited hold; comm_soft+1 is retained-proof expiry
after STOP, not initiating active revocation.110 settled/off tail samples33.592s.
Only one early active sample2ms after start; PI logical mask3/targets observed,
all sampled STBY/CCR/duty0. No motor/encoder/acoustic/microphone acceptance.
Raw FAIL/INTERRUPTED KeyboardInterrupt preserved; operator confirms intentional
A then B Ctrl+C after completion; no spontaneous error claim. [Closeout](docs/testing/B_LITE_VOICE_TEXT_VM_OFF_CLOSEOUT.md).
Next ONE90s-max offline MockSink mic run prepared, NOT RUN, latest VAD unchanged:
indoor_offline_mic_verify_20261216_01/run_operator.py; source/model pinned, one-run
guard/env/failure cleanup mocked tests PASS. [Exact mic check and later spoken VM-OFF plan](docs/testing/B_LITE_VOICE_INDOOR_MIC_VERIFY_RUNBOOK.md).
No hardware/recording/build/reset/flash/readback by Codex; VM remains absent.
Both checkpoints/all raw preserved; powered/active acoustic STOP/full system remain open.

**ONE text_vmoff_20261216_01 operator session APPROVED; preparation reverified, NOT RUN.**
Operator accepts current bounded indoor VAD as software-tested candidate; retain
implementation/checkpoints, no further VAD optimization. Approval recorded in
text session operator_authorization.json. approved_preparation_review.json verifies
62 Voice source hashes/8 candidate files unchanged, RF4 artifact/receipt hashes,
empty pc parent, absent once/ABORT/capture/client markers, configured paths/env,
8 Bash scripts/7 inline Python blocks. Scripts unchanged from passing full mock
sequence; no redundant rerun. Fresh actual VOICE ACK/current5s admission/UDP STOP,
one text Forward/explicit confirmation/actual START+ACCEPTED/existing200ms STOP,
STOPPED/IDLE/settled tail and offline correlation only. Complete
[approved A/B/C runbook](docs/testing/B_LITE_VOICE_TEXT_VM_OFF_RUNBOOK.md).
No Codex hardware/mic/ST-Link/Wi-Fi/physical UDP/build/flash/reset/readback operation;
VM physically disconnected; no powered/microphone/physical motor acceptance.

**Indoor PCM reviewed; minimal PC calibration fix INSTALLED/203 tests PASS.**
Actual44s WAV SHA c7225a92…bbb6a, measured gain0.19 both ends; old and new policy
already READY84 frames in this take (not prior failure reproduction). Background
P50.00173058/P99.00447689, no post4s saturation. File-only ASR recognizes four
directions/all3 STOPs at.008 and sensitivity.018512; all3 STOPs also at ceiling.020.
Short STOP complete; first.008 STOP capped/tail retained and STOP priority unchanged.
Fix only interactive_audio.py: keep2.5*upper-median, bound to2.5*base(default.020)
by rejection, not clamping; reject any calibration frame>=computed required rather
than fixed base. Prior actual20-frame noise stats now admit; sustained excessive
noise/peak speech/DC/saturation/budgets remain fail-closed.203 full PC cases PASS,
196 retained+7 new; actual PCM/prior-stats fixtures installed. No fresh mic/hardware,
firmware/build/reset/flash/commit/push. Voice HEAD/V1/V2 tags unchanged; uncommitted
patch/source hashes are required, not old clean-worktree/preflight assumptions.
[Closeout and limits](docs/testing/B_LITE_VOICE_INDOOR_CALIBRATION_CLOSEOUT.md).
Separate text_vmoff_20261216_01 initialized/hash-pinned, C0/B/A/C1 STOP/C2 text
Forward+explicit confirm+timer200ms STOP/C3 tail/C4 Home/review dry-run PASS via
mocks; NOT RUN on hardware. [Complete text-only commands](docs/testing/B_LITE_VOICE_TEXT_VM_OFF_RUNBOOK.md).
No mic_idle prerequisite for this separate scope; retain current admission/guards.
Powered remains unauthorized. All old evidence/measurement/checkpoints preserved.

**Latest actual blocker: indoor calibration policy, not startup budget; PCM measurement prepared.**
tooling_continuation_01 UDP STOP actual STOPPED/VOICE/IDLE/active0/empty token,
RTT28.800842ms, then mic FAIL before READY/ASR/START. Warm69+calibration20=89/120,
DC stable, no reacquisition; median.0074048→required.018512>.016. Independent
any-frame>=.008 guard would also reject7/20 frames. Old PCM lacks natural STOP
labels/current-room speech separation; six WAVs analyzed, no production limit chosen.
User now explicitly requests evidence-based mic review, superseding earlier defer
mic advice. [Review/one44s operator PCM measurement/text proposal](docs/testing/B_LITE_VOICE_INDOOR_VAD_REVIEW.md).
Evidence vad_indoor_review_20261216_01 inventories356 prior files. One-take recorder
and file analyzer prepared/tested offline with mocks; NOT EXECUTED on microphone.
Voice source/checkpoints unchanged, no threshold/gain change/firmware/build/flash/
reset/UDP/hardware. Text Forward+explicit confirm+timer STOP proposed separately,
not implemented as a new hardware session and not mic acceptance. VM stays absent.

**C1 tooling defect reviewed/fixed; fresh continuation prepared, NOT RUN.**
USB recovery reached fresh VOICE ACK and admission619688/AP; then run_pc mkdir
pc/udp_stop failed because parent pc was missing, before started.json/Popen/UDP.
63 samples: no START/output/fault, reviewed counter deltas0. ABORT/closed B/A and
raw FAIL/INTERRUPTED unchanged.251 existing files inventoried/preserved.
Only new `tooling_continuation_01/run_pc.py` creates the parent pc idempotently;
per-kind exclusive guards unchanged. Parent pc pre-created; C0 reused, new B/ACK/A
and fresh5s admission required because old processes ended. Stay on existing AP;
C1 skips AP reconnection if already connected. Full B/A/C1–C5/offline script
sequence PASS under mocked device/terminal boundaries, missing-parent/repeat/
closed-telemetry checks PASS. Harness failures separately preserved, not hardware.
[Complete continuation commands](docs/testing/B_LITE_VOICE_V2_TOOLING_CONTINUATION.md).
No firmware/VAD/PC production changes, build/reset/flash/readback/hardware operation;
powered remains unauthorized. Earlier pending recovery states are historical.

**V2 first B attempt: operator USB setup failure BEFORE TX; one recovery prepared.**
Saved Errno2 at serial.open, ACK=false, no local_tx/console RX/capture/pc artifacts.
Original once/ABORT/error/ended/C0 files remain immutable. Operator confirms Bridge
USB now present at unchanged by-path→ttyUSB1/fuser empty. Child
`voice_pc_v2_vmoff_20261216_01/pretx_usb_recovery_01` reuses C0 byte-identical,
retains fresh ACK/current admission and one-attempt guard. Helpers unchanged;
use [recovery B/A/C commands](docs/testing/B_LITE_VOICE_V2_PRETX_USB_RECOVERY.md),
not parent-session commands. Offline hashes/syntax/mock missing-USB/repeat-guard
checks PASS; recovery NOT EXECUTED. No firmware/runtime failure attribution, no
hardware/reset/flash/readback or powered permission.

**Operator now approved ONE V2 VM-OFF session; no reprogramming confirmed.**
Approval recorded separately in the prepared session's `operator_authorization.json`;
original preparation/preflight remains unchanged. Use
[complete operator command card](docs/testing/B_LITE_VOICE_V2_OPERATOR_COMMANDS.md).
Nine Bash entry points package the existing reviewed blocks; helpers unchanged.
Offline hashes/syntax rechecked, no hardware/mic/UDP/Wi-Fi execution. New ACK and
current telemetry still required. One Forward with existing200ms timer STOP only;
no powered permission. The earlier pending-approval notes describe preparation.

**Fresh V2 VM-OFF session prepared offline; NOT RUN.**
Use [V2 operator runbook](docs/testing/B_LITE_VOICE_V2_VM_OFF_RUNBOOK.md),
not the aborted V1 continuation. New evidence session:
`docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_v2_vmoff_20261216_01/`.
Voice HEAD/tag and58 tracked Voice files pinned; retained196-test receipt binding,
Whisper binary/model, RF4 artifact/deployment receipt hashes verified offline.
Existing two session helpers copied byte-identical; all490 prior continuation files
inventoried and preserved. Bash/inline Python syntax checked only. No hardware,
microphone, UDP, Wi-Fi switching, firmware/source changes, build/reset/flash or push.
Operator approval/VM-disconnected/no-reprogramming attestation remains required
before C0→B→A→C1–C4. Fresh actual ACK/current admission required; one AP visit,
idle mic pending/cancel/spoken STOP, one confirmed Forward with timer200ms STOP,
settled output-off tail and offline correlation. Powered testing remains separate.

Local checkpoint completed: `3cf6a8dec29d4907b1e7bbf901452e9f1d7c6d89`; annotated tag
`demo-voice-pc-offline-v2` (tag object `e8de55ab49abad22b1b20a048c1c72c6a0b30346`). Voice worktree clean.
New source archive:325898 bytes/89 members; SHA256
`3f5a5a6eeb1f5891e8c03c8e0d49de25e68ba55ba783bc4f1a5706b77374a1a4`. Exact Git-blob extraction/current CLI help and
separate original dependency/model archive restore PASS. No devices/inference used.
Main handover/status/closeout remain uncommitted; only Voice source checkpoint
was committed. HAND develop/checkpoint and old Voice V1/archive unchanged.
[Checkpoint receipt](docs/testing/evidence/B_LITE/M9_2_VOICE/vad_reacquisition_checkpoint_20261216_01/post_checkpoint.json).

## First action and scope

Read this file and PROJECT_STATUS before doing anything. **Stop microphone/VAD
optimization. Prioritize completing Voice VM-OFF integration.** Current VAD
reacquisition stays. No firmware build/flash/reset, HAND retest, repeated baseline,
new diagnostic campaign or automatic hardware operation. VM physically disconnected.
Operator alone uses one Wi-Fi interface: Home has Internet, wheelchair-b-lite
SoftAP does not. Provide complete A/B/C commands before switching; minimize visits.
Hardware commands are operator-only and require reviewed scope/approval.

Wheelchair repository: `/home/kietnt/Projects/graduation-thesis-wheelchair`, develop.
Voice repository: `/home/kietnt/Projects/graduation-thesis-voice`, feature/voice-whisper.
They share Git objects/tags but have separate worktrees/indexes. Do not accidentally
stage wheelchair mixed/untracked Voice evidence or unrelated test fixtures.
Only the Voice source checkpoint is authorized in this handover task; no push.

## Current candidate and checkpoints

Classification: **software-verified and offline microphone functional-observed,
with environmental calibration limitations**. No statistical reliability,
bounded acoustic STOP latency, physical Voice motion or full safety acceptance.

Current source checkpoint: annotated `demo-voice-pc-offline-v2`, derived from
`demo-voice-pc-offline-v1` commit537a0c5bf3e8c35fd71f75a58cd206f3804d1c60.
Resolve current commit with `git rev-parse demo-voice-pc-offline-v2^{commit}`.
HAND retained: `demo-hand-rf4-observed-v2`, develop83314ff9d1d7a6675589f1b7210e2d74cf1ffd78.
Do not move old tags. V1 Voice archive and HAND archive remain unchanged; source
v2 archive and exact restoration instructions are in
`docs/testing/VOICE_PC_OFFLINE_V2_CHECKPOINT.md` in the Voice repository.

PC verification retained: **196/196 tests PASS**, including28 startup cases/eight
new cases. Implementation hashes still match the retained test receipt; no rerun
was needed for documentation/checkpoint. Pending/barrier, STOP priority, health,
human console/full JSON, mock isolation and fake localhost device tests retained.
No firmware or actual microphone/network operation by Codex in checkpoint creation.

## Actual microphone outcomes; do not relabel failures

Cross-repository evidence root in wheelchair:
`docs/testing/evidence/B_LITE/M9_2_VOICE/vad_reacquisition_20261216_01/`.

- `home_mic_iUe0OZ`: startup FAIL, required noise threshold.0200704463>.016;
  one reacquisition, no READY, exit2. Operator confirms talking relatively loudly
  with another person during this first noisy attempt. This is operator context,
  not measured acoustic causation; genuine noise rejection stays enabled.
- `home_mic_pE59XL`: startup FAIL, calibration not quiet (speech/transient),
  no READY, exit2. Retain separately; do not infer a unique hardware cause.
- `home_mic_NqJwBY`: quieter third session,37.836s. READY, LOCAL MOCK—NO UDP/
  NO MOTOR; warmup67/source startup87 frames(1.74s sample time), zero reacquisitions.
  Forward and complete Go back→BACKWARD each produced one pending. Both expired
  after~10s; no CONFIRM_RESULT/automatic confirmation/START. Incomplete or stale
  Go back results were discarded; they did not grant pending authority.
  LOCAL STOP reason `Ctrl+C/EOF`, App exit2. **Operator explicitly confirms Ctrl+C**;
  both workers exit0, first_exception/unhandled_timeout null, no FAIL_CLOSED.
  Post-shutdown health text “worker process not alive” is cleanup context, not
  evidence of spontaneous worker failure. Operator reports `/cancle` typo;
  HELP events do not prove `/cancel` execution. This run proves no spoken STOP.

The third run observes quiet-environment startup/recognition, not statistically
measured reliability or successful live reacquisition (count0). The earlier first
attempt did reacquire once then correctly rejected noisy calibration. Automated
coverage establishes bounded logic, not universal microphone startup success.

## Frozen PC behavior

English Whisper tiny.en, v1.8.2 CPU Release, beam5/best5, initial prompt OFF.
Persistent dependency root `/home/kietnt/Projects/voice-whisper-deps/whisper.cpp`.
Model SHA256921e4cf8686fdd993dcd081a5da5b6c365bfde1162e72b08d75ac75289920b1f.
Five intents/11 whole phrases: forward/go forward/go straight; backward/backwards/
go back; turn left/left; turn right/right; stop. No fuzzy/substring/implicit confirm.

Startup: minimum50 warm frames, initial stability by100;10 stable frames then20
quiet calibration frames. Calibration stability loss discards partial calibration
and window, reacquires10 entirely new stable frames then20 new calibration frames.
Fixed absolute120-frame/2.4s source budget, unchanged5s app watchdog; no restart,
renewal or startup audio reaching ASR. All DC/saturation/noise thresholds unchanged.
Quiet until READY; retain volume27%. No more tuning requested.

Preserve explicit10s confirmation, STOP priority,2s original audio age,
independent50ms heartbeat/UDPv2 source-age contract, fail-closed uncertainty,
ASR2s watchdog and only existing bounded idle timeout recovery, Voice4s cap.
Keep human console separate from detailed JSON; no tee for persistent mic.
`--offline-mic --device-profile MOCK_ONLY` creates no UDP authority.

## Firmware and HAND limits (retain exact deployed images)

Final RF4 manifest (wheelchair):
`docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/two_stage_20261215_01/final_manifest.json`
SHA2566316f535774e1f1ecbc0b3f8bf7bb224aed077706714f4eba744867434254025.

| Board | Bytes | Application SHA256 |
|---|---:|---|
| Hand |772608|f5dfbd47b07f862af4a60e8a2fb478f66fa37883b1618f5fa4b05d79bd468550|
| Bridge |811344|d17b297147e03b3f443e7e9ecb009b12225634109a205a5d295e113c61f4e1a3|
| STM32 Option C |38092|1bfef6812cfd4ce18af778609ea82a28e7548d3b69043e16b54783f220e5e647|

Prior full deployment identity PASS is retained/reused, no redundant readback.
STM32 remains final authority. UART120/160/200ms, queue20ms, Monitor startup440ms,
PWM20%, source exclusion, STOP, fault handling and no stale restart remain.
HAND: operator observed correct F/B/L/R, same-hold Neutral/direction transitions,
dead-man STOP; intermittent unexpected STOP persists. Instrumented motor acceptance
incomplete/communication reliability limited. Zero-incident baseline FAIL, both
rehearsal FAIL/INTERRUPTED and passive admission FAIL remain;85–90% informal estimate
is not measured. No rollback, HAND optimization or zero-incident prerequisite.

## Completed VM-OFF Voice scope and next work

Latest hardware session (wheelchair):
`docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_checkpoint_vmoff_continue_20261216_01/`.
Fresh actual VOICE ACK outcome10/selected4/state0, output-off admission/AP PASS.
Actual idle central UDP STOPPED/VOICE/IDLE/active0/empty token, RTT41.441546ms.
154 snapshots: no START/authority/output/hard fault, STOP+1, soft/resync/hard/UART/
parser/overflow unchanged. Microphone then failed startup before READY/ASR;
ABORT.json and capture FAIL/INTERRUPTED remain immutable. No VM-OFF Forward yet.
Pre-ACK startup fragments were retained separately; do not count fragments as
independent physical resets. Unexpected reset/panic after fresh ACK aborts.

Next conversation should prepare ONE short new VM-OFF continuation, not rerun
microphone optimization or the HAND baseline:

1. Offline compatibility/preflight pins v2 commit/source hashes and reuses RF4
   identity. Existing session/preflight hashes reference537a0c5b and MUST NOT be
   rewritten or bypassed. New unique evidence folder; preserve old ABORT/failures.
2. Supply complete Terminal B/A/C commands while on Home Wi-Fi. Open console once,
   fresh actual VOICE ACK; reuse snapshot-only88+45 schema/current5s output-off
   admission. Abort post-ACK reset/panic, mode loss, fault, telemetry/output failure.
3. One AP visit, power save off (`nmcli` accepts disable/2). Reuse completed idle
   UDP STOP result; no redundant campaign. Any necessary new restrictive STOP is
   recorded as a new connectivity action, not a repeated acceptance requirement.
4. Persistent real mic over device UDP: pending then exact `/cancel`, idle spoken
   STOP must receive actual central confirmation, `/quit`. No movement confirm in
   this persistent VM-OFF step; no offline MockSink acceptance substitute.
5. Fresh existing safe gate; one push-to-talk Forward with explicit confirmation
   and existing `--vmoff-check stop` timer200ms. Verify actual central ACCEPTED then
   STOPPED, correlate central start/stop/proof/counters and inhibited settled tail.
   Timer is not measured/guaranteed STOP latency. VM absent, Monitor440ms still
   applies: do not wait for spoken ASR STOP after START, clear faults or bypass it.
6. Return Home, offline/raw closeout. Powered testing needs separate approval.

Main existing runbook `docs/testing/B_LITE_VOICE_CHECKPOINT_VM_OFF_RUNBOOK.md` is
historical/ABORTED; adapt only approved next scope and update hashes into a NEW
session. No stale ACK/authorization reuse. Other references in main repository:
`B_LITE_VOICE_VAD_REACQUISITION.md`, `B_LITE_VOICE_PC_OFFLINE_CLOSEOUT.md`,
`B_LITE_VOICE_PHYSICAL_INTEGRATION_RUNBOOK.md` under docs/testing.

## Resume constraints

Do not run hardware commands automatically. No further firmware/source changes,
rebuild/flash/reset, broad diagnostic campaign, microphone tuning or push is
approved by this checkpoint task. A subsequent task must follow operator approval.
Main worktree has unrelated/mixed uncommitted docs/evidence/test fixtures; preserve
all and never `git add -A`, reset/clean/stash/discard to simplify checkpointing.
