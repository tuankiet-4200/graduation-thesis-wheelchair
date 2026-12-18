# Tài liệu kỹ thuật để viết luận văn — phiên bản offline18/12/2026

Tài liệu tham chiếu, không là báo cáo chứng nhận hay kết quả đo ground. Phân biệt
**code/config**, **host verified**, **hardware scoped**, **pending/deferred**.
Số liệu dưới đây lấy từ closeout có raw correlation; giữ cả raw ABORT/FAIL.

## 1. Kiến trúc triển khai

```mermaid
flowchart LR
  H[ESP32 Hand: MPU6050 + deadman] -->|ESP-NOW RF5| B[ESP32 Bridge]
  P[PC Voice V3: Whisper + confirm] -->|Wi-Fi UDPv2| B
  B <-->|UART3 framed CRC| C[STM32F407: authority + Motion/Monitor + PI]
  C -->|TIM4 PWM + STBY| D[TB6612FNG]
  D --> M[RIGHT/A + LEFT/B motors]
  M -->|quadrature AB TIM2/TIM3| C
  O[Front/rear VL53L0X: deferred] -.->|candidate only, OBSTACLE0 deployed| C
```

Bridge chuyển tiếp/protocol owner, STM32 mới là authority cuối và motor gate.
Hand/PC không được tự gọi là actuator owner. Không có cloud ASR; PC là thành phần
cần thiết của Voice, không phải bộ nhận dạng chạy trên MCU.

Current image identities: Hand diagnostic checkpoint5b6f6d88536625b90e866f728d4ce334c7960685,
SHA256f463b1d8c84b375e578729571a6225a25d3fa5d60c28329279b68e413475ee56;
BridgeRF5a66b641312f996d4a735352828a28c003242304c665d61fcb60bf1e8523c488c;
STM32F-01d839cf560dbeee142273c2a742f16621cd583b6a7859db2708b6c2de538b627a,
STM32_OBSTACLE=0. VoiceV3 source tree894a3414220f5585ee30f1dc3450298f8e872c4b,
62 retained files. Host checkpoint fa56d1d5 không có nghĩa mọi candidate subtree
trong repository đã được target-built/deploy. [Identity/provenance](../testing/evidence/M10_SYSTEM/f01_streamlined_20261218_01/final_preparation.json).

## 2. Communication và authority

RF5 Hand/Bridge cùng schema46byte/CRC/peer-MAC gating; mixedRF4/RF5 không tương thích.
Genuine challenge history4, TTL120ms và acquisition age40ms; cached heartbeat không
tự tạo proof mới. RF5 thêm MODE_REQUEST/RESULT có gesture/attempt/session/boot
correlation, anti-replay và UNKNOWN khi không chắc outcome.
[RF5 source contract](../protocols/B_LITE_HAND_RF5.md),
[retained RF freshness contract](../protocols/B_LITE_HAND_RF4.md).

UART ICR_LITE wireversion3, raw46/frame49byte,1152008N1; CRC/framing và owner queue.
Limits hiện có: sample40ms, beacon admission120ms, proof expiry160ms, RX200ms,
queue20ms và cooperative service20ms. Không đảo lẫn các timeout thành một số đo
STOP vật lý. Có STOP/epoch retirement trước fresh reauthorization, không START replay.
[`icr.h`](../../firmware/common/icr/icr.h),
[`icr_lite.c`](../../firmware/common/icr/icr_lite.c).

PC UDPv2 B_LITE_DEVICE tới192.168.4.1:8765: ARM→AUTHORIZED→START→ACCEPTED,
KEEP/source publisher50ms và terminal STOPPED/COMPLETED/LIMIT/FAULT. Bridge cache
nguồn tối đa300ms/ARM500ms; PC guard feedback silence148ms và feedback age300ms.
Matched request/session/token/epoch được kiểm, không tự resend START hoặc reconnect.
UDP RTT là host send→receive, khác thời gian motor đứng. Conditional308ms RF model
bound có giả định scheduling/clock trong contract, không measured physical bound.
[`DeviceSession`](../../tools/voice/voice_control/device_session.py),
[`Bridge`](../../firmware/esp32_bridge/main/voice_b_lite.c).

## 3. Hand processing và Triple Click

MPU6050 SDA21/SCL22, deadman27 active-low. Mount V2 áp dụng đúng một rotation cho
accel+gyro trước calibration: Xh=−Ys,Yh=−Xs,Zh=−Zs. Bounded stable calibration,
filtered tilt/dwell, invalid/stale/fast-motion mất eligibility. Compiled B-Lite
config enter14°, Neutral12°, direction dwell120ms/Neutral dwell40ms, khác generic
hg_default_config20°/10°. Không dùng default thư viện làm cấu hình deploy.
[`sdkconfig.b_lite`](../../firmware/esp32_hand/sdkconfig.b_lite),
[`mount`](../../firmware/esp32_hand/components/hand_gesture/include/hand_mounting.h).

Fresh release/Neutral/press trước authority mới; release STOP luôn restrictive,
được xử lý trước click observer. Không gọi “immediate” trong code là zero physical
latency. Triple debounce20ms, press60–400ms, gaps60–600ms, whole sequence≤2000ms;
request sau third debounced release. Neutral/RF/IMU eligibility được giữ; single/
double/long hold không đổi mode. Actual central ACK, không đoán từ cache/LED.
[`Triple`](../../firmware/common/input/triple_click.c),
[`Hand app`](../../firmware/esp32_hand/main/app_icr.c).

## 4. Voice và confirmation

Whisper.cppv1.8.2/tiny.en local, English grammar whole utterance; Forward/Backward
continuous, Left/Right90°, Stop restrictive. Có aliases `go back`, `backwards`,
`turn left/right`; không coi câu chứa từ tùy ý là lệnh hợp lệ.
Movement thành pending10s, chỉ `/confirm N` đúng pending mới phát START. STOP không
cần confirmation. Persistent microphone dùng capture/ASR workers và một UDP owner,
còn nghe khi ACTIVE; push-to-talk/text không chứng minh active spoken STOP.
[`grammar`](../../tools/voice/shared/grammar.tsv),
[`core`](../../tools/voice/voice_control/core.py),
[`interactive`](../../tools/voice/voice_control/interactive.py).

V3 indoor VAD giữ DC/saturation/startup deadline và fail-closed workers; default RMS
base0.008, required=max(base,2.5×median noise floor), bounded rejection0.020 theo
base default. Không clamp noisy input để giả READY. Seven retained PCM utterances
đã nhận dạng (ba STOP), không là thống kê recognition accuracy. Startup failure/
ASR timeout lịch sử còn limitation. Partial/clipped restrictive STOP có đường
priority riêng; movement completeness/confirmation không bị bỏ.
[`interactive_audio`](../../tools/voice/voice_control/interactive_audio.py).

## 5. Motion, PI và feedback

A=RIGHT/B=LEFT; TIM2PA0/PA1 32bit và TIM3PA6/PA7 16bit, quadraturex4/nominal1400
counts/rev. Lớp mounted adapter normalize A−1/B+1 đúng một lần; không đảo thêm ở
speed estimator sau đó. D=.043m mỗi bánh danh định; track=.120m từng được đo.
Diameter/CPR/traction chưa có independent ground calibration.
[`motor/encoder adapter`](../../firmware/stm32_controller/ICRMotion/Src/icr_motion_hw.c).

Logical targets RPM: F=(+30,+30), B=(−30,−30), L=(+30,−30), R=(−30,+30), thứ tự
RIGHT/LEFT. Positive logical A dùng electrical direction ngược do lắp đối diện.
PI hai bánh độc lập, Kp4permille/RPM và Ki10permille/(RPM·s), duty cap200permille;
TIM4PSC0/ARR799 với clock16MHz cấu hình20kHz, CCR≤160. Anti-windup/valid feedback/
dt/fault/output gates; nominal update20ms, feedback acquisition10ms. Bounded A
startup assist vẫn được giữ, không tối ưu/tune trong M10 offline preparation.
Không có measured WCET/frequency waveform hay ground tracking error từ config này.

HAND per-intent/session cap30s, VOICE4s, không continuous vô hạn. Motion/Monitor ưu
tiên restrict/fault/output-off; Monitor startup đòi5directionalRPM/60ms/6counts mỗi
bánh trước440ms. F-01 VM-OFF cố ý không có encoder response để tạo đúng fault, khác
một successful motion run. F-01 current hardware recovery **chưa verified**.
[`Motion`](../../firmware/stm32_controller/MotionControl/Src/motion_controller.c),
[`Monitor`](../../firmware/stm32_controller/MotionMonitor/Src/motion_monitor.c),
[`PI`](../../firmware/stm32_controller/SpeedControl/Src/pi_speed.c).

## 6. Odometry và phép đo ngoài

Từ normalized increments: dsR=πDR·dNR/CPRR, dsL=πDL·dNL/CPRL;
ds=(dsR+dsL)/2; dtheta=(dsR−dsL)/track. Turns đạt signed progress≥π/2 và minimum
contribution của từng bánh trước COMPLETED. Encoder pairing/freshness/gaps/discontinuity
được kiểm; phần cứng feedback không phải camera/reference độc lập.
[`Odometry`](../../firmware/stm32_controller/MotionControl/Src/wheel_odometry.c).

Nominal linear speed π×.043×30/60≈.0675m/s chỉ tính từ target, **không là measured
speed**. External ground v=distance/elapsed; turn error=measured signed−target signed
(CCW+), ghi absolute error và drift. Nhận dạng nguồn video/frame/fps/uncertainty,
không trừ clockPC với tickSTM nếu chưa có alignment. [Measurement sheets](../testing/templates/m10_physical/).

## 7. Modes, STOP và recovery

Mode coordinator chỉ stationary switching cho demo hiện tại; Voice `/pause` trước
mode change cancel pending/retire source, `/resume` sau actual ACK/settled. Pending
idle chưa có subscription tự biết mọi mode change; coordination này bắt buộc.
Handshake ACK không là ARM; source cũ/held gesture không tự START.

STOP mode-independent trong core/Bridge; M10-XSTOP-ACK-01 là actual HAND UDP timeout
chưa localized, không được che bằng source review. F-01 thêm recovery-only HAND
khi actual off/stationary, fault vẫn latched; held K0 bị chặn, fresh release proof
40/120ms + manualK0 + fresh auth cần sau recovery. First cause được giữ.
[Fault source/review](../testing/M10_F01_SOFTWARE_CLOSEOUT.md),
[current F-01](../testing/M10_F01_STREAMLINED_REVIEW.md).

## 8. Kết quả có thể trích dẫn, không làm tròn thành full-system PASS

| Bằng chứng | Kết quả giữ nguyên scope | Điều không được suy ra |
|---|---|---|
| [Text VM-OFF](../testing/B_LITE_VOICE_TEXT_VM_OFF_CLOSEOUT.md) | One Forward, timer STOP~200.399ms after send; STOPRTT26.408ms | Không microphone/motor acceptance |
| [Powered Forward/spoken STOP](../testing/B_LITE_VOICE_POWERED_SPOKEN_STOP_CLOSEOUT.md) | One start; backend2671ms; STOPRTT28.913ms; physical motors rotate/stop, before proof expiry/LIMIT | Raw ABORT do capture budget, incomplete C4; không invented VM disconnect timestamp |
| [Backward/spoken STOP](../testing/B_LITE_VOICE_POWERED_BACKWARD_CLOSEOUT.md) | One Backward2375ms, STOPRTT30.201ms,26.115s settled tail | Campaign ABORT do Left startup, không mọi ASR startup PASS |
| [Left/Right](../testing/B_LITE_VOICE_POWERED_TURNS_CLOSEOUT.md) |1930/1921ms, actual COMPLETED, đúng hướng; pcap195 packets/zero kernel drops | Không ground90° hoặc reliability đã giải quyết; raw ABORT/supervisor/recorder outcomes giữ nguyên |
| [Stationary Triple](../testing/M10_STATIONARY_TRIPLE_CLICK_CLOSEOUT.md) | V→H gesture943ms; H→V636ms và7160ms settled proof | Không xóa raw closing ABORT/intermittent eligibility/UDP timeout |
| [Held-source04](../testing/M10_HELD_SOURCE_HARDWARE_CLOSEOUT.md) |7159ms held gate,7171ms release tail,0START/output, intentional closure/ABORTnull | Không active switching hoặc ground motion |
| [F-01 current prep](../testing/M10_F01_STREAMLINED_REVIEW.md) |34 host checks/10 final mock cases; sessions06/07 defects identified/preserved | Hardware08 vẫn pending, không Monitor/K0 PASS |
| [Obstacle candidate](../testing/M10_3_OBSTACLE_SOFTWARE_CLOSEOUT.md) | M10.3 retained SW; current owner compatibility5cases/3976checks vừa fresh native PASS | Chưa sensor real, target deployment hay obstacle STOP |

Các số trên không cùng firmware identity cho mọi session: powered Voice16December
là RF4/V3; stationary RF5 và current diagnostic Hand có closeout riêng. Chức năng
được tái dùng hợp lý, không đổi nhãn raw identity thành “RF5 powered verified”.

## 9. Giới hạn/phạm vi luận văn

English recognition thay phạm vi ngôn ngữ gốc; continuous trong motion cap;
odometry90° bằng hai drive encoders, không independent measurement wheel. Nêu rõ
khác biệt với assignment, không tự gọi tương đương full verification.

Ground motion/loaded stop/power rails hoàn chỉnh/cơ khí/sai số góc còn chờ số đo.
Communication incidents/feedback silence, XSTOP ACK, mic startup/recognition timeout
chưa thành general reliability claim. IWDG/WWDG/CPU-hang độc lập hoãn khỏi scope:
cooperative deadline code không bảo vệ CPU đã ngừng thực thi. Sensors/physical
obstacle deferred, OBSTACLE0 không collision protection. Không autonomous avoidance,
certification hay rider-use acceptance.

Luận văn nên dẫn primary source path +checkpoint +raw verdict +functional scope +
condition/measurement method, không chỉ một chữ PASS. [Roadmap](../testing/M10_COMPLETION_PLAN.md),
[coverage hiện tại](../testing/M10_MINIMUM_SYSTEM_COVERAGE.md).
