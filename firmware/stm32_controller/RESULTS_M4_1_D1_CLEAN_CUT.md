# M4.1 D1 — UT-certified clean-cut backlog bookkeeping

SOURCE / HOST / TARGET BUILD VERIFIED. Chưa flash hoặc kiểm thử STM32 patch này.
Hardware đầu vào của người dùng: RX_BACKLOG CANCEL/recoveries160, HAL errors0,
Safety missed0/time_faults0, Work first_fault.valid0. Chưa chứng minh toàn bộ160
recoveries có cùng nguyên nhân D1. Không tìm thấy M4_1_TECHNICAL_REVIEW trong
repository/attachments hiện có; kết luận dưới đây dựa trên source và regression.

## Reproduction trước patch

Đã thêm regression trước khi sửa production, chạy:

```sh
make -C tests/grant_link build/test_grant_link
stdbuf -oL tests/grant_link/build/test_grant_link
```

Actual output, exit1 tại assertion yêu cầu không CANCEL253:

```text
D1 observed after clean246/IRQ: active=1 since=243 last_clean=104
D1 observed at253: cancels=1 since=243
FAIL test_grant_link.c:677: s.link.cancel.count[3]==0
```

Fixture dùng actual UT/GL/M1/M2. HELLO được xử lý qua slices243..246. Fake port
chạy RX ISR tại unlock của UT final cut: snapshot có head=tail87, parser sạch;
ISR thêm byte thành head88 trước GL fresh cut. GL cũ chỉ nhìn fresh dirty cut,
giữ since243 và CANCEL253. Đây là lỗi bookkeeping có reproduction độc lập với
phần cứng, không phải bằng chứng lỗi điện/UART FE.

## Files/functions và invariant

- `Core/Inc/uart_transport.h`, `Core/Src/uart_transport.c`: thêm main-only
  `ut_poll_with_final_cut`, giữ API `ut_poll` cũ qua wrapper. Output là bản sao
  chính final cut đã được producer-lock chứng thực, không sample lần nữa để
  tạo certificate. Output reset về zero/ready=false mỗi call và mọi early exit,
  kể cả recovery trả DONE; do đó không tái dùng certificate từ call trước.
- `Core/Src/grant_link.c::gl_poll/observe_clean_before_post/clean_rx_cut`: chuyển
  final cut của chính poll DONE sang helper. Chỉ chấp nhận nếu ready, không
  offline/active fault/pending/partial/discard, generation/recoveries trùng fresh
  cut và session GL đã đối soát. Fresh cut hiện tại vẫn phải healthy và đúng
  ownership; sticky lịch sử stream_fault không thay thế active_fault.
- Khi final cut sạch nhưng fresh cut đã dirty, retire physical episode cũ rồi
  quan sát obstruction mới ngay trước admission POST, kể cả POST sẽ DEFER.
  Không sửa `backlog()` hoặc timeout10ms. DONE đơn lẻ không đủ; YIELD, byte
  progress, invalid traffic và POST defer không phải clean certificate.
- `Core/Inc/grant_link.h`: làm rõ semantics marker, giữ layout/version2.
- `tests/grant_link/test_grant_link.c`: D1 với POST allow/defer, IRQ trước/sau
  final cut, peripheral pending, fault/generation/recovery ownership; cập nhật
  oracle cũ vốn đòi bỏ qua mọi clean cut khi có IRQ sau đó.
- `tests/usart2/test_uart_transport.c`: final-cut output lifetime/early exits,
  recovery DONE, historical value, nonclean final YIELD và fault.
- `tests/rx_trace/test_trace.c`: D1 trace fixture theo timer mới; nhánh TAIL YIELD
  vẫn giữ regression/hành vi cũ. Không sửa production trace hooks/framework.
- Report này và notice lịch sử trong `RESULTS_M4_1_CLEAN_CUT.md`.

Certificate chỉ dùng cho **physical backlog episode retirement**. Không clear
M2 blocked/blocked_at, batch, fault, grant, epoch hoặc freshness. Không lưu raw
pointer/certificate qua poll. Early-POST vẫn dùng ut_idle gate cũ; không nhận
certificate của call trước. Fresh health, rc_prepare, atomic gate, post-unlock
reconciliation và fresh offer checks giữ nguyên; không dùng final cut cũ cho
commit, offer hoặc motion. Không sửa common M1/M2, rx_commit/atomic gate, Safety,
Work Budget, quotas, scheduler, HAL, clock, baud, pin/IRQ, motor hoặc status.

Không thêm critical section/ISR work, buffer hoặc dynamic allocation. Chỉ copy
một cut nhỏ vào caller-owned stack ngoài lock và dùng lại fresh sample hiện có.
Không có thời gian DWT hay quota nào bị đổi để che overrun.

## Actual host verification

Đã chạy `make -C tests/<suite> test sanitize` trên11 suites. Tất cả exit0,
ASan/UBSan không báo lỗi trong các ca đã chạy (detect_leaks0/halt1, UBSan halt1).

| Suite | Normal và ASan/UBSan |
|---|---|
| protocol | 17 tests /1344177 checks PASS |
| control | 25 /22132 PASS |
| stm32_app | 5 /150304 PASS |
| runtime | 16 /51676; admission8/273; platform/mandatory-work/deadline PASS |
| usart2 | UT17/16152; binding5/2762; faults17/9915; negative/routing PASS |
| grant_link | 30 /97304; POST15/8900 trace0 và15/9285 trace1 PASS |
| rx_commit | 27 /9746 PASS |
| slicing | 7 /3372 PASS |
| rx_trace | 8 /5163 và startup-order guard PASS |
| bridge | 19 /380; STM32 simulation3/35252 PASS |
| uart_profile | 8 scenarios /48 checks PASS |

Các oracles độc lập:

- Final clean246 → IRQ byte246: since mới246; không CANCEL253/255; CANCEL256.
  POST allow/defer đều không commit/offer thêm; M2 blocked_at243 giữ nguyên.
- Final clean246 → POST defer → obstruction mới252: không CANCEL253/261,
  CANCEL262. Không byte progress nào được dùng để reset timer.
- Byte đến **trước** final cut: UT YIELD, episode243 giữ nguyên, CANCEL253.
- Continuous obstruction/frame defer243..253: vẫn CANCEL253; invalid traffic,
  parser progress, slice YIELD không kéo dài10ms.
- Peripheral pending sau final cut dù cursor không đổi: episode mới246,
  CANCEL256; fresh pending vẫn chặn authority.
- Active fault/not-ready/offline hoặc generation/recovery mismatch sau final
  sample không được helper coi là certificate đã đối soát.
- STOP/REPORT qua slices, atomic stale-cut/event rejection, TX ticket/timeout,
  Grant/Epoch và recovery regressions PASS.
- D2/TAIL-YIELD residual không sửa: raw clean50 trước TAIL YIELD và reconciliation
  PRE defer vẫn có thể bỏ lỡ boundary; fixture giữ CANCEL57/since46 như cũ.

Publication regression vẫn PASS: runtime0 init-only/native progress3072 checks;
mode1 full publication556. Mandatory overrun/deadline vẫn latch TIMEBASE và
epoch0/motor inhibit. Host thời gian/IRQ là synthetic, không phải ARM WCET.

## Actual STM32 target builds

CubeIDE2.2.0, ARM GCC14.3.1, existing STM32F407VETx/HAL1.8.5 project:

```sh
/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration /tmp/m4_1_slicing_6afs69a8/configuration \
  -data /tmp/m4_1_slicing_6afs69a8/workspace \
  -build 'STM32_GPIO_Register/(Debug|Release|Profile_O0|Profile_Os)'
```

| Configuration | Flags; Profile/Trace/Runtime | text/data/bss | Result |
|---|---|---|---|
| Debug | O0; 1/0/0 | 66400/1048/10368 | PASS, 0 errors/0 warnings |
| Release | Os; 0/0/0 | 34916/16/10224 | PASS, 0 errors/0 warnings |
| Profile_O0 | O0; 1/0/0 | 66400/1048/10368 | PASS, 0 errors/0 warnings |
| Profile_Os | Os; 1/0/0 | 37776/1048/10368 | PASS, 0 errors/0 warnings |

Actual compile commands + preprocessing UT/GL xác nhận Trace0/runtime0 trong4
configs; ELF không có RX trace symbols. Không sửa .cproject; scanner env-hash
được phục hồi đúng task-entry bytes. Headless tự thực hiện clean-only khi chuyển
config; không yêu cầu clean lặp lại hoặc build historical Trace_ON.

Profile_Os `.su`: gl_poll232B, ut_poll_with_final_cut160B, wrapper ut_poll0B.
Đây là static per-function reports, không phải combined call-depth, IRQ stack,
runtime watermark hoặc WCET. Không có phép đo stack thực tế mới.

ELF dùng cho lượt board kế tiếp:
`Profile_Os/STM32_GPIO_Register_Profile_Os.elf`

SHA256: `51707ee4cec92d4ef20ea551e9efdb28b6fa5c71e2db6dfa692749ce7d3249e4`.
Build tag cũ giữ nguyên; dùng ELF/hash mới để phân biệt.
Logs/commands/hashes/full diff trong ignored `build/m4_1_d1_clean_cut/`.

## Một lượt HELLO một chiều30 giây

Người dùng tự chọn/nạp ELF Profile_Os trên và load đúng symbols. ESP32 GPIO17 TX
→ STM32 PA3 RX, GND chung; PA2→GPIO16 ngắt, không nối PA2–PA3/motor. Giữ ESP32
HELLO100ms. Full reset STM32, Run liên tục30s, không breakpoint/step/Live
Expressions trong lượt đo, rồi Suspend một lần. Không clear faults/counters.

Expressions tối thiểu sau Suspend, sau UART initialization:

```text
*g_usart2_status.native_counters
*g_usart2_status.native_slice
*g_stm32_grant_cancel_status
g_stm32_grant_status.rx_hello
g_stm32_runtime_status.runtime.missed_deadlines
g_stm32_runtime_status.runtime.time_faults
g_stm32_runtime_status.scheduler.service
g_stm32_work_status.first_fault
g_stm32_app_status.motor_enabled
g_stm32_app_status.motor_output_inhibited
```

Native cancel view có count[3], last_clean, first.last_clean, first.cut và
first.backlog_since_ms. last_clean.at_ms là thời điểm GL ghi nhận boundary,
không phải ingress time hay atomic commit timestamp; cursor có thể nhỏ hơn
fresh first.cut.cursor nếu IRQ đã đến sau boundary. clean_before_post và
post_defer_after_clean nay bao gồm UT-certified boundary hợp lệ dù fresh cut
đã dirty. Layout/version2 không đổi. Với mode0, copied UART counters/cut vẫn là
snapshot initialization-only; đọc native pointers, không dùng copies để đo run.

Tiêu chí quan sát: packets/HELLO tiến triển, Safety missed/over_max/time_faults
và Work first_fault giữ0, motor0/inhibited1. Ghi nguyên counters/origin/first
snapshot nếu còn CANCEL; không kỳ vọng hoặc tuyên bố recoveries0 chỉ từ host
tests. D1 đã được sửa tại source; D2, obstruction thật10ms, starvation/admission,
TX cancellation và lỗi điện độc lập vẫn cần phân biệt theo bằng chứng tiếp theo.
Chưa chứng minh ARM IRQ/critical-section latency, WCET hoặc hard real-time;
chưa có hardware PASS cho patch này. Không flash, commit/push, sửa
PROJECT_STATUS.md hoặc bắt đầu M4.2.
