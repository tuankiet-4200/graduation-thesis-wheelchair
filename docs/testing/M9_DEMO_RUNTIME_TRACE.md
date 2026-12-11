# M9 — Truy vết demo runtime trước khi xử lý RX_BACKLOG

10/12/2026 · **READ-ONLY SOURCE / GIT / ELF AUDIT**. Không sửa firmware, profile,
protocol hoặc Safety; không build, flash, reset hay truy cập board trong lượt
truy vết này. VM vẫn ngắt theo xác nhận operator. Không chạy lại test lịch sử.

**Kết luận:** `M9_Comm_Physical` thực sự kế thừa **Demo_Comm D3.2 đã đơn giản hóa**.
Không có dấu hiệu profile vô tình chạy lại advanced communication/Work Budget
runtime. RX_BACKLOG và UART recovery được chủ động giữ trong Demo; việc bỏ WB
không đồng nghĩa bỏ các cơ chế này. Chưa xác định nguyên nhân gốc của backlog
trên board, cũng chưa chứng minh D2 BUSY recovery gây ra lần lỗi M9.

## 1. Closeout đã hoàn tất trước truy vết

[Hardware closeout](M9_THREE_BOARD_HARDWARE_CLOSEOUT.md) và
[session README](evidence/M9_THREE_BOARD_HARDWARE/session_20261210_01/README.md)
đã ghi kết quả PARTIAL, identities ba firmware, raw serial/SWD/CLI, timestamps,
phân biệt quan sát trực tiếp, counters firmware và xác nhận operator.
Manifest đóng gồm **2210 file**; verifier offline PASS. Không sửa sealed session
để bổ sung báo cáo này. ACK thật đã đưa FAULT_LATCHED → WAIT_NEUTRAL; RX_BACKLOG
sau đó chặn việc xác minh ARM/RUN. Các test chưa chạy không được ghi PASS.

## 2. Quyết định 26/11 và lịch sử Git thực tế

Handoff do operator cung cấp ghi rõ **“Quyết định từ 26/11/2026: Demo-first,
optimize later”**, không redesign runtime/scheduling/Work Budget nếu không thực
sự cần. Yêu cầu hiện tại xác nhận đó là phương án C. Bản trích nguyên văn được
lưu trong [operator handoff](evidence/M9_RUNTIME_TRACE/operator_handoff_excerpt.txt).

Git ghi các mốc khác ngày quyết định; không gán ngày 26/11 cho commit:

| Mốc | Bằng chứng Git, timezone +07:00 |
|---|---|
| Base `main` | `01cb502`, runtime cũ có WB binding trong `main.c` |
| Tạo `feature/demo-runtime` từ main | Reflog: **29/11/2026 18:44:16** |
| `b6e3c51dbe13` | **29/11 19:51:30**, demo runtime / three-board communication baseline |
| `08b45382ec93` | **29/11 20:41:45**, Demo-only recovery/mock ACK + hardware communication snapshot |
| `2c3b2dd` | **01/12**, D4.2A-R3 observation-only Conditional Hardware PASS |
| Hiện tại | `feature/demo-runtime`, HEAD `9cb448cf9207`; M9 accepted working-tree implementation chưa commit |

Không tìm thấy commit trong cửa sổ 25–27/11 trong Git hiện có. Ngày quyết định
dựa handoff/operator; ngày branch/checkpoint dựa Git. Không coi chênh lệch này là
bằng chứng operator nhớ sai nội dung quyết định.

### Thay đổi runtime đã được chốt

So sánh `main:01cb502` với `b6e3c51` và README ngay tại checkpoint:

| Runtime cũ | Demo_Comm |
|---|---|
| Init/bind `stm32_runtime_work_hooks()` vào transport | Không tạo/bind WB hooks |
| WB table, cycle reservation, admission DEFER/FAULT, starvation | Không chạy WB engine; `work_budget.c` bị loại khỏi profile |
| `gl_poll`, continuation và admission CLOSE/POST/maintenance | `gl_demo_poll`, mỗi lần một RX slice rồi closure đồng bộ khi đủ điều kiện |
| UART ADMIN, APP_PUBLISH, MAIN_AUX qua WB | UART facade trực tiếp; publish/LED không qua WB |
| Optional profiler / pre-fault / RX trace | OFF trong Demo |

Demo giữ Runtime Foundation, Safety nominal4/max5ms, RNG/epoch, STOP precedence,
freshness/TTL, RX/TX generations, clean-cut certification và atomic commit.
Worker gọi Safety checkpoint trước closure; không giữ borrowed frame/prepared
bank qua yield và không yield giữa prepare/commit/finish. Gate vẫn RETRY khi
Safety đã đến kỳ. Đây là cách giảm scheduling phức tạp đã chọn; không xóa deadline.

Checkpoint D3.2 sau đó thêm chính sách session-health/recovery và API ACK hiện
hữu, vẫn output-inhibited. Nó không khôi phục WB. Các file `demo_runtime.c`,
`grant_link.c`, `uart_transport.c`, `stm32_app.c`, `stm32_uart2.c` hiện tại
**byte-identical với `08b4538`**. M9 chỉ nối physical ACK qua API đó cùng các
thay đổi opt-in tại main/profile/build tag; không thay các worker này.

## 3. Runtime path và artifact M9 chính xác

Trong `firmware/stm32_controller/`:

```text
Core/Src/main.c
  init: demo_runtime_init(&huart2) → m9_local_ack_init()
  loop:
    Core/Src/demo_runtime.c::demo_runtime_step()
      stm32_runtime_step()                   [Runtime Foundation / Safety]
      stm32_uart2_step()
        stm32_app_runtime_uart_step()
          grant_link.c::gl_demo_poll(..., stm32_runtime_step)
            uart_transport.c::ut_poll_with_final_cut() [BOUNDED]
            rx_commit.c::rc_prepare()/rc_commit()       [khi clean]
      stm32_runtime_step()
    M9Input/Src/m9_local_ack.c::m9_local_ack_poll()
      stm32_app_demo_ack_input() → gl_demo_ack_input() → sf_ack_input()
    LED diagnostic không blocking
```

`Shared` là linked source `firmware/common` qua `.project`; M1/M2/Safety không
phải bản copy runtime khác. Source entries của M9: `M9Input`, `Shared`, `Core`,
`Drivers`. Core loại `work_budget.c`, `prefault_trace.c`, `rx_backlog_trace.c`,
`uart_profile.c`. Tất cả **23 configuration blocks cũ vẫn byte-identical HEAD**.

Flags xác nhận từ **39 compiler C commands của build đã dùng**, không chỉ XML:

```text
-DDEBUG -DUSE_HAL_DRIVER -DSTM32F407xx
-DSTM32_UART_PROFILE=0 -DSTM32_UART_DIAGNOSTIC_MODE=0
-DSTM32_DEMO_RUNTIME=1 -DSTM32_M9_LOCAL_ACK=1
-DSTM32_PREFAULT_TRACE=0 -DSTM32_RX_BACKLOG_TRACE=0 -Os
```

`runtime_profile.h` cũng cấm M9 ACK nếu DEMO=0 và cấm Demo kèm diagnostic/profilers.
Build tag: `M9_COMM_PHYSICAL_ACK_PE4_VM_OFF_V1`.

Artifact đã flash và vừa kiểm hash offline:

- ELF: `firmware/stm32_controller/build/m9_physical_inputs/artifacts/STM32_GPIO_Register_M9_Comm_Physical.elf`
  SHA256 `2d48120a11629aabc9d83b68025bb24e9dc53fe216e1d1b714c696456ede346c`.
- BIN cùng stem: SHA256 `661187b320d4994703579107e93b87cd6d6fdeae1b0451899192cd9859e02b7c`.
- Build gốc dùng isolated source tại `/tmp/m9_physical_stm32_0uiez6fj/source/firmware/stm32_controller`;
  đây là provenance build, không phải một runtime khác. Không build lại.

Fresh `nm` trên chính ELF lưu trữ: có `demo_runtime_step`, `gl_demo_poll`,
`gl_demo_ack_input`, `ut_poll_with_final_cut`, `m9_local_ack_poll`; không có
`gl_poll`, `wb_begin/end`, `stm32_runtime_work_hooks`,
`stm32_app_runtime_uart_continue`, `rc_set_admission`. Kết hợp flags/source
hashes/ELF, đủ bác bỏ giả thuyết vô tình chạy advanced runtime.

## 4. Những cơ chế vẫn hoạt động

| Cơ chế | Trạng thái trên M9 |
|---|---|
| WB table/admission/reservation/starvation, advanced CLOSE/POST continuation | **Không chạy / không linked** |
| Nullable `work_begin/end` trong transport chung | Còn source, hooks NULL; fallback không có engine. Demo từ chối nếu bị bind hooks |
| RX bounded slicing | **Còn**: tối đa8 byte, một nonempty closing candidate mỗi slice; main gọi lại, không phải time budget/WCET |
| Runtime clock/RNG/Safety cadence và commit RETRY | **Còn**; field `scheduler` trong status là Runtime Foundation, không chứng minh WB đang chạy |
| GL physical backlog | **Còn**: ready, không offline/fault, pending bytes hoặc parser/discard partial; episode ≥10ms gọi CANCEL và RX_STREAM guard |
| M2 blocked backlog | **Còn**: `sf_discard_rx` ghi obstruction, blocked ≥10ms có thể latch `SAFE_RX_BACKLOG` khi chưa fault-latched |
| Clean observation trước POST | **Còn**: final/fresh certified cut cùng generation/recovery có thể kết thúc episode vật lý cũ; không tự clear M2 latch |
| UART errors, overflow, TX timeout, ticket/generation cancellation | **Còn**; HAL recovery trong main, quiesce/flush/new generation/rearm và recovery certificate |
| Recovery deadline | **Còn10ms**; defect D2 repeated BUSY request chưa sửa |
| RX_BACKLOG trace | **OFF**; detector vẫn ON. Các counters/native slice/cancel status thường vẫn có |

**D2** ở review 16/11 là defect `ut_request_recovery()` đặt `recovering=false`;
request lặp khi port BUSY làm `recover()` gán lại `recovery_at_ms`, kéo deadline.
Source này vẫn còn, không phụ thuộc WB. Host trước đây tái hiện defect, chưa phải
fix hoặc xác nhận nó xảy ra ở M9. Tên **Demo D2** trong README là nhãn giai đoạn
triển khai khác, không có nghĩa defect BUSY D2 đã được xử lý.

## 5. Đọc đúng RX_BACKLOG ở hardware M9

**Triệu chứng → kiểm tra → kết luận:**

- K0 edge thật: tick1414172 WAIT_NEUTRAL/active faults0/epoch mới; sample kế
  tick1414423 FAULT_LATCHED/RX_BACKLOG/GUARD32. 251ms là khoảng cách samples,
  không phải fault latency. Không ghi nhận WAIT_ARM/ARMED_IDLE/MOVING.
- Kiểm flags và ELF: WB engine không tồn tại trong artifact. **Không có căn cứ
  quy lỗi cho WB admission/starvation hay mở lại tối ưu quota/CLOSE/POST cũ.**
- Cửa sổ không REPORT 74802ms giữ HAL errors6532/recoveries3643; REPORT trở lại
  thì recoveries tăng lên3651 trong khi HAL errors vẫn6532. Có đường recovery
  không cần HAL error mới; dữ liệu hướng việc debug vào REPORT/RX/closure,
  chưa chứng minh tải CPU, baud/wiring hoặc một nhánh source cụ thể là gốc lỗi.
- Hai detector backlog trên vẫn chạy độc lập với WB. Reason `RX_BACKLOG` một
  mình không phân biệt M2 blocked timeout với GL physical episode nào tới trước;
  request/cancel recovery count cũng không phải số unique backlog faults.
- D2 BUSY có thể độc lập khuếch đại recovery, nhưng không có trace quiesce BUSY /
  deadline bị refresh trong phiên này. Final recovery_failures0 không chứng minh
  D2 xảy ra hoặc đã hết. Không đồng nhất D2 với mọi RX_BACKLOG.

**Nguyên nhân khả dĩ, chưa xác nhận:** REPORT/partial RX duy trì hoặc làm việc
quan sát clean closure bị gián đoạn; tương tác M2 blocked/ACK/epoch/Grant TX và
transport cancellation; stream faults/restarts tạo lại partial frame. Scheduling
superloop/IRQ/HAL cost vẫn là yếu tố có thể kiểm tra dù không có WB, nhưng hiện
không có first-event timing/cut đủ để kết luận. Live SWD cũng có thể ảnh hưởng
timing. Không có waveform hoặc raw on-wire packet trace.

Runtime tự báo time_faults0/missed_deadlines0/maxSafety5ms tại final snapshot;
đây không phải đo độc lập, không đủ bác bỏ mọi scheduling issue. Tuy nhiên nó
cũng không cung cấp lý do đổi Safety cadence hay hồi sinh Work Budget.

**Fix:** chưa thực hiện. Nếu mở task sửa tiếp, giới hạn ở actual Demo path:
phân biệt GL episode với M2 blocked episode tại first fault và thứ tự
REPORT/clean cut/ACK/epoch/cancel; kiểm D2 BUSY riêng nếu thật sự có BUSY.
Không dùng tăng10ms, bỏ guard, auto ACK hoặc redesign WB để vượt blocker.

## 6. Những gì đã kiểm chứng và giới hạn

| Checkpoint | Đã kiểm chứng | Chưa được chứng minh |
|---|---|---|
| Demo D2 / D3 | Host/sanitizers + target build không WB; README D3.2 phân biệt baseline165s trước đó | Không suy full ACK/ARM/RUN hoặc UART stability từ build/baseline |
| D3.2 `08b4538` | Operator snapshot234426ms: RX358873 bytes,11495 packets; Grant/TX9414 complete, outputs inhibited; HAL72/recovery349/backlog313 | ACK/neutral/ARM/logical RUN là **host-only**; Hand neutral mock; không raw serial/ELF hash của snapshot, không UART error-free PASS |
| D4.2A-R3 + FIX2 `2c3b2dd` | **Observation-only Conditional Hardware PASS**,60s và disconnect availability1→0; user-confirmed counters | Bridge isolation UART OFF/control DROP/app TX disabled, STM32 UART ngắt. Không kiểm HELLO/GRANT/REPORT/ACK/ARM/RUN ba board; không sửa STM32 RX_BACKLOG |
| M9 physical input software |13 focused suites normal/sanitizers, ba target builds; flags/hash/profile isolation | Không suy hardware integration PASS từ test/build |
| M9 hardware vừa đóng | Flash/identity, GPIO27/PE4 operator đo3.2V→0V; neutral thật, hai chiều control counter progress; physical ACK clear;1060 samples inhibited/output0 | UART stability/full Neutral→ACK→ARM→RUN, bốn hướng khi RUN, active release STOP, dedicated held-boot và controlled reconnect **chưa hoàn tất** |

D4 isolation giải quyết phạm vi RF observation khi không có UART bench, không
phải phương án thay runtime STM32. M9 Bridge hiện dùng control entry point;
việc đưa UART trở lại làm lộ lại phần integration chưa từng được D4 chứng minh.
Không đổi profile observation và không suy motor/encoder/PI/Motion integration
từ bất kỳ kết quả communication nào ở đây. MOTOR-STARTUP-01 vẫn OPEN.

## 7. Evidence và kiểm tra lượt này

[Verification JSON](evidence/M9_RUNTIME_TRACE/verification.json),
[compile commands đã dùng](evidence/M9_RUNTIME_TRACE/accepted_compile_commands.txt),
[fresh ELF symbols](evidence/M9_RUNTIME_TRACE/symbols_current_stm32.txt), Git
history/reflog/diff và handoff excerpt nằm trong `evidence/M9_RUNTIME_TRACE/`.
Đã kiểm lại203 source/profile hashes, artifact/config hashes cả ba board,
23 old profile blocks. Không rebuild hoặc chạy regression firmware mới.
Index trống; không stage/commit/push. Những thay đổi implementation M9 có sẵn
trong working tree được bảo toàn.

Nguồn trực tiếp: `tests/grant_link/README.md` (Demo D1/D2),
`tests/demo_runtime/README_D3_2.md`,
`docs/M4_1_PROGRESS_REVIEW_2026-11-16.md` (D2 BUSY),
`firmware/esp32_components/gesture_observation/README_D4_2A_R3.md`,
`firmware/esp32_bridge/README_D4_2A_R3_FIX2.md`, current source và hardware
closeout liên kết ở trên. Không audit các motor bench hoặc toàn repository.
