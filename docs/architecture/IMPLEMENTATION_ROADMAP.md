# Roadmap triển khai hiện hành

08/12/2026 · [quyết định thiết kế](DESIGN_DECISIONS.md) ·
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
initialization observations retained. **Next implementation M7.2 Dual Motor PI**;
no PI, simultaneous loaded-wheel operation or ground-motion acceptance here.

Chiến lược: chức năng chính → tích hợp phần cứng → kiểm thử có evidence → sửa lỗi
chức năng/an toàn → tối ưu khi mô hình ổn định. Có thể chuẩn bị các module độc
lập bằng host simulation khi thiếu phần cứng; không coi đó là hardware acceptance.

| Mốc | Đầu ra chính | Điều kiện trước khi kết thúc mốc |
|---|---|---|
| M6.4C | Powered dual motor + real encoders — Conditional Hardware PASS | Tám tổ hợp qua nhiều phase, sáu phase commands cuối có real dual encoders; terminal STOP, limits/evidence trong checkpoint |
| M7.1 | Conditional Hardware PASS — encoder calibration/speed bench |12 individual C-B trials, STOP/coasting/final stationary; nominal CPR, external accuracy and power/latency limits retained |
| M7.2 | Dual PI speed control | Tuning từng bánh, saturation/anti-windup, STOP/fault/reversal có kiểm thử |
| M7.3 | Differential drive & wheel odometry | Kích thước thực, mapping trái/phải, continuous translation/quay90° và sai số đo ngoài |
| M7.4 | Motion Fault Monitor | Grace/persistence/threshold thực nghiệm, fault→Safety/inhibit và recovery có kiểm thử |
| M8 | Obstacle monitoring trước/sau | Dữ liệu hợp lệ/timeout, vùng phủ/ngưỡng/quãng dừng có evidence |
| M9 | Full system integration | Hand/Voice/Bridge/STM32 và mọi guard điều khiển hoạt động cùng nhau |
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

Hai vòng độc lập, mỗi bánh có speed reference và PI state riêng. Cần PWM
saturation, anti-windup, reset integral khi STOP/fault, đổi chiều có kiểm soát,
inhibit khi dữ liệu không hợp lệ và không tự phục hồi chuyển động sau fault.
Tuning bằng thực nghiệm từng bánh rồi kiểm đồng thời. Không coi gain chưa đo là
tham số cuối. Đầu ra: reference/measured speed/PWM và dữ liệu đáp ứng theo thời gian.

## M7.3 — Differential Drive & Wheel Odometry

Motion Controller đổi FORWARD/BACKWARD/LEFT/RIGHT/STOP thành hai wheel references,
hỗ trợ continuous translation và angle-based turning. Đo đường kính từng bánh
và khoảng cách tâm hai bánh; ước lượng quãng đường và yaw từ displacement hai
bánh. Thực hiện, đo ngoài và hiệu chuẩn quay90°; lưu sai số/repeatability.

Wheel odometry là **ước lượng từ bánh dẫn động**, không đo chuyển động thân xe
độc lập. Wheel slip, sai số đường kính/track width, backlash, biến dạng bánh và
sai số tích lũy giới hạn kết quả. Passive caster chỉ đỡ/hỗ trợ chuyển động.

## M7.4 — Motion Fault Monitor

Module dự kiến `motion_monitor.c/h`, cấu trúc cuối theo module boundary trong repo.
Input: commanded/measured wheel speed, signed delta, applied PWM, motion state,
encoder validity, elapsed time và fault state. Báo vào **Safety FSM hiện có**.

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

## M8 — Obstacle Monitoring

Giám sát trước/sau, kiểm dữ liệu và tuổi mẫu, timeout/invalid, vùng phủ và ngưỡng
theo thực nghiệm/quãng dừng. Tích hợp motion state và Safety FSM; thử dừng và
recovery với vật cản. Chưa chốt model/pin/bus khi inventory và điện chưa đủ dữ liệu.

## M9 — Full System Integration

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
