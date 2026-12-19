# M10 — cấu hình B: lắp một lượt, kiểm điện gộp

19/12/2026. **Operator xác nhận cả hai GA12-N20 định mức12V, pack Li-ion2S7.4V
2000mAh, buck đang chỉnh5V, fuse3A; yêu cầu hoàn tất rewiring trong một lượt,
gộp các kiểm điện thiết yếu.** Đây là
operator-confirmed specifications, không phải dòng/nhiệt hoặc số đo mới. Record
6V/HS2408V trong audit trước giữ nguyên như lịch sử; không áp lên motor12V hiện tại.
**A là đấu nối cuối được xác nhận; B chưa có completion receipt/chưa cấp VM/chưa
hardware-verified.** Không suy yêu cầu migration thành
approval chạy motor/ground. Không sửa firmware/Voice/guards, không build/flash/reset.

## Cấu hình và điều gì thay đổi

A hiện tại: battery→fuse3A→LM2596≈5V→motor cutoff→TB6612 VM. STM32 và Bridge đang
USB laptop; Hand giữ nguồn độc lập. Đây là current wiring report, chưa đo lại rail.

B mục tiêu; bảng dưới cho phép lắp harness khi mọi nguồn rời. **VM và hai đầu cấp
5V cho board giữ rời đến đúng bước kiểm tương ứng; chưa có completion receipt**:

```text
Battery+ → fuse → distribution
                 ├─ motor cutoff → TB6612 VM [GIỮ RỜI VẬT LÝ]
                 └─ LM2596 IN+ → regulated logic rail → STM32 / Bridge
Battery− → return/common reference của driver, buck, STM32 và Bridge
Hand: nguồn riêng, không đấu rail nguồn Hand vào nhánh mới
```

Logic branch dự kiến lấy sau fuse, trước motor cutoff để cắt motor không làm mất
controller/STOP logging. Main isolation khi thao tác là rút pack; không coi motor
cutoff là cắt toàn bộ mô hình. GND/return phải đối chiếu actual module; không suy
nối IN−/OUT− từ tên LM2596. Giữ wiring motor A RIGHT/B LEFT, GPIO/UART/encoders,
TB VCC3.3V và external10k STBY pull-down như cấu hình đã verified.

Chuyển VM từ5V sang raw pack thay điện áp xung và khả năng cấp dòng, dù PWM cap
không đổi. Giới hạn/current protection của buck sẽ không còn nằm trên motor path.
Không gọi fuse3A là giới hạn dòng tức thời hoặc bảo vệ chắc chắn từng driver channel.
Historical motion PASS vẫn đúng scope cũ; không tự chuyển thành powered B PASS.

## Compatibility review dựa trên nguồn thật

| Hạng mục | Đã xác minh | Chưa biết / kết luận |
|---|---|---|
| Motor | Operator xác nhận hiện tại cả hai GA12-N20 định mức12V | Pack2S đầy8.4V (nếu4.2V/cell) thấp hơn nominal12V; không cần boost lên12V để rewiring này. Dòng stall/thermal/speed của winding12V chưa biết; không dùng400mA/95mA/300RPM của supplier6V cho motor hiện tại. Không thay encoder/GPIO/firmware từ việc sửa record điện áp |
| Battery | Operator xác nhận Li-ion2S7.4V2000mAh; số đo~7V là lịch sử | Lập budget full2S8.4V cho cell4.2V; actual charge-limit/charger suitability và điện áp hiện tại chưa đo/xác minh. Không coi7.4V là max hoặc dùng quảng cáo4A làm dòng pack đã verified |
| TB6612FNG | VM operating2.5–13.5V;1.0A H-bridge operating (VM≥4.5V,without PWM); absolute average1.2A/ch, peak3.2A chỉ single10ms,2A pulse20ms duty≤20% |8.4V phù hợp VM operating ở mức IC; module/tụ/dây/thermal/current thực chưa được xác nhận. Peak không phải continuous rating hay current limit; fuse3A không thay review này |
| LM2596 | Operator xác nhận output hiện chỉnh5V; TI hỗ trợ regulated5V/adjustable, IC có current-limit/thermal protection |5V logic chưa nối/loaded rail chưa verified.3A IC không chứng minh module cụ thể cấp3A ổn định; cần kiểm output trước board, loaded rail và nhiệt, headroom ở pin thấp. Không nối OUT+ vào3V3 |
| STM32 | Board retained STM32_F4VE/F407VET6; original reference schematic có5V input→AMS1117-3.3, USB VBUS cùng5V net | Reference không xác minh revision/population của board thật. Chờ ảnh/chân nguồn; không dùng giới hạn MCU hoặc regulator để cấp raw pack vào board. Chưa duyệt external input pin |
| Bridge | Retained carrier ESP32-CP2102-TypeC-D, ESP-32D; chưa có đúng carrier schematic. Espressif DevKitC reference có5V/GND input và cấm simultaneous supply options | CP2102/ESP32 không định danh power topology của clone Type-C. Chờ actual carrier/regulator/input labels; chưa duyệt VIN/5V hay dual USB/external |

Nguồn đọc trực tiếp19December:
- [Supplier bộ HS2408V](https://hshop.vn/bo-dong-co-dc-servo-ga12-n20-kem-ga-bat-va-banh-xe-v2-43mm),
  [motor đi kèm](https://hshop.vn/dong-co-dc-giamtoc-ga12-n20-encoder).
- [Toshiba TB6612FNG, operating/absolute ratings và input thresholds](https://toshiba.semicon-storage.com/info/datasheet_en_20141001.pdf?did=10660).
- [TI LM2596](https://www.ti.com/lit/ds/symlink/lm2596.pdf).
- [TI Li-ion charger reference4.2V/cell](https://www.ti.com/lit/ds/symlink/bq24133.pdf):
  chỉ căn cứ cho phép tính conditional2S8.4V, không phải charger/pack đang sở hữu.
- [Original STM32_F4VE schematic, sheet1](https://stm32-base.org/assets/pdf/boards/original-schematic-STM32F407VET6-STM32_F4VE_V2.0.pdf):
  đọc cả sơ đồ; chỉ là reference cần khớp board thật, không phải schematic của ST dev-board.
- [Espressif DevKitC power options](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32/esp32-devkitc/user_guide.html):
  reference, không áp pinout/power isolation lên clone chưa xác minh.
- [Retained motor audit](M6_2A_ENCODER_BRINGUP_AUDIT.md),
  [wiring/power history](POWER_PROTECTION_STATUS.md).

## Quy tắc giữ trong migration

- VM rời vật lý xuyên suốt rewiring. Tắt/rời pack, USB và nguồn SWD trước chạm/đổi dây;
  không đo continuity/ohm trên mạch đang có nguồn. Không short pin để xả tụ.
- Không cấp USB và external logic đồng thời tới khi actual power path được chứng minh
  cho phép. Không coi cáp USB là data-only hoặc chân ST-Link là sense-only khi chưa rõ.
  Không cắt/độ cáp hoặc bỏ isolation theo phỏng đoán; không tạo đường cấp ngược qua UART/IO.
- Encoder và TB VCC giữ rail3.3V đã dùng; tuyệt đối không chuyển sang raw VM. TB VIH
  tối thiểu0.7VCC: nâng VCC lên5V sẽ làm3.3V GPIO không còn đảm bảo HIGH.
- Giữ bypass/bleeder/STBY hiện có theo inventory thật; VM10k bleeder khác STBY10k.
  Bulk470µF trước đây đã tháo, chưa tự coi được lắp lại. Kiểm rating linh kiện theo
  pack maximum và transient trước khi nối VM; không biến15V absolute max thành target.
- Không stall motor để “đo nhanh” dòng. Không chỉnh PI/PWM/deadline cho wiring mới
  trước khi có defect thật và review. STOP/authority/fault latching giữ nguyên.

## Bảng đấu cấu hình B — lắp khi pack/USB/SWD power đều rời

D+ là điểm chia **sau fuse**, trước motor cutoff. GND là điểm chia return chắc chắn;
không đưa dòng motor qua chân GND STM32/Bridge hoặc breadboard/USB. Không đổi dấu
motor/encoder để chỉnh hướng. Bảng mô tả net, không đoán vị trí header của board.

| Từ | Đến | Ghi chú khi lắp |
|---|---|---|
| Battery+ | Fuse3A→D+ | Giữ fuse gần battery+; rating dây/holder/cutoff và branch adequacy chưa tự PASS |
| D+ | Motor cutoff IN | Bỏ dây cũ từ LM OUT+ đến cutoff; không còn buck trên nhánh motor |
| Motor cutoff OUT | Dây tới TB6612 VM | **Đầu tại driver vẫn rời vật lý, cách điện** xuyên suốt các kiểm dưới |
| D+ | LM2596 IN+ | Logic không đi qua motor cutoff |
| Battery− | Điểm GND/return chung | Driver power-return đi riêng về điểm chia, không qua board logic |
| LM IN−, LM OUT−, TB GND/PGND | GND chung | Xác minh module buck common-negative khi không nguồn; giữ đúng signal reference |
| LM OUT+ | Nhánh5V tới STM32 **5V input đã xác minh** | Chuẩn bị dây nhưng chưa cắm. Reference F4VE có5V input; actual board vẫn cần khớp pin/topology |
| LM OUT+ | Nhánh5V tới Bridge **5V/VIN input đã xác minh chấp nhận5V** | Chuẩn bị dây nhưng chưa cắm. Không đoán từ chữ ESP32/CP2102; không cấp5V vào3V3 |
| STM32 GND, Bridge GND | GND chung | Common reference UART/driver; không tự song song output regulator3V3 của hai board |
| Rail STM323V3 đã dùng | TB VCC và encoder VCC hiện có | Giữ nguồn logic/encoder3.3V; không lấy từ raw pack, VM hoặc đổi sang buck5V |
| TB AO1/AO2, BO1/BO2 | Cặp dây motor A RIGHT/B LEFT đang có | Giữ nguyên thứ tự dây đã verified |
| STM32 PD0/PD1; PD3/PD4 | AIN1/AIN2; BIN1/BIN2 | Không đổi GPIO/direction |
| STM32 PD12/PD13 | PWMA/PWMB | Không đổi PWM/configuration |
| STM32 PD2 | STBY; external10k STBY→GND | Giữ pull-down, không tie HIGH |
| Encoder A C1/C2; B C1/C2 | PA0/PA1; PA6/PA7 | Giữ AB/VCC/GND và normalized signs |
| Bridge GPIO17 TX; GPIO16 RX | STM32 PA3 RX; PA2 TX | UART giữ nguyên; common GND; không cấp ngược board chưa có nguồn qua IO |
| VM-side bleeder/bypass hiện có | Driver VM–GND, sau cutoff | Giữ đúng phía driver, kiểm rating theo full pack.10k bleeder khác10k STBY; không tự coi extra470µF đã lắp lại |
| Hand | Nguồn riêng hiện có | Không nối rail Hand vào nguồn mới; radio không cần dây GND tới chassis |

## Kiểm gộp — không đo lặp qua từng dây

**1. Trước cấp bất kỳ nguồn:** mọi supply rời/tụ đã xả; một lượt đối chiếu bảng,
polarity, mối nối chắc/không sợi đồng hở, fuse/cutoff, common GND; kiểm không có short
bền vững trên rail. Beep nạp tụ không tự đồng nghĩa short. Kiểm pin input và USB
power path của từng board bằng đúng labels/schematic/continuity nguồn tắt khi cần.
Kiểm motor cutoff ở nguồn tắt:OFF hở/ON thông giữa hai đầu switch, sau đó trảOFF.
Không dùng điện áp của dây VM rời/floating để kết luận cutoffOFF tốt hay lỗi.
**Chưa có actual board labels/photos/topology nên chưa chốt hai đầu cấp5V.** Ảnh rõ
vùng nguồn/model của hai board là thông tin còn thiếu; không yêu cầu lại motor/pin
hoặc một serial campaign. USB/nguồn SWD rời, không giả định data-only/sense-only.

**2. Một lượt buck-only, hai board và VM còn rời:** nối pack chỉ để kiểm buck output
đúng cực, ổn định quanh5.0V. Motor cutoff vẫnOFF, đầu VM vẫn rời/cách điện.
DMM cổngCOM/V, thangDC V; không đặt thangA
ngang nguồn. Không xoay biến trở khi output còn nối board. Xong rút pack trước cắm
hai nhánh5V vào input đã xác minh. [Fluke DC voltage method](https://www.fluke.com/en/learn/blog/clamps/how-to-measure-signals-using-test-probes).

**3. Một lượt logic-only, chỉ sau bước1+2 đạt:** không USB/nguồn SWD, VM driver vẫn
rời; cấp pack cho buck/logic. Kiểm5V và3V3 tại từng board, TB VCC3V3 và STBY≈0V.
Các phép đo này kiểm lỗi đầu nối/rail dưới tải thực, không phải lặp no-load check.
Nếu sụt rail, reset bất thường, nóng bất thường hoặc STBY không LOW: rút pack, giữ
VM rời và xử lý đúng lỗi. Không yêu cầu mở console/reset/START để kiểm wiring.

Sau đó gửi số đo gộp; chưa nối VM hoặc phát movement. VM hiện chưa được phép cấp
chỉ vì bảng lắp đã hoàn tất: current/thermal adequacy của winding12V/driver và
ready-state motor/essential STOP-loss-no-restart vẫn cần review trước powered trial.
Không stall test, không thêm broad campaign. Tất cả bước trên là operator-only,
chưa có kết quả hoặc số đo mới được điền. Ground vẫn cần approval riêng.

F-01 vẫn DEFERRED/INCOMPLETE; serial diagnostic đã đóng, không mở lại. Scope hiện
chỉ lắp ráp/readiness. Powered idle/ground cần review/approval riêng khi đủ điều kiện.
