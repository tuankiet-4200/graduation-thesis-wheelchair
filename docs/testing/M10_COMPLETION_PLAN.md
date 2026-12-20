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
