> Update10/12/2026: M6–M7.3 và M7.4 Stage A không có cầu chì ngoài;
> operator xác nhận đã lắp fuse trước M7.4 Stage B. Rating/type/coordination chưa
> xác minh. [Timeline/gate hiện hành](POWER_PROTECTION_STATUS.md).

# Phần cứng, BOM và danh sách mua hiện hành

07/12/2026 · [Design decision](../architecture/DESIGN_DECISIONS.md) ·
[Roadmap](../architecture/IMPLEMENTATION_ROADMAP.md) · [Status](../../PROJECT_STATUS.md).

## Cách phân loại và căn cứ tồn kho

OWNED = đã có; IN USE = đang dùng trong cấu hình đã ghi; ORDERED / PENDING
DELIVERY = có xác nhận đặt nhưng chưa nhận; TO PURCHASE = cần bổ sung sau kiểm
kê/chọn rating; STATUS UNVERIFIED = chưa đủ dữ liệu tồn kho/đơn hàng; REMOVED
FROM CURRENT DESIGN = không còn phục vụ thiết kế hiện hành, không hàm ý đã vứt bỏ.
Một linh kiện có thể vừa OWNED vừa IN USE; sở hữu không chứng minh suitability.

Căn cứ: cập nhật phần cứng04/12, [M6.4C checkpoint](../testing/M6_4C_DUAL_MOTOR_ENCODER_POWERED.md),
[M7.1A audit](../testing/M7_1A_ENCODER_CALIBRATION_BENCH.md),
[dated progress](../testing/M6_4C_POWERED_DUAL_PROGRESS.md),
[M6.4B](../testing/M6_4B_DUAL_MOTOR_ENCODER_VM_OFF.md),
[audit02/12](M6_STM32_MOTOR_BRINGUP_AUDIT.md#hàng-đã-có-và-số-đo-thật),
[Hand D4.1C](../../firmware/esp32_hand/components/hand_gesture/README_D4_1C.md).
Không đặt mua lại linh kiện đã có. Các dòng chưa rõ phải kiểm kê/đối chiếu đơn
hàng trước chuyển thành danh sách mua; không chọn model cảm biến mới trong task này.

## OWNED / IN USE

| Linh kiện | Số lượng đã xác nhận | Trạng thái / giới hạn |
|---|---:|---|
| STM32F407VET6 / STM32_F4VE | 1 | OWNED / IN USE, điều khiển trung tâm và bench |
| ESP32 | 2 | OWNED / IN USE ở Hand/Bridge; chưa full-system motion acceptance |
| GA12-N20 có encoder | 2 | OWNED / IN USE, motor A=RIGHT/B=LEFT đã gá đối diện trên chassis; A→TIM2/B→TIM3, low-level electrical meaning giữ nguyên |
| Bánh dẫn động | 2 | OWNED, khoảng43mm theo inventory; tài liệu supplier trước ghi44mm, đường kính thực chưa đo |
| TB6612FNG | 1 | OWNED / IN USE; dual-load/current/thermal adequacy chưa xác minh |
| GreatPower 2S1P 2000mAh | 1 | OWNED / IN USE trong hệ nguồn; receipt pin đã xác nhận, không còn pending |
| LM2596 | 1 | OWNED / IN USE; output khoảng5V không tải, không chứng minh tải hai motor |
| Công tắc ngắt nguồn chính | 1 | OWNED / IN USE, đã lắp; chưa chứng minh là interlock/E-stop độc lập hoặc bảo vệ quá dòng |
| USB Logic Analyzer | 1 | OWNED / IN USE, đã quan sát dynamic/opposite-phase B; HIGH3.29V/LOW≈0.01V reported, topology chưa rõ |
| Inline fuse và holder | Đã lắp trước M7.4 Stage B theo operator | Không gán rating3A từ mô tả cũ; type/location/coordination/dynamic adequacy chưa xác minh; trước Stage B chưa từng lắp |
| Bulk electrolytic capacitor | 1 được ghi nhận | OWNED / IN USE,470µF/16V gần TB6612 VM/GND; transient response chưa đo |
| ST-LINK | 1 | OWNED / IN USE trong các lượt SWD do vận hành thủ công |
| Hand IMU MPU6050/GY-521 | Ít nhất1 theo D4.1 | OWNED / IN USE theo hardware mapping/calibration; không cần mua lại chỉ vì danh sách cũ chưa cập nhật |
| Gá motor | Có ghi đã nhận cùng hai bánh/gá ở audit02/12 | OWNED theo ghi nhận cũ; số lượng gá rời, độ vừa khung hiện tại STATUS UNVERIFIED, đối chiếu trước mua thêm |
| STBY external10kΩ / điện trở series1kΩ | Đã dùng trong bench | IN USE; tổng tồn kho điện trở chưa kiểm kê, giữ STBY pull-down |

## ORDERED / PENDING DELIVERY và STATUS UNVERIFIED

| Hạng mục | Phân loại thực tế | Cách xử lý tồn kho/đơn hàng |
|---|---|---|
| Đơn pin | OWNED / received | Cập nhật thành GreatPower ở bảng trên; không yêu cầu mua lại |
| DSN6000AUD | STATUS UNVERIFIED | Repo chỉ ghi chưa xác nhận nhận hàng; tình trạng đặt/đang giao chưa đủ bằng chứng. Không coi có sẵn, không tự đặt lại |
| Đơn hàng khác | Chưa có đơn ORDERED / PENDING DELIVERY nào được xác nhận trong nguồn đã đọc | Kiểm thông tin đơn trước gán trạng thái này |
| Passive caster/support wheel1 chiếc | STATUS UNVERIFIED | Giữ trong thiết kế; kiểm bánh có sẵn có phù hợp làm caster không, không mặc định bánh đo cũ đã có |
| Chassis/frame và vật liệu | Chassis motor mounting đã xác nhận; hoàn thiện/geometry STATUS UNVERIFIED | A RIGHT/B LEFT; không suy ra caster hoàn chỉnh hoặc ground-motion validation |
| Cảm biến khoảng cách trước/sau2 chiếc | STATUS UNVERIFIED | Chưa xác nhận receipt/model/interface; không chốt model/GPIO |
| Dây, terminal blocks/connectors và tụ dự phòng | STATUS UNVERIFIED | Bulk470µF/16V đã lắp không chứng minh đủ tồn kho/rating toàn mô hình |
| Ốc, đai ốc, standoffs | STATUS UNVERIFIED | Kiểm kê theo gá/khung thực |
| Bộ sạc Li-ion2S phù hợp | STATUS UNVERIFIED | Chưa có xác nhận sở hữu/tương thích; không mặc định LM2596 là bộ sạc |
| Fuse dự phòng /giải pháp bảo vệ dòng bổ sung | STATUS UNVERIFIED | Fuse đã lắp trước Stage B; chọn bổ sung/thay sau đánh giá nguồn/dây/startup và rating thực tế |

## TO PURCHASE — nhu cầu bổ sung sau đối chiếu tồn kho

Danh sách dưới là nhu cầu/candidate có điều kiện, không xác nhận đã thiếu trong
kho và không thay thế source-protection assessment:

| Candidate / số lượng mục tiêu | Điều kiện đưa vào đơn mua |
|---|---|
| Passive caster1 | Chưa có bánh đỡ phù hợp sau kiểm kê |
| Gá GA12-N20 đủ2 | Gá đã nhận thiếu số lượng hoặc không phù hợp khung; không mua lại mặc định |
| Vật liệu chassis | Chốt kích thước theo hai bánh, caster và vị trí board/nguồn |
| Cảm biến trước/sau đủ2 | Kiểm receipt/interface/vùng phủ rồi chọn model |
| Hand IMU1 nếu thiếu | D4.1 đã có IMU; chỉ bổ sung khi kiểm kê cho thấy cần thay/thêm |
| DC fuse + holder hoặc giải pháp bảo vệ quá dòng phù hợp | Đã lắp trước Stage B; kiểm rating/coordination và nguồn trước loaded/ground; không mặc định cần mua trùng |
| Tụ điện phân470µF, rating≥16V | Đã lắp470µF/16V gần driver; kiểm số lượng/rating và nhu cầu trước bổ sung |
| Dây nguồn mềm, dây tín hiệu, terminal blocks/connectors | Chọn tiết diện/rating, chiều dài/số lượng theo đường dòng và lắp đặt |
| Ốc/đai ốc/standoffs | Theo bản gá/khung thực |
| Nguồn/buck phù hợp | Chỉ nếu LM2596/pack hiện tại không đáp ứng kiểm chứng tải/bảo vệ; kiểm DSN6000AUD trước mua module khác |
| Bộ sạc2S phù hợp | Nếu chưa có hoặc bộ hiện tại không tương thích pack |

## REMOVED FROM CURRENT DESIGN

AS5600 measuring-wheel sensor; nam châm riêng; gá AS5600; cơ cấu đo bánh độc lập;
cơ cấu ép/lò xo duy trì tiếp xúc; phụ kiện I2C và linh kiện chỉ phục vụ nhánh đo
độc lập. Bỏ nhu cầu mua/tích hợp các mục này, không suy đoán tình trạng sở hữu.
**Passive caster được giữ. I2C dùng cho Hand IMU và module khác được giữ.**

## Wiring và nguồn hiện hành

| Net | MCU / cấu hình hiện có | Phạm vi kiểm chứng |
|---|---|---|
| AIN1/AIN2 | PD0/PD1 | Các checkpoint motor A trước |
| BIN1/BIN2 | PD3/PD4 | M6.4C powered B; M7.1A mounted wheel B LEFT, sign+1, chưa ground-motion validation |
| Shared STBY | PD2 + external10kΩ xuống GND | VM-OFF endpoint≈0V; giữ pull-down |
| PWMA/B | PD12/PD13 AF2 TIM4_CH1/2 | Profile PSC0/ARR799,20kHz cấu hình; waveform chưa đo |
| Encoder A | PA0/PA1 AF1 TIM2,32bit | M6.3C real counts; hiện nối A |
| Encoder B | PA6/PA7 AF2 TIM3,16bit | M6.4C real B count/direction và16bit zero crossing observed |
| Real B analyzer preliminary phase | C1/C2→Logic Analyzer CH1/CH2 qua series1kΩ trước real TIM3 phase | LOW≈0.01V/HIGH3.29V reported; dynamic/opposite phase observed, topology chưa xác minh |

M7.1A mounted-wheel mapping: A RIGHT command/encoder normalization−1, B LEFT+1;
A electrical FORWARD wheel vehicle-backward, B electrical FORWARD vehicle-forward.
NominalCPR1400 mỗi motor provisionally corroborated bằng góc quan sát/count, không
đo chính xác. Mapping/nominal phục vụ M7.1B/M7.2/M7.3 sau; không đổi pin/wiring,
không xác nhận whole-vehicle forward/pivot trên đất, không bổ sung linh kiện.
Unloaded single-motor runs tới4000ms không chứng nhận continuous-load/thermal
hoặc source-current adequacy; giữ power/source gate và unresolved A nonrotation.

Không gán header index/GPIO mới. Nhánh I2C riêng cho AS5600 loại khỏi kế hoạch,
không giải phóng hoặc tái gán firmware pin/bus đang dùng trong task tài liệu.

Pack supplier quảng cáo overcharge/overdischarge/short-circuit protection; không
mô tả pack hoàn toàn không bảo vệ. Discharge overcurrent/threshold, continuous
current và protection toàn đường motor chưa xác minh. Fuse đã lắp trước M7.4 Stage B theo operator; M6–M7.3 và Stage A chưa có fuse;
switch,470µF/16V near VM/GND được ghi nhận đã lắp trước powered commands; chưa đo
fuse coordination/transient response hoặc chứng nhận bảo vệ toàn đường.
Nguồn≈7V/6.8mA qua1kΩ trước đây và output5V không tải không chứng minh startup/
stall hoặc dual-load capability. Main switch không tự thay thế overcurrent
protection. Giữ source-protection gate và deviation M6.3C; không tiến hành powered
motion mới dựa trên danh sách BOM này.
