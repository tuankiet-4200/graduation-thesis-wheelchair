# B1 ICR — runbook cho task hardware riêng (chưa chạy)

**SOFTWARE-ONLY task đã dừng trước phần cứng.** Tài liệu này chuẩn bị lượt sau,
không yêu cầu operator thao tác ngay. Chỉ bắt đầu sau operator/ChatGPT review.
Không vừa test vừa sửa code. Không dùng M9/M2-D1 hoặc trộn v1 với v2.

1. **Chuẩn bị và flash theo một nhóm thao tác.** Đối chiếu đủ ba app ELF/BIN,
   bootloader/partition ESP và sdkconfig với [final software manifest](evidence/B1_ICR/software/final_manifest_v2.json).
   Kiểm SHA256 trước mọi flash; ghi tool/board/port/command/exit code/readback.
   Xác nhận **VM ngắt vật lý**, logic/common GND/wiring đúng, PD2/STBY LOW;
   B1 không bật PWM. Xác định board bằng MAC/serial identity, không đoán ttyUSB.
   Flash Hand từ `hand_lgoap4tt/artifacts`, Bridge từ
   `bridge_n51c9nkz/artifacts`, STM32 từ `stm32_fh6n4o7q/artifacts` dưới
   `docs/testing/evidence/B1_ICR/software/`.
   ESP offsets dùng archived `flasher_args.json` (bootloader0x1000,
   partition0x8000, app0x10000); tên archived đổi `/` thành `__`.
   STM32 dùng đúng ELF `STM32_GPIO_Register_ICR_Communication.elf` hoặc BIN
   với mapping flash từ linker script đã xác nhận. Lưu evidence namespace
   `B1_ICR/hardware/<new-session>`; không ghi đè software/historical evidence.

2. **Safe boot, calibration và session.** Mở mỗi console một lần, ghi raw115200
   hiện hành, để yên ở Neutral cho calibration. GPIO27/K0 nhả. Xem classifier
   calibration/mapping thực và STM32 `g_icr_stm32` (read-only debugger workflow
   của task hardware sau); session/Bridge/Hand IDs phải khác0 và đúng board.
   READY sau released Neutral; boot/held-at-boot không RUNNING. Nếu startup
   UART làm FAULT, ghi counters/reason trước; chỉ recovery sau link ổn định và
   released Neutral. K0 không là bước bắt buộc trước mỗi lần điều khiển.

3. **Một lượt functional liên tục.** Thử bốn lượt
   FORWARD/BACKWARD/LEFT/RIGHT, mỗi lượt nhả/Neutral/nhấn mới rồi giữ nút; đối chiếu command1/2/3/4 và logical RUNNING,
   `starts` không tăng do periodic cập nhật cùng intent. Motor vẫn inhibit,
   PD2 LOW, không PWM. Nhả: STOP ngay khi phát hiện tại Hand; STM32 phải OFF
   sau frame STOP, token thay, không resume khi giữ lại thao tác cũ. Nhả ổn định,
   Neutral rồi nhấn mới cho lượt tiếp. Đưa về Neutral sau khi đã chạy phải STOP;
   Neutral trong lúc chờ direction chỉ chờ. Ghi tick/counters/session/intent,
   không suy ra STOP latency vật lý từ cadence đọc debugger.

4. **Một nhóm loss/reset/reconnect và recovery.** Lần lượt thử mất Hand,
   mất Bridge/UART, reset Hand, reset Bridge, reset STM32 (VM luôn OFF).
   Đối chiếu timeout: admission beacon<=120ms, expiry beacon160ms và watchdog200ms;
   không dùng UART heartbeat chứng minh Hand sống. Giữ GPIO27 qua reconnect để
   xác minh không auto resume; phải nhả/Neutral/nhấn mới. Với Bridge/RF adapter
   fault đã latch, khôi phục/reset đúng board đó trước, ghi identity mới; K0
   không sửa link lỗi. Khi STM32 FAULT: link đã phục hồi, released Neutral fresh,
   một K0 press/release debounced; phải về IDLE, không START. Sau đó thao tác
   Hand mới mới được RUNNING. Không dùng lại K0 credit hoặc cached movement.

5. **Chốt evidence.** Ghi raw consoles, STM32 snapshots với publication chẵn
   trùng nhau khi đọc runtime; ISR counters là các word độc lập. Lưu trước/sau
   mỗi nhóm, firmware readback/hashes, faults/rejections/rx/max_slice/STOP/starts,
   session và timing quan sát thực. `max_slice<=64`, ring overflow/UART/parser
   corruption phải safe-off và latch. Tách logical authority khỏi physical
   output inhibit. Nếu vi phạm no-resume/STOP/output hoặc link không ổn định:
   dừng lượt, giữ nguyên raw failed evidence; không patch/đổi firmware trong lượt.

B1 acceptance chỉ communication/operator input/Safety trên VM-OFF; không kiểm
motor, encoder, PI tuning, obstacle CLEAR, công suất hay ground motion. Bộ hồ sơ
lượt sau phải nêu phần đã chạy/không chạy và measured latency nếu thực sự đo được.
