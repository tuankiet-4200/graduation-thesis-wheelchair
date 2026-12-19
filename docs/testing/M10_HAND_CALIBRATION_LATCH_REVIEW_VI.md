**20December — thao tác EN đã được operator thay bằng một Hand-only USB cycle.**
EN/RST không với tới được do controller đã lắp; dùng [USB procedure mới](M10_HAND_USB_POWERCYCLE_VI.md).
Không chạy command EN ở mục lịch sử bên dưới. Giữ nguyên calibration finding và
firmware; Bridge/STM32 không power-cycle, VM rời.

# HAND blocker: calibration startup thất bại còn giữ, không phải ACCEL hiện tại

20/12/2026. [Phân tích/hash/source identity](evidence/M10_SYSTEM/hand_calibration_latch_review_20261220_01/review.json).
26 file của ordinary-debug capture giữ nguyên/hash khớp. Năm source Hand liên quan
khớp manifest đã build/deployed; không firmware edit/rebuild/flash hoặc device IO.

## So sánh số đo với gate đang deployed

| Đại lượng |20 mẫu log trong9.5s | Điều kiện firmware |
|---|---|---|
| Accel X/Y/Z g |X0.04..0.06,Y0..0.06,Z−1.01..−0.98 | Vector finite, norm0.8..1.2g |
| Accel norm g |min0.981275,median0.992043,max1.012571 | Tất cả mẫu log qua gate ACCEL; rotation final-mount V2 giữ nguyên norm |
| Gyro vector norm °/s |min1.024695,median1.573078,max2.906888 | Gross validity≤120°/s; không có gross spike trong các mẫu đang thấy |
| Sample count |69476→69951 (+475 trong9500ms) | Live sensor sampling phù hợp50Hz; không phải chỉ lặp lại một giá trị |
| GPIO/ICR diagnostic |raw1, whyINPUT_INVALID2, age1ms | Nút đang thả theo raw; db0/q0 do invalid-input revoke, không chứng minh nút bị giữ |

Log scaled/rounded2Hz, không full50Hz/register dump; không loại trừ spike giữa các
mẫu hoặc sự cố nguồn/I2C transient lúc boot. Không có read/check warning trong
đoạn đọc được. Chưa có bằng chứng cần sửa dây/nguồn hoặc thay MPU ở thời điểm này.
Đây không phải electrical integrity certification.

## Vì sao ACCEL vẫn hiện trong khi norm tốt?

Tất cả các dòng giữ `cal=0 collecting=0 cal_n=3 cal_restarts=2`, counters
`reject[g/a/i/o]=1/2/0/0`, spread2.88/rms1.22/**meanG88.24**/excursion3.53.
Đó là **thống kê cửa sổ calibration cũ**, không phải gyro/accel hiện tại. cal0
nghĩa chưa tạo được reference; collecting0 nghĩa attempt đã chấm dứt.

Trong deployed `hand_gesture.c`, invalid sample kết thúc calibration attempt;
những mẫu tốt sau đó vẫn có thể cập nhật filter nhưng `!calibrated` trả về trước
classification, không tự tạo reference hay xóa reason INVALID đang giữ.
`mpu6050_idf.c` chỉ gọi hg_begin_calibration một lần qua calibration_started.
Vì vậy chờ thêm trong boot này không tự phục hồi.

Counter inference: hai accelerator-variation window resets giải thích hai
cal_restarts; thêm gyro reject không tăng restart phù hợp với terminal gross-gyro
invalidation (>120°/s) tại startup. Không có mẫu gốc50Hz lúc đó nên không gán physical
cause là operator chuyển động, sensor glitch hay nguồn. Latest text ACCEL cũng
không nhất thiết là reason đầu tiên kết thúc attempt. Không có căn cứ tăng gate.

Calibration hiện giữ200ms settle,≥50samples/1000ms window,3000ms attempt deadline;
spread≤6°, RMS≤2°, mean gyro≤5°/s, excursion≤8°. Mẫu2Hz hiện tại không thay thế
việc kiểm đủ window20ms. Mốc meanG88.24 cũ vượt gate5, không phải current1.57°/s.
Gate mean gyro chỉ xét sau đủ mẫu/window; cal_n3 chưa đủ. Vì vậy riêng giá trị88.24
không xác định được terminal trigger; suy luận counter ở trên là bằng chứng riêng.

## Chain đến missing Hand COMMAND

`cal0`→hc_capture.ready/transitioning false→app không có valid sensor input và
không thỏa ordinary post-challenge sample/report gate→không có released Hand
COMMAND tới central. whyINPUT_INVALID thay vì RF_HOLD là source-level indication
link=rl_healthy&&challenge_fresh đang true trong loop tương ứng; không cần một
ESP-NOW/serial investigation mới trước khi sửa điều kiện calibration.

STM32 HAND/init1/fault0, STATUS scheduler+10290ms/HALREADY/remaining0 và HELLO RX
không phải motor/PWM failure. Chưa có Hand report thì central inhibit là đúng.
Chưa gọi toàn bộ RF/reverse-forward path PASS trước khi thấy accepted proof.

## Đề xuất đúng một restart Hand-only, không chạy motor

Bước này là **operator-only proposal**, Codex chưa restart phần cứng. VM phải rời;
Bridge và STM32 giữ nguồn/boot hiện tại. Đặt glove/MPU cố định đúng Neutral trước,
thả deadman. Không mang glove lên/sửa dây/nhấc module trong cửa sổ startup.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
bash docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_stationary_restart_20261220_01/run.sh
```

Khi thấy **ACTION — BAM EN/RST CUA HAND DUNG1LAN**, bấm/nhả EN/RST của ESP32 Hand
**một lần**; không BOOT, không deadman, không EN/RESET của Bridge/STM32. Giữ MPU
stationary/Neutral đến khi capture tự kết thúc. Không nhập xác nhận hoặc tự canh
thời gian; receiver đã mở trước cue và thu10s. Không có reset command từ software.

Receiver ordinary-debug/SWD reader giữ nguyên; chỉ thay cue terminal. Không strict
serial gate/clean window, không START/mode/UDP/microphone/K0. Dữ liệu raw/boot,
calibration và central snapshot trước/sau ở folder mới. Kernel first-open line
transitions vẫn là limitation đã ghi; không gán mọi boot text cho manual reset.
Recent Hand uptime/boot logs và live sensor/proof dùng phân biệt actual new boot.

Kết quả cần thấy: Hand cal1/Neutral/OK/need_neutral0; central HAND, fresh valid
released packet (flags1/command0), accepted_live1 và fresh ages, output-off,
không START mới. `CALIBRATION_AND_RELEASED_HAND_PROOF_OBSERVED` chỉ đóng input
recovery quan sát, **không motor/ground acceptance**. Nếu chưa đạt, giữ raw và
không restart lần hai tự động; xem đúng lý do mới. Không đổi thresholds/firmware.

6 nhỏ UI/classifier checks mới PASS (cue chính xác, recovered/failed calibration,
missing proof/no restart observed/unexpected START), tái dùng RX/SWD mocks trước.
Không build/test campaign rộng; không hardware access. Sau khi proof khôi phục mới
quay lại readiness/raised-wheel HAND, rồi Voice/stationary switching. Không F-01.
