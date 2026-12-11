> **04/12/2026 — Phân loại nguồn:** nội dung Task01 Revision2 bên dưới giữ nguyên
> làm traceability yêu cầu gốc/lịch sử. Không dùng các dòng bánh đo/AS5600, Voice
> tiếng Việt/sáu khoảng cách hoặc inventory12/11 làm thiết kế hiện hành.
> Xem [current design traceability](#current-design-traceability),
> [design decisions](../architecture/DESIGN_DECISIONS.md),
> [architecture](../architecture/SYSTEM_ARCHITECTURE.md) và
> [roadmap](../architecture/IMPLEMENTATION_ROADMAP.md). Không sửa Phiếu gốc.

# REVIEW_CHANGELOG

**DRAFT — Pending Approval**  
**TASK 01 · Revision 2 · 12/11/2026**

## 1. Căn cứ và phân loại

- **Yêu cầu chính thức.** Đã đọc sheet `Cử nhân` của Phiếu giao nhiệm vụ. Nguồn chính cho phạm vi là §3.4/A36 và §4/A57, A62, A67. §3.1–3.2/A26, A30 cung cấp mục tiêu kiến thức và công nghệ. Phiếu lập kế hoạch 17 tuần, nội dung thiết kế tuần 5–10, xây dựng chương trình tuần 9–15 và thử nghiệm/đánh giá tuần 12–17. [Phiếu giao nhiệm vụ](https://chatgpt.com/library?file_id=libfile_9c49996af61081918c928e2de9b7d51e&account_id=personal)
- **Quyết định đã xác nhận.** Dùng phương án B với Grant/Epoch hai chiều qua ESP-NOW và UART; STM32F407 quyết định chuyển động. Tuần 10/17 theo trạng thái do người dùng xác nhận. Một STM32F407 và hai ESP32 đã build/flash firmware thử nghiệm. Hai GA12-N20 có encoder là dự kiến tuần 11 nếu linh kiện về. `PROJECT_STATUS.md` được mô tả là chưa có nội dung, và không tìm thấy bản file đọc trực tiếp.
- **Phương án đề xuất.** Module, wire schema mock, lifecycle, scheduler, timing, ACK cục bộ, phương án interlock, cấu hình peer, các giá trị PI và cách tích hợp phần cứng chờ phê duyệt hoặc đo. Bản khảo sát là thiết kế tham khảo, dùng đối chiếu kỹ thuật. [Khảo sát ngày 25/10/2026](https://chatgpt.com/library?file_id=libfile_a1105b3ec3908191862acb7694b7ae6c&account_id=personal)
- **Chưa kiểm chứng.** Phiên bản SDK/CubeF4 và cấu hình pin/clock trên phần cứng, UART/ESP-NOW, IWDG, tích hợp ba board, encoder, motor, cảm biến, liên kết PC và các chức năng hành trình chưa có bằng chứng thực nghiệm trong lần review này. Kiểm tra vector chỉ đối chiếu dữ liệu tài liệu.

## Requirements Traceability

Mã R dưới đây phục vụ truy vết trong repo. Mọi dòng đều còn chờ triển khai hoặc bằng chứng. Mục 3.2 liệt kê công nghệ tham chiếu chính thức. Cấu hình cụ thể và mọi thay thế cần xác nhận với GVHD. Mã ca thử trỏ đến [Integration Test Plan](INTEGRATION_TEST_PLAN.md).

| ID | Nguồn trong Phiếu | Yêu cầu hoặc đầu ra chính thức | Module phụ trách | Ca thử / khoảng trống |
| --- | --- | --- | --- | --- |
| R-01 | §3.2 A30, §4 A57/A62 | Phân vai găng, PC, ESP32 bridge và STM32; ESP-NOW, Wi-Fi/UDP, UART. Firmware C/HAL, STM32CubeIDE và ESP-IDF | `gesture_tx`, `espnow_link`, `bridge`, `uart_transport`, `pc_link`, `command_manager` | BD-01–03, IT-01, AT-01/02. Mock chỉ bao phủ đường găng. |
| R-02 | §3.4 A36, §4 A57/A62 | Mô hình khoảng 15–20 cm chạy sàn phẳng, không chở người. Găng điều khiển không dây trong phạm vi thử 3–5 m | Cơ khí, `gesture_input`, `gesture_tx`, `bridge` | IT-12 kiểm đường truyền, AT-01/03 kiểm mô hình và găng thật. |
| R-03 | §3.2 A30, §3.4 A36, §4 A62/A67 | Tiếng Việt trên PC, xác nhận lệnh, hiển thị tiến độ, lưu log; Whisper small đa ngôn ngữ local bằng whisper.cpp và Python/Tkinter được nêu | `pc_voice`, `pc_link`, `command_manager`, `diagnostics` | AT-02. Chờ UI, schema hành trình, quyền sở hữu nguồn và bộ tiếng nói held-out. |
| R-04 | §3.4 A36, §4 A62/A67 | Tiến/lùi 0,2 / 0,5 / 1 / 2 / 3 / 5 m, trái/phải 90°, dừng. Đo sai số quãng đường và góc | `mission_manager`, `motion_control`, `odometry`, `motor_output` | IT-01 kiểm lệnh hướng mock, AT-03 kiểm hành trình thật. |
| R-05 | §3.1–3.2 A26/A30, §4 A52/A62 | Điều khiển tốc độ, giữ hướng. Nghiên cứu PI, odometry. Encoder AB, TB6612FNG trong danh mục công nghệ | `encoder`, `motion_control`, `motor_output`, `odometry` | MT-01–03, AT-03. Chờ motor, driver, nguồn, đo count/vòng và hiệu chuẩn. |
| R-06 | §3.4 A36, §4 A57/A62/A67 | Bánh đo độc lập và phát hiện bất nhất giữa bánh chủ động với dịch chuyển. Thử bánh quay nhưng xe không tiến | `odometry`, `motion_monitor`, `safety_fsm` | AT-05. Cần bánh đo, cảm biến AS5600 theo Phiếu và phép đo ngoài. |
| R-07 | §3.4 A36, §4 A62/A67 | Giám sát vật cản cả trước/sau và lỗi cảm biến. Dừng, khôi phục có kiểm soát | `obstacle_monitor`, `safety_fsm`, `diagnostics` | AT-04. Chờ cảm biến, wiring, vùng phủ và ngưỡng dựa trên quãng dừng. |
| R-08 | §3.4 A36, §4 A52/A62/A67 | Quản lý chế độ, seq, xác nhận, timeout. Thử mất liên lạc, gói lỗi/trùng và khôi phục | `protocol_codec`, `uart_framing`, `grant_engine`, `command_manager`, `safety_fsm` | SW-01–10, UT-01–12, IT-03–08/10–12, AT-02. ACK lệnh chính thức cần đặc tả thêm. |
| R-09 | §3.4 A36, §4 A52/A67 | Thử dừng khẩn, lỗi và hồi phục. Theo dõi watchdog trong thiết kế | `safety_fsm`, `motor_output`, interlock phần cứng, `diagnostics` | IT-02/09, MT-01/04, AT-04/05. Chưa đo interlock thực. |
| R-10 | §3.4 A36, §4 A57/A67 | Kiểm từng module và tích hợp, hiệu chuẩn, đo độ trễ, sai số quãng đường/góc, thử tiếng nói ngoài tập hiệu chỉnh và câu ngoài tập | `diagnostics`, runner host, bộ fixture, thiết bị đo và bộ dữ liệu | SW/UT/BD/IT/MT, AT-01–05. Ngưỡng chấp nhận chính thức cần phê duyệt. |
| R-11 | §3.4 A36, §4 A67 | Mã nguồn, sơ đồ, cấu hình, tài liệu vận hành, bộ dữ liệu và báo cáo đánh giá | Quản lý phiên bản, BOM, quy trình test và hồ sơ thực nghiệm | AT-06. Tài liệu thiết kế hiện tại là một phần hồ sơ. |

## 3. Mâu thuẫn và phần còn thiếu

| Chủ đề | Khảo sát / Revision 1 | Điều chỉnh Revision 2 và việc còn mở |
| --- | --- | --- |
| Hành trình và nguồn lệnh | Task 01 kiểm bốn hướng với Mock Motor. Khảo sát dùng điều khiển hướng/giọng nói cơ bản | Phiếu yêu cầu sáu mức khoảng cách và quay 90°. Thêm ranh giới `mission_manager`, odometry và AT-03. Chốt ngữ nghĩa cử chỉ, chiều quay, xác nhận và giao thức lệnh hành trình. |
| Đo dịch chuyển | Khảo sát và Rev 1 tập trung hai encoder bánh chủ động và PI | Bánh đo độc lập và phát hiện bất nhất là đầu ra chính thức. Hai GA12-N20 encoder chỉ hỗ trợ phản hồi bánh chủ động. Chốt cấu hình bánh đo/AS5600, quy đổi và fixture tái tạo bánh quay không tiến. |
| Vật cản | Khảo sát ưu tiên phát hiện phía trước | Phiếu yêu cầu trước và sau. Bổ sung module hai hướng và AT-04. Kiểm số cảm biến, địa chỉ I2C, XSHUT và vùng phủ. |
| Driver | Khảo sát nêu DRV8833 là ứng viên | Phiếu nêu TB6612FNG. Đối chiếu điện áp, dòng kẹt và nhiệt với đúng biến thể GA12-N20 và module. Trao đổi GVHD nếu cần đổi driver. |
| PC và xác nhận | Rev 1 để ngỏ transport PC, mock GRANT/REPORT | Phiếu nêu Wi-Fi/UDP, Whisper small local tiếng Việt, xác nhận, hiển thị tiến độ và log. Chốt schema, điều phối nguồn, retry/idempotency và ảnh hưởng RF. GRANT chỉ cấp quyền trả REPORT. Xác nhận người dùng và ACK thực thi hành trình là chức năng riêng. |
| Tiến độ và chỉ tiêu | Khảo sát có kế hoạch nội bộ 10 tuần và các số mục tiêu riêng | Theo kế hoạch 17 tuần của Phiếu và mốc tuần 10 do người dùng xác nhận. Các mục tiêu timing Task 01 và dung sai motor là tiêu chí đề xuất. Số liệu chỉ có sau đo. |

## 4. Thay đổi kỹ thuật so với Revision 1

| Thay đổi | Hành vi được đặc tả | Ca thử chính |
| --- | --- | --- |
| Grant lifecycle và timing | CREATED chưa có issued_at; UART start ghi issued_at; UART TC đúng generation mở eligibility. Terminal không hồi sinh | UT-04–06, BD-02, IT-12 |
| STOP và scheduler | STOP hợp lệ độc lập epoch/grant. Khóa phát hướng tại Hand, ưu tiên Bridge, xóa pending tại STM32. RX còn backlog/partial chặn commit và gia hạn | UT-07–09, IT-02/11/12 |
| Re-arm/recovery | Neutral mới → cạnh ARM mới → RUN mới. Fault giữ latch tới ACK cục bộ hợp lệ; STOP và lỗi thắng ứng viên chạy | UT-09–11, IT-04/05/07/08 |
| Seq và epoch | So sánh modulo, không tái cấp seq trong epoch. Epoch tăng từ seed BOOT và không lặp trong cùng boot. Nguy cơ trùng xuyên boot hữu hạn | UT-05/06/10/12, BD-04 |
| Nguồn và fixture | Đổi URL RM0090 sang đường dẫn ghi rõ STM32F4, đối chiếu danh mục ST. Kiểm header ESP-IDF v5.4.1/v5.5.1, toàn bộ frame CRC/COBS và COBS thuần. Phiên bản cài trên board chờ xác minh | SW-01, UT-01–03, BD-01–03 |

## 5. Quyết định còn cần phê duyệt

1. Mốc điều khiển thử 20/80/200/5 ms, gap/TX-drain/RX-backlog 10 ms, tiêu chí latency và policy giữ output đã cấp tới deadline cũ khi RX chưa phân loại.
2. Wire schema v1, thời điểm issued_at/TC, policy STOP replay fail-safe, seed epoch/RNG, cách bind peer và điều kiện CCMP trước khi bật công suất.
3. Giao diện neutral, ARM, ACK cục bộ và chính sách fault/reset khi lắp motor. Chốt interlock E-stop, polarity enable và coast/brake theo phần cứng.
4. Lệnh hành trình, ACK ứng dụng, chuyển nguồn, tiêu chí sai số quãng đường/góc, ngưỡng bất nhất/vật cản và giới hạn dừng. Chốt BOM motor, driver, bánh đo và cảm biến với GVHD khi cần.

## 6. Rủi ro đối với tuần 11

| Rủi ro | Tác động và bằng chứng cần có |
| --- | --- |
| Motor chưa về hoặc khác biến thể | Trì hoãn vòng hở và PI. Xác minh điện áp, dòng, nguồn và dạng A/B theo đúng mã hàng trước khi đấu. |
| Driver, nguồn và trạng thái reset | TB6612FNG hoặc module có thể không phù hợp với tải thực. Đo dòng, sụt áp, nhiệt, STBY/PWM và interlock độc lập trên bench trước lượt tải. |
| Tài nguyên timer/GPIO và encoder | Hai timer AB, PWM, UART, I2C và debug cần pin map đã kiểm. Đo count/vòng, chiều, nhiễu và độ phân giải ở tốc độ thấp trước PI. |
| Thiếu bánh đo hoặc ToF sau | Có thể chạy thử PI từng bánh, nhưng chưa đủ dữ liệu chứng minh dịch chuyển, bất nhất và bảo vệ trước/sau theo Phiếu. |
| Lỗi timing ba board hoặc motor gây nhiễu nguồn/RF/UART | Giữ mốc mock tách biệt. Đo lại timing và fault injection ở cấu hình công suất, trên giá thử với E-stop đã kiểm. |

**Tài liệu liên quan** · [Architecture](SYSTEM_ARCHITECTURE.md) · [Protocol](PROTOCOL_DESIGN.md) · [Safety](SAFETY_STATE_MACHINE.md) · [Integration tests](INTEGRATION_TEST_PLAN.md)


## Current design traceability

04/12/2026 — bảng đối chiếu phạm vi kỹ thuật hiện hành với các yêu cầu được dẫn
lại trong bảng R-01..R-11 phía trên. Không chuyển design change thành kết quả
nghiệm thu yêu cầu gốc. File XLSX/Phiếu gốc không có trong tracked repository;
revision này đối chiếu phần dẫn đã lưu, không tuyên bố mở/đọc lại Phiếu bên ngoài.

| Yêu cầu dẫn lại | Kiến trúc/phạm vi hiện hành | Tình trạng và ca thử dự kiến |
|---|---|---|
| R-01 communication roles | Giữ STM32 authority, Hand/Bridge, ESP-NOW/UART, PC Wi-Fi/UDP, Grant/Epoch | Giữ evidence M1–M6.4B; full integration M9 còn mở |
| R-02 model/glove | Mô hình, hai bánh dẫn động + passive caster; Hand IMU hiện hữu | Khung/caster tồn kho chưa xác minh; model validation M10 |
| R-03 Voice tiếng Việt trong nguồn gốc | English only, giữ module Voice hiện có; xác nhận10s, STOP ngay không xác nhận; exclusive HAND/VOICE | Khác ngôn ngữ so với mô tả gốc; UDP inhibited chưa chứng minh authorized motion; CV-VOICE ở current test plan |
| R-04 sáu mức mét/90° | Forward/backward continuous, không tham số mét trong Voice; angle turn mặc định90° | Sáu khoảng cách không là Voice scope hiện hành. M7.3/M10 đo ngoài displacement/turn, CV-ODOM; không đổi protocol trong revision này |
| R-05 speed/PI/encoder | Hai encoder tích hợp, TIM2/TIM3, dual PI, wheel odometry | M6.4B simulated VM-OFF; M6.4C07/12 conditional powered bench: A-only trước B TIM3, sáu commands sau real dual; M7.1A nay conditional unloaded bench, nominal1400 visual corroboration và mounted-wheel signs; precisionCPR/RPM/PI/ground chassis motion chưa kiểm chứng, M7.1B–M7.3 planned |
| R-06 measuring-wheel discrepancy | **SUPERSEDED** trong triển khai: passive caster, bỏ AS5600/nhánh riêng; Motion Fault Monitor dựa command/PWM/drive-encoder | Không đáp ứng phép đo độc lập hoặc independent slip detection cũ. M7.4 planned; CV-MOTION kiểm feedback faults, không phải AT05 bánh đo độc lập |
| R-07 front/rear obstacles | Giữ cả hai phía, validity/timeout→Safety | Inventory/model chưa xác minh; M8 planned, CV-OBSTACLE |
| R-08/R-09 authority/STOP/faults | Giữ Grant Engine/Command Manager/Safety FSM, validation/timeout/inhibit/no auto-resume | Không suy yếu guard; full-system STOP/recovery và independent interlock còn mở; CV-SAFETY |
| R-10/R-11 tests/evidence/docs | Giữ calibration/measurement/fault injection/logs và báo cáo | M10 planned; tách host/bench/model; preserve archive và acceptance, không tạo số đo |

Tên MOTOR_NO_RESPONSE/WRONG_DIRECTION/SPEED_DEVIATION/UNEXPECTED_MOTION/
ENCODER_DATA_FAULT là chức năng dự kiến, chưa enum/implementation. M7.4 dùng
startup/stopping grace, empirical threshold/persistence; zero counts không đủ
chẩn đoán kẹt hoặc mất encoder. Wheel odometry chịu slip/geometric/backlash drift.
[Current validation plan](INTEGRATION_TEST_PLAN.md#current-validation-plan) quy
định các nhóm thử thay phạm vi cũ; CV-DUAL có conditional evidence M6.4C,
các nhóm M7–M10 vẫn PLANNED/chưa chạy.

Đã đọc/đối chiếu: AGENTS, PROJECT_STATUS, README, architecture/Safety/protocol,
Voice UDP, Task01 traceability/test plan, báo cáo tiến độ16/11, audit M6/encoder/
dual, checkpoint M6.3/M6.4B, runbook và Hand D4.1 hardware notes. Nguồn hiện hành
được định danh trong design log. Không tìm thấy BOM/purchase list riêng trước
revision này; [CURRENT_HARDWARE_BOM](../hardware/CURRENT_HARDWARE_BOM.md) là nguồn
hiện hành mới. Các báo cáo M6 lịch sử và toàn bộ archive giữ nguyên.


### M6.4C evidence update — 07/12/2026

[Checkpoint](M6_4C_DUAL_MOTOR_ENCODER_POWERED.md): Conditional Hardware PASS
cho powered dual bench/real feedback trong cấu hình theo phase. R05 được bổ sung
signed net counts và modular zero crossings; không coi là CPR/RPM accuracy hoặc
closed-loop PI. R09 có final stationary STOP, chưa active-motion STOP. R10/R11
có486 originals/34 coherent snapshots, missing originals liệt kê và25 host suites/
13 target builds mới. Không thay yêu cầu gốc hoặc suy ra full-system acceptance.
M7.1 Encoder Calibration & Speed Estimation là mốc kế hoạch tiếp theo, chưa triển khai.


### M7.1A evidence update — 07/12/2026

[Checkpoint/report](M7_1A_ENCODER_CALIBRATION_BENCH.md),
[862 originals/60 coherent captures](evidence/M7_1A_CALIBRATION/README.md):
Conditional Hardware PASS, isolated individual unloaded bench. R05 có approximate
visual CPR corroboration, nominal1400 A/B, mounted A RIGHT/B LEFT và future
command/encoder signs−1/+1; không phải precision/repeated calibration hoặc speed
regulation. A2000 excluded do possible handling, B1000 discrepant và A nonrotation
root cause chưa rõ đều giữ lại. R09 có powered A active STOP (478ms total run,
không đo STOP latency); không gán B active STOP hoặc full-system safety PASS.
Derived vehicle command mapping chưa chạy trên mặt đất. R10/R11 có fresh26-suite
normal/sanitizer,15 builds và đầy đủ manifest; hai failed erase flash logs giữ riêng.
Original requirements/history không sửa; M7.1B Encoder Speed Estimation planned,
chưa triển khai, calibration uncertainty và source protections tiếp tục áp dụng.


## ICR transition — operator decision 11/12/2026

Option B is approved: [ICR B1](../architecture/ICR_B1.md) replaces Grant/Epoch,
Atomic Closure and Work Budget in the new execution path. Previous entries are
historical. This changes implementation, not the official thesis requirements.
The original assignment XLSX/PDF is not locally available in this task; use the
preserved R-01–R-11 table above, not a claim of re-reading or100% compliance.

| Requirements | B1 / retained plan |
|---|---|
| R-01 roles/protocols | Hand/Bridge/STM32 C, ESP-NOW/UART implemented/host tested/built; real link test pending; PC/UDP B3 |
| R-02 model/range | B1 no model/range measurement; B5 pending |
| R-03 Voice | English recognition retained vs official Vietnamese description;10s movement confirmation, immediate STOP, exclusive mode planned B3 |
| R-04 movement/measurement | Four direction requests + STOP logically tested B1; continuous F/B and default90° turns retained for motion/Voice; six distance commands absent from current Voice scope; experimental measurement pending |
| R-05 PI/encoder/motor | Historical M6/M7 results preserved; ICR adapter B2, MOTOR-STARTUP-01 OPEN |
| R-06 independent measurement wheel | Previous operator decision excludes independent wheel/AS5600; drive-encoder monitor does not satisfy independent slip/discrepancy measurement |
| R-07 obstacles | M8 software cores preserved; real front/rear hardware acquisition/integration B4 pending |
| R-08 modes/seq/validity/timeout | Session/sequence/freshness/STOP/no resume implemented and host tested; B1 rejects VOICE, full source ownership B3 pending |
| R-09 faults/recovery/watchdog | Fault latch, K0 recovery, inhibited sink tested on host; hardware fault/timing/interlock unverified; no configured STM32 IWDG added |
| R-10/R-11 experiments/docs | Commands, logs, configuration/source/artifact hashes, preservation and future runbook recorded; B5 evaluation/report pending |

Official requirements, current operator decisions, B1 engineering thresholds and
historical implementation choices are distinct.200ms timeout/120ms beacon/64-byte
slice are B1 engineering settings, not new official acceptance requirements.
