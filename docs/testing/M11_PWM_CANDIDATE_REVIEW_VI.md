# M11 PWM candidate — tăng trần PI, không ép duty

Chỉ3file firmware STM32 đổi: SpeedControl/Inc/pi_speed.h, ICRMotion/Src/icr_motion.c
và icr_motion_hw.c. `B2_PWM_CAP_PERMILLE` explicit200/300/400/500; default200 bảo toàn
20%. PI config và physical signed-duty guard dùng cùng cap; vượt cap force output-off.
TIM4 giữ20kHz/800counts: CCRmax160/240/320/400. Bench TB_MAX_PERMILLE20% không đổi.
A-only VOICE Forward startup assist giữ **200permille**, không bị macrocap500 nâng
thành50%. Kp4/Ki10, PI20ms, maxdt50ms guard, targets±30RPM, sample/Monitor/deadman/
STOP/freshness/90° odometry/continuousHAND đều giữ nguyên. Không có ramp duty riêng;
PI/integral và startup assist đang điều khiển quá trình tăng duty. Không tune gains.

Bánh nominal43mm và30RPM cho khoảng0.0675m/s lý thuyết. Cap cao giúp PI đạt/giữ target
khi tải, không tự nâng tốc độ đặt. Tải500g không đủ xác định dòng stall/driver nhiệt.
Tăng cap cũng không bảo đảm chữa lỗi startup: duty khởi đầu/assist vẫn như cũ, và
Monitor440ms vẫn có thể trip. FAULT thật cần đọc first-cause, không bỏ threshold.

Builds mới30/40/50% trong pwm30/40/50_candidate_20261223_01; .bin39788byte mỗi mức,
không warnings. Baseline20%39788/SHA61bf144c… giữ nguyên, không build lại. Build ghi
baseHEAD2ad9a980 +source SHA đã sửa; commit source sau build phải khớp cácSHA, không
khẳng định firmware đã được build ở commit mới. RAM/status layout không đổi.
20 fresh native executions (4caps×4cases +500sanitizer×4): positive/negative saturation,
actual register backend cap+1 rejection, STBY/PWM off/STOP và startupA200 giữ nguyên.
PI suite thực tế gồm20cases mỗi normal/sanitizer, stress100000steps;
B2/backend,13startupassist normal+san,28M11control executions PASS; xem logs/manifest.
Fake HAL/host không phải physicalcurrent/thermal hoặc motor acceptance.

## Dòng/nhiệt trước powered

Operator chưa có dòng định mức/stall hoặc số đo nâng bánh của đúng motor12V.
[Toshiba TB6612FNG datasheet](https://toshiba.semicon-storage.com/info/TB6612FNG_datasheet_en_20141001.pdf?did=10660&prodName=TB6612FNG)
cho operating VM2.5–13.5V, output1.0A ở VM≥4.5V; absolute1.2A/channel và3.2A chỉ
single10ms pulse. Các giá trịpeak không phải permission chạy liên tục. PCB nhiệt
và winding motor thực tế vẫn chưa biết. Fuse3A không phải currentlimiter riêng mỗi
channel. Pack2S thường tối đa8.4V, cần dùng số đo thật; thấp hơn motor12V không tự
chứng minh dòng an toàn. PWM20kHz nằm dưới switchingmax100kHz của driver.

Candidate50% đã được thực hiện theo yêu cầu; chưa coi là powered-qualified. Trước
thử mức mới cần xác nhận dòng/nhiệt phù hợp và operator duyệt riêng; kiểm bánh nâng,
không người/cutoff độc lập, từng mức30→40→50, không nhảy thẳng vào ground/stall hoặc
sustained>30s. Dừng/cắtVM nếu fault, kẹt, nóng bất thường, loss,UNCERTAIN; không retry.
Không tăng fault threshold hoặc PI gain để vượt bài kiểm. Các thiếu sót này không
chặn cài APK/kiểm VM-OFF hoặc bảo toàn các functional scopes cũ.
