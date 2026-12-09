> **08/12/2026 — cập nhật M7.3B+C:** M7.3A review đã APPROVED. B+C đã triển khai
> portable C, CODE/HOST VERIFIED và standalone Cortex-M4F compile; chờ review.
> §1–12 bên dưới giữ nguyên narrative/sketch tại audit A; nhãn pending/proposed
> ở phần đó là lịch sử. **§13** ghi quyết định/API thực tế và thay thế các sketch
> tương ứng. M7.3D/hardware vẫn chưa bắt đầu; không có ground-motion authorization.

# M7.3A — Differential Drive, Odometry và Motion Controller Design Audit

08/12/2026 · **DESIGN PROPOSAL — chờ review**, không phải implementation hoặc
hardware acceptance. Branch `feature/demo-runtime`; baseline
`9294c9953d1175d6d5cd53c6bac09caa99a1455a`.
M7.2 đã CLOSED: **Conditional Hardware PASS (Closed-Loop PI Speed Control,
Single and Dual Motor, Unloaded Bench)**. Phần review-gate trước commit trong
archive M7.2 giữ nguyên lịch sử. Audit này không thay firmware/configuration,
không build/flash/SWD/motor command, không stage/commit/push.

## 1. Phạm vi và căn cứ

Phạm vi hiện hành: tiến/lùi continuous, quay trái/phải tại chỗ mặc định 90°,
STOP ngay, odometry từ hai encoder dẫn động; STM32 giữ authority cuối cùng.
Gesture/Voice/production integration để sau. Passive caster không đo chuyển động;
không khôi phục bánh đo độc lập, AS5600 hoặc Voice theo khoảng cách mét.

Nguồn: [status](../../PROJECT_STATUS.md), [current design decision](../architecture/DESIGN_DECISIONS.md),
[current architecture](../architecture/SYSTEM_ARCHITECTURE.md),
[roadmap](../architecture/IMPLEMENTATION_ROADMAP.md),
[M7.2 final validation](../testing/M7_2D_FINAL_VALIDATION.md),
[M7.2C-C evidence/limitations](../testing/M7_2C_C_POWERED_DUAL_MOTOR_VERIFICATION.md).
[Traceability](../testing/REVIEW_CHANGELOG.md#current-design-traceability) phân biệt
thiết kế hiện hành với Phiếu gốc: tiếng Việt/sáu khoảng cách/bánh đo độc lập là
nội dung yêu cầu lịch sử, không được coi là đã đáp ứng bởi thay đổi thiết kế này.
Không mở/đọc lại Phiếu ngoài repo; không sửa yêu cầu gốc hoặc tuyên bố GVHD đã duyệt.
AGENTS §10 còn mô tả chưa tích hợp motor; theo thứ tự source-of-truth, kết quả
người dùng/M7.2 mới hơn được dùng trong đúng phạm vi conditional unloaded bench.

## 2. Audit các module và ranh giới tái sử dụng

Các đường dẫn dưới đây tính từ `firmware/`, trừ khi ghi khác.

| Thành phần đã đọc | Interface/đặc tính hiện có | Tái sử dụng và khoảng trống |
|---|---|---|
| `stm32_controller/M6EncoderBench/{Inc,Src}/encoder_count.*` | `encoder_count_reset/sample`; modulo 16/32 bit → delta `int32_t`, position `int64_t`; half-range/overflow latch | Giữ nguyên bộ giải wrap; không giải raw CNT lại trong odometry |
| `M6EncoderBench/stm32_encoder.*`, `M6DualBench/dual_hw.*` | TIM2 A 32 bit, TIM3 B 16 bit; polling, main owner | Giữ acquisition 10 ms; paired sample có validity, timestamp, generation |
| `EncoderSpeed/encoder_speed.*`, `wheel_speed.*` | Cumulative count + timestamp; cửa sổ 100 ms, actual dt, validity/freshness/age; `wheel_speed_defaults()` A−1/B+1 | Giữ thuật toán. `result.delta_counts` là delta trên cửa sổ chồng lắp, **không cộng nó vào odometry** |
| `SpeedControl/pi_speed.*` | Hai context độc lập; normalized signed RPM → signed duty; enable/stop/reset, direction lock, anti-windup; caller kiểm age/dt | Giữ Kp=4/Ki=10, cap=200; không dùng PI làm authority hoặc turn controller |
| `M7PIBench/pi_bench.*` | Supervisor DISABLED/ARMED/RUNNING/FAULT; lease 5000 ms, run ≤4000 ms, PI 20 ms/gap ≤50 ms; STOP ưu tiên; frozen/trace ABI | Tái sử dụng pattern/semantics, không sao chép toàn supervisor; không gọi `pi_bench_step()` từ motion controller |
| `M7PIBench/Src/pi_driver.c` | `pi_driver_arm/apply/off`; fixed directions khi bắt đầu, paired CCR preload/UDIS/UG, shared STBY; accepts normalized right/left duty | Logic phù hợp, nhưng API gắn `pi_bench_t` và `M72_ALLOW_VM`; cần bước tách adapter nhỏ có review tại D |
| `M6DualBench/dual_hw.*` | `dual_motor_init/enable/disable`, `dual_hw_force_safe`; electrical run một lần | Giữ safe init/off. `dual_motor_run()` từ chối khi running nên không thay adapter cập nhật duty của PI |
| `M6Bench/tb6612_motor.*` | Single-channel API, electrical direction; STOP/disable disarm | Không dùng single-channel driver để điều khiển dual có shared STBY |
| `common/protocol/protocol.h` | `PROTO_FORWARD/REVERSE/LEFT/RIGHT/STOP`; REPORT không có góc, tốc độ, distance, motion transaction ID | Map tường minh sau khi được phép; không cast enum hoặc thêm wire field trong M7.3 |
| `common/control/{grant_engine,command_manager,safety_fsm}.*` | Grant 20 ms/TTL 80 ms; token/epoch/order; Safety link timeout 200 ms; STOP restrictive; atomic prepare/validate/publish/finish | Giữ nguyên. Chỉ future adapter sau commit mới cấp local motion permit; TTL token không thay thế active safety decision |
| `common/control/mock_motor.*` | Unit logical ±1; LEFT hiện chỉ right=+1, RIGHT chỉ left=+1 | **Không phải pivot mapping** và không phải RPM/duty; không dùng mock setpoint làm lệnh bánh thật |
| `Core/{stm32_app,demo_runtime,runtime_profile,grant_link}.*` | `stm32_app_init()` gọi `sf_inhibit_output`; inhibit one-way, tồn tại qua reset; `Demo_Comm` vẫn mock/inhibited | Không có production real-motor backend để cắm trực tiếp. Không đọc diagnostic globals làm authority, không xóa inhibit trong M7.3 |

Source tham chiếu trực tiếp:
[encoder counter](../../firmware/stm32_controller/M6EncoderBench/Inc/encoder_count.h),
[speed](../../firmware/stm32_controller/EncoderSpeed/Inc/encoder_speed.h),
[PI core](../../firmware/stm32_controller/SpeedControl/Inc/pi_speed.h),
[PI supervisor](../../firmware/stm32_controller/M7PIBench/Src/pi_bench.c),
[paired output](../../firmware/stm32_controller/M7PIBench/Src/pi_driver.c),
[Safety API](../../firmware/common/control/safety_fsm.h),
[production app](../../firmware/stm32_controller/Core/Src/stm32_app.c),
[CubeMX config](../../firmware/stm32_controller/STM32_GPIO_Register.ioc).

### Resource/build audit — không cấp pin hoặc peripheral mới

| Resource hiện có | Cấu hình từ source/config đã đọc | Hệ quả cho M7.3 |
|---|---|---|
| MCU/framework | STM32F407VET6, LQFP100; STM32 HAL/C; `.ioc` CubeMX 6.18.1, package FW_F4 V1.28.3 | Không đổi MCU/framework hoặc regenerate CubeMX |
| TIM2 encoder A | PA0/PA1 AF1, TI12 x4, PSC0, ARR=UINT32_MAX, non-inverted rising inputs, filter0, GPIO_PULLUP | Reuse; không đổi filter/pull khi chưa có electrical review |
| TIM3 encoder B | PA6/PA7 AF2, TI12 x4, PSC0, ARR=UINT16_MAX, filter0, GPIO_PULLUP | Reuse; đặc biệt giữ 16-bit wrap tests |
| TIM4 PWM A/B | PD12/PD13 AF2 CH1/CH2, PSC0/ARR799; bench APB1 timer 16 MHz | 16 MHz/(1×800)=20 kHz; cap200 permille → CCR≤160; giữ paired update |
| Driver GPIO | PD0/PD1 AIN1/2, PD3/PD4 BIN1/2, PD2 shared STBY + external10kΩ pull-down | Không tái dùng cho trigger/encoder; shared shutdown cả hai |
| Debug/communication | PA13/PA14 SWD; PA2/PA3 USART2 và IRQ có sẵn trong production | Giữ nguyên; local bench không giả làm UART/Grant source |
| Clock/timebase | SYSCLK/AHB/APB1/APB2 HSI16MHz, SysTick HAL-ms; PLL outputs không phải selected SYSCLK | Không suy CPU chạy96MHz từ PLL config; không đổi clock/interrupt priorities |
| RNG/future sensors | RNG trong production, future IMU/obstacle resources theo roadmap | Không lấy RNG readiness hoặc pin còn trống làm quyền motion; không thêm I2C/AS5600 branch |

`.ioc` hiện giữ production USART2/SWD/RNG; TIM2/3/4 được init trong isolated HAL
bench modules, không xuất hiện như CubeMX timer assignments. `.cproject` có 19
profiles; hai M72 sourceEntries loại production main/runtime/UART/Safety adapters,
include M6 counter/HAL, dual hardware, EncoderSpeed, SpeedControl và M7PIBench.
M7.3 core không đòi timer/GPIO/IRQ mới, nên không tạo resource conflict mới trong
isolated bench. Production integration vẫn cần scheduling/ownership review riêng;
không ghép hai owner cùng TIM4 hoặc hai polling owners cùng encoder. Pin function
và previous bench evidence không suy ra header index/onboard loading mới; audit
không đo lại header hoặc điện áp. Không dùng nút USER chưa có verified mapping.

### Những incompatibility cần giải quyết có chủ đích

1. Speed hiện đổi dấu trong `encoder_speed_update`, không xuất normalized cumulative
   position. Cần một boundary chung cho speed và odometry (§3); không đổi dấu lần hai.
2. M7.2 `targets()` chỉ RIGHT/LEFT/BOTH forward/backward, không cấp hai reference
   trái dấu cho pivot. Không giả định BOTH_BACKWARD nghĩa là quay.
3. `pi_driver_*` phụ thuộc context/profile M7.2. Khuyến nghị D tách phần output
   nhỏ thành adapter dùng chung, giữ thin wrappers/API M7.2 và kiểm regression.
   Không embed cả `pi_bench_t` chỉ để dùng ba field motor/direction/STBY; không
   chép thêm một motor driver. Đây là thay đổi tương lai phải review riêng.
   Nếu refactor làm M7.2 BIN đổi, giữ nguyên executable đã thử và không chuyển
   hardware PASS sang ELF mới; so sánh baseline, giải thích khác biệt, reverify khi cần.
4. Mock LEFT/RIGHT là one-wheel plumbing, khác pivot hai bánh. Wire hiện không có
   turn transaction/angle; semantics held-command/completion cần future adapter,
   không sửa Grant/Epoch hoặc protocol ở audit này.

## 3. Quy ước phần cứng, đơn vị và dấu

| Tham số | Baseline | Mức xác nhận |
|---|---|---|
| A / RIGHT; B / LEFT | A bên phải, B bên trái | Mapping lắp khung đã được ghi nhận M7.1; chưa chứng minh chassis ground motion |
| Encoder normalization | A−1; B+1 | Baseline được chấp nhận; không tự hiệu chuẩn lại trong run |
| CPR mỗi bánh | 1400 counts/vòng bánh, quadrature x4 | Nominal, được visual count corroboration; chưa precision calibration |
| Đường kính mỗi bánh | 0.043 m | Nominal hiện hành; không thay bằng số 44 mm ở supplier cũ |
| Track `b` | Khoảng cách tâm tiếp xúc hai bánh dẫn động, m | **CHƯA ĐO**; không có default giả |
| Acquisition / speed window / PI | 10 /100 /20 ms | Cấu hình; PI actual dt, maximum control gap 50 ms |
| Kp / Ki / target / cap | 4 /10 /30 RPM magnitude /200 permille | Accepted unloaded bench; không phải tuning cuối cho tải |

Trục thân xe: +x tiến, +y trái, +z lên; heading dương quay trái (CCW nhìn từ trên).
Normalized wheel position/RPM dương khi bánh đẩy xe tiến. Tên field dùng
`right_a`, `left_b` để không đảo thứ tự A/B của các ABI cũ.
Đơn vị: count số nguyên signed; m, s, rad, rad/s, RPM có tên field rõ;
timestamp ms `uint32_t`. Chỉ đổi 90° → π/2 rad tại motion-command boundary.

### Một normalization boundary duy nhất cho M7.3

Đề xuất helper portable `wheel_feedback_normalize` nhận cumulative positions,
delta, timestamp, sample_count và validity của acquisition A/B, xuất paired
**vehicle-normalized** samples. Right position = −raw A position, left = raw B
position; delta tương tự. Kiểm tra trước khi phủ định `INT64_MIN`/`INT32_MIN`;
không dùng abs/cast vượt miền hoặc nhân signed có thể overflow. Sai → invalid,
không kẹp về 0 rồi coi là stationary. Helper chỉ chấp nhận paired raw samples có
valid/error/fault flags hợp lệ; giữ nguyên sample identity/timestamp, không tạo
một timestamp mới để che mẫu cũ. Raw evidence vẫn lưu riêng.

Trong **profile M7.3 mới**, truyền các normalized samples này cho cả odometry
và existing `encoder_speed` với `direction_sign=+1` cho cả hai. Vì input đã
normalized, speed không đổi dấu nữa. CPR/diameter lấy cùng geometry config;
**không sửa** `wheel_speed_defaults()` hoặc M7.2, vốn vẫn nhận raw samples và dùng
A−1/B+1. Test riêng input convention cho mỗi profile; không trộn hai pipeline.

Output boundary là phép đổi ngược từ normalized duty sang điện, đúng một lần:
`electrical_A = −logical_right`, `electrical_B = logical_left`. Hiện `pi_driver_arm`
đã chọn PD0/PD1 theo quy tắc đó và `pi_driver_apply` nhận logical duty; caller
không phủ định right thêm trước `apply`. Đây là output mapping, không phải lần
normalization thứ hai của feedback.

| Intent | Normalized RIGHT / LEFT | Electrical A / B |
|---|---|---|
| FORWARD | + / + | REVERSE / FORWARD |
| BACKWARD | − / − | FORWARD / REVERSE |
| TURN_LEFT tại chỗ | + / − | REVERSE / REVERSE |
| TURN_RIGHT tại chỗ | − / + | FORWARD / FORWARD |
| STOP/disable | 0 /0, disarm | Shared STBY LOW, CCR1=CCR2=0 |

Bảng là mapping dẫn xuất theo baseline, không phải hardware PASS của chassis.

## 4. Kiến trúc và API đề xuất

```mermaid
flowchart TD
    C[Local bounded bench intent / future committed Safety intent] --> M[Motion Controller]
    M --> D[Differential Drive targets]
    D --> P[Existing two PI instances]
    P --> O[Shared paired PWM adapter / TB6612]
    E[TIM2 A / TIM3 B + encoder_count] --> N[Single wheel feedback normalization]
    N --> S[Existing speed estimator with sign +1]
    S --> P
    N --> W[Wheel Odometry]
    W --> M
    F[Future M7.4 monitor / Safety revoke] -->|restrict only| M
    M -->|STOP/fault first| O
```

Ba lớp chính: stateless kinematics; stateful measured odometry; motion supervisor.
Normalization là helper biên, không thay encoder counter hoặc speed estimator.
HAL, timer registers, mailbox/SWD, scheduling và frozen ABI ở bench adapter riêng.
Context caller-owned, single main-loop owner, không malloc/RTOS/ISR computation.
Motion core sở hữu state, request/run generation, references và deadlines; bench
adapter sở hữu encoder/speed instances, **hai existing PI contexts** và output
adapter. Core phát targets/permit, không tự ghi PI internals. Adapter nhận start
run-generation mới thì reset/enable PI đúng một lần, sau đó update actual dt;
bất kỳ PI/output error nào phải off và gọi motion_fault, không tự enable lại.

API sketch dưới đây là **đề xuất, chưa có file C/H**, không phải ABI/wire schema:

```c
/* MotionControl: common typed configuration, no hidden hardware defaults. */
typedef struct {
    double diameter_right_m, diameter_left_m, track_m;
    uint32_t cpr_right, cpr_left;
} dd_geometry_t;
typedef struct { float right_rpm, left_rpm; } dd_targets_t;

bool wheel_feedback_normalize(const encoder_speed_sample_t *raw_a,
                              const encoder_speed_sample_t *raw_b,
                              uint32_t acquisition_epoch,
                              wheel_feedback_t *normalized);
bool dd_from_twist(const dd_geometry_t *g, double v_mps, double omega_radps,
                   float max_rpm, dd_targets_t *out);
bool dd_demo_targets(const dd_geometry_t *g, motion_intent_t intent,
                     float nominal_rpm, dd_targets_t *out);

bool wheel_odometry_init(wheel_odometry_t *o, const dd_geometry_t *g);
bool wheel_odometry_reset(wheel_odometry_t *o,
                          const wheel_feedback_t *reference);
odom_result_t wheel_odometry_update(wheel_odometry_t *o,
                                    const wheel_feedback_t *sample,
                                    uint32_t now_ms);

bool motion_init(motion_t *m, const motion_config_t *config);
bool motion_arm(motion_t *m, const motion_inputs_t *in);
bool motion_start(motion_t *m, const motion_request_t *request,
                  const motion_inputs_t *in);
void motion_stop(motion_t *m, motion_reason_t why); /* restrictive, idempotent */
void motion_step(motion_t *m, const motion_inputs_t *in, motion_output_t *out);
void motion_fault(motion_t *m, motion_reason_t why);
bool motion_reset_fault(motion_t *m, const motion_inputs_t *in);
```

B/C sẽ định nghĩa đầy đủ context/result/reason và kiểm null/finite/state;
không public struct nào là permission bằng cách chỉ sửa field. Proposed inputs:
paired normalized positions + epoch/sample IDs/timestamps; current speed valid/
fresh/age; actual clock; local permit/generation/deadline; external fault/STOP.
Outputs: requested wheel targets, run state/reason, `drive_permit`, request ID,
run generation, turn reference/progress, odometry validity. Supervisor không tự gọi HAL.
Với external STOP/revoke, adapter gọi safe-off đồng bộ **trước** motion_stop và
PI cleanup; API pure C không thể tự bảo đảm physical output off. Với completion/
fault do motion_step phát hiện, adapter tiêu thụ off/permit=0 ngay trong cùng
iteration trước PI/apply, rồi `pi_speed_stop` cả hai. Không chỉ chờ PI tick hoặc
gửi target=0. Adapter kiểm STOP/revoke lần nữa trước apply.

Local request đầu chỉ mang intent, fresh request ID/binding và bounded duration;
target magnitude là config nominal 30 RPM, góc là hằng π/2 của TURN_90. Không có
writable gains/cap, raw HAL directions hoặc arbitrary angle trong mailbox đầu.
Permit/generation là input từ owner, không phải field người gọi có thể sửa để
bỏ qua kiểm tra authority. Exact bench ABI sẽ được review D, không định nghĩa ở A.

### Fixed demo intent hay general velocity?

Khuyến nghị controller chỉ nhận STOP/FORWARD/BACKWARD/TURN_LEFT_90/TURN_RIGHT_90
với một magnitude nominal 30 RPM; không expose arbitrary twist, arc, distance hay
variable-angle mailbox trong bản đầu. Tuy nhiên `dd_from_twist(v,omega)` chỉ là
hàm đại số nhỏ, dùng chung để tránh viết hai bộ công thức và thuận tiện tích hợp sau.
Không thêm outer PID, path planner hoặc tốc độ vượt scope M7.2.

Với geometry có hai đường kính khác nhau, chọn demo tangential speed
`v0 = min(π D_R n0/60, π D_L n0/60)`, `n0=30 RPM`.
FORWARD/BACKWARD dùng `(v,omega)=(±v0,0)`; pivot dùng `(0,±2 v0/b)`.
Như vậy hai bánh có cùng tốc độ tiếp tuyến; không mặc nhiên cùng RPM khi D khác.
D bằng nhau thì bảng dấu tương ứng ±30 RPM. Derived tốc độ không phải số đo thật.
Nonzero RPM trong initial powered bench vẫn phải nằm trong envelope 20..30 RPM
của M7.2; nếu geometry làm một target ra ngoài, reject trước arm, không nâng cap
hoặc kẹp riêng từng bánh. Zero chỉ dùng khi stop/inhibited.

## 5. Động học differential drive và giới hạn target

Với `b>0`, bán kính `r_i=D_i/2`:

```text
v_R = v + omega*b/2             v_L = v - omega*b/2
n_R = 60*v_R/(π*D_R)            n_L = 60*v_L/(π*D_L)
v   = (v_R+v_L)/2               omega = (v_R-v_L)/b
```

Kiểm D_R/D_L/b finite >0, CPR>0, input/limit finite, max_rpm>0; không chấp nhận
NaN/Inf, underflow scale=0, overflow intermediate/output. Config invalid giữ
odometry/control invalid và motor off; không lấp track bằng 0 hoặc số ước lượng.
`dd_from_twist` trả reject và output an toàn 0 khi bất kỳ `|n_i|>max_rpm`;
không silently clip riêng từng bánh vì đổi curvature. Demo helper chọn v0 trong
limit nên không cần saturation lặng. Nếu cần common-ratio scaling sau này phải
được định nghĩa và test riêng, chưa là scope controller đầu.

## 6. Odometry từ measured displacement

Input là hai cumulative positions đã normalized và còn continuity, không phải
commanded RPM, estimated RPM tích phân, hoặc window delta chồng lắp.
Sau baseline `N_R0,N_L0`:

```text
ΔN_R = N_R - previous_N_R       ΔN_L = N_L - previous_N_L
Δs_R = π*D_R*ΔN_R/CPR_R         Δs_L = π*D_L*ΔN_L/CPR_L
Δs   = (Δs_R+Δs_L)/2            Δtheta = (Δs_R-Δs_L)/b
S_signed += Δs                  S_path += abs(Δs)
wheel_path += (abs(Δs_R)+abs(Δs_L))/2
theta_unwrapped += Δtheta
```

`S_signed` là độ dời center tích lũy có dấu theo từng bước, không là x toàn cục.
`S_path` là center path length theo discrete samples; pivot lý tưởng bằng 0.
`wheel_path` vẫn tăng khi pivot, không nhầm thành quãng đường center đi được.
Giữ heading unwrapped cho relative turn; không lấy hiệu hai heading đã modulo
±π. Một wrapped heading nếu bổ sung chỉ phục vụ display.

Bản B đầu chỉ cần Δs từng bánh, Δs center, Δtheta và các cumulative scalar trên.
**Hoãn x/y** vì không cần cho bốn demo intent/90° và không có physical trajectory
validation. Có thể tính pose ngoài MCU từ trace; nếu thêm sau, dùng arc update
`h=Δtheta/2`, `d=Δs*sinc(h)`, `x+=d*cos(theta_old+h)`,
`y+=d*sin(theta_old+h)`; sinc(0)=1 bằng nhánh ổn định. Đây là mô hình no-slip,
không biến encoder thành measurement vị trí thân xe độc lập.

### Continuity, reset, freshness và số học

- Giữ `encoder_count` cho wrap CNT: A 32 bit, B 16 bit, travel giữa hai mẫu phải
  nhỏ hơn nửa modulus; đúng half-range bị reject. Không phát hiện được mọi hidden
  full wrap. Cumulative `int64_t` **không wrap**; overflow là invalid latched.
- Pair cùng acquisition cycle/timebase, timestamp và sample_count rõ cho mỗi bánh;
  không ghép right mới với left cũ. Dùng acquisition epoch đổi khi reset counters,
  re-init encoder hoặc đổi mapping/config. Không ước lượng delta qua đổi epoch.
- Trừ `int64_t` có range checks trước khi thực hiện; đổi delta nhỏ sang double
  sau phép trừ integer, không cast absolute count lớn sang float rồi trừ. Đọc
  multiword trên SWD phải qua frozen snapshot; volatile không tạo atomicity.
- Duplicate y hệt tuple(epoch, IDs, time, positions): no-op, không thêm distance
  hoặc làm feedback tươi hơn. Cùng ID/time nhưng count thay đổi: invalid. Kiểm
  thứ tự sequence modulo và clock unsigned, không dùng cast signed ngoài miền;
  khoảng thời gian hợp lệ <2^31 ms. Test cả HAL tick wrap và sample-count wrap.
- Warmup speed sau boot/reset làm controller chưa ready, không tự arm hoặc coi
  NaN là zero. Khi ARMED/RUNNING/STOPPING, mất validity/freshness là restrictive;
  không tự hồi phục run sau khi speed warmup lại.
- Sampling dự kiến 10 ms, acquisition maximum gap 100 ms như baseline; runtime
  drive dùng age ≤20 ms, PI gap ≤50 ms và sample mới như M7.2. Odometry update
  mỗi paired acquisition; không chờ cửa sổ speed 100 ms để xét turn completion.
- Gap/stale/invalid/epoch mismatch: giữ last-good totals để chẩn đoán nhưng đặt
  validity=0, không báo zero displacement là hợp lệ. Nếu đang chạy, off cả hai,
  latch fault; không tự nhận baseline mới rồi tiếp tục lượt quay cũ.
- Reset chỉ khi disabled, outputs off và stationary đã xác nhận theo policy.
  `wheel_odometry_reset` lấy fresh paired counts làm reference, zero các totals/
  heading và tạo odometry epoch mới; không reset timer/counter/speed history, không
  enable. Encoder reset riêng phải reset speed warmup/odometry và hủy motion.
  Turn start lưu heading/reference hiện tại, không reset odometry toàn cục.
- Tính candidate totals, kiểm finite/range rồi mới commit cả pair; lỗi một bánh
  không được cập nhật nửa pose. Nếu một increment khác 0 bị mất hoàn toàn ở
  cumulative addition do hết precision, báo numeric-range/precision invalid thay
  vì tiếp tục silently; không modulo cumulative heading đang làm turn reference.
  Latch numeric failure đến explicit reset.

### Precision và STM32F407

Chọn counts `int64_t`, scale/cumulative distance/heading `double` cho core ban đầu;
precompute πD/CPR và 1/b khi init. PI/speed vẫn float. Cách này tránh mất increment
nhỏ khi tổng count/heading lớn, không cần trig cho bản đầu; vẫn phải kiểm finite
và không tuyên bố double có độ chính xác vô hạn. Host dùng analytic/reference
calculations để định nghĩa tolerance số học, không dùng tolerance như accuracy vật lý.

`.cproject` M7.2 dùng `fpv4-sp-d16`/hard ABI, CMSIS F407 khai `__FPU_PRESENT=1`:
FPU single precision, double cần software support. Không tăng clock hoặc bật
fast-math để bù. D phải đo chi phí/code size/scheduling ở clock bench 16 MHz;
chưa có WCET cho module chưa viết. Nếu budget không đủ, review tối ưu scale/
precision có test, không làm yếu finite/STOP checks. Host/core B không bị chặn
bởi geometry thật: chỉ dùng fixture tổng hợp gắn nhãn rõ.

## 7. Motion state machine và lifecycle PI

| State | Outputs / hành vi | Chuyển tiếp |
|---|---|---|
| DISABLED | STBY LOW, CCR=0, PI disabled; quan sát feedback | Explicit ARM hợp lệ → ARMED_IDLE |
| ARMED_IDLE | Logical authorization, chưa driver enable; lease đang chạy | Fresh request hợp lệ + stationary → một motion state; expiry/STOP → DISABLED |
| FORWARD / BACKWARD | Hai PI với targets cố định | STOP/revoke/deadline/fault → off; không chuyển hướng trực tiếp |
| TURN_LEFT / TURN_RIGHT | Fixed signed targets, relative odometry goal | Reached encoder target → off/STOPPING; invalid/deadline → off/fault hoặc timeout |
| STOPPING | Đã off cả hai/PI stop; tiếp tục đo coasting | Stationary 200 ms → DISABLED, giữ terminal reason; invalid/settle timeout → FAULT |
| FAULT | Off cả hai; latched reason, không restart | Explicit reset với fault source hết + fresh stationary → DISABLED; phải ARM lại |

DISABLED là idle chưa được phép; không có queue tự chạy tiếp hoặc trạng thái
COMPLETED có thể tự restart. `reason` phân biệt STOP, encoder target reached,
timeout, authorization revoked, wrong wheel-response-at-end và bad feedback.

### Ưu tiên và re-arm

Mỗi main iteration: xử lý STOP/revoke/fatal trước công việc dài; acquire paired
feedback và update odometry; xét invalid/deadline/completion; chỉ sau đó mới tính
PI nếu đến 20 ms. Kiểm lại STOP, permit generation, deadlines và bound request
ngay trước **paired** apply. Không tính toán/logging/SWD copy trước safe-off của
restrictive event. Scheduling phải chứng minh response budget bằng test/đo sau,
không gọi immediate STOP là zero-latency mechanical stop.

Start: fresh stationary feedback, geometry valid, nonfaulted, explicit ARM và
fresh request ID → reset hai PI, enable đúng dấu cho cả lượt → set electrical
directions khi STBY LOW/CCR=0 → PI apply theo actual dt. Không enable lại mỗi tick.
STOP/completion/fault: driver off **trước**, `pi_speed_stop` cả hai, zero outputs,
clear active permit/run, giữ observation. Fault reset không enable.
Reversal/đổi intent trong run bị từ chối và disarm; cần STOP, stationary dwell,
fresh ARM và request mới. Không đảo cực để "sửa" overshoot.
Stationary theo baseline: speed valid/fresh, age ≤20 ms, cả hai RPM=0 và raw
acquisition delta=0 liên tục 200 ms. Đây là observed encoder stationarity,
không là physical interlock hoặc bằng chứng encoder chưa bị kẹt/mất tín hiệu.

Continuous nghĩa là **không có distance goal**. Trong bench, vẫn giữ hard run
limit ≤4000 ms và ARM lease 5000 ms; không tự renew bằng lệnh lặp. Production
continuous sau này tồn tại chỉ trong lúc Safety cấp permit sống, có revoke/timeout;
không dùng bench lease làm bằng chứng command từ network còn được phép.

### Quay 90° và coasting

Start lưu `theta_start`, odometry/acquisition epoch, count references, request ID,
`q=+1` trái hoặc `q=−1` phải, target `alpha=π/2`. Progress:
`p=q*(theta_unwrapped-theta_start)`, không dùng abs hoặc wrapped angle.

Tại paired sample hợp lệ đầu tiên có `p>=alpha`, **off cả hai ngay**; không chờ
đến vòng PI kế tiếp và không tiếp tục cấp điện để chờ bánh chậm. Sau safe-off,
kiểm dấu displacement từng bánh: `q*ds_R_total>0` và `−q*ds_L_total>0` là điều
kiện cần cho một pivot hợp lệ. Nếu một bánh không đi/đi sai, đánh dấu terminal
incomplete/fault, không báo completed pivot. Đây chỉ là sanity check lúc kết thúc,
không thay bounded startup/no-motion/mismatch monitor tương lai. Cả hai đã đi
đúng dấu vẫn chưa chứng minh đồng bộ, pivot tại một điểm hay startup reliability.

Theo dõi tiếp đến stationary, lưu crossing heading, peak progress, stopped heading,
center displacement và overshoot `q*(theta_stopped-theta_start)-alpha`. Không tự
reverse/retry hoặc trừ một "coast correction" chưa đo. Khi chưa đến target mà hết
run/lease, off và báo timeout, không completed. Settle-observation timeout phải
hữu hạn và được cấu hình/review trước D/E; trị số chưa chốt khi chưa có dữ liệu
coasting phù hợp. Trong thời gian đó outputs luôn off, không chờ blocking.

Lý tưởng với v_R=−v_L=v0: `t90=π*b/(4*v0)` và mỗi bánh đi `π*b/4`,
`counts90_i=CPR_i*b/(4*D_i)` (có thể không nguyên). Với nominal D=0.043/n=30,
`t90=15*b/(0.043*30)` giây; **b chưa đo nên chưa có duration/count goal thật**.
Run deadline độc lập với heading; kiểm feasibility trong envelope 4 s và 5 s
lease trước trial, có measured margin cho startup/coast. Không tự tăng deadline,
gain/duty khi Gen9 hoặc turn không hoàn thành. Một target crossing không chứng
minh chassis quay đúng 90°; unloaded bench chỉ xác nhận encoder-derived turn.

## 8. Ranh giới production authority, M7.4 và nguồn

M7.3D trước hết là **isolated local bench**, mặc định VM=0, không network authority.
Future production intent chỉ đến từ Safety decision đã atomic commit/finish và
còn hợp lệ tại thời điểm output; không lấy từ raw REPORT, speculative trial bank,
mock motor values, SWD status hoặc cached `SF_MOVING` diagnostic. Motion controller
chỉ thu hẹp quyền: không cấp Grant, không kéo dài authorization, không clear
Safety latch/inhibit. Không chạy HAL/PI trong atomic RX gate/ISR.

Future adapter phải phân biệt refresh cùng command với new motion transaction.
Grant seq mới mỗi REPORT **không** có nghĩa bắt đầu lại 90°. Held LEFT/RIGHT sau
completion không tự tạo lượt quay mới; cần release/neutral hoặc explicit new
transaction theo adapter đã review. REPORT hiện không có field này; không tự thêm
wire schema. Voice UDP v1 chỉ có `angle_deg=90`; gesture release/hold semantics
và handshake completion với Safety để tích hợp sau, không giải bằng sửa FSM ở A.

Future M7.4 nhận target/PI effort/applied command, measured counts/speed/age,
run phase/direction, elapsed startup/stop, terminal status. Trả restrictive inhibit/
fault reason để supervisor dừng cả hai; future production forward vào Safety FSM
qua integration được duyệt. Không invent fault bits vào `SF_FAULT_*` hiện có.
No-motion, persistent mismatch, wrong direction, unexpected motion cần grace/
persistence/threshold có dữ liệu thực; không so hai speed trực tiếp khi targets
khác nhau. Faults=0 không chứng minh wheel movement. Không implement M7.4 ở đây.

**Ground gate vẫn đóng**: Gen9 A intermittent startup FAIL, startup A/B lệch,
unknown root cause, missing bounded no-motion/mismatch protection, unloaded duty
margin nhỏ, unverified load/current/supply transients/thermal/source adequacy.
Gen12 B672→B670 ngoài trace tail vẫn chưa giải thích. Cần startup mitigation,
bounded detection, global shutdown, explicit recovery/re-arm và source/load review
trước powered ground motion. Wheel-only feedback không phát hiện chắc chắn slip,
wheel lifting hoặc motor quay mà thân xe không tiến.

Giữ source-protection gate/deviation M6.3C: battery có supplier-advertised overcharge,
overdischarge và short-circuit protection; discharge overcurrent threshold/current
capability/path adequacy chưa xác minh. Fuse/switch/capacitor đã reported installed
không thay dynamic electrical verification. Giữ physical power cut; không tuyên bố
có independent emergency-stop validation. Audit này không cho phép power-on thử.

## 9. Đo đạc operator cần cung cấp

Các bước dưới đây là prerequisites cho phase sau, không phải lệnh thực hiện ngay.

| Đại lượng | Phương pháp thực tế và record cần giữ | Dependency |
|---|---|---|
| Track b | VM off; khung đặt đúng cấu hình; đo khoảng cách ngang giữa tâm hai vệt tiếp xúc bánh dẫn động, không phải mép ngoài bánh/caster. Dùng thước vuông/ruler/caliper, lặp ở vài vị trí; ghi mm, ảnh điểm đặt thước, độ phân giải, min/max | B dùng fixture; D/E arm/turn cần measured value và uncertainty |
| D_R/D_L hoặc chu vi | VM off; caliper nhiều góc qua tâm tread đang dùng hoặc tape chu vi; ghi từng bánh, pressure/deformation/mounting và method. Đường kính lăn hiệu dụng dưới tải là bước hiệu chuẩn tương lai sau ground gate | Nominal 43 mm không thay actual measurement; không gọi static diameter là rolling calibration |
| CPR và dấu mỗi bánh | Mark bánh + fixed reference; nhiều vòng cả hai chiều, frozen counts trước/sau, số vòng thực, backlash/gearbox difficulty. Manual VM-off nếu làm được; powered method chỉ trong trial unloaded được duyệt riêng | 1400 vẫn nominal đến khi có dataset phù hợp |
| Lắp trái/phải/forward | Ảnh từ trước/trên có nhãn A/right, B/left và chiều tread tiến; đối chiếu signs từng bánh với counts trong controlled bench sau approval | Không đổi dây/pin hoặc auto-learn khi run |
| Source/load và startup/coast | Giữ power gate; future trace hai bánh cùng clock, startup count/RPM/effort, tail đến stationary, lý do trial. Current/sag/thermal cần dụng cụ/phương pháp thích hợp, không suy từ điện áp tĩnh | Bounded trial feasibility, settle timeout, M7.4 thresholds; không phải kết quả đã đo |
| Effective track/accuracy | Sau này external heading/trajectory reference và repeated controlled turns trong ground validation được duyệt; so physical heading với encoder estimate | Không thể calibration actual chassis yaw bằng wheels-lifted test; chưa được phép ground trial |

Không yêu cầu đo powered ground ở M7.3. Không điền b theo hình ảnh hoặc kích thước
mô hình 15–20 cm trong Phiếu. Giữ nominal/measured/calibrated provenance riêng.

## 10. Test matrix và tiêu chí chấp nhận đề xuất

Fixture **chỉ cho host**, không là số đo board: D_R=D_L=0.043 m,
CPR_R=CPR_L=1400, `b=4*D=0.172 m`. Định nghĩa `c=π*0.043 m`.
Numeric tolerance core-double ban đầu `1e-12 + 1e-9*abs(expected)` cho fixture nhỏ;
RPM float `1e-5 + 1e-6*abs(expected)` cho roundoff. Đây là tolerance kiểm phép
roundoff, không phải sai số physical 90°. Edge/stress dùng reference chính xác hơn
hoặc error budget theo số bước, không kéo tolerance tùy tiện để che lỗi.

| Test host dự kiến | Input / expected hoặc acceptance |
|---|---|
| Forward/backward targets | ±v0,omega=0 → RIGHT/LEFT cùng dấu; fixture cho ±30 RPM |
| Left/right pivot | v=0,omega=±2v0/b → RIGHT/LEFT ±30/∓30; test khác D với equal tangential speeds |
| Normalize đúng một lần | Raw A−1400/B+1400 → normalized +1400/+1400; speed sign+1 vẫn positive; driver mapping A electrical−/B+; không đổi dấu hai lần |
| Equal displacement | ΔN_R=ΔN_L=1400 → Δs=c, Δtheta=0; backward −1400 → −c |
| Opposite displacement | RIGHT+1400/LEFT−1400 → Δs=0, Δtheta=π/2; ngược lại −π/2 |
| Unequal displacement | RIGHT1400/LEFT700 → Δs=3c/4, Δtheta=π/8 |
| Reset/reference | Fresh baseline không tạo travel; reset totals/epoch, không reset raw timer/enable; active reset rejected ở supervisor |
| Relative angle | Start heading khác 0 và đi qua ±π display boundary; hoàn tất theo unwrapped relative heading |
| Completion/overshoot | Below goal tiếp tục; crossing/equal/above goal off cùng step; không re-energize; coasting vẫn cập nhật stopped error |
| Single-wheel không đi | RIGHT2800/LEFT0 có thể cho encoder heading π/2 nhưng không báo successful pivot; cả hai off, terminal incomplete/fault. Trước crossing vẫn chịu run deadline, không coi là M7.4 detection |
| STOP priority | STOP đồng thời start, PI due, goal crossing, mailbox change hoặc timeout: off trước apply; repeated STOP idempotent, reason/fault provenance giữ rõ |
| Direction reversal | Active forward→backward/pivot rejected/disarm; cần stationary dwell + new ARM/request; no implicit retry |
| Stale/invalid | Một bánh invalid, stale >20 ms khi drive, same sample reused hoặc gap/control overdue → global off; invalid odometry không làm completed turn |
| Duplicate/order/epoch | Exact duplicate no-op; conflicting sample invalid; source/odom epoch change hủy turn; tick/sample counter wrap hợp lệ không tạo delta giả |
| Timeout/authorization | Run/lease hết tại boundary tick → off; STOP vẫn ưu tiên; no automatic refresh từ request lặp; revoke không thể bị PI reapply |
| Geometry | b/D≤0, NaN/Inf, CPR=0, scale under/overflow → reject + safe outputs; b chưa đo không có default |
| Numeric | 16/32-bit wrap/half-range qua existing counter; int64 subtraction/negation/position overflow; long runs, cancellation, finite accumulation; no UB under sanitizers |
| Units/limit | Degree/radian và mm/m chuyển đúng boundary; out-of-range wheel RPM reject cả pair, không single-wheel clipping |
| Lifecycle/authority | Boot/reset/fault reset không arm; repeated held turn không restart; wrong generation/stale permission không apply; injected future monitor fault off cả hai |

B/C tạo `tests/differential_drive/`, `tests/wheel_odometry/`, `tests/motion_controller/`
(hoặc một Makefile core chung nếu giảm boilerplate nhưng giữ group results).
Theo C11/`-Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror`, normal và
ASan/UBSan + float-cast-overflow khi phù hợp. Reuse existing regression cho
encoder_count/encoder_speed/pi_speed/pi_bench/motor/safety; không invent PASS cho
module chưa viết. D thêm fake-HAL tests cho paired output, pin mapping và STOP.

### Tách các tầng verification

| Phase | Acceptance đo được | Không được suy ra |
|---|---|---|
| Host/core | Expected algebra/tuple validity/transition/output exactly theo matrix, numeric tolerance được khai báo; sanitizer sạch | Physical speed, position, stopping, supply hoặc trajectory accuracy |
| Future VM-OFF bench | Boot STBY LOW/CCR0, init/age/epoch, frozen snapshot consistency; simulated known quadrature → expected count/odom/state; local STOP/timeout giữ outputs off | Real motor/encoder dynamic hoặc chassis yaw |
| Future powered unloaded | Phải approval/source review riêng; bánh nâng khỏi mặt, bounded runs, real signs/counts/speed, target crossing/off/deadline/STOP/coasting được archive. Đo và báo estimated error/repeatability thay vì bịa threshold physical | Ground pivot 90°, straight-line accuracy hoặc startup reliability |
| Future ground | Chỉ sau ground gate/M7.4 và approval riêng; có external angle/distance reference, repeated trials, accuracy criteria được duyệt trước | Không nằm trong M7.3 hardware authorization |

Trace/snapshot mới cần version/ELF identity và freeze handshake riêng; không đổi
M7.2 ABI536/40928 hoặc decoder để diễn giải field mới. Ghi geometry/provenance,
raw+normalized counts, sample IDs/age, S/theta, request/permit, targets/PI/output,
termination và post-stop. Multiword status live không atomic. Recorder sizing,
stack/RAM và publication cost phải được đánh giá D; không tự nhân đôi recorder 41 kB.

## 11. Roadmap triển khai và file dự kiến

Tất cả file/phases dưới đây là **PROPOSED**, chưa được tạo firmware hay cấp quyền
implementation/hardware bởi tài liệu này.

| Phase | Đầu ra nhỏ nhất | Dependency/gate |
|---|---|---|
| M7.3A | Tài liệu này + status tối thiểu; source/resource/API audit | Dừng design review; B chỉ bắt đầu khi approved |
| M7.3B | `MotionControl/{Inc,Src}/{wheel_feedback,differential_drive,wheel_odometry}.*`, core host tests | Approve conventions/APIs; synthetic geometry cho host; chưa cần đo b để viết core |
| M7.3C | `MotionControl/{Inc,Src}/motion_controller.*`, pure state-machine tests, PI lifecycle contract | B đạt host; có thể làm cùng một host-only implementation task/PR với B nếu scope được duyệt; giữ test groups tách rõ |
| M7.3D | Proposed `M73_Motion_Logic_Bench` VM0; `M73MotionBench/{Inc/motion_bench.h,Src/motion_bench.c,Src/motion_main.c}`; shared paired-output adapter extraction và tests; SWD helper/ABI | Review coupling ở §2; no CubeMX regeneration/pin/clock changes; đo b/D trước arm; powered profile chỉ sau review riêng |
| M7.3E | VM-OFF trước; nếu được phép riêng, bounded powered **unloaded** evidence | Source/startup/STOP plan và freeze/ELF identity; không ground; missing startup monitor tiếp tục limitation |
| M7.3F | Final source/regression/build/isolation/evidence audit và proposed checkpoint | Preserve tested ELFs trước rebuild; commit/push chỉ nếu được yêu cầu riêng |

Proposed output API nhỏ tại D: `dual_pwm_arm(ctx,right_direction,left_direction)`,
`dual_pwm_apply(ctx,right_signed_duty,left_signed_duty)`, `dual_pwm_off(ctx)`;
context giữ dual_motor_t, fixed normalized directions và commanded STBY. Mapping
điện nằm ở adapter; bounds/profile permission/paired preload semantics giữ như
pi_driver hiện có. Signatures/context cuối phải qua integration review.
Shared output extraction tại D có thể đặt dưới `M6DualBench/{Inc,Src}/dual_pwm.*`
để M7.2 wrapper/M7.3 cùng dùng; exact API/file placement quyết định tại review D.
Không thêm universal scheduler/driver framework, không sửa production authority.
Giữ toàn bộ 19 profile cũ trong isolation checks; `.cproject`/profile ignores chỉ
đổi khi triển khai D được duyệt. Không cho MotionControl lọt vào old production
sourceEntries; kiểm symbols và loadable baselines, không chỉ build successful.

Khuyến nghị gộp B+C thành một task host-only theo thứ tự dependency nếu được duyệt,
để không lặp harness/review API; không gộp D với E vì build không cấp quyền motor
power. F có thể gom evidence checking trong E rồi làm final regression đúng một
lần khi code đã ổn định; không bỏ cổng review hoặc yêu cầu commit authorization.

## 12. Open decisions, blockers và kết quả audit thực tế

| Mục | Khuyến nghị / trạng thái |
|---|---|
| First public command API | Fixed demo intents, nominal 30 RPM; internal stateless twist conversion; chờ design review |
| Normalization | One measured-feedback boundary + sign+1 speed config chỉ trong profile mới; chờ approve, M7.2 unchanged |
| Geometry | Track chưa đo; D riêng mỗi bánh/CPR chưa calibrated. Chặn realistic turn parameters/hardware readiness, không chặn host fixture |
| Turn quality | One-sided encoder goal, off-first, wheel-response sanity check, no reverse correction; report stopped overshoot, không đặt physical accuracy threshold chưa đo |
| Settle timeout / feasibility | Finite policy cần chốt trước D/E theo evidence; không tự tăng 4 s/5 s envelope |
| Output reuse | Narrow shared extraction tại D; review impact/identity và regression trước khi sửa accepted bench sources |
| Precision | Double scalar odometry/no x-y first; cost/budget phải đo khi integration, không claim WCET |
| Production commands | Repeated turn/neutral/re-arm/completion adapter và live Safety permit chưa implemented; không wire redesign |
| Startup/M7.4/ground | Gen9/root cause/mismatch/no-motion/dynamic source/trajectory vẫn pending; no ground authorization |

Audit đã xác nhận baseline/dirty state, đọc modules/config/19 source profiles,
đối chiếu công thức/dấu và traceability. Không có firmware implementation mới;
không có test/build/hardware PASS mới của M7.3. Kết quả kiểm tra không xâm lấn:
19 cấu hình trong XML xác nhận, 20 phép đối chiếu công thức trên fixture tổng hợp
đạt, 81 local file-link targets tồn tại, `git diff --check` và whitespace check
riêng cho tài liệu untracked đạt. Đây là kiểm tra đại số/tài liệu, không chạy C
host regressions hay build firmware chưa viết. Index giữ nguyên và không có staged
changes; `.ioc`, `.cproject` giữ hash baseline. Chỉ tạo tài liệu này và cập nhật
PROJECT_STATUS tối thiểu;
IDE metadata giữ nguyên SHA-256
`3197efdc687714d71dea9ebdc27a49778e54d1fab78b34e3eaa9bb3fee23a0e8`.
**Dừng tại M7.3A design review gate. M7.3B chưa được triển khai.**

## 13. M7.3B+C actual implementation, 08/12/2026

[Implementation/results](../testing/M7_3BC_MOTION_ODOMETRY_CORE.md) và
[verification](../testing/evidence/M7_3BC_MOTION_ODOMETRY_CORE/verification.json).
Bản A đã duyệt được giữ nguyên bytes trong
[approved baseline](../testing/evidence/M7_3BC_MOTION_ODOMETRY_CORE/M7_3A_APPROVED_BASELINE.md).
Phần trước không phải tuyên bố mọi phase còn unimplemented tại thời điểm B+C.

### Quyết định đã hiện thực

- Tạo `MotionControl/{Inc,Src}/{wheel_feedback,differential_drive,wheel_odometry,motion_controller}.*`;
  không HAL/allocation hoặc activation trong 19 profile STM32 hiện có.
- Normalization đúng boundary A−1/B+1, checked signed edge cases; speed downstream
  sign+1/+1. M7.2 không đổi. Geometry explicit, không default track; SI units/counts.
- Latest task chọn **common proportional target scaling** cho general twist,
  thay cho reject-only limit đề xuất §5. Demo vẫn four intents; supervisor20..30RPM.
- Odometry có scalar displacement/unwrapped heading/path, không x/y. Strict
  consecutive IDs, epoch, raw delta/position consistency và freshness; duplicate
  no-op; lỗi latch, explicit fresh reset tạo local zero và không bù travel đã mất.
- `motion_t` sở hữu odometry để kiểm continuity/reference nhất quán; adapter sau
  này sở hữu speed, hai PI và HAL. Không update nội bộ odometry lần hai bên ngoài.
- Startup local reference lấy first fresh DISABLED sample. Không auto-reference
  active/faulted stream; fault reset cần fresh stationary và luôn về DISABLED.
- ARM generation/deadline cố định≤5000ms, run≤4000ms, serial request watermarks;
  no automatic renewal/restart/reversal. STOP/revoke/feedback faults ưu tiên.
- Mandatory pivot contribution mạnh hơn §7 sign-only proposal: default mỗi bánh
  ≥50% ideal per-wheel travel `π*b/4`, configurable fraction(0,1]. Zero/one-count
  other wheel không thể được báo completed từ heading crossing. Đây là endpoint
  check, không implement full M7.4 startup/mismatch monitor hoặc chứng minh pivot accuracy.
- Crossing off cả hai rồi STOPPING; final contribution/heading vẫn được kiểm,
  STOP/revoke/invalid data/backward coast không âm thầm thành completed. Không reverse correction.
- Stationary mặc định200ms, fresh zero raw deltas/RPM; settling timeout1000ms là
  provisional observation budget từ500ms trace tail + estimator/dwell, không là
  measured stopping limit. Future bench review và independent measurements vẫn cần.
- PI lifecycle là contract output: run-generation edge reset/enable hai existing
  PI một lần; no permit yêu cầu off+pi_speed_stop cả hai; adapter phải kiểm lại
  restrictive inputs trước apply. Không thay gains/cap/production authority.
- Standalone ARM compile có software-double helpers; chưa đo WCET/peak stack.
  Gen9, startup timing/root cause, Gen12 discrepancy, nguồn/tải/ground/trajectory
  và production integration vẫn chưa giải quyết. M7.3D chưa được triển khai.

### Public APIs thực tế (thay sketch §4)

```c
bool wheel_feedback_valid(const wheel_feedback_t *sample);
bool wheel_feedback_normalize(const encoder_speed_sample_t *raw_a,
                              const encoder_speed_sample_t *raw_b,
                              uint32_t acquisition_epoch,
                              wheel_feedback_t *normalized);
bool dd_geometry_valid(const dd_geometry_t *g);
bool dd_from_twist(const dd_geometry_t *g, double v_mps, double omega_radps,
                   float max_rpm, dd_targets_t *out);
bool dd_demo_targets(const dd_geometry_t *g, motion_intent_t intent,
                     float nominal_rpm, dd_targets_t *out);
wheel_odometry_config_t wheel_odometry_defaults(const dd_geometry_t *g);
bool wheel_odometry_init(wheel_odometry_t *o, const wheel_odometry_config_t *config);
bool wheel_odometry_reset(wheel_odometry_t *o, const wheel_feedback_t *reference,
                          uint32_t now_ms);
odom_reason_t wheel_odometry_update(wheel_odometry_t *o,
                                    const wheel_feedback_t *sample, uint32_t now_ms);
bool wheel_odometry_get(const wheel_odometry_t *o, odom_result_t *out);
motion_config_t motion_defaults(const dd_geometry_t *geometry);
bool motion_init(motion_t *m, const motion_config_t *config);
bool motion_arm(motion_t *m, const motion_inputs_t *in);
bool motion_start(motion_t *m, const motion_request_t *request, const motion_inputs_t *in);
void motion_stop(motion_t *m, uint32_t now_ms);
void motion_fault(motion_t *m, uint32_t fault_code);
void motion_step(motion_t *m, const motion_inputs_t *in, motion_output_t *out);
bool motion_reset_fault(motion_t *m, const motion_inputs_t *in);
bool motion_get(const motion_t *m, motion_output_t *out);
```

Các type/field contracts trong bốn header hiện có; reset odometry thêm `now_ms`
để kiểm freshness, default configs không cung cấp deployed geometry. `motion_stop`
nhận clock để đặt settling bound; `motion_fault` nhận external diagnostic code.
Core sở hữu caller-provided contexts, không cấp quyền hardware bằng một target.

Kết quả: 3 new suites/19 case groups/231389 checks mỗi normal/sanitizer target;
13 existing regression suites PASS; 4 Cortex-M4F translation units compile với
0 diagnostics. Đây là host/compile verification, không phải STM32 integration
hoặc hardware PASS. Dừng tại B+C implementation review; không bắt đầu D.

## 14. M7.3D actual isolated STM32 integration, 08/12/2026

[Integration report](../testing/M7_3D_MOTION_BENCH_INTEGRATION.md),
[future runbook](../testing/M7_3D_MOTION_HARDWARE_RUNBOOK.md),
[verification archive](../testing/evidence/M7_3D_MOTION_BENCH/verification.json).
Sections 1–13 retain their historical review status. The accepted A/BC originals
and old isolation checker bytes are preserved in the D archive; historical evidence
is not rewritten to pretend the new 21-profile layout existed at BC time.

- Add `M73MotionBench` and two profiles: `M73_Motion_Logic_Bench` (VM0),
  `M73_Motion_Powered_Bench` (VM1 compiled permission, not hardware authorization).
  Choose an M73-specific paired PWM adapter, reusing unchanged dual HAL init/off.
  Do not extract shared files or change any accepted core/old profile image.
- Build-time immutable geometry with provenance; logic has a labelled synthetic
  0.172 m fixture. Powered has zero/missing track, no fallback and rejects ARM.
  Actual track, electrical/power checks and a separately approved E task are required.
  Nominal diameters/CPR are not promoted to calibrated values by confirmation flags.
- Single main-loop owner; normalized acquisition10ms, speed window100ms,
  PI20ms with actual elapsed time/max50ms, accepted supervisor/odometry own state.
  Late STOP/revoke/mailbox/time checks precede paired register writes.
  Run generation enables each PI once. Output removal is STBY first, CCR0 and
  both PI stopped; no automatic reverse/rearm/fault clear.
- Crossing/50% per-wheel criterion/observation-only settling retain accepted BC
  policy. Run≤4000ms, authorization≤5000ms, settle≤1000ms/dwell200ms unchanged.
  Ideal turn time plus provisional500ms reserve must fit the requested duration;
  run plus settling must fit remaining lease. Reject rather than extend limits.
- Status464B, record272B, trace208B+300 records=81808B. Completed traces require
  explicit retrieval/ACK before reuse. Frozen status uses cookie/even sequence;
  live SWD reads are not atomic. No live gain/geometry RAM writes are exposed.
- All34 host suites pass both targets, new suite51349 checks+12 helper tests per
  target,21 profiles build0 errors/warnings,19 accepted BIN images unchanged.
  DWT counters instrument separate control/publication scopes; no measured WCET
  or peak stack. Software double helpers and roughly89KB static data require
  later target timing/stack observations, not an algorithm precision rewrite.

**M7.3D CODE/HOST/BUILD VERIFIED**, stop at integration review. No hardware access,
flash, motor command, staging, commit, push, M7.3E or M7.4 work. All earlier physical
startup/source/loaded/ground/trajectory/production limitations remain open.

## 15. M7.3D geometry readiness overlay, 09/12/2026

M7.3D integration review is approved. [Compact verification](../testing/evidence/M7_3D_GEOMETRY_READINESS/verification.json)
and [updated operator runbook](../testing/M7_3D_MOTION_HARDWARE_RUNBOOK.md) supersede
§14's initial missing-track default. Earlier evidence/measurements remain unchanged.

Operator physical measurement: track0.120m on2026-12-09; no supplied uncertainty or
loaded effective-track calibration. Powered kind2/confirmed1/mask1/revision2 is
immutable build-time configuration. Right/left diameter0.043m and CPR1400 remain
nominal, approximately supported CPR observations do not establish precise calibration.
Logic kind1/track0.172m/confirmed0/mask0/revision1 remains strictly synthetic.

Independent ideal90-degree calculation:wheel travelπb/4=0.0942477796077m;
revolutions b/(4D)=0.697674418605;counts976.744186047;30RPM duration1.39534883721s.
50% contribution=0.047123889804m=488.372093023counts-equivalent (nominal integer
threshold489). LEFT signs right+/left−;RIGHT right−/left+. Minimum request
ceil(1395.348837+500)=1896ms. Reserve500ms is provisional, excludes evidence of startup
reliability; duration+1000 must fit remaining5000ms lease. Limits/gains remain unchanged.

Only geometry header defaults and focused host expectations/coverage change. No
MotionControl/PI/runtime/output/timer/pin/helper algorithm changes. New default physical
fake-HAL variant proves boot+ARM remain off without START; old missing/synthetic/
unconfirmed/invalid rejection fixtures remain explicit. Four suites pass both targets;
two isolated profiles build clean.19 historical configs/sources remain isolated.
Logic loadable BIN is identical to approved D; new ELF debug/workspace identity differs.

Future opposite-sign short tests must use a valid≥1896ms pivot request and explicit
active STOP; no sub-minimum pivot API exists. Full turns require real encoder motion
or compatible VM-OFF synthetic quadrature, not stationary encoders. One-wheel failure
requires immediate operator STOP/physical cut; complete no-motion monitor remains
pending. No powered ground motion. Stop at readiness review, M7.3E not started.

Evidence policy from this point:compact commands/versions/results/identity/calculations
in Git; detailed reproducible logs/artifacts in durable ignored local archives.
Meaningful future hardware successes/failures, original traces/snapshots, test conditions
and data for thesis plots must be retained. Committed M7.2 evidence is untouched.

## 16. M7.3E-A stationary-feedback VM-OFF evidence, 09/12/2026

[Closure report](../testing/M7_3E_A_VM_OFF_HARDWARE_VERIFICATION.md) and
[compact candidate](../testing/evidence/M7_3E_A_VM_OFF/verification.json).
Classification:VM-OFF Hardware PASS (Stationary Feedback,Logical Motion Verification),
closure review pending. Operator completed acquisitions using exact Logic ELF,
VM physically disconnected and real encoder signals isolated. Four trials333 records
verify signs,once-per-run PI lifecycle,active STOP/ACK and commanded output inhibition.
No actual turn completed. At zero normalized progress,settled interrupted-turn
`overshoot_rad=progress_rad-pi/2=-pi/2` is target shortfall,not physical overshoot.
No independent PWM/STBY electrical measurements.16MHz cycle conversions are observed
cumulative scoped maxima,not WCET/peak stack/utilization or independent per-trial max.
Only documentation/evidence extraction changed;firmware/helper/geometry/PI untouched.
Full original acquisitions remain local;compact raw+decoded traces,snapshots and CSV
support reproducible thesis analysis. E-B/source/loaded/ground/trajectory/production
and M7.4 gates remain. No powered hardware work authorized by this closure.

## 17. M7.3F conditional unloaded closure, 09/12/2026

[Closure/readiness](../testing/M7_3F_FINAL_VERIFICATION.md) and
[recomputed metrics](../testing/evidence/M7_3F_CLOSURE/verification.json).
Recommended classification:Conditional Hardware PASS — Unloaded Bench,Encoder-derived
Motion Verification.11 traces/1053 records include unchanged E-A333 and powered720.
Two powered boot sessions separate repeated generation1.500ms TIMEOUT is deadline
protection success,not active STOP;recovery uses operator VM-disconnected MCU reset,
not exposed core fault-clear API. Full left/right cross/settle encoder-derived90°,
meet independent each-wheel50% contribution and finish COMPLETED with outputs off.
Final safety STOP changes live reason but not the saved completed trace. Physical
automatic stopping confirmation was not explicitly supplied. Encoder yaw/nominal
43mm/1400CPR with measured120mm track do not calibrate physical ground orientation.
Only one full turn/direction;no statistical repeatability.5/7 trials show later
right signed5RPM crossing;startup root cause/Gen9/no-motion protection remain open.
Before ground,M7.4 bounded startup/no-motion and wheel mismatch monitoring,global
shutdown and explicit recovery/rearm plus source/loaded assessment are mandatory.
No new firmware/PI/measurement-wheel/I2C architecture or ground tests. F only verifies
and consolidates evidence,docs and two baseline-stable isolation checkers. Stop for
checkpoint review;no staging/commit/push or advisor-approval claim.
