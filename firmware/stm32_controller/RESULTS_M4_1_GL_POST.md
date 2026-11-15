# M4.1 — GL_POST early continuation

Source/host/build verified. Chưa flash hoặc hardware-verify patch này.

## Defect và admission

User xác nhận firmware startup-order fix có RNG RT_OK/words3, deadline miss0,
nhưng first Work fault104ms, phase13 WB_GL_POST/reason6 WB_STARVATION, elapsed0,
disabled1, time_faults32, motor inhibited1. Đây là evidence firmware TRƯỚC patch.

Call path: main runtime_step → uart2_step ADMIN → app runtime UART step →
gl_poll PRE → UT_SERVICE/RX/TAIL → observe_clean_before_post → GL_POST admission.
Sau POST DEFER, source cũ không nhớ vị trí worker và lặp lại prefix ở lượt sau.
Safety có thể đạt cadence trong khi POST luôn được thử quá muộn.

Actual policy tại16MHz:

```text
period = 64000 cycles (4ms), deadline = 80000 (5ms)
POST required = unit12000 + exit1000 + dispatch1000 + IRQ2000 + sampling1000
              = 17000 cycles
fresh feasibility = required17000 + control24000 = 41000 < 64000
ALLOW cần !control_due && age < 47000 (equality DEFER)
```

`work_clock()` còn force control_due nếu pending SysTick. Do đó arithmetic đủ
budget chưa đủ cho ALLOW. `WB_STARVATION` kiểm lần DEFER hiện tại và tuổi wait>=8ms;
chỉ ALLOW mới kết thúc wait. Main còn chạy không chứng minh phase này có tiến triển.
Hardware snapshot hiện có chưa phân biệt được từng DEFER do age/control_due/pending;
không gán riêng pending SysTick là nguyên nhân board.

Host reproducer dùng admission thật, không force kết quả DEFER: entry age30000,
PRE12000 + SERVICE2000 + TAIL4000 → POST age48000, remaining16000 < required17000.
Từng unit không vượt quota; pending tick=false, control_due=false tại POST.
Lịch Safety release93/97/101ms đưa các POST attempts tới96/100/104ms. Source cũ:

```text
TRACE GL_POST prefix: completed=0 deferred=2 faults=1 first_at=104 reason=6;
synthetic cadence4/max5
```

Positive-progress assertion FAIL trên source trước patch là negative regression
check có chủ đích. Các chi phí là input tổng hợp để chứng minh lỗi liveness của
cấu trúc, không phải tái dựng chính xác DWT trace hoặc IRQ ordering của board.

## Minimal patch và invariants

Files thay đổi trong lượt này:

- `Core/Inc/grant_link.h`: thêm main-owned bool `post_pending`.
- `Core/Src/grant_link.c::gl_poll()`: ghi vị trí chờ khi POST DEFER; lượt sau thử
  POST trước prefix chỉ khi `ut_idle()` lấy dưới lock xác nhận không có RX partial/
  pending, TX queued/active/terminal/event hoặc transport fault. Nếu không idle,
  bỏ hint và chạy PRE/UT như trước, không reset Work Budget waiting/deferred_at.
- `tests/grant_link/test_post_schedule.c`:8 deterministic cases mới.
- `tests/grant_link/Makefile`: normal/sanitizer variants trace0/1.
- `tests/grant_link/README.md` và report này.

Hint chỉ là scheduling position sau một UT DONE; không giữ clean cut, raw pointer,
token authorization hoặc trial bank qua các poll. Admission dùng timestamp mới.
POST vẫn drain TX events, health/fresh RX check, backlog và observation như trước.
IRQ sau idle check làm POST dirty thì không prepare/offer; lượt sau phục vụ UT.
Prepare → gate → finish/abort vẫn là một unit, không yield bên trong.
`last_ut` vẫn là kết quả lần UT thực sự chạy gần nhất; không giả DONE mới ở resume.

Không sửa Work Budget quotas/8ms threshold, cadence4/deadline5, backlog10ms,
RNG/startup-order patch, RX trace framework, publisher, M1/M2, protocol, STM32
configuration hoặc PROJECT_STATUS.md. Motor inhibit và GUARD/TRANSPORT giữ nguyên.
STOP xử lý trước khi có thể cho phép motion; PROBE sau STOP trong FAULT_LATCHED
vẫn là behavior M2 hiện có, không phải motion authorization.

## Actual host verification

Từ repo root: `make -C tests/<suite> test sanitize`, cho từng suite trong bảng.
Không clean builds. ASan detect_leaks0/halt1, UBSan halt1 theo Makefiles.

| Suite | Final normal + ASan/UBSan |
|---|---|
| protocol | 17 /1344177 checks PASS |
| control | 25 /22132 PASS |
| stm32_app | 5 /150304 PASS |
| runtime | 16 /51676; admission8/273; platform/profile/mode/fault cases PASS |
| usart2 | UT16/16052; faults17/9915; HAL/publication/runtime routing PASS |
| grant_link | 27 /92244 PASS |
| new GL_POST trace0 | 8 /6504 PASS |
| new GL_POST trace1 | 8 /6751 PASS |
| rx_commit | 27 /9746 PASS |
| slicing | 7 /3372 PASS |
| rx_trace | 8 /5162 + source-order guard PASS |
| bridge | 19 /380; STM32 simulation3/35252 PASS |
| uart_profile | 8 scenarios /48 checks PASS |

All11 suite commands final exit0, không sanitizer report. Auxiliary trace-on
runner ban đầu bật target profiler thiếu HAL include; đã sửa runner để bật RX
trace trực tiếp cùng shared macro trên mọi TU, giữ portable. Production không
thay đổi cho vấn đề harness này. Một assertion mới ban đầu nhầm STOP cấm cả
PROBE; đã đối chiếu M2 và kiểm motion restriction đúng semantics hiện có.

Sau patch, cùng3 releases của reproducer:

```text
TRACE GL_POST prefix: completed=1 deferred=2 faults=0 first_at=0 reason=0;
synthetic cadence4/max5
```

Thêm100 releases kiểm fairness không fault. Tests còn kiểm POST reservation
equality17000 vẫn DEFER; pending tick có thể DEFER dù remaining>required; active/
terminal TX và timeout10ms/late TC không bị bỏ qua; new STOP/peripheral pending
đi UT; generation/fault được xử lý; IRQ sau idle không commit/offer; pending tick
không giải tỏa vẫn STARVATION8ms, TIMEBASE latch và epoch0.

## Actual STM32 builds

CubeIDE2.2.0, ARM GCC14.3.1, STM32F407VETx/CubeF4 HAL1.8.5, existing build system:

```sh
/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -configuration /tmp/m4_1_slicing_6afs69a8/configuration \
  -data /tmp/m4_1_slicing_6afs69a8/workspace \
  -build 'STM32_GPIO_Register/.*'
```

| Config | Profile/trace/runtime | text/data/bss | Result |
|---|---|---|---|
| Debug O0 | 1/1/0 | 70420/1048/14864 | PASS, 0 errors/0 warnings |
| Release Os | 0/0/0 | 34664/16/10184 | PASS, 0 errors/0 warnings |
| Profile_O0 | 1/1/0 | 70420/1048/14864 | PASS, 0 errors/0 warnings |
| Profile_Os | 1/1/0 | 40484/1048/14864 | PASS, 0 errors/0 warnings |

Actual GL compiler command xác nhận Os/profile1/runtime0. Trace default bằng
shared profile macro. Profile_Os disassembly có nhánh idle continuation. Bss và
debugger-facing grant status256B không tăng; không thêm publisher bulk copy.

ELF: `Profile_Os/STM32_GPIO_Register_Profile_Os.elf`.
SHA256: `2ac6833752ab8970767da3138cfab10a3490c622ad33dd9c4d6ec82b3db62571`.
Build tag vẫn `M4.1_UART_SLICING_EXPERIMENT_V1`; dùng ELF hash để phân biệt patch.
Logs, negative reproduction và final evidence nằm trong ignored
`build/m4_1_gl_post/`. IDE env-hash cache được trả về đúng task-entry bytes.

## Một lượt hardware kiểm chứng

Người dùng tự nạp đúng Profile_Os ELF trên. ESP32 phát HELLO; GPIO17 TX → PA3 RX,
GND chung; reverse PA2 → GPIO16 ngắt; không motor/PA2–PA3 loopback. Full reset
STM32, Run liên tục, không stepping startup. Đọc sau15s, hoặc Suspend khi Work/
TIMEBASE fault hay first CANCEL xuất hiện trước. Không clear counters/faults.

```text
g_stm32_work_status.phase[13]
g_stm32_work_status.first_fault
g_stm32_work_status.disabled
g_stm32_runtime_status.runtime.epoch_result
g_stm32_runtime_status.runtime.missed_deadlines
g_stm32_runtime_status.runtime.time_faults
g_stm32_grant_status.rx_hello
g_stm32_grant_cancel_status->count
g_stm32_rx_trace
g_stm32_app_status.motor_enabled
g_stm32_app_status.motor_output_inhibited
```

Mục tiêu đo lại: phase13 allowed/completed tiếp tục tăng thay vì đứng ở deferred,
first_fault.valid0/disabled0, RNG RT_OK, missed0/time_faults0, HELLO tăng và motor
0/inhibited1. Deferred vẫn được phép. Nếu RX_BACKLOG CANCEL xảy ra, giữ frozen
trace/cancel/records để chẩn đoán; task này không sửa backlog. Nếu vẫn Work fault,
đọc phase/reason/at/age và admission records hiện có, không tăng threshold/quota.

Engineering quotas chưa phải verified WCET. Fix tạo thêm cơ hội admission, không
bảo đảm hard real-time trước mọi load/IRQ/pending tick hoặc loại mọi starvation.
Chưa có hardware PASS, flash, commit/push hay PROJECT_STATUS.md modification.
