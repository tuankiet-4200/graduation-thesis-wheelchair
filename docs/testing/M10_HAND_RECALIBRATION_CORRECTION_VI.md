> **22 December update:** Hand-only target build PASS; [operator deployment/VM-OFF commands](M10_HAND_RECALIBRATION_DEPLOY_VI.md) prepared, not executed. The software-stage classification below remains historical.

# HAND recalibration — software candidate, chờ review/build/deploy

22/12/2026. Thực hiện workflow được operator duyệt sau
[proposal](M10_HAND_RECALIBRATION_PROPOSAL_VI.md). **SOFTWARE-VERIFIED / NOT BUILT
AS FIRMWARE / NOT DEPLOYED / PENDING VM-OFF HARDWARE VALIDATION.** Chỉ firmware
ESP32 Hand thay đổi; Bridge, STM32, protocol/deadlines và Voice application không
đổi trong task này. Không commit/push, không obstacle integration. Giữ các thay đổi
đã có trước task và toàn bộ raw ABORT/evidence.

## Cách admission hoạt động

- Local mailbox thêm `reference_valid`: lấy từ classifier initialized/calibrated,
  độc lập với `ready`/`need_neutral`. Restore ở góc khác không bị hiểu nhầm là
  first-ever/no-reference. Boot vẫn load NVS, không tự recalibrate.
- Hand chỉ giữ capability replacement khi nhận **correlated HM_CONFIRMED/VOICE**
  từ mode transaction hiện có, gắn central epoch và Bridge boot ID. Không nhận
  QUERY/HM_STATUS, REFUSED, UNKNOWN hoặc tên mode trong cache như capability.
- Central MODE success đã qua stationary/fault gate, revoke toàn bộ authority và
  increment epoch. Trước click1 vẫn cần cùng epoch/Bridge ở fresh RF/context,
  output-off marker, mode known/not pending, raw IMU/sample fresh và Hand chưa moved.
  Marker RF một mình không chứng minh bánh đứng yên hoặc selected mode.
- Khi admitted, **raw LOW đầu tiên reserve HAND trước `icr_hand_input`**. Không đợi
  hai click hay press3; prefix, hold và cancel vẫn inhibit local HAND. Trong
  reservation không publish ENABLE/direction hoặc giả một released/Neutral proof.
  Release vẫn tạo restrictive STOP trước các report khác.
- Mất proof/raw sample/RF, epoch/Bridge đổi, RUNNING hoặc candidate FAILED: hủy
  candidate, không fall-through về ordinary movement khi đang giữ nút. Nhả và hết
  existing click-gap cooldown mới có thể nhập một gesture mới. Result FAILED của
  generation cũ không poison attempt mới; không tự retry.
- Candidate riêng không đổi active reference. Finish thành công mới save+verify NVS
  rồi apply. Failed/early/cancel giữ reference cũ; success đặt INVALID/need_neutral.
  Release, qualification tại Neutral mới và fresh press vẫn bắt buộc trước movement.
- First-ever/no valid reference dùng safe raw/output-off path sẵn có, không yêu cầu
  mode switch bằng một old Neutral chưa tồn tại. Vì classifier chưa calibrated,
  không có valid directional input. Existing reference trong HAND không được replace.

### Giới hạn metadata và điều kiện operator bắt buộc

Wire RF hiện tại không mang live selected-mode/ARM-token/physical encoder stationary.
Hand dùng actual successful MODE làm proof stationary/revoked tại admission, giữ
continuity qua epoch/fresh output-off; nó **không đo lại stationary độc lập liên tục**.
VOICE ARM riêng có thể giữ nguyên epoch và không thể được Hand phân biệt chỉ từ
RF marker. Vì vậy approved workflow yêu cầu **VM rút, PC Voice và mọi UDP controller
đã thoát TRƯỚC actual HAND→VOICE mode transaction**, và không khởi động lại trong
calibration. Không gọi đây là firmware-enforced exclusion của một PC khác cố ý gửi
ARM cùng lúc. Với workflow này không cần Bridge/STM changes. Nếu sau này cần tự
enforce exclusivity/stationary ở mọi producer mà không dựa vào điều kiện operator,
phải review thêm central/Bridge metadata/transaction trước implementation; không
tự tăng nghĩa an toàn của RF marker để né thay đổi đó.

## File thay đổi và lý do

| File | Mục đích |
|---|---|
|`firmware/esp32_hand/main/app_icr.c`|Epoch-bound VOICE admission, reserve từ edge đầu, cancel/release/rearm và chỉ log transitions|
|`components/hand_control_input/include/hand_control_input.h`, `hand_control_input.c`|Phân biệt valid reference với ready; local typed mailbox, không wire field|
|`components/hand_gesture/include/hand_manual.h`, `hand_manual.c`|Reason codes RAW/STALE/ORDER/DEADLINE/GYRO/SPREAD/RMS/CLASSIFIER/INCOMPLETE; giữ nguyên threshold và candidate/NVS format|
|`components/mpu6050/mpu6050_idf.c`|Log success refP/refR, cancel, failure reason hoặc NVS_WRITE_OR_VERIFY; không đổi sampling/config/mounting|

Các component paths trong bảng thuộc `firmware/esp32_hand/`. Không đổi
`triple_click.c` timing, core authority, Bridge/STM, ASR/VAD. Backward13°/Neutral12°
và normal HAND press response giữ nguyên. Ba short clicks ở old/current Neutral
vẫn toggle mode; third-hold không sinh mode request. Trong HAND, ordinary press+
tilt vẫn là movement bình thường: **không thử calibration ở HAND với VM bật**.

Test fixture/Makefile được chỉnh để dùng local reference flag, kiểm prefix đầy đủ
và theo dõi dependency include `app_icr.c` (tránh chạy binary cũ sau sửa main-loop).

## Kết quả kiểm tra

[Receipt, exact commands/source hashes/logs](evidence/M10_HAND_FINAL/recalibration_correction_20261222_01/receipt.json).

**34 runtime host executions PASS:**

-23 actual-main-loop cases: replacement ngoài old Neutral, chuyển góc trong prefix,
  short3 toggle, QUERY/refusal/wrong ACK epoch deny, RF/raw/stale/RUNNING/epoch/Bridge
  changes cancel, candidate failure, manual new attempt sau failure, first-ever,
  old Bridge/no output marker, ordinary HAND outside workflow, Triple Click hai chiều.
-4 ordinary HAND cases: bốn directions/Neutral transitions, communication loss,
  continuous held movement; immediate release STOP. Trong `recal_rearm`, START0 suốt
  hold/cancel; chỉ START1 sau release/Neutral/fresh press tại phase movement riêng.
-2 manual/reference suites normal+ASan/UBSan: timing boundaries, candidate stability,
  failure giữ old ref, NVS fake-write failure/fallback, new-ref save/simulated restore,
  uint32 wrap; đúng mount axis1/sign−1 Backward entry13°, hysteresis12°, Neutral12°.
-4 main-loop executions dưới ASan/UBSan; một input suite8groups/812checks kiểm
  `reference_valid` không mất khi `ready` false/IMU invalid.

4 changed translation units còn được **`-fsyntax-only -Werror`** bằng installed
Xtensa toolchain/include/sdkconfig ESP-IDF5.4.1 retained: không warning/error.
Không link ELF/BIN, không rebuild firmware, không coi syntax check là target build.
Main-loop peripheral/MPU mailbox được script; candidate/store dùng actual core với
fake NVS. Chưa chạy toàn bộ MPU sampling task/flash NVS trên board. Không giả host
test là hardware verification hay chứng minh mọi power-loss fault của storage.

File-only retained acceptance validation PASS: Hand/STM full byte/SHA256 evidence,
Bridge approved full-region MD5/write/partial-readback acceptance, rollback pins
không đổi. Sáu raw files YMRL6R rehash không đổi. VOICE practical PASS/known
intermittent reliability limitation tiếp tục theo closeout, không test lại VOICE.

## Deployment tối thiểu sau review riêng

1. Duyệt source/test kết quả này; nếu chấp thuận build, build **Hand-only** bằng
   RF5 config hiện có. Tạo manifest mới với image size/SHA256, source hashes và giữ
   exact deployed Hand780592/SHA `56f487f3eaeb4a6e5269da16d2c342df7d044b6436c6bf59751ba7666`
   để rollback. Chưa có firmware artifact/hash mới để đưa lệnh flash thật lúc này.
2. Operator-only, VM rút/cutoffOFF: dùng helper Hand đã proven, actual MAC
   `38:18:2b:2e:e9:d4` +by-path0:4 trước ghi, **app-only0x10000**, không erase-all,
   không ghi bootloader/partition/NVS; write verification và full byte/SHA256
   readback mới được reset app. Pin helper/manifest mới phải review trước chạy,
   không dùng command cũ trỏ old candidate. Không truy cập/reset Bridge/STM.
3. Nếu transport fail: giữ actual ABORT/progress; không automatic retry/rollback.
   Chỉ phục hồi phần cần thiết theo evidence, không bắt đầu three-board deployment.

## Một lượt VM-OFF validation sau deployment đã được duyệt

Không START/ARM/microphone/motor power. Dùng existing RX-only Hand listener + RAM
idle/output-off observer khi pins đã cập nhật; không tạo campaign framework mới.
Tránh mở Bridge console gây reset/network churn.

1. VM rút/cutoffOFF; thoát PC Voice/UDP app. Kiểm refP/refR đã lưu, cal1, output-off,
   không authority/fault, bánh đứng yên. **Không erase NVS để lặp first-ever**;
   đường đó được regression và scope hardware cũ hỗ trợ.
2. Tại Neutral cũ, chọn HAND nếu cần rồi Triple Click sang VOICE thật; cần log
   matching central-confirmed result actual4. QUERY/STATUS không đủ. Giữ VM rời.
3. Đặt Hand tại pose stable khác ngoài old Neutral, trong range IMU hợp lệ. Hai
   short clicks60–400ms, gaps60–600ms, press3 giữ hơn3s; không di chuyển trong hold.
   Cần `ADMITTED REPLACE_VOICE` → `PREVIEW` → **`SUCCESS STORED refP=... refR=...`**.
   Không mode request trong long hold, zero START/output. Khi REJECT/FAILED: nhả,
   giữ VM rời, xem reason; không thay bằng blind retry hoặc nới guards.
4. Thả nút hoàn toàn, qualify Neutral mới. Power-cycle **Hand-only** sau operator
   authorization, giữ pose khác; NVS RESTORED phải đúng new ref, không boot recal.
5. Về Neutral mới,3short xác nhận mode switching vẫn hoạt động; final central output-
   off/zero START. Ghi raw/result trung thực. First-ever/reset/storage-failure
   injection không thành campaign hardware bổ sung.

Chỉ sau review VM-OFF này mới bàn powered use mới. Chưa đóng HAND improvement hay
HAND/VOICE integrated milestone; obstacle remains HOLD. No push.
