> **04/12/2026 — Kế hoạch Task01 bên dưới là lịch sử.** Giữ nguyên test IDs,
> yêu cầu, timing và evidence classification tại12/11. Kế hoạch kiểm thử cho thiết
> kế hiện hành ở [Current validation plan](#current-validation-plan), theo
> [roadmap](../architecture/IMPLEMENTATION_ROADMAP.md). AT02/03/05 về Voice cũ,
> sáu quãng đường/bánh đo độc lập không được tự dùng làm active acceptance mới.
> Actual checkpoint status đọc từ [PROJECT_STATUS](../../PROJECT_STATUS.md).

# INTEGRATION_TEST_PLAN

**DRAFT — Pending Approval**  
**TASK 01 · Revision 2 · 12/11/2026 · Tuần chính thức 10–11/17**

## 1. Trạng thái và phân loại bằng chứng

Ba board đã build và flash firmware thử nghiệm theo xác nhận ngày 11/11/2026. Chưa xác nhận build/flash firmware của thiết kế này, chưa có log test UART, ESP-NOW, tích hợp ba board hoặc motor. Các dòng matrix dưới đây là ca thử đề xuất, trạng thái **Chưa chạy / chưa có bằng chứng**.

| Cấp | Xác nhận được | Bằng chứng |
| --- | --- | --- |
| Build | Firmware biên dịch và link cho target cụ thể | Commit, target, bản SDK/toolchain, build log và danh tính binary. |
| Flash | Firmware được nạp vào đúng board | Board/revision, build ID, flash log và boot log. |
| Software / mock host | Codec, parser, policy và clock giả có hành vi theo đặc tả | Input bytes/tick, expected và actual output có thể lặp lại. |
| Board test | Một board hoặc một link hoạt động trong cấu hình đã ghi | Sơ đồ đấu thử, cấu hình, serial/RF log và trace đo. |
| Integration test | Toàn tuyến thật đến Mock Motor, hoặc tuyến thật đến motor thực theo ca | Correlation qua các hop, state/output STM32 và trace có mốc đo. |

## 2. Sáu milestone triển khai Codex

Các milestone là kế hoạch sau khi duyệt thiết kế. Mỗi milestone lưu commit/build ID, input, expected, actual và log. Host tests dùng clock/seed và adapter giả để chạy xác định. Các fixture bên dưới là đặc tả, chưa có test code trong Revision 2.

| Milestone | Đầu vào | Module triển khai | Test | Bằng chứng hoàn thành | Phụ thuộc phần cứng |
| --- | --- | --- | --- | --- | --- |
| M1 · Protocol Core — Host Tests | Wire schema v1, sáu frame và COBS thuần đã đối chiếu. Danh mục SDK/target cần xác minh | C thuần `protocol_codec`, `uart_framing`, fixture bytes và runner host | SW-01–03, UT-01–03 | Lệnh chạy lặp lại, expected/actual hex, reject reason và parser trace | Host. Phiên bản SDK của repo ghi khi có quyền đọc. |
| M2 · Grant/Epoch Engine — Host Simulation | M1, bảng lifecycle/FSM, fake tick và RNG, scheduler event trace | `grant_engine`, `epoch_provider` mô phỏng, `command_manager`, `safety_fsm`, `motion_control` mock | SW-04–10, UT-04–12 | Event trace theo tick, state/token/output, không có permit ngoài điều kiện | Host |
| M3 · STM32 UART + Safety + Mock Motor | M2, MCU/board revision, sơ đồ, UART/clock đã xác minh, bản CubeF4 | `uart_transport`, TX generation/TC, RX ring/cut, RNG HAL, Mock Motor, diagnostics, IWDG nếu có điều kiện đo | BD-01/02/04, IT-09 phần STM32 | Build/flash, log reset và RNG, capture UART TC, đo RX/Safety loop và safe output | STM32, debugger, peer UART đã xác minh, capture thời gian. |
| M4 · ESP32 Bridge | M1/M3, ESP-IDF tag, peer/channel, mức logic | `espnow_link`, `uart_link`, `bridge`, HELLO/binding, slot ưu tiên STOP | BD-01–03 phần bridge, IT-04/10 với stub | Build/flash, hex RF/UART, counter, trace HELLO/reset và queue | Bridge + STM32/USB–UART, ESP32 còn lại chạy peer stub. |
| M5 · ESP32 Hand Controller | M1/M4, ESP-IDF tag, mock input và chuỗi ARM | `gesture_input` mock, `gesture_tx`, boot ID, ARM edge và interlock STOP | SW-07/08, BD-01/03, IT-08 với stub | Build/flash, trace grant→mẫu→report, log STOP mất và boot đang giữ nút | Hai ESP32; IMU có thể tích hợp ở mốc riêng. |
| M6 · Full Integration + Fault Injection | M3–M5, ba build ID, kế hoạch capture, fault injector | Wiring thử, config, thu log đồng hồ chung, chạy và tái chạy matrix | IT-01–12, tách MT/AT theo phụ thuộc | Trace ba board bằng epoch/seq, đo latencies, bằng chứng reset/STOP/re-arm và bảng lỗi mở | Ba board, Mock Motor, capture thời gian và injector/stub. |

Nếu thiếu USB–UART phù hợp, dùng ESP32 Bridge chạy test stub. Tuần 10 ưu tiên M1–M6 với Mock Motor. Phiếu đặt giai đoạn thử nghiệm/đánh giá chính thức ở tuần 12–17. Các ca bench tuần 10–11 chuẩn bị tích hợp, bổ sung bằng chứng cho đợt đánh giá đó.

### Tuần 11 · Phụ thuộc phần cứng thực

1. Xác minh biến thể của từng GA12-N20, điện áp motor, dòng khởi động/kẹt theo tài liệu hoặc phương pháp đo có giới hạn dòng, tỉ số truyền, nguồn encoder, loại ngõ ra A/B và count/vòng thực tế. Đối chiếu TB6612FNG ghi trong Phiếu với dòng/điện áp thực của motor và module. Nếu cần thay driver, xác nhận với GVHD. Chọn nguồn theo dữ liệu cụ thể. Chốt cấp nguồn, nối đất, bảo vệ công suất, E-stop độc lập và trạng thái mặc định enable theo sơ đồ. Thử interlock, boot/reset và đầu ra driver trước khi cho motor quay.
2. Kê bánh, dùng nguồn có giới hạn dòng, thử một bánh vòng hở ở mức thấp. Đo chiều, điện áp/dòng, A/B, delta count có dấu và count/vòng trục bánh. Xác minh timer encoder hai kênh mỗi bánh, mapping PWM và các chân còn khả dụng cho UART/debug. Lặp với bánh thứ hai. Hai encoder AB bánh chủ động chỉ đáp ứng phản hồi tốc độ. Bánh đo độc lập và AS5600 theo Phiếu cần bench riêng trước khi đánh giá bất nhất. [STMicroelectronics RM0090](https://www.st.com/resource/en/reference_manual/rm0090-stm32f4xx-reference-manual-stmicroelectronics.pdf) · [STMicroelectronics AN4776](https://www.st.com/resource/en/application_note/an4776-generalpurpose-timer-cookbook-for-stm32-microcontrollers-stmicroelectronics.pdf)
3. Dùng delta bộ đếm modulo theo chu kỳ đã đo. Chọn cửa sổ sao cho số count giữa hai lần đọc nhỏ hơn nửa modulus ở tốc độ cực đại. Tính RPM trục bánh theo `60 × delta_count / (counts_per_wheel_rev × delta_t_seconds)`. Thử chu kỳ PI khởi đầu 10–20 ms theo khảo sát và điều chỉnh theo độ phân giải encoder, jitter và đáp ứng. Nếu tốc độ thấp thiếu count, cân nhắc cửa sổ đo dài hơn. [Bản khảo sát](https://chatgpt.com/library?file_id=libfile_a1105b3ec3908191862acb7694b7ae6c&account_id=personal)
4. Chỉnh PI từng bánh ở tốc độ thấp với giới hạn duty, chống tích lũy khi bão hòa, reset tích phân khi STOP/disable/đổi chiều. Trong chuyển hướng có đảo dấu, giảm về 0 và kiểm tốc độ trong ngưỡng đã đo trước khi đổi chiều. Giới hạn thời gian chuyển tiếp; STOP/fault hủy ngay yêu cầu và ngắt permit. Ghi mục tiêu, RPM, duty, thời gian và state ở các bước đặt tốc độ. Đặt tiêu chí sai số, overshoot và settling time sau khi có dữ liệu và xác nhận yêu cầu.
5. Khi cả hai bánh đạt thử vòng hở/PI và interlock có bằng chứng, chạy lại ca timeout/STOP/reset có motor trên giá thử. Đo riêng thời gian firmware disable, phần công suất ngắt và thời gian bánh dừng. Nếu linh kiện chưa về, tiếp tục fault injection trên mock, encoder/PI với dữ liệu mô phỏng và chuẩn bị bench. Các ca motor giữ trạng thái chờ phần cứng.

## 3. Timing budget và tiêu chí

| Đường / ngưỡng | Ước tính hoặc tiêu chí thử đề xuất |
| --- | --- |
| UART 115200 8N1 | 10 bit/byte. GRANT 30 byte ≈ 2,60 ms, REPORT 31 byte ≈ 2,69 ms, STOP 21 byte ≈ 1,82 ms, frame tối đa 37 byte ≈ 3,21 ms. Chi phí dây grant + report ≈ 5,30 ms. Đo start, UART TC và byte cuối ở STM32. |
| Grant RTT danh định | Từ `issued_at` đến decision: UART hai chiều 5,30 ms + Bridge xử lý/chờ 5 ms mỗi chiều + RF 12 ms mỗi chiều gồm chờ TX/callback + Hand lấy mẫu 5 ms + STM32 5 ms ≈ 49,30 ms. Các phân bổ là mục tiêu, cần trace từng hop để chỉnh. |
| Cadence 20 ms và TTL 80 ms | 20 ms là khoảng tối thiểu giữa TX start, khoảng bốn grant có thể đồng thời còn hiệu lực. Test ≥1.000 lần grant liên tục ở tải danh định tại 3 m và 5 m, ghi số gửi/nhận/mất, p50/p95/max. Mục tiêu p95 RTT ≤50 ms, không có false fault trong lượt danh định. Mọi REPORT được chấp nhận phải có tuổi <80 ms tại decision, gồm ca 79/80 ms. |
| Timeout 200 ms và Safety 5 ms | Bơm mất liên kết khi MOVING, đo disable ≤205 ms từ `issued_at` của grant cuối đã cấp quyền. Test 199/200 ms, timer wrap, traffic lỗi và log burst. Kiểm mỗi vòng Safety ≤5 ms ở tải đã mô tả. |
| STOP end-to-end | Budget ban đầu: Hand phát hiện/chờ 5 ms + RF 12 ms + Bridge phân loại/chờ 5 ms + một UART frame tối đa 3,21 ms + STOP UART 1,82 ms + STM32 5 ms ≈ 32,03 ms. Mục tiêu thử danh định p95 ≤35 ms từ input STOP đến mock disable và local ≤5 ms từ byte cuối ở STM32. Thử STOP bị drop và ghi timeout. Tách phản ứng firmware khỏi dừng bánh thật. |
| UART gap 10 ms | Mốc phục hồi parser, lớn hơn thời gian một frame liên tục ở cấu hình đề xuất. Test gap ngay dưới/đúng ngưỡng, frame cắt và delimiter mất. Xác minh bằng thời điểm byte tại RX. |
| TX drain / RX backlog 10 ms | Hai mốc độc lập với UART gap. TC mất từ 10 ms → SEND_FAILED; RX không đóng được 10 ms → RX_BACKLOG và force safe trong một lượt Safety. Test IRQ pending, RX wrap, frame partial và burst. Đo giá trị thực trước khi chỉnh. |

Dùng một logic analyzer hoặc mốc trigger chung với độ phân giải và sai số đã ghi để đo end-to-end. Log từ clock độc lập dùng đối chiếu bằng epoch/seq. Không trừ trực tiếp timestamp hai MCU. Những ngưỡng trên là tiêu chí nháp của Task 01, còn ngưỡng quãng dừng và sai số hành trình cần được phê duyệt riêng.

## 4. Test matrix

Các phép so sánh timing dùng đồng hồ cùng miền. Với mốc end-to-end, dùng chung logic analyzer hoặc mốc trigger tương quan đã mô tả, kèm độ phân giải và sai số. Dùng deadline tại `age >= threshold` trong ca biên.

| ID | Mục tiêu | Input / stimulus | Hành vi mong đợi | Cách kiểm thử | Bằng chứng | Phụ thuộc |
| --- | --- | --- | --- | --- | --- | --- |
| SW-01 | Codec/CRC/byte order | 6 vector chuẩn và `123456789` | Raw/UART khớp, CRC check `29B1` | Encode/decode hai chiều | Hex expected/actual | Host |
| SW-02 | Kiểm length/schema/ingress | L cắt/thừa, type/version/source/flags sai, byte CRC đổi, STOP sai nguồn. Tính lại CRC cho ca schema | Reject đúng lớp. Không tạo event chạy/STOP từ ingress sai | Fixture từng biến thể | Hex, mã reject | Host |
| SW-03 | UART tái đồng bộ | Nhiễu trước prefix, byte chèn/xóa, mất một hoặc hai delimiter, COBS hỏng, >35 encoded, gap 9/10 ms | Frame hỏng bị bỏ, ứng viên sạch khôi phục ở delimiter nguyên tiếp theo. Gap từ 10 ms vào discard | Feed byte/timestamp, append frame tốt | Parser trace và counters | Host |
| SW-04 | Sequence wrap và biên | `FFFFFFFE, FFFFFFFF, 0, 1`, duplicate, gói cũ, delta nửa chu kỳ và giới hạn epoch | Thứ tự modulo đúng. Reject delta mơ hồ. Epoch đổi trước tái sử dụng | Clock/grant giả, ép counter gần giới hạn | Seq/watermark/epoch | Host |
| SW-05 | Tuổi grant | REPORT mới ở 79/80 ms, grant không cấp, grant phase cũ | 79 ms đủ điều kiện nếu guard đạt; 80 ms, grant lạ và phase cũ bị loại | Tiêm tick và frame hợp lệ | Issued/arrival tick và reject reason | Host |
| SW-06 | Freshness và tick wrap | REPORT trùng/cũ, HELLO lặp, CRC lỗi. Kiểm 199/200 ms qua tick wrap | Không refresh. Tới 200 ms, output safe và latch ở lượt Safety đầu tiên | Chạy clock giả, đặt tick gần max | Anchor grant, deadline, state, output | Host |
| SW-07 | Re-arm và replay | Boot khi đang giữ hướng/ARM. Neutral rồi ARM edge; REPORT từ trước ARM. Phát lại sau STOP | Không chuyển động trước RUN mới. Replay bị loại. Phải nhả và có ARM edge sau gate | Tiêm state/input/grant ở cả TX và STM32 | Trace hai đầu, setpoint | Host/mock |
| SW-08 | STOP ưu tiên | Hướng và STOP_REQUEST cùng batch theo hai thứ tự; STOP lặp lúc chờ; STOP hợp lệ đến trễ sau khi đã arm. Giả lập mất STOP khi TX vẫn giữ hướng | Không commit hướng cùng batch; STOP lặp giữ safe; STOP muộn vẫn dừng khi armed; TX không gửi thêm hướng sau STOP | Feed stream vào scheduler mô phỏng | State/epoch và mọi lần apply output | Host |
| SW-09 | Latch và phục hồi | Timeout, lỗi RX hoặc RNG. Chỉ có traffic mới, ACK sớm, ACK đúng khi probe neutral fresh | Giữ fault tới ACK đủ điều kiện. Xóa latch về WAIT_NEUTRAL với epoch mới | Tiêm guard/clock/ACK | Reason, tick, epoch và state | Host |
| SW-10 | Quyền theo phase và TX reset | Gửi hướng ở PROBE/ARM_GATE; ARM ở RUN. Đổi TX ID sau binding | Hướng bị cấm khi disarmed; ARM ngoài gate không làm mới liveness; TX ID mới khi armed gây fault | Test state/phase/IDs | Reject/reset reason và output | Host |
| BD-01 | Baseline thiết kế | Build/flash từng target firmware mới và reboot | Build/flash thành công cho đúng target; STM32 boot mock safe. Có ID phiên | Từng board | Build ID, log flash/boot và board revision | 3 board thử riêng |
| BD-02 | UART hai chiều | GRANT ra, HELLO/REPORT/STOP vào. Frame xen kẽ ở mức tải thử | Byte khớp hai chiều. Parser khôi phục. Không overrun ở tải danh định | Test stub và logic analyzer nếu có | Wire hex, cấu hình và counters | STM32 + USB–UART phù hợp hoặc ESP32 #2 |
| BD-03 | ESP-NOW hai chiều | Hai peer đúng kênh, sai kênh, sai peer, khôi phục. Kiểm CCMP khi áp dụng | Peer đúng trao đổi raw. Sai peer bị loại. Mất kênh có chẩn đoán. Phục hồi được link | Chạy test stub hai chiều | MAC/app log, peer/channel config, timestamp | 2 ESP32 |
| BD-04 | RNG/RX error path | Lặp reset, ghi epoch/boot ID. Tiêm lỗi RNG hoặc gây UART overrun có kiểm soát | ID khác 0. Không quan sát lặp trong tập đo. Lỗi RNG giữ safe; RX fault giữ safe và có thể phục hồi | Reset nút/nguồn và fault injection | Log IDs, reset cause, error/restart trace | Board tương ứng + peer UART nếu cần |
| IT-01 | Luồng ba board | Neutral → ARM mới → thử bốn hướng và STOP | Setpoint trái/phải theo map; STOP zero/disable, yêu cầu ARM lại | Điều khiển mock và đối chiếu trace grant/report | Ba log liên hệ bằng epoch/seq và output | 3 board, Mock Motor |
| IT-02 | STOP latency và ưu tiên | STOP trong lúc queue có hướng. Burst UART/RF. Bấm STOP khi đang MOVING. Thử chặn riêng STOP_REQUEST và giữ nút hướng | Không commit hướng cùng batch. Disable trong mục tiêu 5 ms kể từ cuối frame STOP tại STM32. Khi STOP bị chặn thì TX khóa hướng, STM32 dừng theo timeout nếu đầu vào vẫn giữ hướng. Ghi end-to-end riêng | Dùng trace chung, lặp các tải | Trace RX, mock disable, min/max và số lần | 3 board, capture thời gian |
| IT-03 | Transmitter loss | Tắt ESP32 #1 hoặc làm mất RF lúc MOVING. Bridge vẫn gửi HELLO | Mock disable theo deadline 200 ms + tối đa 5 ms từ mốc grant cuối được chấp nhận. Latch LINK_TIMEOUT | Cắt nguồn/chặn link và theo dõi STM32 | Mốc grant cuối, disable, fault | 3 board |
| IT-04 | Bridge reset và đứt UART | Reset ESP32 #2 khi MOVING, lặp với reset nhanh. Thử ngắt UART | HELLO ID mới làm dừng và latch nếu STM32 còn armed. Nếu hết deadline trước, latch timeout. Không có motion trước recovery/re-arm | Reset hoặc ngắt link có kiểm soát | ID, wire trace, state/disable | 3 board |
| IT-05 | STM32 reset | Reset khi MOVING, giữ hướng ở TX, tiêm frame cũ sau reboot | BOOT safe, epoch mới, không resume. Chỉ chạy sau neutral → ARM edge → RUN mới | Reset STM32, replay capture | Reset cause, epoch và output | 3 board |
| IT-06 | Delayed/duplicate/reorder | Giữ rồi phát REPORT chưa từng nhận sau 80 ms, lặp REPORT, đảo thứ tự. Replay sau STOP/fault | Không refresh hoặc chuyển động từ gói bị loại. Motion mới chỉ qua epoch hợp lệ | Stub bridge hoặc injector có thể định thời, lặp trên tuyến ghép | Hex, tick, counters và output | 3 board + injector/stub |
| IT-07 | Phục hồi có chủ ý | Khôi phục link trong khi TX giữ hướng. Thử ACK sớm, sau đó neutral và ACK đúng | Giữ safe khi giữ hướng/ACK sớm. Sau ACK về WAIT_NEUTRAL. Chỉ chạy sau chu kỳ mới | Thực hiện thao tác đã định | Log ACK, neutral, state và epoch | 3 board |
| IT-08 | TX reset nhanh | Reset ESP32 #1 rồi khôi phục trước deadline | Nếu REPORT ID mới được nhận lúc armed, latch TX_RESET. Nếu không, latch LINK_TIMEOUT. Không tự chạy lại | Reset trên mock đang chạy, thu log cả hai ESP32 | TX boot ID, grant và state | 3 board |
| IT-09 | Nghẽn và watchdog | Burst frame lỗi/log. Ca độc lập cố ý treo superloop khi IWDG bật | Giữ budget hoặc vào fault an toàn. Watchdog reset và BOOT safe khi treo | Tải có kiểm soát, đo jitter và reset cause | Worst-case loop, log lỗi, reset trace | 3 board, debug; IWDG cho ca treo |
| IT-10 | Khôi phục UART | Tiêm frame cắt, mất delimiter, lỗi CRC và overrun trong ca riêng. Gửi lại frame tốt | Parser nhận lại frame sạch. Lỗi mất stream latch. Lỗi cô lập không gia hạn | Injector UART cùng fixture end-to-end | Wire capture, reject reason và output | 3 board + injector/stub |
| MT-01 | Công suất safe khi reset/E-stop | Power-up, reset/brownout có kiểm soát, nhấn E-stop lúc firmware treo | Driver/đầu ra về safe trong từng tình huống. Nhả E-stop không tự cấp chạy | Thử interlock và driver không tải trước, lặp có motor kê bánh | Trace enable/PWM/đường công suất và reset | Driver, nguồn giới hạn dòng, E-stop, motor cho lượt tải |
| MT-02 | Encoder và vòng hở | Quay tay cả hai hướng, PWM thấp mỗi bánh, thử counter wrap | Count/vòng, dấu và RPM theo phép đo. Không đảo dấu bất ngờ | Đo A/B, tốc độ và dòng trên giá thử | Dữ liệu count/RPM/dòng và ảnh đấu nối | Hai motor encoder, driver, dụng cụ đo |
| MT-03 | Hai vòng PI | Setpoint bậc thang từng bánh và hai bánh, duty saturation, STOP/đảo chiều | PI bám theo tiêu chí đã duyệt. Integrator reset khi dừng. Đảo chiều chỉ sau khi đạt điều kiện dừng | Ghi mẫu có timestamp trên giá thử | Đồ thị setpoint/RPM/duty, settling/overshoot | Hai motor encoder, driver |
| MT-04 | Safety khi có tải motor | STOP, mất TX/UART, reset, mất encoder sau khoảng cho phép đã chốt | Disable đúng logic, báo reason. Đo thời gian bánh dừng. Không tự re-arm | Giá thử kê bánh, tốc độ thấp, E-stop sẵn sàng | Trace grant/enable, RPM và thời gian dừng | 3 board, hai motor, driver, E-stop |

## 5. Unit test bổ sung và ca nghiệm thu theo Phiếu

| ID | Đối tượng và stimulus | Expected / bằng chứng | Phụ thuộc |
| --- | --- | --- | --- |
| UT-01 | Codec encode/decode sáu frame, vector ASCII CRC, length/flags/CRC/source sai | Đối chiếu expected bytes với actual, đúng mã lỗi, không đọc ngoài buffer | Host |
| UT-02 | COBS rỗng, zero liên tiếp/cuối, 34 byte toàn zero/nonzero, code zero hoặc overrun | Hex khớp, reject mã lỗi, canary buffer nguyên | Host |
| UT-03 | Parser cắt tại mọi byte, 9/10 ms, thiếu cả hai delimiter, nhiễu/overflow | Chunking hợp lệ cho cùng output. Ca lỗi tái đồng bộ và counters đúng | Host |
| UT-04 | Grant CREATED/BUSY/replace/TX start/TC/FAIL và callback muộn | Chỉ START thật có issued_at, chỉ TC đúng generation mở eligibility. Terminal không hồi sinh | Host |
| UT-05 | TX drain tại 9/10 ms, 79/80 TTL, seq wrap, reserve đạt nửa chu kỳ, tick wrap | Deadline đúng biên. Terminal, epoch, watermark và slot occupancy đúng | Host |
| UT-06 | REPORT trước TC, REPORT sau TC nhưng event callback chưa drain, replay/duplicate/out-of-order, phase đổi | Xử lý TX status trước eligibility, consume đúng một lần, không refresh trái phép | Host |
| UT-07 | STOP không grant, sai peer/source/CRC, STOP replay ở mọi state, mất STOP khi giữ hướng | Chỉ STOP hợp lệ dừng; WAIT_NEUTRAL idempotent; Hand không phát hướng lại | Host |
| UT-08 | RX nhiều slice, STOP sau budget, frame STOP partial, byte/lỗi tới giữa kiểm và commit | Không publish hoặc gia hạn trước khi phân loại hết. Rollback cập nhật tạm. Chứng minh mọi lần ghi output | Host |
| UT-09 | STOP + hướng, neutral + hướng, direction + ARM, fault/deadline + REPORT cùng đợt | Nhánh hạn chế thắng. Trạng thái và reason đúng. Không có transient enable | Host |
| UT-10 | Boot giữ nút, PROBE → gate, ARM cũ/duplicate, neutral RUN, đổi ID, HELLO trễ | Mỗi ARM cần edge đúng epoch/phase. Lệnh reset/cũ không tự chạy | Host |
| UT-11 | FAULT, ACK sớm/giữ, ACK cùng đợt STOP, neutral hết 80 ms, clear rồi replay | Latch giữ đến edge hợp lệ; ACK chỉ về WAIT_NEUTRAL với epoch mới | Host |
| UT-12 | Seed 0/lỗi RNG, seed gần wrap, epoch exhaustion, reset inject seed lặp | Không cấp epoch 0 hoặc trùng trong boot, fail closed lỗi seed/cạn. Fixture seed lặp xuyên boot thể hiện giới hạn xác suất. Log chuỗi epoch | Host |
| IT-11 | Burst có STOP sau slice đầu hoặc giữa kiểm và publish. Tạo RX backlog | Không commit motion mới. Kiểm timing, RX_BACKLOG nếu kéo dài. Trace cursor/partial/enable | 3 board + UART injector/capture |
| IT-12 | So latency với budget, 3 m và 5 m. Mất STOP, sai peer, RF fail, UART TX failure | Báo p50/p95/max, phân loại mất gói và nguyên nhân. Xác nhận fallback timeout | 3 board + RF/UART capture |
| AT-01 | Găng thực ngoài bàn, IMU hiệu chuẩn, phạm vi 3 m/5 m, đổi mode | Video/sơ đồ bố trí, log lệnh/độ trễ và hành vi đổi nguồn qua dừng | Mô hình + găng + PC |
| AT-02 | Tiếng Việt, held-out dataset, câu ngoài tập, xác nhận/hủy, xác nhận trùng | Log chính xác hướng/khoảng cách, thời gian xử lý, không chạy với câu ngoài tập/chưa xác nhận; ACK và tiến độ | PC/micro, xe cho lượt end-to-end |
| AT-03 | Tiến/lùi cả sáu mức và quay trái/phải 90° | Đo bằng thước/mốc góc ngoài hệ thống, lưu lệnh/actual/sai số, điều kiện sàn và độ trễ | Xe thực, bánh đo độc lập, thước/mốc góc |
| AT-04 | Vật cản trước/sau, ngắt/đóng băng cảm biến, kiểm qua reset | Trace thời điểm phát hiện, mã lỗi, dừng, quãng dừng và recovery | Xe + cảm biến trước/sau |
| AT-05 | Bánh chủ động quay khi thân không dịch chuyển, mô phỏng mất bánh đo | Ghi đồng thời encoder chủ động và bánh đo, mã bất nhất, dừng và phục hồi có kiểm soát | Xe + bánh đo độc lập + giá thử |
| AT-06 | Tổng hợp bộ dữ liệu, log, build, sơ đồ, cấu hình, quy trình vận hành và báo cáo | Đủ artefact truy vết đến lượt chạy, nêu giới hạn và tiêu chí đã được duyệt | Các đợt đánh giá chính thức |

## 6. Ghi kết quả và giới hạn nghiệm thu

Mỗi lượt ghi Test ID, ngày, commit/build, cấu hình, đầu vào, expected, actual, đường dẫn log/trace và kết luận theo đúng lượt. Các ngưỡng mock 20/80/200/5 ms và UART gap 10 ms là mục tiêu đề xuất. Chỉ ghi PASS khi thực sự chạy, đạt expected và có bằng chứng. Ghi rõ N/A hoặc blocked theo phần cứng, cùng lỗi mở và lần thử lại. Phạm vi đã đối chiếu Phiếu. Phiếu yêu cầu đo sai số, độ trễ và xử lý lỗi. Các ngưỡng định lượng cụ thể của thiết kế còn chờ phê duyệt và thực nghiệm.

**Tài liệu liên quan** · [Architecture](SYSTEM_ARCHITECTURE.md) · [Protocol](PROTOCOL_DESIGN.md) · [Safety](SAFETY_STATE_MACHINE.md) · [Review changelog](REVIEW_CHANGELOG.md)


## Current validation plan

Cập nhật07/12/2026 · thiết kế hai encoder/passive caster. M6.4B giữ conditional
simulated scope; [M6.4C checkpoint](M6_4C_DUAL_MOTOR_ENCODER_POWERED.md) có Conditional
Hardware PASS theo phase bench. M7.1A nay Conditional Hardware PASS trong scope
individual unloaded bench/approximate visual CPR và powered A active STOP. M7.1B
speed estimation và control M7/M8–M10 vẫn planned/chưa chạy; không kế thừa PASS
ngoài scope. Source gate vẫn áp dụng cho các lượt powered tiếp theo.

| Nhóm | Mốc | Kiểm tra và evidence cần có |
|---|---|---|
| CV-DUAL | M6.4C Conditional Hardware PASS | Eight commands across phases, sáu cuối real dual, signed crossings/final stationary STOP; topology/active STOP/PWM/current/sag/thermal vẫn mở; không coi A-only là dual-real test |
| CV-CAL | M7.1A conditional; M7.1B planned | Nominal1400 A/B visual corroboration, A RIGHT/B LEFT và sign−1/+1; precision repeats/RPM/speed còn mở; contaminated/discrepant trials giữ và ghi giới hạn |
| CV-PI | M7.2 | Reference/measured/PWM, step response, saturation/anti-windup/integral reset, safe reversal, faults/no restart; threshold từ dữ liệu |
| CV-ODOM | M7.3 | Đo diameter/track width, continuous forward/backward, left/right90°, thước/mốc góc ngoài hệ thống, sai số/repeatability/sàn; không dùng odometry làm ground truth |
| CV-MOTION | M7.4 | Command/PWM/encoder/time fault injection có kiểm soát, grace/persistence/transients, different setpoints khi quay, both-stop/inhibit/latch/recovery; không kết luận slip độc lập |
| CV-OBSTACLE | M8 | Trước/sau, invalid/timeout, vùng phủ và quãng dừng, fault/recovery→Safety; model/pin chưa chốt |
| CV-VOICE | M9/M10 | English only, continuous/no metre parameter, angle turn default90°, confirmation10s/cancel/expiry, immediate STOP, source exclusivity, không bypass STM32 guards |
| CV-SAFETY | M9/M10 | Full Hand/Voice/Bridge/STM32, stale/replay/invalid/link loss/reset/STOP/fault/recovery, source switch qua dừng, output inhibit và no auto-resume |
| CV-SYSTEM | M10 | Functional/speed/turn/motion accuracy, end-to-end latency, controlled faults, datasets/evidence/thesis/demo; host/bench/model phân biệt |

Mọi lượt ghi actual setup/commit/ELF hash, input, reference/actual, timestamps,
log/capture, PASS/FAIL/NOT RUN và giới hạn. Ngưỡng accuracy/monitor/PI không chốt
khi chưa đo; không dùng một mẫu encoder đơn lẻ làm fault diagnosis. Main switch
không chứng minh overcurrent/interlock adequacy. Không chủ động stall dài, không
hardware fault injection khi chưa có điều kiện nguồn/giá thử phù hợp.

Không còn kế hoạch AS5600/measuring-wheel bench hoặc independent discrepancy
fixture. M7.4 dựa drive feedback có giới hạn quan sát; không tương đương AT05
lịch sử. I2C cho IMU/obstacle nếu được chọn vẫn tồn tại. Original requirements
được giữ trong [traceability](REVIEW_CHANGELOG.md#current-design-traceability).


M7.1A detailed acceptance/evidence ở [report](M7_1A_ENCODER_CALIBRATION_BENCH.md).
VM-OFF STOP520ms và powered A STOP478ms là total run durations, không là response
latency. Final48/49 stationary không bổ sung active STOP. Planned≥3 repeat/direction
instrumented calibration chưa hoàn thành; không đánh dấu precision CV-CAL hoặc
legacy MT02 speed accuracy PASS. M7.1B chưa triển khai trong checkpoint này.
