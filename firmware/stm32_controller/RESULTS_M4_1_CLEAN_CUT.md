# M4.1 — Fix missed clean-cut backlog episode

Historical report: phần fresh-only bookkeeping bên dưới đã được bổ sung bởi
[D1 UT-certified final-cut patch](RESULTS_M4_1_D1_CLEAN_CUT.md). Fresh-cut checks
cho commit/offer vẫn giữ nguyên; không dùng mô tả cũ để suy ra permission.

SOURCE/HOST/TARGET BUILD VERIFIED. Chưa flash hoặc kiểm thử STM32 bản này.

Đầu vào hardware từ người dùng: HELLO144, Safety missed0/over_max0, Work faults0,
HAL0, CANCEL/recoveries54, tất cả origin3 trước TIMEBASE. First CANCEL253 có
since243, generation1/cursor87/recoveries0, pending+partial, healthy transport.
Đây là số đo trước patch; không kết luận 54 episodes đều do defect đã sửa.

## Scope và diff

Files sửa so với working tree đầu lượt:

- `Core/Src/grant_link.c`: fresh clean observation giữa UT DONE và GL_POST
  admission, diagnostics; giữ nguyên phần health/prepare/commit/offer sau đó.
- `Core/Inc/grant_link.h`: native clean-cut diagnostics, diagnostic version2.
- `../../tests/grant_link/test_grant_link.c`: ba nhóm regression mới, one-shot
  injection sau return-cut của UT, cập nhật expected diagnostic version.
- `../../tests/usart2/test_uart_publication.c`: expected native version2.
- Mới: báo cáo này.

Full diff tại ignored `build/m4_1_clean_cut/changes.patch`, so với source đầu
lượt, không so với git HEAD vốn đã có nhiều thay đổi M4.1 chưa commit.

Luồng mới tương đương:

```c
last_ut = ut_poll(...);
if (last_ut != UT_POLL_DONE) {
    /* Existing YIELD/FAULT reconciliation, no prepare/commit/offer. */
    ...;
    return;
}
clean_observed = observe_clean_before_post(g);
post = admit_result(g, WB_GL_POST);
if (post != WB_ALLOW) {
    /* Count DEFER only if this poll observed a valid clean cut. */
    ...;
    return;
}
/* Existing fresh health/cut, transaction and offer checks remain. */
```

`observe_clean_before_post` không tin DONE đơn lẻ. Nó gọi `ut_rx_cut` mới, dùng
producer lock hiện có và peripheral pending predicate hiện có. Chỉ ghi nhận nếu:

```text
ready && !offline && !active_fault
&& !bytes_pending && !parser_partial && !discard_partial
&& generation == link.generation && recoveries == link.recoveries
```

Sticky `stream_fault` không bị hiểu nhầm là lỗi active sau certified recovery.
Generation/recovery chưa được health đối soát không được helper xác nhận.
Không thay `observe_rx_backlog`, timeout10 ms hoặc bất kỳ recovery callsite nào.

Callback và borrowed-frame lifetime đã kết thúc trước helper. Chỉ clear
`rx_backlog_active`; không sửa `rx_backlog_since`, M2 blocked/blocked_at, batch,
faults, epoch, freshness hoặc grant. Byte/fault sau observation thuộc trạng thái
mới và vẫn bị downstream fresh health/prepare/atomic gate kiểm lại. Observation
không phải commit certificate hoặc permission. YIELD/FAULT không gọi helper.

Không reset do byte progress, packet/rejection counters hoặc DEFER. Khi current
RX thực sự ngăn đóng liên tục243..253, vẫn CANCEL253. M2 timeout/latch độc lập
vẫn hoạt động dù physical episode đã được helper kết thúc.

Giữ recovery-storm fix, UART publication optimization, profiler, cadence4/max5,
Work Budget quotas, GPIO/baud/clock/IRQ, M1/M2 và atomic gate. Không thay HAL,
main scheduler, .ioc/.cproject hoặc PROJECT_STATUS.md. Headless scanner chỉ đổi
env-hash; đã phục hồi chính xác task-entry settings, giữ pre-existing changes.

## Diagnostics và cost

Native `g_stm32_grant_cancel_status` version2:

- `clean_before_post`: số observations DONE + fresh clean cut hợp lệ; gồm cả
  idle polls, không phải số episode hoặc số packet.
- `post_defer_after_clean`: số lần cùng poll vừa xác nhận clean rồi GL_POST trả
  DEFER; không tăng khi FAULT hoặc một phase khác defer.
- `last_clean`: valid, at_ms, generation, producer cursor và recoveries của
  observation gần nhất trước POST. Timestamp lấy ngay sau cut, ngoài lock;
  không phải timestamp wire hoặc atomic motion linearization point.
- `first.last_clean`: copy marker trên khi first CANCEL được ghi; giữ nguyên
  qua observations/recoveries tiếp theo. valid0 nghĩa chưa có marker như vậy.

Halt để đọc multiword, hoặc lấy equal-even `publish_seq`. Main-only writer,
không allocation/printf/wait; không thêm PRIMASK region mới ngoài lần gọi
`ut_rx_cut` sử dụng lock ngắn có sẵn. Diagnostic stores ở ngoài IRQ mask.

Không tăng bulk publication: `gl_status_t` vẫn256 B, UART status240 B, fault
status128 B trong ARM ELF. Native storage tăng48 B; last_clean chỉ được copy
vào first CANCEL một lần. Mỗi DONE có thêm một cut snapshot và vài diagnostic
stores/fences O(1). Phần này nằm trong tail giữa UT và POST admission, phải tính
trong engineering exit/dispatch assumptions; chưa đo ARM cost hoặc chứng minh
WCET/margin. Không đổi/quy đổi lại cách đo DWT hoặc quotas để che cost. Hardware
run tiếp theo phải kiểm mọi work phase và Safety intervals, không chỉ publisher.

## Actual host verification

Red/green: compile test `clean_done_before_deferred_post` với task-entry
`grant_link.c` và current test/header trong `/tmp/m4_1_clean_cut_hrjcu5_9`.
Source cũ exit1 đúng assertion:

```text
s.link.status.last_ut==UT_POLL_DONE && !s.link.rx_backlog_active
```

Source mới PASS. Regression expected timestamps được chỉ định độc lập:

| Input | Expected / actual mới |
|---|---|
| Sliced HELLO từ243, clean DONE246, POST defer; pending mới252 | Không CANCEL253; không CANCEL261; CANCEL262, since252 |
| Cùng ca trên | M2 blocked_at vẫn243, batch chưa commit; không offer/permission mới |
| Valid HELLO cursor87, closing delimiter defer, pending+partial243..253 | CANCEL253/since243; đúng một recovery, không lặp khi không có obstruction mới |
| Malformed candidate rồi byte progress/YIELD liên tục243..253 | Không gia hạn timer; CANCEL253 |
| UT return-cut sạch, byte/lỗi đến trước helper | DONE cũ không reset episode |
| Defensive state-contract injection sau DONE: partial/discard/not-ready/offline/generation/certificate | Không ghi nhận clean, không reset timer |
| Pending đến sau observation nhưng trước POST | Fresh health chặn transaction/offer; obstruction mới được ghi nhận |
| Certified recovery còn retained stream history | Healthy cut sau reconcile vẫn được ghi nhận; faults/latch không bị xóa |

BYTE/FAULT injection mô phỏng IRQ. Các injection parser/main-state là defensive
contract tests, không khẳng định ISR thực được phép sửa parser state.

Đã chạy tại repo root; cả10 suites normal + ASan/UBSan exit0:

```sh
make -C tests/protocol test sanitize
make -C tests/control test sanitize
make -C tests/stm32_app test sanitize
make -C tests/usart2 test sanitize
make -C tests/runtime test sanitize
make -C tests/grant_link test sanitize
make -C tests/rx_commit test sanitize
make -C tests/bridge test sanitize
make -C tests/slicing test sanitize
make -C tests/uart_profile test sanitize
```

| Suite | PASS/checks mỗi normal và sanitizer |
|---|---|
| M1 | 17/1344177 |
| M2 | 25/22132 |
| M3.1 | 5/150304 |
| Grant Link | 27/92241 |
| Atomic RX | 27/9746 |
| Runtime | 16/51676; admission8/273; scheduler profile0 63/profile1 65; work binding38 mỗi profile |
| UART transport / faults | 16/16052 và17/9915 |
| HAL binding / runtime routing | 5/2762; routing profile0 3094/profile1 3105 |
| Publication | mode0 3253/mode1 556 checks |
| Bridge | 19/380 và3 STM32 simulations/35252 |
| Slicing / profiler | 7/3372 và8 cases/48 |

Negative/isolation scenarios cũng PASS. Host GCC15.2.0, normal O2, sanitizer
effective O1, ASAN detect_leaks0/halt1 và UBSAN halt1 theo harness. Không có
ASan/UBSan report. Unchanged suites có thể dùng cached binaries nhưng đã chạy.
Đây là software/synthetic verification, không phải ARM timing hay real peer test.

## Actual STM32 builds

CubeIDE2.2.0/ARM GCC14.3.1, existing imported workspace, incremental, không clean:

```sh
/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration /tmp/m4_1_slicing_6afs69a8/configuration \
  -data /tmp/m4_1_slicing_6afs69a8/workspace \
  -build 'STM32_GPIO_Register/.*'
```

Tất cả compile/link 0 errors, 0 warnings. Generated commands/profile symbols
đã đối chiếu; profile flags nhất quán các translation units.

| Config | Optimization/profile/runtime | text | data | bss |
|---|---|---:|---:|---:|
| Debug | O0/1/0 | 65716 | 1048 | 10328 |
| Release | Os/0/0 | 34624 | 16 | 10184 |
| Profile_O0 | O0/1/0 explicit | 65716 | 1048 | 10328 |
| Profile_Os | Os/1/0 explicit | 37484 | 1048 | 10328 |

Default runtime/profile khi không explicit vẫn là0 từ existing headers.
Profile_Os so với patch publication/CANCEL trước: text+236 B, bss+48 B,
data không đổi. Static .su: gl_poll184 B, request_cancel232 B; không phải total
stack/watermark, không phải WCET. Không thay linker stack reservation.

ELF: `Profile_Os/STM32_GPIO_Register_Profile_Os.elf`.
SHA256: `c9cfe568159f45b741fac517f0fdd0fa54b34d44655da20687c0f752d93f93c9`.
Build tag vẫn `M4.1_UART_SLICING_EXPERIMENT_V1`; native diagnostic version2 và
SHA giúp phân biệt ELF mới. Không lấy tag cũ đơn lẻ làm bằng chứng đã nạp patch.

Logs, old-source RED result, actual commands, source diff/hashes, saved ELF/maps/
.su và exit codes: ignored `build/m4_1_clean_cut/`.

## Hardware procedure

1. Người dùng chọn Profile_Os, Build Project, chọn đúng ELF trên ở Debug
   Configurations → C/C++ Application rồi chủ động Program/Debug qua ST-LINK.
   Ghi SHA của ELF thực dùng nếu rebuild. Không motor/driver/encoder.
2. Baseline: ESP32 tách UART, PA2↔PA3. Full reset, mode0/profile1/cadence4/max5,
   native diagnostics version2. Chạy liên tục10 s, không breakpoint hoặc
   Halt–Resume trong cửa sổ; Halt cuối. Lặp clean resets.
3. Baseline mong đợi: missed0/over_max0, Work faults/overruns0, HAL0/recoveries0,
   motor0/inhibit1/setpoints0. clean_before_post có thể tăng khi idle; không
   xem nó là peer readiness. Runtime0 không tự chạy bộ6-frame diagnostic.
4. Tắt nguồn khi đổi dây: tháo PA2↔PA3; ESP32 GPIO17 TX→PA3 RX, GND chung,
   reverse PA2→GPIO16 vẫn tách. ESP32 ổn định trước reset STM32. Cùng ELF và
   cửa sổ10 s; lặp resets, giữ nguyên quota và mọi latch khi đánh giá.
5. Đọc HELLO progress, clean/post-defer counters, first.last_clean cùng first.cut,
   origin/since/at và work/Safety data. Nếu CANCEL còn tăng, chụp trước reset;
   không clear RAM fault hoặc tăng timeout để đổi kết luận.

Expressions chỉ đọc, Halt hoặc equal-even diagnostics snapshot:

```c
g_stm32_grant_cancel_status->version
g_stm32_grant_cancel_status->publish_seq
g_stm32_grant_cancel_status->clean_before_post
g_stm32_grant_cancel_status->post_defer_after_clean
g_stm32_grant_cancel_status->last_clean
g_stm32_grant_cancel_status->count
g_stm32_grant_cancel_status->first
g_stm32_grant_cancel_status->first.last_clean
g_stm32_grant_status.rx_hello
g_stm32_runtime_status.scheduler.service
g_stm32_runtime_status.runtime.missed_deadlines
g_stm32_runtime_status.runtime.time_faults
g_stm32_work_status
*g_usart2_status.native_counters
g_usart2_status.native_slice->recovery_causes[7]
g_stm32_app_status
```

## Remaining causes và limitations

Patch chỉ sửa missed observation trên đường DONE→GL_POST. RX thật chưa đóng
10 ms vẫn CANCEL: closing delimiter chờ admission, drain không đủ nhanh, frame
partial/malformed liên tục, pending peripheral/IRQ hoặc obstruction mới. YIELD
không có fresh clean evidence không được dùng để retire episode. Các CANCEL
origins0/1/2 và transport faults độc lập vẫn giữ nguyên. Nhận byte mới giữa DONE
và fresh observation có thể khiến cut không sạch; helper cố ý không reset khi đó.

Không có hardware PASS mới, chưa chứng minh đã xóa54 recoveries, không proven
WCET/IRQ/dispatch margin hoặc hard real-time guarantee. Không flash, commit/push,
sửa PROJECT_STATUS.md hoặc bắt đầu M4.2 trong lượt này.
