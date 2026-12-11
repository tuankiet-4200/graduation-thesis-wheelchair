# SAFETY_STATE_MACHINE

**DRAFT — Pending Approval**  
**TASK 01 · Revision 2 · 12/11/2026 · Safety FSM trên STM32F407**

## 1. Trạng thái và bất biến

```mermaid
stateDiagram-v2
    [*] --> BOOT
    BOOT --> WAIT_NEUTRAL : Khởi tạo an toàn
    WAIT_NEUTRAL --> WAIT_ARM : Neutral PROBE mới
    WAIT_ARM --> ARMED_IDLE : ARM edge hợp lệ
    ARMED_IDLE --> MOVING : Hướng RUN hợp lệ
    WAIT_ARM --> WAIT_NEUTRAL : STOP hoặc mất neutral
    ARMED_IDLE --> WAIT_NEUTRAL : STOP
    MOVING --> WAIT_NEUTRAL : STOP hoặc neutral
    BOOT --> FAULT_LATCHED : Lỗi khởi tạo
    WAIT_NEUTRAL --> FAULT_LATCHED : Lỗi cấm chạy
    WAIT_ARM --> FAULT_LATCHED : Lỗi cấm chạy
    ARMED_IDLE --> FAULT_LATCHED : Timeout hoặc fault
    MOVING --> FAULT_LATCHED : Timeout hoặc fault
    FAULT_LATCHED --> WAIT_NEUTRAL : Hết lỗi và ACK cục bộ
```

Reset STM32 từ mọi trạng thái đi qua BOOT. Bảng dưới đây quy định chi tiết chuyển trạng thái.

| State | Grant phase | Output |
| --- | --- | --- |
| `BOOT` | Chưa cấp | Zero + driver disable. |
| `WAIT_NEUTRAL` | `PROBE` khi binding sẵn sàng | Zero + driver disable. |
| `WAIT_ARM` | `ARM_GATE` | Zero + driver disable. |
| `ARMED_IDLE` | `RUN` | Zero + driver disable. Có quyền chờ lệnh hướng mới. |
| `MOVING` | `RUN` | Cho phép yêu cầu hướng nếu hết mọi guard, deadline còn hạn và backend sẵn sàng. |
| `FAULT_LATCHED` | `PROBE` nếu RNG và transport dùng được | Zero + driver disable. Probe chỉ dùng để xác minh phục hồi. |

Mọi nhánh dừng phải đặt setpoint về 0, vô hiệu motion permit, xóa mục tiêu đang chờ và đưa motor output về safe trước các công việc phụ. Với backend thật, reset integrator và bỏ yêu cầu đảo chiều đang chờ. Một frame hoặc mã trạng thái từ ESP32 không thể ghi trực tiếp PWM/enable. Trước khi firmware chạy, trạng thái chân và driver khi reset/brownout cần được bảo đảm bằng thiết kế phần cứng và đo thực tế.

## 2. Bảng chuyển trạng thái

Trong bảng, “thu hồi” gồm xóa grant, watermark, pending motion, mốc freshness, điều kiện neutral/ARM và source binding Gesture, rồi cấp epoch mới từ seed BOOT trước khi cấp grant tiếp theo. Binding bridge giữ nguyên trừ khi có HELLO ID mới hoặc STM32 reset. Nếu không thể cấp epoch hoặc timebase mất tin cậy, giữ safe, vô hiệu epoch và vào `FAULT_LATCHED`.

| State hiện tại | Sự kiện và guard | State kế tiếp | Hành động |
| --- | --- | --- | --- |
| Mọi state | STM32 reset hoặc bật nguồn | `BOOT` | Driver ở mặc định safe phần cứng. Khởi tạo lại output safe, buffers, bindings và epoch, ghi reset cause nếu có. Không khôi phục hướng hoặc permit từ trước reset. |
| `BOOT` | Khởi tạo output, clock/timebase, RNG và transport xong | `WAIT_NEUTRAL` | Dùng epoch mới. Chờ HELLO trước khi cấp PROBE. |
| `BOOT` | Khởi tạo lỗi | `FAULT_LATCHED` | Output safe, báo `INIT_FAULT` hoặc `RNG_FAULT`. |
| `WAIT_NEUTRAL` | Neutral REPORT đúng PROBE, bridge đã bind, guard an toàn đạt | `WAIT_ARM` | Bind `tx_boot_id`, ghi mốc grant neutral. Hủy grants PROBE, cấp ARM_GATE. |
| `WAIT_NEUTRAL` | Direction/ARM chưa được phép hoặc STOP_REQUEST | `WAIT_NEUTRAL` | Giữ safe. Với STOP_REQUEST, hủy ứng viên của lượt. STOP đầu tiên trong đợt WAIT_NEUTRAL thu hồi epoch. Nếu vừa vào WAIT_NEUTRAL do STOP, lần thu hồi khi chuyển state đã được tính là lần đầu. STOP lặp trong cùng đợt giữ safe và không gia hạn. |
| `WAIT_ARM` | Neutral ARM_GATE từ nguồn đã bind | `WAIT_ARM` | Duy trì mốc xác nhận nguồn trung tính, output safe. |
| `WAIT_ARM` | ARM_EDGE trên grant ARM_GATE hợp lệ, nguồn neutral, enable nhả, mốc neutral chưa quá hạn, guard đạt | `ARMED_IDLE` | Ghi mốc thời gian grant ARM. Hủy grant ARM_GATE, bắt đầu RUN grants. Chưa có output chuyển động. |
| `WAIT_ARM` | Direction REPORT được nhận đúng phase hoặc tuổi xác nhận neutral đạt 200 ms | `WAIT_NEUTRAL` | Giữ safe, thu hồi, yêu cầu neutral mới. |
| `ARMED_IDLE` | Neutral RUN hợp lệ | `ARMED_IDLE` | Giữ safe, cập nhật mốc liên kết armed. |
| `ARMED_IDLE` | Direction RUN hợp lệ, enable giữ, guard đạt | `MOVING` | Cập nhật mốc grant và cấp motion permit cho hướng đó. |
| `MOVING` | Direction RUN hợp lệ, enable giữ, guard đạt | `MOVING` | Cập nhật mốc grant và mục tiêu. Backend xử lý giới hạn đổi chiều. |
| `MOVING` | Neutral RUN hợp lệ | `WAIT_NEUTRAL` | Dừng ngay, thu hồi. Yêu cầu neutral mới và ARM edge mới. |
| `WAIT_ARM`, `ARMED_IDLE`, `MOVING` | STOP_REQUEST hợp lệ từ Gesture ingress đã ghép | `WAIT_NEUTRAL` | Dừng trước khi xử lý hướng, thu hồi. Chỉ batch mới được xét neutral/re-arm. |
| `ARMED_IDLE`, `MOVING` | Tuổi armed đạt 200 ms | `FAULT_LATCHED` | Dừng, thu hồi, ghi `LINK_TIMEOUT`. Áp dụng cả khi transmitter im, rút UART hoặc bridge không khởi động lại được. |
| `ARMED_IDLE`, `MOVING` | HELLO khác bridge ID đang bind hoặc REPORT đủ điều kiện về grant mang TX boot ID khác | `FAULT_LATCHED` | Dừng, thu hồi, ghi `BRIDGE_RESET` hoặc `TX_RESET`. Ghi binding bridge mới từ HELLO hợp lệ. Hai HELLO khác ID trong một đợt RX vẫn không thể cấp quyền trong đợt đó. |
| `WAIT_NEUTRAL`, `WAIT_ARM` | Bridge ID đã bind hoặc TX ID đã bind thay đổi theo quy tắc trên | `WAIT_NEUTRAL` | Giữ safe, thu hồi và yêu cầu neutral mới. HELLO đầu tiên sau BOOT chỉ thiết lập binding. |
| Mọi state sau BOOT | E-stop, mất toàn vẹn UART RX, lỗi UART TX không xác định, backlog kéo dài, lỗi epoch/timebase hoặc guard/backend cấm chạy | `FAULT_LATCHED` | Dừng, thu hồi lần đầu khi latch, ghi mã lỗi. Không tạo epoch khi RNG chưa khỏe. |
| State đang cấp grant, trừ `FAULT_LATCHED` | Đạt giới hạn số grant trong một epoch | `WAIT_NEUTRAL` | Dừng, thu hồi trước khi cấp grant tiếp. Khi đang fault, vẫn giữ fault và tạo epoch mới cho probe nếu có thể. |
| `FAULT_LATCHED` | Nhận neutral PROBE mới qua link đã khôi phục | `FAULT_LATCHED` | Ghi bằng chứng neutral và thời điểm grant. Nếu TX ID thay đổi sau khi đã bind cho probe, thu hồi rồi chờ neutral PROBE mới. HELLO khác ID cũng thu hồi và chờ lại. |
| `FAULT_LATCHED` | Nguyên nhân đã hết, guard đạt, neutral PROBE có tuổi <80 ms theo issued_at và đã được xác lập trước lượt ACK, người dùng ACK cục bộ bằng cạnh mới sau khi đủ điều kiện | `WAIT_NEUTRAL` | Xóa latch, thu hồi một lần nữa. Neutral và ARM của chu kỳ probe cũ không dùng để chạy. |
| `FAULT_LATCHED` | STOP_REQUEST, chỉ hết lỗi hoặc ACK thiếu điều kiện | `FAULT_LATCHED` | Giữ safe. STOP xóa mốc neutral dùng để phục hồi và chặn ACK trong lượt. ACK sớm hoặc giữ liên tục bị bỏ, cần nhả và thao tác lại khi đủ điều kiện. |
| Mọi state | CRC/length/schema/ingress sai, grant/REPORT lặp, cũ, hết hạn hoặc ngoài guard | Không đổi theo frame | Tăng bộ đếm thích hợp. Không refresh motion. Vẫn kiểm tra timeout độc lập. |

Lỗi transport mất toàn vẹn gồm overrun, ring overflow hoặc driver báo mất byte. Các lỗi frame cô lập, chẳng hạn CRC hỏng, đi theo hàng cuối. Nếu transport hồi phục, giữ latch và tiếp tục probe ở epoch hợp lệ. BOOT RNG lỗi hoặc epoch đã cạn cần khởi tạo lại qua reset có kiểm soát. Khóa đầu ra nếu chưa có seed hợp lệ. Nếu reset sau fault, BOOT vẫn yêu cầu guard đạt, neutral và ARM mới. E-stop chưa nhả hoặc fault phần cứng còn active chặn re-arm. ACK cục bộ tuần 10 lấy từ kênh debug riêng hoặc input đã xác minh. Phương tiện ACK khi lắp motor cần chốt trước bài thử công suất.

## 3. STM32 scheduler và điều kiện chốt output

1. **Fault và deadline trước.** E-stop phần cứng tác động trực tiếp. Ở đầu lượt STM32, chụp thời gian, lỗi cấm chạy, lỗi RX/TX, trạng thái E-stop và deadline hiện hành. Khi hết deadline, force safe và latch trước khi đọc lệnh. Xử lý sự kiện TX START/TC/FAIL đúng generation trước khi có thể dùng REPORT. Lỗi cấm chạy hoặc deadline thắng STOP về lý do latch. Tất cả giữ output safe.
2. **RX slice hữu hạn.** Snapshot producer cursor/generation, đọc tối đa budget và phân loại từng frame bằng codec và ingress. Theo dõi parser partial, discard do lỗi chưa gặp delimiter, byte còn trong ring hoặc pending ở UART/ISR, và overrun. Nếu hết slice khi chưa phân loại hết, giữ các ứng viên hữu hạn theo grant slot để xét tiếp. Không tiến watermark, không gia hạn và không cấp ARM/RUN từ ứng viên chưa chốt.
3. **Áp dụng sự kiện cấm chạy.** STOP_REQUEST hợp lệ dừng ngay khi được phân loại, hủy staged motion/ARM/ACK và mọi quyền trước STOP. Xử lý reset/binding đổi, neutral hợp lệ trong MOVING và mất neutral trong WAIT_ARM như các sự kiện hạn chế quyền. Khi cùng đợt có neutral đủ điều kiện trong MOVING và hướng, neutral thắng. Khi WAIT_ARM có hướng và ARM_EDGE cùng đợt, hủy ARM và trở lại WAIT_NEUTRAL. Không cấp grant có thể dẫn tới ARM/RUN trong khi chưa đóng đợt RX.
4. **Điểm chốt RX.** Chỉ xét cấp quyền, cập nhật mốc armed, ACK hoặc chốt motion khi mọi byte đã nhận đến điểm chốt được phân loại. Kiểm atomically producer generation/cursor, không còn byte đã nhận ở thanh ghi/ISR hoặc lỗi pending, parser không còn ứng viên partial và không đang discard giữa ứng viên lỗi. Chưa đạt thì sang slice tiếp theo, vẫn giữ deadline cũ. Sau gap, parser có thể về discard chờ delimiter với buffer rỗng. Khi đó hết phần ứng viên chưa phân loại, dữ liệu mới sẽ đi theo luật resync.
5. **Validate rồi commit.** Sau điểm chốt, xét lại phase, tuổi grant, seq, binding, guard, lỗi và deadline theo clock STM32. Xử lý ứng viên thông thường theo thứ tự wire trên bản cập nhật tạm của FSM/grant/watermark/freshness. Nếu chốt thất bại, bỏ bản cập nhật tạm và phân loại phần RX mới. Chỉ hành động hạn chế quyền đã làm ngay ở bước 3 được giữ. Không phát động output giữa các frame. Chỉ commit output cuối nếu state còn cho phép. Neutral RUN cuối cùng trong ARMED_IDLE chỉ giữ idle. Kiểm lại cursor/generation, UART pending, cờ fault và deadline trong một cửa sổ nguyên tử ngắn ở ngay điểm commit. Nếu có byte hoặc fault mới thì bỏ commit và quay lại phân loại. Atomic gate chỉ gồm kiểm nhanh và publish quyền/output bounded, không parse, log hoặc chờ HAL trong critical section. Interlock cứng vẫn độc lập. Byte đến sau điểm chốt thuộc lượt tiếp theo. Phần byte vật lý chưa hoàn tất trên dây chưa thể phân loại.
6. **Grant, output và log.** Grant mới tạo theo phase đã chốt; RX slice không trì hoãn kiểm tra timeout. Khi backlog/partial làm gate chưa chốt được, quyền cũ đã áp dụng chỉ tồn tại đến deadline cũ, không gia hạn. Nếu RX vẫn ngăn chốt liên tục đến mốc thử 10 ms từ lần đầu bị chặn, force safe và latch `RX_BACKLOG`. Không reset mốc bằng traffic liên tục. Ghi deadline, age, max backlog và thời gian vùng atomic để kiểm chứng.

STOP_REQUEST đến trễ từ ingress đã ghép vẫn có quyền dừng. Trong WAIT_NEUTRAL, STOP đầu tiên trong đợt tạo rào thu hồi, lần lặp chỉ xóa ứng viên của đợt và giữ safe. Một STOP khi đã sang WAIT_ARM thu hồi ARM đang bay. Trong FAULT, STOP xóa neutral đủ điều kiện đã ghi và chặn ACK của đợt. Khi nguồn trở lại, gói hướng cũ bị loại bởi epoch/grant/phase. Giữ nút hướng hoặc ARM suốt reset không tạo thao tác mới. Hand khóa phát hướng tại nguồn sau STOP, gồm ca gói STOP thất lạc.

## 4. Ngưỡng và phần cứng an toàn

- Đề xuất kiểm tra Safety mỗi tối đa 5 ms. Mục tiêu mock là disable trong 5 ms kể từ byte cuối của STOP hợp lệ tại STM32 ở tải được định nghĩa. Nếu backlog khiến không đạt mục tiêu đó, ghi lỗi timing và chứng minh output đi safe qua RX_BACKLOG/timeout. Timeout từ lúc bắt đầu TX grant cuối đã cấp quyền là 200 ms, với tối đa một lượt Safety thử nghiệm 5 ms để áp output. Đo riêng độ trễ đầu-cuối khi STOP đi qua RF, bridge và UART, cùng thời gian thực tế bánh giảm tốc/dừng khi có motor.
- Cắt công suất hoặc interlock E-stop phần cứng phải hoạt động độc lập với firmware. STM32 có thể đọc trạng thái để latch và log. Thử lúc firmware đang treo và đo đầu ra công suất. Chốt trạng thái mặc định của driver khi MCU reset/brownout, polarity enable, nguồn, bảo vệ dòng và hành vi coast/brake theo sơ đồ và datasheet đúng linh kiện.
- Giám sát sensor, pin và `MOTION_MISMATCH` bổ sung khi có dữ liệu thật và tiêu chí được duyệt. Encoder thấp khi đang cấp lệnh có thể do nhiều nguyên nhân. Ghi triệu chứng và bằng chứng thay vì kết luận nguyên nhân khi chưa đo.
- Tham chiếu định hướng dừng và phục hồi trong bản khảo sát, phần watchdog/reset và cấu hình MCU trong RM0090. [Bản khảo sát](https://chatgpt.com/library?file_id=libfile_a1105b3ec3908191862acb7694b7ae6c&account_id=personal) · [STMicroelectronics RM0090](https://www.st.com/resource/en/reference_manual/rm0090-stm32f4xx-reference-manual-stmicroelectronics.pdf)

**Tài liệu liên quan** · [Architecture](SYSTEM_ARCHITECTURE.md) · [Protocol](PROTOCOL_DESIGN.md) · [Integration tests](INTEGRATION_TEST_PLAN.md) · [Review changelog](REVIEW_CHANGELOG.md)
