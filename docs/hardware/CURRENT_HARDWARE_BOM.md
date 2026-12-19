**19December — cập nhật operator: hai motor hiện tại định mức12V.**
Li-ion2S7.4V2000mAh, LM2596 đang chỉnh5V, fuse3A được xác nhận. B rewiring từng bước
được yêu cầu; bước1 mới hướng dẫn tách buck OUT+ khỏi motor cutoff khi mọi nguồn
rời và rail0V. Chưa có receipt hoàn tất hoặc VM/external logic connection. Mốc6V,
400mA/95mA và300RPM của supplier trong record cũ không mô tả winding12V hiện tại.
[Thao tác hiện tại và các điểm còn thiếu](M10_POWER_MIGRATION_A_TO_B.md).

**19December — A hiện tại được operator xác nhận; B đang review, chưa đấu.**
A: battery→fuse3A→LM2596→motor cutoff→TB6612 VM. STM32/Bridge hiện dùng USB laptop.
Yêu cầu B: battery→fuse→motor cutoff→VM trực tiếp; LM2596 chuyển sang nguồn logic,
Hand độc lập. [Compatibility và từng bước](M10_POWER_MIGRATION_A_TO_B.md).
Chưa xác nhận max pack/board input/USB isolation/current-thermal ở cấu hình mới;
VM giữ rời, không firmware change hoặc ground approval. Các record bên dưới giữ
nguyên theo thời điểm; không lấy chúng làm bằng chứng B đã triển khai.

> Update10/12/2026: M6–M7.3 và M7.4 Stage A không có cầu chì ngoài;
> operator xác nhận đã lắp fuse trước M7.4 Stage B. Rating/type/coordination chưa
> xác minh. [Timeline/gate hiện hành](POWER_PROTECTION_STATUS.md).

# Phần cứng, BOM và danh sách mua hiện hành

10/12/2026 · [Design decision](../architecture/DESIGN_DECISIONS.md) ·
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
| GY-530 VL53L0X, Stem A-Z | 2 | OWNED / received, operator xác nhận10/12/2026; PCB cùng hình dạng/pinout, operator đọc CJVL53LxX V2 (một ký tự chưa rõ); IC phụ10 chân chưa đọc mã/chưa biết chức năng; header6 chân chưa hàn, chưa cấp nguồn/I2C test; dự kiến trước/sau, điện/interface chưa verified |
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

## M8.1 — Hai module VL53L0X: confirmed hardware, proposed interface

10/12/2026 · Nguồn: operator xác nhận và ảnh trong conversation. Đã có đủ2
module, nhãn VCC/GND/SCL/SDA/GPIO1/XSHUT; chưa hàn header, cấp nguồn hoặc đo.
IC phụ mặt sau có10 chân theo operator, chưa đọc marking/chưa xác định chức năng.
Không gán tên regulator/level shifter từ số chân. PCB operator đọc CJVL53LxX V2,
một ký tự chưa rõ; không suy ra schematic hay mức điện từ tên thương mại.

**PROPOSED, chưa phải wiring đã duyệt:** VCC module3.3V; I2C1 ban đầu100kHz;
GPIO1 không nối, polling data-ready theo lịch, không busy-wait cả chu kỳ ranging.
XSHUT open-drain/no internal pull: LOW=shutdown, release=nhả để pull-up ngoài
đưa lên rail đã xác minh; không push-pull HIGH, không kéo lên5V hay tự thêm
pull-up3.3V. Mỗi XSHUT dùng pull-up onboard nếu đã xác minh đúng rail; nếu thiếu,
candidate10kΩ lên rail sensor phù hợp, chỉ sau xác định điểm nối/điện áp.
Open-drain không sửa được pull-up sai rail. Nếu thiếu pull-up và chưa có điểm
rail phù hợp đã xác minh thì dừng chốt wiring, không mặc định nối lên3.3V.

| Header module (theo nhãn operator) | Front | Rear | Điều kiện |
|---|---|---|---|
| 1 VCC | Logic3.3V | Cùng logic3.3V | Xác minh regulator/dropout và khả năng cấp dòng; không dùng VM |
| 2 GND | Common logic GND | Cùng GND | VM rời vật lý |
| 3 SCL | PB8 trên J3 phải, I2C1_SCL AF4 | Cùng PB8 | Shared nRF IRQ; socket phải không có tải xung đột, pull-ups/mức điện verified |
| 4 SDA | PB9 trên J3 phải, I2C1_SDA AF4 | Cùng PB9 | Không tự thêm pull-up trước audit |
| 5 GPIO1 | Không nối | Không nối | Polling ban đầu |
| 6 XSHUT | PC4 trên J2 trái, open-drain | PC5 trên J2 trái, open-drain | PC5 shared touch PEN; kiểm tải/pull-up onboard, rail riêng của module |

MCU STM32F407VET6/LQFP100: PB8/PB9 là package pins95/96; PC4/PC5 pins33/34,
**không phải số chân header board**. Không thấy ứng dụng/.ioc/profile chiếm các
chân này; đoạn PC4/PC5 trong vendor system code thuộc STM32F446/ExtSDRAM,
không active trên cấu hình F407 hiện có. Operator xác nhận bốn GPIO được đưa ra
header, PC4/PC5 ngay dưới PA6/PA7, không thấy dây ngoài; continuity/loading chưa đo.
Giữ USART2 PA2/3, SWD PA13/14, PA5 diagnostic, TIM2 PA0/1, TIM3 PA6/7,
TIM4 PD12/13 và PD0..4. Không đổi clock/IRQ/.ioc; I2C HAL hiện chưa được bật/copy.
[ST DS8626, pin definitions/AF](https://www.st.com/resource/en/datasheet/stm32f407ve.pdf).

Audit onboard theo [schematic tham chiếu, trang1, date2016-01-05](https://stm32-base.org/assets/pdf/boards/original-schematic-STM32F407VET6-STM32_F4VE_V2.0.pdf):
PB8→NRF_IRQ→socket JP2; PC5→T_PEN→R17 ghi1.5kΩ nối tiếp→J1 PEN.
R17 không phải pull-up. Không thấy tải LED/button hay pull-up riêng trên bốn net
này trong schematic; socket trống không tự tạo xung đột, nhưng actual population/
revision chưa được chứng minh chỉ bằng tên board. Giữ allocation nếu nRF/TFT không
gắn thiết bị và không có tải/pull-up ngoài ý muốn. Không đổi GPIO khi chưa review.
[Bảng pin công khai](https://stm32-base.org/boards/STM32F407VET6-STM32-F4VE-V2.0.html)
và số vị trí J2/J3 vẽ trong schematic lệch nhau; không chốt numeric header index.
Ưu tiên nhãn GPIO trên board và đo; không đồng nhất package pin với header pin.

Bare chip: AVDD2.6..3.5V; I/O không5V-tolerant, absolute maximum3.6V không là
mức thiết kế. 2V8 mode yêu cầu HIGH bằng AVDD. Ranging typ19mA/peak40mA là chip,
không phải phép đo module. VCC3.3V chỉ là candidate tới khi nhận dạng regulator,
pull-ups, đo rail thực và kiểm ngưỡng I/O STM32.
[ST DS11555 §§2.4,5](https://www.st.com/resource/en/datasheet/vl53l0x.pdf).
Bus trực tiếp pull-up2.8V có thể đáp ứng ngưỡng CMOS bảo thủ0.7×3.3=2.31V của
STM32 cấp3.3V; vẫn phải kiểm LOW, rail và cạnh thực. Nếu có shifter, audit cả
host-side và sensor-side; không nối pull-up3.3V trực tiếp vào chip AVDD2.8V chỉ
dựa vào absolute maximum. XSHUT chỉ được nhả HIGH khi rail sensor đã có nguồn.

**Địa chỉ dự kiến:** default/front/rear 7-bit0x29/0x30/0x31; HAL DevAddress
lần lượt0x52/0x60/0x62 cho cả read và write; HAL tự xử lý R/W. Dịch trái đúng
một lần tại ranh giới adapter, kiểm quy ước API sensor được chọn trước tích hợp.
[HAL1.8.5 I2C contract](https://github.com/STMicroelectronics/stm32f4xx-hal-driver/blob/v1.8.5/Src/stm32f4xx_hal_i2c.c).

**Quy trình DMM đề xuất, chưa thực hiện; VM luôn rời:**

1. Tất cả nguồn/USB/SWD rời, sensor chưa nối STM32. Kiểm header/mối hàn; đo
   VCC–GND sau khi tụ ổn định. Không coi beep ban đầu là chập, không đo Ω khi có nguồn.
2. Trên STM32, kiểm socket nRF và TFT không gắn tải; đo PB8→IRQ (nhánh trực tiếp),
   PC5→PEN (có thể qua R17≈1.5kΩ theo reference), bốn GPIO→3V3/GND để tìm tải bất
   thường. Mạch MCU/ESD ảnh hưởng Ω; không yêu cầu OL tuyệt đối/không dùng beep để
   phủ nhận nhánh R17. Không chọc chân MCU nhỏ nếu không có dụng cụ phù hợp.
3. Trên từng sensor, ghi R(SCL,VCC), R(SDA,VCC), R(XSHUT,VCC), và tới GND; đổi chiều
   que đo khi kết quả bất đối xứng. Nếu nhận dạng được tụ/rail nội, ghi thêm rail đó;
   chưa biết rail thì đánh dấu UNKNOWN, không dò chân IC10 chân bằng phỏng đoán.
4. Sau review, cấp riêng một module từ nguồn3.3V có giới hạn dòng, chưa nối STM32;
   que đen GND, thang DC V. Ghi VCC, SCL, SDA, XSHUT; chỉ đo rail sensor khi điểm đo
   đã nhận dạng. Không suy ra AVDD từ HIGH header hoặc gọi IC10 chân là LDO.
5. Nếu cần phân biệt pull-up với floating, dùng tải thử10kΩ xuống GND từng signal,
   tắt nguồn khi lắp/tháo. Ghi V_open/V_loaded; nếu mạng thuần trở, R_thevenin≈
   10kΩ×(V_open/V_loaded−1). Đây là ước lượng mạng nhìn từ header, không xác định
   loại IC/rail bên trong; MOSFET/driver có thể làm công thức không áp dụng.
6. XSHUT: khi HIGH/pull-up đã hợp lý, thử kéo LOW qua1kΩ xuống GND trên module
   cô lập; ghi mức LOW rồi nhả về HIGH. Không kéo xuống đủ thấp thì dừng kiểm tra
   topology, không nối tắt/thử điện áp cao hơn. DMM chỉ xác minh điện, chưa chứng
   minh shutdown/I2C/address hoặc không có xung; chức năng chờ M8.2.

Gate nối STM32: xác minh rail sensor và HIGH/LOW phù hợp, bus không bị giữ LOW,
hai module có mạng pull-up tương thích (chỉ tính song song trên cùng rail), XSHUT
không bị kéo lên rail sai và PC5 không có nguồn pull-up từ TFT. Chưa chốt nếu AVDD/
topology còn không đủ căn cứ; không tăng VCC lên5V để thử. Ngắt nguồn trước đấu nối.

**M8.2 plan, chỉ sau M8.1 review:** (1) cấp3.3V có giới hạn dòng cho từng module
riêng, chưa nối GPIO; kiểm rail sensor, XSHUT/SCL/SDA HIGH rồi mới nối STM32.
(2) Từng sensor riêng: default0x29, nhận dạng, init, polling có timeout; lưu mm,
range status, sample timestamp và lỗi. Dùng timing budget mặc định trước tối ưu.
(3) Dual: đầu ra motor inhibit; kéo cả XSHUT LOW trước I2C, nhả Front/chờ boot
có deadline/đổi0x30/xác nhận, sau đó Rear→0x31/xác nhận. Kiểm0x29 không ACK khi
hoàn tất; ACK không thay phép đọc nhận dạng/dữ liệu. Mỗi sensor có context riêng.
[ST AN4846](https://www.st.com/resource/en/application_note/an4846-using-multiple-vl53l0x-in-a-single-design-stmicroelectronics.pdf).
(4) Thử riêng front/rear, out-of-range, mất sensor, MCU-only reset và sensor reset
có kiểm soát; lỗi/địa chỉ bất thường→inhibit cả hai, invalidate dữ liệu và phục
hồi cả cặp qua XSHUT với deadline, không retry vô hạn/không auto-resume motion.
Không hot-plug dây nguồn/I2C để tạo lỗi; ghi log ngắn, không thêm framework lớn.

**Hardware chưa thực hiện:** hàn/wiring, power measurements, I2C, sensor driver,
STM32 sensor build/flash hoặc hardware PASS. Hai core C thuần đã CODE WRITTEN /
HOST TESTED trong [M8 software-first closeout](../testing/M8_SOFTWARE_FIRST_CLOSEOUT.md);
không xác nhận điện hoặc phần cứng từ mock. Chưa có mỏ hàn; tạm hoãn bring-up,
ưu tiên M9 HAND với VM rời, quay lại M8 hardware sau nhánh HAND và có dụng cụ hàn.
VM luôn rời trong M8 và initial sensor tests. MOTOR-STARTUP-01,
PI Kp4/Ki10, cap200‰ và timeout440ms giữ nguyên; full powered integration vẫn bị chặn.
