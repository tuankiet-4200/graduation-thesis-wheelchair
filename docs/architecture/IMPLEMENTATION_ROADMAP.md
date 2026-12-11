# Active implementation roadmap — ICR, 11/12/2026

Operator approved Option B / Integrated Control Runtime. `develop` is the active
integration branch; `feature/demo-runtime` preserves Grant/Epoch M9 at
`277d4c2808ea805b6dc410d36273b3fb15e14f79`. No further M2-D1 work/flash.
Reduce communication/command/runtime coupling and complete the thesis model:
**Demo-first, Optimize-later.** Historical milestone definitions below are retained.

| Internal stage | Scope / current verification |
|---|---|
| B1 Communication & Safety | **Conditional Hardware PASS — Core Hand Control (VM-OFF)**; original FAIL/BLOCKED and limitations retained in separate decision record |
| B2 Hand Motor Integration | **Next: SOFTWARE-ONLY** Motion adapter/PI/Encoder/Motor; operator-led VM-OFF must cover missing active Bridge/STM32 reset safety before powered testing; MOTOR-STARTUP-01 OPEN |
| B3 Voice Integration | Existing PC/Whisper, English, Wi-Fi/UDP,10s confirmation, exclusive HAND/VOICE, STOP/timeout |
| B4 Obstacle & System Integration | Real VL53L0X acquisition, preserved M8 cores, faults, integrated model |
| B5 Final Demo & Closeout | Functional demonstration, measured experiments/evidence, technical documentation and thesis |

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
