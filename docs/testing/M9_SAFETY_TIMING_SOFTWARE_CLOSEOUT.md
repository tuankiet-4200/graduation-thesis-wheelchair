# M9 Safety timing — V5 software-only closeout

10/12/2026 · **IMPLEMENTED / HOST TESTED / BUILT — CANDIDATE V5**.
V5 chưa flash/hardware-test. Không truy cập board/serial/ST-LINK, reset hoặc yêu
cầu operator thao tác trong task này. Physical TIMEBASE acceptance vẫn OPEN.

## A. First-deadline analysis

Đối chiếu [V4 raw/decoded snapshot](evidence/M9_V4_HARDWARE/session_20261210_01/test_A_check01.json)
và source đang chạy, không tái hiện hardware:

| Đại lượng | V4 |
|---|---:|
| Last Runtime/Safety dispatch HAL tick |10703ms|
| First detector observation |10709ms|
| Previous `rt_poll` entry HAL tick |10706ms|
| Previous poll age theo HAL |3ms, chưa due4ms|
| DWT từ dispatch đến previous poll |52849 cycles ≈3.303ms|
| DWT từ previous poll đến fault observation |38267 cycles ≈2.392ms|
| DWT từ dispatch đến fault observation |91116 cycles ≈5.695ms|

`last_safety_tick/cycles` lấy từ clock sample gần **điểm dispatch**, trước
`stm32_app_runtime_tick→gl_safety_tick→sf_tick`, không phải thời điểm call hoàn
tất. `rt_poll/service_check` kiểm age với **anchor cũ** trước khi cập nhật anchor
và gọi Safety thật. `first_deadline` giữ lần quan sát quá hạn đầu tiên; không bị
ghi đè bởi sample sau. Nó đo khoảng periodic Runtime service, không đo mọi
`sf_tick` nội bộ, PWM, hoặc thời gian motor dừng.

HAL_GetTick có độ phân giải1ms, SysTick1kHz/LOAD15999 tại core16MHz; DWT là counter
cycle32-bit cùng MCU, gồm cả preemption. HAL delta6 và DWT≈5.695ms cùng chỉ ra
quá mục tiêu5ms; đây không chỉ là kết luận từ rounding. DWT không là clock đo
ngoài độc lập. `debug_attached=0`, fault bit chỉ DEADLINE16; không có drift/stall
hoặc invalid clock được ghi trong record này.

Record khoanh được **một khoảng không có periodic dispatch**: poll trước age3ms
chưa due, poll sau age6ms đã trễ. Không có per-phase trace để xác định phần nào
của UART/closure/publication/IRQ chiếm khoảng2.392ms. `first_deadline_work` lưu
last Runtime poll2376 cycles, không phải UART duration; max36025 là historical
maximum, không được coi là hàm gây ra fault đầu tiên.

## B. Nguồn gốc và rationale5ms

Git `be71751` (M3.3A,13/11) có default5/5ms, trước Work Budget. Tài liệu
[`README_M3_3A.md`](../../firmware/stm32_controller/README_M3_3A.md) gọi5ms là
**target, chưa phải measured WCET**. M4.1 sau đó đổi nominal4ms, giữ max5ms để
có margin; [`RESULTS_M4_1_CADENCE4.md`](../../firmware/stm32_controller/RESULTS_M4_1_CADENCE4.md)
ghi rõ đây là engineering experiment. Demo kế thừa4/5, không bỏ watchdog này
khi bỏ WB.

Trong các nguồn đối chiếu,5ms là runtime engineering contract; chưa có phép suy
từ stopping distance/motor dynamics hoặc physical validation cho xe. Nó vẫn là
giới hạn đã được duyệt: **giữ nguyên period4/max5ms**, không tự nới để lấy PASS.
STOP precedence, Grant TTL80ms, armed timeout200ms và backlog10ms độc lập với
các quota WB cũ. Không đề xuất thay deadline trong task này.

## C. Root-cause assessment

**Đã xác nhận:** nominal4/max5 chỉ chừa1ms giữa cadence và maximum. Poll age3
chưa due; poll kế tiếp age6 đã quá giới hạn5. Theo DWT V4, age3.303ms chỉ còn
khoảng1.697ms đến mục tiêu5ms, trong khi khoảng poll tiếp theo là2.392ms. RX32 có
decode/callback và nhiều GL health/closure operations giữa các safe-point.

**Chưa xác nhận:** execution path vật lý cụ thể gây gap. V3 cũng ghi6ms trước
khi có REPORT; không được quy lỗi riêng REPORT hoặc slice32. V4 có recovery0,
HAL errors0, K0 presses0 và RNG words_read3/đã hoàn tất, nên không có bằng chứng
HAL quiesce/re-init, ACK edge hoặc RNG polling gây episode này. Không sửa D2.

Regular UART dùng TX/RX `_IT`; không thấy blocking delay/wait loop cần loại bỏ
trong normal Demo path. Recovery HAL abort/reset/init vẫn main-only, IRQ toàn
cục được mở, nhưng không chạy trong V4 episode được ghi. K0 là đọc pin/debounce
không blocking; LED dùng elapsed check/BSRR. SysTick priority15, USART2 priority0,
PRIGROUP4: IRQ preemption có thể góp execution gap nhưng không có trace chứng
minh; không đổi clock/IRQ priorities/HAL. V5 là correction cho thiếu safe-point
trong RX, **không phải xác nhận đã sửa physical root cause**.

## D. Thay đổi code/candidate

Chỉ `M9_Comm_Physical` opt-in `STM32_M9_RX_CHECKPOINTS=1`; macro yêu cầu inhibited
M9 Demo. RX total budget vẫn32 byte/một nonempty closing candidate.

- `uart_transport.h/.c`: API checkpointed synchronous riêng; trước mỗi nhóm
  tối đa8 byte đang có dữ liệu và trước closing decode/callback, gọi Runtime
  tại main/unmasked safe-point. Tối đa5 callbacks cho32 byte/một candidate.
  Không có callback khi RX rỗng; không giữ borrowed frame/prepared bank qua nó.
- `grant_link.c`: bind callback hiện có `stm32_runtime_step`; không phải API
  read-only checkpoint. Nếu Runtime revoke/cancel, locked intact check từ chối
  dequeue/callback sau cancellation. Final cut, prepare/atomic commit giữ nguyên.
- `grant_link.h`, `demo_runtime.c`, `stm32_app.c`, `stm32_runtime.c`: breadcrumb
  main/GL/RX-service/close/offer/ACK và capture phase/byte offset tại lần detector
  đầu; build tagV5. Breadcrumb là vị trí **phát hiện**, không chứng minh nguồn
  gây gap. Native diagnostic tăng168→192 byte; không bulk-copy qua APP_PUBLISH.
- `.cproject`, `runtime_profile.h`: flag chỉ M9;23 configuration blocks cũ nguyên
  byte. API legacy và5 hot paths preprocess giống V4 trong15 combinations khi
  feature OFF. Không rebuild historical profiles.
- Tests/Makefiles/profile checks và `tools/verify_m9_timing.py`: targeted timing,
  cancellation, boundedness và isolated build/preservation.

Không sửa `runtime_foundation.c`, main-loop, clock/interrupt setup, HAL UART
adapter, K0 module, M1/M2/Safety hoặc PI/startup. Request/recover function bodies
của D2 byte-identical V4.

## E. Before/after runtime flow

```text
V4: Runtime → GL prefix → RX≤32/decode/callback → Runtime
    → clean-cut/atomic close/offer → Runtime → K0 → LED

V5: Runtime → GL prefix → RX≤32 [Runtime ở nhóm≤8/pre-decode]
    → Runtime → clean-cut/atomic close/offer → Runtime → K0 → LED
```

Mỗi Runtime call lấy clock thật; chỉ khi age≥4ms mới gọi application Safety và
cập nhật Safety anchor. Extra poll observations không làm mới Safety anchor.
Age>5ms vẫn được ghi/latch **trước** dispatch; không thêm catch-up, fake timestamp,
WB table/admission/starvation hoặc continuation scheduler. Không checkpoint
trong borrowed callback hoặc giữa prepare/atomic publish/finish.

## F. Host regression

**7 suites PASS normal+ASan/UBSan:** demo_runtime, physical_input, usart2,
grant_link, rx_commit, control, runtime. Final logs/commands/hashes ở evidence.

| Synthetic vector, cùng RX32 | Checkpoints OFF (V4 path) | V5 ON |
|---|---|---|
| Idle1000ms |250 Safety services|250 services,0 RX checkpoints|
| Entry age3.9ms +80µs/consumed byte |TIMEBASE, first/max interval6ms|timefault0,max4ms; WAIT_ARM|
| Entry age3.9ms +300µs/byte |TIMEBASE, first interval13ms|**vẫn TIMEBASE**, first6ms|
| Deadline crossing khi TX active |fault/revoke|fault/revoke trước frame callback, certified recovery, không auto-arm|

16 timing runs (4 cases×2 configurations×normal/sanitizers). V5 normal-cost case
xác nhận **đúng một actual application Safety service**, không chỉ tăng counter.
Main/unmasked callback và total byte/one-candidate/≤5 checkpoint bounds được
assert.80/300µs là workload giả lập, **không là execution time đo trên MCU**.

V5 còn chạy34 existing Demo scenarios + burst lifecycle ACK/ARM/RUN/40 direction
replies/STOP +5 RX matrix patterns mỗi normal/sanitized mode. Burst2ms/jitter đơn
lẻ3.1ms vẫn đóng; sustained unclosed RX vẫn backlog/recovery; worker đều3.1ms vẫn
TIMEBASE fail-closed. Error/overflow, STOP hai thứ tự, gate race, TTL/timeout,
held boot, invalid clock, ACK/TX cancellation và no-auto-resume regressions PASS.

## G. Safety, RX_BACKLOG, STOP và authorization

Giữ RX32, one closing candidate, physical/M2 guard10ms và freshness/epoch rules.
Safeties có thêm cơ hội dispatch giữa RX work; không cấp quyền khi gate dirty,
không bỏ overflow/data loss và không auto ACK/ARM/resume. STOP vẫn qua parser/
priority hiện hữu; không thay ngưỡng timeout. Genuine long unit vẫn fault.

Callbacks tăng CPU cost và nested stack depth có giới hạn; host không chứng minh
throughput/timing MCU. `.su` đã lưu (GL248, UT168, Runtime poll144 byte/frame…);
đây là static per-function frames, không phải tổng worst-case stack/IRQ watermark.
Link map RAM128KiB/BSS end0x20001fa8/stack top0x20020000, min stack reservation1KiB
không phải runtime hard limit. Không thêm heap allocation hoặc stack array lớn.

## H. Build và firmware identities

Một selective **M9_Comm_Physical** build, CubeIDE2.2.0/ARM GCC14.3.rel1/HAL1.8.5,
**0 errors/0 warnings**.39 C commands xác nhận:

```text
-DSTM32F407xx -DDEBUG -DUSE_HAL_DRIVER -Os
-DSTM32_DEMO_RUNTIME=1 -DSTM32_M9_LOCAL_ACK=1
-DUT_RX_SLICE_BYTES=32 -DSTM32_M9_RX_CHECKPOINTS=1
-DSTM32_UART_PROFILE=0 -DSTM32_UART_DIAGNOSTIC_MODE=0
-DSTM32_PREFAULT_TRACE=0 -DSTM32_RX_BACKLOG_TRACE=0
```

Tag **M9_RX32_SAFETY_CHECKPOINT_VM_OFF_V5**. Native M9 breadcrumbs ON; optional
trace engines/WB OFF. ELF có `ut_poll_with_checkpoints`, không có WB/advanced
continuation hoặc synthetic host globals. Text/data/bss30980/16/9624 bytes.

Directory: `firmware/stm32_controller/build/m9_timing/software_candidate_v5/`.
Stem `STM32_GPIO_Register_M9_Comm_Physical`:

| File | Bytes | SHA256 |
|---|---:|---|
| ELF |1372356|`83adf1bf91f94ff8dcf9ccaa67b3a8b589bc4c577c262e77c51167d1c5cdb2a8`|
| BIN |30996|`c0a9654444fa925e8bdf9f8fb8fc7efae7d72bbaddd727ccacb36fdfe89be6ea`|
| map |396666|`f1a3c6dd06f2082009b75fc8ae335ff8a5bccf73e270da0dc983ab587e66f30d`|

**Không flash V5.** V2/V3/V4 artifacts và evidence không ghi đè.

## I. Evidence, Git và preservation

[Evidence README](evidence/M9_TIMEBASE/software_20261210_01/README.md),
[verification](evidence/M9_TIMEBASE/software_20261210_01/verification.json),
[before/after](evidence/M9_TIMEBASE/software_20261210_01/before_after.json).
Lưu V4 first-deadline arithmetic, Git provenance5ms, old/new preprocessing,
source snapshots205 inputs, target build-source hashes, raw test/build logs,
ELF/BIN/map archive, symbols/layouts và static stack reports.

**23 old profile blocks và2029 protected artifact/config/metadata hashes PASS**;
V4 hardware54-file, original2210-file và V2/V3/software manifests vẫn PASS.
13 input paths thay đổi so với V4 + verifier mới, không nhận các M9
implementation changes trước đó là thay đổi mới của task này.

Branch `feature/demo-runtime`, HEAD `9cb448cf9207a9c22be73265051849882dacc8c2`.
Working tree giữ thay đổi cũ cùng V5 patch/tests/docs; index trống, không stage/
commit/push. Không hardware operation trong task. Reproduce software bằng
`tools/verify_m9_timing.py --evidence <thư-mục-mới> --artifacts <thư-mục-mới>`.

## J. Hardware retest plan riêng — chưa thực hiện

Sau operator review và hardware task riêng: xác nhận VM/wiring, kiểm full hash
và flash đúng **V5 ELF ở mục H**, giữ Hand/Bridge images đã xác minh. Derive
addresses/layouts từ V5; không reuse V4 addresses vì diagnostic/BSS đã đổi.

Boot inhibit/zero/unarmed; neutral REPORT/Grant≥60s, nếu khỏe kéo dài hơn.
Yêu cầu no TIMEBASE/missed deadline, HAL maxSafety≤5ms, DWT service over-max0,
no abnormal RX_BACKLOG/recovery/HAL/overflow, bytes/candidate bounds đúng.
Nếu fault: lấy immutable first-deadline và V5 first phase/byte offset/counter,
native RX/cancellation/timing snapshots rồi dừng trước ARM/RUN; không reset/ACK
để vượt lỗi. Phase là vị trí detector, không tự là root cause.

Chỉ sau Test A đạt mới grouped ACK→ARM_GATE→RUN/bốn hướng/release-STOP/link-loss.
Không motor, VM OFF, output inhibit giữ nguyên. Không đưa hardware commands
vào verifier software hoặc thực thi kế hoạch này trong task hiện tại.

## K. Remaining blockers / điểm dừng

Physical source of V4 gap vẫn chưa xác định từng hàm. V5 chưa chứng minh MCU đạt
deadline; single decode/callback, atomic close, Safety service hoặc IRQ quá dài
vẫn có thể gây fault. CPU overhead/stack/nominal RX performance cần hardware
verification riêng; không suy WCET từ synthetic model hoặc static `.su`.

RX_BACKLOG hardware acceptance≥60s và full ACK/ARM/RUN vẫn pending. D2 vẫn OPEN,
không sửa; MOTOR-STARTUP-01 OPEN, duty200‰/startup440ms/Kp4/Ki10 và Motion/M8 scope
giữ nguyên. Dừng ở software verdict; không tự chuyển sang hardware phase.
