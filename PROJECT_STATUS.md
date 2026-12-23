**24 December — HAND/VOICE practical local checkpoint approved; keep cap30/30RPM, sensors deferred.**
Operator cancels speed/PWM increase; retain Kp4/Ki10 and current accepted images.
HAND motion, both stationary mode transitions and VOICE recognition work per
operator; cap30 improves observed ground traction. Scope remains operator-observed,
not newly instrumented speed/angle/current/STOP acceptance. [Checkpoint and retention](docs/testing/M11_HAND_VOICE_CHECKPOINT_VI.md).
6541file local archive full restore/SHA/mode PASS;30old archives/75historical payloads
intact. Source/artifact pins verified,80native/73JUnit results reused,20focused host
tests freshly PASS. Selective local commits only; no hardware/rebuild/push. Keep
all raw failures and intermittent VOICE/current/thermal/ground-measurement limits.
M12 front/rear obstacle work is deferred; STM32_OBSTACLE=0 remains deployed.

**24 December — cap30 ground traction improvement observed; speed-increase review only.**
Operator reports somewhat faster ground motion and crossing small unevenness previously
not traversable, still too slow. [Scoped observation/current parameters](docs/testing/evidence/M11/final_regression_20261223_01/operator_ground_cap30_20261224.json):
deployed target30RPM, cap30%, Kp4/Ki10, PI20ms; nominal43mm wheel gives0.0675m/s
only if actual30RPM/no slip. Actual RPM/duty/current/temperature unmeasured here.
Cap40/50 artifacts retain target30RPM; no automatic speed increase claim. Motion
configuration and Monitor target contracts currently20..30RPM; target above30 needs
coordinated review/tests, not blind constant/PI adjustment. Keep gains initially;
no speed/cap change, build, flash or ground-current/thermal qualification claimed.

**24 December — operator reports corrective HAND motion and bidirectional stationary switching working.**
Operator confirms HAND moves, HAND↔VOICE switching works both ways, VOICE recognizes
commands. [Scoped operator report](docs/testing/evidence/M11/final_regression_20261223_01/operator_functional_update_20261224.json)
is separate from instrumented acceptance: exact directions, release-STOP timing,
new correlated ACK logs and VOICE powered actuation/ACTIVE spoken STOP were not
supplied in this report. Prior idle_3dl8oolx remains idle/output-off/zero START PASS
with accepted_live0 at that capture; do not rewrite it as fresh Hand-proof PASS.
Next practical scope: essential cutoff/electrical/mechanical and release-STOP readiness,
then short controlled riderless level-ground test on unchanged cap30. No fixed30%
duty/speed claim, no automatic40/50 escalation or sustained stall test. Ground90°,
current/thermal and known VOICE reliability limitations remain; M12 not started.
No new firmware/build/flash/device access, commit or push by Codex.

**24 December — corrective Hand +STM32cap30 deployment identity PASS; functional retest pending.**
STM32 `final_regression_deploy_20261223_01`:40196bytes/full live SHA256
`98f1ba93…56b0527`. Hand `final_regression_hand_20261224_10`:784128bytes/full byte
SHA256 `df235263…7d1c9`;856064byte preservation span PASS for boot/partition/NVS/tail.
Final span assembles198 retained SDK-verified post-write4KiB chunks +11fresh, not an
all-live single-session readback. All190original dirty sectors confirmed; final
session READ-ONLY/no writes, Hand application reset requested only after full PASS.
Bridge unchanged; rollback and all11earlier Hand ABORTs retained. [Consolidated acceptance](docs/testing/evidence/M11/final_regression_20261223_01/deployment_acceptance_20261224.json).
Next current-layout RAM-only VM-OFF output-off/zero-START check, then stationary
reverse short3/outside-Neutral mode regression. Corrected HAND powered efficacy
pending separate approval; operator-reported Android VOICE success remains scoped.
Known VOICE reliability/current/thermal limitations remain; no automatic K0/reset,
new build, commit/push or M12 work. Earlier NOT DEPLOYED notes below are historical.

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

**16December ONE focused powered spoken STOP operator rehearsal APPROVED, NOT RUN.**
powered_spoken_stop_v3_20261216_01 approval saved; source62 hashes/clean V3854c032c,
RF4 receipts/artifacts/empty pc/absent execution markers and exact retained mock
sequence reverified. All scripts/runbook/one-START guard/deadlines unchanged.
Operator manual C0/B/A/C1 with VM OFF, C2 powered idle, C3 one spoken Forward/
one explicit confirm then Stop immediately at ACTIVE, no second movement after
STOP/LIMIT/revoke; C4 off tail/physical disconnect, close A/B, C5 Home/review.
Secured raised-wheel/no-rider fixture/cutoff ready required. No Codex hardware/
firmware/VAD/build/flash/reset/readback/commit/push; no auto retry/rearm. Review this
evidence before any further powered tests. Prior session ABORT remains unchanged.

**16December first powered Voice review: ABORT retained, physical Forward observed separately.**
408 pairs/1225 CLI exit0/1226 capture hashes verified, no sample faults/hard/UART/
parser/overflow increments. Operator confirms both motors correct Forward after
/confirm1; generation3/30RPM targets/PWM/encoder evidence. First Motion10335051→
10339051=4000ms exactly, LIMIT/RUN_LIMIT10339059 before proof expiry10339142;
no spoken Stop. Second fresh Forward/manual /confirm2 -> generation4/start10363005,
sampled ACTIVE10363054; guard detects2 STARTs and ABORTs. Existing app cleanup
Ctrl+C/EOF sends STOP, actual central STOPPED10363205. Second exact Motion stop/
off-tail not sampled; no final physical-disconnect record. C4 missing result.json
expected because launcher aborts without preliminary PASS. Do not erase ABORT or
call entire session PASS. stops+4=connectivity1+idle keyboard1+cap terminal1+Bridge
retireSTOP1 within capture; second cleanup post-capture. soft+1 post-limit proof
expiry, resync+2 ARM sessions. No active spoken STOP accepted.
[Focused review](docs/testing/B_LITE_VOICE_FIRST_POWERED_REVIEW.md).
No demonstrated firmware/runtime/VAD defect; RF4/V3854c032c unchanged. Fresh
powered_spoken_stop_v3_20261216_01 proposal prepared, same one-START guard/client,
full USB/source/B/A/C1–C5/review mocked sequence PASS; real approval absent.
[Complete commands for review](docs/testing/B_LITE_VOICE_FOCUSED_SPOKEN_STOP_RUNBOOK.md).
Next utterance after ACTIVE must be Stop immediately; no Forward again/confirm2
after STOP/LIMIT/revoke. Keep VM disconnected pending separate approval. No
hardware/build/flash/reset/commit/push; all checkpoints/original failure preserved.

**16December ONE powered Voice V3 operator rehearsal APPROVED, NOT EXECUTED.**
powered_voice_v3_20261216_01 explicit powered approval recorded; reverified source/
artifact hashes,62 V3 files/clean854c032c, empty pc/absent execution markers,
Bash/Python syntax and exact retained mocked sequence PASS. RF4/VAD/deadlines
unchanged. Operator manual USB/B ACK/A/current admission/STOP with VM OFF; then
manual VM ON/powered idle, one persistent-mic spoken Forward/explicit confirm/
active spoken STOP goal, classify keyboard/expiry/loss/shutdown/cutoff separately,
settled off tail/physical VM disconnect/review. No rider/secured unloaded raised
wheels/physical cutoff required. [All A/B/C commands](docs/testing/B_LITE_VOICE_POWERED_V3_REHEARSAL_RUNBOOK.md).
No Codex hardware/firmware/build/flash/reset/readback/push; no automatic retry/rearm.
No further powered proposal/test until this evidence is reviewed.

**16December spoken V3 VM-OFF CLOSED — scoped spoken acquisition/STOP/START PASS.**
Source854c032c/V3/RF4 retained;1487 capture hashes/1486 CLI exit0/495 raw88+45
pairs verified. C2 three speech-supported Stop transcripts/ASR timings→actual
STOPPED, including pending cancellation; no confirm/START in130 samples. Fourth
STOP at app exit classified shutdown/keyboard, not speech. Shared-mailbox origin
instrumentation limitation retained, no independent stdin-source proof claimed.
C3 one spoken PTT Forward/explicit confirmation, generation2/30RPM targets both,
sampled STBY1/CCR160,144/PI3. Motion8847392→STOP8847596=204ms; STOPPED8847602
before proof expiry8847693 by97/91ms. stops+7=connectivity1+C2 speech3/shutdown1+
active Bridge/RPC2; soft+1 later proof expiry/resync+1 fresh ARM. No new hard/UART/
parser/overflow, no sample violations/ABORT.140 settled/off tail samples43.068s.
Raw KeyboardInterrupt kept; planned Ctrl+C closure separate. [Closeout](docs/testing/B_LITE_VOICE_SPOKEN_VM_OFF_CLOSEOUT.md).
No repeat VM-OFF needed; active spoken STOP/physical wheel acceptance remain open.
Persistent mic listens ACTIVE by default; PTT C3 does not. Six focused fake owner
tests/default ACTIVE mailbox STOP PASS. No V3/RF4 modification or optimization.
One powered_voice_v3_20261216_01 proposal prepared, all operator script/USB/parents/
markers/env mocked sequence PASS; real powered approval and hardware markers absent.
[Review full powered A/B/C procedure](docs/testing/B_LITE_VOICE_POWERED_V3_REHEARSAL_RUNBOOK.md).
One unloaded raised-wheel Forward, speech STOP goal, keyboard/cutoff fallback,
unchanged4s cap/Monitor440ms, off tail/physical VM disconnect. No rider/ground,
firmware/build/flash/reset/readback/Codex hardware execution/push. Powered requires
separate operator approval; microphone reliability/physical safety not inferred.

**16December indoor VAD LOCAL V3 checkpoint COMPLETE; spoken integration prepared.**
Voice854c032c00259d170a1801d14dff66258f049f2e/tag demo-voice-pc-indoor-v3, clean.
203/203 software tests and retained PCM7 utterances/3 STOP recognized. Actual mic
READY69warm/89total,1688 startup saturated samples handled, noise.002408622/
threshold.008/ceiling.020; all4 directional pending intents observed,3 LOCAL
confirmations. Backward pending4 interrupted by intentional90s supervisor budget:
elapsed90.094081/actual exit2 preserved, exception/timeouts null, both workers exit0.
Live spoken STOP checks INCOMPLETE; sole STOP is shutdown Ctrl+C/EOF. No full
planned mic test/statistical reliability/physical motion acceptance claim.
Current VAD unchanged; no optimization/broad recognition rerun. V1/V2 checkpoint
tags/archives retained; new source archive/restore PASS, no push/main checkpoint
change. [V3 checkpoint/restore](docs/testing/B_LITE_VOICE_INDOOR_V3_CHECKPOINT.md).
New spoken_indoor_v3_vmoff_20261216_01 pins new commit/source hashes, initializes
parents/once markers and prepares USB metadata preflight before console open.
Full mocked C0/B/A/C1–C5/review sequence PASS (including missing/busy USB,
parent/duplicates/stale telemetry/unexpected mic-idle START), real session NOT RUN.
[Complete spoken VM-OFF commands](docs/testing/B_LITE_VOICE_SPOKEN_V3_VM_OFF_RUNBOOK.md).
Fresh ACK/current admission/UDP STOP, live Forward pending→short spoken STOP(no
confirm), idle spoken device STOP, ONE spoken PTT Forward/explicit confirm/timer
STOP200ms/settled tail/offline correlation. Do not repeat closed text Forward
acceptance. No Codex hardware/recording/firmware/build/flash/reset/readback; VM
disconnected, powered needs separate approval.

**16December text Voice VM-OFF CLOSED — scoped logical START/STOP PASS.**
text_vmoff_20261216_01 verified866 raw capture file hashes/865 CLI exit0 and288
decoded88+45 snapshot/companion pairs, ACK167–454/no violations/no ABORT.
Fresh actual VOICE ACK/output-off admission, idle UDP STOP RTT26.281ms; explicit
Forward confirmation→ARM AUTHORIZED30.182ms→START ACCEPTED18.838ms/one generation,
targets30RPM both→3 PC KEEP CONTINUING→timer STOP STOPPED26.408ms/IDLE/active0/token empty.
Motion START3463174→STOP3463368=194ms; central STOPPED3463374. Saved proof3463317
+160 expires3463477: STOP109ms and ACK103ms before expiry.
Independent explicit STOP scoped accepted; PC send interval200.399ms is not
physical stopping latency. stops+3 = idle RPC1 + active Bridge STOP/RPC2;
soft+1 is later saved-proof expiry, resync+1 is fresh ARM/source clearing prior hold.
No new comm_hard/UART/parser/overflow.110 settled/off tail samples33.592s; only
one early active sample/PI3, all sampled STBY/CCR/duty0, no physical motor claim.
Raw FAIL/INTERRUPTED KeyboardInterrupt preserved; separate intentional operator
Ctrl+C closure after completed tail, no ABORT. [Closeout](docs/testing/B_LITE_VOICE_TEXT_VM_OFF_CLOSEOUT.md).
Next one short offline MockSink mic verification prepared/source-pinned/one-run
guard/mock cleanup tests PASS, NOT RUN. Latest VAD retained without optimization;
[mic command and subsequent spoken VM-OFF plan](docs/testing/B_LITE_VOICE_INDOOR_MIC_VERIFY_RUNBOOK.md).
No Codex hardware/recording/firmware/build/reset/flash/readback/commit/push. VM
physically disconnected; mic/active acoustic STOP/motor/powered acceptance remain open.

**16December ONE text Voice VM-OFF operator session APPROVED, NOT RUN.**
Retain accepted software-tested indoor VAD/current checkpoints; no further tuning.
text_vmoff_20261216_01 approval saved; offline preparation reverified:62 Voice
hashes/8 candidate files unchanged, RF4 artifacts/receipts, pc parent empty,
all live/once/capture/client markers absent, paths/env,8 scripts/7 inline Python
syntax PASS. Script hashes unchanged from passing complete mock sequence, no rerun.
Fresh actual VOICE ACK/current admission/UDP STOP → one explicitly confirmed text
Forward/central START+ACCEPTED/existing200ms timer STOP → STOPPED/IDLE/settled
output-off tail → offline correlation. [Exact A/B/C commands](docs/testing/B_LITE_VOICE_TEXT_VM_OFF_RUNBOOK.md).
No Codex hardware/mic/ST-Link/Wi-Fi/UDP/build/flash/reset/readback execution;
VM physically disconnected, powered not approved. No mic/physical motor acceptance.

**16December indoor VAD correction INSTALLED/software+retained PCM verified.**
Actual44s/gain0.19 retained; both old and new startup READY84 frames in this take,
not reproduction of old noise failure. Background P50.00173058/P99.00447689,
no rail samples after4s. Offline ASR recognizes four directions/all3 STOPs at.008
and exploratory.018512; all3 STOPs at ceiling.020 too. Short natural STOP retained;
first.008 STOP capped/blank tail retained separately, no complete-motion claim.
Minimal PC-only fix: upper-median*2.5 retained; default bounded ceiling.020 via
reject, no clamp; peak guard compares to computed threshold, not fixed.008.
Actual prior calibration stats admit; excessive noise/peak speech still reject.
DC/saturation/reacquisition/120-frame2.4s/app5s, owner/confirmation/STOP/UDP/all
control timing unchanged.203/203 PC cases PASS,196 retained+7 PCM/statistics cases.
Voice fix uncommitted over3cf6a8de; both old checkpoints/tags/archives retained.
[Closeout](docs/testing/B_LITE_VOICE_INDOOR_CALIBRATION_CLOSEOUT.md).
Separate text_vmoff_20261216_01 prepared with initialized dirs/current source hashes,
fresh C0/B/ACK/A/admission, UDP STOP then one text Forward/explicit confirmation/
200ms timer STOP/settled tail; complete script dry-run via mocks PASS.
[Text VM-OFF runbook](docs/testing/B_LITE_VOICE_TEXT_VM_OFF_RUNBOOK.md).
Neither new live microphone nor device session run; no firmware/build/flash/reset/
commit/push/physical UDP or powered permission. Historical failures stay unchanged.

**16December latest Voice VM-OFF: UDP idle STOP PASS; mic noise-policy rejection.**
tooling_continuation_01 actual central STOPPED/VOICE/IDLE/active0/token empty,
RTT28.800842ms. Mic failed closed pre-READY/ASR/START: warm69+cal20=89/120,
stable DC182.671875<262.144/no reacquisition; noise.0074048*2.5=.018512>.016.
Seven calibration frames also violate separate any-frame>=.008 criterion.
No exhausted warmup/startup bound; extending warmup/ceiling alone not justified.
Six retained WAVs analyzed; old unlabeled speech cannot establish natural short
STOP recall under current background. No threshold/gain/VAD implementation change.
356 existing session files preserved/hash-inventoried. One44s operator PCM take
prepared with per-frame/threshold-sensitivity analysis, exclusive one-take guard;
mock recorder/PCM/cue/failure tests PASS, no actual microphone/hardware operation.
[Evidence review, exact PCM command and separate text VM-OFF proposal](docs/testing/B_LITE_VOICE_INDOOR_VAD_REVIEW.md).
Text Forward/explicit confirmation/existing200ms timer STOP proposed only, separate
from mic acceptance. Voice checkpoints unchanged; no firmware/build/flash/reset/
UDP execution or automatic retry. Current task supersedes old mic-defer advice.

**16December Voice V2 C1 host preparation defect fixed; continuation NOT RUN.**
USB recovery got actual VOICE ACK/admission619688/AP, then missing pc parent caused
mkdir pc/udp_stop FileNotFoundError before PC client Popen/UDP.63 snapshots zero
START/authority/output/fault, reviewed counter deltas0. Preserve original ABORT,
closed B/A and raw FAIL/INTERRUPTED;251 prior files inventoried unchanged.
New tooling_continuation_01 pre-creates pc and adds idempotent parent mkdir only
to host launcher; per-kind exclusive guards retained. Same session_support/gates/
deadlines; C0 reused, fresh B/ACK/A/admission needed. Stay on AP, no repeat switch.
Focused offline suite runs real B/A/C1–C5/review scripts with mocked device/client/
terminal boundaries: complete sequence, missing parent, duplicate guards and closed
telemetry rejection PASS. Harness failures saved separately. No firmware/VAD/PC
production change, actual mic/UDP/Wi-Fi/hardware execution/build/reset/flash/readback.
[Full continuation commands](docs/testing/B_LITE_VOICE_V2_TOOLING_CONTINUATION.md).

**16December Voice V2 B failed before TX: missing Bridge USB, operator setup error.**
Errno2 at serial.open, ACK=false; no local_tx/console RX/ACK/capture/pc artifacts.
Original once/ABORT/error/ended and completed C0 preserved. Operator confirms USB
now connected, unchanged by-path→ttyUSB1/fuser empty. Exactly one child recovery
`voice_pc_v2_vmoff_20261216_01/pretx_usb_recovery_01` prepared, NOT EXECUTED;
C0 reused byte-identical after current hashes checked, same helpers/gates/deadlines.
Offline Bash/Python syntax and mocked missing-USB/second-attempt rejection PASS.
[Recovery B then A/C commands](docs/testing/B_LITE_VOICE_V2_PRETX_USB_RECOVERY.md).
No firmware/Voice runtime failure, hardware acceptance, reset/flash/readback/build
or powered permission. Parent failed attempt remains failed; do not erase its guard.

**16December ONE Voice V2 VM-OFF session OPERATOR APPROVED, NOT RUN.**
Operator confirms Hand/Bridge/STM32 not reprogrammed since verified deployment.
Session `voice_pc_v2_vmoff_20261216_01` records approval separately; original
preflight/evidence retained. Nine Bash entry points package reviewed commands,
same two helpers byte-identical, same gates/deadlines. PC58 source hashes and
490 previous files rechecked; Bash/inline Python syntax PASS, no hardware/mic/
UDP/Wi-Fi operation. C4 safe tail precedes operator closing A/B, then C5 Home.
[Complete A/B/C commands](docs/testing/B_LITE_VOICE_V2_OPERATOR_COMMANDS.md).
No powered approval or new hardware result; earlier pending approval superseded.

**16December Voice V2 fresh VM-OFF integration PREPARED OFFLINE, NOT RUN.**
New `voice_pc_v2_vmoff_20261216_01` pins3cf6a8de/demo-voice-pc-offline-v2 and58
tracked Voice files. Retained196-test receipt/source binding, RF4 artifacts and
deployment receipts, Whisper binary/model hashes verified offline; no test rerun.
Two existing session helpers copied byte-identical;490 original continuation files
preserved/inventoried. Full A/B/C commands syntax checked; operator approval and
fresh VM-disconnected/no-reprogramming attestation precede one manual session.
Fresh actual VOICE ACK/current5s admission, one AP visit, pending/cancel/idle spoken
device STOP then one explicitly confirmed Forward with existing200ms timer STOP,
settled output-off tail and offline review. No new hardware acceptance, source/
firmware changes, mic/UDP/device execution, build/reset/flash/commit/push.
[Prepared V2 procedure](docs/testing/B_LITE_VOICE_V2_VM_OFF_RUNBOOK.md).

**16December current Voice candidate: software-verified/offline microphone functional-observed.**
Third quieter run home_mic_NqJwBY reached READY (87 source frames, reacquisitions0),
Forward and Go back→BACKWARD pending; both10s confirmations expired/no automatic
confirm or START. LOCAL STOP is Ctrl+C/EOF; operator explicitly confirms Ctrl+C,
App exit2 retained; workers exit0/no first_exception/unhandled_timeout/FAIL_CLOSED.
Two earlier home_mic_iUe0OZ and home_mic_pE59XL calibration FAILs preserved.
Operator reports loud conversation during first noisy failure; environmental
calibration limitations remain, no statistical reliability/acoustic STOP bound or
hardware motion acceptance. Retain VAD unchanged;196 PC tests verified against
current source, no redundant rerun. New local source commit3cf6a8de/tag demo-voice-pc-offline-v2
preserves bounded reacquisition and latest evidence; old Voice V1/HAND RF4 tags
and archives unchanged. Next priority: fresh-session Voice VM-OFF integration,
updated v2 source hashes, fresh VOICE ACK/snapshot gates and one AP visit. Do not
restart microphone optimization or resume old ABORT. No hardware/firmware/build/
flash/reset/push. [Complete handover](CODEX_HANDOVER.md).

**16December bounded VAD calibration reacquisition IMPLEMENTED;196/196 PC tests PASS.**
RF4 continuation closed narrowly: fresh actual VOICE ACK/output-off admission/AP
and idle central UDP STOPPED/VOICE/IDLE/active0/empty token (RTT41.441546ms) PASS.
154 samples: no START/authority/outputs/hard fault, STOP+1, soft/resync/hard/UART/
parser/overflow unchanged. Mic startup failed closed before READY/ASR: first
calibration frame expands DC window281.1>262.144 PCM. Exit2, ABORT and raw capture
FAIL/INTERRUPTED preserved; no movement or complete Voice integration acceptance.
Approved PC-only fix discards partial calibration on stability loss, requires10
new stable frames+20 new quiet calibration frames, within original absolute120
frames/2.4s source-time budget and unchanged app5s startup watchdog. No restart,
threshold/deadline/ACTIVE/grammar/confirmation/UDP/heartbeat/4s-cap change.
28 startup cases and full196 PC regressions PASS, synthetic/fake audio and localhost
only;8 new cases, previous188 retained with obsolete immediate-failure expectation
updated to approved reacquisition. Exact new failure uses recorded statistics,
not raw PCM replay. Real microphone after-fix validation remains pending.
HAND/Voice tag objects and archives unchanged; PC fix is uncommitted after frozen
Voice537a0c5b baseline. All490 original continuation files verified unchanged.
Next: ONE short Home-Wi-Fi offline MockSink microphone check, volume27%, VM
physically disconnected. Do not reuse aborted session or its old PC source hashes.
No actual microphone/hardware, firmware/build/flash/reset/commit/push by Codex.
[Closeout/fix/tests and exact offline command](docs/testing/B_LITE_VOICE_VAD_REACQUISITION.md).

**16December one VM-OFF Voice continuation PREPARED; no new hardware result.**
Original checkpoint-preflight session startup fragments, actual VOICE ACK and
console closure preserved byte-for-byte. Its closed ACK is not a live admission.
New `voice_pc_checkpoint_vmoff_continue_20261216_01` reuses completed PC preflight
and RF4 deployment identity, with one new console open/fresh actual VOICE ACK,
separate pre-ACK anomaly record, existing snapshot-only capture/5s Voice gate,
UDP STOP, mic pending/cancel/idle spoken STOP and one confirmed VM-OFF Forward
with existing200ms timer STOP. Post-ACK reset/panic, mode loss, fault, telemetry
failure or output violation aborts; per-session host interlock interrupts the
unchanged PC CLI. Powersave validation accepts disable/2; device deadlines unchanged.
Commands prepared for operator only, Home C0→B→A then one AP visit→Home review.
VM physically disconnected throughout; no powered permission or new acceptance.
HAND RF4/PC Voice checkpoint refs and production sources unchanged. No firmware,
build/flash/reset/readback/HAND retest/hardware execution/commit/push.
[Complete continuation commands](docs/testing/B_LITE_VOICE_CHECKPOINT_VM_OFF_RUNBOOK.md),
[retained preparation](docs/testing/evidence/B_LITE/M9_2_VOICE/vmoff_continuation_prep_20261216_01/README.md).

**16December VOICE PC CLOSED — functionally validated offline with real microphone.**
Latest alias88.518s: READY/four intents with easier aliases,6 successful LOCAL
confirmations,2 LOCAL STOPs. Exit2 follows Ctrl+C/EOF STOP/operator Ctrl+C, no
fatal worker failure; preserve exit2 unchanged. Prior456s/7m36 run exit0 with17
pending/14 local confirms/one idle ASR timeout recovery.188 PC/1228 Java checks
retained and source hashes verified; no more recognition optimization requested.
Do not infer physical motors/statistical accuracy/bounded acoustic STOP latency.
Current PC checkpoint537a0c5b/demo-voice-pc-offline-v1 is local on feature/voice-whisper;
HAND83314ff9/demo-hand-rf4-observed-v2 unchanged. Source/tests/config/Whisper binary/
libs/source/tiny.en+evidence preserved in85771481-byte local archive SHAaf939bf3…343d9,
3329 members full restore/help PASS; Git tag alone needs separately copied archive.
Next prepared manual VM-OFF runbook pins new PC hashes and reuses existing RF4
Hand772608/Bridge811344/STM Option C38092 deployment identity. Home C prepare,
B actual VOICE ACK, A snapshot-only capture (no new readback), one AP visit for
UDP STOP/idle microphone STOP/one bounded confirmed logical command+timer STOP,
then Home offline review before separate powered approval. No firmware changes,
HAND retest/build/flash/reset or hardware commands by Codex. Existing safety and
mode/central authority/freshness/Monitor/STOP gates remain mandatory.
[PC closure/checkpoint](docs/testing/B_LITE_VOICE_PC_OFFLINE_CLOSEOUT.md),
[complete exact A/B/C procedure](docs/testing/B_LITE_VOICE_CHECKPOINT_VM_OFF_RUNBOOK.md).
All historical failures/evidence retained; earlier next-optimization notes superseded.

**16December Voice functional runtime preserved; exact aliases installed, prompt stays OFF.**
Actual home_mic_m4fytb App exit0/456s/94 transcripts/17 pending/14 successful local
confirmations, one timeout recovered,4 local STOP events/no FAIL_CLOSED. No physical
STM32/motor acceptance inferred. Functional PC baseline archived before edits:
64 members/356776 bytes, SHAabe5a4ef…29007cf, full empty-directory restore PASS.
Six exact aliases added =>11 whole phrases/five intents; easier forms Forward /
Go back / Left / Right / Stop. Core parser/session/worker/recovery/VAD/timeouts/
transport unchanged; no fuzzy/substring matching, incomplete/stale authority or
auto confirmation. Negation/conflicts still rejected as whole transcripts.
Installed --prompt supported,14 saved-WAV trials: accepted Forward2/2 baseline
vs1/2 prompt (comma rejected),0/5 negative candidates each, median1.100/1.194s;
no accent dataset/clear benefit, prompt disabled.188 PC cases PASS (178 retained+
10 alias cases), Java shared-parser1228 checks PASS; localhost simulation only,
no new dependencies/build/actual microphone/physical UDP/firmware operation/
commit/push. HAND RF4 checkpoint and all evidence unchanged. Next ONE short
2–3min operator Home-Wi-Fi offline MockSink alias check, volume27%, VM disconnected,
then existing Voice physical-integration preparation with separate gates.
[Audit/baseline/results](docs/testing/B_LITE_VOICE_ALIASES_CLOSEOUT.md),
[exact offline command](docs/testing/B_LITE_VOICE_ALIASES_RUNBOOK.md).
Earlier notes below are historical where superseded.

**16December final PC Voice runtime installed;178/178 full relevant PC regressions PASS.**
Actual offline mic home_mic_4nEfZL reached READY/four intents/spoken STOP/five local
confirmations, then inference2s timeout; original FAIL retained. Slow CLI cause
unknown. New typed timeout requires bounded kill/reap proof and owner validation:
exactly one idle/current-PC-no-authority recovery, pending/old audio invalidated,
new quiet boundary/fresh speech+confirmation; ACTIVE/ARM/START/uncertainty/repeated/
worker/capture failures still fail-closed. No auto motion/replay/worker restart or
relaxed deadlines. Actual in-place RECORDING/RECOGNIZING/PENDING-currentID/STOPPED/
BLOCKED and brief rejection/incomplete feedback preserve typed input/full JSON.
Pre-roll200ms, endpoint200ms/cap2s/startup and Whisper options unchanged otherwise.
Nine saved-PCM benchmark runs: greedy~60ms gain on tiny sample, no-fallback no
clear benefit; retain beam5/best5/English tiny.en.178 cases include all previously
omitted48 UDP/device cases on localhost simulation/existing host binary only.
No new actual microphone, physical UDP/device, firmware edit/build/flash/reset,
commit or push by Codex. HAND checkpoint83314ff9/demo-hand-rf4-observed-v2 and
all previous evidence preserved. Next one~6-minute operator offline MockSink mic
acceptance Home Wi-Fi, volume27%, VM physically disconnected, then review.
[Findings/results](docs/testing/B_LITE_VOICE_FINAL_RUNTIME_CLOSEOUT.md),
[exact command/procedure](docs/testing/B_LITE_VOICE_FINAL_RUNTIME_RUNBOOK.md).
Earlier next-step notes below are historical where superseded.

**15December Voice startup failure REPRODUCED; bounded PC-only correction installed.**
Actual400ms fixture8fffb53c… has full-negative saturation/DC−32768 and recovering
DC−5411 at400ms; original frame20 median390.937 PCM/required.029826>.016 reproduced.
Hardware/driver origin and complete settling time remain unknown. New candidate
warm-up minimum1s, valid trailing200ms DC/saturation/stability, qualification by2s
or fail; original400ms noise calibration follows. Noise threshold.008/2x/2.5 and
startup5s/watchdogs/UDP/confirmation/heartbeat/Voice4s unchanged. Calibration
speech/transient and lost stability still fail closed; warm/calibration audio
never enters Whisper/pre-roll. Full first-cause/AUDIO_STARTUP stats in JSON,
quiet human console preserved.105 installed no-network tests PASS (85 retained+
20 new), including failed PCM, sustained saturation/noise, speech, short voiced
energy/STOP mailbox, pending/barriers/health/TTY. No actual microphone/UDP/build/
firmware/hardware/commit/push by Codex.133-case suite retained;48 UDP/device cases
not rerun here. Next one operator offline MockSink mic run Home Wi-Fi, volume27%,
VM physically disconnected; no old startup-only diagnostic campaign.
[Fix/results/exact command](docs/testing/B_LITE_VOICE_VAD_STARTUP_FIX.md).
All previous FAIL/raw PCM and RF4 HAND checkpoint remain unchanged. Earlier
no-reproduction findings below describe the prior separate recordings only.

**15December RF4 HAND checkpoint: exact deployed pair + STM32 Option C retained.**
Hand772608/f5dfbd47…, Bridge811344/d17b2971…, STM3238092/1bfef681…;
deployment identity PASS; physical functionality observed, instrumented motor
acceptance incomplete, communication reliability limited. Baseline FAIL, both
rehearsal FAIL/INTERRUPTED and passive admission FAIL remain unchanged. No V1
redeployment; existing V1 checkpoint/archive preserved. Local tag
`demo-hand-rf4-observed-v2` is an evidence/source/artifact checkpoint, not new hardware
acceptance. Ongoing PC Voice/micro/VAD is excluded and remains in the working tree.
[Checkpoint scope and safe restore](docs/testing/DEMO_HAND_RF4_CHECKPOINT.md).
Older pending-flash/rollback/deadline notes below retain historical scope.

**15/12/2026 — actual offline Voice startup FAILED; retained PCM does not reproduce calibration rejection.**
Operator home_mic_svr6X2 failed capture/AudioError before READY; preserve FAIL.
Copied original5s mono16k PCM16 WAVs unchanged into vad_pcm_calibration_20261215_01
with SHA256/conditions/full frame DC/RMS. Both pass unchanged production Segmenter:
first400ms upper-median RMS54.781/45.415 PCM; required.008. Rejection requires
upper median>209.7152 PCM (required>.016). Silence spike419.863 alone is tolerated;
all12 complete silence calibration windows pass. Raw5120/640 and odd read splits
reconstruct identical frames. Actual loud speech window rejects as designed.
No evidence-backed warm-up/threshold correction yet; original failed stream was
not saved and its first20 statistics were absent. Calibration/thresholds/worker
health/UDP/grammar/confirmation/deadlines and all RF4 firmware unchanged.
9 retained/synthetic PCM tests+85 existing no-network PC tests PASS; original133
suite untouched/earlier full PASS retained, no UDP cases rerun under this task.
Short synthetic voiced gating is not actual spoken STOP acceptance; median-only
calibration cannot universally identify brief speech amid quiet input.
Next proposed operator action: ONE bounded startup-only capture via unchanged
capture_worker, saving exact20 decision frames/statistics/first error; Home Wi-Fi,
volume27%, VM physically disconnected, no UDP/Whisper/boards/motor authority.
Proposal only; Codex has not executed microphone or any hardware/network commands.
[PCM findings and exact manual command](docs/testing/B_LITE_VOICE_VAD_PCM_REVIEW.md).
No production change, build, flash, reset, commit or push. Prior notes below are
historical where superseded; HAND closeout/RF4 identities remain unchanged.

**15/12/2026 — PC-only Voice runtime/usability correction installed;133 PC tests PASS.**
Production code is in `/home/kietnt/Projects/graduation-thesis-voice`, not only /tmp.
Blank/known non-speech no longer cancel pending or advance barriers; conflicting
speech cancels, repeated identical speech does not renew10s, original2s age and
STOP/cancel/expiry/START/resume barriers retained. Worker health uses one deadline
and exports first exception/process/timing; human console owns stdin/redraw,
full JSON evidence uses an exclusive file and bounded nonblocking writer.
DC-removed RMS/hysteresis/voiced qualification/bounded quiet calibration added;
endpoint200ms/clip2s are microphone-validation candidates, clipped tails cannot
create movement. Explicit offline MockSink rejects UDP and creates no socket;
local confirmation never claims STM32 ACCEPTED/ACTIVE. Automated tests used
synthetic PCM/fake ASR, PTY, localhost peers and retained logs; no actual microphone
run by Codex or new measured audio/physical STOP latency.133=114 retained+19 new.
UDP transport/device protocol/core/grammar/audio backend and RF4 firmware/artifacts
remain unchanged; both original microphone attempts/raw failures preserved.
Next operator step is Home Wi-Fi, VM physically disconnected, no boards/network
needed: [offline microphone procedure](docs/testing/B_LITE_VOICE_MIC_RUNTIME_RUNBOOK.md).
Historical RF4 PC-source compatibility receipt no longer pins updated PC modules;
do not reuse its old source hashes/interactive tee commands for a new hardware visit.
Fresh hardware integration preparation follows actual offline microphone review.
[Implementation/results](docs/testing/B_LITE_VOICE_MIC_RUNTIME_CLOSEOUT.md).
No firmware build/flash/reset/hardware test/commit/push. Earlier status is historical
where superseded by this PC-only update.

# GRADUATION THESIS — PROJECT STATUS

**15December HAND workstream CLOSED; next priority VOICE physical integration.**
Final HAND classification: **Physical functionality observed; instrumented motor
acceptance incomplete; communication reliability limited.** Operator-observed
F/B/L/R, Neutral STOP/same-hold transitions/release STOP retained separately from
instrumented results; informal85–90% is not a statistically measured rate.
Latest passive capture_q6y6f0tb:289 pairs raw-word/JSON verified,872 file hashes/
869 successful CLI records; no new START178→178/generation178 unchanged, all
sampled authority/intent/drive/STBY/CCR/PI/duty/fault/FIRST_FAULT0, inhibited1.
One hold at tick12522888/ACK621/line114; six Bridge-origin retirements, stops+6,
soft+2/resync+6; hard/UART/parse/overflow/recovery deltas0. Capture COMPLETE stays
COMPLETE; passive admission FAIL/no instrumented motion per operator. Historical
START178 and old timestamps are not178 accepted functional trials. Original
zero-incident baseline FAIL and both rehearsal FAIL/INTERRUPTED preserved.
Retain deployed RF4 Hand772608/Bridge811344/STM Option C38092; V1 rollback canceled.
No more HAND optimization/admission wrappers/baselines/retests or diagnostic work.
[HAND closeout](docs/testing/B_LITE_HAND_RF4_WORKSTREAM_CLOSEOUT.md),
[raw verification](docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/rf4_workstream_closeout_20261215_01/verification.json).

VOICE current-artifact offline compatibility verified: exact RF4 manifest6316f535…,
three BIN hashes, Bridge Voice/UDP entry-point sources match deployed build;
159 STM sources match Option C, common ICR core/header retained; current real PC
repository grammar/confirmation/UDPv2/KEEP50ms pure checks PASS without sockets.
Persistent whisper.cpp1.8.2/tiny.en checksum + CPU Release config verified. Existing
RF4 Voice native host evidence retained, not represented as current hardware PASS.
Next MANUAL-only staged visit: Home preparation/B actual VOICE ACK/A exact STM
readback capture, one SoftAP visit for UDP STOP connectivity, actual persistent
mic five-intent PENDING/cancel + idle spoken STOP, then one confirmed spoken
Forward using existing --mic --vmoff-check stop timer200ms, all with VM OFF.
Do not wait for ASR STOP after VM-OFF START: unchanged Monitor440ms can correctly
trip; timer avoids human wait but cannot guarantee latency under packet loss.
Actual central START/STOP/timestamps/output-off/no fault must be reviewed offline.
Return Home once for review and separate powered approval; second visit for one
persistent-mic powered Forward/spoken STOP. Current HAND zero-incident acceptance
is NOT a prerequisite; own Voice mode/source/freshness/confirmation/Monitor gates
remain mandatory. No historical firmware paths, build/flash/reset/K0 or auto replay.
All exact commands/network return instructions prepared before leaving Home;
VM remains physically disconnected pending procedure review/approval. No hardware,
microphone/network operation, firmware edits/build/flash/reset/commit/push by Codex.
[Updated exact A/B/C plan](docs/testing/B_LITE_VOICE_PHYSICAL_INTEGRATION_RUNBOOK.md),
[offline compatibility receipt](docs/testing/evidence/B_LITE/M9_2_VOICE/rf4_integration_preparation_20261215_01/verification.json).
Earlier HAND follow-up/admission work instructions below are historical/superseded.

**15December operator decision — RF4 RETAINED; V1 rollback/redeployment CANCELED.**
Current Hand772608/f5dfbd47…, Bridge811344/d17b2971…, STM Option C38092 retained.
Operator independently reports actual F/B/L/R, both wheels correct direction,
Neutral STOP and four directions within one dead-man hold, plus release STOP.
These are physical operator observations without synchronized capture, NOT
instrumented functional acceptance. Informal85–90% success impression has no
trial count/statistical basis and is NOT a measured acceptance rate. Unexpected
stops while tilted/held, often in first seconds, remain reported/unresolved.
[Separate observation record](docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/rf4_operator_observations_20261215_01.json).
Original zero-incident120s baseline remains FAIL. Both capture_tl44e_53 and
capture_gk7s9b5h remain original FAIL/INTERRUPTED. Second has107 verified raw
pairs/START0/output0/fault0; Bridge STOP8252859 precedes failure tick8252900 by41ms,
672ms after accepted VM_ON. Proof age136/RX age100 below deadlines, but comm_hold1,
accepted_live0/old-session report; no PAUSED because fresh-source gate failed.
VM-related causality unproven; no new firmware root-cause claim.
Stop firmware optimization and rehearsal-wrapper development. Next proposal uses
unchanged hand_v2_capture.py, natural operator gestures and passive snapshot88+
companion45; no cue-driven sequence or zero-incident requirement over full test.
Functional collection qualification proposed as three newest fresh READY/released
pairs, stable session/source and progressing proof, outputs0/fault0; checked VM-OFF
and again powered-idle before fresh Neutral press. This is a NEW scoped procedure
for approval, not a changed result for earlier10s/120s gates. No authority/deadline
or firmware safety changes. Unexpected active STOP/incident requires release,
physical cutoff and terminate; no re-arm/retry. Preserve successful segments and
all communication incidents separately; offline raw-word + operator correlation
required for each supported function. No measured physical STOP latency/full
safety/ground acceptance. Proposed session not executed; VM remains physically
disconnected until procedure approval. After sufficient scoped HAND evidence and
review, immediately prioritize existing Voice physical integration with current
RF4 artifact identity. No new wrapper, build/flash/reset/hardware/commit/push.
[Exact passive C/B/A commands and offline review](docs/testing/B_LITE_HAND_RF4_PASSIVE_FUNCTIONAL_RUNBOOK.md).
Earlier wrapper-development/fallback recommendations are superseded; all old
artifacts/evidence and V1 checkpoint retained unchanged as historical records.

**15December RF4 bounded idle requalification wrapper COMPLETE — HOST PASS; new rehearsal NOT EXECUTED.**
Retain deployed Hand772608/f5dfbd47…, Bridge811344/d17b2971…, STM Option C38092;
no firmware changes/build/flash/reset or hardware access. Original120s zero-incident
baseline remains FAIL. First limited rehearsal capture_tl44e_53 remains original
FAIL/INTERRUPTED:65 raw pairs, START/authorization/generation/output/fault0,
Bridge STOP6459267 occurred12.268s after admission tick6446999; session …23d6→…23d7,
stops+1/resync+1/soft+0, already fresh READY in last sample. No VM_ON ACK recorded;
physical VM state has no sensor evidence. C rejection was stale-age rejection;
old live_status still VM_READY exposed a short stale-permission race.
Operator approved bounded idle requalification and operator-only race correction.
New wrapper publishes PAUSED/ABORT before cue processing; explicit abort latch,
admission epoch and frozen ACK references are checked independently by C and A.
VM_ON records physical power only. Initial VM-OFF10s + NEW post-power10s live
qualification and operator-observed stationary wheels required before PRESS cue.
Idle retirement can pause only with fresh released source/current session,
no authority/intent/START/generation change and verified inhibited outputs/fault0.
Renewal requires explicit REQUALIFY_OFF/ON physical acknowledgment; max2 within
one fixed90s budget from first live pair, never extended by pause/session change.
Strict abort stays locked from first PRESS cue through F/B/L/R/F and both release
tests; no automatic motion recovery/re-arm. Stale source/telemetry/unsafe output,
hard fault or uncertain physical conditions always require release/cutoff/abort.
All raw counters/incidents/sessions retained; canceled stale cues cannot make
physical switching atomic. Fresh manual press and STM authority still mandatory.
24 focused device/audio-free host tests PASS, including captured failure replay,
epoch/ACK races, queue metadata, publication-before-audio, budgets and full sequence.
New unique bounded_idle_rehearsal_once_20261215_01 evidence path; no hardware PASS.
Keep VM physically disconnected until operator reviews updated procedure. After
successful scoped rehearsal plus physical/offline review, prioritize existing Voice
physical integration under its hardware approval. Full safety/ground/loss scopes
remain unverified; Bridge STOP producer unresolved. No commit/push.
[Exact C/B/A and offline review](docs/testing/B_LITE_HAND_RF4_LIMITED_REHEARSAL_RUNBOOK.md).
Older NOT EXECUTED/strict-abort-for-all-idle statements below are historical.

**15December RF4 LIMITED POWERED HAND REHEARSAL separately approved; NOT EXECUTED.**
Retain deployed Hand772608/f5dfbd47…, Bridge811344/d17b2971…, STM Option C38092.
Original zero-incident120s capture_06y6734t remains FAIL:335 pairs, soft+1,
resync+2/stops+2 and two Bridge-origin retirements; first failed sample index130,
tick2844861/comm_hold1 precedes saved-proof expiry2844934. No unintended START or
sampled hard fault/output; live proof median44/max82ms, service max6/residence3ms.
Both STOP producers remain unresolved; RF4 hardware full stability NOT accepted.
Operator authorizes ONE unloaded wheels-raised functional rehearsal through a
separate admission gate: live exact STM identity, actual HAND ACK, ≥10 consecutive
host/STM seconds READY/released-valid/Neutral/off/fault0/hold0 with advancing
accepted source/proof, stable session/counters. Original baseline gate unchanged.
New operator-only wrapper reuses existing frozen88+45 capture; bounded speech
cues/abort warning and state checks, no motion/VM/reset APIs. F→Neutral→B→Neutral
→L→Neutral→R under one held press, active release STOP, one fresh press/FORWARD
and final active release/physical cutoff. Any unexpected retirement/incident/fault
aborts; no auto re-arm/retry. Manual physical observation remains mandatory;
polling/audio cannot replace VM cutoff or establish measured STOP latency.
Focused wrapper host checks PASS; no new firmware build or hardware access.
No hardware functional PASS yet. After scoped review, prioritize existing Voice
physical integration under separate approval; full safety/ground/30s/loss pending.
[Exact A/B/C + offline review](docs/testing/B_LITE_HAND_RF4_LIMITED_REHEARSAL_RUNBOOK.md).
Earlier powered-blocked/baseline-pending instructions below are superseded only
for this separately approved limited rehearsal; zero-incident FAIL is preserved.

**15December RF4 DEPLOYMENT CLOSED — Hand and Bridge MAC/WRITE/FULL BYTE IDENTITY PASS.**
Hand flash_hand_en_2bxux exact772608/f5dfbd47…d468550; all3 readback regions checked.
Bridge recovery readback_bridge_pl2mf0zk:145 file hashes,138 chunks/contiguous
coverage,10 reused chunks(boot25984+app294912) and128 missing live reads519504
bytes verified; complete boot25984/partition3072/app811344 SHA d17b2971…1f4e1a3
byte-identical. Prior Bridge write exit0/all3 digests and original failed
flash_bridge_6ukaxa1o logs/chunks verified and preserved unchanged. Identity is
verified prior chunks + live missing reads, NOT all-live reread, startup or
communication acceptance. Actual STM32 was not accessed; Option C38092 artifact
retained. No Codex hardware/flash/reset/build/commit/push in this review.
Bridge expected still in RAM stub per recovery record; no live inspection.
Operator now approves MANUAL ONLY one Bridge application reset/startup8s, then
existing runbook sections2–3: actual HAND ACK, STM32 identity/READY, one120s VM-OFF
released-Neutral baseline and existing offline gate. Gate is byte-for-byte unchanged.
Runbook section0 pins RF4 identity and verifies application ELF prefix1becc5d01…,
MAC/peer and existing ready marker; no trace ARM/first-incident/cold-boot/retry.
Skip completed deployment section1. Home Wi-Fi, VM physically disconnected,
Hand released/Neutral throughout. Powered HAND remains BLOCKED until reviewed
baseline PASS + separate powered approval. No Hand/STM reset or reflash/build.
[Deployment closeout](docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/rf4_deployment_closeout_20261215_01/verification.json),
[approved startup and baseline sequence](docs/testing/B_LITE_HAND_TWO_STAGE_RUNBOOK.md).
Earlier NOT FLASHED/deployment-pending notes below are historical; runtime pending.

**15December selected final HAND RF4 two-stage architecture — SOFTWARE/HOST/TARGET BUILDS PASS, NOT FLASHED.**
Latest deployed callback candidate808832/9c2 passed identity but quiet baseline
capture_r7lup4tw failed:334 raw pairs verified, soft415→422/resync/session+7,
STOP455 unchanged, no new START/UART/parse/overflow/hard fault, service max5ms.
Callback correction removed synthetic STOP; accepted round-trip proof still expired.
No further incremental callback/diagnostic campaign; operator approved RF4 option B.
Hand–Bridge challenge120ms/4 entries, strictly post-challenge sample/CRC/boot/session/
seq; Bridge validates RF source then attaches genuine current STM32 UART proof.
No cached-command KEEP, MAC callback ownership or arrival-time source renewal.
Fixed20/40ms latest-state publication; source expiry invalidates/requires release.
UART120/160/200/20, STM Option C38092, V2 classifier/calibration/Neutral/stationary,
Hand30s/Voice4s, PWM/PI/Monitor and Voice UDPv2/PC remain unchanged.
166 focused normal/sanitized host executions PASS. Conditional lost-STOP output-
inhibition bound308ms (clocks0.99..1.01, quantization2ms each, central service≤20ms);
NOT measured physical STOP/WCET. Hand772608 SHAf5dfbd47…d468550 built once.
First Bridge811296/83b87b software-rejected: stopped source proof needed for K0 in
central FAULT. Minimal Bridge-only binding-marker correction host-reproduced/
verified; operator approved one additional build. Final Bridge811344 SHA
d17b2971…1f4e1a3 PASS. Total Hand1/Bridge2(1rejected+1corrected)/STM320 builds.
Fresh released input reaches central in FAULT; actual fault latches/K0/reauthorization
unchanged, no automatic START. All old artifacts/raw/V1 tag/archive preserved.
Current hardware remains Hand771360/Bridge9c2/STM38092 until separate deployment.
Next only after separate approval: manual Hand-only then corrected Bridge-only
MAC/flash/full readback, VM physically disconnected; one120s released-Neutral
baseline and unchanged zero-new-incident offline gate. Reviewed PASS plus separate
powered approval required for one unloaded raised-wheel V2 rehearsal. No Codex
hardware/flash/reset/commit/push performed. Powered HAND blocked; Voice physical
integration deferred until HAND stable. V1 preserved fallback, not selected path.
[Closeout](docs/testing/B_LITE_HAND_TWO_STAGE_CLOSEOUT.md),
[RF4 contract/bound](docs/protocols/B_LITE_HAND_RF4.md),
[final manifest](docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/two_stage_20261215_01/final_manifest.json),
[operator runbook](docs/testing/B_LITE_HAND_TWO_STAGE_RUNBOOK.md).
All older candidate/pending-architecture/first-incident instructions below historical.

**15December confirmed Bridge STATUS callback-timeout STOP mechanism; targeted correction BUILT, NOT FLASHED.**
Stackfix identity/startup/HAND ACK/ARM/export passed operator hardware session.
114-word trace checksum +502 raw snapshot/45-word companion pairs verified:
reason1/detail1, timeout at50ms despite fresh released-Neutral RX. Bridge STOP
central7048697 precedes proof expiry7048734 (=7048574+160) by37ms. Over capture
soft/resync/STOP/session each+12, START0, no new UART/parse/overflow/hard fault;
service max5ms. Physical reason for delayed/missing RF callback remains unproven.
Bridge-only app now separates STATUS callback timeout from application freshness:
keep original single TX ticket/buffer until matching completion, continue RX/STOP;
API submission errors/integrity still STOP/fault. No fabricated proof/callback,
retry or deadline increase. Genuine proof/source loss still revokes centrally;
late callback cannot re-arm. Exact STM Option C38092/Hand771360/Voice/common/RF/
logger retained.122 focused normal/sanitized host executions PASS; one Bridge
build808832 SHA9c2a7283…3f33df, exact effective config; no C warnings.
Candidate NOT FLASHED/hardware-validated. Preserve806384/failed trace/Stackfix/V1/
raw. Next separate manual Bridge deployment approval, one VM-OFF120s readiness
baseline, then reviewed PASS + separate powered rehearsal approval. No new
first-incident session/cold-boot campaign. Powered HAND remains blocked; Voice
hardware deferred. No Codex hardware/reset/flash/commit/push performed.
[Correction closeout](docs/testing/B_LITE_BRIDGE_RF_CALLBACK_CLOSEOUT.md),
[manifest](docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/rf_callback_recovery_20261215_01/final_manifest.json),
[operator runbook](docs/testing/B_LITE_BRIDGE_RF_CALLBACK_RETEST_RUNBOOK.md).
Older unresolved immediate-STOP/deployment-pending notes below are historical.

**15December Bridge Stackfix deployment CLOSED — PRIOR WRITE + MAC + FULL IDENTITY PASS.**
Offline recovery __7r1rql3 verified all file hashes,46 chunks/contiguous coverage,
23 reused chunks +23 missing live reads91008bytes, boot25984/partition3072/app808832
byte-identical. App SHAce99b123…69dce2,MAC38:3e:51:cb:11:dc,manifest/source/write
provenance exact; all earlier FAIL evidence retained. Identity combines cached
prior reads + missing live reads, not full all-live reread or runtime acceptance.
Bridge expected still in RAM stub; no live inspection by Codex. User authorizes
MANUAL ONLY one Bridge application reset and one VM-OFF startup/first-incident
session. Existing runbook now starts with single esptool RTS pulse/8s boot log,
then actual HAND ACK/STM identity+READY/trace ARM. No flash/build/new helper,
Hand/STM38092 reset or powered. Original STOP unresolved; communication acceptance
and powered HAND still BLOCKED. Hardware commands not executed in this review.
[Deployment verification](docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/bridge_readback_closeout_20261215_01/verification.json),
[operator sequence](docs/testing/B_LITE_BRIDGE_FIRST_INCIDENT_RUNBOOK.md).
Older incomplete/deployment-pending statements below historical.

**15December second no-reset attempt FAILED; final ROM/stub readback authorized MANUAL ONLY.**
Operator o01faaqd USB opened but invalid packet0x46/no MAC/no new reads; do not
retry no-reset. User now authorizes Bridge-only ROM reset + standard RAM stub,
fresh MAC and missing-region reads only. Existing inspect/execute byte logic
reused with short inline connector; no helper/firmware edit/build. Exact manual
Terminal C block has one default_reset connection/attempt,MAC before RAM upload,
23 missing reads/91008bytes,180s bound,all3 cached+live identity hashes,independent
evidence, no flash/erase/reset peers or powered. Connector syntax/mocked ordering
checked only; Codex MUST NOT execute this hardware block. After complete identity
report, startup/first-incident remains a separate step; no auto app reset/run.
[Final ROM readback commands](docs/testing/B_LITE_BRIDGE_FINAL_ROM_READBACK.md).
Previous failures/raw retained; full identity is still INCOMPLETE until operator result.

**15December approved ONE readback-only attempt STOPPED/INCOMPLETE; no retry.**
Recovery readback_bridge_4lbw1vj3: configured Bridge serial by-path missing
(FileNotFoundError/SerialException) in execution environment; port never opened,
no live MAC/no new flash reads.23 previously verified chunks copied to separate
recovery evidence; both original FAIL folders/all56 input hashes unchanged.
No write/erase/reset/upload/rebuild or other-port attempt. Full identity remains
INCOMPLETE; cannot infer current stub/physical connection state. Startup/first-
incident require separate approval and powered HAND remains BLOCKED. Stop here.
[Recovery result](docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/bridge_trace_stackfix_20261215_01/readback_recovery_once/readback_bridge_4lbw1vj3/result.json).

**15December stackfix partial deployment: prior WRITE PASS, full byte identity INCOMPLETE; no reflash.**
First flash_bridge_g_1ant4d failed read_mac/no write. Second853i38fg verified MAC,
bridge_1 write exit0/all3 digests/addresses/sizes PASS. Boot25984 and22 app32768
chunks (720896/704KiB prefix) byte-identical; installed esptool4.13 header/digest
model changes no bytes. App87936 bytes[0xC0000,0xD5780) and partition3072 at0x8000
still unread; failed25 payload excluded. Original FAIL folders/statuses preserved.
Existing resume helper is Hand-only. New Bridge readback-only tool/offline plan/
9 fake-reader tests PASS; no hardware execution. One controlled no-reset attempt,
same38400 baud/existing stub, single port/MAC before23 missing4KiB reads,total91008
bytes,180s hard bound; no retry/reset/stub upload/flash/erase. If existing stub
unavailable, STOP INCOMPLETE. Recovery output separate and links prior write;
PASS only after full3-region byte+SHA identity. Historical reused chunks remain
explicit; not an all-live readback. No firmware/build/Hand/STM32/Voice change,
no hardware/reset/commit/push. VM OFF/powered blocked. Do not rerun flash or
startup/trace workflow yet; readback leaves stub running without application reset.
[Exact recovery commands/review](docs/testing/B_LITE_BRIDGE_STACKFIX_READBACK_RESUME.md).
Older NOT FLASHED/deployment-next wording below is historical; identity remains incomplete.

**15December diagnostic startup regression fixed in software; one Bridge build PASS, NOT FLASHED.**
Failed diagnostic808832/2da0ad47… deployed/full-readback PASS then4 explicit
bridge_trace stack overflows/SW_CPU_RESET, no HAND ACK/arm/trace. Exact deployed
ELF7956c70a1… decodes canary hook/context switch. Root: Xtensa StackType_t uint8,
logger_stack[1024] actually1024 bytes; host uint32 shim masked the defect. Old
logger frame608 plus nested/port work. New real4096-byte allocation/assert,
private static record456/line100 and scalar helper scratch. Target frame608→48,
checksum496→48,line496→64; compiler analysis NOT measured runtime HWM. Canary
still enabled, config unchanged. Console now aborts panic/intact reset loops
before missing-ACK timeout, saves raw/no retry.50 focused evaluations PASS.
Only firmware bridge_trace.c changed; STM Option C38092/Hand771360/Voice/common/
RF/communication/deadlines/STOP priority unchanged. One Bridge BIN808832 bytes,
**new SHAce99b123…69dce2** (same size as failed candidate, distinct hash/manifest).
Original Bridge806384/failed808832/V1/all raw and artifacts preserved. No hardware/
reset/flash/commit/push. Next separate manual Bridge-only deployment approval,
VM physically OFF, one startup+first-event session via existing updated runbook.
Powered remains BLOCKED; original Bridge STOP cause unresolved by startup crash.
[Stack-fix closeout](docs/testing/B_LITE_BRIDGE_TRACE_STACKFIX_CLOSEOUT.md),
[new manifest](docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/bridge_trace_stackfix_20261215_01/final_manifest.json),
[updated operator runbook](docs/testing/B_LITE_BRIDGE_FIRST_INCIDENT_RUNBOOK.md).
Older NOT FLASHED/4096-byte allocation claims below are historical; old allocation was1024.

**15December Bridge first-incident trace implemented/67 focused evaluations/ONE Bridge build PASS; NOT FLASHED.**
New diagnostic-only candidate808832 SHA2da0ad47…5057d5. No C warning; existing
SDK5.4.1 BT Kconfig visible-if warning only; effective CONFIG equals old Bridge.
Explicit once-per-boot trace arm in HAND/READY/released Neutral; freeze first
STOP/parser/RF suspension/line/fault producer plus session/STATUS/Hand/RF callback/
timeout/recovery context.114words456bytes; static one-slot queue/logger4096bytes
at idle priority, finite15chunks+BEGIN/END/checksum only after UART submission.
STOP ordering/production behavior/deadlines/Voice unchanged.34 actual-app trace,
24 retained old/new scenarios,7 decoder,2 exporter evaluations PASS; host fake
IO/RTOS, no physical overhead/latency claim. Existing Option C38092/Hand771360/
common/RF/Voice sources exact; old Bridge806384/V1/all artifacts/raw preserved.
No STM32/Hand build or hardware/reset/flash/commit/push. Separate deployment
approval required: manual Bridge-only MAC/full readback VM physically OFF;
one A+B released-Neutral first incident retained automatically (max120s after
ARM, context180s), no fast response/cold-boot loops or powered continuation.
After one hardware trace, prioritize concrete correction or explicit fallback.
Communication baseline/powered HAND still BLOCKED; Voice hardware deferred.
[Closeout](docs/testing/B_LITE_BRIDGE_FIRST_INCIDENT_CLOSEOUT.md),
[manifest](docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/bridge_first_incident_20261215_01/final_manifest.json),
[exact operator runbook](docs/testing/B_LITE_BRIDGE_FIRST_INCIDENT_RUNBOOK.md).
Earlier trace-NOT-IMPLEMENTED statements below are historical.

**15December Option C38092 DEPLOYED/full readback PASS; communication baseline FAIL; powered BLOCKED.**
capture_7gk3hg5c:334 raw88+45 pairs/all1003 CLI verified. Exact original gate
line20 fails at snapshot181/tick172310/comm_hold1 (outputs/START/hard faults0).
STM span119431ms: soft8→16(+8),resync9→17(+8),STOP7→15(+8),session+8;
UART38 unchanged/parser0/overflow0,accepted+5865/rejected+41. Preserve actual
Option C scheduling improvement: service max4/RX3/residence3ms, pending29/left1,
64-byte max/tail0; no observed SERVICE/residence cause. Not MCU WCET/full safety.
Seven cached new expiries follow Bridge-origin STOP23–56ms and original beacon
+160; no intervening snapshot proves every STOP retired before expiry. Strong
saved-proof diagnosis, but initiating-vs-retired phase not uniquely observable;
soft9 overwritten,soft8 prebaseline. Post-expiry fresh old-session RX rejects
correctly. Bridge STOP producer/RF suspension/parser subtype and immediate
pre-STOP qualification are missing; do not assume a Hand/central freshness bug.
22 focused core characterization evaluations normal/sanitizer PASS, including
counterexample showing ambiguity; no production edit/target build or device/
reset/flash/commit/push. Exact Option C/Hand771360/Bridge806384/Voice/V1/37524/
37980/raw/artifacts preserved. No revert, RX tuning, deadline/counter change or
powered retry. Proposed next: bounded Bridge-only first-STOP provenance trace,
not implemented; needs scope/deployment approval, not another generic baseline.
[Hardware review](docs/testing/B_LITE_HAND_OPTION_C_FRESHNESS_HARDWARE_REVIEW.md).
Earlier NOT FLASHED/conditional-powered progression statements are historical.

**15December approved Option C COMPLETE: STM32 software/focused host/ONE BUILD PASS; NOT FLASHED.**
Fixed64-byte RX with original per-byte time/error/residence guards; full effects
on decoded packets, revocation/error and normal control boundaries. Already-off
unauthorized state avoids repeated PI-stop but still checks actual CCR/STBY for
unexpected output. No new queue/cached authorization or deadline change. Same98
bytes over2 service calls: UART-owner full restrictions200→6, PI-stop410→22.
76 focused normal/sanitizer executions PASS:36 new RX,4 saved37980 characterization,
20 retained HAND,16 UDPv2 actual V2 flags. Synthetic whole-loop workload includes
feedback/publish; genuine residence/service/background overruns still fail-closed.
Host counts/cost models are NOT measured STM32 WCET. Only3 STM32 source/header
files changed; common/Hand/Bridge/Motion/Monitor/PI and builder/capture unchanged.
One isolated powered build38092 bytes SHA1bfef681…e5e647/no warnings; Hand771360,
Bridge806384, V1/37524/37980/raw manifests/statuses/archive/tag preserved by hash.
Current deployed37980 remains rejected powered. No hardware/reset/flash/commit/
push. Next requires separate deployment approval: STM32-only full readback VM
physically disconnected, actual HAND ACK, one released-Neutral120s zero-new-
incident gate, then one conditional raised-wheel natural HAND rehearsal. No extra
cold-boot/diagnostic campaign. Voice hardware deferred; boot-log anomaly/full B2/
ground/standalone and physical efficacy OPEN. Earlier proposal-only notes historical.
[Closeout](docs/testing/B_LITE_HAND_RX_RUNTIME_CLOSEOUT.md),
[manifest](docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/runtime_simplification_20261215_01/final_manifest.json),
[operator runbook](docs/testing/B_LITE_HAND_RX_RUNTIME_RUNBOOK.md).

**15December RX37980 DEPLOYED/readback PASS; readiness functional FAIL; NOT approved powered.**
334 raw snapshot88/companion45 pairs verified: soft+737/resync+736/session+737,
wire STOP+2, no new UART/parser/overflow or sampled START/hard fault. All sampled
latest causes SERVICE; sampled history cannot assign every737 cause. RX max21ms,
service max23ms: allowing RX alone up to20ms leaves no whole-loop budget. Full
restriction/PI-stop work is repeated twice per byte; actual-platform host counts
198/404 for98 bytes versus130/268 for64. Recovery reopens communication then a
new overrun retires another session; fresh in-flight old-session reports reject
correctly. No automatic motion restart. Prior host timing omitted real processing
cost; software PASS did not establish runtime progress. Six focused normal/san
characterization executions PASS, not a corrected firmware/hardware PASS.
Recommend C: STM32-only fixed64 bounded RX with lightweight per-byte safety checks
and full effects at safety/packet/control boundaries; retain all original guards,
timestamps/counters/rearm/Monitor/Voice/Hand/Bridge. Exact scope awaits approval
before implementation; no new production edit or target build.37524 and V1 remain
preserved, neither automatically deployed. Console malformed boot fragments are
separate OPEN evidence, not78 proven resets; first newline-prelude mode ACK worked.
Old37980 powered instructions withdrawn. Voice hardware remains deferred.
[Regression review and proposal](docs/testing/B_LITE_HAND_RX_RUNTIME_REGRESSION_REVIEW.md).
Earlier NOT FLASHED/progression statements below are historical.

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
[Closeout](docs/testing/B_LITE_HAND_RX_FRAME_CLOSEOUT.md),
[manifest](docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/rx_frame_completion_20261215_01/final_manifest.json),
[exact operator runbook](docs/testing/B_LITE_HAND_RX_FRAME_RUNBOOK.md).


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
[Review](docs/testing/B_LITE_HAND_V2_READINESS_COMM_REVIEW.md),
[targeted operator diagnostic](docs/testing/B_LITE_HAND_V2_CAPTURE_INFLUENCE_RUNBOOK.md).


**14December VOICE laptop-only work: PC/focused simulated integration PASS; real mic NOT RUN.**
New operator scope allows PC work alongside HAND; HAND hardware stability remains
the independent powered-admission gate. Reused existing persistent app/UDPv2 and
pinned offline whisper.cpp1.8.2/tiny.en. Fixed a reproduced PC pending-confirmation
bug: fresh ambiguous/unsupported speech now cancels the older pending movement;
stale audio cannot cancel a newer intent. Added rejection/local latency logging.
114 installed-PC tests,48 current-candidate production-C platform tests,16 native
sanitizer executions and2 full app/loopback tests PASS (scripted PCM/ASR, no mic).
VOICE4/turn90/source/confirmation/STOP retained; no shared firmware defect found.
HAND37524/9d837730…4434d5, Hand771360/f1e94cb9…83b838 and Bridge806384/c8ba16ba…47872ba
hashes PASS, protected sources/artifacts unchanged. No target build, board access,
flash/reset/commit/push. Real microphone deferred at operator request; exact laptop
and solo-operator physical commands prepared. Powered Voice STOP/90deg/startup
efficacy/loss-reset/full B2 remain OPEN; existing VM-OFF source-loss gate retained.
[VOICE closeout](docs/testing/B_LITE_VOICE_LAPTOP_CLOSEOUT.md),
[laptop/microphone](docs/testing/B_LITE_VOICE_LAPTOP_RUNBOOK.md),
[physical integration](docs/testing/B_LITE_VOICE_PHYSICAL_INTEGRATION_RUNBOOK.md).

**14December HAND V2 responsiveness candidate: software/host/paired builds PASS; NOT FLASHED.**
No immediate demo deadline; HAND stability first, Voice deferred. Full live Hand V2
identity PASS (all3 regions/no cache); previous UNVERIFIED/rollback-for17:00 advice
below is historical.3272 raw-verified samples: repeated four-direction movement,
including intents1..4 in one session; operator confirms held-deadman4-direction
success. Soft communication events persist, no sampled hard/Monitor/FIRST_FAULT;
unique cold-boot/readiness cause unresolved. Do not claim it fixed or hardware PASS.
Candidate fixes reproduced ordinary direct-transition full revocation: stop/consume
intent, retain qualified control, require genuine NEW Neutral then new direction;
old gesture never resumes automatically. True invalid/release/loss/mode/reset/STOP/
expiry/fault retain full revoke/fresh press. Actual old12/10deg, shared120ms; new
enter14/Neutral12deg, Neutral40ms, direction120ms, sample20/filter80/stationary200
unchanged. Targeted29-word frozen companion classifies first software comm cause;
wire3/snapshot88/Bridge/PC Voice/Monitor/PI/pins/deadlines unchanged. HAND30 per
intent/Voice4/turn90/PWM20percent/startup440 retained. Core11/3571×2, classifier7/
2862×2, UART/output19×2profiles×normal/san=76 and focused safety/default regressions
PASS. One build each: STM3237524 SHA9d837730…4434d5; Hand771360 SHAf1e94cb9…83b838.
Bridge806384/c8ba16ba…47872ba retained, no build. All previous raw files/artifacts/
V1 tag/archive preserved; no hardware/flash/reset/commit/push. Separate deployment
approval required; next2 targeted cold-boot VM-OFF readiness captures then one
conditional raised-wheel rehearsal. No V1 rollback approved.
[Closeout](docs/testing/B_LITE_HAND_V2_RESPONSIVENESS_CLOSEOUT.md),
[manifest](docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/responsiveness_20261214_01/final_manifest.json),
[offline runbook](docs/testing/B_LITE_HAND_V2_RESPONSIVENESS_RUNBOOK.md).


**Operator update14December: demonstration deadline is17:00 Asia/Bangkok.**
Recover HAND V2; rollback to V1 is NOT approved at this time. Next: one full-live
Hand readback (zero cache reuse), then controlled cold boot of all3 boards with
VM physically disconnected, fresh HAND ACK/calibration/Neutral/dead-man/link/
source readiness. Only after baseline passes: one powered wheels-raised rehearsal.
Use existing diagnostics; no repeated broad host campaign. Any concrete software
fix remains targeted; any new firmware deployment needs separate approval.
No Codex hardware/flash/reset/commit/push. Voice mic rehearsal still outstanding.
Older16:00/immediate-rollback recommendations below are superseded.

**Latest14December V2 rehearsal zero-authorization FAIL; Hand identity UNVERIFIED (operator correction).**
STM3236588/858589eb… full readback PASS. Only saved Hand run flash_hand_ds3q9lvy:
write_flash exit0/all3 hashes verified,771232 app at0x10000. Saved boot25984+app
prefix163840 bytes match V2; read at0x38000 failed transport. No second PASS receipt;
prior PASS claim withdrawn. Whole current Hand identity/runtime not established.
815 raw-verified snapshots across2 captures: state0,zeroSTART/outputs, no first/
hard/Monitor fault; UART38 pre-existing/unchanged. Initial623 samples seq0/STOP
counter+1265, later192 seq resumes at06:11:35UTC,STOP+208/soft+3. STOP counter is
protocol/local STOP calls while idle, not motor sessions. HAND mode ACK accepted;
late UART_RECOVERY is not assigned as spontaneous regression, intentional power
cut reported. Physical source/boot/calibration/button/RF qualification remains
unresolved; no motor/PI diagnosis or speculative firmware fix. Retained Bridge
V2-OFF codec/core +V2-ON Hand/STM32 host5 cases PASS; still models RF/boot, previous
host tests missed actual deployment/readiness preconditions. No target build/source
changes. Existing all-live read-only Hand verification procedure validated by2
synthetic host cases; no cache payload reuse, no device access. Then one15s
released-Neutral/cold-boot readiness check; no powered trial before identity+
actual new mode ACK+safe READY. For16:00, prioritize exact V1 Hand+STM32 rollback
if not ready, separate operator deployment approval; keep Bridge/PC unchanged.
[Review](docs/testing/B_LITE_HAND_INTERACTIVE_V2_HARDWARE_REVIEW.md),
[identity/cold-boot/V1 recovery commands](docs/testing/B_LITE_HAND_INTERACTIVE_V2_HARDWARE_RECOVERY_RUNBOOK.md),
[artifact review manifest](docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/hardware_review_20261214_01/review_manifest.json).
V1 tag/artifacts/archive/raw and all failed/interrupted V2 evidence preserved.
No automatic hardware/reset/flash/commit/push. Older NOT FLASHED or assumed full
Hand deployment statements below are historical/superseded by this correction.

**Latest14December HAND Interactive V2 software/host/paired builds PASS; NOT FLASHED.**
Based on verified demo-hand-interactive-v1/31c3c963: continuous qualified control
hold separated from motion intent. Ordinary valid Neutral urgently stops/retires
intent without session rotation; next fresh direction waits for actual stationary
200ms. No500ms Neutral dwell or stale queue. Fresh classifier transition inhibits;
true invalid/release/loss/STOP/mode/reset/fault/30s expiry revoke and require fresh
release+Neutral+press.90deg target consumes held turn; fresh Neutral required for
another. Initial press Neutral publication-slot race reproduced/fixed urgently;
physical~2s cause remains OPEN. Filter120ms/tau80/20ms sampling and all source/
Motor Monitor/PI/PWM/deadlines unchanged. VOICE4/UDPv2/PC/startup assist unchanged.
10 core cases/2723 checks×normal/san,16 coupled Hand→Bridge→actual STM32 UART/output
cases×profiles0/1×normal/san=64, classifier296×2, cap/fault6/54166×2 PASS. Voice33+
interactive6/native32/startup13/3031×2/app safety and V1-default core/Hand/backend
regressions PASS. Exactly one build each: STM3236588 SHA858589eb…ffdb0d;
Hand771232 SHA83bc0586…fe1425. Bridge806384 c8ba16ba…47872ba retained, no rebuild.
Current physical boards remain V1 until separate paired deployment approval;
no hardware/reset/flash/commit/push in task. Exact V1 manifests/artifacts/archive/
tag preserved. New V2 natural transitions/latency/full physical scopes unverified.
[Closeout](docs/testing/B_LITE_HAND_INTERACTIVE_V2_CLOSEOUT.md),
[manifest](docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/software_20261214_01/final_manifest.json),
[manual paired deployment/rehearsal/V1 restore](docs/testing/B_LITE_HAND_INTERACTIVE_V2_RUNBOOK.md).

**Latest14December HAND interactive rehearsal on final36308-byte STM32: deployed/readback PASS; scoped unloaded wheels-raised evidence.**
Operator confirms Neutral+dead-man press+gesture start, dead-man release STOP,
and successive motion sessions without script/board restart. Complete180s capture
1062 raw-verified samples:19 sessions F6/B8/L2/R3, START→STOP217–3831ms, allSTOPPED,
authority/outputs/PI off and settled. Both encoder speed channels/output recorded.
No sampled hard/Monitor/encoder/first fault; UART39 pre-existing/unchanged, parse/
overflow0. Soft communication113→154(+41), resync+52/hard0: availability remains
imperfect;7 share STOP poll intervals, but all19 saved STOPs precede160/200ms
freshness deadlines. Do not attribute every STOP to communication loss or a
specific input without packet/button timing. Original early19-row idle capture
FAIL/INTERRUPTED retained; termination cause not confirmed, no firmware fault.
HAND usability: release+Neutral+fresh press for each new direction; cannot hold
through Neutral. Initial~2s Neutral wait cause OPEN. No hardware30s expiry or90deg
completion demonstrated; no new Voice/microphone/startup-assist acceptance.
Frozen final36308 SHA20640400…9640607 and35820 c561 rollback preserved; no source,
build, regression, hardware/flash changes in review. Local checkpoint/tag
`demo-hand-interactive-v1` authorized, no push. Ground/standalone/full B2/safety,
controlled active loss/reset and Motor A efficacy remain OPEN/deferred.
[HAND rehearsal closeout](docs/testing/B_LITE_HAND_INTERACTIVE_REHEARSAL_CLOSEOUT.md),
[offline review](docs/testing/evidence/DEMO_HAND_INTERACTIVE/session_20261214_01/hardware_review.json).
Older NOT FLASHED/next-deployment statements below retain their historical scope.

**Latest14December final interactive raised-wheel demo package software/host/one STM32 build PASS; NOT FLASHED.**
Approved HAND30s per authorized source session/intent, VOICE4s, fixed budget through
same-held-intent direction changes; no mode-wide timer or automatic renewal.
Existing90deg targets retained for Hand/Voice turns; Voice incomplete turn timeout
strict. Only opted-in HAND/Voice F/B normal expiry off/retire +200ms stationary/
1000ms settle is nonfault terminal; Monitor/encoder/time/comm/settle faults retain
priority. Default/legacy Motion strict TIMEOUT retained, source120/160/200/startup
440/PWM20percent unchanged. Retain A-only Voice FORWARD assist, original35820-byte
c5613f36…ddf2cca artifact/manifest unchanged as rollback. Bridge/Hand/common/PC UDPv2
unchanged; no timestamp-window/clock redesign. Hand actual firmware does NOT rearm
while button held through Neutral: release+Neutral+new press after retirement.
Successive commands need no scripts/reset/reflash. New PC persistent actual mic:
separate capture/ASR processes, UDP single owner50ms, priority STOP/no confirmation,
fresh movement confirmation/genuine ACCEPTED, bounded queues/stale-audio barriers,
worker failure stops/ceases renewal; /pause /resume and keyboard STOP fallback.
Installed real Voice repo, v1.8.2/tiny.en restored persistent/checksum/CPU PASS.
12 duration/fault cases69256 checks×normal/san, final-macro UART/output0/1×2,
Hand688×2,startup13/3031×2,27 new+83 existing PC,33 retained+6 interactive platform,
strict legacy Motion/PI/current backend gates PASS. Isolation21/27 resolved/test
fixed strictly: root HEAD/current27 configs identical,8 PI consumers/19 exclusions,
5 negative tests/full PI target PASS. Real ASR Stop! smoke/priority + fake-motion
owner40 KEEP50–52ms PASS; synthetic Forward→Far away rejected, not real mic acceptance.
One final powered build36308-byte SHA20640400518ec36a87b76fa3944b1218dc963358ef16aba52cee612309640607,
no warnings, no Bridge/Hand rebuild. Candidate NOT FLASHED/hardware-verified.
[Closeout](docs/testing/B_LITE_FINAL_INTERACTIVE_DEMO_CLOSEOUT.md),
[final manifest](docs/testing/evidence/B_LITE/M9_2_VOICE/interactive_demo_20261214_01/final_manifest.json),
[complete offline interactive/fallback runbook](docs/testing/B_LITE_FINAL_INTERACTIVE_DEMO_RUNBOOK.md).
Next separate approval for operator STM32-only deployment/raised-wheel demo;
no Codex hardware/mic/reset/flash/commit/push. Main demo HAND; no old pulse/batch
campaign or tuning. Motor A efficacy/real mic/physical new30s/full powered safety/
active cross-source STOP/ground/standalone/full B2 pending/deferred. Older notes
below retain their historical scope.

**Latest14December A startup-assist implemented/host-tested/STM32-powered-built once; candidate NOT FLASHED.**
Approved A RIGHT/VOICE FORWARD only:200permille/CCR160 at first permitted PI cycle,
one-shot per authorized generation. End at Monitor A confirmation OR valid fresh
A speed>=target first; no rearm after later speed loss/KEEP. Integral held during
override; immediate current-feedback PI handover/separate A dt preserves B cadence
and prevents double integration. STOP/revoke/mode/fault/off consumes assist.
440ms/Monitor5RPM/60ms/6counts/UART120/160/200/output20percent/4s unchanged.
B/Hand behavior and Bridge/Hand/PC Voice sources/artifacts unchanged;161 protected
hashes match. No cross-coupling/heading/perfect PI tuning. UDPv2 hardware-tested
scope/loss PASS and both-wheel observation retained, no loss-gate repetition.
13 cases/3031 checks normal+ASan/UBSan, actual UART/output profiles0/1×2, existing
PI20/1956944 checks each, backend13/2764 plus Hand/output gates and33 UDPv2 tests
PASS. Historical PI isolation fails fixed21/current27 profile assumption; raw
failure retained, direct logic/current gates PASS, no unrelated test relaxation.
One jobs1 STM32 powered build PASS/no warnings:35820 bytes SHA c5613f36…ddf2cca.
NOT FLASHED/hardware-verified; bounded candidate, not a proved motor fix. No
hardware/reset/flash/commit/push. Current deployed STM32 still old35556-byte image.
Next requires separate deployment approval: powered STM32-only identity/flash/
readback then one secured FORWARD18, sample mismatch/A lead/overshoot, all A/B/C
ready before one Wi-Fi switch. No accepted source-loss repeat or motor tuning.
[Closeout](docs/testing/B_LITE_M9_2_STARTUP_ASSIST_CLOSEOUT.md),
[manifest](docs/testing/evidence/B_LITE/M9_2_VOICE/startup_assist_20261214_01/final_manifest.json),
[future retest](docs/testing/B_LITE_M9_2_STARTUP_ASSIST_RETEST_RUNBOOK.md).
Motor A/MOTOR-STARTUP-01, explicit powered Voice STOP/cross-source STOP/microphone/
full B2/ground remain OPEN. Earlier proposal-only next actions are historical.

**Latest14December UDPv2 hardware: Bridge deployed/readback PASS; source-loss gate scoped PASS; BOTH wheels physically rotated; FORWARD18/STOP incomplete due to Motor Monitor startup fault.**
`flash_bridge_ruu12t6_` verifies exact806384-byte c8ba16ba…47872ba candidate,
Bridge-only; retained powered STM32/Hand unchanged. `capture_hyf2geq0`:533 raw
snapshots/1068 CLI exit0, exact profile2 readback. First confirmation timeout sent
no requests/no START. Real loss START6895899→STOP6896181=282ms,103ms before
beacon160 expiry; actual REVOKED/inhibition and278 safe samples47.512s/no restart.
Required new-contract VM-disconnected loss gate CLOSED within recorded scope;
do not repeat it/old VM-OFF batch. Powered START6943947→FIRST_FAULT6944387=440ms:
origin8 B2_MONITOR/stage4/reason1 STARTUP_FAILURE/status0; output off, PI reasons0.
Saved RX16ms/beacon32ms old at trip, comm_soft98 unchanged/errors unchanged;
Voice remained valid through motor fault, no transport redesign justified.
Operator observed BOTH wheels rotating, A RIGHT slightly slower. Preserve that
physical observation separately from incomplete18-heartbeat/explicit STOP case.
Last active sampled A0RPM/2 forward counts vs B17.142RPM/103; postfault A29/B150
counts include coast, not exact fault counts. Fault wheel mask/RPM-at-trip absent.
Original capture FAIL/INTERRUPTED is actual unexpected fault, not operator Ctrl+C;
only one postfault sample, no long-tail no-restart claim.1136 originals unchanged.
Review-only proposal: Voice FORWARD A-only one-shot startup floor at existing
200permille/CCR160, genuine Monitor confirmation or original440ms end, all STOP/
freshness/Monitor/output/4s guards retained, B/Hand behavior unchanged. Needs
separate software approval; no production change/build/hardware/reset/flash/
commit/push in review. Motor A startup/MOTOR-STARTUP-01 remains OPEN; slight
steady speed mismatch does not require perfect PI tuning for demo.
[Hardware closeout/fault review/proposal](docs/testing/B_LITE_M9_2_VOICE_SESSION_HARDWARE_REVIEW.md),
[offline verification](docs/testing/evidence/B_LITE/M9_2_VOICE/session_hardware_review_20261214_01/verification.json).
Powered explicit Voice STOP/cross-source STOP/microphone/full B2/ground remain OPEN.
All earlier NOT FLASHED/deployment/next-trial notes below are historical.

**Earlier14December software closeout — implemented/host-tested/Bridge-built PASS; NOT FLASHED at that checkpoint.**
Operator approved replacing end-to-end PC proof RPC with UDPv2 ARM/session and a
bounded Bridge publisher. ARM500ms single-use for START/nonmoving; confirmation
and actual central ACCEPTED mandatory. PC generation-stamped heartbeat50ms,
source age300ms from conservative clock anchor, never arrival alone. Bridge50ms
publishes genuine UART proof only while source valid, no per-KEEP result wait.
STOP/expiry/mode/reset/revoke retires nonce/cache, no auto restart. STM32/common/
Hand source/config/artifacts unchanged; UART120/160/200, Monitor/output/source
exclusion/4s limit retained. Pairwise clock model<=1.01 is an assumption, not a
measurement: nominal460/610ms plus20ms STM32 service ->480/630 equal-rate, or
conservative482/632 Bridge-ms under relative drift. No physical STOP/coast claim.
33 actual-UART/platform integration tests,32 native normal/sanitizer executions,
68 PC regressions, backend/old output/Bridge recovery/Hand wire and legacy C UDP
PASS. One Bridge target build806384-byte BIN SHA c8ba16ba…47872ba, same SDK config.
Existing on-board Bridge is still previous c3a0fd29… candidate whose sustained
hardware retest failed; new PCv2 requires the NEW Bridge, no silent v1 fallback.
No hardware/flash/commit/push. New deployment/hardware approval needed before one
essential VM-disconnected source-loss gate and one secured powered pulse, all
A/B/C prepared before one Wi-Fi switch. Do not repeat old VM-OFF batch/powered
trials or tune motor A. Prior raw evidence/statuses remain preserved.
[Session closeout](docs/testing/B_LITE_M9_2_VOICE_SESSION_CLOSEOUT.md),
[manifest](docs/testing/evidence/B_LITE/M9_2_VOICE/voice_session_20261214_01/final_manifest.json),
[concise retest](docs/testing/B_LITE_M9_2_VOICE_SESSION_RETEST_RUNBOOK.md).
Powered Voice/startup A/physical and cross-source STOP/microphone/full B2/ground/
MOTOR-STARTUP-01 remain OPEN. Earlier proposal-only notes below are historical.


**Last updated:** 14/12/2026
**Last confirmed schedule:** Week 10/17 (11/11/2026)  

**Latest14December hardware retest — corrected Bridge deployed/readback PASS; KEEP send cadence demonstrated, sustained powered Voice FAILED/OPEN.**
`deploy_keep_corrected_bridge/bridge_0bvoti0g`: exact corrected824432-byte app,
MAC/full bootloader/partition/app readbacks PASS; STM32/Hand not written. Matching
`powered_keep_corrected_once/capture_1l26dqaq`:1060 snapshots/2122 CLI exit0, exact
retained powered profile2. Trial1 START845755→STOP845917=162ms, proof845757+160;
KEEP3 admitted845803/sequence3/refresh1 despite no PC ACK. KEEP4 PC send50.124ms
afterKEEP3, same START proof; no second admission. PC local proof guard is distinct
from central expiry; cancellation timestamp absent. Exact loss/delay point of
RESULT3 not observable; no unique Wi-Fi/UART/STM32 service root cause established.
Trial2 OPEN RX862480 echoSTATUS862429, RESULT862482; READY deadline862589 leaves
107ms after RESULT. OPEN RTT130.739ms, next START Bridge-local STALE_SESSION,
no new START; session/comm_soft advance, output remains inhibited. READY expiry
fits sampled retirement window; exact retirement tick/first cause not directly saved. Core proof
roundtrip/READY budget remains too tight for demonstrated latency despite async
sender. FIRST_FAULT/Monitor/hard faults0, UART25390/parser2/overflow0 unchanged.
Trial1 STBY/CCR/PI enabled, targets30/30RPM; A transient1 normalized count then0,
B56 counts final. Operator saw neither motor rotate; preserve visual report,
no powered-motion PASS/startup A claim.656 inhibited tail snapshots/no restart.
[Evidence-backed review/proposal](docs/testing/B_LITE_M9_2_VOICE_KEEP_HARDWARE_REVIEW.md),
[verification](docs/testing/evidence/B_LITE/M9_2_VOICE/keep_hardware_review_20261214_01/verification.json).
Stop current powered retries. Proposal ONLY, needs approval: bounded Voice source
session/publisher Bridge+PC, PC generation-age300ms/ARM500ms, central UART160/RX200
unchanged; logical loss bound460ms from last genuine PC source generation (feedback worst610ms from last valid receipt if STOP lost). Explicit trust/bound change, not a scheduler fix.
Target retain exact STM32/Hand/Monitor; no production/deadline edit, build, hardware,
flash, commit/push in this review. Original10504 raw files/statuses preserved.
Prior software Host PASS remains scoped; old NOT FLASHED/next-powered notes below
are historical. VM-OFF accepted scope retained, new contract not implemented or
accepted; powered/full B2/physical STOP/microphone/MOTOR-STARTUP-01 still OPEN.

**Latest14December — KEEP correction Implemented / Host-tested / Bridge-built PASS; new Bridge NOT FLASHED, hardware acceptance PENDING.**
Operator separately approved software-only Bridge+PC correction/tests/one Bridge
build. Bridge bounded issued-proof history4, reply slots4, one UART awaiting+one
queued KEEP;20ms/120ms waits unchanged. PC active CLI now sends KEEP50ms independent
of ACK, max4 outstanding/150ms timeout, genuine received proof only/120ms bound.
Out-of-order ACK cannot roll proof back; STOP/terminal/uncertainty cancels pending,
no auto START/replay. Terminal-only outcome query after retirement never renews
authority. STM32/common/Hand sources and exact artifacts unchanged; no motor tuning.
17 native cases/824 checks normal+ASan/UBSan,16 PC+production-C virtual-network
tests,6 PC legacy tests,68 existing PC regressions,12 Voice backend cases/4280
checks normal+sanitizer, both output-gate profiles normal+sanitizer,35 Bridge
recovery cases×2 and14 valid retained Hand wire frames PASS. Same113ms fixture
revokes synchronous sender; pipeline completes18 KEEP→STOP/one START/no comm_soft.
Beyond freshness budget or request reordering still fails closed; physical latency
origin not localized. One jobs1 Bridge target build PASS:824432-byte app BIN
SHA c3a0fd29d85a745be060b6e80d749c237d65bdcd3ae7996f6e8573e7f424bfc7.
Exact prior SDK config; only existing BT Kconfig warning. No target STM32/Hand
rebuild, flash, hardware access, commit/push. Preserve all raw/interrupted evidence.
[Closeout](docs/testing/B_LITE_M9_2_VOICE_KEEP_CORRECTION_CLOSEOUT.md),
[deployment manifest](docs/testing/evidence/B_LITE/M9_2_VOICE/keep_correction_20261214_01/final_manifest.json),
[one conditional powered retest/complete Terminal C](docs/testing/B_LITE_M9_2_VOICE_KEEP_RETEST_RUNBOOK.md).
Next requires separate operator deployment/hardware authorization: Bridge-only
VM-OFF MAC/flash/full readback then one powered pulse with A/B/C ready before Wi-Fi
switch. Do not use old synchronous pulse wrapper or repeat VM-OFF batch. Powered
Voice/startup A/physical and cross-source STOP/microphone/full B2/ground remain
OPEN; MOTOR-STARTUP-01 separate/untuned. Older pending-software-approval notes below
are historical, as are prior software-only NOT FLASHED assertions for retained
STM32/old Bridge images; this new Bridge candidate is still NOT FLASHED.

**Latest13December KEEP review — power-save-off trial expires after203ms; synchronous PC ACK bottleneck confirmed; PC-only pipelining incompatible with current Bridge contract.**
`powered_ps_off_once/capture_kza5vl_7`,1066 snapshots/2134 CLI exit0 and exact
powered35556-byte readback: START2039514→STOP2039717=beacon2039557+160. Saved
RX2039614+200 is later; comm_soft81→82, FIRST_FAULT/Monitor/hard fault0, UART/parser/
overflow unchanged. Profile2/STBY/CCR/PI/drive enabled, targets+30/+30RPM. Operator
saw motor B rotate, encoder68→135(+67); A no visible rotation, signed−60 unchanged
while active, final−59. A startup issue remains separate/unresolved, not normal.
680 inhibited tail samples/116.297s, no restart. PC sessionf6b9be8a905c4db49b3f3b28dbf2ccb6:
KEEP2 RTT113.045ms blocks next send to113.138ms gap,63.138ms late; next send0.093ms
after ACK. Physical latency origin not localized; power-save-off is operator confirmed.
Production Bridge rejects concurrent KEEP as BUSY and rotates exact-match token
before PC receives ACK; stale-token background sends are unsafe/incompatible.
No production PC/firmware correction implemented. Need separate approval for bounded
Bridge issued-proof/pending handling + PC nonblocking KEEP, retaining all deadlines,
proof/STOP/confirmation/no-replay semantics and exact STM32/Hand. Host regression:
8 C cases/222 checks normal+ASan/UBSan,6 PC tests including113ms spike PASS, proving
current blocker and safety handling, not a corrected sender. All8313 raw files
unchanged during task; old console prefix retained despite pre-task append.
[Review/proposed minimum correction](docs/testing/B_LITE_M9_2_VOICE_KEEP_CONTRACT_REVIEW.md),
[verification](docs/testing/evidence/B_LITE/M9_2_VOICE/keep_contract_20261213_01/verification.json),
[one conditional retest](docs/testing/B_LITE_M9_2_VOICE_KEEP_RETEST_RUNBOOK.md).
No hardware access/target build/flash/commit/push. VM-OFF scoped PASS retained;
powered Voice, both-motor startup, physical/cross-source STOP/microphone/full B2/
ground/MOTOR-STARTUP-01 OPEN. Old power-save-only retry and first-trial instructions
below are superseded; do not repeat current synchronous powered trial.

**Latest13December powered Voice review — START reached powered outputs, then source expiry at205ms; powered acceptance incomplete.**
Already deployed STM32 profile2 `powered_deploy_stm32/flash_icedn9s7` full readback
matches35556-byte SHA63774c70…cdd3. Matched `powered_first_voice/capture_zv89xxx2`
has239 snapshots, PC sessionb259593344654d098321320b064742cd; ACCEPTED/two
CONTINUING then request5 REVOKED. START764738→STOP764943=205ms. Actual active
sample764810 has output_inhibited0/STBY1/CCR100,101/PI mask3, duty125/127permille,
targets+30/+30RPM and signed encoderA−10→−62/B9→67 (finalA−60/B68). Preserve
operator report: no visible motor rotation; no sustained/physical motion PASS.
Exact stopping cause: saved beacon764783+160=764943; last admitted RX764834,
RX200 deadline765034. comm_soft80→81, STOP counter stays83 until later cleanup;
FIRST_FAULT0/Monitor STARTUP/no trip/fault0, UART/parser/overflow counters unchanged.
Not VM-OFF inhibition, Monitor440ms failure,4s limit or planned STOP.136 inhibited
tail snapshots/no restart. Original interrupted captures and all6175 files preserved.
Upstream delay not localized: original log lacks host send/receive times. PC
scheduler is send-based50ms, but synchronous reply wait can exceed remaining109ms
budget after KEEP2 RESULT; no specific Bridge UART or STM32 service defect proven.
Read-only laptop inspection: wheelchair-b-lite profile powersave=default, effective
global wifi.powersave3(enable). This is a correction candidate, not proof of sleep
causing the trial. Shortest continuation: operator sets only this profile to2(disable),
one existing bounded retry with per-RPC timestamps; keep50ms/deadlines/protocol/
Motor Monitor/gains/output gate unchanged. No VM-OFF repetition, rebuild/reflash,
source/helper modification or Codex hardware/configuration change in this review.
[Diagnosis and PC-only next step](docs/testing/B_LITE_M9_2_POWERED_VOICE_EARLY_REVOKE_REVIEW.md),
[verified evidence](docs/testing/evidence/B_LITE/M9_2_VOICE/powered_revoke_review_20261213_01/verification.json).
Powered/physical STOP, active cross-source STOP/microphone/full B2/ground/
MOTOR-STARTUP-01 remain unaccepted/OPEN; active Hand-loss DEFERRED. Earlier
powered-not-yet-deployed/first-trial-permission notes below are historical.

**Latest13December — remaining M9.2 VM-OFF batch scoped Hardware PASS; first powered Voice trial may proceed under existing gates.**
`remaining_vmoff/capture_3zte9zmb`:840 snapshots, exact VM-OFF readback,1682 recorded
CLI calls exit0. Exactly two additional START/generation/request edges1→2→3:
FORWARD Voice silence revokes at2649476=beacon2649316+160 (STOP counter unchanged),
then new confirmed BACKWARD with two KEEP ACKs stops at2663900,40ms before
beacon2663780+160 and136ms before RX200ms. Central STOPPED, full inhibition and604
safe tail samples103.389s/no restart; no physical STOP latency/motion claim.
All samples profile1/output_inhibited1/STBY/CCR0/fault0. UART/parser/overflow/hard
counters unchanged. Console batch_biy72dxy has four accepted mode requests
VOICE→OFF→HAND→VOICE; PC OFF/HAND rejection and idle Voice STOP under HAND agree
with timestamps/sessions, no extra START in any idle/mode/rejection interval.
Original capture remains FAIL/INTERRUPTED; operator Ctrl+C after completed batch
is recorded separately, not firmware failure. All4833 raw originals hashed,
including unchanged previous3142. Startup duplicated/truncated ROM/entry fragments
and32 NULs are retained as a console anomaly, not physical reset counts or a
firmware root cause; normal readiness and four mode ACKs follow. HAND idle soft/
resync incidents remain recorded; no stable-link/root-cause acceptance implied.
VM-OFF adapter gates closed within scope: no repeated successful tests/Hand
mapping/deploy/regression. Operator may proceed to existing one first powered Voice
bench trial, with required STM32-only powered profile/readback (not yet deployed),
VM-OFF/VM-ON-idle baseline and retained fixture/source/cutoff gates. Prepare A=SWD
powered capture, B=persistent console, C=PC before one Wi-Fi switch per session.
No Codex board access/build/flash/helper/source change/commit/push in this review.
[Latest scoped closeout](docs/testing/B_LITE_M9_2_VOICE_VM_OFF_HARDWARE_CLOSEOUT.md),
[powered instructions, section3](docs/testing/B_LITE_M9_2_VOICE_NEXT_SESSION_RUNBOOK.md),
[verified evidence](docs/testing/evidence/B_LITE/M9_2_VOICE/hardware_review_20261213_02/verification.json).
Powered/physical STOP, active cross-source STOP, microphone, active reset/mode
competition, physical90deg/continuous>4s/full B2/ground/MOTOR-STARTUP-01 remain
unaccepted/OPEN; active Hand-loss DEFERRED. Previous pending-batch notes below
are historical; the original FORWARD STOP ambiguity is preserved, with its separate
gate now covered by the new BACKWARD fresh-proof STOP.

**Latest13December operator M9.2 hardware update — scoped VM-OFF FORWARD/KEEP/STOP-ACK PASS.**
STM32 VM-OFF `deploy_stm32/flash_uyi0ar63` and Bridge
`deploy_bridge/bridge_68or4rp2` exact full readbacks match software02; Hand unchanged.
New deployed pair is M9.2 VM-OFF/Bridge, not the older M9.1 STM32/Bridge images.
Powered profile remains built only. All3142 original files/1518 snapshots verified;
failed deployments and all original capture statuses retained.265 snapshots in
`capture_4ekhq16r` show one FORWARD START/generation1, targets+30/+30RPM, two KEEP
refreshes, central STOPPED ACK and189 inhibited tail samples22.591s/no restart;
all STBY/CCR0, output_inhibited1, fault0, no UART/parser/overflow delta. Raw capture
still `FAIL/INTERRUPTED: `; operator Ctrl+C after PC completion is a separate addendum.
**STOP first cause is not isolated:** stop_ms1315614 equals saved beacon1315454+160ms,
with comm_soft99→100. Accept STOP delivery/ACK/inhibited ending, not independent
active STOP priority or measured latency. Earlier idle UART/soft incidents remain.
Console readiness workaround: open once VM OFF, wait≥5s/readiness, then mode voice;
require STM32 MODE_RESULT outcome10/selected4/state0. Boot banners were observed on
serial open; keep one console open through the batch, no claimed reset-free open.
Next is one Wi-Fi session for remaining VM-OFF Voice silence/no replay, fresh
BACKWARD intent + fresh-proof STOP, OFF/HAND exclusion and Voice STOP under HAND;
no repeated successful FORWARD/mapping/deployment. Prepare three terminals before
switching home Wi-Fi→wheelchair-b-lite, return home once for offline review, then
one conditional powered Voice session. No helper/firmware change/build/regression
rerun/Codex hardware access/commit/push in this review.
[Hardware closeout](docs/testing/B_LITE_M9_2_VOICE_VM_OFF_HARDWARE_CLOSEOUT.md),
[complete offline-ready batch + conditional powered commands](docs/testing/B_LITE_M9_2_VOICE_NEXT_SESSION_RUNBOOK.md).
Active Hand-loss remains DEFERRED; powered Voice, active source-switch/reset,
physical90deg/long continuous/active spoken STOP/standalone/full B2/ground and
MOTOR-STARTUP-01 remain unaccepted/OPEN. Earlier software/deployment-pending notes
below are historical for their recorded phase.

**Latest13December — M9.2 Voice-to-B-Lite adapter SOFTWARE/BUILD PASS; hardware pending.**
The operator separately authorized implementation beyond the M9.1 stop point.
Existing English Voice/ASR/parser/confirmation are reused: explicit device profile,
central results, send-based KEEP50ms (mock100ms unchanged). Bridge integrates the
existing bounded UDP parser/listener with one UART owner and channel6 SoftAP/STA
Wi-Fi owner. USB HAND/OFF/VOICE requests are selected centrally by STM32, with
STOP/revoke, stationary admission and exclusive freshness. STOP from either source,
no cached restamp/replay, original120/160/200/40/20ms limits, startup440ms and4s run
bound remain. Completion/LIMIT/revocation/fault are terminal; no repeated START.
67 PC tests,12 Voice cases×normal/sanitizer, actual UART/output gates in both profiles,
150 retained HAND/core/backend/Bridge executions,5575 UDP checks×normal/sanitizer and
14 byte-identical retained Hand frames PASS. Final sequential-j1 Bridge/VM-OFF/
powered builds PASS; full artifact/source provenance PASS. Candidate:
`docs/testing/evidence/B_LITE/M9_2_VOICE/software_20261213_02/final_manifest.json`.
Exact Hand artifact retained, no Hand rebuild/retest. Current deployed hardware
still uses the M9.1 manifest; new Bridge/STM32 are NOT FLASHED/HARDWARE-VERIFIED.
No Codex device access/commit/tag/push. Initial attempts and ACK regression failures
are retained separately. Next: operator-led Voice VM-OFF deployment/check only;
[closeout/artifacts](docs/testing/B_LITE_M9_2_VOICE_CLOSEOUT.md),
[exact runbook](docs/testing/B_LITE_M9_2_VOICE_VM_OFF_RUNBOOK.md).
4s+ continuous, active spoken STOP, physical90-degree accuracy/real network timing
and Voice hard-fault recovery workflow remain unaccepted. Active Hand-loss stays
PENDING/DEFERRED; ground/standalone/full B2/MOTOR-STARTUP-01 OPEN. Earlier stop/proposal
statements below are historical, superseded only within this software-only scope.

**M9.1 local checkpoint13December — operator-authorized commit/tag; STOP here before M9.2 implementation.**
Restorable baseline: existing B-Lite Hand controls actual motors in four directions
and independent Dead-man release STOP has scoped Hardware PASS on the secured,
unloaded wheels-off-ground bench. Original FAIL/interrupted captures and the late
idle communication incident remain preserved; scoped acceptance does not overwrite
their overall failures. Exact current Hand/Bridge/STM32 identities are retained.
Active communication-loss/reconnect remains PENDING / DEFERRED; ground motion,
standalone acceptance, full B2 and MOTOR-STARTUP-01 are NOT accepted/OPEN. No new
firmware change/build/flash/hardware test or M9.2 implementation in this checkpoint.
Requested local tag: `m9.1-hand-bench-verified`; no push. Git stores reviewed
source/config/tests/helpers/metadata; raw evidence/artifacts are preserved in a
hash-inventoried local archive, following the existing B1 policy. Restore requires
the matching archive as well as the Git checkout; this is not an off-machine backup.
[Checkpoint scope/restoration](docs/testing/M9_1_HAND_BENCH_CHECKPOINT.md).

**Current Voice integration review13December: reuse existing English V5.1 MVP; do not restart ASR/Voice from zero.**
Sibling repo `graduation-thesis-voice`, clean feature/voice-whisper at16db48ab…,
contains pinned whisper.cpp1.8.2/tiny.en, five English commands, confirmation10s,
STOP bypass, JSON UDP and KEEP100ms; historical fake integration72/72 PASS is
preserved,72 test methods inspected, no suites rerun. Fake500ms lease is not a
real motor guarantee. Actual temporary dependency paths need locating at execution,
not automatic ASR rebuild/download.
Review identifies the minimum gaps: Lite Bridge does not compile UDP listener;
old listener inhibits START/KEEP; codec/runtime/backend admit HAND only; real mode/
request/result reporting and PC device/completion profile are missing. Wi-Fi
initialization must have one owner and preserve ESP-NOW channel6. Proposed explicit
operator mode request via Bridge USB is decided/acknowledged by STM32, not ASR/UDP.
Preserve confirmation, exclusive sources, STOP from either, freshness/no replay;
never re-stamp cached Voice commands. Current4s hard run bound conflicts with longer
continuous requests: retain it for scoped first integration or explicitly resolve
the policy before claiming continuous fulfilled; do not auto-repeat START or relax
protections. Nominal KEEP100ms must account for RTT/source proof and retained120/
160/200ms limits, not blindly inherit fake500ms. No final wire change approved here.
**Next proposed task: M9.2 Voice→B-Lite adapter SOFTWARE-ONLY**, connecting existing
PC transport, Bridge UDP/UART adapter and STM32 source arbitration/results, focused
seam tests then sequential-j1 affected targets. Keep Hand image if wire-compatible.
No new MVP/mock campaign, implementation/build/hardware/flash in this review.
Physical Hand motion4/4 and Dead-man STOP scoped PASS remain; active-loss PENDING/
DEFERRED, full B2/ground/MOTOR-STARTUP-01 OPEN. Prior Vietnamese/new-MVP proposal
is superseded. [Concrete review/roadmap](docs/testing/B_LITE_EXISTING_VOICE_INTEGRATION_REVIEW.md).

**Previous M9.1 / B-Lite13December: Dead-man release STOP Hardware PASS scoped to secured unloaded bench; physical motion4/4 retained.**
`first-backward_bib2ze16/capture_armf7ans`:246 raw snapshots/hash/readback verified.
New START/generation14, BACKWARD−30/−30RPM, signed encoder feedback and Monitor
RUNNING. STOP248→249 at tick6524961, full authorization/drive/PI/duty/STBY/CCR0;
stationary qualification and132 inhibited samples, no restart. Explicit operator
YES YES (released button while pose held, VM ON until wheels stopped, then cut)
is saved as a separate post-capture addendum; raw files/results remain unchanged.
Original overall FAIL retained: soft communication incident during WAIT_REPORT,
15.770s after inhibit/11.507s after cut cue, no hard fault/output/start. Exact cause
unresolved; this late idle event is not an active-loss acceptance test.122ms sampled
active→inhibit spacing is not physical STOP latency.
**Latest operator decision:** do not repeat verified motion/STOP. Active communication
loss/reconnect/held-no-auto-resume stays PENDING / DEFERRED; no loss test/helper now.
Future test needs a real5–10s bench action window without relaxing detection/safety;
current4s request/3s host guard cannot provide it merely by longer helper waits.
**Next proposed implementation: Voice MVP SOFTWARE-ONLY on PC, dry-run ASR/intent
log for five commands plus STOP/unknown-input tests; no motor packets.** B-Lite
currently admits HAND only; existing UDP Voice code does not mean Voice is integrated.
Model completion and Voice preparation proceed; essential deferred safety/ground
admission/full B2/MOTOR-STARTUP-01 remain OPEN. No firmware/helper changes, build,
flash/reset/device access or new motor tests by Codex.
[Scoped STOP closeout](docs/testing/B_LITE_DEADMAN_STOP_HARDWARE_CLOSEOUT.md),
[operator addendum and verified metrics](docs/testing/evidence/B_LITE/DEADMAN_STOP/closeout_20261213_01/).

**Previous M9.1 / B-Lite checkpoint13December: physical motor motion observed in all four directions, operator-confirmed4/4.**
FORWARD retains four saved encoder/Monitor proofs. BACKWARD/LEFT/RIGHT now have
correct new START/generation/request, command and signed wheel targets; sampled
PWM/initial signed encoder feedback plus inter-capture counts corroborate physical
motion. Six new matching captures stop at the first START sample12–67ms later;
Monitor remains STARTUP1, not yet sampled RUNNING. Full powered acceptance is
not implied by this milestone. Hand Mount V2 logical4/4 stays accepted.
Exact blocker is a confirmed helper defect: START guard required Motion state2
(FORWARD) for every direction. Actual firmware correctly uses BACKWARD3/LEFT4/
RIGHT5; every other START predicate is satisfied in all six traces. Minimal guard
correction and realistic fixtures91/91 focused tests PASS; before/after replay6/6.
No firmware/CLI adapter change, new helper/class/audio, build or flash.
All16 existing B/L/R captures/1251 snapshots verified. No captured post-START
release STOP or active loss acceptance; STOP counters do not progress within
these captures. Inter-file STOP increments alone cannot establish the cause.
RIGHT test with LEFT gesture is operator mismatch, not a confirmed firmware defect.
**Next:** one targeted release-STOP trial using corrected first-backward, not a
four-direction retest; then bounded active loss/reconnect/no-auto-resume with a
separate fresh intent. Essential remaining Neutral/INVALID/reset/recovery/startup/
source gates still precede controlled ground Hand motion, then Voice. Full B2 and
MOTOR-STARTUP-01 OPEN. No repeated USB/Hand/boot/flash campaign or Codex device access.
[Milestone/metrics and exact next command](docs/testing/B_LITE_M9_1_FOUR_DIRECTION_MOTION_CLOSEOUT.md),
[saved verification](docs/testing/evidence/B_LITE/M9_1_PHYSICAL_MOTION/software_20261213_01/).

**Previous13December: first-backward/first-left/first-right reuse FirstForward, terminal only; ST-LINK USB blocker identified.**
Latest two captures (`7h_kgzn6`, `vrnjcrn1`) exit1 with explicit
`ST-LINK error (DEV_USB_COMM_ERR)` at5.022/5.016s, within the existing30s Python
identity budget.0 snapshots/0 cues; no BACKWARD motion exercised. This is a native
USB/debug-link error, not an audio/capture deadline or Hand/Bridge runtime fault.
Exact cable/port/probe/host cause is not uniquely established; no timeout increase
or identity bypass. Error is now surfaced directly by the shared CLI adapter.
Approved simplification removes speech/audio classes, sound gating and direction-stop
mode; three named modes use the same existing FirstForward/Capture flow, plus
signed direction checks and physical release STOP evidence. No new orchestration
classes/helper.60s VM/Enter,30s Neutral≥5s,15s gesture,60s after-stop report; all
firmware deadlines/output/fault protections and original artifacts unchanged.
Focused host verification95/95 PASS (88 orchestration +7 CLI/deadline/identity
cases), including native USB exit1 and wrong-readback rejection. Local candidate/
preflight hashes PASS;192 firmware source hashes retained. [Saved tooling evidence](docs/testing/evidence/B_LITE/POWERED_DIRECTION_STOP/simple_20261213_01/).
Next: VM OFF, close competing debug sessions and reconnect ST-LINK USB once
(Hand/Bridge unchanged); then one first-backward command. Persistent USB error
means stop, no repeated capture/reset/timeout loop. [Current commands/runbook](docs/testing/B_LITE_POWERED_DIRECTION_STOP_RUNBOOK.md).
Four actual FORWARD starts and all failed captures preserved; new powered directions,
essential STOP/loss/reset and full B2/MOTOR-STARTUP-01 remain OPEN. No build/flash
or Codex board access.

**Previous13December: six BACKWARD startups failed at CLI identity, before any operator cue or motion; bounded host deadline handling corrected.**
All six saved attempts have0 snapshots/0 cues/no readback identity; the first
read-only HOTPLUG `-u` subprocess is killed at≈5.008s. PRE-BRIEF only prints;
audio is not invoked before that command. The same5s limit existed in successful
FORWARD runs (readback≈0.26–0.27s), so no new audio-induced timeout is established.
Why the real CLI now stalls at its visible banner remains unresolved.
Tooling now separates VM-OFF startup identity (one30s full SHA256 check) from
unchanged5s snapshot calls, and starts capture time after setup. Logs record stage
and actual timeout. No automatic retry/reset; no VM/press cue without live gates.
5 real timed-subprocess regressions PASS (6s identity/audio, old5s reproduction,
snapshot5s retained, no late cue after capture expiry),87 powered-helper tests and
decoder/output-gate check PASS.
Firmware/artifacts/actual safety deadlines unchanged; no build/flash/device access.
**Next: one BACKWARD direction-stop command**, VM OFF initially; startup may wait
30s. If it still fails, remain VM OFF/stop, no repeated attempt or board reset.
[Review](docs/testing/B_LITE_POWERED_STARTUP_DEADLINE_REVIEW.md) and
[operator command](docs/testing/B_LITE_POWERED_DIRECTION_STOP_RUNBOOK.md).
BACKWARD/LEFT/RIGHT powered acceptance remains NOT EXERCISED; four physical FORWARD
proofs retained. Full B2/MOTOR-STARTUP-01 OPEN; no new hardware PASS.

**Previous13December: approved powered direction/release-STOP helper continuation Implemented/Host-tested; hardware pending.**
Existing powered helper now supports one independent BACKWARD/LEFT/RIGHT
`direction-stop` case, combining motion with actual release STOP evidence.
Short speech/bell cues,60s VM/Enter and report windows,30s Neutral press with≥5s
preparation and15s natural gesture window; no fixed multi-direction timeline.
Release cue is not input proof: require motion/Monitor, STOP counter progress,
full output inhibition, fresh released source/stationary ending and two separate
operator observations (physical direction; button release while pose/VM maintained).
Safe STOP before the cue is retained. A held button, new error/soft/hard fault,
unobserved revocation or additional START cannot become PASS or auto-resume.
Firmware4s request/440ms Monitor/freshness/duty/hard-latch semantics unchanged;
host active observation still bounded (3s worst-case), not an automatic cutoff.
Focused powered tooling87/87 PASS; no firmware changes/build/flash or Codex device
access. Hand/Bridge/both STM32 artifacts retained exactly. Four physical FORWARD
starts and all failed/interrupted trials remain preserved; no FORWARD/Hand retest.
**Next operator action:** audible check VM OFF, then BACKWARD+release STOP using
[the self-contained commands/runbook](docs/testing/B_LITE_POWERED_DIRECTION_STOP_RUNBOOK.md).
If case completes normally, LEFT and RIGHT are separately started, with VM OFF
before each; any failure stops without automatic retry. Existing generation6
Monitor fault may recover only through the eligible VM-OFF K0 gate, never VM ON.
Independent Neutral/INVALID/loss/reset/recovery and startup/source adequacy remain
essential bench gates before controlled ground motion, then Voice. Full B2 and
MOTOR-STARTUP-01 OPEN; no new hardware acceptance claimed.
[Tooling closeout/evidence](docs/testing/B_LITE_POWERED_DIRECTION_STOP_SOFTWARE_CLOSEOUT.md).

**Previous checkpoint13December: end-to-end physical motor motion achieved in four wireless Hand FORWARD trials.**
Operator confirms real wheel rotation. Saved generations1–4 each show a new START,
targets +30/+30RPM, PI mask3, STBY/PWM, changing encoder counts, positive normalized
speeds and Monitor RUNNING. Peak duty198permille/CCR158 remains below200/160 limits.
All four trials still FAIL complete acceptance: Dead-man was not released (operator
follow-up), so FORWARD/authority/output remained active when the helper's2s
cue-relative abort fired. No released-input STOP defect or physical STOP latency
is established; release/Neutral/INVALID/loss/reset acceptance remains OPEN.
Some starts had VM already ON; per-attempt physical timing is unknown, not
retrospectively procedural PASS. Hand Mount V2 logical4/4 PASS stays intact.
Final `first-forward_bnanngu6` has existing generation6 B2_MONITOR8 / ICR_MOTION4,
STARTUP_FAILURE1 at exactly440ms. First cause immutable; fresh sample ages0,
outputs inhibited throughout; no successful K0 recovery observed before interrupt.
Operator subsequently confirms a direct Dead-man/FORWARD attempt before starting
that PC helper. FIRST_FAULT predates the first saved snapshot by12325ms and matches
the current generation6 start. This is a pre-existing startup latch consistent
with the outside-capture attempt, not evidence of helper/Bridge causation. Physical
VM/individual-wheel startup conditions at that attempt remain unrecorded.
Recurring low-session increments include both soft communication revocation and
normal STOP revocation, not observed MCU resets. All four motion captures have
stable sessions/error counters. No firmware correction/rebuild/flash justified.
**Next:** minimal tooling-only continuation in the existing powered helper: human
preparation/cue vs observed release semantics, terminal safe STOP handling and
independent BACKWARD/LEFT/RIGHT selection, then missing bench motion/safety cases.
Do not repeat Hand/FORWARD proof or a communication/reset campaign. Preserve the
current latch; future K0 only under the existing eligible VM-OFF gate. Full B2,
powered/ground safety and MOTOR-STARTUP-01 remain OPEN.
[Offline findings](docs/testing/B_LITE_POWERED_MOTION_PROGRESS_REVIEW.md),
[verified raw/hashes and four helper replays](docs/testing/evidence/B_LITE/powered_motion_progress_review_20261213_01/).
No Codex device access, firmware/tooling changes, build, reset, flash or commit/push.

**Previous checkpoint: new cold-boot RAM bundle completed; READY/VALID/release proof observed3/3, no READY firmware correction justified.**
`ready-input-coldboot-XnWlcGEf`: three208-byte live RAM dumps match the exact powered
ELF layout. StateREADY1/fault0, packetCOMMAND2/HAND1/flags0x01 in all; VALID1,
ENABLE/NOT_RELEASED0, released/source_released1, intent/command/authorization/START0,
output_inhibited1. Packets match runtime IDs/session/accepted sequence/beacon.
Tick47960→48470 (510ms), accepted/seq956→981 (+25), RX+1470, loops+457; no new UART/
parser/overflow/STOP/soft/resync/hard/recovery. Current UART553/parser1(PARTIAL at1896)/
STOP225/soft1/resync1 are historical and unchanged. No reset observed during reads.
Current input/release blocker is not reproduced; no Hand retest, threshold/source/
helper/build/flash change needed. This new boot/calibration/session does not recover
tpnov5ld flags or prove its soft callers/electrical cause.510ms RAM proof is not the
2s baseline and does not expose STBY/CCRs/drive/PI; full powered admission not claimed.
**Next separately started operator phase prepared:** existing first-forward with
VM OFF, current unchanged firmware/USB/wiring and accepted fixture/cutoff/preflight;
fresh same-capture READY/source/output gate remains mandatory before VM ON or press.
No extra boot/reset/Hand/baseline campaign. No K0 needed; if new fault/K0 cue appears,
keep VM OFF/stop. [Closeout and exact next-phase command](docs/testing/B_LITE_READY_INPUT_COLD_BOOT_CLOSEOUT.md).
[Decoded raw/hashes](docs/testing/evidence/B_LITE/ready_input_cold_boot_closeout_20261213_01/).
Existing Hand4/4 retained; full B2/powered safety/MOTOR-STARTUP-01 OPEN. No Codex device
access/reset/flash/build/commit/push.

**Previous instruction checkpoint: operator powered all boards off overnight; tpnov5ld live RAM lost. New cold-boot read-only input proof prepared, not executed.**
No retrospective RAM reconstruction is possible; old tpnov5ld raw evidence and
its conclusions remain preserved. Operator authorizes one new VM-OFF cold boot:
STM32 logic+ST-LINK, Bridge immediately after, wait2s; then Hand held at accepted
Neutral/released before power and8s after. Automatic Hand boot calibration is not
a new mapping/gesture test or proof of PASS. No K0/manual reset/flash or VM ON.
Use [one complete terminal block](docs/testing/B_LITE_READY_INPUT_COLD_BOOT_RUNBOOK.md):
local candidate hash check then3 bounded HOTPLUG RAM reads of existing208-byte
g_icr_stm32 at0x20000090, exact powered ELF layout; no serial console/target write.
Unique ready-input-coldboot evidence/context separates new session/counters/input
from tpnov5ld. READY now, if observed, would not prove the old failure's cause or
admit powered motion. No firmware/helper/build change or Codex board access.
Hand4/4 and existing images retained; full B2/MOTOR-STARTUP-01 OPEN.

**Previous checkpoint —13/12/2026: corrected Bridge FLASH/MAC/FULL READBACK PASS; valid VM-OFF capture still IDLE, five soft incidents, no powered START.**
`flash_bridge_1kaew5vt` independently verified (28 logs/all full hashes), matching
Bridge757728/SHA212efe88…7c2/current manifest. `vm-on-check_tpnov5ld/capture_on_ygugf`:
231 raw snapshots/30362ms, RX+88283 (~2907.68B/s); all IDLE0/fault0, UART413 fixed,
parser/overflow0, STOP1 fixed, hard0/recoveries0; safe outputs/intent/START0. Soft/
resync27→32, same high/session low+5; no runtime reset. Only WAIT, no ENABLE_VM.
Operator confirms latest capture VM physically OFF/measured0V; previous VM-already-
ON start is invalid for OFF-start admission and must not be conflated with this.
Five incidents: saved RX/beacon ages84/167,115/204(already resynced),38/116,52/122,
153/229ms. Source200 expiry excluded for all;3/4 also exclude beacon160 expiry,
identifying local STM32 service/queued-byte20ms guard class. Exact guard/caller
not stored;1/2/5 beacon expiry versus earlier guard remains unresolved. No received
STOP/new parser/UART event explains them. No Bridge UART/physical cause invented.
Crucially, after resync a hold-free epoch lasts13113ms, sequence4→653, still IDLE.
Resync admits liveness, not VALID/release: flags absent in v3. Stable VALID/released
input predicate remains missing; Hand logs from this run are unavailable. A longer
READY wait, guard bypass, K0 or reset is not a justified fix. No source/helper/build/
flash change in this review. Two existing guard host reproductions normal/san PASS.
**One next action:** VM OFF, one bounded bundle of3 read-only RAM observations of
existing g_icr_stm32 runtime/last_packet, using exact ELF layout/current CLI;
no Hand port/test/gesture, reset, firmware or helper. [Findings and command](docs/testing/B_LITE_VM_OFF_READY_SOFT_INCIDENT_REVIEW.md).
Operator hardware update recorded: extra470uF removed, VM-GND10kohm bleeder added,
OUT+ cutoff retained, disconnected VM0V. Old readings/preflight preserved; no new
powered acceptance inferred. [Record](docs/testing/evidence/B_LITE/hardware/powered_bench/hardware_configuration_20261213_02.json).
Bridge deployment PASS is distinct from recovery/error-path HW acceptance; Hand4/4
preserved. Powered motion/full B2/MOTOR-STARTUP-01 remain BLOCKED/OPEN. No Codex board
access/reset/build/flash/commit/push. [Evidence](docs/testing/evidence/B_LITE/bridge_recovery_vmoff_review_20261213_01/).

**Previous checkpoint —13/12/2026: approved Bridge-only UART recovery Implemented/Host-tested/Target-built; new Bridge hardware pending.**
FRAME/PARITY/BREAK/DATA_BREAK now discard UART/parser/old STATUS/pending motion,
send priority STOP, wait TX completion and discard pre-STOP input, then require
advancing fresh STATUS and a current-session VALID released Neutral report before
opening forwarding. Held/cached ENABLE cannot resume; release report reaches UART
before ENABLE can replace it. Repeated errors stay inhibited; valid data permits
resync. FIFO/capacity/queue/driver/flush/TX/schema/RF integrity hard faults and any
existing latch remain hard. STM32 still revokes on STOP or original timeout;
release/Neutral/new press and all deadlines/20ms guards/Monitor/PI/cutoff unchanged.
35 actual Bridge scenarios × normal/ASan/UBSan PASS (70 runs/163556 checks), plus8
unchanged STM32 output-gate runs and122 focused tooling tests. Isolated Bridge
build -j1 PASS, no C warnings; existing SDK Kconfig warning retained. App757728 bytes,
SHA256212efe88651f4ea6b468b1fbdcd88676f0177d934d2659465dc125aa358cd7c2.
New [combined manifest](docs/testing/evidence/B_LITE/BRIDGE_UART_RECOVERY/software_20261213_01/final_manifest.json)
retains exact Hand770784/STM32 VM-OFF33984/powered34156 artifacts/configs;667 protected
source hashes unchanged. Wire3/snapshotv3/88words retained. No Hand/STM32 rebuild.
Existing helper gains --flash-bridge-only with MAC/full chunked readback and peer
provenance; powered preflight reuses parent Hand4/4/unchanged STM32 history only
after exact equality checks. New Bridge live READY gate remains mandatory.
**Next operator action:** VM physically OFF, flash/verify/readback Bridge only;
then one same-capture live recovery→VM ON→bounded FORWARD using
[exact commands/runbook](docs/testing/B_LITE_BRIDGE_UART_RECOVERY_RETEST_RUNBOOK.md).
No Hand retest, extra baseline/reset/helper campaign. Failure: cut VM/preserve/
stop. Old hard STM32 latch still needs legitimate K0 if cued while VM OFF only.
Previous physical UART/power trigger NOT uniquely proved/fixed. New Bridge NOT
FLASHED/Hardware-verified; full B2/powered/active STOP/loss/reset and
MOTOR-STARTUP-01 OPEN. No Codex device access/flash/reset/commit/push.
[Closeout](docs/testing/B_LITE_BRIDGE_UART_RECOVERY_CLOSEOUT.md),
[evidence](docs/testing/evidence/B_LITE/BRIDGE_UART_RECOVERY/software_20261213_01/).

**Previous checkpoint —13/12/2026: stable-VM idle startup FAILED; stop power/reset/helper iterations. Next proposed action is a narrow Bridge UART fault-policy correction, software-only.**
`idle-vm-on_bwyj0247/capture_5dney64s` has1 raw snapshot at tick19241: pre-existing
TRANSPORT2/state3, session3670273253:1099347627, sequence0/RX14014, UART/parser/
overflow0, soft0/hard1/resync0/recovery0; backend0/first_valid0 and all outputs/
START0. Identity/raw/inventories verified, with419 snapshots across new+old cases.
One snapshot cannot establish a persistent RX/error rate or fault-onset cause.
This is different from earlier VM-switch soft/session retirement with fault0.
VM-OFF PASS had accepted-source progress and one actual K0; it did not prove
fault-free cold startup. B-Lite has no HELLO/ACK binding gate; session rejection
alone does not explain a hard TRANSPORT. Strongest class is Bridge hard fault
blocking reports; specific FIRST_FAULT/event and physical trigger remain unknown.
Confirmed source/host behavior: Bridge treats even one UART_FRAME_ERR as fail(2),
permanently blocks Hand commands and sends LINK_FAULT. Existing stable/unbound/
uart_event binaries PASS normal+ASan/UBSan (6 runs); UART_FRAME_ERR case forwards0
source commands vs15 stable/unbound. This reproduces the conditional availability
bottleneck, not the episode's unique physical cause. No persistent STM32 UART
storm, power cause or binding defect is established. Current source matches the
retained Bridge build provenance.
**One next action proposed:** Bridge-only recoverable FRAME/PARITY/BREAK handling:
bounded discard/repair + priority STOP + fresh resync; fresh release/Neutral/press
still required. Preserve actual capacity/driver/integrity hard latches and never
auto-clear existing faults; no deadline/guard/output/Monitor/PI/cutoff relaxation.
This is a proposed policy correction; NOT implemented/built/flashed in this review.
No new helper/capture/reset/recovery loop or Hand retest. See
[diagnosis and exact scope](docs/testing/B_LITE_VM_STABLE_BOOT_FAILURE_REVIEW.md),
[verification/reproduction](docs/testing/evidence/B_LITE/vm_stable_boot_failure_review_20261213_01/).
Existing firmware/manifests/Hand4/4/evidence retained; powered motion BLOCKED;
full B2/MOTOR-STARTUP-01 OPEN. No Codex board access/build/flash/commit/push.

**Previous checkpoint —13/12/2026: two OUT+ switch checks failed; next is one idle-only startup with stable VM and TB6612 VCC retained.**
355 raw snapshots/inventories/full readbacks revalidated: old208 + relocated119/28.
Final events: fault0, software session+1/soft hold, continuous STM32 counters and
UART/parser/overflow delta0; no observed STM32 reset. Final saved RX/beacon ages
35/96 and49/148ms below200/160ms. j6vuk1qt also has a soft retirement/resync BEFORE
ENABLE_VM (1.837s vs3.907s); VM is not a uniquely established trigger. OUT+ relocation
did not remove the final symptom. No firmware defect/electrical cause newly proved.
Operator requests VM stable before startup, no K0/motion. Toshiba requires TB6612
VCC before VM; TB VCC uses STM32 3V3. Keep STM32 USB/VCC on, apply VM with STBY LOW,
then restart Bridge EN once (wait3s), STM32 RESET/NRST once (wait6s), all USB retained.
Do not apply
VM into unpowered TB VCC. This deliberate startup is not a recovery/reset loop;
any hard fault/unsafe output fails, cut VM/stop, no K0 while VM ON.
New `idle-vm-on --vm-on-confirmed` reuses preflight/identity/snapshot capture: READY
within30s then10s stable idle/source progress,50s capture bound. No K0/press/direction
path. Authority/intent/command/PI/duty/STBY/CCRs/START/generation0 required; session/
incident/unsafe output stops. Independent VM_idle_check proof never counts as
VM-OFF baseline, switch PASS or motion PASS.65 focused tooling tests PASS; local
candidate/preflight PASS. Hardware NOT EXECUTED; firmware/manifest unchanged.
Use [one idle-only command/procedure](docs/testing/B_LITE_VM_STABLE_BOOT_IDLE_RUNBOOK.md).
Only after idle PASS review propose stable-VM FORWARD; suspend old OFF→ON/chained
commands. Prior Hand4/4/evidence and source/fuse unknowns retained. Full B2/powered/
MOTOR-STARTUP-01 OPEN. No Codex device access/build/flash/reset/commit/push.
[Verification/checkpoint/tests](docs/testing/evidence/B_LITE/vm_stable_boot_idle_prep_20261213_01/).

**Previous checkpoint —13/12/2026: operator completed VM switch relocation to LM2596 OUT+ and voltage check; one no-motion VM OFF→ON check with conditional same-capture FORWARD is prepared.**
Operator confirms existing3A fuse near battery positive, GND/caps unchanged and
post-change voltage requirements met. New exact readings/discharge time were not
supplied; earlier numeric values stay historical. Hardware record/preflight updated
with that provenance, not invented measurements or protection certification.
Communication benefit is NOT yet Hardware-verified; Hand4/4, existing images and
prior milestone evidence remain preserved. No rebuild/reflash or Hand retest.
`tools/b_lite_powered_bench.py vm-on-check` reuses existing live READY/source gate,
permits60s switch/Enter preparation (CLI30..60s), then10s no-motion observation.
Same session/READY/source progress required; intent/authority/drive/PI/duties/STBY/
CCRs/START stay0; renewal/hold/fault/error-counter increase/rollback aborts. No
motion cue or command injection during the check; one physical OFF→ON transition.
`VM_switch_check.json` saves independent pre/post proof BEFORE motion cues. With
explicit `--then-forward`, only CHECK PASS transitions immediately to the existing
fresh Neutral press/FORWARD in the SAME capture, no second VM toggle/readback.
Without that flag the check ends without any press/direction phase. All source,
Monitor440ms, service20ms, timeout, STOP/fault/no-auto-resume and PWM limits unchanged.
53 focused tooling tests PASS, device/terminal inputs mocked. Tooling Implemented/
Host-tested, new hardware verification pending. Exactly one next operator command
in [runbook](docs/testing/B_LITE_VM_OUTPUT_SWITCH_CHECK_RUNBOOK.md); VM starts OFF,
logic power stable, Hand released/Neutral. No manual board reset or extra baseline
campaign. If check fails, cut VM/preserve evidence/STOP, no loop. Current source/fuse
conditional acceptance remains limited, actual current limiting unknown.
[Preparation/hardware update/tests](docs/testing/evidence/B_LITE/vm_output_switch_check_20261213_01/).
No Codex board access/build/flash/reset/commit/push. Full B2/powered/ground acceptance
and MOTOR-STARTUP-01 OPEN; no powered START newly claimed.

**Previous checkpoint —13/12/2026: VM-switch event is software session renewal, NOT an observed STM32 reset. No powered START; next is one physical power-path check.**
`first-forward_8wac09wl/capture_bk32g_l4`:208 raw snapshots/identity/hashes verified.
Last READY→event: tick2606053→2606185, sample242733→242743, ack209→210, RX+388,
sequence940→945; initialized1, session high2053912167 unchanged, low1802→1803.
Recoveries1/UART47/parser0/overflow0/hard1/resync1 retained; soft0→1/hold0→1,
stateREADY1→IDLE0/fault0. Saved RX/beacon ages33/132ms are below200/160ms deadlines.
This fits software interruption/revoke;20ms adapter service/queued-byte guards
are source-supported candidates, no caller-reason counter proves one. No reset
flags or ESP boot IDs are in snapshotv3; no ESP reset or brownout cause is proved.
All outputs/START0. Live READY continued16.78s after ENABLE_VM cue; operator reports
error immediately on physical closure, before Enter/Dead-man/FORWARD, no reset/USB.
This differs from the earlier pair that already had a reinitialized STM32 runtime
and hard TRANSPORT2. Do not call this event another STM32 restart.
Operator wiring: switch on battery+→LM2596 IN+; all3boards use USB from the laptop.
Each VM operation currently starts the buck. Power/GND/startup coupling is plausible,
not measured root cause; no firmware fix/timeout change/extra regression justified.
**Exactly one next hardware action:** with all supplies removed, move existing VM
switch to OUT+→driver VM, retain fuse/input/direct power GND/caps/USB logic. Then
DMM DC-V check before-switch5V and driver VM OFF/ON/discharge, no Hand/K0/capture/
motion. This isolates buck startup; it is not yet a proven repair. No repeated
recovery/Bridge reset/first-forward loop. [Diagnosis/procedure](docs/testing/B_LITE_VM_SWITCH_POWER_REVIEW.md).
Source admission remains scoped operator acceptance, not electrical certification.
Firmware/artifacts/raw evidence preserved; no Codex board access/build/flash/reset/
commit/push. Full B2/powered/MOTOR-STARTUP-01 OPEN.

**Previous checkpoint —13/12/2026: first powered START NOT EXERCISED; two attempts correctly blocked by new-runtime TRANSPORT2 before PRESS. Continuous live recovery→VM ON→FORWARD tooling prepared.**
Both first-forward_8hgo9yhp/kpg35ory and first-forward_j0rwn_5l/my0v5tgg contain
one raw sample: fault2/state3, comm_hold0, backend faults0, sequence0, recoveries0,
UART/parser/overflow0; comm_hard1/soft0/resync0. All outputs/starts/generation0.
Same new session2053912167:1511111801; cross-capture RX+4557/6349ms (~718B/s).
Old baseline PASS session3337659186:527527581/recovery1/UART46 differs, and new
request reset0/ack1 plus zeroed counters prove runtime reinitialization since it.
Operator reports no intentional STM32 reset/logic cutoff after baseline, only VM ON;
old Hand USB unplug preceded baseline. Power-related unintended restart is plausible,
not uniquely proven; no VM switch marker/reset flags/Bridge FIRST_FAULT saved.
The live gate worked; generic "fault/hold" hid hard TRANSPORT vs hold0. Firmware
root cause unconfirmed, no speculative firmware patch/build/flash. Historical
baseline PASS is preserved, but cannot certify the current runtime as READY.
**One shortest next sequence:** VM physically OFF, logic power/USB unchanged,
Hand released/Neutral; Bridge UART-board EN once, then `first-forward
--vm-off-confirmed` with existing preflight/current manifest. One capture now
recovers live VM-OFF READY/source (K0 once only if eligible), cues VM ON, requires
operator Enter confirmation, then checks READY/fresh intent and permits one FORWARD.
No separate baseline/readback loop. Context change/fault at VM ON aborts before
PRESS; no K0/retry while VM may be ON. Existing source deadlines, Monitor440ms,
PI/PWM/run limits and physical cutoff unchanged. Normal inhibited STOP retirement
is allowed only during safe ending; hard faults/extra START still rejected.
42 focused Python tooling tests PASS, not yet Hardware-verified. No repeated Hand,
legacy communication, encoder or protection campaign. Existing-source conditional
operator admission retained; electrical unknowns are not relabeled verified.
[Review/command](docs/testing/B_LITE_FIRST_FORWARD_COMM_REVIEW.md),
[evidence/tests](docs/testing/evidence/B_LITE/powered_first_forward_comm_review_20261213_01/).
All raw evidence/artifacts preserved; no Codex device access/build/reset/flash/commit/
push. Full B2/powered/ground/MOTOR-STARTUP-01 OPEN.

**Previous checkpoint —13/12/2026: powered VM-OFF baseline Hardware PASS; operator accepts existing-source configuration for one CONDITIONAL unloaded first FORWARD trial.**
Linked `baseline-vm-off_00kttptk/operator_result.json` independently verified offline:
63 raw snapshots match CLI dumps/hashes and profile2 full readback; final stable
READY2078ms, fault0, recoveries1, accepted sequence110 and all outputs/starts0.
No baseline/Hand retest or STM32/ESP reflash/reset is required.
Operator explicitly directs retaining the existing battery→LM2596(5V) and3A fuse
near battery positive, and proceeding. Both protection gates are recorded as
REVIEWED/OPERATOR-ACCEPTED for this bounded trial, not verified protection hardware.
Actual output-current limit/setpoint/response and fuse type/DC rating/time curve/
coordination remain UNKNOWN; nominal3A was not converted to a measured limit.
User-reported physical checks/measurements retained: VM5V/0V, VCC3.3V, encoder3.2V,
STBY idle0V, fixture/cutoff/common GND/decoupling/pulldown and solo plan confirmed.
`preflight_20261213_01.json` now contains explicit conditional admission and retained
unknowns. Offline `verify-preflight` PASS for recorded gates, actual Hand4/4 evidence,
current combined manifest and successful baseline hashes. No measurement invented.
**Next operator action:** one state-driven `first-forward` with secured chassis,
both wheels clear/no occupant, free hand at physical cutoff. Release/cut on cue
or about1s actual rotation, earlier on abnormality. No K0/retry with VM ON. No
additional temporary supply is requested; current hardware remains unchanged.
This is conditional operator risk acceptance, not full B2/powered/ground safety
or MOTOR-STARTUP-01 closure. The first powered trial is NOT EXECUTED by Codex.
Firmware/artifacts/runtime safety parameters and all raw historical evidence
remain unchanged; no build/flash/reset/board access/commit/push. [Admission record](docs/testing/B_LITE_POWERED_PROTECTION_REVIEW.md),
[runbook](docs/testing/B_LITE_POWERED_BENCH_RUNBOOK.md).

**Previous checkpoint —13/12/2026: powered STM32 deployment FLASH/VERIFY/FULL READBACK PASS; profile2 VM-OFF READY baseline BLOCKED on absent accepted-source progress.**
`deployment/flash_zjlx6x42` matches current powered34156-byte SHA849f7150…6ff.
`baseline-vm-off_jp_te2pq/capture_nsk4j3ou`:234 raw snapshots/30399ms verified;
RX+22099 bytes (726.96B/s), UART1 unchanged/parser0/overflow0, sequence0 throughout.
State3=FAULT, fault2=TRANSPORT; session unchanged, soft1/hard1/resync0/recoveries0.
All authorization/drive/PI/duty/STBY/CCRs/starts0; feedback valid. No K0 cue because
accepted source sequence did not progress; RX bytes alone do not prove recovery
eligibility. comm_hard is a cumulative counter, not a Bridge fault-reason enum.
Strong hypothesis: retained Bridge hard flag after STM32-only deployment; its
HELLO100ms + LINK_FAULT200ms traffic predicts735B/s. Packet types/Bridge FIRST_FAULT
and original trigger were not captured, so unique root cause remains unproven.
No evidence of current ORE storm/RX stall; no legacy diagnostics reopened.
A separate host-reproduced helper bug was minimally fixed: rebase K0 source-proof
reference on current-session transition, require subsequent sequence+RX progress
in that session, keep30s deadline/one K0/all firmware recovery gates. New WAIT SOURCE
cue explains blocked eligibility. This bug did not cause the saved fixed-session/
sequence0 failure.29 focused tooling tests PASS; no firmware change/build/reflash.
**Exactly one next operator procedure:** VM physically OFF, Hand/K0 released at
verified Neutral, Bridge UART-board EN once, wait2s, run one powered-profile VM-OFF
baseline; K0 once only on fresh-source cue, no Hand press/gesture. If it fails,
STOP/preserve new evidence; no reset/cold-boot/reflash loop. This procedure is
prepared/Host-tested, not yet Hardware-verified. [Review and exact command](docs/testing/B_LITE_POWERED_BASELINE_BOOT_REVIEW.md).
Hand Mount V2 Hardware PASS4/4 remains closed. Powered motion stays BLOCKED until
successful baseline and actual physical/source/cutoff preflight; full B2/powered
safety/MOTOR-STARTUP-01 OPEN. All failed evidence/candidates preserved. No Codex
board access/flash/reset/commit/push. [Evidence/tests](docs/testing/evidence/B_LITE/powered_baseline_boot_review_20261213_01/).

**Previous checkpoint —13/12/2026: final Hand Mount V2 logical mapping Hardware PASS4/4 (VM-OFF); transition to controlled powered bench preflight.**
RIGHT `right_w5aht6tr/capture_8ek43w6a` verified offline:90 raw snapshots/11678ms,
4 coherent RIGHT mappings (right−30/left+30RPM), fresh Neutral intent1, same-session
sequence/RX progress and new START/generation/request4→5. RX+34006 bytes; UART/
parser/overflow/soft/resync/hard deltas0. STBY/CCRs0 throughout; final authorization/
drive/PI/duties/command/intent0, no extra START. Full33984-byte STM32 identity and
all inventories/CLI dumps match. Operator confirms RELEASE/Neutral ending. Monitor
trip−START441ms observed with unchanged440ms startup protection; original first
record immutable. This does not establish independent STOP cause or motor direction.
Together with prior F/B/L mappings, Hand full readback and Neutral/button40/40,
new-mount Hand admission is CLOSED PASS4/4. No additional Hand tests/reflash/reset.
Current combined manifest/artifacts/wire3/snapshotv3 remain unchanged. New powered
helper orchestration is state-driven READY30s→press30s (≥5s preparation, verified
intent)→gesture15s→actual START/encoder/Monitor proof→release/cut→safe ending30s.
No absolute17s/22s gesture schedule and no1s release timer from the tilt cue.
Short host budget≤1s from actual target START, shortened on confirmed feedback,
is not a physical cutoff guarantee. Operator independently cuts VM after about1s
of actual rotation or earlier on cue/abnormality. Existing firmware Monitor,
timeouts, PI/PWM limits and run bound unchanged. No K0/retry with VM ON.
45 focused tooling tests PASS (26 powered helper +19
single-direction compatibility); new powered flow is Host-tested, not Hardware-verified.
**Powered motion remains BLOCKED pending actual physical preflight**: secure fixture,
independent cutoff demonstrated, fuse markings/location/coordination, real numeric
current-limit device/setpoint/response, VM5V/polarity, logic/GND, decoupling and
STBY pulldown. Then operator-only powered STM32 flash/full readback with VM OFF,
state-driven profile2 VM-OFF READY baseline, completed records/local preflight
verification, and one bounded FORWARD pulse. No Hand/Bridge reflash or target build.
[Hand hardware closeout](docs/testing/B_LITE_HAND_MOUNT_V2_HARDWARE_CLOSEOUT.md),
[powered preflight/runbook/commands](docs/testing/B_LITE_POWERED_BENCH_RUNBOOK.md),
[raw verification/templates/test evidence](docs/testing/evidence/B_LITE/HAND_MOUNT_V2/final_acceptance_20261213_01/).
Active release STOP remains PARTIAL; Neutral STOP and essential loss/reset/recovery
hardware cases remain OPEN for the contained powered bench. Full B2/ground/powered
safety and MOTOR-STARTUP-01 remain OPEN. No board access/flash/reset, firmware change,
build, stage/commit/push by Codex. Previous failed/interrupted evidence preserved.

**Previous checkpoint —13/12/2026: Hand Mount V2 full readback + Neutral/button PASS; logical mapping Hardware PASS3/4 (FORWARD/BACKWARD/LEFT); RIGHT only remains.**
Offline verification checked exact current manifest/artifacts, full Hand bootloader/
partition/application hashes, saved inventories and all1500 frozen snapshots
against raw CLI dumps from the three interrupted/stopped captures. FORWARD has3
coherent authorized mapping rows in `f2y8dsse` plus4 in `smnvxzgx`; BACKWARD4 and
LEFT3 in `smnvxzgx`. Each supplies fresh press/intent/session, new START/generation/
request, correct command/motion and wheel targets, feedback/PI/drive valid and
VM-OFF STBY/CCRs0. The interrupted `nye110w2` has no START. RIGHT has no START or
qualified targets: a soft incident followed its press, and fresh intent was lost.
This is NOT EXERCISED, not a proved mapping defect. Across the three captures,
UART/parser/overflow deltas0 and safe VM-OFF outputs throughout. First fault
records are retained; no independent STOP, physical motor direction or powered PASS.
Hand full readback `readback_hand_z7oe4e6e` and second20s Neutral/button capture
(40/40 Neutral/cal1/need_neutral0 plus button/intent/release response) PASS. First
console operator-missed cue remains PARTIAL for procedure; no repeat is needed.
The114s four-direction CLI is retired. Single-direction orchestration now uses
actual READY→fresh intent→coherent START/targets→safe ending; host windows30/30/15/
30s with≥5s Neutral preparation and at most2 recorded pre-START soft retries for
one same direction. K0 once only on eligible initial hardfault cue, never after
mapping goal; no automatic next direction/reset/flash. Firmware deadlines/Monitor
unchanged.96 focused tooling tests PASS; no firmware/build/device action in this
phase. Current candidate unchanged (Hand SHAde743027…62761, wire3/snapshotv3).
**Next operator action:** VM physically OFF, run only [state-driven RIGHT](docs/testing/B_LITE_HAND_MOUNT_V2_RETEST_RUNBOOK.md#4-right-only--one-state-driven-independent-case).
After offline RIGHT acceptance, proceed directly to controlled powered bench
physical preflight; powered motion remains gated. Full B2, essential bench safety
and MOTOR-STARTUP-01 remain OPEN. Preserve previous mounting4/4 evidence separately.
[Review](docs/testing/B_LITE_HAND_MOUNT_V2_OPERATOR_REVALIDATION.md),
[raw verification/tests](docs/testing/evidence/B_LITE/HAND_MOUNT_V2/operator_revalidation_20261213_01/).
No commit/push.

**Previous checkpoint —13/12/2026: Hand V2 WRITE PASS verified; FULL READBACK INCOMPLETE. Readback-only resume prepared/host-tested, no reflash.**
Operator evidence `flash_hand_ysa9i_s_` confirms correct Hand MAC, current manifest,
exact3artifact write offsets/byte counts, all esptool hashes and exit0 at38400baud.
Offline byte comparisons confirm bootloader25984bytes and application first2×65536
bytes (0x10000/0x20000). Read at0x30000 exited2 after65568/65536bytes; failed payload
is excluded without trimming. Partition3072bytes remains unread. Original failed
result remains unchanged: it does not mean the already-completed write failed.
New `--resume-hand-readback --readback-from` uses only Hand read_mac/read_flash,
validates prior write/MAC/manifest plus reusable expected bytes, copies verified
chunks into a unique new session, reads partition then missing app in≤32KiB pieces
at38400baud, and reconstructs all3full readbacks with exact SHA256. Per-command
bounded timeout, no automatic retry/write/erase/STM32/Bridge action. Partial verified
chunks/checkpoints support later resume from the newly printed directory; original
evidence is preserved.14 new focused resume tests+50 existing helper tests PASS.
No firmware modification/rebuild/candidate replacement or device access by Codex.
**Next operator action:** [exact readback-only command](docs/testing/B_LITE_HAND_READBACK_RESUME_RUNBOOK.md),
VM physically disconnected. Full-readback PASS is still pending live operator reads;
then the subsequent revalidation recorded above (the114s timeline is now retired).
No repeated flash, raw orientation, UART/ORE or old active STOP campaign. Corrected
Hand control Hardware PASS, powered admission and MOTOR-STARTUP-01 remain OPEN.
No stage/commit/push. [Preparation/evidence](docs/testing/evidence/B_LITE/HAND_MOUNT_V2/readback_resume_20261213_01/existing_evidence_verification.json).

**Previous checkpoint —13/12/2026: measured final Hand V2 correction IMPLEMENTED / HOST-TESTED / Hand TARGET-BUILT; NOT FLASHED / corrected Hand NOT HARDWARE-VERIFIED.**
Completed44.001s orientation capture verified offline:88 raw IMU/88 HG rows,9 phases,
all file hashes/received chunks/raw reparsing consistent,500ms log/25-sample counter
steps, host/target progress discrepancy≤1.30ms. Native NeutralZ≈−1g, FORWARDX+,
BACKWARDX−, LEFTY−, RIGHTY+. Selected proper rotation for both accel and gyro:
Xh=−Ys,Yh=−Xs,Zh=−Zs;RᵀR=I,det+1. Applied exactly once before calibration/attitude;
native decoder/logger unchanged. Existing forward=roll−/left=pitch− convention kept.
Final measured relative pitch/roll F+3.39/−19.44°,B+4.12/+18.14°,L−22.35/−3.89°,
R+32.34/+0.26°; final resting offset+4.33/−0.58°. This supports axis mapping, not
corrected-image control Hardware PASS. No UART/ORE investigation reopened.
Neutral widened6→10°, activation12° retained (2° hysteresis), dwell120/filter80ms,
existing cross-axis gap10°, MAX_POSE60° and all validity/Dead-man/STOP/freshness/
no-auto-resume protections preserved. Mount flag defaults OFF in other profiles.
New measured-fixture/integration regression9cases/11085checks per mode normal+
ASan/UBSan PASS; relevant gesture/MPU/actual Hand/Lite app regressions normal+san
PASS. Tooling50 flash/retest+22 reader+13 bench-wrapper tests PASS. One sequential
Hand-j1 build PASS; known ESP-IDF BT Kconfig warning only, no C compiler warning.
New Hand770784bytes/SHAde743027cc15e32ae51e738a38a8ddfbed1ac6405e46f2664eb2c43f55e62761.
Bridge756784 and STM32 VM-OFF33984/powered34156 exact artifacts/configs retained;
436 protected source files unchanged. No Bridge/STM32 build, source change or board
access. Wire3/snapshotv3 unchanged; no motor/protocol/PI/Monitor/timeout modification.
[Closeout/results](docs/testing/B_LITE_HAND_MOUNT_V2_CLOSEOUT.md),
[new manifest](docs/testing/evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/final_manifest.json),
[Hand-only flash/calibration/revalidation](docs/testing/B_LITE_HAND_MOUNT_V2_RETEST_RUNBOOK.md).
**Next operator action:** exact Hand-only MAC/flash/full-readback command in that
runbook, VM physically disconnected; Neutral/released8s after final boot, one20s
button/Neutral check and independent new-mount directions (superseded above;114s CLI retired).
No repeated raw measurement/communication/old active STOP campaign. Preserve old-
mount4/4 PASS and all failed/successful evidence. Only actual corrected-Hand VM-OFF
acceptance returns to powered bench preflight; powered/full B2/ground admission
and MOTOR-STARTUP-01 remain OPEN. No Codex flash/reset/stage/commit/push.

**Previous checkpoint —13/12/2026: final Hand assembly V2 completed; raw orientation measurement pending, no firmware mapping/threshold changes or build.**
Latest operator correction supersedes all previous mounting descriptions. Viewed
from above, fingers up/wrist down: ESP32 longitudinal along wrist→fingers; MPU above
ESP32 toward fingers, component side against plastic frame, connector row toward
fingers, VCC LEFT/INT RIGHT. Extra~90° in-plane turn from the preceding prompt;
VCC-toward-wrist and a guessed single-axis inversion must not be used.
Source review confirms native X/Y/Z accel/16384 and gyro/131 copied unchanged into
HG input before accel tilt/calibration; gyro is a motion/calibration check, not yaw
fusion. Current angle zeros can be INVALID fallback and cannot identify mounting.
Existing1152008N1 INFO logs contain all6 sensor-frame values every~500ms; no new
firmware/diagnostic candidate is needed. Reader now adds a44s labeled orientation
mode with button always released, fresh raw-log gate, nine fixed cues, per-pose
medians/ranges/coverage, original raw bytes/timestamps/hashes and no automatic matrix
selection.20/20 focused reader host tests PASS, including PTY/no-modem-writes,
boot-abort and partial evidence; no unchanged C/sanitizer suites rerun.
**Next operator action:** one44s command in
[final mounting orientation runbook](docs/testing/B_LITE_FINAL_HAND_ORIENTATION_RUNBOOK.md),
Neutral then four intuitive physical tilts with intermediate Neutral, no K0/reset/
recalibration/button press. Codex has not accessed a board or collected measurements.
Current manifest/all454 checked firmware sources remain unchanged; preserve prior
old-mount4/4 Hardware PASS. New mounting is NOT mapping-verified. Neutral6°/enter12°/
dwell120ms unchanged; proposed Neutral10° leaves only2° entry/exit separation and
alters cross-axis/hysteresis behavior, so decide from actual pose/neutral data.
After measurements support a proper consistent accel+gyro transform: one Hand-only
correction/relevant normal+san tests, serial-j1 Hand build/new manifest preserving
STM32/Bridge, operator Hand-only flash/full readback, calibration and VM-OFF Neutral/
button/four directions; then return to the conditional powered bench gates.
No firmware edit/build/flash/reset/board access/commit/push; no communication or
old active STOP campaign reopened. MOTOR-STARTUP-01 and powered admission remain OPEN.

**Retained execution decision —12/12/2026: conditional, secured wheels-off-ground powered bench replaces the solo manual-encoder arrangement. Powered motion NOT ADMITTED yet.**
Operator prioritizes motor operation and has no assistant. The remaining active
VM-OFF STOP/INVALID/loss/reset tests may move to a physically contained powered bench
once essential admission gates pass; none is relabeled PASS. Preserve integration
and old-mount logical direction4/4 Hardware PASS, startup Monitor evidence, release
STOP PARTIAL, Neutral STOP NOT EXERCISED and46/46 STOP tooling host PASS.
New rigid Hand mounting is in progress and may invert MPU6050 orientation. Final
mount confirmation, actual Neutral recalibration and new-mount VM-OFF Neutral/
button/intent/four-direction evidence are mandatory before powered motion. Compiled
mapping flag does not verify new geometry. Current effective Neutral6°/enter12°/
dwell120ms unchanged; proposed Neutral10° awaits final mounting/hysteresis review.
No Hand/Bridge/STM32 firmware or thresholds/pins/protocol/gains/timeouts changed.
Operator confirms installed3A fuse, reachable independent motor-power switch and
frame stand freeing both wheels. Pack nominal7.4V/about7V measured; VM remains5V
through buck for the first bench. Fuse type/time curve/DC rating/location, actual
current-limiter device/setpoint/response and verified cutoff/fixture/decoupling/
common-GND/STBY pull-down checks remain open. Do not infer safe source coordination
from3A or LM2596 labels; no direct-pack feed in this plan.
Existing powered STM32 artifact verified offline:34156bytes/SHA849f71505b561a02…,
ICR_LITE1/B2_ALLOW_VM1/profile2, wire3/snapshotv3/88words. Exact build/artifact/source
hashes and prior normal+sanitizer evidence match; no rebuild/flash/device access.
New operator-only capture wrapper is Host-tested13/13, never flashes/resets/cuts
power: powered-profile VM-OFF baseline, then one gated first FORWARD pulse with≥5s
Neutral/fresh-intent proof and release/cutoff cue about1s after direction. Independent
physical cutoff is mandatory; host timing is not a hard pulse/physical stop bound.
Cap200permille/CCR160,30RPM targets,440ms startup,4s run bound and all protection
remain intact. New helper is prepared only, NOT hardware-verified. Deferred active
bench cases still block ground/full B2 acceptance; MOTOR-STARTUP-01 remains OPEN.
[Current runbook/commands](docs/testing/B_LITE_POWERED_BENCH_RUNBOOK.md),
[artifact review](docs/testing/evidence/B_LITE/powered_bench_review_20261212_01/artifact_review.json),
[physical power history](docs/hardware/POWER_PROTECTION_STATUS.md).
**Next action:** finish and confirm final Hand mounting orientation with VM OFF;
then validate the new configuration before completing physical bench preflight.
Sequence: preflight → bounded startup → actual directions/encoder feedback →
independent STOP/essential faults on bench → accepted ground Hand demo → Voice.
No manual encoder/assistant campaign, powered operation, reset, commit or push by
Codex. Historical evidence and existing firmware manifests stay unchanged.

**Previous checkpoint —12/12/2026: B-Lite four-direction logical mapping Hardware PASS4/4 (VM-OFF); independent STOP remains PARTIAL / feedback arrangement BLOCKED.**
Offline re-decoded all1477 saved raw snapshots in the two STOP attempts plus the
accepted FORWARD/combined-direction captures, verifying all log/manifest hashes and
current33984-byte STM32 readbacks. FORWARD/BACKWARD/LEFT/RIGHT each show new START
and correct right/left targets. Preserve4/4 PASS; do not repeat direction mapping.
STOP attempts `stops_e20qhq9u` / `stops_0dsigyy2`:219/217 snapshots, current startup
Monitor trips441/440ms after new START, STOP counter87 unchanged, stop_ms0. Physical
release STOP is PARTIAL/preempted; second Neutral STOP/no-resume cycle was NOT
EXERCISED. All sampled VM-OFF output invariants PASS; no physical stopping claim.
First attempt's intent appeared after its direction cue; previous2s preparation
was inadequate. Tooling now gives at least5s Neutral press, requires fresh same-
session intent and RX/sequence progress before direction, and gates independent
STOP actions on actual sustained MM_RUNNING. `stops` now requires a real-feedback
arrangement flag; startup preemption ends the case without another trial.46 focused
helper tests PASS; existing normal+sanitizer Lite/Hand/Bridge/B2 evidence source/log
hashes still match. No firmware changes/rebuild/flash/reset/device access occurred.
Five-second preparation cannot bypass440ms protection: source requires200ms
stationary before START, then real movement of both encoder wheels within440ms.
Single-operator zero-feedback repetition is not viable. **Next action: keep VM
physically OFF and arrange an assistant or an existing legitimate real-feedback
mechanical arrangement before any further STOP/active-loss/manual-reset attempt.**
Assistant availability alone does not prove stationary/startup/sustain/settle timing;
if infeasible, these mandatory gates stay BLOCKED. No new capture/reset requested
now. [Review/independent verdicts](docs/testing/B_LITE_STOP_HARDWARE_LIMITATION_REVIEW.md),
[guarded operator runbook](docs/testing/B_LITE_STOP_SAFETY_CONTINUATION_RUNBOOK.md),
[offline verification](docs/testing/evidence/B_LITE/stop_test_review_20261212_01/saved_verification.json).
All firmware/candidate identities and historical evidence preserved. Full B2 and
powered validation remain BLOCKED; MOTOR-STARTUP-01 OPEN. No stage/commit/push.

**Previous checkpoint —12/12/2026: immediate Hand INVALID/POSE blocker identified as retained-reference versus present-pose mismatch; no firmware defect established.**
Offline verified all40 Hand diagnostics and40 raw accelerometer rows/hashes in
`hand_console_20261212_123452_osa9tqnh`. Full log retains refP26.8/refR−136.6,
while current acceleration0.01..0.02/−0.03..−0.01/+1.05..1.07g gives absolute
pitch−1.09..−0.54/roll−1.64..−0.54 and relative roll+134.96..+136.06°, beyond60°.
Magnitude/absolute pitch/relative pitch are valid in recorded data; rounding does
not change the conclusion. `pitch_rel/roll_rel=0` is invalidate() fallback, not
measured Neutral. Cal1 retains a previously established reference; current pose
keeps failing runtime relative-roll validation. INVALID resets Hand debounce,
explaining raw1/db0/whyINPUT_INVALID/q0 and absent VALID/release proof/STM32 READY.
No GPIO/sensor defect or operator blame inferred; time/cause of pose change unknown.
Calibration/runtime coordinate formulas are consistent; safety validation is correct.
[Resolution/one physical correction](docs/testing/B_LITE_HAND_POSE_RESOLUTION.md):
operator establishes intended mounted/worn Neutral first, resets only Hand once,
holds still/released8s, then verifies the new reference/Neutral/button via existing
20s reader. No K0/Bridge/STM32 reset, firmware change, build or flash needed. Then
resume four independent directions only if Hand qualification actually passes.
All firmware/candidate hashes and historical evidence unchanged; Codex has not
accessed/reset a board. No hardware READY/motion PASS yet; full B2/powered gates
and MOTOR-STARTUP-01 remain OPEN. No stage/commit/push.

**Previous hardware checkpoint —12/12/2026: one cold boot restored communication; READY admission BLOCKED in IDLE0, no hard fault. Missing Hand diagnostics below have now been obtained; use the POSE resolution above.**
Offline verified128 raw snapshots/CLI hashes/current33984-byte image in
`hand-functional_rzwyhl31/capture_krw86jiu`:16.727s,seq992→1820,RX+48706,UART235
unchanged,parser/overflow0; same session,STOP53 constant,comm_hold/saved_rx0,
comm_soft2/resyncs2 unchanged. Fault0/IDLE0/no intent/START throughout; sampled
outputs safe. Transport admission progresses; fresh VALID/release proof remains
unobserved. Snapshotv3 lacks Hand calibration/classifier/button/packet flags, so
INVALID versus not-released cannot be distinguished. K0 with fault0 is a no-op;
premature Dead-man near the end cannot explain IDLE from the beginning.
No firmware correction or operator-only cure established. No repeated capture/
cold boot/K0, new board access, build or flash. Helper guidance now distinguishes
WAIT/no K0, READY/wait, HARD FAULT/K0 and gated PRESS DEAD-MAN NOW;35 tooling tests
PASS. Need only existing Hand diagnostics to distinguish calibration/input validity
from release qualification. [Focused review](docs/testing/B_LITE_READY_ADMISSION_REVIEW.md).
Current firmware manifest/artifacts unchanged; no commit/push. Full B2/powered
safety remains blocked; MOTOR-STARTUP-01 OPEN.

**Historical operator-only action (completed; not the current next step):** one20s existing Hand-console capture using
`tools/capture_b_lite_hand.py` at the recorded Hand by-path port/UART0 1152008N1.
No serial writes or explicit DTR/RTS changes, no reset/ROM query/retry. Kernel/USB
first-open/last-close glitches cannot be guaranteed absent; boot-banner observation
stops and invalidates same-boot continuity. Optional1s press/release is cued only
after stable valid Neutral/released qualification; otherwise remain released.
[Exact command/interpretation](docs/testing/B_LITE_HAND_CONSOLE_DIAGNOSTIC.md).
Prepared/host-tested only; Codex has not opened a physical port. Firmware unchanged.

**Previous hardware checkpoint —12/12/2026: communication-recovery STM32 readback verified; initial READY gate FAIL, directions NOT EXERCISED. The one cold boot below has now been completed; do not repeat it.**
Offline verified129 full raw snapshots/log hashes in `hand-functional_fbiygigv`:
16.808s,RX51303→63602 (+12299,731.735B/s),UART/parser/overflow0,seq0,
saved source proof0,TRANSPORT2/comm_hard1, recoveries/resyncs0 throughout; sampled
outputs safe. Exact VM-OFF33984/SHA1cb0ccaf792c readback matches current manifest.
Only STM32 was flashed; ESP runtime states were retained. Rate closely matches
Bridge hard-fault HELLO10/s + LINK_FAULT5/s at49bytes=735B/s; source blocks forwarding
while that flag is latched. This supports retained Bridge fault state, not a proven
FIRST_FAULT origin. Old session alone is rejected, not a TRANSPORT latch cause.
Operator authorizes exactly one all-board logic cold boot, VM OFF, then immediate
existing hand-functional capture. See active runbook's one-attempt section. No
firmware edit/build/flash/device access by Codex; no analyzer/wiring/commit/push.
If READY fails again, preserve new capture and stop; no reset/K0 loop. Full B2/
powered safety remains blocked; MOTOR-STARTUP-01 OPEN.

**Previous software checkpoint —12/12/2026: B-Lite automatic communication recovery IMPLEMENTED / HOST-TESTED / STM32 TARGET-BUILT; then new policy NOT FLASHED / NOT HARDWARE-VERIFIED.**
Original B-Lite all3 flash/full readbacks verified offline. One90.470s baseline
had RX+263360, error deltas0, READY76557ms; later FORWARD NOT EXERCISED. Second
baseline actual transition is TRANSPORT2→OK0/IDLE after K0→LINK_TIMEOUT1, with no
new parser/UART error. Saved beacon989436 expires989596, before receive989715;
the old policy inherited this deadline through K0 and latched before new-session
resync. Latest parse_reason2 is historical LENGTH,4 is PARTIAL, not fault origin.
Earlier recurrent TRANSPORT2 exact origin remains unrecorded; no physical cause
is claimed fixed and no old diagnostic campaign reopened.
New policy rejects/STOPs/revokes for recoverable malformed input, source expiry,
stale service and known line errors only after bounded successful repair. Fresh
source restores link automatically; released VALID Neutral/new press is mandatory
for motion. No held/cached command restart, deadline increase or repeated session
churn. Hard capacity/schema/integrity/driver/unknown UART/LINK_FAULT and motor/
encoder/PI/Monitor/startup440ms faults stay latched; K0/reset prerequisites retained.
Abort/re-arm failure stops automatic retries. ORE SR→DR ordering retained.
Normal+san PASS: Lite13cases/5328checks per mode, actual B2 gate14×2profiles/mode,
actual Hand/Bridge and relevant legacy ICR/B2; old/new SRDR model;32 helper tests.
STM32 sequential-j1 builds PASS/no warnings: VM-OFF33984/1cb0ccaf792c,
powered34156/849f71505b56. Hand770720/b04278a54e45 and Bridge756784/fe7c2e0c7502
retain exact verified images; changed central functions absent from ESP linked
dependencies, app/codec/ABI/config unchanged. Wire3/snapshotv3/88words unchanged.
[Closeout](docs/testing/B_LITE_COMM_RECOVERY_CLOSEOUT.md),
[new manifest](docs/testing/evidence/B_LITE/software_20261212_02_comm_recovery/final_manifest.json),
[active runbook](docs/testing/B_LITE_COMM_RECOVERY_RETEST_RUNBOOK.md).
No hardware access/reset/flash/VM, evidence deletion or commit/push. Next: operator
verifies and flashes only new STM32 VM-OFF, then immediately runs combined102s
baseline/four directions with fixed independent press cycles and15s K0 windows only
for hard faults. Mandatory STOP/loss/held/reset safety and practical real-feedback
preconditions remain required before powered validation. Full B2/powered BLOCKED;
MOTOR-STARTUP-01 OPEN. Capture completion is never automatic hardware acceptance.

**Previous checkpoint —12/12/2026: approved B-Lite pivot IMPLEMENTED / HOST-TESTED / TARGET-BUILT; then NOT FLASHED / NOT HARDWARE-VERIFIED. The runbook next actions below are superseded by the new policy candidate.**
Old bootstrap/analyzer/controlled-reset diagnostic next actions below are historical
and canceled. B-Lite is the active develop path: periodic Hand current-state20ms,
simple latest-report Bridge without distributed binding/RF-hold wait, STM32 final
authority with unchanged freshness/STOP/K0/output/Monitor gates. Retained codec/layout
uses wire3 to reject mixed semantics; legacy wire2 remains selectable. Snapshotv3/
88words unchanged. ORE repair, pins/clocks/baud/channel/gains/encoder/backend unchanged.
Normal+ASan/UBSan PASS: Lite core11cases/2608checks per mode, actual Hand3/Bridge7,
actual B2 gate8cases×2 profiles, backend13cases/2764checks, relevant legacy ICR/
Hand/Bridge/B2 and SRDR recovery regressions. Helper26tests PASS. Sequential-j1 builds
PASS: VM-OFF33672/SHA478ca812af61; powered33836/e7beb1820bcd;
Hand770720/b04278a54e45; Bridge756784/fe7c2e0c7502. Compiler warnings0; known ESP SDK
configuration notices retained. Full identities/configs/test logs are in the
[new manifest](docs/testing/evidence/B_LITE/software_20261212_01/final_manifest.json).
No board access/flash/reset/VM, artifact/evidence deletion, OS changes or commit/push.
Existing uncommitted work preserved; targeted ignore keeps raw payload local with
hash preservation and visible summaries/manifests, not blanket evidence exclusion.
[Software closeout](docs/testing/B_LITE_SOFTWARE_CLOSEOUT.md),
[hygiene](docs/testing/B_LITE_REPOSITORY_HYGIENE.md),
[architecture](docs/architecture/B_LITE.md).
Physical UART/RF root cause and B2-UART-SYNC-01 remain unresolved; no claim that the
pivot repairs electrical transport. Historical acceptance does not transfer to the
new runtime. Full B2/powered/active-reset gates BLOCKED; MOTOR-STARTUP-01 OPEN.
Next: operator follows [B-Lite VM-OFF runbook](docs/testing/B_LITE_HARDWARE_RUNBOOK.md),
starting with its device-free exact-manifest verification, then three-board flash/
readback and one READY baseline. If RX is absent, stop that phase. No renewed broad
diagnostic campaign. Powered bench→ground demo→retained Whisper/UDP Voice integration
follow only after each preceding real safety/functional gate passes.

**Previous checkpoint —12/12/2026: post-ORE RX armed observed; Bridge/Hand bootstrap and B2 baseline remained BLOCKED. The next-action instructions in this and older entries are superseded by B-Lite.**
One `rx_state_HZejaO` bundle verified against all9 raw reads/hashes and corrected ELF:
SR0xD0 twice/no ORE/RXNE; BUSY_RX0x22/count1/ErrorCode0; RXNEIE/EIE/NVIC enabled,
rx_error0,head=tail49.294ms/+814 loops,RX/error deltas0. Context bridge/hand/have_rx/
accepted/rejected/seq0; no fresh source proof. Latest type3/source1 is HAND STOP
with zero tuple, which Bridge forwards unchanged; source2 would mean Bridge.
This supports armed reception at sampled instants, not successful future byte service.
Source review confirms faulted STM32 still attempts STATUS40ms; healthy Bridge sends
HELLO100ms. Bridge hard fault/rf_hold can suppress HELLO; rf_hold + unbound STM32
bridge0 can create a conditional bootstrap wait. Actual Bridge flags/waveforms are
unknown, so no unique cause or software fix is claimed. No firmware change/build/
board access/device scan/reset/K0/flash/VM/commit/push; previous evidence preserved.
Exactly one next action: one10s passive UART capture at both ends of both wires using
the existing analyzer if suitable/available; no additional STM32 dump or Bridge reset.
[Focused review, tap map and decision criteria](docs/testing/B2_ICR_POST_ORE_BOOTSTRAP_REVIEW.md).
Full B2/powered validation remain BLOCKED; MOTOR-STARTUP-01 remains OPEN.

**Previous hardware checkpoint —12/12/2026: ORE callback-storm suppression observed PASS (one window); UART/RX/READY baseline FAIL/BLOCKED.**
Corrected VM-OFF33668/SHA c14ee44855e4 flash/readback PASS. Offline verified209 raw
snapshots/422 CLI logs and both complete readbacks:24.933s, UART1→1/delta0 versus
prior1886.70 callbacks/s; RX49→49,seq0,TRANSPORT2,session unchanged,recoveries0.
Exactly one corrected baseline and one operator-confirmed K0; no recovery. All
sampled auth/drive/PI/duty/STBY/CCRs0,feedback valid,inhibit1; no new downstream fault.
Only storm absence in that window is closed; current SR/RX-arm state and Bridge
TX/hold/context are unobserved. Wrong-session admission alone cannot explain flat
processed-byte RX; Bridge suppression/bootstrap wait, inactive STM32 receive path
and missing physical input remain distinguishable hypotheses, not proven causes.
No firmware change/rebuild/board access/reset/K0/flash/ESP readback by Codex in this
closeout. Existing evidence/candidates preserved; no commit/push. VM remains OFF.
Full B2/powered validation BLOCKED; original ORE trigger and MOTOR-STARTUP-01 OPEN.
[Hardware closeout/decision table](docs/testing/B2_ICR_ORE_RECOVERY_HARDWARE_CLOSEOUT.md).
Exactly one next action: operator runs the prepared selective read-only ST-LINK
RX/IRQ/context bundle, returns its evidence and stops. No Bridge reset or baseline retry.

**Previous software checkpoint —12/12/2026: persistent ORE repair IMPLEMENTED / HOST-TESTED / TARGET-BUILT; then corrected STM32 NOT FLASHED / NOT HARDWARE-VERIFIED.**
Operator-flashed Policy C v3 identities/readbacks are confirmed; two baselines blocked
with RX2295 frozen and~1887 UART callbacks/s. One read-only register bundle confirms
ORE1/RXNE0 at both ends, HAL ErrorCode8/READY, valid BRR/clock config;138ms/+263 loops/
+264 callbacks/RX0 strongly corroborates the reproduced abort/re-arm loop. Original
ORE trigger remains unknown. Minimal STM32 repair now aborts, clears hardware flags
by SR→DR, discards queued/partial input, checks re-arm; failure stays inhibited and
TRANSPORT latched. Policy C/freshness/K0/motor/PI/pins/baud unchanged. Host normal+
ASan/UBSan PASS: old/new SRDR model,16 UART/gate runs416940 checks, ICR/B2 platform/
Policy C/first-fault regressions,21 helper tests. Sequential-j1 STM32 builds PASS,
0 compiler warnings: VM-OFF33668/SHA c14ee44855e4; powered33828/b674a09044a0.
Snapshot v3/88words unchanged. Hand770688/396f6051e0bd and Bridge758048/a10dfde9553b
retained, not rebuilt. Existing ESP full/chunked readback evidence retained.
No board access/reset/flash/K0/VM, no OS/swap changes, artifact deletion or commit/push.
Full B2/powered gates, original physical error cause and MOTOR-STARTUP-01 remain OPEN.
[ORE software closeout](docs/testing/B2_ICR_ORE_RECOVERY_SOFTWARE_CLOSEOUT.md),
[new manifest](docs/testing/evidence/B2_ICR/ORE_RECOVERY/software_20261212_01/final_manifest.json),
[STM32-only retest runbook](docs/testing/B2_ICR_ORE_RECOVERY_RETEST_RUNBOOK.md).
Next single step: operator verifies/flashes only corrected STM32 VM-OFF, then accepts
restored UART RX/READY baseline before RIGHT/remaining STOP/loss/active-reset cases.

**Previous software checkpoint —12/12/2026: Policy C IMPLEMENTED / HOST-TESTED / TARGET-BUILT; then NOT FLASHED / NOT HARDWARE-VERIFIED.**
Recovered after reported OOM: old partial/stale records preserved, no old /tmp work
survived. Current source suites rerun sequentially-j1 normal+ASan/UBSan PASS;
independent unchanged Motion/Monitor/PI/Speed/driver evidence hash-verified/reused.
New core6869 checks/mode,14 actual UART/gate cases x2 VM variants/mode; B2 existing
and first-fault473/clock1200 regressions PASS;9 operator+10 legacy host tooling PASS.
Final builds sequential with-j1 and768MiB IDE heap: STM32 VM-OFF33636/SHA bfb1c9c0a4b7,
powered33804/4955cbc80f62; Hand770688/396f6051e0bd; Bridge758048/a10dfde9553b.
Snapshot v3/0xB2000003/88words352B; wire v2 unchanged. STM32 compile0 warnings;
ESP configs unchanged, only two pre-existing SDK Kconfig warnings per board.
Isolated COBS/length/CRC/partial rejection now inhibits/revokes/session-renews once;
source resync cannot auto-authorize. Release/VALID Neutral/new press required.
Original freshness deadlines survive revocation; repeat-before-resync and all hard
classes latch. Existing faults never auto-clear/downgrade; first_* survives K0.
Physical error cause remains unresolved. No motor/PI/encoder/clock/pin change.
No board access/capture/flash/reset/VM, no OS/swap changes or artifact deletion,
no commit/push/B3. Original evidence preserved, develop HEAD427a7ea2/index unchanged.
Diagnostic campaign remains CLOSED. Full B2/powered gates and MOTOR-STARTUP-01 OPEN.
[Software closeout](docs/testing/B2_ICR_COMM_POLICY_SOFTWARE_CLOSEOUT.md),
[new manifest](docs/testing/evidence/B2_ICR/COMM_POLICY/software_20261212_01/final_manifest.json),
[operator retest runbook](docs/testing/B2_ICR_COMM_POLICY_RETEST_RUNBOOK.md).
Next single step: operator reviews candidate and executes VM-OFF production retest;
RIGHT/independent STOP/loss/reconnect/active reset gates still require evidence.

**Previous decision checkpoint —12/12/2026: diagnostic campaign CLOSED after Attempt1; recommend policy option C, NOT IMPLEMENTED.**
Offline verified all15 frozen/live/parser triples,62 raw command logs/66 payload
hashes and corrected readback.4447ms/RX+12936; UART45 unchanged/overflow0; parser7→8.
Live increment visible at index3, frozen detection index4; frozen bracket
(4700429,4700807]ms. Transport2 was already latched, session unchanged throughout;
no K0/START/generation; downstream faults0; first_* and output inhibit retained.
Accepted+219/runtime rejected unchanged; parser rejected+1/packets+264. Earlier
A3 parser1→current7 occurs across an unobserved2145068ms gap, not this attempt.
No unique physical cause or specific parser defect confirmed. Campaign complete,
no Attempt2 or additional capture. Proposed narrow recoverable-frame STOP/revoke/
fresh-action policy retains hard integrity/schema/transport latches and original
freshness deadlines, including across session renewal. This is a policy proposal,
not a claim that hardware corruption or existing fault is resolved/auto-cleared.
No firmware/helper changes, target build, board access/reset/flash/VM/commit/push.
[Closeout and policy decision](docs/testing/B2_ICR_COMM_DIAGNOSTIC_CLOSEOUT_POLICY_REVIEW.md).
Next single step: separate SOFTWARE-ONLY implementation/regression/build of the
minimal C proposal, then reviewed VM-OFF functional retest. Full B2/powered gates
and MOTOR-STARTUP-01 remain OPEN.

**Previous preparation checkpoint —12/12/2026: bounded B2 communication diagnostic READY FOR OPERATOR, NOT HARDWARE RUN.**
Host-only helper pins the existing corrected VM-OFF image/manifest and v2 snapshot;
local ELF-derived status/parser layout adds existing last_rx/beacon, accepted/
rejected, last packet and parser context. Live reads are explicitly non-atomic.
No target firmware/build changes. Optional passive2MHz/FX2 UART observation with
exact tap wiring is prepared; inventory lists a USB analyzer but model/current
availability not confirmed. Existing ST-LINK-only fallback needs no new hardware.
Single campaign max2x90s, one K0 cue only if faulted, no Hand press/gesture/reset;
new event ends after bounded tail, no retry after fault. Raw/hashes/short summaries
saved automatically.10 host tests plus existing helper checks PASS; fixtures only,
no board access/capture/flash/reset/VM. Old evidence and firmware unchanged.
Communication root cause remains unresolved, targeted Motion correction PASS stays;
full B2/powered gates and MOTOR-STARTUP-01 remain OPEN. Manual encoder movement is
legitimate but cannot be presumed a reliable single-operator active reset setup.
[Bounded operator runbook](docs/testing/B2_ICR_BOUNDED_COMM_DIAGNOSTIC_RUNBOOK.md).
Next single step: operator executes the bounded diagnostic campaign, then returns
evidence for offline decision; no open-ended retries or powered testing.

**Previous investigation checkpoint —12/12/2026: B2 COMMUNICATION AVAILABILITY BLOCKED; offline review only.**
Six remaining-VM-OFF captures/readbacks and878 raw v2 snapshots verified. Motion
fault recovery PASS; BACKWARD and LEFT logical mapping PASS (startup440/441ms).
Dead-man/Neutral STOP PARTIAL: monitor preempted. RIGHT blocked before new START.
A3 new parser0→1/Transport2/session transition lies in(2554147,2554346]ms;
RX+558 in199ms, UART45 unchanged/overflow0, downstream faults0; starts/gen3.
A1 Source Timeout already latched at first saved sample; later30s reception
RX+86828/seq+1477/error deltas0 cannot date or disprove the earlier expiry.
No new firmware defect or unique RF/UART/session root cause confirmed. Seven
focused host mechanisms337834 checks per mode normal+ASan/UBSan PASS, plus focused
ICR/Bridge/Hand regressions. Injected host faults are not hardware reproductions.
All first_* retains original FORWARD391822; K0 does not clear it. No firmware edit,
target build/board access/reset/flash/VM/commit/push; previous evidence preserved.
Targeted Motion Fault Correction PASS retained; full B2/powered gates and
MOTOR-STARTUP-01 OPEN. B2-UART-SYNC-01 remains separately unresolved.
[Focused investigation](docs/testing/B2_ICR_COMMUNICATION_BLOCKER_INVESTIGATION.md).
Next single step: prepare/review a bounded host-only communication diagnostic
capture with missing source/parser evidence before further functional VM-OFF tests.

**Previous hardware checkpoint —12/12/2026: B2 Motion Fault Correction HARDWARE RETEST PASS (bounded FORWARD / VM-OFF only). Full B2 hardware acceptance OPEN.**
Operator flashed/verified corrected33228-byte image SHA489e70fc1ff6, schema2/profile1.
Offline checked all5 sessions/readbacks,588 command logs and289 raw-decoded frozen
snapshots. Initial RX0 baseline did not qualify; operator Bridge reset restored RX
but TRANSPORT2 latched; K0→READY/recoveries1/session renewal with START0.38 settled
samples support14/14 recomputed baseline conditions. B2-UART-SYNC-01 remains OPEN;
post-flash UART/session cause unresolved, not an active Bridge-reset safety PASS.
FORWARD145 samples:2 RUNNING/114 faulted. START391382→Monitor trip391822=440ms.
First origin8 B2_MONITOR/stage4/reason1; first Motion reason2 STARTED, age/computed0/0.
Starts/generation/request1, refreshes21, controls20, PI enables2, targets+30/+30RPM;
logical duty150/194 observed. Fault auth/drive/PI/duty0, all sampled STBY/CCRs0.
RX+86632, UART45 unchanged/parser0/overflow0. No unexpected B2_MOTION reproduced.
First_* stable across114 fault snapshots. Do not uniquely attribute the old erased
hardware fault, infer powered safety, physical STOP latency or full B2 acceptance.
Current latch/first-fault preserved: no board/capture/K0/reset/flash/VM in this offline
closeout. No firmware edit/rebuild, commit/push/B3. Existing B2 work remains uncommitted,
develop HEAD427a7ea2/index unchanged.1819 earlier evidence files/code inputs preserved.
MOTOR-STARTUP-01 OPEN. Remaining mapping/STOP/loss/reconnect/recovery and active
Bridge/STM32 reset-safety evidence required before powered validation.
[Hardware closeout](docs/testing/B2_ICR_MOTION_FAULT_HARDWARE_RETEST_CLOSEOUT.md),
[UART/session limitation](docs/testing/B2_ICR_UART_SESSION_SYNC_LIMITATION.md),
[continuation runbook](docs/testing/B2_ICR_VM_OFF_CONTINUATION_RUNBOOK.md).
Next single step: operator begins **remaining B2 VM-OFF validation**, no powered test.


**Previous B2 software correction checkpoint —12/12/2026: IMPLEMENTED / HOST-TESTED / TARGET-BUILT; NOT FLASHED / NOT HARDWARE-RETESTED.**
Operator confirmed initial B2 VM-OFF flash/readback, init/encoder sampling, Hand link,
K0→READY/no-auto-start, FORWARD Motion START/2 PIs/refresh without restart and inhibit.
Original run faulted by385ms (<440ms), B2_MOTION4; original reason erased by cleanup.
Confirmed HOST bug: second Motion evaluation advanced clock but retained speed age0;
+1ms triggers FEEDBACK7 then old adapter overwrote it as EXTERNAL14. Matches hardware
pattern, but erased hardware cause prevents unique attribution/claim of hardware fix.
Correction retimes only observer age/freshness (never sample timestamp/validity),
keeps strict20ms feedback limit and both Motion checks, preserves first downstream
fault before secondary cleanup. Frozen schema2/0xB2000002,78 words, first_* survives
K0; helper supports explicit historical schema1. Parameters/limits/guard unchanged.
New473-check cause regression,13cases/2764 B2 checks,20884/20785 platform checks,
1200 normal/sanitized SysTick interleavings and focused Motion/Monitor suites PASS.
Final STM32 builds0 warnings: VM-OFF33228/SHA489e70fc1ff6; Powered33396/SHAeac46560c949.
No board/reset/flash/VM, no ESP rebuild, stage/commit/push or B3. develop HEAD427a7ea2
unchanged; existing B2 work/evidence preserved, correction remains uncommitted.
1125 earlier B2 evidence files +28 reused core inputs preserved. MOTOR-STARTUP-01,
B1 intent/early-timeout/RF and reset/powered verification gaps remain OPEN.
[Correction closeout](docs/testing/B2_ICR_MOTION_FAULT_CORRECTION.md),
[one-case operator runbook](docs/testing/B2_ICR_MOTION_FAULT_RETEST_RUNBOOK.md).
Next single step: operator repeats **one corrected FORWARD VM-OFF case**, not powered.


**Previous software checkpoint — B2 Hand Motor Integration,12/12/2026: IMPLEMENTED / HOST-TESTED / TARGET-BUILT; NOT FLASHED / NOT HARDWARE-TESTED.**
Small ICR adapter now links existing Motion/Odometry/Monitor/PI and real encoder/
dual-driver path. New request begins once; periodic same-direction refresh preserves
startup/PI/monitor state. Direction change inhibits synchronously then waits real
stationary200ms before new request. STOP/revoke/timeout/fault gates precede output;
final-clock/IRQ-error commit guard prevents cached authority. Local downstream STOP
renews session; recovery cannot auto-start. Existing max4s/90deg pivot contract,
PI4/10/cap200permille/startup440ms/no boost, polarity/pins/timers/feedback parameters
preserved. Track120mm measured; wheel43mm/CPR1400 remain nominal.
13 new cases/2764 checks plus actual UART/platform21176 VM-OFF/21077 powered-mock
checks normal+ASan/UBSan PASS; focused ICR/Hand/Bridge/Motion/Monitor/PI/Speed/driver
regressions PASS. Historical21-profile checker failure retained; original profiles
remain unchanged under new B2 boundary check. Final CubeIDE builds0 warnings:
VMOff32612 bytes c36e4cf84186; Powered32772 bytes32f689f8e7ae; Communication9896
bytes dec469babbc7. Selected B1 Hand770640/Bridge757920 retained, no ESP rebuild.
No board/capture/flash/reset/VM, no B3/B4, no stage/commit/push. develop HEAD427a7ea2
unchanged; working tree contains uncommitted B2 implementation/evidence.
B1 Conditional Hardware PASS stays VM-OFF only; original FAIL/BLOCKED intact.
Pending intent/early timeout/RF/reset gaps and MOTOR-STARTUP-01 remain OPEN.
Operator-led Stage A must verify missing active Bridge/STM32 reset safety before
powered testing. Zero real feedback still trips startup440ms; no synthetic bypass.
[Software closeout](docs/testing/B2_ICR_SOFTWARE_CLOSEOUT.md),
[architecture](docs/architecture/ICR_B2.md),
[operator runbook](docs/testing/B2_ICR_HARDWARE_RUNBOOK.md).
Next single step: operator begins **B2 Stage A — VM-OFF hardware verification**.


**Previous operator decision — B1 Conditional Hardware PASS — Core Hand Control (VM-OFF), 11/12/2026.**
Operator accepts the demonstrated firmware identity/button/qualification/intent,
four independent directions (9 STARTs), release/Neutral/INVALID STOP, genuine
source-loss safe-off, reconnect/held no-auto-resume, fresh-action restart, Hand
reset safe-off, five K0 recoveries and output inhibit. Original hardware closeout
retains FAIL/BLOCKED under its original acceptance; this is a narrower decision.
Pending-intent revocation and early unexpected LINK_TIMEOUT remain unexplained;
Bridge reset from RUNNING PARTIAL, STM32 reset from RUNNING NOT RUN, detailed RF
callback recovery and exact STOP latency unverified. No powered motor integration
or full B1/powered safety PASS. MOTOR-STARTUP-01 remains OPEN.
B2 SOFTWARE-ONLY may begin in the next task; essential missing reset-safety tests
must be included in B2 VM-OFF before any powered testing. ICR/develop unchanged.
From B2: Codex prepares software/tests/build/bounded scripts/runbook and stops;
operator + ChatGPT execute hardware tests; Codex verifies delivered evidence and
closes out offline. No default Codex realtime capture/coordination.
This task organizes/preserves evidence and creates an operator-authorized local
Git checkpoint only; no functional firmware edit, rebuild/regression rerun, board
access/flash/reset/capture or B2 implementation; no remote push.
[Decision](docs/testing/B1_ICR_CONDITIONAL_ACCEPTANCE.md),
[archive/restoration](docs/testing/B1_ICR_EVIDENCE_ARCHIVE.md),
[hardware workflow](docs/testing/OPERATOR_LED_HARDWARE_WORKFLOW.md).
Next single step: **B2 Hand Motor Integration — SOFTWARE-ONLY**.

**Previous hardware checkpoint — B1 freshness/Hand intent retest (11/12/2026): FLASHED / VERIFIED; HARDWARE FAIL/BLOCKED, partial functional PASS.**
Selected Hand770640/Bridge757920/STM329872 full hashes verified; each flashed once.
Bridge readback app/bootloader mismatched selected set, so Bridge flash was necessary.
ESP3 write hashes each/boot ELF prefixes match; STM32 BIN readback byte-identical.
VM-OFF/wiring/Neutral/released confirmed once; calibration/session PASS. Baseline
396 accepted/8020ms (20.253ms average), UART/parser/overflow delta0. Raw GPIO27,
debounce/qualification/fresh Neutral press and intent1 directly observed. Commands
1/2/3/4 RUNNING with independent press cycles; cumulative START9. Release/Neutral
STOP, INVALID-RUNNING revoke, genuine Hand loss, held/reconnect no-auto-resume,
release/new-press restart and5 successful local recoveries observed; output inhibit.
Pending intent later revoked while adjacent Hand logs remain rawLOW/Neutral:
db2/why6/intent1→db0/why3/intent0, STOP122→123/session changes, START remains9.
Reception progresses and error deltas0 at blocker; exact STOP sender/cause unknown.
An early unexpected LINK_TIMEOUT also remains unexplained. No Bridge FIRST_FAULT/
FIRST_TIMEOUT; one RF_HOLD then resumed traffic, no permanent lock established.
Do not infer GPIO bounce, RF callback cause or old bug from sampled diagnostics.
Wrong-target reset recorded as Hand reset; confirmed Bridge resets stayed safe-off
but did not establish RUNNING precondition. STM32 functional reset NOT RUN.
Post-reconnect Hand console temporarily unreadable; one host-console reinit caused
an observed Hand boot.5158 live snapshots inhibit/STBY LOW/TIM4 OFF, non-atomic.
Operator released/Neutral, all captures CLOSED; no further hardware action.
11468 historical files preserved; firmware/config/source unchanged in this task.
Only new evidence/closeout and this status update; develop HEAD/index unchanged/empty.
No source edit/rebuild/candidate/stage/commit/push or B2; MOTOR-STARTUP-01 OPEN.
[Hardware closeout / identities / trace / limitations](docs/testing/B1_ICR_FRESHNESS_INTENT_HARDWARE_CLOSEOUT.md).
Next single step: REVIEW hardware closeout and qualified-intent revocation trace.

**Previous software checkpoint — B1 ICR freshness/Hand intent (11/12/2026): IMPLEMENTED / HOST TESTED / BUILT; NOT FLASHED / NOT HARDWARE VERIFIED.**
Confirmed/reproduced: VALID0 reports were rejected before liveness/beacon update,
so ordinary idle ambiguity could latch LINK_TIMEOUT with a live packet stream.
A qualified but never-moved Neutral intent was also revoked by normal classifier
ambiguity/dwell before its first direction. Stable fresh Neutral press itself
works on old host source; original raw GPIO27/qualification episode unconfirmed.
Correction admits fresh current-session increasing-seq INVALID for liveness only;
RUNNING revokes immediately, idle ambiguity has no spurious fault. Pending Neutral
press may wait through fresh calibrated ambiguity; real invalid/stale/RF/session/
release/fault revokes. Existing120/160/200/40ms bounds, Neutral/release/new press,
STOP/no-auto-resume and RF interruption policy preserved; no threshold/pin change.
Existing gesture log now includes synchronized raw/debounced button/why/q/intent.
Normal+ASan/UBSan PASS: ICR15groups/37674checks, STM32adapter2441, RF19, Bridge21,
Hand10 including4 real-classifier angle fixtures, related Hand input/legacy suites.
Selected isolated builds: Hand770640,Bridge757920,STM329872 bytes; configs unchanged.
11218 history files preserved. No board/USB/serial/ST-LINK/flash/reset/operator
request, motor integration, stage/commit/push. develop HEAD/index unchanged/empty.
[Closeout / hashes / semantics](docs/testing/B1_ICR_FRESHNESS_INTENT_RESOLUTION.md).
Next single step: separate HARDWARE-ONLY B1 retest with final set/new runbook.
Hardware B1 remains FAIL/BLOCKED until verified; no B2; MOTOR-STARTUP-01 OPEN.

**Previous hardware checkpoint — B1 ICR RF policy retest (11/12/2026): FLASHED / VERIFIED; HARDWARE FAIL/BLOCKED before functional authorization.**
Selected Hand769952/Bridge757920 flashed once each;3 write hashes/boot ELF prefixes
match accepted RF-policy manifest. STM32 retained9824-byte readback byte-identical,
no STM32 reset/flash. Operator VM-OFF/logic/wiring/Neutral/buttons confirmed once.
Hand calibrated; baseline493 accepted updates/9962ms (20.207ms average), settled
UART/parser/overflow deltas0. Two current K0 recoveries observed: cumulative1→2→3,
sessions ...05044→45, timeout→46, recovery→47, timeout→48; starts0 throughout.
Two LINK_TIMEOUT1 episodes correlate with AMBIGUOUS/VALID0; stream continues and
no new UART/parser errors. Beacon+160 deadline is earlier than receive+200 in both;
second fault observed at195ms receive age supports beacon expiry. Exact latch tick
and reason no qualified intent appeared are not proven by non-atomic snapshots.
No raw Hand GPIO27 trace; only operator button reports/software flags available.
No Bridge FIRST_FAULT captured, no sustained RF TX lock established; RF counters/
late/missing callback recovery not directly verified. Full directions/active STOP,
controlled loss/reconnect/held-boot/reset safety not verified.636 snapshots inhibit,
STBY latch/input LOW/TIM4 clock OFF; no physical stopping claim. Operator released
Hand/Neutral, captures closed. No source edit/rebuild/candidate/stage/commit/push;
pre-existing dirty develop workspace/index empty preserved.9258 history files intact.
[Closeout / evidence / uncertainty](docs/testing/B1_ICR_RF_POLICY_HARDWARE_RETEST_CLOSEOUT.md).
Next single step: REVIEW hardware closeout/evidence; stop before correction or retry.
B1 not PASS; no B2; MOTOR-STARTUP-01 OPEN.

**Previous software checkpoint — B1 ICR RF transport/fault policy (11/12/2026): IMPLEMENTED / HOST TESTED / BUILT; NOT FLASHED / NOT HARDWARE VERIFIED.**
Frozen ticket26 is Bridge STATUS4, ESP_OK, no published callback at50ms; actual
late/missing callback cause remains unconfirmed. Confirmed policy problem:
callback deadline breach alone permanently latched global LINK_FAULT. ICR now
retains/quarantines the sole TX ticket, revokes intent (Bridge sticky STOP/session
fence; Hand release/new-press gate), services RX, and only retires TX on its real
matching completion. No missing-callback ticket reuse or in-place SDK restart;
permanently missing callback/API rejection without completion stays blocked until
separately authorized restart. Hard integrity/ownership/FIFO faults still latch.
50ms detector, session validation, STOP and STM32 beacon/source timeout unchanged;
legacy ICR-OFF preprocessed code unchanged. Normal+ASan/UBSan PASS: ICR11groups,
STM32 adapter2441checks, RF19cases, Bridge21cases, Hand5cases, related legacy.
Final Hand769952/Bridge757920 built separately with unchanged configs; STM32
9824-byte image retained, common/controller dependencies unchanged.9018 historical
evidence/archive files preserved. No board/USB/serial/ST-LINK/flash/reset/operator
action, motor/PI/encoder change, stage/commit/push. Branch develop HEAD unchanged,
index empty. This corrects fault policy; it does not establish a hardware RF fix.
[Closeout / selected firmware / limitations](docs/testing/B1_ICR_RF_TRANSPORT_POLICY_RESOLUTION.md).
Next single step: separate VM-OFF B1 hardware retest with the selected pair.
Hardware B1 remains FAIL/BLOCKED; no B2; MOTOR-STARTUP-01 OPEN.

**Previous hardware checkpoint — corrected B1 hardware retest (11/12/2026): FLASHED / VERIFIED; ACCEPTANCE FAIL, blocked before functional input.**
Corrected Hand769840/Bridge757568 flashed once each, write hashes/boot ELF prefixes
match accepted correction. STM32 retained: HOTPLUG9824-byte readback matches
2632ab35...fad9acba, no STM32 reset/flash. Operator VM-OFF/wiring/Neutral/released
confirmed once. Hand calibration/Neutral PASS; no stable corrected-pair baseline.
Bridge FIRST_FAULT reason9 RF_LINK: ticket26 STATUS start/submit1311ms, return1312,
timeout1361 (50ms), queue0/waiting1, last callback ticket25 at1272; RF overflow/
badcb/senderr/badlen/stale0, owner pollgap1/max3ms. Current callback-deadline
condition differs from the fixed timely-callback49/owner50 case. Low-level reason
for missing/late callback remains unconfirmed; old hardware cause not retroactively
resolved. STM32 receives LINK_FAULT with current Bridge ID, remains inhibited.
Preparation UART counter35→2771/parse0→5; after captured boot counters/RX freeze,
not a healthy baseline. Current Hand ID0; cumulative accepted values are history.
No gesture/K0/loss/reset/reconnect trials; lifetime starts0/stops0, recoveries1 is
old session history. STBY register/input LOW, TIM4 clock OFF, no unexpected auth.
No source edit/rebuild/candidate or retries; captures closed, evidence preserved,
`develop` at277d4c2808ea805b6dc410d36273b3fb15e14f79, index empty, no commit/push.
[Retest closeout / frozen first-fault](docs/testing/B1_ICR_HARDWARE_RETEST_CLOSEOUT.md).
Next single step: separate SOFTWARE-ONLY investigation of RF callback ticket26/
reason9 from this evidence. No B2; MOTOR-STARTUP-01 OPEN.

**Previous software checkpoint — B1 ICR LINK_FAULT correction (11/12/2026): IMPLEMENTED / HOST TESTED / BUILT; NOT FLASHED / NOT HARDWARE RETESTED.**
Confirmed software bug: timely RF callback49ms already queued, owner poll50ms
incorrectly latched timeout before FIFO consumption. ICR-only fix honors matching
callback timestamp without changing50ms deadline, ownership validation, STOP or
command freshness. Real timeout/event loss/duplicate/ticket errors still fault.
Original hardware LINK_FAULT's exact Bridge cause remains UNCONFIRMED because
old firmware/logs lack first-cause data. Bridge production correction now records
one first-fault reason/RF snapshot, logs only after safe-off notification TX or
200ms watchdog bound if UART cannot send. No diagnostic profile/candidate chain.
Host normal+ASan/UBSan PASS: ICR11 groups, actual STM32/RF adapters, actual Bridge
entry15 cases and legacy Hand/RF regression. Second K0 when READY does not renew
session or authorize movement; operator's2-press correction retained.
Hand/Bridge rebuilt separately with identical configs; STM32 dependency hashes
unchanged,9824-byte initial image retained. No board/serial/ST-LINK/flash/reset or
operator action in this software phase. Initial B1/hardware/M9 evidence preserved;
`develop` at277d4c2808ea805b6dc410d36273b3fb15e14f79, index empty, no commit/push.
[Root-cause certainty / correction / identities / retest plan](docs/testing/B1_ICR_LINK_FAULT_RESOLUTION.md).
Next single step: operator/ChatGPT review software correction before separate
VM-OFF retest. Hardware B1 acceptance still FAIL; no B2; MOTOR-STARTUP-01 OPEN.

**Previous hardware checkpoint — B1 ICR (11/12/2026): FLASHED / VERIFIED; ACCEPTANCE FAIL, stopped before Hand functional trials.**
Three selected B1 images flashed once; ESP write hashes/boot identities match,
STM32 BIN9824bytes readback matches2632ab35...fad9acba. VM physically disconnected.
Hand calibrated Neutral; baseline4693ms received233 command updates with no new
UART/parser/overflow errors. Startup/console window had35 UART notifications.
K0 cleared initial TRANSPORT latch once and returned READY without START.
**Operator correction: K0 was physically pressed TWICE**; sampled HELD→RELEASED→HELD
agrees, while recoveries remains1. This is not proof of a one-press test or cause
of the later fault. Before functional instructions, TRANSPORT fault recurred;
latest validated packet LINK_FAULT(type5) from Bridge. Cause inside Bridge not
confirmed. Final starts0/stops0/authorization0/inhibit1, STBY register/input LOW,
TIM4 clock OFF; no waveform/physical STOP or powered safety claim.
Four directions/dead-man/STOP/loss/reset/reconnect hardware trials NOT RUN.
No firmware source edits/rebuild/new candidate/K0 retry after failure; captures
closed.6015 historical files and B1 artifacts/manifests/source hashes preserved;
`develop` at277d4c2808ea805b6dc410d36273b3fb15e14f79, index empty, no commit/push.
[Hardware closeout / corrected K0 record](docs/testing/B1_ICR_HARDWARE_CLOSEOUT.md).
Next single step: operator/ChatGPT review LINK_FAULT evidence before any separate
correction task; no B2. MOTOR-STARTUP-01 remains OPEN.

**Previous software checkpoint — ICR B1 (11/12/2026): IMPLEMENTED / HOST TESTED / BUILT; NOT FLASHED / NOT HARDWARE TESTED.**
Operator approved Integrated Control Runtime (Option B). Active branch `develop`;
M9 preservation checkpoint `277d4c2808ea805b6dc410d36273b3fb15e14f79` remains on
`feature/demo-runtime`; no implementation commit or remote push.
Hand MPU6050/button → ESP-NOW → Bridge UART2 → STM32 independent ICR profile.
Protocol v2, session handshake, sequence/freshness, sticky STOP, no-auto-resume,
small Safety FSM and local K0 recovery. HAND only, permanent output inhibit;
no PWM/STBY activation, no simulated obstacle CLEAR authority.
Grant per REPORT/Epoch/Atomic Closure/RX Clean Barrier/Work Budget/M2 diagnostics
are superseded for this path; do not flash M2-D1 or continue old-architecture debug.
Historical results and limitations remain unchanged below.
[ICR architecture](docs/architecture/ICR_B1.md) ·
[B1 software closeout/results/identities](docs/testing/B1_ICR_SOFTWARE_CLOSEOUT.md) ·
[future VM-OFF runbook](docs/testing/B1_ICR_HARDWARE_RUNBOOK.md).
MOTOR-STARTUP-01, real obstacle hardware, powered/model integration and Voice
end-to-end remain open. Next step: operator/ChatGPT review this software result
before a separate VM-OFF hardware task. No hardware action in this task.

**Previous checkpoint — historical M9:** **M9 M2 closure diagnostic D1 — IMPLEMENTED / HOST TESTED / BUILT; no functional correction; hardware blocker still OPEN**.
[M2 software closeout / reproduction / final diagnostic identities](docs/testing/M9_M2_BLOCKED_SOFTWARE_CLOSEOUT.md).
ACK recovery clears blocked at144425; episode144535 is new. GL physical clean
retirement does not atomically publish M2; guard10ms predates Work Budget.
Archived D1 host reproduction with forced CLOCK_RETRY gives exact M2age11ms/
physicalage3ms/ring1/parser27; normal closure reaches ARM_GATE. This is not proof
of the MCU retry reason: old frozen evidence lacks post-ACK candidate/RC history.
No policy/guard fix justified. M9-only read-only post-ACK episode/RC diagnostics
prepared, original ACK80ms/RX32/Safety safe-points/4max5/STOP/Grant unchanged.
New reproducer30 runs, ACK144, candidateON Demo60 and related normal+san suites
PASS; one final isolated M9 build0errors/0warnings. Four critical object bodies
byte-identical ACK D1. Final BIN33500bytes SHA4532bde4...8802de8; NOT FLASHED.
2038 protected hashes/23 old configs/all old archive verifiers preserved; no
board/serial/ST-LINK/reset/flash/operator action, no stage/commit/push,index empty.
Next proposed single step: review then separate M2-D1 VM-OFF hardware diagnostic,
not Motion integration. D2/startup framing/DWT/MOTOR-STARTUP-01 remain OPEN.

**Previous hardware checkpoint:** **M9 ACK D1 hardware — ACK eligible/recovery COMMIT PASS to WAIT_NEUTRAL; subsequent M2 RX_BACKLOG blocks continuation; ARM_GATE NOT VERIFIED**.
[D1 hardware closeout / frozen snapshots](docs/testing/M9_ACK_D1_HARDWARE_CLOSEOUT.md).
One D1 flash/readback32368bytes matches a3b80710...0da161. Operator VM/wiring/
power/Neutral/released buttons confirmed once; consoles open once. Baseline
REPORT/Grant progress with HAL/recovery0. One K0 press/release:debounced/M2edge
144424ms,mask0,basis_at144390/age34ms,prepare+commit144425ms,WAIT_NEUTRAL,
epoch0250ee92f3bcf7f2→f3. No retry/cancel/API rejection; frozen double-read equal.
Then first M2 RX_BACKLOG capture144546ms,blocked_at144535/age11ms versus current
physical episode144543/age3ms,ring1/parser27. StateFAULT_LATCHED/RX_BACKLOG,
epochf4; physical backlog counter/capture0 and UART recovery/HAL0. ACK80ms did
not reject this D1 attempt; original V5 exact edge still unknown. Underlying
M2 closure/blocked progress cause not established; no claim of durable ARM_GATE.
Final HALmax5/TIMEBASE0,DWTmax79285/over-max0,inhibited/unarmed/outputs0.
No Hand ARM/retry or code/build/new candidate. Captures closed;209 source/2035
protected hashes/23profiles and all old manifests preserved,index empty,no
stage/commit/push. D2/startup framing/DWT/MOTOR-STARTUP-01 OPEN. One proposed
next step: separate software-only M2 blocked/atomic closure reproduction after
successful ACK,not Motion integration.

**Previous software checkpoint:** **M9 ACK diagnostic D1 — IMPLEMENTED / HOST TESTED / BUILT; NOT FLASHED at software closeout**.
[ACK software closeout / diagnostic identities / hardware plan](docs/testing/M9_ACK_SOFTWARE_CLOSEOUT.md).
V5 exact edge cause remains unconfirmed; no functional policy correction.
Neutral basis is committed Grant issued_at,not staged/arrival/commit-now;80ms
freshness already exists in M2. Host reproduces stale176 rejection despite fresh
staging,valid recovery,STOP/session cancellation and expiry across commit retry.
20normal-stream press phases recover in controlled host model,no auto-arm.
Opt-in SF_ACK_DIAGNOSTICS only in M9:552-byte frozen edge/reject/prepare/retry/
terminal/API-refusal snapshots plus debounced K0/staged-vs-committed anchors.
6 related suites normal+ASan/UBSan and one isolated M9 D1 build PASS0errors/0warnings.
32 feature-OFF ARM Safety text sections and2 atomic validate/publish functions
even ON match V5; RX32/safe-points/4max5/80ms/Grant/STOP/HAL/main unchanged.
D1 BIN a3b80710...0da161,32368bytes; no board/serial/ST-LINK/reset/flash/operator
actions. V5 artifacts/evidence and2032 protected hashes/23old profiles preserved;
209 D1 inputs archived,index empty,no stage/commit/push. Hardware root/ACK success
not claimed. D2/startup framing/DWT/MOTOR-STARTUP-01 OPEN. Stop software phase;
one proposed next step: separate VM-OFF D1 hardware diagnostic with one K0 edge.

**Previous checkpoint:** **M9 V5 functional retest — FAIL: one K0 input delivered, ACK recovery/ARM_GATE not achieved; stopped before Hand ARM**.
[Functional retest closeout / raw evidence](docs/testing/M9_V5_FUNCTIONAL_RETEST_CLOSEOUT.md).
Same V5 readback verified; consoles opened once/cal1Neutral/stable delta baseline.
K0 presses1/releases1/API level deliveries2,rejected_context0.203 live samples
allFAULT_LATCHED/GUARD,PROBE,command0,unarmed,epoch7b6a9b8377b291c5 unchanged;
no committed recovery observed. No Hand press or ACK retry. Basis age~176ms in
first held sample is an eligibility clue, not exact edge/rejection proof; next
software-only review must distinguish gating from candidate/closure cancellation.
Baseline→final REPORT+3710/Grant+5155,deltaHAL/recovery/TXfail/rejectedREPORT0;
TIMEBASE/backlog/overflow0. Inhibited1/outputs0; HALmax5,DWTmax80735/over-max7
unchanged and OPEN. ARM/RUN/four directions/bothSTOP/link-loss/reconnect NOT RUN.
No firmware edit/build/V6/flash/reset; captures closed,old manifests/205 source/
2029 protected hashes preserved,index empty. D2/startup framing/DWT/MOTOR-STARTUP-01
OPEN. One proposed next step: separate software-only ACK eligibility/clean-cut/
commit review using this evidence; no Motion integration yet.

**Previous checkpoint:** **M9 V5 UART diagnostic — configurations/identities and observed steady REPORT link verified; boot-correlated FE electrical root cause OPEN**.
[UART diagnostic closeout / raw evidence](docs/testing/M9_UART_LINK_DIAGNOSTIC.md).
Same V5 readback c0a96544...89be6ea, no firmware edit/build/flash/V6. Console UART0
and Bridge UART2 independently1152008N1; actual STM32 HSI/PCLK1 nominal16MHz,
BRR0x8B,AF7/OVER16 correct. MAC/digest prefixes identify Hand/Bridge at stable
by-paths; ttyUSB numbering changed after reconnect. Initial Hand cal0/POSE at
reference-70.5deg explains REPORT0. Authorized power/contact/Neutral preparation
restores cal1/Neutral; operator confirms missing STM32 logic power during failed
SWD reads, then powers it and same SWD4MHz works. No firmware/debug-auth diagnosis
from unpowered target. Console-open/ESP boot window adds50 HAL notifications/
25 RX_HW recoveries; subsequent20385ms planned steady window adds765 REPORT/
951 Grant with0 new errors/recovery. From post-startup to final129625ms counters
stay50/25,REPORT+4963/Grant+6051; exact electrical/control-line trigger unproven.
One INVALID/DWELL among42 steady classifier records; not all-Neutral continuity.
Final HALmax5/TIMEBASE0/backlog0/overflow0,inhibited/unarmed/outputs0; DWTmax80523/
over-max6 remains OPEN. No ACK/ARM/RUN/direction/STOP functional verification.
Old manifests/205 source/2029 protected hashes preserved,index empty,captures
closed. D2/MOTOR-STARTUP-01/DWT OPEN. One proposed next task: functional V5 VM-OFF
with console/calibration settled before UART baseline/local ACK; not started here.

**Previous checkpoint:** **M9 V5 functional integration VM-OFF — PRECONDITION FAIL / BLOCKED: UART FE/RX_HW recovery; stopped before ACK/ARM**.
[Operator-approved decision / functional test record](docs/testing/M9_V5_FUNCTIONAL_INTEGRATION.md).
Current V5 readback30996 bytes matches accepted c0a96544...89be6ea; no flash/reset.
At ticks112555→136337, HAL error notifications1900→1950(last4/FE), recovery950→975,
RX_HW causes+25, HELLO+224/Grant TC+1098,REPORT0. App active faults0 but latched
state5/GUARD persists; epoch changes with recovery. Backlog/overflow/TIMEBASE0;
HAL max5,DWT max78621/over-max0,inhibited/unarmed/outputs0. ESP console captures
undecodable at115200; live Hand/Bridge identity/calibration/fresh Neutral not
confirmed. Functional ACK/ARM/RUN/directions/both STOP/link-loss tests NOT RUN.
No code/build/V6/reset/ACK retry; raw captures closed, all old manifests/205
source hashes/2029 protected files preserved,index empty. One proposed next step:
separate focused UART link/baud/clock/signal verification with existing V5.

**Decision retained:**
Recommendation A approved11/12: keep V5, allow functional ACK/ARM/RUN/directions/
STOP/reconnect testing with VM physically disconnected and backend inhibited.
Historical Test A remains FAIL; DWT timing limitation OPEN. No deadline/guard
change, no powered motor acceptance. No mandatory repeat60s Test A; firmware
TIMEBASE/backlog/unexpected recovery and authorization/output/STOP violations
still stop affected testing. No firmware edits/rebuild/V6 or timing optimization.

**Previous hardware checkpoint:** **M9 V5 hardware-only — FLASHED / IDENTITY VERIFIED; Test A FAIL — DWT Safety timing acceptance; no TIMEBASE observed**.
[V5 hardware closeout / raw evidence](docs/testing/M9_V5_HARDWARE_CLOSEOUT.md).
One STM32 V5 flash/readback30996 bytes matches accepted BIN SHA c0a96544...89be6ea.
Hand/Bridge runtime identities match retained images; no ESP flash/intentional reset.
REPORT327→2349 and Grant472→3291 across60641ms firmware; backlog/recovery/HAL/
overflow0,high-water29. HAL maxSafety5ms,timefault0/missed0/first-deadline invalid,
but DWT max81064 cycles at configured16MHz=5.0665ms,over-max1 at tick71153;
runbook requires over-max0. Final passive evidence count2, same maximum; no
TIMEBASE latch. Exact causative path/event timestamp unknown; sparse live SWD
reads are non-atomic and may perturb execution. One INVALID/ACCEL among121
classifier records, otherwise Neutral/cal1; no continuous all-Neutral acceptance.
All9 snapshots inhibited/unarmed/outputs0,ACK0. Test B ACK/ARM/RUN/directions/
release-STOP/link-loss NOT RUN. Captures closed; no source edit/rebuild/V6 or
reset/ACK retry.205 source/2029 protected files,23 historical profiles and old
archive manifests preserved. Index empty; no stage/commit/push. D2 and
MOTOR-STARTUP-01 OPEN; no motor/Motion/M8/PI/startup changes. Stop for review;
one proposed next step is a separate software-only review of V5 timing evidence.

**Previous software checkpoint:** **M9 Safety timing V5 — IMPLEMENTED / HOST TESTED / BUILT; NOT FLASHED at software closeout**.
[V5 software closeout / identities / timing assessment](docs/testing/M9_SAFETY_TIMING_SOFTWARE_CLOSEOUT.md).
M9-only opt-in keeps RX32/one closing candidate, adds real Runtime safe-points
before8-byte work groups/closing decode; no callbacks on empty RX, at most5/poll.
Safety remains nominal4/max5ms; no fake Safety anchor, WB or deadline extension.
Synthetic workload reproduces V4-like6ms crossing with feature OFF and max4ms
with V5; genuine long units/slow dispatch still TIMEBASE, sustained RX still
backlog.7 relevant suites normal+ASan/UBSan and isolated V5 build0errors/0warnings
PASS. Phase/byte-offset first-deadline breadcrumbs added; physical source of
V4's2.392ms gap is not proven. V5 has no MCU timing/hardware acceptance yet.
23 historical profile blocks,2029 protected files and V2/V3/V4 evidence preserved;
no board/serial/ST-LINK/reset/flash or operator hardware requests in this task.
Runtime Foundation/HAL/IRQ/main/D2 bodies unchanged. D2/MOTOR-STARTUP-01 OPEN;
no Motion/M8/PI/startup changes. Index empty, no stage/commit/push. Stop for review
before a separate V5 VM-OFF hardware retest.

**Previous hardware checkpoint:** **M9 V4 hardware-only — FLASHED / IDENTITY VERIFIED; TEST A FAIL — TIMEBASE**.
[Hardware closeout / raw evidence](docs/testing/M9_V4_HARDWARE_CLOSEOUT.md).
One STM32 V4 flash verified;30812-byte flash readback exactly matches accepted
BIN SHA6155bca3...ce31510. Hand app digest verified/unchanged, one neutral
calibration boot; Bridge runtime identity matches previous control image.
Boot tick146 inhibited/unarmed/outputs0. First deadline at10709ms vs previous
Safety10703:6ms >5ms, RT_TIME_DEADLINE16; observed at tick40943 with active
TIMEBASE16+GUARD32,epoch0,inhibited1/output0. Real328 staged REPORT/472 Grant TC,
backlog/recovery/HAL/overflow0,high-water25 within limited window; no60s valid
REPORT acceptance. Test B ACK/ARM/RUN/directions/release-STOP/link-loss NOT RUN.
Stopped before authorization; no source fix/rebuild/V5/reset-or-ACK retry.
Captures closed;204 source hashes,2026 protected files and old evidence manifests
preserved; index empty, no stage/commit/push. Next proposed single step: review
the V4 first-deadline episode in a separate software-only task, not started here.
MOTOR-STARTUP-01 and D2 remain OPEN; no motor/Motion/M8/PI/startup changes.

**Previous software checkpoint:** **M9 RX32 software candidate — IMPLEMENTED / HOST TESTED / BUILT**.
[Software closeout / identities / next hardware plan](docs/testing/M9_RX_BACKLOG_SOFTWARE_CLOSEOUT.md).
M9_Comm_Physical alone selects bounded32 bytes/one closing candidate; historical
profiles retain8. Seven relevant suites PASS normal+ASan/UBSan;8-vs32 matrix
reproduces backlog at2ms/jitter with8 and closes with32; genuine unclosed stream
still faults. No WB, protocol, Safety, cadence or D2 recovery change. One isolated
V4 build0errors/0warnings, not flashed or hardware-tested.23 old profile blocks
and2026 protected artifact/config/metadata hashes preserved. Software-only phase
has no new board access, reset/flash or physical-input requests; captures closed.
Earlier mixed-phase V2 captures backlog with HAL0/overflow0; V3 slice32 experiment
records Safety6ms/TIMEBASE before any REPORT, so MCU timing acceptance remains
OPEN. V4 does not establish hardware RX_BACKLOG resolution or full ACK/ARM/RUN.
D2 and MOTOR-STARTUP-01 remain OPEN; no Motion/M8/PI/startup changes. Index empty;
no stage/commit/push. Stop for operator review before a separate hardware task.

**Previous closed hardware checkpoint:** **M9 Three-board hardware — PARTIAL; RX_BACKLOG blocks full authorization**.
[Hardware closeout/raw evidence](docs/testing/M9_THREE_BOARD_HARDWARE_CLOSEOUT.md).
Accepted3 firmware artifacts/configs/203 source hashes matched; flashed and tool-
verified on MAC-identified Hand/Bridge and ST-LINK-identified STM32, no rebuild.
Operator confirms VM disconnected/UART wiring; GPIO27 and K0/PE4 each measured
released3.2V/pressed0V. Real MPU calibration/neutral REPORT and bidirectional
HELLO/GRANT/RF/UART counter progress observed. Physical K0 clear reaches WAIT_NEUTRAL
at tick1414172ms, followed by FAULT_LATCHED/RX_BACKLOG at next sample1414423ms;
251ms is sample spacing, not measured response latency.1060 live samples retain
inhibited1/motor_enabled0/setpoints0; no ARM/RUN or full motion-control PASS.
Four-direction control, active release-STOP and dedicated held-boot/reconnect
tests remain unverified. Final FAULT_LATCHED/RX_BACKLOG, GUARD32,unarmed/inhibited.
Operator chose evidence-only closeout with current firmware; no source/profile
fix, rebuild, further flash, stage/commit/push. Captures closed.
[Read-only runtime trace](docs/testing/M9_DEMO_RUNTIME_TRACE.md) confirms
M9_Comm_Physical inherits simplified Demo_Comm D3.2, with no linked WB engine;
RX bounded slicing/backlog/recovery remain. No evidence proves D2 BUSY caused
the M9 backlog. No fix/rebuild/flash authorized in that trace. Any next fix must
target this actual Demo path before repeating VM-OFF authorization.
D2 remains OPEN; not established as the cause of every backlog/recovery.

**Previous software checkpoint:** **M9 Physical Hand input / STM32 local ACK — IMPLEMENTED / HOST TESTED / BUILT**;
[implementation/evidence/three-board runbook](docs/testing/M9_PHYSICAL_INPUT_ACK.md).
Operator confirms Hand GPIO27 momentary NO active-low and K0/PE4 active-low
continuity. Both bindings use internal pull-up; external Hand10k not confirmed
installed, powered input voltages remain hardware-test pending. NEED_RELEASE /
RELEASED / HELD,20ms qualification, first raw HIGH stops immediately; current-Grant
ARM edge cannot migrate to another Grant/session. PE4 polling is main-only through
existing ACK API in isolated `M9_Comm_Physical`, with permanent output inhibition.
13 focused suites normal+ASan/UBSan PASS; Hand/Bridge ESP-IDF5.4.1 builds and one
isolated STM32 communication build PASS.23 old XML configuration blocks and2005
artifact/config files remain unchanged. No flash/reset, hardware or motor test.
Next: operator three-board VM-OFF input/authorization/STOP/recovery verification.
ACK during active Grant can cause existing UART cancellation/recovery/session GUARD;
held ACK is never retried automatically. D2/RX_BACKLOG stability remains open.

**Previous M9 software checkpoint:** Hand control input / RF profiles,
[original report](docs/testing/M9_HAND_CONTROL_INPUT_RF.md), before physical binding.
Real MPU6050/classifier feeds existing Hand Policy through a separate synchronized
mailbox with post-Grant acquisition and session-neutral barriers. New isolated
Hand/Bridge `sdkconfig.m9_hand_control` profiles use existing fixed-channel6 RF
policy and confirmed peer/UART mapping; AP/UDP/observation are OFF.11 focused host
suites PASS normal+ASan/UBSan; new adapter8groups/808checks per mode; both ESP-IDF5.4.1
esp32 builds exit0. That earlier profile keeps ARM/enable false; its accepted
artifacts/evidence remain preserved. New physical-input builds use separate
`build/m9_physical_inputs` directories and the opt-in button overlay. No STM32
Motion integration or full RF control Hardware PASS follows from either build.

**Previous checkpoint:** **M8 Software-First — CODE WRITTEN / HOST TESTED**.
[M8 closeout](docs/testing/M8_SOFTWARE_FIRST_CLOSEOUT.md): portable Sensor Measurement
and Obstacle Monitor cores complete offline; 14 groups/539 and22 groups/639 checks
per mode PASS, normal + ASan/UBSan; Motion Monitor16/2600 and Control25/22132
regressions PASS. Existing source/config hashes still match the recorded evidence;
closeout does not rerun tests or rebuild STM32. All23 profiles exclude the new cores.
M8 hardware and Safety/Motion integration remain pending. No soldering iron yet;
two GY-530 VL53L0X headers remain unsoldered, never powered/I2C-tested. Defer M8
hardware until the HAND branch is completed and soldering tools are available.
No mock CLEAR may authorize real motors. M8 is not complete or Hardware PASS.

**Latest closed hardware milestone:** **M7.4 — Conditional Hardware PASS:
Motion Monitoring & Fault Handling; Motor Startup Reliability Blocker Open.**
[Primary closeout / MOTOR-STARTUP-01 / M8 handoff](docs/testing/M7_4_MOTION_MONITOR_CLOSEOUT.md),
[independent verification](docs/testing/evidence/M7_4E_CLOSEOUT/verification.json).
Offline audit confirms8 unique traces/585records: Stage A5/395 VM-OFF synthetic,
Stage B3/190 powered real encoders;69 frozen snapshots. All8 traces complete,
no drops,ACKs verified. Stage A startup/no-motion/mismatch/wrong-direction trips
440/1100/1321/120ms,global safe-off/latch,4 CLEAR successes and3 STOP-blocked clears
(selectors2,3,5;no separate selector4 denied test);healthy synthetic left90.45°.
Stage B FORWARD real dual rotation,RUNNING/confirmed3,active STOP initiated936ms
from START before2000ms deadline,final positions411/448,RPM0/CCR0/faults0. Right
startup later than left per operator;strong confirmationA280/B140ms. Two powered
TURN_LEFT attempts FAIL to start right motor;both STARTUP_FAILURE A at440ms,
mask1/confirmed2,trip counts+1/−158,global commanded outputs/PI/authority off.
Peak A duty198‰ then197‰ (second trace independently checked),cap200 unchanged.
One powered CLEAR succeeds and leaves DISABLED/no auto resume;third powered run
ends FAULT_LATCHED/ACK3 with no subsequent CLEAR/movement per archive/operator.
Only startup failure has physical powered fault coverage;other detectors synthetic/
host. STOP936ms is START-to-STOP initiation,not response latency;software off ticks
are not electrical/mechanical measurements. No powered pivot completion or ground
acceptance. Unloaded only,nominal43mm/1400CPR,track≈0.120m operator-measured;source
capacity/dynamics,BMS thresholds,physical angle,Gen12 and production integration open.
**MOTOR-STARTUP-01 OPEN:** delayed/failed right starts from M7.2/M7.3 and two current
pivot failures. Root cause unverified. No gain/cap/440ms threshold/boost changes.
Resolve before ground/full powered system tests;M8 offline cores are now host-tested,
while sensor hardware is deferred and M9 HAND logic/communication remains VM-OFF.
Fuse timeline: no external fuse in M6–M7.3/Stage A;operator confirms installation
before Stage B,rating/type/coordination still unverified. Raw history retained.
Latest regression: core/integration/control normal+sanitizers and compiled-C replay
pass;PI units pass directly,legacy21-profile PI wrapper limitation reported. Two
M74 isolation checks pin M7.3 baseline and preserve21 accepted profiles+2 additions;
no firmware rebuild/device/SWD/flash/reset/motor operation in E. Exact tested ELFs/
BINs and full1554-file local archive preserved;curated8traces/thesisCSV/logs retained.
Checkpoint authorized by closeout task,focused selective staging only,no push.

**M8.1 hardware update — 10/12/2026, operator-confirmed:** two Stem A-Z GY-530
VL53L0X modules received, same PCB/pinout; latest operator reading CJVL53LxX V2
(one character unclear). Six pins
VCC/GND/SCL/SDA/GPIO1/XSHUT; headers unsoldered, never powered/I2C-tested.
Front/rear deployment proposed: shared I2C, independent open-drain XSHUT,
polling, 7-bit addresses0x30/0x31 after default0x29. Electrical topology,
regulator/pull-ups/XSHUT rail remain UNVERIFIED; auxiliary IC has10 pins, marking
unreadable/function unknown. Operator confirms STM32_F4VE/F407VET6, PB8/PB9 on
right J3 and PC4/PC5 on left J2 below PA6/PA7, no visible external wires on these
four pins. Firmware allocation remains feasible. Reference schematic shares PB8
with nRF IRQ and PC5 with TFT touch PEN via R17 marked1.5kΩ; socket population,
actual resistors/loading and electrical continuity still need checking. Published
header numbers disagree; use board GPIO labels, not assumed numeric positions.
[M8.1 proposed wiring and verification gates](docs/hardware/CURRENT_HARDWARE_BOM.md#m81--hai-module-vl53l0x-confirmed-hardware-proposed-interface).
No real distance acquisition or STM32 sensor integration; VM remains physically disconnected.

**Historical C/D pre-hardware readiness phase:** **M7.4C/D — INTEGRATION / HOST / BUILD VERIFIED; awaiting
operator-assisted hardware verification.**
[Integration/runbook](docs/testing/M7_4CD_MOTION_FAULT_INTEGRATION.md),
[software/build evidence](docs/testing/evidence/M7_4CD_INTEGRATION/verification.json).
Two isolated M74 profiles reuse the approved core/thresholds and M73 pipeline;
monitor faults inhibit both outputs/CCR/STBY,stop PI,revoke authority and latch
reason/wheel before further output. Explicit sequenced CLEAR only for qualified
monitor faults,complete saved trace,fresh stationary200ms and no other source;
DISABLED after clear,new ARM/START required. VM0 synthetic scenarios1..5 require
explicit commands;VM1 compiles them out. No boot movement or production integration.
Targeted normal/sanitizer integration passes:VM0 24390 and VM1 fake-HAL3909 checks,
plus5 helper tests;approved core/replay,control and previous motion/bench tests pass.
Both new STM32 profiles build0 errors/0 warnings;all21 previous profile XML/source/
ioc and original artifacts remain unchanged. No old firmware profile rebuild.
Version0x70401,status528B,record336B,trace101008B;host adapter6336B. RAM sizing is
not WCET/peak-stack or physical shutdown proof. Full identities and actual ELF
symbols retained. No device contact,flash/reset,motor command,stage,commit or push.
Stage A VM physically OFF: safe boot,four injected faults,latch/clear and healthy
completion PENDING operator evidence. Stage B powered requires Stage A review,
reviewed source-protection arrangement and explicit readiness;not authorized yet.
Operator correction09/12/2026: **no external fuse has ever been installed**,including
M6–M7.3 trials;planned for full assembly. Incorrect BOM/M7.2 prose corrected,raw
historical bytes/manifests retained. [Current power gate](docs/hardware/POWER_PROTECTION_STATUS.md).
Battery supplier protection exists as advertised;discharge-current threshold/response
and full-path adequacy remain unverified. Install suitable fuse/verify supply before
loaded/ground motion;M6.3C deviation and source gate remain. No ground/M8/M9 work.

**Previous software phase:** **M7.4B — CODE / HOST / REPLAY VERIFIED.** Not Hardware PASS;
STM32 integration awaits review/authorization for M7.4C.
[Core implementation and verification](docs/testing/M7_4B_MOTION_MONITOR_CORE.md),
[machine summary](docs/testing/evidence/M7_4B_MOTION_MONITOR/verification.json).
The approved [M7.4A design](docs/design/M7_4_MOTION_FAULT_MONITORING_DESIGN.md) and
original replay remain unchanged. New isolated pure-C MotionMonitor: four detector
reasons, per-wheel attribution, global inhibit request, first-fault latch, explicit
owner-qualified clear/new generation; no output/PI/Grant authority. No runtime wiring.
16 host scenario groups / 2600 checks per normal/sanitized mode pass, plus actual C
replay 234 trial/configuration cases / 936 parity checks per mode: 26 independent traces,
2861 original records. Gen9 A hypothetically trips at 440 ms before its 500 ms historical
motion deadline (60 ms margin); 21 powered controls do not trip, 19 startup-confirmed,
two short trials censored. Candidate 500 ms remains unable to detect before termination.
Startup defaults: 5 RPM / 60 ms + 6 counts / 440 ms; running-loss 2 RPM / 200 ms,
mismatch 8 RPM / 300 ms
with 1000 ms grace, wrong-direction −2 RPM / 100 ms + 4 counts; owner stationary
recovery 200 ms.
Eight related suites pass normal/sanitizer. All 21 STM32 profiles/ioc remain unchanged;
no firmware profile rebuild, hardware interaction, flash/reset or motion command.
Host context 296 B, input 72 B, output 52 B; not target WCET/stack/physical shutdown evidence.
Slowest healthy startup confirmation 420 ms leaves only 20 ms margin:bench thresholds
are not loaded/ground approval. Positive hardware running-loss/mismatch/wrong-direction
validation, Gen9 root cause, Gen12, loaded/source/ground/production assessment remain open.
Source fuse/main-switch statements in M7.2C-C and M7.3 conflict; current wiring must
be reconciled before powered approval. Prior evidence/artifacts/IDE metadata preserved.
No staging, commit or push; stop before M7.4C integration.

**Previous closed milestone:** **M7.3 CLOSED — Conditional Hardware PASS — Unloaded Bench,
Encoder-derived Motion Verification.** M7.3F checkpoint review approved;checkpoint
commit authorized. Historical phase reports retain their pre-commit review status.
[Final verification/readiness](docs/testing/M7_3F_FINAL_VERIFICATION.md),
[1053-record thesis data](docs/testing/evidence/M7_3F_CLOSURE/timeseries.csv),
[reproducible metrics](docs/testing/evidence/M7_3F_CLOSURE/verification.json).
Eleven unique hardware traces:4 VM-OFF/333 records preserved and7 powered/720 records
across2 MCU boot sessions. P1-G1 verifies500ms deadline shutdown,TIMEOUT5/FAULT7,
fault512;it is not active-STOP success. Operator VM-disconnected software reset
recovery24/24 PASS;no external runtime fault-clear command exists. P2-G1..G4 verify
forward/backward/short pivots with STOP. Full LEFT/RIGHT crossed encoder-derived90°
automatically at1842/1833ms and settled at+93.2946°/−93.2486°,overshoot3.2946°/3.2486°.
Each wheel meets50% contribution at crossing/final. Final safety39/39 PASS;trace6
COMPLETED is preserved despite later live STOPPED,position−56/+93 stable for3005ms.
Encoder-derived angle is not independently measured physical vehicle orientation;
physical automatic-stop confirmation has not explicitly been supplied. One full
trial/direction,no statistical repeatability or ground/loaded accuracy claim.
A reaches signed5RPM later than B in5/7 trials;startup mismatch/root cause and M7.2
one-wheel failure remain unresolved. Accepted M7.3 has no early no-motion/startup protection.
Before ground motion require M7.4 bounded startup/no-motion/mismatch monitoring,
global shutdown,explicit recovery/rearm and source/loaded assessment. accepted M73 artifacts lack this protection;M74 integration is software/build
verified only,hardware pending;no ground motion authorized. Effective rolling geometry uncalibrated.
Powered track0.120m operator-measured;43mm/1400CPR nominal;Logic0.172m synthetic.
Exact archived Logic/Powered ELF/BINs unchanged;F offline only,no firmware tuning,
build or hardware commands. Compact evidence plus full local acquisitions retained.
Production integration,source dynamics,Gen12 and WCET/peak-stack limits remain.
M7.3 checkpoint committed at `ab0494c6877bf87784436733383d42da0b1ad468`; no push
authorized. M7.4A design is approved; M7.4B core is host/replay verified, not runtime integrated.

**Previous closed checkpoint (historical M7.2 validation summary):** **M7.2 — Conditional Hardware PASS (Closed-Loop PI Speed
Control, Single and Dual Motor, Unloaded Bench)**, commit
`9294c9953d1175d6d5cd53c6bac09caa99a1455a`. M7.2D validation completed before commit.
No startup reliability, loaded tracking, ground-motion safety or production
integration acceptance is implied.
30 host suites pass normal and ASan/UBSan targets (PI additionally
float-cast-overflow); all 19 STM32 profiles build with zero errors/warnings.
All 17 pre-existing and both M7.2 loadable images match accepted baselines.
72 existing ELF/BINs were protected before isolated builds; working originals,
including exact hardware-tested M6/M7.1/M7.2 identities, remain byte-identical.
C-A/B/C-C evidence: 22 unique trials, 2330 records, 2387 active-wheel PI updates,
121 coherent frozen frames. Failed/partial trials and duplicates are preserved.
**Gen9 dual startup FAIL remains unresolved**: A lacked sustained movement despite
near-cap effort, faults=0. Successful retries do not prove cause or reliability.
Gen12 B672 at the trace tail versus B670 in a later capture remains an unexplained
−2-count change across an unrecorded interval. No measured STOP/mechanical timing
claim. Kp=4, Ki=10, target magnitude=30 RPM and cap=200 permille remain unchanged.
Before powered ground motion require startup mitigation, bounded no-motion/mismatch
monitoring, global shutdown and explicit recovery/rearm plus source/loaded assessment;
these remain pending. M7.3B+C remains the accepted portable core; M7.3D adds isolated motion profiles
without M7.4/production integration or ground-motion authorization.
Historical reports/originals are unchanged. M7.1A's 862 embedded originals verify;
the optional comparison to their unavailable /tmp duplicate sources cannot pass.
Scoped archive-local rules expose exactly 668 official C-B/C-C RAM BINs; generic
build outputs and IDE metadata remain excluded. Final allowlist and index-byte
proof are recorded in the M7.2D report. No hardware interaction, flash, motor command,
source/gain/cap/production change, deletion, commit or push during M7.2D.
M7.1 remains Conditional Hardware PASS; nominal 1400 CPR/43 mm, independent RPM,
power/current/sag/thermal, STOP latency and initialization/post-termination limits
remain. Unloaded dual response does not establish loaded or ground acceptance.
Previous accepted M6.4C checkpoint `a91bf3434a2f7b660902b1b94e584a5b48a686e4` retained.
**Current design:** dual motor encoders for speed control, wheel odometry and
Motion Fault Monitor; passive caster. Independent measuring wheel / AS5600 and
its dedicated I2C/mechanics/discrepancy function are SUPERSEDED.
M6.4B completed at `fc871e9711a0fcc9b247953cded885fa5541fed0` within its conditional
VM-OFF simulated-input scope. Source gate and M6.3C deviation remain unchanged.

Current references: [Architecture](docs/architecture/SYSTEM_ARCHITECTURE.md),
[design decision log](docs/architecture/DESIGN_DECISIONS.md),
[technical roadmap](docs/architecture/IMPLEMENTATION_ROADMAP.md),
[current hardware/BOM/purchase list](docs/hardware/CURRENT_HARDWARE_BOM.md),
[requirements comparison](docs/testing/REVIEW_CHANGELOG.md#current-design-traceability).

Checkpoint sources: [V5.3.1 hardware](docs/testing/V5_3_1_DYNAMIC_AP_CHANNEL.md),
[M6 audit and test procedure](docs/hardware/M6_STM32_MOTOR_BRINGUP_AUDIT.md),
[M6.1 implementation/bench procedure](docs/testing/M6_1_SINGLE_MOTOR_BENCH.md),
[M6.2A encoder audit](docs/hardware/M6_2A_ENCODER_BRINGUP_AUDIT.md),
[M6.2B VM-OFF encoder bench](docs/testing/M6_2B_ENCODER_BENCH.md),
[M6.3A integrated bench](docs/testing/M6_3A_MOTOR_ENCODER_BENCH.md),
[M6.3B real encoder signals](docs/testing/M6_3B_REAL_ENCODER_SIGNALS.md),
[M6.3C powered integration bench](docs/testing/M6_3C_POWERED_MOTOR_ENCODER_BENCH.md),
[M6.4 audit](docs/hardware/M6_4_DUAL_MOTOR_ENCODER_AUDIT.md),
[M6.4A dual bench](docs/testing/M6_4A_DUAL_MOTOR_ENCODER_BENCH.md),
[M6.4B hardware checkpoint](docs/testing/M6_4B_DUAL_MOTOR_ENCODER_VM_OFF.md),
[M6.4B/C runbook](docs/testing/M6_4_HARDWARE_RUNBOOK.md),
[M6.4C dated progress](docs/testing/M6_4C_POWERED_DUAL_PROGRESS.md),
[M6.4C powered checkpoint](docs/testing/M6_4C_DUAL_MOTOR_ENCODER_POWERED.md),
[M7.1A calibration bench](docs/testing/M7_1A_ENCODER_CALIBRATION_BENCH.md),
[M7.1B speed estimation](docs/testing/M7_1B_DUAL_WHEEL_SPEED_ESTIMATION.md),
[M7.1C-B powered speed bench and C-A evidence](docs/testing/M7_1C_B_POWERED_WHEEL_SPEED_BENCH.md),
[M7.1 final audit/checkpoint](docs/testing/M7_1_FINAL_AUDIT.md),
[M7.2A PI core](docs/testing/M7_2A_PI_CONTROLLER_CORE.md),
[M7.2B PI bench/report](docs/testing/M7_2B_PI_BENCH.md),
[M7.2B future hardware runbook](docs/testing/M7_2B_PI_HARDWARE_RUNBOOK.md),
[M7.2C-A VM-OFF hardware audit](docs/testing/M7_2C_A_VM_OFF_HARDWARE_VERIFICATION.md),
[M7.2C-B powered single-motor audit](docs/testing/M7_2C_B_POWERED_SINGLE_MOTOR_VERIFICATION.md),
[M7.2C-C dual PI/startup-limitation audit](docs/testing/M7_2C_C_POWERED_DUAL_MOTOR_VERIFICATION.md),
[M7.2D final validation/staged checkpoint](docs/testing/M7_2D_FINAL_VALIDATION.md),
[M7.2 Git hygiene/inclusion audit](docs/testing/M7_2_GIT_HYGIENE_AUDIT.md),
[D3.2 three-board mock evidence](tests/demo_runtime/README_D3_2.md).
Later user-confirmed evidence below supersedes older availability/progress claims
in historical architecture and milestone reports; their original measurements remain valid
within their stated scope. The last confirmed schedule above has not been advanced by inference.

## 1. Project

**Topic:** Design of a gesture- and voice-controlled wheelchair model using STM32F407, with monitoring and fault handling.

**Confirmed architecture:**

ESP32 Hand ↔ ESP-NOW ↔ ESP32 Bridge ↔ UART ↔ STM32F407.
PC Voice ↔ Wi-Fi/UDP ↔ Bridge; HAND/VOICE exclusive mode.

STM32F407 retains final authority over motion permission and motor control.

**Protocol:** Bidirectional Grant/Epoch, Task 01 Revision 2.

**Motion architecture (current design; M7.1 calibration/speed Conditional Hardware PASS; M7.2 Conditional Hardware PASS for single/dual unloaded PI; M7.2 CLOSED at 9294c99; M7.3 isolated STM32 motion/encoder bench conditionally verified; production/M7.4/M8–M10 pending):** Dual Encoder
Acquisition → Calibration → Speed Estimation → Dual PI → Differential Drive;
wheel-based odometry and Motion Fault Monitor use the two drive encoders. The
monitor reports faults into the existing Safety FSM to STOP/inhibit both outputs;
no automatic resume. STM32/Grant Engine/Command Manager/Safety/protocol retained.
Wheel odometry is an estimate, not independent body-motion or slip measurement.

**Voice design retained:** English only, forward/backward continuous, no metre
parameter; angle-based left/right turn default90°, movement confirmation within10s,
immediate STOP without confirmation. Existing modules unchanged; complete physical
Voice-to-motion integration remains unverified.

**Superseded scope:** independent measuring wheel, AS5600/magnet/bracket/contact
pressure mechanism, dedicated I2C accessories and independent discrepancy detection.
Passive caster/support wheel remains; I2C for other modules remains. Historical
AS5600 roadmap references in dated sections/reports are preserved as historical,
not current purchasing/implementation requirements. Original requirements unchanged.


## 2. Hardware Status

### Available and confirmed

- 1 STM32F407VET6 board (STM32_F4VE).
- 2 ESP32 boards.
- ST-LINK/V2 debugger.
- Ubuntu 26.04 development environment.
- STM32CubeIDE and STM32CubeMX installed.
- 2 GA12-N20 geared DC motors with encoders, nominal 6 V, approximately 300 RPM.
- 2 wheels and mechanical mounting hardware.
- 1 TB6612FNG dual motor driver module.
- LM2596 DC-DC converter.
- GreatPower 2S1P 2000mAh Li-ion pack, purchased and received.
- Main power-cut switch installed; USB Logic Analyzer available.
- Hand MPU6050/GY-521 present per D4.1 hardware evidence; no duplicate purchase.
- 2 Stem A-Z GY-530 VL53L0X modules received; six-pin headers unsoldered,
  unpowered and I2C-untested; electrical compatibility still pending M8.1.

**Power measurement confirmed 02/12/2026:** approximately 7 V battery voltage;
6.8 mA through a 1 kΩ resistive load. Light-load measurement only: it does not
establish maximum discharge/BMS current or motor startup/stall compatibility.
On 03/12 the user confirmed one GA12-N20 on TB6612FNG Channel A with nominal5 V
from LM2596 and VCC3.3 V: forward/reverse movement at20% and automatic pulse stop.
At that M6.1 checkpoint encoder/motorB were disconnected. Later M6.3C connected
the real encoder to TIM2 and observed powered counts. M6.4B later verified
independent simulated TIM2/TIM3 counts with VM and both real AB inputs disconnected;
at that checkpoint there was no powered motorB or real B encoder acceptance.
M6.4C07/12 now records real B HIGH3.29V/LOW≈0.01V and dynamic quadrature, then
B C1/C2→PA6/PA7 TIM3; A remains PA0/PA1 TIM2. Both motors connected to driver,
VM nominal5V via LM2596, VCC/encoders3.3V, common GND, separate STM32 logic supply.
A-only powered tests preceded B TIM3 connection; six later combinations used
both real encoders. These phases do not constitute full chassis integration.
Dynamic current/rail measurements and overcurrent protection adequacy unverified.

**Battery clarification, user-reported supplier claims:** integrated overcharge,
overdischarge and short-circuit protection are advertised, not independently
verified here. Do not describe the battery as completely unprotected. Discharge
overcurrent protection/threshold and maximum continuous discharge current remain
unverified. As of07/12 a3A inline fuse near battery positive, main switch and
470µF/16V near driver VM/GND are reported installed; source confirmation preceded
powered commands. Fuse coordination and complete motor power-path
protection adequacy remains unverified; existing source-protection gate stays.

### Not yet available or not confirmed

- DSN6000AUD module: receipt not confirmed; do not assume available.
- Cell/BMS specifications, motor startup/stall current, LM2596 loaded output and
  TB6612FNG module current/thermal capability: not verified.
- Independent emergency-stop/interlock, current protection, wiring/accessory
  inventory and final power arrangement: not confirmed.
- Chassis motor mounting now confirmed A RIGHT/B LEFT; passive caster, final
  geometry/complete chassis readiness and vehicle ground motion remain unverified.
- Charger and full wiring/connector inventory: unverified; bulk470µF/16V reported
  installed at bench, not proof of full final hardware inventory; see BOM.
- Independent measuring wheel/AS5600: removed from current design, not a missing purchase.
- Obstacle sensor regulator/pull-ups/XSHUT voltage and STM32 header mapping:
  not verified; sensor possession/quantity now confirmed as two modules.

## 3. Milestone Progress

| Milestone | Status | Evidence |
|---|---|---|
| Task 01 — Architecture and Protocol | DRAFT Reviewed | Revision 2 specifications and test plan |
| M1 — Protocol Core | HOST VERIFIED | 17 host tests PASS, CRC/COBS/codec/parser |
| M2 — Grant/Epoch and Safety FSM | HOST VERIFIED | 24 host tests PASS |
| M3.1 — STM32 Target Integration | HARDWARE VERIFIED | Build, flash, LED PA5, debugger safe-state inspection and reset |
| M3.2A — USART2 Configuration | BUILD VERIFIED | CubeMX configuration and STM32 build |
| M3.2B — USART2 Adapter | HARDWARE LOOPBACK VERIFIED | Six valid protocol frames verified on STM32 |
| M3.2C — UART Fault/Recovery | HARDWARE VERIFIED | 13/13 fault tests PASS; peripheral ORE confirmed |
| M3.3A — RNG & Runtime Foundation | HARDWARE FUNCTIONAL VERIFIED | 4/4 startup tests PASS; UART loopback and CRC regression PASS |
| M3.3B — Grant Scheduler & UART Integration | SAFE-START HARDWARE VERIFIED / GRANT-LINK HOST VERIFIED | STM32 no-Bridge test PASS; no unauthorized GRANT or motion |
| M3.3C — Atomic Safety Commit | SOURCE/HOST VERIFIED + SAFE-START HARDWARE VERIFIED | 27 atomic RX host tests PASS; STM32 runtime safe-start PASS with PA2–PA3 loopback, no unauthorized motion |
| M4.1 — STM32/Bridge UART | FUNCTIONAL HARDWARE PASS / STABILITY PENDING | HELLO/GRANT(PROBE) evidence in dated progress review; later D3.2 still records errors/recoveries |
| M4.2 / D3.2 — Hand/Bridge/STM32 mock integration | SOURCE/HOST/BUILD VERIFIED; LIMITED HARDWARE COMMUNICATION OBSERVED | Three-board snapshot at 234426 ms; inhibited zero mock outputs; full physical ACK/ARM/RUN recovery not verified |
| M5 / D4.1 — Hand gesture | HARDWARE EVIDENCE RECORDED | MPU6050/calibration and four-way mapping per Hand D4.1 reports; not motion authorization |
| D4.2A-R3 — Hand observation / Bridge isolation | CONDITIONAL HARDWARE PASS | 60-second observation and Hand-disconnect evidence; no STM32 UART forwarding or motor |
| V5.2 — PC UDP inhibited profile | HARDWARE PASS, INHIBITED SCOPE | Prior probe evidence; START/KEEP inhibited, STOP local-only |
| V5.3.1 — Dynamic AP channel + ESP-NOW + UDP | BASIC COEXISTENCE + HAND POWER-DISCONNECT/OBSERVATION RECOVERY HARDWARE PASS | Two real ESP32s on AP channel 4; counter deltas and five probes; UART_FORWARD=0 |
| Three-board full Grant/Epoch safety integration (old M6 label) | INCOMPLETE | Communication observed; complete physical authorization/recovery and motor output not demonstrated |
| M6.1 — One-motor STM32 bench | CONDITIONAL HARDWARE PASS — single-motor bench functionality | User-confirmed VM-enabled build/flash, logical checks, opposite motor directions at20% and automatic stop after pulses; not full Hardware PASS |
| M6.2A — Encoder audit | AUDIT COMPLETE; PROPOSED HEADER MAP | TIM2 PA0/PA1 for A; supplier specs distinguished from actual signals/calibration |
| M6.2B — Motor A encoder VM-OFF | CONDITIONAL HARDWARE PASS — SIMULATED QUADRATURE INPUT | User-operated PA0/PA1 cycles: final count0→4→0 without reset; real encoder disconnected, VM OFF; not real encoder acceptance |
| M6.3A — Single motor + encoder bench | CONDITIONAL HARDWARE PASS — VM-OFF SIMULATED ENCODER INPUT AND MOTOR TERMINAL STATE | Reviewed boot/stationary/quadrature/held STOP/EXPIRED terminal states and continued counts; VM rời, real C1/C2 rời; no powered/PULSE timing claim |
| M6.3B — Real encoder signals | CONDITIONAL HARDWARE PASS — REAL ENCODER SIGNAL VERIFICATION | User confirms real AB transitions/levels, C1/C2 rời STM32; two PulseView screenshots archived, raw captures/complete logs missing |
| M6.3C — Powered motor + real encoder | CONDITIONAL HARDWARE PASS — POWERED SINGLE MOTOR + REAL ENCODER INTEGRATION | User real opposite rotations, TIM2 position0→103→0, stationary/post-STOP sampling; source-protection deviation, no power safety claim |
| M6.4A — Dual motor + dual encoder bench | CODE / HOST / BUILD VERIFIED | Dual TIM4 gate, TIM2 A32bit/TIM3 B16bit, ABI60401; later VM-OFF evidence in M6.4B |
| M6.4B — Dual VM-OFF bench | CONDITIONAL HARDWARE PASS — VM-OFF Dual Motor Commands + Independent Simulated Quadrature Encoders | Eight logical command terminal states, independent A/B0→4→0; post-command4/4, final STOP; no real B or dual-power acceptance |
| M6.4C — Powered dual motor + real encoders | Conditional Hardware PASS | Eight electrical combinations across phases; A-only before B TIM3, six later combinations both real encoders; signed wraps/terminal STOP, not active-motion STOP or full model acceptance |
| M7.1 — Encoder calibration & speed estimation | CONDITIONAL HARDWARE PASS | M7.1A retained; B host/build; C-A stationary PASS;12 accepted individual C-B trials, active STOP/coasting and final stationary audit PASS; independent RPM/precision CPR and power/latency limits remain |
| M7.2 | Conditional Hardware PASS — Closed-Loop PI Speed Control, Single and Dual Motor, Unloaded Bench | CLOSED at 9294c995; Gen9 startup failure/Gen12 discrepancy retained; loaded/ground/production unverified |
| M7.3A | DESIGN REVIEW APPROVED | Baseline design preserved; actual B+C APIs/decisions recorded in appendix |
| M7.3B+C | CODE/HOST VERIFIED — APPROVED | Four portable modules, normal/sanitizer regressions and Cortex-M4F compile; subsequent isolated integration and hardware scope below |
| M7.3D | CODE/HOST/BUILD VERIFIED — APPROVED | Two isolated profiles; 21 builds and 19 historical BIN identities preserved |
| M7.3E-A | VM-OFF Hardware PASS | Stationary feedback/logical motion only; 4 traces/333 records; no physical motion or independent PWM/STBY measurement |
| M7.3 CLOSED (E/F) | Conditional Hardware PASS — Unloaded Bench, Encoder-derived Motion Verification | 11 traces/1053 records; deadline/reset/STOP/encoder-based90°/final safety verified; physical orientation, startup/root cause and loaded/ground limits retained |
| M7.4 | CLOSED — Conditional Hardware PASS | Motion Monitoring & Fault Handling; c1a8396, MOTOR-STARTUP-01 OPEN; ground/full powered integration not accepted |
| M8 software-first | CODE WRITTEN / HOST TESTED | Sensor Measurement + Obstacle Monitor offline cores; [closeout](docs/testing/M8_SOFTWARE_FIRST_CLOSEOUT.md), no hardware/integration PASS |
| M8.1 | Hardware/interface/pin audit — electrical verification PENDING | Two GY-530 received; proposed shared bus/XSHUT/pins, actual rails/pull-ups/loading unverified |
| M8.2 | Real distance acquisition — PENDING | Unsoldered/unpowered; no VL53L0X driver or I2C hardware evidence |
| M8.3 | Obstacle/freshness/fault monitoring — portable core HOST TESTED | Real sensor and system-level validation pending; original milestone not declared complete |
| M8.4 | STM32 integration — PENDING | No Safety/Motion adapter or profile linkage |
| M9 | NEXT PRIORITY — HAND integration, VM physically disconnected | Existing partial communication evidence retained; full authorization/recovery integration still pending |
| M10 | PLANNED | Full system validation after remaining integration/hardware gates |
| Physical model/chassis motion | HARDWARE NOT RUN | Mounted wheel side/sign observed M7.1A; vehicle forward/backward/pivot mapping not ground-tested; production PI/odometry integration remains open |

## 4. Verified Results

Dated checkpoint narratives below retain results, hashes and acceptance from their
original sessions. Old AS5600/independent-wheel reservations are **SUPERSEDED** by
DR-2026-12-04 in section6; they do not describe the active design. Earlier statements
of hardware not connected are historical; use section2 and M6.4C progress for current wiring.

### Latest checkpoints — evidence boundaries, 02/12/2026

- **V5.3.1 built/flashed/tested by user on two real ESP32s:** Hand STA
  `38:18:2B:2E:E9:D4`, Bridge STA `38:3E:51:CB:11:DC`; common AP `FPT Telecom`,
  observed BSSID `20:BE:B4:46:11:59`, channel 4; Hand peer channel 0 follows STA,
  no fixed channel 4/7 peer setting. Bridge UDP port 8765. No Wi-Fi password stored.
- **Basic RF coexistence hardware PASS:** real Hand observation (`NEUTRAL`,
  `status=3`) accepted by Bridge. Within the same test interval, UDP rx/reply
  48/48 → 80/80 and ESP-NOW accepted 1723 → 1852; UDP bad/send errors 0/0.
  Five PC inhibited-probe sessions PASS. Counter window is not a per-probe raw capture.
- **Hand power-disconnect / observation recovery hardware PASS:** Bridge stayed
  running. Before unplug: accepted 5 → 30, available=1, NEUTRAL. Hand USB unplug:
  accepted stopped at 31, seq stayed 604, available=0. Reconnect: accepted resumed
  from 35, sequence restarted/increased in a new Hand session, available returned
  to 1 with fresh observations. No claim about STM32 Grant/Epoch or motor recovery.
- `UART_FORWARD=0` throughout; START/KEEP `INHIBITED`, STOP `LOCAL_ONLY`.
  No STM32 motion authorization or physical actuation demonstrated by V5.3.1.
- **Open RF limitations:** stale increases; available sometimes fluctuates 0/1
  while accepted increases; long-run stability, AP/router reconnect and phone
  hotspot unverified. Repeated/malformed-looking monitor output appeared briefly
  with `--no-reset`, not in the subsequent run without it; unresolved serial/
  monitor observation, not a confirmed firmware defect.
- **Earlier D3.2 hardware snapshot:** three-board UART/Grant traffic observed
  at 234426 ms, zero mock outputs and output inhibit retained. HAL errors 72,
  recoveries 349, backlog events 313: not error-free communication or complete
  physical safety recovery. See linked D3.2 evidence for exact counters/scope.
- **V5.3.1/M6 audit session preceding M6.1 implementation:** no RF/STM32 firmware edits, no device
  access/flash. Host protocol, control, stm32_app and demo_runtime suites PASS
  normal + ASan/UBSan. Existing STM32 Demo_Comm and Profile_Os built in an isolated
  copy with 0 errors / 0 warnings; these are mock-runtime builds, not motor builds.
  M6 pin/power/module proposals and all motor hardware tests remain unverified.

### M6.1 implementation checkpoint, 02/12/2026

- Added isolated `M6_Motor_Bench` with HAL TIM4/PD12 and GPIO map from the audit,
  all board header positions still **PROPOSED / UNVERIFIED**, as reconfirmed by user.
  USER button pin/polarity unverified; no USER input assigned.
- Default `M6_BENCH_ALLOW_VM=0` keeps STBY LOW even during signal-only PWM pulses.
  Local bench-only SWD mailbox requires explicit ENABLE plus a fresh direction,
  uses 10% PWM/100 ms max pulse, STOP/disable disarm; reset never auto-runs.
- M6 host tests normal + ASan/UBSan PASS; protocol/control/stm32_app/demo_runtime
  regressions PASS. M6/Demo_Comm/Profile_Os target builds PASS with 0 errors/0 warnings
  in an isolated copy. The old profiles' loadable images match pre-M6 audit builds.
- Existing `.ioc`, Core, M1–M4.2 runtime/FSM/inhibit and RF firmware unchanged.
  Bench is not production motion authorization or a complete safety integration.
- No flash, hardware PASS or motor actuation claim. Before any VM: verify headers,
  default STBY and power/current/protection checks in the linked M6.1 procedure.

### M6.1 Conditional Hardware PASS checkpoint, 03/12/2026

- **User-confirmed hardware:** STM32F407VET6, TB6612FNG Channel A, GA12-N20;
  battery2S1P → LM2596 nominal5 V → VM; VCC3.3 V. PD0=AIN1, PD1=AIN2,
  PD2=STBY with external10kΩ pull-down, PD12=TIM4_CH1/AF2/PWMA. MotorB and
  encoder not connected; board header index/revision mapping not supplied.
- VM-enabled `M6_Motor_Bench` build (`M6_BENCH_ALLOW_VM=1`) PASS, 0 errors and
  warnings; user flashed with VM disconnected. Safe boot/reset logical state,
  powered idle, ENABLE/FORWARD/REVERSE/STOP logical checks and duplicate rejection PASS.
- STM32CubeProgrammer CLI v2.23.0 HOTPLUG read/write PASS, `tick_ms` advanced
  between reads. This proves execution between accesses, not zero transient interruption.
- No movement observed at10%; user changed `M6_DUTY_PERMILLE`100→200, rebuilt/
  flashed successfully and observed opposite FORWARD/REVERSE rotation and automatic
  stopping after each pulse. No confirmed cause for the lack of movement at10%.
- PWM20kHz, PSC0/ARR799, CCR160 during20%, pulse100ms and ENABLE timeout5000ms
  are **configured/expected**, not instrumentally measured; maximum duty remains20%.
  LED external removed by user; do not require or infer current LED observations.
- **Open:** STOP during active powered pulse, actual waveform/duty/pulse duration,
  motor current/dynamic voltage, startup/stall and protection adequacy, encoder,
  dual-motor and production safety integration. No full Hardware PASS claim.
- Checkpoint runs host regressions/builds only; Codex does not flash/connect SWD
  or trigger motion. The source implementation and updated tests are included in
  this M6.1 checkpoint; unrelated IDE metadata/old-profile formatting stay uncommitted.

### M6.2 encoder bench checkpoint, 03/12/2026

- **CONDITIONAL HARDWARE PASS — SIMULATED QUADRATURE INPUT**, based on completed
  user-operated tests, not a real encoder or powered integration PASS. User flashed
  `M6_Encoder_Bench`, version0x00060201; Codex does not flash or access hardware in
  this checkpoint task. VM remained OFF, real C1/C2 disconnected and STBY external
  10kΩ pull-down installed throughout the reported test.
- Tested-ELF-only symbols: status0x20000160, snapshot0x20000128,
  snapshot_request0x20000120; resolve symbols again for any other ELF.
- Initialization: init_state1, raw_count0, position_count0, error0,
  sample_gap_ms10, position_valid1, motor_disabled1. Two stationary reads gave
  Δtick1110ms and Δsamples111, observed average10ms/sample; no jitter bound or
  individual sample timing measurement is established.
- PA0/PA1 before encoder flash≈0.8–1V; after GPIO_PULLUP firmware≈3.3V.
  Temporary1kΩ to GND generated sequence11→01→00→10→11: observed final raw/position4.
  Reverse11→10→00→01→11 without reset: observed final raw/position0. Error0,
  position_valid1 and motor_disabled1 in both reported tests. Individual edge counts
  were not observed/measured; final counts support net+4 then−4 only.
- External encoder pull-ups were unnecessary for this simulated-input test; that
  does not establish pull-up adequacy with the real encoder. Live SWD status is
  not atomic, motor_disabled is commanded state, not physical feedback. Real
  encoder topology/HIGH/transitions/counts per revolution and scope waveforms
  remain unverified; powered motor/encoder integration is not implemented/tested.

- Added isolated `M6_Encoder_Bench`, TIM2 32bit PA0/PA1 AF1, TI12 x4,
  PSC0/ARR0xFFFFFFFF, non-inverted inputs, filter0. PA0/PA1 now use provisional
  GPIO_PULLUP per user request; onboard loading, C1/C2 HIGH/topology/pull-up
  adequacy remain unverified. TIM2/counter logic and motor isolation unchanged.
- User reports encoder VCC3.29V; stationary C1/C2 each0.01V both without external
  pull-up and with10kΩ external pull-up. PA0/PA1 headers are accessible; manual
  rotation is difficult due to gearbox. These readings do not establish topology,
  HIGH level or real encoder count functionality. Simulated-input result is above;
  external STBY10kΩ pull-down remains unchanged. Do not force the gearbox or
  substitute powered testing; no real encoder hardware PASS.
- Portable16/32bit modulo delta and int64 position with half-range/overflow
  rejection;10ms acquisition,100ms software gap guard, errors latch until reset.
  No1400counts/rev calibration constant, RPM, PI, odometry or powered encoder test.
- Hard VM-OFF profile: STBY LOW, TIM4 CCR1/CCR2 zero, no movement mailbox or
  enable/run symbols. Existing M6.1 C/H, Core/.ioc and production runtime unchanged.
- SWD live/frozen status includes timestamp, error/valid, signed delta/position;
  dedicated capture request only freezes diagnostics, never motion or zeroing.
- Host counter and fake-HAL app tests normal +ASan/UBSan PASS; M6.1/protocol/control/
  stm32_app/demo_runtime regressions PASS. Encoder/Motor/Demo_Comm/Profile_Os builds
  PASS in an isolated source copy. Simulated hardware evidence is above; real
  encoder tests remain NOT RUN. See M6.2B report/logs.
- Pull-up adjustment recheck: encoder host normal+ASan/UBSan60069 counter/490
  adapter checks, motor regression805 checks per run all PASS. All four profiles
  rebuilt with0errors/0warnings; Motor/Demo_Comm/Profile_Os loadable binaries
  byte-identical to pre-adjustment builds. No flash or powered encoder test.
- User identified Hshop HS2408V: encoder3.3–5V,7pulses/channel/motor-rev, gear50:1;
  1400counts/output-rev in x4 mode is calculated from supplier, not hardware verified.
- Checkpoint regression rerun: encoder_count, m6_motor, protocol, control,
  stm32_app and demo_runtime all PASS normal+ASan/UBSan. Firmware source unchanged
  from the previously built PULLUP profile; only evidence/status updated this task.
  Commit includes audit/bench/tests/config, excludes IDE metadata and build outputs.

### M6.3A motor/encoder bench implementation, 03/12/2026

- Added separate `M6_Motor_Encoder_Bench` entry/app, default `M6_BENCH_ALLOW_VM=0`.
  Reuses unchanged M6.1 driver/state machine and M6.2 TIM2 adapter/portable counter;
  excludes encoder-only app and its continuous motor force-safe from this profile.
- STOP/expiry serviced first; encoder polling10ms also runs idle/after STOP.
  Encoder initialization/sample-gap/arithmetic failure disables motor, freezes
  invalid position and latches fault; no automatic clear/rearm/resume. New ENABLE
  and fresh direction remain required per pulse,20% cap,100ms,5000ms arm window.
- New88-byte live/frozen SWD ABI wraps original40-byte motor status; motion input
  and capture IDs are separate. Counter not reset between pulses/snapshots; no CPR
  constant, PI, RPM, odometry, dual motor or UART/Grant/Epoch integration.
- Integrated host tests cover default inhibit and fake-HAL-only output branch,
  concurrent counting, STOP/timeout/fault/no restart and snapshots; normal and
  ASan/UBSan PASS. Existing encoder/motor/protocol/control/stm32_app/demo_runtime
  regressions PASS. Integrated plus four existing profiles build0errors/0warnings;
  all four old loadable images byte-identical to their pre-integration builds.
- Real encoder topology/HIGH/transitions/CPR remain unverified. Manual gearbox
  rotation difficulty does not block firmware implementation; electrical gate is
  still required before connecting signals or any future powered test. No VM
  authorization, flash, hardware operation, commit or push in this task. No powered
  integration, independent E-stop/watchdog or dynamic supply/protection claim.
- Latest M6.3A name is a one-motor integration subtask, not the earlier roadmap's
  full model-motion milestone. Preserve two-motor requirements and AS5600/I2C.
- VM-OFF hardware preparation: working integrated ELF rebuilt0errors/0warnings,
  symbols resolved from that ELF; no firmware changes. Added offline-tested
  user-operated HOTPLUG helper and [standalone runbook](docs/testing/M6_3A_VM_OFF_VERIFICATION.md).
  User performs wiring/flash/tests; motor VM and real C1/C2 remain disconnected.
  No hardware operation performed by Codex, no VM=1 authorization or new hardware PASS.

### M6.3A VM-OFF hardware checkpoint, 03/12/2026

- **CONDITIONAL HARDWARE PASS — VM-OFF SIMULATED ENCODER INPUT AND MOTOR TERMINAL STATE.**
  User operated tests, VM physically disconnected, real encoder C1/C2 disconnected,
  external STBY10kΩ installed. Firmware0x00060301, local tested ELF SHA256
  `0521a5bc72bdecbdbc159aae77a1c92ed234c9c4d272df0b1fcd9019ac8557c4`.
- Reviewed all13 supplied directories:204 files/92 raw CLI logs,16 frozen captures.
  JSON agrees with binaries, capture IDs and separate even-sequence readbacks.
  Exact files/hashes retained in [evidence archive](docs/testing/evidence/M6_3A_VM_OFF/README.md).
  Flash verification log missing in reviewed evidence; local ELF hash is not a
  device-flash readback. No flash verification invented.
- Boot/repeat boot: allow_vm/state/enabled/running/compare0, encoder_error/faults0,
  valid1, raw/position0, reason2, mailbox stop1/request0. User confirms approximate
  STBY/PWMA/PWMB0V and PA0/PA1 3.3V; exact individual values not provided.
- Stationary0→0:268samples/2680ms. Simulated quadrature0→4→0, no reset between
  directions; individual edges not measured. Separate session after user power
  cycle; no accumulated position comparison across it. Initial boot-to-stationary
  continuity is not established by reused snapshot ID1; treat boot as isolated.
- Held STOP consumes ENABLE0x0101/sequence1 while disabled. Forward terminal
  ack0x0302/sequence3, reverse0x0503/sequence5, both EXPIRED/disabled/CCR0;
  position difference0,105samples/1050ms and109/1090ms respectively. No PULSE,
  CCR160, exact pulse duration or physical movement inferred from terminal views.
- After requests, no reset: raw/position0→4, ack1283/sequence5/reason2 unchanged,
  sample_tick190750→402200, samples19075→40220:21145samples/211450ms. Error/fault0,
  valid1 and VM/state/enable/running/compare0. Observed10ms averages do not bound jitter.
- Host checkpoint regression normal+ASan/UBSan PASS for integrated, encoder, motor,
  protocol, control, stm32_app and demo_runtime; helper10 offline tests PASS.
  Firmware/safety architecture unchanged in this checkpoint; no rebuild, flash,
  hardware operations or VM=1 authorization by Codex. Prior build evidence retained.
- Open: real encoder topology/HIGH/transitions/CPR, powered integration, encoder
  changes during active pulse, integrated PWM/PULSE/duration and active STOP,
  dynamic supply/protection, independent E-stop/watchdog. Commanded state is not
  feedback; static levels do not prove transient safety. No M6.3B/C implemented.

### M6.3B real encoder signal checkpoint, 04/12/2026

- User-operated M6_Motor_Bench VM-enabled test: real motor opposite directions,
  real C1/C2 transitions on generic8ch analyzer, PulseView1MHz/20Msamples;
  C1/C2 through1kΩ series to D0/D1, common GND, encoder VCC3.29V, no external
  pull-ups and STM32 PA0/PA1 disconnected. LOW≈0V, C2 HIGH3.28V, C1 HIGH≈3.3V
  user-confirmed; static analyzer agrees with multimeter.
- Reverse C1/C2 sequence10→00→01→11→10;≈190ms encoder activity then stationary,
  not PWM duration. Prior FORWARD ack0x00000402, DISABLED/EXPIRED/compare0 and
  HOLD STOP confirmed; complete later FORWARD/REVERSE terminal logs missing.
- **CONDITIONAL HARDWARE PASS — REAL ENCODER SIGNAL VERIFICATION** only.
  Two local PulseView screenshots inspected/archived with hashes; raw captures
  and complete logs unavailable locally in reviewed locations. No phase inversion, topology, CPR or real
  TIM2 counts claimed. Current battery-switch-LM2596 protection not verified;
  dynamic supply/current, waveform/pulse duration, active STOP/E-stop/watchdog open.
- Documentation-only M6.3B checkpoint; preserve source/IDE metadata. User requests
  isolated powered M6.3C implementation next, without hardware operations.

### M6.3C powered bench implementation, 04/12/2026

- M6.3B documentation/evidence checkpoint committed as
  `81a337e6d9382b7fb510fa68812078d2ebd5dc4f`; M6.3C was initially left uncommitted
  for review and is included in the subsequent checkpoint below.
- New `M6_Motor_Encoder_Powered_Bench` sets VM1 only in its own config/ELF,
  reuses unchanged M6.3A entry/application, M6.1 driver/state machine and M6.2
  TIM2/counter C/H. Old VM-OFF0 and five existing loadable images unchanged.
- Same20kHz/20%/100ms, ENABLE5000ms, STOP priority/sequence/no replay, safe boot,
  independent10ms acquisition and sticky encoder faults. No source C/H changed,
  CPR constant, stall detection, PI/RPM/odometry/dual motor or Grant/UART integration.
- Separate powered helper validates allow_vm1 and coherent frozen snapshots;
  VM-OFF helper unchanged/refuses1. Motion requires user-attested established
  source protection, one fresh ENABLE/direction per invocation; no automatic retry.
- Host normal+ASan/UBSan all PASS: integrated795checks VM0/840fakeVM1, encoder
  60069/490, motor805, protocol/observation/control/stm32_app/demo regressions;
  helper10VM-OFF +8powered offline tests PASS. Six target profiles build0errors/
  0warnings; old bins byte-identical. Artifact/ABI/instructions in linked M6.3C doc.
- At initial implementation stage Codex performed no flash, hardware writes or
  motor operations, with no hardware PASS yet. Real output topology/CPR and TIM2
  counts were then unverified; subsequent user functional evidence is below. Battery-switch-
  LM2596 additional overcurrent protection not established, so VM ON/motion is
  blocked until source protection gate is met. PWM/pulse/active STOP/dynamic
  supply/current/E-stop/watchdog evidence remains open. AS5600/I2C roadmap preserved.

### M6.3C powered real encoder hardware checkpoint, 04/12/2026

- **CONDITIONAL HARDWARE PASS — POWERED SINGLE MOTOR + REAL ENCODER INTEGRATION.**
  User-operated STM32F407/TB6612A/GA12-N20, real C1→PA0/C2→PA1, encoder3.3V/common
  GND/internal pulls retained, analyzer removed, motorB disconnected. With VM OFF,
  user measured STBY/PWMA/PWMB≈0V, C1≈0V, C2/VCC≈3.3V.
- Profile M6_Motor_Encoder_Powered_Bench, version0x00060301, tested local ELF
  `2eb0cd4c20475e6098ea7ed0bd156cfff13de74fada00c872abd00349f231cb3` unchanged.
  Initial HOTPLUG sector0 erase failed; subsequent erase/program/verify/reset
  succeeded. Both saved logs show4000kHz, root cause undetermined.
- [Retained evidence/manifest/offline verifier](docs/testing/evidence/M6_3C_POWERED/README.md):
  all requested files available,8directories/133original files/61helper CLI logs,
  10 coherent frozen snapshots and2flash logs. Hashes, JSON/binaries, capture IDs
  and separate sequence readbacks match. No fabricated/missing required evidence.
- Boot/stationary: VM1 but state/enabled/running/compare0, ack/sequence/raw/position/
  delta0, error/fault0/valid1;191samples/1910ms. User confirmed physical FORWARD
  rotation with position0→103, ack514/sequence2, EXPIRED/disabled/CCR0 and109samples/
  1090ms; later stationary endpoint remains103 after322740ms.
- User confirmed opposite REVERSE rotation with103→0, no position reset,
  ack1027/sequence4, EXPIRED/disabled/CCR0 and104samples/1040ms. Post-motion/final
  STOP retains position/raw/delta0, error/fault0/valid1/gap10; samples107510→107684
  →107778, sample_tick1075100→1076840→1077780, IDs8/9/10, seq16/18/20. Acquisition
  continues after commands and final STOP. Average10ms is not a jitter bound.
- **Procedural deviation:** powered FORWARD/REVERSE occurred before verified
  additional source overcurrent protection, although user supplied the helper
  `--source-protection-confirmed` flag. Flag is not protection evidence. Supplier
  advertises integrated overcharge/overdischarge/short-circuit protection; that
  does not verify discharge overcurrent threshold/current capability or complete
  motor-path adequacy. No additional external fuse installed. Do not call battery
  completely unprotected; do not classify power system as safe. Gate unchanged.
- +103/−103 is one trial pair, not CPR/repeatability/positioning or mechanical
  return accuracy. Counts include settling/inertia, not a continuous active-pulse
  waveform. Dynamic VM/current, actual PWM/pulse duration, active-motion STOP,
  independent E-stop/watchdog and encoder topology/CPR remain unverified.
- Preserve prior host/sanitizer/build results; checkpoint reviews offline evidence,
  profile/helper checks only, no rebuild/artifact change or new hardware access.
  Include powered profile/helper/tests/docs/evidence, exclude IDE/build outputs;
  no M6.4 implementation or push.

### M6.4A dual bench implementation, 04/12/2026

- New isolated M6_Dual_Motor_Encoder_Bench VM0/profile1 and
  M6_Dual_Motor_Encoder_Powered_Bench VM1/profile2. New M6DualBench driver/app
  owns shared STBY and TIM4 CH1/2; no change to old M6.1–3 C/H, profiles or helpers.
  Reuses TIM2 adapter/read, portable16/32 counter, constants/state enums/TIM HAL.
- PA6/PA7 AF2 TIM3_CH1/2 verified MCU functions,16bit ARR0xFFFF; header/net/onboard
  loading remain UNVERIFIED. A TIM2 remains32bit. No clock/IRQ/DMA/Core/.ioc,
  UART/SWD/production/Grant/Epoch change; AS5600/I2C roadmap preserved.
- Both motors boot disabled/PWM0, STBY-first global STOP/timeout/fault. New local
  commands A/B forward/reverse and BOTH_PP/NN/PN/NP are electrical conventions,
  not chassis movements. Explicit fresh ENABLE/direction,20% cap/100ms pulse,
  5000ms arm, no automatic reversal/repeat/rearm. VM0 cannot raise shared STBY.
- Both counters sampled10ms even idle/after STOP. Strict travel<half range,
  half/overflow/gap errors latch; either encoder fault disables both. Separate
  per-encoder validity/errors/positions; no CPR/RPM/PI/odometry/stall thresholds.
  Version0x60401 ABI152bytes with profile identity, both positions/compares and
  coherent frozen captures; old60301 ABI preserved.
- Host normal+ASan/UBSan PASS dual2957VM0/3149fakeVM1 checks, helper10 offline
  tests; existing motor_encoder/encoder_count/m6_motor/protocol/control/stm32_app/
  demo_runtime regressions PASS. All8 target profiles0errors/0warnings. Six old
  loadable images saved/compared byte-identical after build; no assumed identity.
- MotorB available but not characterized/connected, chassis incomplete. PA6/PA7
  headers, B winding/output interface/sign and dual-source/driver protection
  require physical checks. Battery advertised protections/current limits and
  missing external fuse caveats unchanged; prior A success does not prove dual
  source capacity. Source-protection gate retained, no hardware operation/flash,
  reset, commit or push. M6.4B/C runbook prepared only.

### M6.4B VM-OFF hardware checkpoint, 04/12/2026

Commit `fc871e9711a0fcc9b247953cded885fa5541fed0`:
`feat(motor-encoder): checkpoint M6.4B dual VM-off conditional hardware pass`.

- **M6.4B — CONDITIONAL HARDWARE PASS — VM-OFF Dual Motor Commands + Independent Simulated Quadrature Encoders.**
  [Acceptance matrix/report](docs/testing/M6_4B_DUAL_MOTOR_ENCODER_VM_OFF.md),
  [original evidence/integrity verifier](docs/testing/evidence/M6_4B_VM_OFF/README.md).
- User flash/verify/reset of profile1/allow_vm0, ABI0x60401; ELF SHA256
  `39d92ba6da767cd450564d5729baa8ba16955c4907ce95b6a54e645cf1f64372`.
  VM physically disconnected, both real AB pairs disconnected, STBY10k retained.
  PD2/PD12/PD13≈0V initially/finally; PA0/PA1/PA6/PA7≈3.3V initially per user.
- B winding12.1Ω minus leads0.4Ω =11.7Ω; B encoder VCC3.28V/static LOW0.01V.
  These are user measurements, not real B HIGH/topology/current capability proof.
- Boot/stationary, B0→4→0/A unchanged and A0→4→0/B unchanged PASS in separate
  sessions with power cycle between TIM3/TIM2. Held STOP ACK0x0101. All8 motion
  command AFTER captures EXPIRED/disabled/compares0 and errors/faults0.
- Same-session post-command A0→4/B0 then B0→4/A4, sequence17 retained; final
  STOP and capture A/B4/4, samples83498 each, loop tick834982, sample ticks834980,
  ID30/seq60, valid1 and errors/faults0. Observed average10ms, no jitter/edge claim.
- All26 requested directories plus flash log archived:460 original files,
  SHA256 and byte comparison PASS;34 coherent frozen snapshots. Initial boot and
  TIM3 not asserted continuous; IDs23/24 not supplied, no values reconstructed.
  Failed connection incident logs core-ID/no-target errors and probe3.29V; user
  reports forgotten target power then successful recovery; no firmware failure claim.
- Eight host suites normal+ASan/UBSan rerun PASS including helper/profile checks.
  All8 ELF hashes/loadable images match M6.4A successful builds (0errors/0warnings);
  six old images still byte-identical to pre-M6.4 baseline. No rebuild required.
  M6.4A code unchanged in checkpoint preparation, unrelated IDE metadata excluded.
- No new hardware commands/flash/reset by Codex. No real B dynamic encoder,
  real dual motion, hardware wrap, PWM/active-STOP timing or dual-power adequacy
  verified. M6.4C requires separate real-B electrical and dual protection assessment;
  existing battery caveats/source gate/M6.3C deviation unchanged. No M6.4C work.

### M6.4C powered dual bench progress, 04/12/2026

- **IN PROGRESS, not complete; no powered motion performed in M6.4C.**
  Profile M6_Dual_Motor_Encoder_Powered_Bench, profile_id2, allow_vm1, ABI0x60401,
  ELF SHA256 `2791af7fed88714e27b207b6a8d0458063c0caf56b37493b19be437f269e2a90`.
- Profile inspection/flash/verification, safe boot/stationary with VM physically
  disconnected and static electrical verification recorded PASS in that scope.
  PD2/PD12/PD13≈0V, encoder supply≈3.3V, LM2596≈5V no load. Dual motor driver
  wiring complete; A encoder TIM2; B real C1/C2 only to Logic Analyzer CH1/CH2
  via1kΩ, not TIM3. B VCC3.28V, static LOW0.01V both/analyzer LOW; resistance11.7Ω.
- Existing evidence paths were found/read offline: flash
  `/tmp/m64-powered-user-flash.AM91x4.log`, boot
  `/tmp/m64_powered_boot_4aa73a3u`, stationary `/tmp/m64_powered_capture_6eyhbbpl`.
  [Progress report](docs/testing/M6_4C_POWERED_DUAL_PROGRESS.md) records hashes,
  binary/JSON/even-sequence agreement and evidence retention limits. No source
  files regenerated, no target access in the documentation task.
- Frozen IDs1/2, publish_seq2/4, disabled/running0/compares0, positions0/0,
  valid1 and all faults0; samples1222→1407, sample ticks12220→14070 (10ms average).
  This is not evidence of real B counting, powered idle or active PWM.
- Open: B HIGH/dynamic/topology, real B TIM3 integration, source current/protection,
  powered idle/single-channel/dual combinations/STOP, actual PWM/pulse timing,
  final verification and M6.4C evidence checkpoint. Gate unchanged; switch installed
  does not prove adequate current protection. No M7 implementation begun.

### M6.4C powered dual real encoder checkpoint, 07/12/2026

- **M6.4C — Conditional Hardware PASS.** [Report](docs/testing/M6_4C_DUAL_MOTOR_ENCODER_POWERED.md)
  and [original evidence/verifier](docs/testing/evidence/M6_4C_POWERED/README.md).
  Profile2/VM1/ABI0x60401, working ELF SHA256 unchanged
  `2791af7fed88714e27b207b6a8d0458063c0caf56b37493b19be437f269e2a90`.
- A_FORWARD +96/A_REVERSE−106 with real A only; B physically stationary but B0
  is not feedback evidence before TIM3 connection. Later real dual B_FORWARD
  (0,+121), B_REVERSE(0,−124), PP(+83,+124), NN(−83,−121), PN(+84,−121),
  NP(−93,+121), with supplied physical directions. Eight combinations across
  phases, not eight tests with both real encoders connected.
- B LOW≈0.01V/HIGH3.29V each, dynamic/opposite quadrature phases observed;
  reverse raw/settings plus four screenshots retained, forward raw missing.
  TIM2 negative/raw−10/4294967286 and−9/4294967287; TIM3 121→−3/raw65533 and
  −121/raw65415 support these modular crossings, not all hardware wrap cases.
- Installed3A inline fuse near pack positive, switch,470µF/16V near VM/GND,
  common GND/separate logic supply reported; source confirmation before commands.
  Dynamic current/sag/thermal, fuse coordination and battery thresholds unmeasured;
  source gate and earlier M6.3C procedural deviation retained.
- Final STOP while already stationary: ID17/seq34 then ID18/seq36; motion seq14,
  reason2/state0/enable0/running0/compares0, position−9/0, valid1/delta0/errors0/
  faults0. Samples61942→62183, sample ticks619420→621830, mean10ms; no active STOP
  or instrumented PWM/pulse-duration claim, no final pin-voltage measurements.
- Archived22 available directories/480 files +6 waveform/settings files =486
  originals;34 coherent snapshots, integrity/numeric verifier PASS. Missing early
  boot/stationary originals and flash log explicitly listed; prior04/12 review
  preserved. Failed target read and VM-not-reconnected B_REVERSE kept as diagnostics,
  not physical PASS; additional zero-count B attempt not assigned a cause.
- Current25 host suites normal+ASan/UBSan PASS; helper/profile checks PASS.
  Three sandbox failures rerun successfully unchanged outside sandbox. All13 target
  configs clean-built0errors/0warnings in isolated source/workspace. Eight recent
  profiles' loadable bytes match working baseline; four older artifact mismatches
  investigated/repeated deterministically, Trace_ON lacked baseline. Exact build
  comparisons/results in report/verification.json; working tested ELF not replaced.
- No firmware/CubeMX/GPIO/protocol/authority changes, no new hardware operations,
  no M7.1 implementation. CPR/RPM/PI/chassis/turn accuracy and full system remain
  open; next planned M7.1 calibration/speed within unchanged power/STOP gates.

### M7.1A calibration bench implementation, 07/12/2026

- **CODE / HOST / BUILD VERIFIED — HARDWARE NOT RUN.**
  [Profile/ABI/helper/staged procedure](docs/testing/M7_1A_ENCODER_CALIBRATION_BENCH.md).
  New M7CalibrationBench application/main, unchanged M6 dual hardware driver,
  TIM2/TIM3 adapters and portable signed counters; old M1–M6.4C source/configs preserved.
- M7_Encoder_Calibration_Bench VM0/profile1 default; separate
  M7_Encoder_Calibration_Powered_Bench VM1/profile2. New ABI0x70101/208bytes,
  parameter binding/commit word, nonblocking firmware, independent frozen capture.
  Only A/B forward/reverse; no BOTH. Boot STOP/disable, one fresh ENABLE per run.
- Default100ms/200permille, upper4000ms/max200, min2permille due CCR quantization.
  Same5000ms ENABLE constant now spans arm+run in this isolated app: accept only
  duration fitting remaining lease, never extend/rearm automatically. STOP/fault/
  deadlines/invalid state disable both via original STBY-first safe routine.
  Positions continue idle/coast-down; run start/end/deadline/termination retained.
- Helper m71_calibration.py returns after submission, no run-duration host sleep;
  per-serial exclusive nonblocking lock,3s per CLI timeout and latency logs.
  STOP/capture without movement authorization; powered arm/run retain source gate.
  SWD active-STOP latency unmeasured; physical cutoff required, no concurrent IDE/CLI.
  CPR uses human measured revolutions and stationary before/after positions;
  same-session confirmation required, no nominal1400 calibration or auto PASS.
- New tests normal+ASan/UBSan:3573 VM0/3805 fakeVM1 checks;18 helper offline tests.
  All26 suites PASS after three unchanged sandbox-restricted invocations rerun
  outside sandbox. All15 target configurations0errors/0warnings isolated builds;
  all13 old loadable images match M6.4C clean baseline, old working ELFs unchanged.
- New ELF SHA256 VM0 `4885306f13098297d79699985fc413bb0d34a78124a2c759a7f0488ccaa097c6`,
  powered `cde963a9d78edfc757f72179d27fa43a39380f3bc97c5fded7ca83aa17439892`.
  Artifact discovery/build commands/logs in report. No firmware flashed, hardware
  commands, calibration measurements, commit or push. Existing IDE changes preserved.

### M7.1A hardware audit/checkpoint, 07/12/2026

- **M7.1A — Conditional Hardware PASS**, individual unloaded bench only.
  [Report](docs/testing/M7_1A_ENCODER_CALIBRATION_BENCH.md),
  [archive/index/verifier](docs/testing/evidence/M7_1A_CALIBRATION/README.md).
  No new hardware access, firmware edits or M7.1B work in audit task; pending
  implementation remains isolated from M1–M6.4C and tested ELF identities unchanged.
- All36 named evidence paths exist;34 directories+4 flash logs/862 originals,
  60 coherent frozen snapshots. Two additional failed-erase flash attempts kept
  as diagnostics; verified VM-OFF/powered flashes retained separately. No missing
  required file; temporary A nonrotation has no uniquely identified raw failed run.
- VM-OFF safe boot/stationary,1000/1000ms software expiry; active STOP3000ms
  requested/520ms total logical run. Powered short A100ms final+87, B100ms final+121;
  A active STOP1000ms requested/478ms total, A88→550/B121 unchanged, physical
  rotation then stop observed.520/478ms are NOT STOP processing latency.
- Both individual motors run up to4000ms forward/reverse. Eight angle/count trials
  independently give CPR≈1469.11,1490.18,1420.36,1410.98 for A;≈1657.60,1439.29,
  1434.71,1429.76 for B. Last B angle1015–1025° implies CPR1422.79–1436.81, not
  statistical confidence. Angles are approximate human observations, not raw sensors.
- A_FORWARD4000 angle corrected1035°→990°, history retained. A2000 excluded from
  parameter selection due possible manual repositioning. Discrepant B1000 retained;
  temporary A nonrotation after repositioning unresolved despite subsequent success.
  Four4000ms trials provisionally corroborate **nominal CPR A=1400/B=1400** for demo,
  not exactly measured values. Planned repeated instrumented calibration not done.
- A RIGHT/B LEFT; electrical A_FORWARD means wheel vehicle-backward, A_REVERSE
  vehicle-forward; B_FORWARD vehicle-forward. Future command and encoder sign
  normalization A−1/B+1. Derived vehicle forward=(A_REVERSE,B_FORWARD), backward=
  (A_FORWARD,B_REVERSE), pivot-left=(REVERSE,REVERSE), pivot-right=(FORWARD,FORWARD).
  Low-level meanings unchanged; no ground vehicle validation or normalization code.
- Final STOP ID48 then stationary49: A3623/B3210 stable, deltas0, sample counts
  324569→324812/sample ticks3245690→3248120, mean10ms; disabled/compares0/errors0/
  faults0, final human stationary flag true. Final STOP retains last-run EXPIRED;
  current reason STOPPED, not an additional active STOP or GPIO voltage measurement.
- Current26 host suites normal+ASan/UBSan PASS; M7 3573VM0/3805fakeVM1 checks,
  helper18 offline tests;3 sandbox-limited invocations rerun successfully unchanged.
  All15 clean builds0errors/0warnings:13 old images match clean M6.4C baseline,
  both M7 match tested loadable images. Original ELFs backed up before build,
  working artifacts/IDE metadata preserved; no unexpected loadable differences.
- Remaining: precision CPR/RPM, dynamic motor current/VM sag/thermal, measured
  STOP processing latency/PWM duration/GPIO waveform, B active STOP, full vehicle
  motion/speed control and safety certification. Source gate/physical cutoff remain.
  Next planned M7.1B Encoder Speed Estimation; no implementation in this checkpoint.

The dated M1–M3 sections below preserve historical measurements, not a claim that
every old limitation is still the latest communication checkpoint.

### Baseline

- All three boards previously built and flashed experimental firmware.
- STM32F407VET6 HelloWorld LED project built, flashed and ran successfully on Ubuntu.

### M1 and M2 — Host

- M1: 17 tests PASS.
- M2: 24 tests PASS.
- Host sanitizer tests completed successfully in the tested cases.
- No claim of hardware verification for the complete Grant/Epoch runtime.

### M3.1 — STM32 Hardware

- STM32 project successfully built and flashed.
- PA5 LED continues blinking.
- Verified safe-state variables through STM32CubeIDE debugger.
- Reset test confirmed firmware restarts with safe logical outputs.
- Safety state: `SF_FAULT_LATCHED`.
- Reason: `SAFE_RNG`.
- Epoch: 0.
- Motion enable: 0.
- Left/right setpoints: 0.

### M3.2B — USART2 Hardware Loopback

**Configuration:**

- Peripheral: USART2.
- TX: PA2, AF7.
- RX: PA3, AF7.
- Baud rate: 115200, 8N1.
- Hardware test wiring: PA2 directly connected to PA3.

**User-confirmed debugger results:**

| Measurement | Result |
|---|---|
| Loopback state | `LB_PASS` |
| Loopback error | 0 |
| Verified frames | 6 |
| Verification mask | `0x3F` |
| UART TX START / TC | 6 / 6 |
| UART RX bytes | 173 |
| UART RX valid packets | 6 |
| UART RX rejected | 0 |
| HAL errors / TX failures | 0 / 0 |

Safety FSM remained unarmed with Mock Motor disabled.

These results verify normal UART loopback on STM32 hardware. They do not verify communication with ESP32 or worst-case fault timing.

### M3.2C — USART2 Fault Handling & Recovery

**Verification date:** 12/11/2026

**Status:** HARDWARE VERIFIED — Defined fault-injection scenarios.

**Hardware:** STM32F407VET6, USART2 PA2 ↔ PA3 loopback.

**User-confirmed results:**
- 13/13 fault-injection scenarios PASS.
- CRC, COBS, length and schema rejection PASS.
- Truncated frame and missing delimiter recovery PASS.
- RX ring overflow and stream fault recovery PASS.
- TX START failure, timeout and active abort PASS.
- Repeated recovery (8 cycles) PASS.
- Peripheral UART ORE test PASS.
- `delta.hal_errors >= 1`.
- `delta.last_hal_error & 0x8 != 0`.
- UART returned to ready/online/idle state.
- No observed safety invariant violations.

**Limitations:**
- Worst-case interrupt latency and PRIMASK duration not measured.
- Stack watermark not measured.
- RX atomic motion-commit gate not yet integrated.
- STM32 ↔ ESP32 UART not yet tested.
- No real motor or encoder connected.

### M3.3A — Hardware Verification

**Verification status:** HARDWARE FUNCTIONAL VERIFIED.

- STM32F407VET6 runtime firmware, mode 0.
- Hardware RNG initialized successfully.
- Epoch generated successfully and nonzero.
- Four startup runs generated four different epochs.
- No missed deadlines or time faults in those four runs.
- Safety remained unarmed; motor output and setpoints stayed zero.
- UART diagnostic regression: normal loopback PASS.
- UART diagnostic regression: CRC fault handling PASS.
- Runtime mode restored successfully.

**Known limitations:**
- Earlier firmware runs observed a 7 ms Safety interval and a latched deadline fault.
- Root cause of intermittent deadline delay not yet established.
- Worst-case timing, interrupt masking latency and stack watermark not verified.
- Grant Scheduler, RX atomic commit and ESP32 communication not yet integrated.

### M3.3B — STM32 Safe-Start Verification

**Status:** SAFE-START HARDWARE VERIFIED / GRANT-LINK HOST VERIFIED.

**Verified on STM32F407VET6:**
- Runtime mode 0.
- Hardware RNG generated a valid nonzero epoch.
- Safety FSM remained `SF_FAULT_LATCHED`.
- Fault mask remained `SF_FAULT_TRANSPORT | SF_FAULT_GUARD`.
- No Bridge HELLO was received.
- No Grant was offered or transmitted.
- Motor enable and both setpoints remained zero.
- No timing faults observed in the test.

**Not yet verified:**
- PROBE Grant transmitted after a real Bridge HELLO.
- GRANT/REPORT exchange with ESP32.
- End-to-end STOP, timeout and re-arm.
- Worst-case Safety deadline and stack watermark.
- RX atomic motion commit gate.

### M3.3C — Atomic RX Safety Commit & Hardware Safe-Start Verification

**Verification date:** 13/11/2026

**Status:** SOURCE/HOST VERIFIED + SAFE-START HARDWARE VERIFIED.

**Hardware:** STM32F407VET6, USART2 PA2/PA3, no ESP32 peer or motor connected.

**Firmware:** M3.3C Runtime Debug, `STM32_UART_DIAGNOSTIC_MODE=0`, build tag `M3.3C_ATOMIC_INHIBIT_V1`.

**Source/host verification:**
- Atomic RX commit integration implemented using M2 prepare/validate/publish/finish and UART commit gate.
- Safety state preparation is performed outside the interrupt-masked critical section.
- Commit validation checks RX integrity, generation, pending events and timing.
- Internal Safety FSM decisions remain separate from the physical motor-output inhibit.
- M1: 17 host tests PASS.
- M2: 24 host tests PASS.
- M3.1: 5 host tests PASS.
- USART2 and runtime regression tests PASS.
- Grant Link: 18 tests, 36,873 checks PASS.
- Atomic RX: 27 tests, 9,484 checks PASS.
- ASan/UBSan host tests PASS.
- STM32 Runtime/Diagnostic Debug and Release builds PASS according to Codex build report.

**Hardware test A — USART2 RX disconnected:**
- PA2 and PA3 not connected.
- UART HAL error callbacks: 50.
- UART HAL errors: 50.
- Last HAL error: 4 (`HAL_UART_ERROR_FE`).
- UART recoveries: 25.
- RX bytes: 0.
- Commit attempts: 8.
- Commit accepted: 4.
- Commit rejected: 4.
- Last commit reason: `RC_ACCEPTED`.
- No Bridge HELLO or unauthorized Grant observed.
- Safety remained fault-latched and motor outputs remained inhibited.

**Hardware test B — PA2–PA3 loopback:**
- PA2 TX connected directly to PA3 RX on the STM32 board.
- No ESP32 or motor connected.
- UART HAL error callbacks: 0.
- UART HAL errors: 0.
- Last HAL error: 0.
- UART recoveries: 0.
- RX bytes: 0.
- Commit attempts: 0.
- Commit accepted: 0.
- Bridge HELLO received: 0.
- Grant offers: 0.
- Safety state: `SF_FAULT_LATCHED`.
- Active fault mask: 36 (`SF_FAULT_TRANSPORT | SF_FAULT_GUARD`).
- Motor enabled: 0.
- Motor output inhibited: 1.
- Missed Safety deadlines: 0.
- Time faults: 0.

**Assessment:**
- STM32 safe-start invariants PASS.
- No unauthorized Grant or motion observed.
- The disappearance of UART framing errors after connecting PA2–PA3 strongly supports the hypothesis that the disconnected RX line caused the earlier errors.
- The earlier eight commit attempts did not demonstrate unauthorized motion or an atomic-commit failure.
- The exact source of every earlier commit attempt was not independently reconstructed.
- PA2–PA3 loopback is a diagnostic setup, not actual STM32–ESP32 communication.

**Remaining limitations:**
- Positive atomic commit with real ESP32 REPORT not yet verified on hardware.
- STOP, timeout, replay, fault and recovery across real peer communication not yet verified.
- ARM critical-section worst-case execution time and IRQ latency not measured.
- Runtime stack watermark not measured.
- Previously observed intermittent 7 ms Safety interval remains without a confirmed root cause.
- No motor, encoder or physical motion test performed.

## 5. Not Yet Verified

- Long-duration/error-free STM32 ↔ Bridge UART operation; functional communication
  has been observed in M4.1/D3.2.
- Long-duration RF stability, AP/router disconnect/reconnect and phone hotspot;
  observation ESP-NOW and basic ESP-NOW + UDP coexistence have hardware evidence.
- Full bidirectional Grant/Epoch behavior across three boards.
- Worst-case UART interrupt latency, PRIMASK duration and critical-section timing on hardware.
- Positive RX atomic commit with a real ESP32 peer.
- ARM/re-arm, STOP, timeout and fault recovery across physical communication links.
- Instrumentally measured motor PWM/timing/current/loaded rails and STOP processing
  latency; M7.1A powered A active STOP is observed via firmware/physical reports,
  not a direct latency measurement. B active STOP remains unverified.
- Precision CPR/RPM calibration and closed-loop PI; nominal1400 now provisionally
  corroborated visually, not exact measured CPR or continuous-load validation.
- Odometry, commanded distances and 90-degree turns; mounted wheel direction
  convention is documented, derived vehicle commands are not ground-tested.
- Motion Fault Monitor and wheel-based odometry; independent measuring-wheel
  mismatch detection is removed/superseded, not pending implementation.
- Front/rear obstacle monitoring.
- End-to-end English Voice/command confirmation to authorized
  STM32 motion. PC UDP inhibited-probe communication is verified in its limited scope.
- Final integration, measurement and acceptance testing.

## 6. Technical Decisions

### Confirmed

- DR-2026-12-04 CURRENT: two integrated drive encoders, passive caster, planned
  wheel odometry/Motion Fault Monitor. Independent measuring wheel/AS5600/dedicated
  I2C/mechanics/discrepancy function SUPERSEDED. Other I2C functions retained.
- English continuous/angle Voice semantics and exclusive HAND/VOICE retained.
- M7.1A nominal1400CPR per motor, provisionally corroborated; A RIGHT/B LEFT,
  future command/measurement signs−1/+1. Current electrical bench semantics retained.
- [Design decision log](docs/architecture/DESIGN_DECISIONS.md) and roadmap are current
  references; historical requirements/checkpoints remain preserved.
- STM32F407VET6 is the central controller.
- Two ESP32 boards provide gesture-side and bridge-side communication.
- Bidirectional Grant/Epoch architecture selected.
- M1/M2 portable C libraries reused across firmware targets.
- USART2 PA2/PA3 selected and verified through STM32 loopback.
- Motor output remains disabled during current UART tests.
- Demo-first M6 sequence: one motor forward/reverse/STOP, then two independent
  motors, then model motion. The first bench must be local STM32 and separate
  from ESP32/voice; existing Grant/Epoch and hard output inhibit remain unchanged.
- Latest user-confirmed M6.1 bench wiring: PD0/PD1 AIN1/AIN2, PD2 STBY with
  10kΩ pull-down, PD12 TIM4_CH1 AF2 PWMA; no header index or encoder pin mapping inferred.

### Provisional / Awaiting Verification

- Timing thresholds: GRANT 20/80 ms, armed freshness 200 ms, Safety target 5 ms.
- UART gap, TX-drain and RX-backlog thresholds.
- USART2 interrupt priority and final pin-resource allocation.
- Hardware emergency-stop/interlock implementation.
- Motor driver suitability and encoder wiring.
- TIM4_CH2/PD13 PWMB and PD3/PD4 BIN1/BIN2, PA6/PA7 TIM3 now have powered
  motorB/real-count bench evidence. Exact header indices, output topology and
  precision calibration and full ground vehicle movement remain unverified; mounted
  wheel side/sign convention is now documented in M7.1A.
- Nominal5 V LM2596/VCC3.3 V bench has user evidence, but dynamic voltage/current,
  battery/BMS, startup/stall, current protection and final power/interlock remain unverified.
- M6.2 encoder-first sequencing retains the prior two-motor/model-motion requirements;
  single-motor powered real encoder integration now has conditional evidence;
  dual-motor bench now has conditional M6.4C evidence, while calibrated chassis
  motion and complete physical safety/production integration remain incomplete.
- Mission commands, PC command acknowledgements and safety arbitration.

### M7.1B speed implementation/verification, 07/12/2026

- Baseline `08074c24169aeff5c94ed966697debe69db75fd9`, branch `feature/demo-runtime`.
  [Design/API/tests/ABI/M7.1C plan](docs/testing/M7_1B_DUAL_WHEEL_SPEED_ESTIMATION.md),
  [verification record](docs/testing/evidence/M7_1B_SPEED/verification.json).
- Portable `EncoderSpeed` uses validated signed cumulative position, timestamps,
  validity/error/faults. 128 bounded endpoints; nearest earlier endpoint at least
  configured 100 ms old, actual elapsed interval, float RPM/mps and exact int64
  displacement. Nominal 1400 CPR / 43 mm; RIGHT/A sign−1, LEFT/B+1, applied once.
- Duplicate/out-of-order time, bad samples, gaps, stale data and arithmetic errors
  invalidate; no valid-zero substitution, no bridging old history. Fresh full
  window required after a new baseline. Continuous stationary samples yield valid zero.
  STOP has no estimator shortcut; no stall/stop proof from zero counts.
- `M7_Encoder_Speed_Observation_Bench`: VM0 only, no motor command mailbox, both
  outputs always disabled/STBY LOW/CCR1=CCR2=0. Reuses TIM2/TIM3 raw acquisition,
  10 ms polling and existing >100 ms raw gap/fault latches; ABI 0x00070102, 240-byte frozen
  snapshots with named raw/normalized diagnostics. Offline ELF/decoder tool only.
- All 27 host suites PASS normal and ASan/UBSan. New core 15468 checks, fake-HAL
  bench 9072 checks per target, 8 offline decoder tests; M7.1A 3573/3805 checks and 18
  helper tests retained. AP/voice sandbox LSan/socket restrictions resolved by
  unchanged host-test retries outside sandbox; new encoder profile allowlist fixed.
- All 16 isolated target profiles build, 0 errors/warnings. All 15 old loadable
  images equal clean M7.1A baseline. Tested VM-OFF/powered M7.1A ELF hashes remain
  `4885306f13098297d79699985fc413bb0d34a78124a2c759a7f0488ccaa097c6` /
  `cde963a9d78edfc757f72179d27fa43a39380f3bc97c5fded7ca83aa17439892`.
- Unrelated IDE metadata retained as found. No commit/push, flash/reset/halt,
  hardware/probe access or motor commands. **No speed hardware PASS.** 100 ms window,
  float/quantization, actual timing and RPM accuracy require M7.1C evidence; PI,
  odometry, Motion Fault Monitor and vehicle-level motion remain unimplemented.

### M7.1C-A evidence and M7.1C-B implementation, 07/12/2026

- [C-A archived originals/audit](docs/testing/evidence/M7_1C_A_STATIONARY/audit.json):
  nine original files hash-verified, two240-byte frozen binary/JSON frames match;
  IDs1/2, sequence2/4, ABI70102/profile1/VM0/init1, commanded disabled/CCR0,
  A/B raw position/delta0, no errors, valid/fresh zero RPM/mps,100ms window/age2ms.
  Samples13350→13597 and timestamps133500→135970ms:10ms average from firmware.
  Real encoders retained per user; no direct GPIO measurements. Flash log is
  archived; tested ELF SHA attribution uses user confirmation/preserved artifact,
  not a fabricated MCU flash hash readback. Simulated quadrature speed test
  **NOT PERFORMED**, proposed skip under demo-first; moving RPM not validated.
- [C-B bench/procedure](docs/testing/M7_1C_B_POWERED_WHEEL_SPEED_BENCH.md): separate
  `M7_Dual_Wheel_Speed_Powered_Bench`, ABI70103/profile3/allow_vm1; unchanged
  M7.1A engine +M7.1B estimator, no new motor-control implementation. Explicit
  individual A/B directions,≤20%,≤4000ms, unchanged5000ms lease, STOP priority,
  timeout/fault disable, no automatic restart/BOTH/PI/vehicle-level commands.
- Frozen336-byte snapshots expose full motor/raw/speed states. One bounded
  RAM trace232×144 bytes +64-byte header,20ms observation and500ms after termination;
  immutable on completion until another explicit run, no auto movements. CLI
  captures are serialized, phase/timestamps retained; they cannot guarantee100ms
  response capture. Historical CLI timings are not CPU-interruption/STOP-latency
  measurements. Coast counts/speeds are retained, no STOP-forced zero.
- All28 host suites PASS normal/ASan+UBSan; new fake-HAL bench5198 checks per
  target and15 helper tests. All17 profiles build0 errors/warnings; all16 old
  loadable images equal M7.1B baseline. Three tested ELFs (M7.1A off/powered and
  C-A VM-OFF) are byte-identical. Existing source/profile isolation checks retained.
- No commit/push, new flash/reset/halt, probe access or motor commands. Unrelated
  IDE bytes unchanged. CODE/HOST/BUILD only for C-B; source-protection gate,
  M6.3C deviation, installed-fuse limitations, dynamic current/VM sag/thermal,
  STOP latency, CPR/diameter and external-reference RPM checks remain open.

### M7.1 final audit/checkpoint,08/12/2026

- **M7.1 Conditional Hardware PASS**, individual unloaded encoder/calibration/speed
  bench functionality. [Final report](docs/testing/M7_1_FINAL_AUDIT.md),
  [archive/results/verifier](docs/testing/evidence/M7_1_FINAL/README.md).
- Preserved1474 originals from46 directories +one powered flash log, exact bytes/
  SHA/provenance;85 frozen binary/JSON snapshots,13 complete traces (12 accepted,
  one ambiguous),496 saved uploads/193 RAM writes audited offline. Existing C-A
  nine-file archive remains; missing old `/tmp` sources recovered from prior
  preserved copies. No original source removed or historical manifest overwritten.
- Accepted matrix: four100ms pulses (+93/−85/+124/−128 counts), two500ms runs,
  four4000ms runs and two Active STOP trials. Long-run500–3500ms/151-record means
  A_FORWARD−40.842004, A_REVERSE+39.982025, B_FORWARD+43.146641,
  B_REVERSE−42.899716RPM; descriptive encoder statistics, not independent accuracy.
- Active STOP A/B total RUNNING830/819ms of3000ms, termination2,2170/2181ms before
  deadline. Both compares0 from termination; net coast counts+60/+75, estimator
  sustained valid zero280/260ms later. No recorded restart/fault/drop. These are
  not STOP processing latency or independently measured stopping times.
- Final STOP tick1301369 and stationary ticks1306515/1309411: A868/B873 stable,
  both valid/fresh zero speed, disabled/compares0/no faults. CaptureΔ2896ms versus
  raw sampleΔ2900ms/290 samples distinguished. STOP bit retains prior request ACK.
- Two reportedly VM-off accidental attempts retained: second trace0→94 accounts
  for accepted A100 baseline94, but physical cause/VM condition unresolved; first
  trace overwritten. Extra tape-interference4000 attempt excluded. Empty generation0/
  count0 trace not PASS. Separate S1/S2/S3 provenance groups show initialization
  boundaries, causes unknown. Small opposite count/speed observations after outputs
  disable are retained without asserting backlash/noise cause. Reported phone video
  lacks reliable revolution/frame measurement and is not among archived evidence.
- All28 host suites normal and ASan/UBSan PASS (powered5198, speed15468+9072 checks;
  15/8 helper cases). All17 isolated builds0 errors/warnings; all17 loadable images
  equal prior clean M7.1C-B baseline; four tested ELFs and powered BIN preserved.
  No firmware source/configuration change in final audit; unrelated IDE excluded.
- CPR1400/diameter43mm nominal, independent RPM accuracy, dynamic power/thermal,
  STOP latency, missing per-run visual confirmations, no C-A manual dynamic test,
  no PI/simultaneous loaded/ground-motion or human-carrying suitability evidence.
  Source-protection gate, battery clarification and M6.3C deviation remain unchanged.
  No new hardware/SWD acquisition, flash/reset/halt, motor command or push.

### M7.2A PI core implementation/verification,08/12/2026

- Baseline `a0a2ea8d4508c6de590d3f281aea9c7720b64a6f`, branch `feature/demo-runtime`.
  [Design/API/tests](docs/testing/M7_2A_PI_CONTROLLER_CORE.md),
  [current verification](docs/testing/evidence/M7_2A_PI/verification.json).
- Pure C `SpeedControl/Inc/pi_speed.h` +`Src/pi_speed.c`; one reusable algorithm,
  two caller-owned instances, no HAL/globals/allocation. Already-normalized target/
  feedback, direction-constrained signed duty; no electrical mapping or second sign
  normalization. No integration into existing profiles, no controller authority.
- Integral/output magnitude bounded0..configured cap≤200permille; conditional
  anti-windup and truncation after finite/range checks. Explicit elapsed_ms1..max,
  configurable max≤100ms proposed; intended20ms/30RPM remain provisional, no gains
  inferred from M7.1 single-duty results.
- STOP/disable/zero target/direction change clear effort/disarm; explicit enable
  needed. Invalid/stale feedback, bad dt/target/arithmetic latch fault/output0;
  reset then enable required. No implicit reverse or automatic recovery. Both-wheel
  shutdown/stationary reversal permission remain future runtime Safety obligations.
- 20 test cases/1,956,944 checks PASS normal and ASan/UBSan/float-cast-overflow,
  including100000 deterministic stress steps. All29 host suites PASS; AP/voice
  sandbox LSan/localhost restrictions resolved by unchanged targets outside sandbox.
  Existing offline evidence verifiers and source/profile isolation checks PASS.
- All17 isolated STM32 builds0 errors/warnings; all17 loadable images unchanged,
  no PI symbols in old ELFs. Four tested ELFs/powered BIN identities preserved;
  existing firmware/config/evidence and unrelated IDE bytes unchanged. Standalone
  Cortex-M4F object compiles with-Werror; not a runtime PI build/hardware test.
- No physical access, ST-LINK, flash/reset/halt, movement, runtime integration,
  commit or push. **M7.2A CODE/HOST VERIFIED only. Review before M7.2B.** No hardware
  gains, independent RPM accuracy, CPR/diameter calibration, PI stability or ground
  motion established. Optional plant simulation not added.

### M7.2B isolated PI bench integration,08/12/2026

- **CODE / HOST / BUILD VERIFIED**, not Hardware PASS.
  [Runtime/API/ABI/artifacts](docs/testing/M7_2B_PI_BENCH.md),
  [future staged runbook](docs/testing/M7_2B_PI_HARDWARE_RUNBOOK.md),
  [verification/logs/hashes](docs/testing/evidence/M7_2B_PI/verification.json).
- New M7PIBench supervisor/driver/main; M72_PI_Logic_Bench and M72_PI_Powered_Bench
  profiles with explicit ABI0x00070202/profile1VM0 or2VM1. Existing17 profiles,
  all accepted firmware C/H/ioc and uncommitted M7.2A core preserved. Minimal driver
  adapter is necessary because old open-loop run API refuses running updates;
  no modification to that driver, Grant/Epoch, production runtime or protocols.
- Two independent PI instances,experimental Kp4/Ki10 each,cap200permille/CCR160,
  fixed direction,20..30RPM,1..4000ms within remaining5000ms lease. Encoder10ms,
  window100ms,PI actual20..50ms; >50ms fault,age≤20ms,new sample generation both
  paths. STOP/fault inhibits both before diagnostic work; no automatic rearm or
  fault-clear command. Stationary200ms software observation after valid warm-up
  and explicit fresh enable required for next run/direction. VM0 always STBYLOW/CCR0.
- Raw A/B position/normalized speed,PI terms and logical/electrical/CCR-equivalent
  effort remain distinct. A RIGHT sign−1/duty reverse,B LEFT+1 unchanged. Shared
  STBY means inactiveCCR0 is not independent high impedance; commanded state is
  not physical feedback. No PI control integrated into production communication.
- Recorder232×176+96=40928bytes,START/end plus500ms tail; no normal drops in4s
  host test,complete immutable until next accepted run/init. Helper downloads prior
  complete generation before enable. Frozen536-byte status odd/even publication;
  live multiword state is not atomic. Explicit wire PI enums avoid host/ARM enum
  layout differences; initial build assertions fixed only in new ABI.
- All30 suites normal/sanitized PASS; accepted PI20cases/1,956,944checks retained.
  New bench21611VM0/17319fakeVM1 checks per target,16 mocked/offline helper cases.
  AP/voice sandbox ptrace/localhost restrictions retried unchanged outside sandbox.
  All19 STM32 builds0errors/0warnings;17 old loadable hashes match M7.2A baseline,
  four tested ELFs+powered speed BIN unchanged. New target text13848/14080,data12,
  GNU bss48896(includes1536heap/stack); RAM allocated end48912of131072bytes.
- No hardware access,SWD acquisition/write,flash/reset/halt,motor activation,
  M7.2C tuning/testing,commit or push. Historical evidence and unrelated IDE
  metadata preserved. Source/current/sag/thermal,independent RPM,physical STOP
  latency and mechanical stationary limits remain; gains not hardware tuned.

### M7.2C-A VM-OFF hardware evidence audit,08/12/2026

- **M7.2C-A — VM-OFF Hardware PASS**,not full M7.2 or powered PI Hardware PASS.
  [Report](docs/testing/M7_2C_A_VM_OFF_HARDWARE_VERIFICATION.md),
  [archive/provenance/verifier](docs/testing/evidence/M7_2C_A_VM_OFF/README.md).
  Tested logic ELF SHA `aedaa60a477ad53b802436915426f31a9916559357a0bb858b3e852e10383df9`,
  matching BIN `a47cfe75d0abce5f3741b9b2002606d94779f45757fbd68f4f9e39cb581e2503`.
  Prepared powered ELF/BIN retained,not hardware-tested for M7.2.
- 722 originals/2,311,179bytes from27 directories+one flash log preserved with
  source paths/SHA and byte comparisons.36 frozen536-byte frames IDs1..36/seq2..72
  match original JSON and request/sequence uploads.13 complete trace acquisitions
  include6 exact previous-trace duplicates;7 unique trials/522 records fully audited.
- Six normalized RIGHT/LEFT/BOTH forward/backward deadline trials each1000ms,
  reason4,76records,500ms tail; active STOP requested3000ms,actual785ms,reason3,
  66records,500ms tail. Faults/dropped0 throughout. All positions/measured speeds0,
  compares/applied duty/STBY command0. Logical active effortplateau±198,RIGHT
  electrical sign opposite/LEFT same. Inactive controller remains disarmed/zero;
  equal zero-feedback responses do not prove unequal-load tracking.
- All470 active-wheel PI updates match binary32 arithmetic;130 accepted/340
  blocked integral increments,P120,I78.00000762939453,output198. Conditional
  anti-windup rejects next≈204 candidate;actual saturation stays NONE0.333 recorded
  PI cycles20ms;max trace feedback age9ms. Raw sampling10ms by firmware time.
- Active STOP start862230/end863015ms,2215ms before deadline;STOP-after863353,
  later864125 and877161 remain disabled. MR_STOP3 is termination reason;MC_STOP2
  is a separate command. Actual level STOP writes mailbox.stop1,leaving prior
  ACK3598=(14<<8)|BOTH_FORWARD14 and run sequence14 unchanged. Not STOP latency.
- Final STOP1068041,stationary1068899/1071818ms,positions0,valid/fresh0RPM,
  both PI/I/duty/driver/STBY/CCRs0,no restart observed. CaptureΔ2919ms differs from
  rawΔ2920ms/292samples,exact10ms average. Operator reports acceptable static GPIO
  checks but no numerical GPIO/waveform readings. Flash reports probe3.30V;one
  later RAM CLI reports3.29V,not VM/GPIO measurement.
- Offline archive+artifact+preservation verifier and16 existing decoder/helper
  tests PASS;no firmware rebuild or full regression/sanitizer rerun.779 entry
  files including483 firmware files/173 build artifacts unchanged outside four
  status documents;historical evidence and unrelated IDE metadata retained.
  No hardware/ST-LINK/SWD,flash/reset/halt,VM enable,motor command,firmware edit,
  stage,commit or push. Next C-B needs separate physical power review;initial
  single wheel30RPM/100ms,Kp4/Ki10/cap200. No simultaneous powered trial authorized.

### M7.2C-B powered single-motor evidence audit,08/12/2026

- **Conditional Hardware PASS — Single Motor Closed-Loop PI,Unloaded Bench**.
  [Report](docs/testing/M7_2C_B_POWERED_SINGLE_MOTOR_VERIFICATION.md),
  [originals/manifests/verifier](docs/testing/evidence/M7_2C_B_POWERED_SINGLE/README.md),
  [Git hygiene](docs/testing/M7_2_GIT_HYGIENE_AUDIT.md). Exact tested powered ELF
  SHA `12a1b882f21ec2ad1dcd97ece66fda44ebeadce9382770685685bc2d8c9a6638`,
  BIN `708045088042119b048e63d4d9a8e565cbc18a883c4ef2d27b2aba44d954834e` retained;
  logic identities unchanged,no rebuild. ABI0x70202/profile2/allow_vm1.
- 27 directories+flash+auxiliary script,827 files/4,175,066bytes copied and SHA
  verified;826 hardware files/4,167,230bytes plus7836-byte helper(not executed as
  audit truth).44 coherent536-byte frames,IDs1..44/seq2..88;13 trace acquisitions
  include6 previous-trace duplicates,7 unique traces/1054records fully audited.
- 100ms RIGHT_FORWARD:partial PI/PWM/deadline verification,no visible rotation;
  one-count excursion−1..0/final0 has no proven mechanical cause.500ms rotation
  observed,A0→−131→−149;measured speed/output adjust dynamically,not steady-state
  acceptance. Four4s directions run exact4000ms/reason4/226records/tail500ms each;
  signed running counts−2449,+2469,+2482,−2478;post−30,+27,+38,−35. Inactive motor
  stays uncommanded and its observed counts fixed;shared STBY is not independent HiZ.
- Four100-sample windows2000..3980ms:mean normalized RPM29.717143,−29.562857,
  29.515714,−29.451428;RMSE.402036,.652781,.639994,.669450RPM;100% within27..33RPM.
  Observed settling1120/1380/1320/1360ms with≥25remaining samples.±10% is provisional
  engineering/demo criterion,not official assignment requirement or independent RPM
  accuracy. Gains Kp4/Ki10 provisionally retained only for single-motor unloaded scope.
- All865 active PI updates match binary32 arithmetic(864 accepted/one blocked,
  no integral clamp);all1054 records validate feedback,normalized/electrical sign,
  CCR=floor(800×abs(duty)/1000),cap200/CCR160,command-equivalent applied effort,
  shutdown.1014 available100ms position pairs reconstruct RPM;early/unrecorded10ms
  history not fabricated. Recorded registers are not electrical waveform measurements.
- Active STOP run14:1143737→1144560ms(actual823ms),2177ms before deadline,
  68records/tail500ms. MR_STOP3 from level mailbox.stop1 retains ACK3594=
  (14<<8)|RIGHT_FORWARD10. FinalA−482/B7;post−21counts. Sustained zero estimated
  RPM180ms after termination is not independent mechanical stopping time or STOP
  latency. Final STOP1228037,stationary1228923/1231783ms;Δ2860ms/286samples,
  disabled/PI-I-duty-CCR-STBY0,valid/fresh0RPM,no restart observed.
- Evidence/artifact/preservation verifier and16 offline helper tests PASS;
  git diff --check PASS.1509 entry files including483 firmware/173 build files,
  accepted A/B/C-A evidence and IDE bytes unchanged outside status docs. No full
  builds/regression/sanitizer rerun,hardware/SWD,flash,commands,implementation change,
  stage,commit or push.831 entry Git files classified;797 official evidence/verification,
  not disposable junk. No existing .gitignore modified,no deletion/revert/clean.
- Next C-C requires separate practical source/protection/dynamic current/sag/thermal
  review and lifted wheels/power cut/exact artifact/evidence plan before any bounded
  dual trial. No simultaneous powered motion authorized;no C-C implementation here.

### M7.2C-C dual PI/startup-limitation evidence audit,08/12/2026

- **Conditional Hardware PASS — Dual Motor Closed-Loop PI,Unloaded Bench,with
  Known Intermittent Startup Limitation**. [Report](docs/testing/M7_2C_C_POWERED_DUAL_MOTOR_VERIFICATION.md),
  [originals/manifests/verifier](docs/testing/evidence/M7_2C_C_POWERED_DUAL/README.md).
  Exact powered/logic ELF/BIN identities unchanged,no new C-C flash per operator.
- 812 originals/3,303,404bytes from26 directories+8860-byte auxiliary helper;
  811hardware files/3,294,544bytes,all copied and SHA verified.41 frozen frames
  IDs45..85/seq90..170.15 trace acquisitions contain8 unique C-C trials754records,
  one prior C-B gen7 carryover and6 duplicates;1458 total acquired records.
  Gen11 full51record binary/JSON/publication recovered from gen12 previous_trace.
- Gen8 dual100ms encoder movement PASS,not tracking. **Gen9 dual500ms startup FAIL**:
  A running−2/post+2,total0;operator onlyleft wheel rotation,Apeak.428571RPM,
  maxeffort197/CCR157,11blocked updates;faults0 means no-motion coverage gap,
  not successful stall detection. PI/deadline/output shutdown independently PASS.
  Gen10 diagnostic A rotates independently;gen11/12 retry successes do not resolve
  root cause or prove reliability. Torque/rotor/friction/transient/electrical causes
  remain possibilities,not conclusions;no implementation or gain change.
- Gen13 forward/14backward4s:400steady-window wheel samples,allwithin27..33RPM
  provisional demo criterion,not official requirement. MeanRPM29.618571/29.511428
  and−29.700000/−29.515714;RMSE.576584/.641427/.445385/.662556. Meanabsolute wheel
  mismatch.287143/.330000RPM;first5RPM A/B200/80 and300/80ms,not mechanical startup
  instants. Speed agreement is not position synchronization or ground validation.
- Full754records/1052 PI updates match binary32(1037 accepted/15blocked,no integral
  clamp),A−1/B+1 feedback,electrical mapping,cap200/CCR160,applied conversion,
  both-controller lifecycle/shutdown. Alltraces complete1,dropped/faults0,500ms tail.
  Gen12 trace-tail B672 at4078564ms,later frozenB670 at4165110ms;−2count change
  outside tail,86,546ms gap,unknown cause. Both originals retained,not normalized.
- Dual STOP gen15/run30:4701632→4702441ms(actual809),2191ms before deadline,
  reason3,67records/tail500ms. Level mailbox.stop1 retains ACK7694=(30<<8)|14.
  Counts running−338/+356,post−20/+24,finalA−1260/B1053;zero estimated RPM after
  200/180ms is not measured mechanical stopping time or STOP latency. Final captures
  4786577/4789456Δ2879ms;rawΔ2880ms/288samples,disabled/PI-I-duty-CCR-STBY0,
  valid/fresh0RPM,no observed restart. Unrecorded gaps are not continuous monitoring.
- Operator static/source readiness accepted,nominal2S1P7.4V2000mAh/3Afuse/switch/
  LM2596VM5V/common ground/bulk cap retained;no significant observed sag reported
  on retries. No exact rail/current/BMS/waveform/thermal data;short transients not
  excluded. Source/protection and M6.3C deviation gates remain.
- Offline verifier,16 helper tests and git diff --check PASS;no full rebuild or
  comprehensive regression(M7.2D later).2349 entry files including483 firmware/
  173 build artifacts,C-A/B historical evidence/docs andIDEbytes unchanged outside
  five current documents. Git inventory/allowlist refreshed,new330 RAMbins plus
  prior338 C-Bbins hidden byexisting root*.bin explicitly listed;no ignore edit,
  delete/clean/revert,stage,commit or push. No hardware/SWD/commands/firmware changes.
- Ground-motion gate pending:resolve/adequately mitigate startup failure,bounded
  startup/no-motion and persistent mismatch detection where appropriate,global
  safe shutdown if one commanded wheel fails,explicit recovery/rearm,further
  source/loaded assessment. No M7.3/M7.4 implementation;review before M7.2D.

## 7. Current Roadmap and Next Task

**Next priority after operator review: M9 HAND/Bridge/STM32 integration with VM
physically disconnected.** M8 software-first cores are CODE WRITTEN / HOST TESTED;
real acquisition, electrical verification and Safety/Motion integration are pending.
Return to M8 hardware after the HAND branch and soldering-tool availability.
M7.2/M7.3/M7.4 unloaded bench checkpoints remain closed within their recorded
conditional scopes. MOTOR-STARTUP-01 stays OPEN: cap200‰, startup timeout440ms,
Kp4/Ki10 unchanged. No ground/full powered integration; retain source/load,
calibration, fault/recovery and STOP limitations. No synthetic sensor CLEAR may
grant authority to real motors.

| Internal milestone (not academic weeks) | Current plan/status |
|---|---|
| M6.4C | Powered dual motor + real encoders — Conditional Hardware PASS, phased bench scope |
| M7.1 | CONDITIONAL HARDWARE PASS:12 individual C-B trials, active STOP/coasting/final stationary audited; independent accuracy and stated limitations remain |
| M7.2 | CLOSED Conditional Hardware PASS — unloaded closed-loop PI; 9294c995, startup/ground limits retained |
| M7.3 | CLOSED Conditional Hardware PASS — unloaded bench, encoder-derived motion; ab0494c6, external trajectory accuracy pending |
| M7.4 | CLOSED Conditional Hardware PASS — motion monitoring/fault handling; c1a8396, MOTOR-STARTUP-01 OPEN |
| M8 | Software-first CODE WRITTEN / HOST TESTED; original M8.1 electrical audit/M8.2 acquisition/M8.3 real validation/M8.4 integration remain open |
| M9 | NEXT PRIORITY: HAND/Bridge/STM32, VM physically disconnected; full system integration still pending |
| M10 | System validation — PLANNED; functional/accuracy/fault/recovery tests, evidence/thesis/demo |

[Detailed roadmap](docs/architecture/IMPLEMENTATION_ROADMAP.md) defines outputs
and acceptance.1400CPR remains nominal, now provisionally corroborated visually,
not exact calibrated CPR; wheel≈43mm inventory versus
supplier44mm requires actual measurement. Wheel slip/backlash/deformation and
geometric errors limit odometry; no independent movement/slip detection remains.

Demo-first, optimize later; prepare independent modules in host tests where useful
without treating simulation as hardware PASS. Preserve all M1–M6.4B checkpoints,
Grant/Epoch/STOP/timeout/safe boot/validation/inhibition and source-protection gate.
Battery supplier-advertised protections do not establish discharge-current/path
adequacy. Installed3A fuse/switch/capacitor are reported, but coordination/dynamic
protection suitability remain unverified.
Keep M6.3C procedural deviation and powered helpers unchanged. No automatic flash,
SWD write, motor trigger or push. Future physical operations require separate
authorization; ground/full powered gate remains blocked by MOTOR-STARTUP-01 and
source/load assessment; source/gains unchanged.

## 8. Evidence Rules

- BUILD VERIFIED means successfully compiled for the actual target.
- HARDWARE VERIFIED requires observed behavior on physical hardware.
- HOST VERIFIED does not imply integration success.
- No motor or ESP-NOW tests are considered complete without actual evidence.
- Update milestone status only after verification and retain relevant logs or debugger records.

### M7.2D final validation and staged checkpoint review, 08/12/2026

- [Final report](docs/testing/M7_2D_FINAL_VALIDATION.md) and
  [verification summary](docs/testing/evidence/M7_2D_FINAL_VALIDATION/verification.json):
  30 suites normal/sanitized PASS; 5,546,500 / 5,546,646 explicitly printed checks.
  19 isolated builds, zero compiler errors/warnings; 17 old + 2 M7.2 loadable
  images match baselines. Exact original tested ELF/BINs are preserved.
- C-A/B/C-C archives, original manifests, arithmetic and publication identity PASS.
  22 unique trials / 2330 records / 121 frozen frames; failed and partial trials
  retained. Optional historical M7.1A /tmp-source comparison unavailable; all 862
  embedded originals verify. Environmental reruns and scanner exceptions retained.
- M7.2 is Conditional Hardware PASS for unloaded single/dual closed-loop PI only.
  Startup reliability/no-motion monitoring, Gen12 discrepancy, source/load margins,
  independent RPM/STOP timing, ground motion and production integration remain open.
- Exactly scoped 668 RAM BIN ignore exceptions and final checkpoint allowlist
  prepared; stop after independent staged-path/blob review. **Pending commit**.
  IDE metadata remains unchanged/unstaged. No hardware, flash, motor command,
  tuning, production change, deletion, M7.3/M7.4 implementation, commit or push.
