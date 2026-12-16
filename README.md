# Graduation Thesis — STM32F407 Wheelchair Model

## Project

Thiết kế mô hình xe lăn điều khiển bằng cử chỉ tay và
giọng nói trên STM32F407, tích hợp giám sát và xử lý lỗi.

## Hardware

- STM32F407VET6: central controller, motion authority cuối cùng.
- ESP32 Hand ↔ ESP-NOW ↔ ESP32 Bridge ↔ UART ↔ STM32; PC Voice qua Wi-Fi/UDP.
- Hai GA12-N20 có encoder, TB6612FNG, TIM4 dual PWM, TIM2 encoder A/TIM3 encoder B.
- Passive caster/support wheel, giám sát vật cản trước/sau trong kiến trúc đích.

Thiết kế hiện hành04/12/2026 sử dụng hai encoder dẫn động cho điều khiển tốc độ,
ước lượng chuyển động và Motion Fault Monitor. Bỏ bánh đo độc lập, AS5600 và
nhánh I2C/phụ kiện riêng; giữ I2C cho IMU/cảm biến khác. Wheel odometry không là
phép đo thân xe độc lập hoặc independent wheel-slip detection.

Giữ Grant/Epoch, Command Manager, Safety FSM, STOP priority, timeout, safe boot,
motor inhibition và HAND/VOICE exclusive mode. Voice giữ English only, tiến/lùi
continuous, không tham số mét, quay theo góc mặc định90°, xác nhận chuyển động
trong10s; STOP ngay không xác nhận. Không thay đổi module/protocol Voice hiện có.

## Firmware

- firmware/stm32_controller
- firmware/esp32_hand
- firmware/esp32_bridge

## Current Status

17December2026: verified PC Voice indoor V3 is merged into local develop at
`5757e4af644f5f14102efea3b86b8dbd51677005`; no push or main merge. Forward, Backward, Left, Right and active
spoken STOP have accepted functional evidence on a secured unloaded-wheel fixture.
Raw campaign ABORT/FAIL, recognition/startup and communication limitations remain.
Ground motion, physical90-degree accuracy and full system safety are not accepted.
See [Voice scope](docs/testing/M9_2_VOICE_INTEGRATION_SUMMARY.md),
[merge closeout](docs/testing/M9_2_VOICE_DEVELOP_MERGE_CLOSEOUT.md),
[M10 plan](docs/testing/M10_COMPLETION_PLAN.md) and
[archive policy](docs/testing/M9_2_VOICE_GIT_ARCHIVE.md). Earlier milestone entries
below retain their historical scope. The frozen tools/voice README also contains
historical mock-only instructions; current device scope is the linked summary.


M6.4B hoàn thành với **CONDITIONAL HARDWARE PASS — VM-OFF Dual Motor Commands +
Independent Simulated Quadrature Encoders**, commit
`fc871e9711a0fcc9b247953cded885fa5541fed0`.
M6.4C **Conditional Hardware PASS**07/12: powered dual bench và real encoder
feedback theo các phase; A-only trước khi B nối TIM3, sáu tổ hợp sau dùng cả hai
encoder. Không phải active-motion STOP hoặc full chassis acceptance. Next planned:
M7.1 Encoder Calibration & Speed Estimation; không triển khai trong checkpoint.
M7.1 **Conditional Hardware PASS**, audit08/12/2026: M7.1A retained, M7.1B host/build,
C-A stationary VM-OFF PASS;12 trial C-B từng motor, active STOP/coasting và final
stationary được kiểm chứng offline từ evidence.1474 originals/85 snapshots được
bảo toàn,28 suites normal/sanitized và17 builds PASS;17 ảnh loadable cũ và4 ELF đã
kiểm thử giữ nguyên. CPR1400/43mm vẫn nominal; chưa độc lập xác minh RPM, power/
latency, PI hoặc ground motion. Trial bị loại/VM-off mâu thuẫn, initialization và
post-termination count reversals chưa rõ nguyên nhân được giữ trong report.
M7.2A **CODE/HOST VERIFIED**: accepted pure C PI core,29 suites PASS ở checkpoint
core-only;17 ảnh cũ giữ nguyên. Core giữ nguyên trong integration M7.2B bên dưới.
M7.2B **CODE/HOST/BUILD VERIFIED**: dedicated VM-OFF/powered dual PI bench,
bounded authority/global shutdown,536-byte frozen ABI and40928-byte recorder.
30 suites normal/sanitized and19 builds PASS; all17 old loadable images/four tested
ELFs preserved. No powered PI test or gain tuning in B.
M7.2C-A **VM-OFF Hardware PASS**:offline audit of user-operated STM32 logic;
722 originals,36 coherent frozen frames,7 unique traces/522 records,full PI
arithmetic and active STOP verified. VM0 compare/applied/STBY command remain0;
operator static GPIO checks reported acceptable without numerical/waveform data.
M7.2A/B remain intentionally uncommitted;this audit makes no hardware/SWD/flash,
firmware change,stage,commit or push. C-A gate preceded the separately acquired C-B evidence below;it did not authorize
simultaneous powered operation. At that C-A checkpoint, powered dual PI had not been verified; later C-C evidence follows.
M7.2C-B **Conditional Hardware PASS — single-motor closed-loop PI,unloaded bench**:
44 snapshots/7 unique traces1054records,full865-update PI arithmetic and four100-sample
tracking windows verified.100ms trial remains partial(no visible rotation);later
rotation/active STOP/final stationary observed. Kp4/Ki10 retained provisionally,not
loaded/global tuning. C-B source-review gate preceded C-C acquisitions below.827 originals incl auxiliary preserved;no hardware/firmware/
Git mutation in audit. Git hygiene classifies831 entry changes,797 official records;
no delete/clean/revert/ignore changes.338 new RAM evidence bins require approved
checkpoint inclusion handling because existing root `*.bin` ignores them.
M7.2C-C **Conditional Hardware PASS — dual unloaded PI with known intermittent
startup limitation**:8 C-C trials/754 records,1052 exact PI updates,dual tracking
and active STOP audited. **Gen9 startup FAIL retained**,faults0/no-motion coverage
gap;successful retries do not resolve reliability. Gen12 B672 tail→670 later
snapshot remains unexplained outside tail. Ground motion requires startup
mitigation,no-motion/mismatch detection,global shutdown/rearm and source/loaded
assessment;not implemented here.
M7.2D hoàn tất: **M7.2 — Conditional Hardware PASS (Closed-Loop PI Speed Control,
Single and Dual Motor, Unloaded Bench)**. 30 suites normal/ASan/UBSan PASS; PI có
float-cast-overflow. Cả 19 profile build 0 lỗi/0 warning; 17 ảnh cũ và 2 ảnh M7.2
khớp baseline loadable. 72 ELF/BIN được bảo toàn trước rebuild cách ly; không ghi
đè artifact đã thử. 22 trial/2330 records/121 frozen frames được kiểm tra offline.
**Checkpoint pending commit**, dừng tại staged review. 668 RAM BIN chính thức có
ngoại lệ ignore theo đúng từng đường dẫn; IDE và build tổng quát không stage.
Gen9 và chênh lệch muộn Gen12 vẫn mở; chưa xác nhận startup reliability, tải,
chạy trên mặt đất hoặc production integration. Không triển khai M7.3/M7.4.



- [Project status và checkpoint](PROJECT_STATUS.md).
- [Kiến trúc hiện hành](docs/architecture/SYSTEM_ARCHITECTURE.md).
- [Design decisions / superseded scope](docs/architecture/DESIGN_DECISIONS.md).
- [Roadmap M6.4C–M10](docs/architecture/IMPLEMENTATION_ROADMAP.md).
- [Hardware, BOM và purchase list](docs/hardware/CURRENT_HARDWARE_BOM.md).
- [M7.1A calibration bench](docs/testing/M7_1A_ENCODER_CALIBRATION_BENCH.md).
- [M7.1B dual-wheel speed estimation](docs/testing/M7_1B_DUAL_WHEEL_SPEED_ESTIMATION.md).
- [M7.1C-B powered speed bench /C-A evidence](docs/testing/M7_1C_B_POWERED_WHEEL_SPEED_BENCH.md).
- [M7.1 final audit/checkpoint](docs/testing/M7_1_FINAL_AUDIT.md).
- [M7.2A PI controller core](docs/testing/M7_2A_PI_CONTROLLER_CORE.md).
- [M7.2B isolated PI bench](docs/testing/M7_2B_PI_BENCH.md).
- [Prepared hardware runbook](docs/testing/M7_2B_PI_HARDWARE_RUNBOOK.md).
- [M7.2C-A VM-OFF hardware evidence audit](docs/testing/M7_2C_A_VM_OFF_HARDWARE_VERIFICATION.md).
- [M7.2C-B powered single-motor audit](docs/testing/M7_2C_B_POWERED_SINGLE_MOTOR_VERIFICATION.md).
- [M7.2C-C dual PI/startup-limitation audit](docs/testing/M7_2C_C_POWERED_DUAL_MOTOR_VERIFICATION.md).
- [M7.2D final validation/staged checkpoint](docs/testing/M7_2D_FINAL_VALIDATION.md).
- [M7.2 Git hygiene/checkpoint inclusion](docs/testing/M7_2_GIT_HYGIENE_AUDIT.md).
- [M6.4C checkpoint/evidence](docs/testing/M6_4C_DUAL_MOTOR_ENCODER_POWERED.md).
- [M6.4C dated progress](docs/testing/M6_4C_POWERED_DUAL_PROGRESS.md).
- [Requirements comparison](docs/testing/REVIEW_CHANGELOG.md#current-design-traceability).

Tài liệu Task01 và báo cáo M6 cũ giữ làm lịch sử. Các tham chiếu bánh đo/AS5600
trong đó đã superseded đối với triển khai hiện hành; yêu cầu gốc/evidence giữ nguyên.

## Development Tools

- Ubuntu Linux
- STM32CubeIDE
- ESP-IDF
- VS Code + Codex
- Git
