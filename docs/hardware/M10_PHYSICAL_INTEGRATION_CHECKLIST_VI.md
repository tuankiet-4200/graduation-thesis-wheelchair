**20December latest — operator reports assembled ground HAND4 directions and both
stationary mode transitions functional.** No new numeric rail/current/thermal,
turn-angle, stop-latency or ground telemetry dataset supplied. Historical readiness
unknowns below remain unknown; physical operation report does not fill measurement
cells. Last confirmed debug logic supply was Bridge USB→STM325V/GND with LM OUT+
isolated and Hand own USB; do not infer migration to standalone battery logic.
[Scoped checkpoint](../testing/M10_PHYSICAL_PROTOTYPE_CHECKPOINT_VI.md).

**20December — HAND proof recovered; electrical readings remain before motor VM.**
Operator confirms direct2S battery→fuse3A→cutoff→TB VM, secured raised wheels and
cutoff reachable. Current debug: Bridge USB→STM325V/GND, Hand independent USB;
LM2596 OUT+ disconnected. Do not introduce external logic power alongside USB.
[One Forward/release proposal](../testing/M10_ASSEMBLED_HAND_FORWARD_RELEASE_VI.md)
needs only TB VCC (expected3.3V), idle STBY (near0V), and free VM-feed polarity/
voltage (standard2S≤8.4V) for review first; driver VM stays physically disconnected
through measurement. No measurements invented, no motor/ground acceptance yet.
Input recovery is closed independently; no calibration repeat or F-01 required.

**20December — mô hình lắp xong theo operator; đang debug HAND với nguồn USB.**
Bridge USB→STM325V/GND, STM32 không USB riêng; Hand USB độc lập. Power bank rời và
LM2596 OUT+ được xác nhận rời rail5V logic. VM motor rời ban đầu; chưa có rail/current
measurement mới, chưa ground approval. [Current-boot triage](../testing/M10_ASSEMBLED_HAND_FIRST_BLOCKER_VI.md)
đi trước START/powered test; không lặp F-01/Triple/direction campaigns.

**19December — operator chọn lắp B một lượt, kiểm điện gộp.**
Theo [bảng đấu B đầy đủ](M10_POWER_MIGRATION_A_TO_B.md): lắp harness khi mọi nguồn
rời, giữ đầu VM tại driver và hai đầu5V board rời đến bước kiểm. Chỉ ba lượt kiểm:
nguồn tắt/pin nguồn/cutoff đúng→buck-only5V, VM rời→logic-only rail/STBY.
Không cần receipt sau từng dây; actual board input/USB topology vẫn phải xác minh
trước cắm5V. Chưa có physical completion/energization receipt, không firmware change.
Các hướng dẫn từng bước cũ bên dưới được thay bởi lựa chọn gộp này.

**19December — cập nhật operator: hai motor hiện tại định mức12V.**
Li-ion2S7.4V2000mAh, LM2596 đang chỉnh5V, fuse3A được xác nhận. B rewiring từng bước
được yêu cầu; bước1 mới hướng dẫn tách buck OUT+ khỏi motor cutoff khi mọi nguồn
rời và rail0V. Chưa có receipt hoàn tất hoặc VM/external logic connection. Mốc6V,
400mA/95mA và300RPM của supplier trong record cũ không mô tả winding12V hiện tại.
[Thao tác hiện tại và các điểm còn thiếu](M10_POWER_MIGRATION_A_TO_B.md).

**19December — A confirmed; bước tiếp theo là nhận dạng trước migration B.**
Operator xác nhận nhánh motor A battery→fuse3A→LM2596→cutoff→VM và yêu cầu B direct
pack/motor, buck cho STM32/Bridge; Hand nguồn riêng. Chưa có rewiring/VM connection.
Theo [review A→B](M10_POWER_MIGRATION_A_TO_B.md): cần nhãn pack/charger và actual
board power topology trước khi chốt pin nguồn. Không ghép USB với external logic.
Chỉ thực hiện từng bước; checklist cũ bên dưới là baseline A, không proof của B.

# M10 — checklist lắp ráp thực tế (điền khi về nhà)

**19December — bắt đầu lắp ráp; F-01 hoãn, RX diagnostic đã đóng.**
Operator xác nhận STM32, Bridge và Hand hiện vẫn dùng USB laptop. Đây là xác nhận
nguồn đang dùng, chưa phải số đo rail/backfeed hoặc standalone operation PASS.
Chưa xác nhận thay đổi nhánh motor/khung sau bench. Bước hiện tại: nguồn tắt, đối
chiếu đúng battery→fuse→LM2596→OUT+ cutoff→driver VM đang có; chưa đấu lại hoặc cấp VM.
Chỉ hỏi số đo/chi tiết còn thiếu theo từng bước, không lặp direction/Triple/serial.
[RX review và giới hạn](../testing/M10_RX_ONLY_ONCE_CLOSEOUT.md).

18/12/2026. **Chưa xác nhận mô hình đã lắp xong; chưa có powered ground approval.**
Giữ cấu hình đã verified, không đổi pin/rail theo tài liệu BOM cũ bị supersede.
Nguồn: [power timeline](POWER_PROTECTION_STATUS.md), [BOM](CURRENT_HARDWARE_BOM.md),
[dual audit](M6_4_DUAL_MOTOR_ENCODER_AUDIT.md),
[`ICR motor adapter`](../../firmware/stm32_controller/ICRMotion/Src/icr_motion_hw.c).

## Đã có bằng chứng / phải kiểm tại mô hình

| Hạng mục | Fact hiện có | Việc thực sự cần kiểm/ghi mới |
|---|---|---|
| Battery | GreatPower2S1P2000mAh;7.4V nominal/~7V lịch sử | Pack đúng, cực/đầu nối/insulation, điện áp hiện tại; không suy nominal thành actual |
| Fuse/cutoff | Operator báo fuse3A gần battery+, switch chuyển sang LM2596 OUT+→VM. Không có type/DC curve/current-limit measurement | Chụp đường battery→fuse→distribution→motor cut; cutoff độc lập với MCU, với được ngay. Xác định switch cắt nhánh nào, holder/dây chắc; không gọi fuse là current limiter đã kiểm chứng |
| LM2596 / logic | Chỉ ghi chắc một LM2596, lịch sử dùng motorVM≈5V; **chưa xác nhận rail logic độc lập** | Vẽ đúng nhánh đang có: buck nào/USB nào cấp STM32/ESP32. Nếu dùng regulated logic, kiểm input đúng nhãn board, output trước nối, dòng/rail dưới tải. Không mặc định có buck thứ hai hoặc cấp logic từ switched VM |
| STM32/ESP32 | Bench dùng USB/controller power; UART/logic theo source3.3V | Xác định power-input pin theo board thật; đường USB/nguồn ngoài có backfeed không, GND/connector chắc. Không đưa battery/motorVM lên3V3/IO, không tự song song nguồn |
| TB6612FNG | Motor VM thiết kế lịch sử5V; shared PD2 STBY + external10k xuống GND; software safe-off trước PWM | Phân biệt VM/VCC logic trên module, xem pull-down còn thật; VM-off/boot không twitch; wiring và rail tại driver. Không đồng nhất software bit với phép đo STBY |
| GND | Common logic/driver/encoder/Bridge-GND là cấu hình đã dùng | Continuity khi không cấp nguồn; motor return không làm lỏng/đứt ground tín hiệu. Hand radio không cần dây nối ground về chassis nếu nguồn riêng |
| Motors |2GA12-N20; A=RIGHT/B=LEFT, hai bánh lắp đối diện | Terminal/strain relief, đúng A/B, dây không chạm bánh. Không đảo dây để “sửa” dấu normalized nếu chưa review |
| Encoder | Hai AB quadrature; cấu hình1400counts/rev danh định; A32bit/B16bit. B HIGH3.29V/LOW~0.01V lịch sử | Đúng VCC/GND/C1/C2, rail và mức thực trên mô hình. Không suy mọi encoder/module có cùng điện áp từ một số đo cũ |
| Mechanics | Motor/bánh43mm danh định; track120mm đã từng đo; caster hoàn thiện chưa rõ | Gá/chốt/ốc, wheel rub, caster, khung/vị trí pin trọng tâm, khoảng sáng, dây. Đo đường kính hiệu dụng/track hiện tại, ảnh ruler; chưa ground90° PASS |
| Capacitors | Timeline mới: extra470µF đã tháo; bleeder10k VM–GND và disconnected VM0V được báo | Chụp inventory bypass hiện tại; không sao chép BOM470µF thành “đã lắp” hoặc bù bằng thay điện khi chưa review |

## Mapping giữ nguyên — GPIO label, không đoán số header

| Net | Nối MCU/source hiện tại |
|---|---|
| TB AIN1/AIN2, BIN1/BIN2 | STM32 PD0/PD1, PD3/PD4 |
| STBY, PWM A/B | PD2 (10k pull-down), PD12/PD13 AF2 TIM4_CH1/2 |
| Encoder A RIGHT C1/C2 | PA0/PA1 AF1 TIM2,32bit |
| Encoder B LEFT C1/C2 | PA6/PA7 AF2 TIM3,16bit |
| UART Bridge→STM32 | Bridge TX GPIO17→STM32 PA3 RX; Bridge RX GPIO16←PA2 TX; common GND,1152008N1 |
| Recovery K0 | PE4; không là motor cutoff |
| Hand MPU6050 | ESP32 SDA21/SCL22, deadman GPIO27 active-low, release STOP |
| SWD / diagnostic | PA13/PA14 reserved; PA5 diagnostic LED; không tái sử dụng tùy ý |

A vehicle-forward dùng electrical sign−1 và normalized encoder−1; B+1. Positive
logical target ở hai bánh là Forward, không phải cùng mức GPIO hướng. PWM cấu hình
20kHz, cap200‰/CCR160/800; không là phép đo scope hoặc công suất được bảo đảm.

## Lượt kiểm ngắn, không tự cấp VM

1. **Tất cả nguồn tắt:** chụp một ảnh tổng/ảnh connector, đối chiếu bảng pin/cực,
   continuity/short, fuse/cutoff, wheels/caster và cố định dây.
2. **Logic-only, VM ngắt:** ghi các rail tại board/encoder/driver logic, trạng thái
   STBY/off, không reset-loop. Giữ đúng admission existing firmware, không flash.
3. Điền những ô còn thiếu trong [phiếu điện/cơ](../testing/templates/m10_physical/readiness.csv).
   Chỉ số đo thực mới được điền; ô trống là chưa biết, không điền0 thay unknown.
4. Gửi ảnh/số đo và essential-system evidence để review. F-01 hardware recovery
   hoãn/chưa verified, không bắt mở lại campaign hoặc coi là recovery PASS. Chưa tự chuyển sang
   VM-ON hoặc đặt xe chạy trên sàn. Chỉ sau approval riêng mới kiểm idle/load/cutoff
   và ground; ngắt VM ngay khi bất thường, không tự retry/re-arm.

Thông tin mới cần khi về nhà chỉ gồm: ảnh power topology thực (logic dùng nguồn gì),
rail/VM lúc off và trong bước powered được duyệt, fuse/cutoff thực, khung/bánh/caster
và kích thước hiện tại. Không cần mua lại linh kiện theo một BOM cũ.
