# M9 RX_BACKLOG — software-only closeout

10/12/2026 · **IMPLEMENTED / HOST TESTED / BUILT**.
Candidate V4 **chưa flash / chưa hardware-test**. Từ khi operator chuyển sang
software-only: không mở serial/ST-LINK, reset, flash hay yêu cầu thao tác board;
chỉ đóng capture còn chạy và xử lý offline. Không tuyên bố hardware RX_BACKLOG
đã giải quyết hoặc full M9 PASS.

## A. Root-cause assessment

**Triệu chứng:** REPORT xuất hiện thì backlog/cancel recovery tăng; cửa sổ
74802ms không REPORT giữ nguyên recovery và HAL errors. ACK thật từng đưa STM32
sang WAIT_NEUTRAL rồi RX_BACKLOG latch lại.

**Giả thuyết → kiểm tra → kết quả:**

- Tái hiện với codec, ISR binding, UT, Demo worker, Runtime Foundation, M2 và
  atomic gate thật trên host: HELLO29 + REPORT31 byte,115200/8N1, worker2ms,
  slice8 → high-water44, backlog1/recovery1, HAL0/overflow0/timefault0.
- Raw diagnostic V2 trên board, đã có trước software-only: episode10ms còn
  ring7 byte và parser23 byte, ready/no active stream fault; snapshot ghi
  HAL0/overflow0 và45 backlog/cancel recoveries. Max worker gap49852 cycles
  ở16MHz≈3.116ms; HAL quantized max4ms. Không phải overflow đã bị bỏ qua.
- Giữ cùng thuật toán/guard, chỉ đổi slice32 trên host: burst2ms và jitter
  đơn lẻ3.1ms đóng được, high-water31, backlog/recovery0.

**Kết luận:** thiếu khả năng drain burst trong từng lần RX service là defect
đã xác nhận ở host và phù hợp mạnh với episode hardware được chụp. Đây là thiếu
headroom cho burst/closure trước guard10ms, không chứng minh thiếu average
throughput: REPORT50Hz + HELLO10Hz chỉ khoảng1840byte/s, nhưng wire burst có thể
đến11520byte/s. Slice8 ở nhịp2ms cần nhiều lượt để đóng hai frame; frame cap còn
kết thúc một slice tại closing candidate dù chưa dùng hết byte budget.

Không có raw on-wire timeline để gán mọi episode cũ cho cùng nguyên nhân.
Không có WB engine trong ELF. Chưa có bằng chứng quiesce BUSY/deadline bị refresh
trong episode này; không sửa hoặc tuyên bố D2 là root cause. UART electrical/HAL
errors tồn tại ở các boot khác, không giải thích riêng cửa sổ HAL0 này.

**Timing limitation quan trọng:** bản V3 slice32 đã được flash *trước* khi đổi
execution mode. Raw có sẵn ghi Safety interval6ms tại tick9207, last Safety9201,
poll gap3ms/34015 cycles, TIMEBASE16, debug_attached0; lúc snapshot chưa có REPORT.
Không xóa hoặc gọi kết quả đó là PASS. Dữ liệu không cô lập được vì sao miss hoặc
chứng minh32 một mình gây ra nó. V4 giữ nguyên Safety timing/guard, nên timing
acceptance trên MCU vẫn OPEN. Không mở vòng tối ưu WB để giải thích thay evidence.

## B. Thay đổi code thực tế

| File | Thay đổi so với accepted M9 physical-input checkpoint |
|---|---|
| `firmware/stm32_controller/.cproject` | Chỉ M9_Comm_Physical thêm `UT_RX_SLICE_BYTES=32` cho assembler/C/C++;23 block cũ nguyên byte |
| `Core/Inc/uart_transport.h` | Default8 giữ nguyên; cho override có kiểm tra1..128. Không sửa parser hoặc RX loop |
| `Core/Inc/grant_link.h`, `Core/Src/grant_link.c` | Giữ diagnostic M9-only: entry gap, occupancy, closure counts, first physical/M2 backlog. V4 kiểm misbinding trước diagnostic và không dereference cycle callback NULL |
| `Core/Src/stm32_runtime.c` | Build tag riêng `M9_RX32_SW_CANDIDATE_VM_OFF_V4`; chỉ M9 |
| `tests/demo_runtime/{test_demo.c,Makefile,check_profile.py}` | Burst/matrix8-vs32,1/2/3.1ms; bounded assertions theo configured cap; closure-race setup độc lập slice size; profile/range checks |
| `tests/physical_input/Makefile` | ACK fixture dùng đúng M9 slice32 |
| `tools/verify_m9_rx_backlog.py` | Verifier chỉ software: focused tests, build isolated, hashes/symbols/archive; không có serial/flash/board commands |

Các thay đổi Hand adapter, GPIO27 và PE4 main-loop từ task M9 trước được giữ.
Không sửa M1/M2, Grant/Epoch, Safety FSM, Runtime Foundation, UT recovery logic,
Motion/PI/startup hoặc profile observation. Không đưa DMA/RTOS/WB vào runtime.

## C. Vì sao correction có thể giải quyết burst

M9 dùng một UT poll/lượt, tối đa32 byte **và một nonempty closing candidate**,
gồm cả candidate bị reject. REPORT31 byte có thể vừa một service nếu đã có đủ
bytes; HELLO29 cũng vậy. Những bytes chưa đến vẫn chờ lượt sau, không polling
đến khi đủ frame và không retry loop. Caller budget nhỏ hơn vẫn có hiệu lực.

Đổi cap giúp RX bắt kịp burst và có cơ hội clean-cut/atomic closure trước10ms.
Không nới10ms, không giả clean, không clear partial bằng byte progress. Stream
không có clean boundary vẫn phải fault. Đây là count bound; chưa có measured
MCU WCET/headroom cho32 byte. Không thay cadence4/max5ms dựa trên một giả định
CPU cost chưa được cô lập.

## D. Host reproduction: baseline và candidate

Cả hai matrix binary đều bật M9 diagnostic/local-ACK compile flag; chỉ khác
slice8/32. Wire time được mô phỏng độc lập với main dispatch, độ phân giải100µs;
**không mô phỏng hoặc suy ra CPU cost/WCET**. Kết quả normal và ASan/UBSan trùng:

| Lưu lượng / worker | Slice8 | Slice32 |
|---|---|---|
| HELLO+REPORT, đều1ms | high-water31; backlog/recovery0; WAIT_ARM | như baseline |
| HELLO+REPORT, đều2ms | high-water44; backlog1/recovery1; FAULT_LATCHED | high-water31;0/0; WAIT_ARM |
| HELLO+REPORT,2ms với một gap3.1ms | high-water44;1/1; FAULT_LATCHED | high-water31;0/0; WAIT_ARM |
| HELLO+REPORT, đều3.1ms | Safety6ms/TIMEBASE, fail-closed; backlog1 | Safety6ms/TIMEBASE, fail-closed; backlog0 |
| Sustained stream không có clean boundary,2ms | backlog2/recovery2 | backlog1/recovery1 |

Jitter schedule: dispatch2,4,7.1,9.1,11.1…ms. Gap3.1ms đơn lẻ khác worker chậm
đều3.1ms: loại sau có thể làm dispatch Safety4ms rơi sang6ms. PASS của case chậm
có nghĩa **đã phát hiện/latch TIMEBASE**, không có nghĩa traffic/cadence đạt.
Host miss xảy ra ở cả slice8 và32; không dùng nó để khẳng định V3 hardware miss
có cùng root cause.

Sustained-stream test ghi rõ22 byte wire đến khi RX đang quiesce/recovery; đây
là mô hình dữ liệu mất trong fault/revocation, không phải phép đo board hoặc
RX overflow bị che. Separate overflow test vẫn phát hiện/latch overflow257 byte.
Mọi bước fixture giữ inhibited1, motor enabled0 và hai backend setpoint0.

## E. Regression results

Final run [verification.json](evidence/M9_RX_BACKLOG/software_20261210_02/verification.json):

- 7 suites PASS normal + ASan/UBSan: `demo_runtime`, `physical_input`, `usart2`,
  `grant_link`, `rx_commit`, `control`, `runtime`.
- Demo default8:34 scenarios/mode; candidate32:35/mode, gồm burst lifecycle
  ACK→WAIT_ARM→ARMED_IDLE→logical MOVING,40 direction replies rồi STOP.
- Matrix5 patterns ×2 caps ×normal/sanitizers =20 runs. Các sustained-backlog và
  slow-Safety cases phải fault theo oracle, không phải normal-traffic PASS.
- Physical ACK7 cases/mode: held boot, early, bounce, active fault, context và
  active-Grant cancellation; Hand button fixture cùng suite PASS.
- STOP trước/sau REPORT, error FE/ORE, overflow, TX timeout/stale callback,
  reset/reconnect không auto-arm, uncertified recovery, real pending RX và
  clean-cut/atomic races được giữ trong relevant suites.

Hai assertion của test cũ được sửa cho oracle đúng: race phải dừng trước closing
delimiter thay vì giả định slice8; STOP khi có Grant đang phát được phép có
existing certified cancel/recovery, không được nhầm nó với abnormal backlog.
Không đổi production policy để làm các test này PASS. Các log thất bại ban đầu
được giữ ở prior session, không ghi đè.

## F. Safety, STOP, Grant/Epoch và bounded execution

Safety4/max5ms, physical/M2 backlog10ms, timeout/freshness/TTL và atomic gate giữ
nguyên.32 byte không cấp quyền motion: vẫn cần session, neutral, local ACK và
fresh ARM edge đúng phase. STOP/revoke/cancel vẫn có ưu tiên, fault/reconnect
không tự ARM/resume; quyền STM32 không suy từ RF send success.

Output inhibit của communication runtime vẫn luôn bật. Candidate giữ fault khi
timing vượt5ms; nó **không bảo đảm** board luôn đáp ứng5ms chỉ từ host tests.
V3 Safety6ms là limitation phải kiểm ở task hardware, không được tăng deadline,
auto-clear TIMEBASE hoặc dùng mock obstacle CLEAR để vượt qua.

## G. Build và firmware identity

Một selective CubeIDE2.2.0 build: **M9_Comm_Physical,0 errors /0 warnings**.
ARM GCC14.3.rel1; STM32F407xx/HAL hiện có. Không rebuild23 historical profiles
hoặc Hand/Bridge.39 C compiler commands xác nhận:

```text
-DDEBUG -DUSE_HAL_DRIVER -DSTM32F407xx -Os
-DSTM32_DEMO_RUNTIME=1 -DSTM32_M9_LOCAL_ACK=1 -DUT_RX_SLICE_BYTES=32
-DSTM32_UART_PROFILE=0 -DSTM32_UART_DIAGNOSTIC_MODE=0
-DSTM32_PREFAULT_TRACE=0 -DSTM32_RX_BACKLOG_TRACE=0
```

Native M9 diagnostics **ON** qua `STM32_M9_LOCAL_ACK=1`; không phải optional
RX_BACKLOG trace engine. `max_poll_cycles` là GL-entry→sau-UT prefix, không phải
full-loop WCET. ELF có `gl_demo_poll`, `g_m9_rx_diag`, `m9_local_ack_poll`,
`sf_ack_input`; không có `wb_begin/end`, `gl_poll`, advanced continuation.

Thư mục candidate: `firmware/stm32_controller/build/m9_rx_backlog/software_candidate_v4/`.
Stem: `STM32_GPIO_Register_M9_Comm_Physical`.

| File | Size | SHA256 |
|---|---:|---|
| `.elf` |1368176|`f6f7283bda338bed6376d48b35d408483c4ce5e310bfea0d7d01f3e958c8eb78`|
| `.bin` |30812|`6155bca3a712c010c1eca9d6247b3f0c07b0baf1094773ebb0187ac0bce31510`|
| `.map` |396434|`1341cea5e5716b2526d4725f0e97951ba9932ef57f2183bcf697248a5dc1a142`|

Build tag **M9_RX32_SW_CANDIDATE_VM_OFF_V4**. Binary/code/config/source snapshots
và compiler output có bản archive trong evidence. Không flash candidate này.

## H. Evidence paths và reproduction

- [Final software evidence](evidence/M9_RX_BACKLOG/software_20261210_02/README.md):
  logs, matrix comparison,204 source/test/tool hashes và snapshot, build-source
  manifest, compiler flags, ELF symbols/layout, ELF/BIN/map copies.
- [Prior investigation](evidence/M9_RX_BACKLOG/session_20261210_01/README.md):
 71-file sealed session, raw UART/SWD/commands, V2/V3 results, failed test attempts.
- `evidence/M9_RX_BACKLOG/prior_firmware_archive/`:290-file archive, exact V2/V3
  sources và artifacts từ isolated build directories, đã đối chiếu original hashes.
- [Original hardware closeout](M9_THREE_BOARD_HARDWARE_CLOSEOUT.md): manifest2210
  files vẫn PASS. Không rewrite raw hoặc sửa JSON sai ban đầu; correction của
  early runtime-offset decode nằm trong file derived riêng, được giải thích ở
  prior README. Một verifier bootstrap metadata error cũng giữ riêng ở
  `software_20261210_01/preparation_failure.json`; không có test/build chạy ở đó.

Chạy lại software, **dùng hai thư mục mới**, không có hardware commands:

```sh
python3 tools/verify_m9_rx_backlog.py \
  --evidence docs/testing/evidence/M9_RX_BACKLOG/REVIEW_NEW_RUN \
  --artifacts firmware/stm32_controller/build/m9_rx_backlog/REVIEW_NEW_RUN
```

## I. Git status và preservation

Branch `feature/demo-runtime`, HEAD `9cb448cf9207a9c22be73265051849882dacc8c2`.
Index trống; không stage/commit/push. Working tree giữ accepted M9 implementation
chưa commit cùng RX patch/tests và docs/evidence mới. Final source manifest ghi9
path thay đổi so với accepted M9 baseline, cộng verifier mới; không nhận các
thay đổi M9 trước là thay đổi mới của software-only phase.

**23 old configuration blocks byte-identical;2026 protected artifact/config/
metadata files khớp trước/sau**, gồm original M9 và V2/V3. Cores M1/M2/Safety/
Runtime Foundation và recovery D2 không sửa. Duty200‰, startup440ms, Kp4/Ki10 và
MOTOR-STARTUP-01 OPEN giữ nguyên; không Motion Controller hoặc M8 integration.

## J. Hardware plan cho task riêng — không thực hiện ở đây

Chỉ sau operator review và task hardware mới xác nhận VM ngắt vật lý, wiring,
board/probe identity và đúng Hand/Bridge M9 control firmware. Không dùng lại sự
cho phép flash của mixed phase làm quyền flash trong software-only phase.

Lệnh dưới đây là **runbook chưa thực thi**, dùng đúng V4 artifact. Từ repo root:

```sh
sha256sum \
  firmware/stm32_controller/build/m9_rx_backlog/software_candidate_v4/STM32_GPIO_Register_M9_Comm_Physical.elf \
  firmware/stm32_controller/build/m9_rx_backlog/software_candidate_v4/STM32_GPIO_Register_M9_Comm_Physical.bin
# Đối chiếu đầy đủ hai hash tại mục G; khác hash thì dừng.

/opt/st/stm32cubeide_2.2.0/plugins/com.st.stm32cube.ide.mcu.externaltools.cubeprogrammer.linux64_2.2.500.202603051304/tools/bin/STM32_Programmer_CLI \
  -c port=SWD sn=37FF71064E57343643E71443 mode=NORMAL reset=SWrst freq=4000 \
  -d /home/kietnt/Projects/graduation-thesis-wheelchair/firmware/stm32_controller/build/m9_rx_backlog/software_candidate_v4/STM32_GPIO_Register_M9_Comm_Physical.elf \
  -v -rst
```

1. Xác minh download, V4 build tag và inhibit1/enabled0/setpoints0. Dùng symbols/
   layouts của **V4**, không dùng RAM addresses từ V2/V3.
2. Neutral thật, nút nhả: cửa sổ không live-watch liên tục≥120s rồi kéo dài10min.
   Yêu cầu REPORT/HELLO/Grant counters tiến; overflow/HAL errors mới0;
   **abnormal backlog0, recovery không tăng, timefault/missed deadline0,
   maxSafety≤5ms**. Chụp first-deadline/physical/M2-cut nếu có lỗi.
   Nếu V3 timing symptom tái hiện, dừng phần ACK/RUN acceptance và giữ raw;
   không tăng cadence/deadline để lấy PASS.
3. Sau nominal stability: local ACK mới → WAIT_NEUTRAL → fresh neutral →
   WAIT_ARM/ARM_GATE → Hand press mới tại Neutral → ARMED_IDLE/RUN. Nếu ACK gặp
   active-Grant cancellation, phải giữ existing fault/recovery; không auto retry
   ACK. Ghi episode riêng và bắt đầu lại bằng thao tác nhả/nhấn hợp lệ.
4. Giữ dead-man, lần lượt bốn hướng: đối chiếu Hand classifier và logical
   command tại authoritative `sf_current` bank trên STM32. Output setpoints luôn0
   nên không dùng chúng để suy hướng. Thả nút: STOP/revoke/unarmed; bounce không
   restore enable. Timestamps/counters không tự là response-latency measurement.
5. Link loss/reconnect và held-at-boot: phải fault/STOP theo contract, không
   auto-arm/resume. Cần release/new edge, neutral/ACK/session authorization như
   contract. Deliberate STOP/revoke/fault có thể có certified cancellation/
   recovery hợp lệ; tách chúng khỏi abnormal nominal backlog counts.

Không motor, không obstacle mock CLEAR cấp quyền motor; VM OFF xuyên suốt.
Chỉ sau đầy đủ evidence mới đánh giá hardware acceptance riêng.

## K. Limitations và điểm dừng

Chưa chứng minh V4 neutral ổn định/ACK→ARM_GATE→RUN/bốn hướng/release STOP trên
ba board. V3 Safety6ms là timing limitation thực nghiệm còn OPEN; matrix fake
dispatch không đo CPU cost, IRQ latency hoặc WCET, cũng không giải thích mọi
framing/RF restart lịch sử. D2 repeated-BUSY deadline vẫn OPEN, chưa sửa vì
chưa có evidence cần thiết trong episode này. Diagnostic first-cut không phải
atomic packet trace. Các serial captures cũ có pre-reset undecodable bytes và
một disconnect exception được giữ nguyên, không biến thành hardware PASS.

**Dừng ở IMPLEMENTED / HOST TESTED / BUILT.** Không tiếp tục hardware verification
hoặc đổi runtime/PI/Grant/Safety trong task này.
