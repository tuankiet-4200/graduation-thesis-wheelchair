**24 December — user selects current HAND/VOICE checkpoint; speed tuning cancelled.**
Keep current30RPM/cap30%/Kp4/Ki10. Operator-observed HAND movement, both stationary
mode transitions and VOICE recognition/ground improvement are recorded with their
scope. [M11 checkpoint](M11_HAND_VOICE_CHECKPOINT_VI.md): preserve source/artifacts and
all failures via indexed restore-verified local archive; selective local commits,
no push/hardware/rebuild. Intermittent VOICE reliability, actual current/thermal,
ground-angle/STOP measurements and deferred watchdog/F-01 limitations remain explicit.
Next implementation milestone is front/rear obstacle integration when requested;
deployed STM32_OBSTACLE=0 stays unchanged meanwhile. No new speed or PI candidate.

**24 December — cap30 ground traction improvement reported; speed revision under review.**
Operator reports improved motion/small unevenness traversal but requests more speed.
[Observation/parameter review](evidence/M11/final_regression_20261223_01/operator_ground_cap30_20261224.json):
target30RPM, cap30%, Kp4/Ki10 unchanged; actual load RPM/duty/current/thermal unknown.
Separate raising PWM ceiling (tracking headroom) from raising speed target. Existing
40/50 builds keep30RPM; above30 requires Motion/Monitor target-contract review and
focused tests. Do not tune PI, deploy another cap or weaken safety guards from this
observation alone; no new firmware implementation/build/deployment approved here.

**24 December — scoped operator HAND/mode success; prioritize practical cap30 ground test.**
Operator reports HAND motion and stationary HAND↔VOICE both ways working; VOICE
recognition works. [Scoped report](evidence/M11/final_regression_20261223_01/operator_functional_update_20261224.json)
does not by itself verify all directions, release-STOP timing or powered VOICE STOP.
Reuse existing readiness evidence; resolve only missing essential cutoff/electrical/
mechanical and release-STOP checks before short level-ground riderless cap30 runs.
Keep fresh HAND release→Neutral→press and actual stationary mode acknowledgement;
no ground acceptance yet, no cap40/50 or sustained-load admission. Practical VOICE
actuation/STOP and external90° measurements remain scoped tasks; current/thermal,
intermittent feedback and deferred obstacle limitations remain. No new campaign,
firmware build/flash, commit/push or M12 implementation.

**24 December — corrective deployment identity closed; next is VM-OFF functional regression.**
Hand784128/full byte-SHA256 and STM32cap30/40196/full live readback PASS; Bridge
unchanged. Hand preservation span PASS with198 retained +11fresh SDK4KiB chunks;
final session read-only, all historical ABORTs retained. [Acceptance](evidence/M11/final_regression_20261223_01/deployment_acceptance_20261224.json).
Next current-layout RAM-only output-off/zero-START check, short3 stationary both
directions (especially VOICE→HAND), then separately approved short raised-wheel
HAND Forward/release STOP before B/L/R. No repeated deployment or accepted NVS
persistence campaign. Android VOICE operator success retained separately; intermittent
feedback reliability remains open. Keep cap30; current/thermal readiness required
before considering40/50. No M12 obstacle work until M11 closeout; no commit/push.
Earlier NOT DEPLOYED notes below retain their historical scope.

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

Ưu tiên còn lại (không mở milestone/campaign mới):
1. Giữ Hand powered; dùng candidate Android1.3 và lưu first-fault cũ trước STM32 flash.
2. Xác nhận actual mode/off/STOP và continuous Listening bằng app thường. Genuine
   centralFAULT phải có nguyên nhân được review, không bypass bằng UX/recovery.
3. Đánh giá dòng/nhiệt, thử riderless bánh nâng cap30 trước40/50; target vẫn30RPM.
4. Review đúng hardware scope rồi checkpoint M11; chuyển front/rear obstacle theo
   M10.3 software candidate khi components sẵn sàng. STM32_OBSTACLE=0 đến khi duyệt.
Không tune VAD/Whisper/PI/transport, không lặp direction/TripleClick campaign cũ chỉ
để đổi verdict. Physical ground/turn-angle measurements sau readiness, không rider.

**23 December — M11 final software candidates ready; hardware validation pending.**
[Complete install/deploy/practical steps](M11_FINAL_ANDROID_PWM_RUNBOOK_VI.md). Local commits716c989f Android,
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
[One Bridge restore command and Android1.2 VM-OFF procedure](M11_HAND_POWER_RESTORE_ANDROID_VI.md). HandOFF hidesAP;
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
[One operator command and phone-only AP/DHCP check](M11_SOFTAP_AB_OPERATOR_VI.md). Newfixed launcher reuses
successfulknownESP32 ROM115200→38400/MAC and app-onlywrite/fullreadback; pinsM10
816880/9885f881… only. NoHand/STM32deviceaccess, NVS/boot/partitionwrites orautomatic
M11restore.6assembledlauncher+4connector focusedmocktests PASS, offlineplanPASS;
freshsoftap_ab_m10_deploy_20261223_01 notcreatedyet. VMmustremainrời, Android/PCVoice
closed. ObserveSSID+onephoneassociation/DHCP only; review outcome before anynext
change. M11artifacts/checkpoints/rawABORT preserved; nohardware/build/push byCodex.

**23 December — Stop repetitive SoftAP diagnostics; one Bridge-only A/B proposed.**
[Concrete recovery proposal, awaiting explicit approval](M11_SOFTAP_AB_RECOVERY_PROPOSAL_VI.md). Directedscan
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
capture. [One directed channel6 kernel probe, if operator proceeds](M11_SOFTAP_CORRELATED_REVIEW_VI.md) can
separate NM result/cache visibility from AP RF unavailability, with no boardaccess,
UDP,ARM/START or profile change. Syntax/help checked only; scan not executed byCodex.
VM remains disconnected; AndroidASR/powered readiness still pending AP recovery.

**23 December — Correlated SoftAP capture reviewed; no repeat capture/restart.**
[Exact timings and next electrical check](M11_SOFTAP_CORRELATED_REVIEW_VI.md). o_kcg9pw hashes/RX reconstruction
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
[One correlated Bridge RX/Wi-Fi observation](M11_SOFTAP_FAILURE_OBSERVATION_VI.md). Operator EN then USB reconnect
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
[Short non-console recovery and binding/readiness checks](M11_SOFTAP_RECOVERY_VI.md).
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
[Android-only ASR/recovery findings and install/test steps](M11_ANDROID_ASR_RECOVERY_VI.md).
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
[One manual ROM115200→38400 continuation03](M11_BRIDGE_ROM_CONTINUATION_VI.md).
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
[Actual USB error and one continuation command](M11_STLINK_PREFLIGHT_CONTINUATION_VI.md).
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
[One-terminal deployment, APK installation and minimal practical checks](M11_DEPLOY_PRACTICAL_VI.md).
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
M11 source checkpoint: `4278ef70`; paired deployment and phone validation remain pending.
Baseline checkpoints: `1fedeb6d` source and `65c4f691` documentation/evidence;
verified18139-file archive and75 historical payloads preserved. Latest Neutral4.3/−1.9
is operator-reported; historical raw calibration and all ABORTs retain original labels.
[Implementation, commands and short validation](M11_ANDROID_AUTO_VOICE_VI.md),
[exact candidate/rollback manifest](evidence/M11/software_20261222_01/candidate_manifest.json).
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
[Honest hardware scope and operator addendum](M10_HAND_VOICE_BASELINE_FOR_M11_VI.md).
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
[One operator command](M10_HAND_RECALIBRATION_ROM115200_VI.md). Sessions01/02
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
[Short continuation command](M10_HAND_RECALIBRATION_CONNECT_CONTINUE_VI.md).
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
[Commands and concise VM-OFF actions](M10_HAND_RECALIBRATION_DEPLOY_VI.md).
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
[Implementation, limits, tests and minimal VM-OFF procedure](M10_HAND_RECALIBRATION_CORRECTION_VI.md).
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
[VOICE scoped closeout](M10_VOICE_YMRL6R_CLOSEOUT_VI.md): preserved6 raw files,
7actual accepted START (2STOPPED/2COMPLETED/3RUN_LIMIT),2HAND ARM-only MODE_WAIT refusals,
2fresh-speech/fresh-confirmation recoveries;507accepted feedback/rejection counters0,
max estimated accepted feedback age115.197ms, exit0/workers0. Two active STOPs correlate
with ASR Stop clips; final idle cleanup STOP separate. Smooth physical operation is
operator observation, not instrumented PWM/encoder/ground-angle acceptance. Prior
intermittent feedback silence, batching and startup limits remain unresolved.
[HAND recalibration proposal](M10_HAND_RECALIBRATION_PROPOSAL_VI.md): source does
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
[Operator recovery and normal-app procedure](M10_NORMAL_OPERATION_RESTORE_VI.md). Latest priority supersedes the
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
[Offline closeout and recovered packets](M10_VOICE_NO_HT_ABORT_REVIEW_VI.md). Original root49entries/nested31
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
[Single command and physical actions](M10_VOICE_NO_HT_OPERATOR_VI.md). Glue reuses current host helper,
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
[Focused proposal, host rollback and VM-OFF comparison](M10_VOICE_NO_HT_PROPOSAL_VI.md). Verified retained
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
[Offline packet/counter/source review](M10_VOICE_VM_OFF_BOUNDARY_REVIEW_VI.md). Raw31file inventory rehashed PASS;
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
[Single operator command and limits](M10_VOICE_VM_OFF_BOUNDARY_ONCE_VI.md).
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
[Three-session/source comparison](M10_VOICE_POST_HAND_FINAL_REVIEW_VI.md).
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
[Focused review and one normal-app procedure](M10_HAND_FINAL_POWERED_REVIEW_VI.md).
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
[Closeout](M10_HAND_FINAL_VM_OFF_CLOSEOUT_VI.md): initial tick969350/final1618490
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
[One-terminal powered procedure](M10_HAND_FINAL_POWERED_FUNCTIONAL_VI.md): HAND4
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
[Current commands and acceptance](M10_HAND_FINAL_ACCEPTED_VM_OFF_VI.md): default idle/listen now use a separate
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
[One STM-only command](M10_HAND_FINAL_STM32_ONLY_VI.md): close debugger/replugonlyST-LinkUSB, keep targetlogic
power fromBridge and no extra targetpower. CLI-STLink-only enumeration/uniqueSN
before UID, then unchangedHOTPLUG4MHz/exactUID/appwrite/full39316B byte/SHA readback.
No index/SNbypass, no ESP APIs or repeatedBridgeMD5/readback. Handfullidentity and
approvedBridgeMD5+partialreadback accepted; still no fullBridgeSHAreadback claim.
6focused host/mock tests PASS. Source06/ABORT20files preserved; no Codexhardware,
firmwareedit/build/commit/push. VMoff; actualsession07 notrun.

**21December — Stop Bridge bulk-read campaign; independent deviceMD5 acceptance PROPOSED/pending approval.**
Source05 retains393216exactreadbytes;423664unread/next0x70000; originaltransportABORT
preserved. LocalcandidateSHA9885f881… andMD5 7aa443c4158b568cdeb03ef360ccc419 checked.
[ROM-only MD5 +explicit approval before STM32](M10_HAND_FINAL_MD5_ACCEPTANCE_PROPOSAL_VI.md): opcode13,address10000,size816880,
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
[One manual resume command](M10_HAND_FINAL_BRIDGE_RESUME_VI.md). No reread of five verifiedhardware regions;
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
[One manual readback-only Bridge→STM command](M10_HAND_FINAL_BRIDGE_READBACK_VI.md).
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
Current command and button timing: [runbook](M10_HAND_FINAL_CONTINUATION_VI.md).

**21December — Bridge continuation01 ABORT before ROM sync; fresh continuation02 PREPARED.**
Actualreceipt ROM_CONNECT_ONCE/write_may_have_occurredfalse/noMAC/stub/erase/write;
Bridgeby-path0:2 resolvedttyUSB0/fuser1. STM32 onlypreflight, no programming.
Original14files/ABORT retained; HandsectoridentityPASS unchanged/no newHandIO.
[Shortest session02 command +optional manualBOOT/EN](M10_HAND_FINAL_CONTINUATION_VI.md).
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
[One continuation command +existing VM-OFF calibration/persistence](M10_HAND_FINAL_CONTINUATION_VI.md).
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
notprogrammed. [Current single-command partial recovery](M10_HAND_FINAL_SECTOR_RECOVERY_VI.md).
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
[One current-cable ROM/no-compress recovery command](M10_HAND_FINAL_ROM_RECOVERY_VI.md):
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
[Hand-only19200 recovery, then Bridge/STM without reflashing Hand](M10_HAND_FINAL_RECOVERY_VI.md).
Same780592/56f487f3… candidate; freshROM/MAC, app-only write, fullbyte/SHAreadback,
boot/partition/NVS kept. Bootloader-only25s/1200s transfer budgets, no runtime deadline
change. Continuation requires retained actual Hand identity before Bridge/STM IO.
7focused host/mock tests PASS including installed SDK/API configs, actual serial
adapter settings using fakes, failure/no-retry/provenance and assembled continuation.
No Codex hardware, firmware edit/build/reset/readback/commit/push. Existing checkpoints,
archives and all ABORT evidence retained. Powered remains blocked pendingVMOFF+approval.
Earlier preparation/not-deployed descriptions below are historical where superseded.

**21December — final HAND deployment preparation READY FOR REVIEW, execution NOT approved/not run.**
[App-only combined command and numbered VM-OFF procedure](M10_HAND_FINAL_HW_RUNBOOK_VI.md).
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
