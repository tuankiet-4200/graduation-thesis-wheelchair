# M10 — chuyển nguồn A sang B, từng bước

19/12/2026. **A là đấu nối hiện tại do operator xác nhận. B là phương án yêu cầu,
chưa đấu/chưa cấp VM/chưa hardware-verified.** Không suy yêu cầu migration thành
approval chạy motor/ground. Không sửa firmware/Voice/guards, không build/flash/reset.

## Cấu hình và điều gì thay đổi

A hiện tại: battery→fuse3A→LM2596≈5V→motor cutoff→TB6612 VM. STM32 và Bridge đang
USB laptop; Hand giữ nguồn độc lập. Đây là current wiring report, chưa đo lại rail.

B mục tiêu, **chưa phải hướng dẫn nối/cấp điện ở bước này**:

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
| Motor | Existing audit xác nhận Hshop HS2408V,6V/300RPM; supplier hiện ghi operating3–12V, stall400mA và rated95mA | Không đánh đồng mốc6V với giới hạn tuyệt đối6V;8.4V nằm trong dải supplier công bố nếu đúng cùng motor. Chưa có dòng/nhiệt/response đo tại raw pack; không áp nguyên stall400mA cho8.4V |
| Battery | Retained GreatPower2S1P2000mAh,7.4V nominal; số đo~7V là lịch sử | Nếu Li-ion4.2V/cell thì full2S=8.4V. Chờ nhãn pack/charger xác nhận; không coi7.4V là max, không dùng quảng cáo4A của pack cùng tên làm identity/dòng đã verified |
| TB6612FNG | VM operating2.5–13.5V;1.0A H-bridge operating (VM≥4.5V,without PWM); absolute average1.2A/ch, peak3.2A chỉ single10ms,2A pulse20ms duty≤20% |8.4V phù hợp VM operating ở mức IC; module/tụ/dây/thermal/current thực chưa được xác nhận. Peak không phải continuous rating hay current limit; fuse3A không thay review này |
| LM2596 | TI hỗ trợ regulated5V/adjustable, IC có current-limit/thermal protection |5V logic là candidate, chưa nối.3A IC không chứng minh module cụ thể cấp3A ổn định; cần kiểm output trước board, loaded rail và nhiệt, headroom ở pin thấp. Không nối OUT+ vào3V3 |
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

## Bước đang thực hiện — chỉ nhận dạng, mọi nguồn tắt

Chưa đổi dây. Cần ảnh rõ nhãn pin và OUTPUT charger, hai mặt STM32/Bridge (model,
revision, regulator và vùng chân5V/VIN/3V3/GND). Không cần hỏi lại motor model đã
có receipt trừ khi operator báo đã thay. Chưa yêu cầu cấp nguồn/đo stall/START.

Sau khi identity đủ, hướng dẫn **mỗi lượt một bước**: chốt input/USB isolation→
đối chiếu/disconnect wiring nguồn tắt→set/đo buck cô lập với board, VM vẫn rời→
logic-only một nguồn đúng pin và đo rail→review điện/cơ/essential STOP-loss-no-restart.
Không phát sẵn bước nối VM hoặc ground command. Nếu motor/pack/board không khớp
review, dừng tại đúng incompatibility và chọn sửa tối thiểu, không blind retry.

F-01 vẫn DEFERRED/INCOMPLETE; serial diagnostic đã đóng, không mở lại. Scope hiện
chỉ lắp ráp/readiness. Powered idle/ground cần review/approval riêng khi đủ điều kiện.
