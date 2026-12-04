# Phần cứng, BOM và danh sách mua hiện hành

04/12/2026 · [Design decision](../architecture/DESIGN_DECISIONS.md) ·
[Roadmap](../architecture/IMPLEMENTATION_ROADMAP.md) · [Status](../../PROJECT_STATUS.md).

## Cách phân loại và căn cứ tồn kho

OWNED = đã có; IN USE = đang dùng trong cấu hình đã ghi; ORDERED / PENDING
DELIVERY = có xác nhận đặt nhưng chưa nhận; TO PURCHASE = cần bổ sung sau kiểm
kê/chọn rating; STATUS UNVERIFIED = chưa đủ dữ liệu tồn kho/đơn hàng; REMOVED
FROM CURRENT DESIGN = không còn phục vụ thiết kế hiện hành, không hàm ý đã vứt bỏ.
Một linh kiện có thể vừa OWNED vừa IN USE; sở hữu không chứng minh suitability.

Căn cứ: cập nhật phần cứng04/12, [M6.4C progress](../testing/M6_4C_POWERED_DUAL_PROGRESS.md),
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
| GA12-N20 có encoder | 2 | OWNED / IN USE, motor A/B nối driver; encoder B chỉ nối analyzer ở cấu hình M6.4C hiện tại |
| Bánh dẫn động | 2 | OWNED, khoảng43mm theo inventory; tài liệu supplier trước ghi44mm, đường kính thực chưa đo |
| TB6612FNG | 1 | OWNED / IN USE; dual-load/current/thermal adequacy chưa xác minh |
| GreatPower 2S1P 2000mAh | 1 | OWNED / IN USE trong hệ nguồn; receipt pin đã xác nhận, không còn pending |
| LM2596 | 1 | OWNED / IN USE; output khoảng5V không tải, không chứng minh tải hai motor |
| Công tắc ngắt nguồn chính | 1 | OWNED / IN USE, đã lắp; chưa chứng minh là interlock/E-stop độc lập hoặc bảo vệ quá dòng |
| USB Logic Analyzer | 1 | OWNED / IN USE, encoder B static LOW qua series1kΩ; dynamic/HIGH chưa đo |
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
| Chassis/frame và vật liệu | STATUS UNVERIFIED | Khung chưa hoàn chỉnh; kích thước/lỗ gá/track width còn mở |
| Cảm biến khoảng cách trước/sau2 chiếc | STATUS UNVERIFIED | Chưa xác nhận receipt/model/interface; không chốt model/GPIO |
| Bulk capacitor, dây, terminal blocks/connectors | STATUS UNVERIFIED | Bench có dây không chứng minh đủ số lượng/rating cho mô hình hoàn chỉnh |
| Ốc, đai ốc, standoffs | STATUS UNVERIFIED | Kiểm kê theo gá/khung thực |
| Bộ sạc Li-ion2S phù hợp | STATUS UNVERIFIED | Chưa có xác nhận sở hữu/tương thích; không mặc định LM2596 là bộ sạc |
| Fuse/fuse holder hoặc bảo vệ dòng ngoài | Chưa lắp fuse ngoài; tồn kho STATUS UNVERIFIED | Đánh giá giải pháp nguồn toàn tuyến và rating trước mua/lắp |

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
| DC fuse + holder hoặc giải pháp bảo vệ quá dòng phù hợp | Chọn theo dây, startup/load và nguồn; không chốt dòng fuse khi chưa có dữ liệu |
| Tụ điện phân470µF, rating≥16V | Kiểm tụ/rating trên module và tồn kho trước bổ sung bulk decoupling |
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
| BIN1/BIN2 | PD3/PD4 | M6.4B logical command; chưa powered B |
| Shared STBY | PD2 + external10kΩ xuống GND | VM-OFF endpoint≈0V; giữ pull-down |
| PWMA/B | PD12/PD13 AF2 TIM4_CH1/2 | Profile PSC0/ARR799,20kHz cấu hình; waveform chưa đo |
| Encoder A | PA0/PA1 AF1 TIM2,32bit | M6.3C real counts; hiện nối A |
| Encoder B | PA6/PA7 AF2 TIM3,16bit | M6.4B simulated only; real B **chưa nối** TIM3 |
| Real B hiện tại | C1/C2→Logic Analyzer CH1/CH2 qua series1kΩ | Static LOW0.01V; HIGH/dynamic/topology chưa xác minh |

Không gán header index/GPIO mới. Nhánh I2C riêng cho AS5600 loại khỏi kế hoạch,
không giải phóng hoặc tái gán firmware pin/bus đang dùng trong task tài liệu.

Pack supplier quảng cáo overcharge/overdischarge/short-circuit protection; không
mô tả pack hoàn toàn không bảo vệ. Discharge overcurrent/threshold, continuous
current và protection toàn đường motor chưa xác minh, không có fuse ngoài đã lắp.
Nguồn≈7V/6.8mA qua1kΩ trước đây và output5V không tải không chứng minh startup/
stall hoặc dual-load capability. Main switch không tự thay thế overcurrent
protection. Giữ source-protection gate và deviation M6.3C; không tiến hành powered
motion mới dựa trên danh sách BOM này.
