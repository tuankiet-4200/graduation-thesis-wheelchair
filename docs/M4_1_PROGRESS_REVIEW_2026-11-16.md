# Báo cáo tiến độ ĐATN — 16/11/2026

**M4.1 Bidirectional HELLO/GRANT(PROBE) Functional PASS — Stability Pending.**

Bản chuẩn bị ngày15/11/2026 cho buổi báo cáo16/11/2026. Firmware dùng để trình
bày là checkpoint đã được người dùng chạy trên board, không sửa production
trong phiên audit này. Kết quả hiện tại chứng minh giao tiếp UART hai chiều và
xác thực PROBE trong cấu hình giữ motor bị inhibit; chưa nghiệm thu UART
stability, fault injection hoặc toàn bộ recovery.

## 1. Căn cứ, checkpoint và phạm vi bằng chứng

- Kết quả hardware mới nhất do người dùng cung cấp trong yêu cầu phiên này là
  nguồn ưu tiên. Số liệu hai MCU lấy ở các thời điểm khác nhau, không phải log
  đồng bộ hoặc phép đo end-to-end trên cùng timebase.
- Git tại đầu audit: branch `main`, HEAD `e6c19f2`, tag
  `checkpoint/m4.1-bidirectional-functional-pass`; staged0, unstaged0,
  untracked0. Local branch ahead2 so với remote-tracking `origin/main` ở
  `6cfbb78`; không fetch nên đây không phải kiểm tra trạng thái GitHub trực tiếp.
- Checkpoint trước: `b77d3d0`, tag `checkpoint/m4.1-hello-oneway-safety-pass`.
  Hai commit đã có trước phiên này; không tạo commit, tag hoặc sửa lịch sử.
- [PROJECT_STATUS](../PROJECT_STATUS.md) cập nhật12/11 còn ghi M4 chưa bắt đầu,
  không phản ánh hardware mới. Giữ file đó nguyên trạng theo yêu cầu.
- Đọc [Architecture](architecture/SYSTEM_ARCHITECTURE.md),
  [Protocol Revision2](protocols/PROTOCOL_DESIGN.md),
  [Safety Revision2](architecture/SAFETY_STATE_MACHINE.md),
  [Test plan](testing/INTEGRATION_TEST_PLAN.md) và
  [Requirements Traceability](testing/REVIEW_CHANGELOG.md).
  Nhãn DRAFT và các trạng thái lịch sử trong những tài liệu này không thay thế
  quyết định triển khai và bằng chứng mới đã được người dùng xác nhận.
- Không tìm thấy bản gốc Phiếu giao nhiệm vụ XLSX/PDF/DOCX trong repository hoặc
  attachments truy cập được. Đối chiếu yêu cầu dưới đây dùng bảng truy vết đã có,
  chưa xác minh lại bản gốc. **Nội dung bản gốc mới nhất: UNKNOWN**.
- **Tuần hiện tại tại ngày16/11: UNKNOWN.** Mốc cuối được xác nhận là tuần10/17
  ngày11/11; không suy ra tuần11 từ ngày lịch. Thời hạn24/09/2026–13/01/2027 là
  thông tin được dẫn lại trong tài liệu kiến trúc, cần đối chiếu Phiếu gốc.

## 2. Mục tiêu và kiến trúc hệ thống

Mục tiêu là mô hình xe lăn điều khiển bằng cử chỉ và giọng nói tiếng Việt, có
điều khiển chuyển động, giám sát và xử lý lỗi. STM32F407 giữ quyền quyết định
chuyển động cuối cùng. Theo bảng truy vết, mô hình khoảng15–20cm chạy sàn phẳng,
không chở người; đây không phải hệ thống đã được chứng nhận an toàn cho người.

```mermaid
flowchart LR
    H["ESP32 Hand + cử chỉ<br/>chưa tích hợp"] <-->|"ESP-NOW dự kiến"| B["ESP32 Bridge<br/>UART2"]
    PC["PC: tiếng Việt và xác nhận<br/>chưa triển khai"] -. "Wi-Fi/UDP dự kiến" .-> B
    B -->|"HELLO: GPIO17 → PA3"| S["STM32F407VET6<br/>USART2, Grant/Epoch, Safety"]
    S -->|"GRANT phase0 PROBE: PA2 → GPIO16"| B
    S --> M["Mock Motor<br/>output inhibited"]
```

```mermaid
sequenceDiagram
    participant B as ESP32 Bridge
    participant S as STM32
    B->>S: BRIDGE_HELLO, boot_id khác0, epoch0/seq0, khoảng100ms
    Note over S: M1 kiểm CRC/COBS/schema; bind Bridge<br/>RX closure và fresh atomic validation
    S->>B: GRANT(type0x01, phase0), bridge_boot_id, epoch, seq
    Note over B: Kiểm CRC/schema/ingress/boot_id/sequence<br/>probes++, không gửi REPORT trong M4.1
    Note over S: Guard/Transport và hard motor inhibit vẫn giữ
```

PROBE là phase0 của GRANT, không phải packet type riêng. Cùng M1 codec được
build trực tiếp trên hai nền tảng; little-endian, CRC-16/IBM-3740 và COBS.
Bridge hiện chỉ phát HELLO, nhận/kiểm GRANT và ghi diagnostics. Chưa có Hand,
ESP-NOW forwarding, REPORT hoặc ARM/RUN từ peer thực.

Cấu hình bench: ESP32 Bridge Type-C ESP-32D, ESP-IDF5.4.1; GPIO17 TX→PA3 RX,
PA2 TX→GPIO16 RX, GND chung, 115200/8N1/logic3,3V. STM32 Profile_Os, HSI16MHz,
runtime0, UART profiler1, RX Trace0, UART publication init-only, D1 đã áp dụng.
Safety nominal cadence4ms, maximum interval5ms; mọi control/commit thuộc main.

## 3. Milestone và kết quả thực tế

| Mốc | Mức đã đạt | Phạm vi chưa được chứng minh |
|---|---|---|
| Task01 | Kiến trúc hai chiều, protocol và Safety Revision2 được dùng cho triển khai | Phê duyệt đầy đủ tiêu chí hệ thống/hành trình theo Phiếu gốc |
| M1 | Portable protocol, host vectors/parser/CRC/COBS PASS | Không tự chứng minh chất lượng đường truyền vật lý |
| M2 | Grant/Epoch, Command Manager, Safety FSM, Mock Motor; host PASS | Điều khiển motor và phục hồi từ peer thực |
| M3.1 | Target build, flash, PA5, safe boot được người dùng xác nhận | Motor GPIO/PWM/encoder chưa tích hợp |
| M3.2A/B | USART2 và loopback6/6 frames được xác nhận | Loopback không phải nghiệm thu hai board |
| M3.2C | Bộ fault tests13/13, gồm ORE thật, tại milestone cũ | Không chuyển kết quả đó thành PASS của firmware slicing hiện tại |
| M3.3A | RNG/timebase/safe startup; các lượt board đã xác nhận | WCET, IRQ latency, runtime stack watermark |
| M3.3B/C | Grant Link/atomic commit host; safe-start board | Positive motion-authorizing REPORT, STOP/re-arm end-to-end trên hardware |
| M4.1 | **Bidirectional HELLO/GRANT(PROBE) Functional PASS — Stability Pending** | RX_BACKLOG/recovery, epoch stability và fault injection hiện tại |
| M4.2/M5/M6 và chức năng cuối | Chưa triển khai trong phiên này; Hand source còn placeholder | ESP-NOW, cử chỉ thật, ba board, PC, motor/cảm biến/hành trình |

**STM32, lượt hai chiều mới nhất do người dùng cung cấp:**

| Chỉ số | Giá trị |
|---|---:|
| rx_hello | 197 |
| offers / queued / starts / completions | 788 / 788 / 788 / 788 |
| failures / HAL errors | 0 / 0 |
| UART recoveries | 110 |
| Grant CANCEL origins | [0, 0, 0, 110] |
| max_rx_age_ms | 15 |
| missed_deadlines / runtime time_faults | 0 / 0 |
| Work first_fault.valid | 0 |
| motor_enabled / motor_output_inhibited | 0 / 1 |

**ESP32 console, tại khoảng25,296s:** RX frames648, PROBE648, wrongID0, phase0,
CRC/COBS/schema rejects0, driver overflow/error0, epoch_changes55, online1,
fault0. Bridge tăng PROBE chỉ sau validate và boot-ID/sequence checks, nên đây
là bằng chứng nhận/xác thực qua chiều UART ngược, vượt mức bằng chứng TX TC cục bộ.

Không lấy788−648 làm số packet mất, không chia197 cho25,296 để suy tần số HELLO,
không quy110 recoveries thành110 epoch_changes. Snapshot khác thời điểm; Bridge
chỉ đếm epoch mới nó thực sự quan sát. Không gọi epoch_changes55 là55 lần reset.

**Host/build evidence đã có, được đọc lại trong phiên audit:**

| Suite | Kết quả normal và ASan/UBSan từ verification D1 |
|---|---|
| Protocol | 17 tests /1.344.177 checks PASS |
| Control | 25 /22.132 PASS |
| STM32 app | 5 /150.304 PASS |
| Runtime | 16 /51.676; admission8/273; platform/deadline/work cases PASS |
| USART2 | Transport17/16.152; faults17/9.915; binding5/2.762 PASS |
| Grant Link | 30 /97.304; POST15/8.900 trace0 và15/9.285 trace1 PASS |
| Atomic RX | 27 /9.746 PASS |
| Slicing | 7 /3.372 PASS |
| RX trace | 8 /5.163; startup-order guard PASS |
| Bridge | 19 /380; STM32 simulation3/35.252 PASS |
| UART profiler | 8 scenarios /48 checks PASS |

Logs có tại `firmware/stm32_controller/build/m4_1_d1_clean_cut/` (ignored).
Đã kiểm hash các source C/H và tests thay đổi bởi D1 khớp artifact scope của
lần verification đó. Không chạy lại toàn bộ11 suites trong phiên tài liệu này.
Chi tiết [D1 results](../firmware/stm32_controller/RESULTS_M4_1_D1_CLEAN_CUT.md).

STM32 Debug/Release/Profile_O0/Profile_Os đã build PASS0 errors/0 warnings trong
verification D1. Profile_Os text/data/bss=37776/1048/10368 byte. ELF hiện có
`firmware/stm32_controller/Profile_Os/STM32_GPIO_Register_Profile_Os.elf` có SHA256
`51707ee4cec92d4ef20ea551e9efdb28b6fa5c71e2db6dfa692749ce7d3249e4`, khớp report.
Đây là hash artifact local; chưa readback image trên board trong phiên này.

Bridge đã build/flash/chạy theo xác nhận hardware của người dùng; local build
metadata targetesp32, SDK path `/home/kietnt/esp/esp-idf`, SDK source guard5.4.1.
ELF local `firmware/esp32_bridge/build/wheelchair_bridge_m4_1.elf` có SHA256
`2cb58d6d4264f00fe73aa09925472e28e3074df3d586171688140b1dbaae287f`.
Không khẳng định hash này là image board nếu chưa đối chiếu flash record.
Report Bridge ban đầu ghi NOT BUILT/không SDK là lịch sử13/11; hardware mới
thay thế kết luận đó. Không build lại, flash hoặc đo hardware trong phiên audit.

## 4. Những vấn đề đã xử lý và giới hạn của kết luận

- Recovery-storm do fault latch bị lan truyền lặp: đã tách operational fault,
  sticky counters và physical backlog episode; giữ patch hiện tại.
- Timing: -Os, cadence4/max5 và UART slices8 byte/1 closing candidate giảm
  công việc liên tục; closing delimiter/decode/callback không yield. Latest run
  không missed/time faults. Không suy ra hard real-time guarantee hoặc WCET.
- Work Budget dùng engineering quotas, admission và fault khi vượt; closure
  POST mandatory được tách maintenance POST. Không sửa quota/thời hạn để đẹp số.
- RX Trace tăng tải trong các lượt ON/OFF trước; integration hiện OFF. Startup
  reset trace đã chuyển trước mốc Runtime/Safety. Không tối ưu/thêm trace nữa.
- UART debugger publication runtime0 chỉ chạy tại initialization. Native views
  còn cập nhật; mode1 diagnostic vẫn dùng publication đầy đủ. Việc này không
  liên quan `sf_commit_publish()` chuyển bank Safety có thẩm quyền.
- Clean-before-POST và D1: giữ final clean cut đã được UT chứng thực để retire
  episode cũ dù IRQ thêm byte trước GL sample. Generation/recovery phải hợp lệ;
  historical cut không cấp quyền commit/offer/motion. Host trước patch tái hiện
  CANCEL253 dùng since243 sau clean246; sau patch timer byte mới bắt đầu246.
- PRIMASK không bao quanh HAL abort/reinit dài; vẫn cần đo duration/IRQ latency
  thực tế. Motor disable/inhibit ở đây là trạng thái logic, chưa nghiệm thu phần
  công suất hoặc E-stop vật lý.

## 5. Stability còn mở và quyết định phiên này

**Quyết định: DEFER WITH BLOCKER đối với thay đổi production trước buổi báo cáo.**
Giữ checkpoint đã chạy; chỉ báo cáo Functional PASS. UART stability và quyền
chạy motor chưa được nghiệm thu. Không sửa Work Budget hoặc tăng backlog10ms.

Call path được xác nhận:

`gl_poll → observe_rx_backlog/backlog → GL_CANCEL_RX_BACKLOG → request_cancel`
`→ ut_request_recovery(UT_FAULT_CANCEL) → recover → quiesce/flush/rearm`
`→ health → sf_transport_recovered → revoke/rotate epoch, have_hello=false`.

RX_BACKLOG predicate gồm bytes_pending, parser_partial hoặc discard_partial của
transport đang ready/không active fault. pending còn bao gồm peripheral flags
và NVIC pending, không chỉ ring occupancy. Sau recovery phải nhận HELLO mới trước
offer. Cơ chế này giải thích session bị gián đoạn và epoch thay đổi dù HAL errors0.
Chưa giải thích được vì sao110 episode liên tiếp đủ điều kiện timeout trên board.

| Vấn đề | Kết luận bằng chứng | Hành động tối thiểu tiếp theo |
|---|---|---|
| D1 final-DONE/IRQ | Defect đã tái hiện và sửa; host PASS; board vẫn recover | Giữ patch; không kết luận D1 là nguồn của mọi recovery |
| Backlog thật dưới admission/slicing | Giả thuyết; max_rx_age15ms và recovery counters chưa đủ chứng minh episode liên tục | Dùng first CANCEL cut/since/last_clean, native slice và Work phase counters có sẵn |
| Clean sau callback, TAIL YIELD + reconciliation PRE defer | Fixture hiện có tái hiện missed observation; không chứng minh đã xảy ra ở lượt110 recovery | Ghi blocker riêng, không tự gộp với D1 hoặc sửa trong phiên này |
| D2 repeated recovery request khi BUSY | **Source defect đã xác nhận và tái hiện mới bằng host + ASan/UBSan** | Patch riêng sau review: coalesce request đang phục hồi, giữ deadline gốc, kiểm offline explicit retry và token ownership |
| Work/Safety timing ở latest run | Không ghi fault tại snapshot cung cấp | Không có căn cứ điều chỉnh Work Budget/quota/cadence |

**Đính chính tên D2:** report D1 cũ và comment `tests/rx_trace/test_trace.c` gọi
nhánh TAIL YIELD là D2. Trong báo cáo này D2 luôn có nghĩa **BUSY recovery deadline
reset**, đúng xác nhận hiện tại của người dùng. Hai vấn đề độc lập; đề xuất sửa
nhãn tài liệu/comment trong cleanup, chưa thay những file đó ở phiên này.

Source D2 tại `uart_transport.c::ut_request_recovery()` luôn đặt
`recovering=false` với request không có generation fault. `recover()` thấy false
sẽ gán lại `recovery_at_ms=now`; request lặp khi BUSY kéo deadline theo từng poll.
Fixture audit chạy actual UT với fake quiesce luôn BUSY, không sửa production:

```text
D2 repeated=0 at=30 recovery_at=0 offline=1 ready=0 fault=1 attempts=11 failures=1 recoveries=0 causes7=1
D2 repeated=1 at=30 recovery_at=30 offline=0 ready=0 fault=1 attempts=31 failures=0 recoveries=0 causes7=31
PASS: current-source D2 reproduced; repeated BUSY request refreshes deadline; no board claim
```

GCC compile exit0; run exit0 với ASan/UBSan, không report lỗi bộ nhớ. Đây là
PASS của phép **tái hiện defect**, không phải D2 đã sửa. Fixture/command/log ở
`/tmp/m4_1_final_review/d2_audit.c`, `d2_command.json`, `d2_result.log`.
Nguồn fixture reuse `tests/usart2/test_uart_transport.c`; fake clock0..30ms.
Output ready0/fault1 vẫn fail-safe, nhưng bound recovery10ms bị phá.

`recoveries=110` trên board đếm phục hồi đã quiesce/arm thành công, không đếm mọi
lần BUSY. D2 có thể tồn tại độc lập; chưa có bằng chứng nối D2 với110 CANCEL.
Sửa D2 là công việc cần làm trước nghiệm thu recovery, không được quảng bá là
fix cho RX_BACKLOG hiện tại. Không thêm tracing framework để theo đuổi giả thuyết.

Các con số engineering quotas, wait8ms, backlog10ms và hai bản admission API
không phải đầu ra trực tiếp của Phiếu được dẫn lại; chúng là lựa chọn hiện thực
để hỗ trợ invariants. Có thể đánh giá đơn giản hóa sau khi ổn định. Tính tùy chọn
của một diagnostic không có nghĩa được bỏ fault/deadline đang bảo vệ hệ thống.

## 6. Audit độ phức tạp repository

Đếm bằng `git ls-files`, `git diff --name-only 6cfbb78 HEAD`, tách vendor và test
theo đường dẫn. C/H bao gồm source tích hợp Cube-generated cần build; không coi
chúng là generated build outputs. Nhóm loại trừ lẫn nhau để tránh đếm đôi:

| Nhóm file | Toàn bộ tracked đầu audit | Thay đổi M3.3C→HEAD |
|---|---:|---:|
| C/H runtime/integration, không vendor hoặc debug-only modules | 46 | 22 |
| C/H debug-only: profiler, RX trace, loopback, fault-test | 8 | 4 |
| Host tests, gồm Makefile/README/fake HAL | 44 | 29 |
| Markdown ngoài tests | 40 | 19 |
| IDE/build config, startup assembly/linker/OpenOCD/gitignore | 22 | 11 |
| HAL/CMSIS vendor | 79 | 0 |
| Placeholder `.gitkeep` | 8 | 0 |
| Generated outputs được track | 0 | 0 |
| **Tổng** | **247** | **85** |

Vì vậy khoảng80 file quan sát trước đây là thay đổi tích lũy, đã nằm trong hai
checkpoint: b77d3d0 chạm84 file, e6c19f2 chạm9; hợp85 file, không cộng thành93
vì có file lặp. Không phải85 module firmware. Hai commit không đổi source
`firmware/common/`; chủ yếu thêm Bridge, scheduling/instrumentation, tests và
báo cáo.44 test files gồm19 C,4 H,1 Python,11 Makefile,9 Markdown. Tổng Markdown
kể cả tests là49, trong diff là21. Trong26 firmware C/H của diff,4 file là hai
cặp uart_profile/rx_backlog_trace; còn22 là runtime/integration có thể chứa hook.

Các build directories trên đĩa đã ignored: Debug/Release/Profile_O0/Profile_Os
mỗi174 files; Trace_OFF174; Trace_ON9 files cấu hình còn lại; STM32 build1078
files. Các con số tại audit, không phải source/module và không phải thêm staged.
`build/` chứa cả logs/diff bằng chứng nên không nên xóa cả cây theo thói quen.

| Phân loại | Module/files | Lý do và giới hạn cleanup |
|---|---|---|
| **KEEP** | common/protocol, common/control; grant_link, uart_transport, rx_commit; runtime/main/STM32 binding; Bridge core/adapter | Đang thực thi chức năng và bảo vệ ownership; giữ baseline đã đo |
| **DO NOT REMOVE** | Hard inhibit, GUARD/TRANSPORT/TIMEBASE, STOP, fresh atomic gate, generation/TC; tests vectors/fault/atomic; .ioc/HAL/startup/linker; checkpoint evidence | Bỏ chúng thay đổi an toàn hoặc mất khả năng tái hiện; không thuộc cleanup |
| **KEEP** | Work Budget admission và slicing hiện tại | Có production call sites; giữ4/5ms, quotas, starvation8/backlog10; engineering budgets chưa là WCET |
| **SIMPLIFY LATER** | rt_admit + stm32_runtime_admit/checkpoint đối chiếu work_budget | P1–P2 wrappers không có caller runtime hiện tại, nhưng host tests dùng; cân nhắc một đường admission sau audit riêng, không xóa chỉ vì ít call sites |
| **OPTIONAL DEBUG** | uart_profile C/H | Profile_Os đang bật và là baseline board; Release tắt. Tắt profiler là thay cấu hình cần test lại timing |
| **OPTIONAL DEBUG** | rx_backlog_trace C/H | Default0, hooks bị compile-out; giữ tests/evidence, không mở rộng instrumentation |
| **OPTIONAL DEBUG** | usart2_loopback/usart2_fault_test C/H, runtime mode1 | Có caller trong diagnostic route và tests; hữu ích khi hồi quy peripheral. Không phải dead code toàn repo |
| **KEEP** | Profile_Os và Debug/Release | Profile_Os là checkpoint trình bày, Debug/Release còn mục đích build/debug riêng |
| **OPTIONAL DEBUG** | Profile_O0, Profile_Os_Trace_ON/OFF | Dùng so sánh lịch sử. Trace_OFF trùng flags hiệu dụng Profile_Os hiện tại; hợp nhất sau khi lưu manifest/evidence, chưa xóa config |
| **SIMPLIFY LATER** | WB_UART_PUBLISH enum/quota và copied UART views | Runtime0 không còn periodic publisher; mode1/init vẫn publish. Phase11 giữ vị trí diagnostics/tests, không renumber enums tùy tiện |
| **SAFE CLEANUP CANDIDATE** | Cache/generated intermediates và metadata lặp, tài liệu sai link/nhãn | Danh sách cụ thể bên dưới; không cleanup trong phiên đầu |

Không có bằng chứng nên xóa một production module ngay. `ut_poll()` vẫn được
diagnostic mode1 dùng; `ut_snapshot()` dùng tại initialization/diagnostics;
`stm32_app_step()` dùng mode1. `stm32_runtime_checkpoint/admit` có host callers
nhưng main hiện gọi `stm32_runtime_step()` trước/sau worker và dùng wb_begin/end.
Hai tầng kiểm thời gian/atomic gate có trách nhiệm khác nhau; không gộp chỉ vì
cùng kiểm clock. GL nối transport events với M2, UT sở hữu ring/parser/TX;
không phải hai Grant FSM trùng nhau.

**Safe cleanup candidates, chỉ đề xuất:**

1. `tests/rx_trace/__pycache__/test_startup_order.cpython-314.pyc` và
   `firmware/esp32_bridge/sdkconfig.old`: cache/backup ignored; giữ sdkconfig
   hiện tại và defaults. Xóa sau khi xác nhận không cần dùng bản backup để so sánh.
2. Các `.o/.d/.su/.cyclo` cũ trong build comparison: tái tạo được. Chỉ dọn sau
   lưu ELF đang chạy, hash, flags, logs và `.su` cần trích dẫn; không xóa toàn bộ
   Profile_Os hoặc `build/m4_1_d1_clean_cut/` đang giữ chứng cứ.
3. `.gitignore` root có quy tắc lặp cho `.DS_Store`, `*.launch`, Debug/Release/
   .metadata. Có thể bỏ dòng trùng sau kiểm `git check-ignore` trước/sau; không
   thay phạm vi ignore hoặc bỏ các Profile outputs.
4. Sửa relative links trong5 tài liệu docs hiện có: Architecture/Safety đang
   trỏ Protocol/Test plan sang sai folder; Protocol/Test plan/Changelog cũng có
   cross-folder links hỏng. Đây là lỗi tài liệu, không cần đổi thiết kế.
5. Sửa nhãn D2 tại report D1 và comment test_trace; thêm notice lịch sử cho
   Bridge README/RESULTS (trạng thái SDK/build/pins cũ). Giữ nguyên số liệu cũ và
   provenance, trỏ người đọc tới báo cáo mới thay vì xóa lịch sử debug.

Chưa có danh sách production C/H hoặc tests/configurations được đề nghị xóa.
Nếu chấp thuận cleanup riêng: sửa root `.gitignore`, năm tài liệu `docs/` hiện
có, report D1, Bridge README/RESULTS và comment D2 trong test_trace; xóa hai
cache/backup nêu trên. Intermediate outputs cần manifest cụ thể trước khi dọn.
D2 functional patch là task riêng dự kiến chạm `uart_transport.c` và regression
`tests/usart2/test_uart_transport.c`, không gộp với cleanup hoặc RX backlog fix.

## 7. Phần cứng và đối chiếu yêu cầu đồ án

Có STM32F407VET6, hai ESP32, ST-LINK và môi trường Ubuntu. Bridge UART hai chiều
đã chạy. ESP32 Hand có board nhưng folder firmware hiện chỉ placeholder. Chưa
có xác nhận cập nhật về việc nhận/lắp motor encoder, driver, nguồn công suất,
E-stop, IMU, bánh đo độc lập hoặc cảm biến trước/sau; trạng thái mua/nhận từng
linh kiện là UNKNOWN khi chưa có xác nhận. Không ghi “đã thử” cho các phần đó.

Đối chiếu dưới đây theo R-01..11 trong bảng truy vết repository, **không phải
nghiệm thu Phiếu gốc** và không quy đổi thành phần trăm hoàn thành:

| Yêu cầu được dẫn lại từ Phiếu | Đã có | Còn thiếu |
|---|---|---|
| R-01 phân vai, ESP-NOW/Wi-Fi/UART, HAL/IDF | STM32/Bridge UART, portable modules | Hand, RF, PC/UDP, tích hợp ba board |
| R-02 mô hình15–20cm, găng3–5m | MCU bench | Cơ khí, găng/IMU, thử khoảng cách và sàn |
| R-03 tiếng Việt local, xác nhận/UI/log | Kiến trúc dự kiến | Whisper/whisper.cpp, Python/Tkinter, bộ dữ liệu, UI và đường lệnh |
| R-04 tiến/lùi0,2/0,5/1/2/3/5m; quay90° | Lệnh hướng mock | Mission schema, điều khiển/đo hành trình và sai số |
| R-05 PI, giữ hướng, encoder AB/driver | Chưa có phép đo motor | Pin/timer map, nguồn/driver, encoder/count calibration, tuning |
| R-06 bánh đo độc lập/bất nhất chuyển động | Yêu cầu đã ghi trong thiết kế | AS5600/bánh đo, cơ khí, phát hiện bánh quay nhưng xe không tiến |
| R-07 vật cản trước/sau, lỗi cảm biến | Safety fault infrastructure | Cảm biến/wiring, ngưỡng và thử dừng thực |
| R-08 seq/timeout/ack/mất link/phục hồi | M1/M2 host, UART PROBE thật | REPORT/ARM/RUN/STOP peer thật, ổn định/recovery, ACK hành trình |
| R-09 dừng khẩn/watchdog/fault | Logical STOP/latch/inhibit, một số fault bench cũ | E-stop/driver disable/IWDG hardware và recovery tích hợp hiện tại |
| R-10 kiểm module/tích hợp/hiệu chuẩn/độ trễ | Host suites, build evidence và số liệu bench | WCET/IRQ, end-to-end, sai số góc/đường và voice held-out |
| R-11 source/sơ đồ/config/tài liệu/báo cáo | Repo có checkpoint/tests/docs | BOM/schematic cuối, dataset, quy trình vận hành và nghiệm thu đầy đủ |

Tiến độ đã đạt nền tảng protocol/Safety và một link vật lý hai chiều. Phần lớn
đầu ra ứng dụng chuyển động, cảm biến và giọng nói vẫn chưa hoàn thành. Cần trình
bày điều này rõ với GVHD, không dùng số lượng test/check để thay nghiệm thu.

## 8. Kế hoạch tiếp theo và nội dung trình bày

| Thứ tự | Công việc | Điều kiện hoàn tất / phụ thuộc |
|---|---|---|
| Phiên này | Giữ checkpoint; báo cáo Functional PASS/Stability Pending | Chỉ thêm tài liệu này; không thay firmware demo |
| Stability kế tiếp | Tách D2 thành patch nhỏ; xác định backlog thật hay missed observation bằng diagnostics hiện có | Repro trước/sau, host/sanitizer, target build và rerun board; không tăng10ms |
| Sau khi link ổn định | Fault/reset/disconnect hai board; REPORT/STOP/re-arm qua peer thật | Không motor, log session/sequence/timing; đây là việc sau, không triển khai M4.2 hôm nay |
| Chuẩn bị phần cứng song song | Xác nhận BOM, hàng đã nhận, nguồn/driver/E-stop, timer/pin map | Đối chiếu Phiếu gốc và trao đổi GVHD trước thay linh kiện |
| Hand/RF và chuyển động | ESP-NOW/gesture, encoder/PWM/PI, mission/odometry | Kiểm từng module, driver an toàn, phần cứng có sẵn |
| Cảm biến/PC/tổng nghiệm thu | Bánh đo, vật cản trước/sau, voice/UI, đo sai số/độ trễ | Dataset, thiết bị đo, thresholds được GVHD duyệt; tuần/mốc cụ thể UNKNOWN |

Có thể tiếp tục chuẩn bị tài liệu, BOM, xác nhận phạm vi và kế hoạch mà giữ
blocker firmware. Chưa dùng checkpoint này làm cơ sở bật motor hoặc tuyên bố
recovery ổn định.

Các điểm trình bày trước GVHD:

1. “Em đã chứng minh HELLO và GRANT(PROBE) qua UART hai chiều trên hai board;
   Bridge nhận648 PROBE hợp lệ ở snapshot được ghi, motor vẫn bị khóa.”
2. “Em chưa nghiệm thu độ ổn định: STM32 có110 RX_BACKLOG recoveries dù HAL,
   Safety deadline và Work faults không báo lỗi ở lượt mới.”
3. Giải thích GRANT/epoch/sequence là kiểm soát quyền theo phiên và thời hạn;
   PROBE không phải lệnh chạy, TC không phải xác nhận peer đã thực thi.
4. Tách host PASS, target build, flash và board measurements. Profile_Os/cadence4
   là cấu hình thực nghiệm đã đo, không phải chứng nhận hard real-time.
5. Nêu D1 đã sửa và D2 chưa sửa, tránh hứa một patch sẽ giải thích mọi recovery.
6. Xin xác nhận lại Phiếu gốc, lịch/tuần, tiêu chí nghiệm thu, BOM/driver và các
   phần còn thiếu: encoder, bánh đo độc lập, vật cản trước/sau, tiếng Việt/hành trình.

Nếu demo lại: dùng đúng Profile_Os/runtime0/Trace0 và wiring hai chiều đã kiểm,
không motor; Run liên tục rồi Suspend để xem native UART counters/slice,
`g_stm32_grant_status`, `*g_stm32_grant_cancel_status`, runtime time_faults,
Work first_fault và motor inhibit. Giữ console Bridge boot/epoch/seq/PROBE.
Không clear counters/faults để tạo kết quả PASS. Dừng lượt đo nếu phát sinh lỗi
mới và giữ snapshot; dữ liệu110 recoveries hiện tại phải được trình bày nguyên vẹn.

## 9. Phạm vi thay đổi của phiên audit

Chỉ tạo `docs/M4_1_PROGRESS_REVIEW_2026-11-16.md`. Không sửa/xóa production,
tests, configurations hoặc reports cũ; không thay PROJECT_STATUS, flash,
commit/push, cleanup outputs hoặc bắt đầu M4.2. Chỉ chạy fixture D2 tạm trong
`/tmp` với actual source và sanitizer; không có hardware measurement mới.
