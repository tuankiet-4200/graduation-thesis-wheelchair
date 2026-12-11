# M9 V5 — Hardware closeout

10–11/12/2026, Asia/Bangkok. **FLASHED / IDENTITY VERIFIED; Test A FAIL —
DWT Safety timing acceptance. Test B NOT RUN.** Không có TIMEBASE được ghi nhận.
Session bắt đầu trước nửa đêm, giữ tên `session_20261210_01`; raw timestamps UTC.

## A. Firmware identity và flash

Operator xác nhận một lần VM ngắt vật lý, PA2→Bridge G16/G17→PA3, GND chung,
nút Hand/K0 nhả, các board/ST-LINK đủ kết nối và glove Neutral ổn định; cho phép
flash/test V5. ST-LINK SN `37FF71064E57343643E71443`, device0x413/512KiB.

Preflash image khớp prefix V4, nên flash **STM32 V5 đúng một lần** bằng accepted
ELF, CubeProgrammer download verification PASS. Readback30996 byte từ0x08000000
**byte-identical** BIN V5; upload trước final explicit boot reset trong cùng command.
Không tuyên bố readback toàn512KiB. Actual commands/logs ở evidence session.

Artifact directory `firmware/stm32_controller/build/m9_timing/software_candidate_v5/`,
stem `STM32_GPIO_Register_M9_Comm_Physical`:

| Artifact | SHA256 |
|---|---|
| ELF | `83adf1bf91f94ff8dcf9ccaa67b3a8b589bc4c577c262e77c51167d1c5cdb2a8` |
| BIN/readback | `c0a9654444fa925e8bdf9f8fb8fc7efae7d72bbaddd727ccacb36fdfe89be6ea` |

RAM tag `M9_RX32_SAFETY_CHECKPOINT_VM_OFF_V5`; profile M9_Comm_Physical,
Demo1/localACK1/RX32/checkpoints1, nominal4/max5ms, -Os; optional UART profiler,
diagnostic and trace engines OFF. Không rebuild.

Hand/Bridge images giữ nguyên: runtime digest prefixes `927c1c338…`/`3fbcb8bbc…`,
MAC `38:18:2B:2E:E9:D4`/`38:3E:51:CB:11:DC`, đúng GPIO27/control profiles đã chốt.
Không full ESP flash readback trong phiên này. Serial opened DTR/RTS false,
không có host reset/flash ESP. Boot logs được giữ raw; Hand calibration51 samples,
cal1/0 restarts. Bridge ghi fault3/SW_CPU_RESET lúc STM32 programming rồi phục hồi
trước cửa sổ Test A; không kết luận nguyên nhân điện hoặc reset do host.

## B. V5 RX stability

Từ sample tick10512 đến71153: **60641ms firmware**, REPORT327→2349 (+2022),
GRANT completed472→3291 (+2819). Tại sample phát hiện blocker:

- RX_BACKLOG0; physical/M2 captures invalid; recovery0, cancellation0.
- HAL errors0, overflow0, rejected REPORT0, RX high-water29 byte, ring occupancy0.
- RX max31 byte/poll;15512 checkpoint callbacks; max RX age3ms.
- Boot và cả9 snapshots: inhibited1, unarmed, motor_enabled0, permit0, setpoints0.

Boot tick164: state5/FAULT_LATCHED, reason15/GUARD, active faults32/GUARD;
sample A01 trở đi active faults0 nhưng state5/reason15 vẫn giữ khi chưa ACK.
Epoch `b3bee925bfcbe813` giữ nguyên trong snapshots; không ARM/enable tự động.

Raw Hand window có121 classifier records:120 NEUTRAL/cal1, **1 INVALID/ACCEL**
lúc16:58:13.045 UTC (need_neutral1), sau đó Neutral trở lại. Không coi đây là
60 giây liên tục mọi sample đều Neutral. Staged REPORT không đồng nghĩa đã ARM.

Quan sát thực tế RX/Grant tiến triển trên60s không có backlog/recovery; **không
phải full Test A PASS** vì timing criterion bên dưới thất bại. Không dùng khoảng
passive capture sau khi monitor dừng để thay thế một lượt test đạt acceptance.

## C. Safety timing và TIMEBASE

| Snapshot | Tick ms | HAL max ms | DWT max cycles / 16MHz | Over-max count | TIME faults/missed |
|---|---:|---:|---:|---:|---|
| Boot |164|4|68851 / 4.30319ms|0|0/0|
| Test A06 |61041|5|78098 / 4.88113ms|0|0/0|
| **Test A07 — stop** |71153|5|**81064 / 5.0665ms**|**1**|0/0|
| Final evidence only |170159|5|81064 / 5.0665ms|2|0/0|

Runbook V5 mục J yêu cầu cả HAL max≤5ms **và DWT over-max0**. Actual threshold
80000 cycles, vượt1064 cycles=66.5µs. Vì vậy Test A FAIL, dù millisecond detector
chưa thấy interval>5 và **không latch TIMEBASE**. Đây không phải V4-style6ms fault.

`runtime_foundation.c` đo DWT giữa hai actual Safety dispatch entry samples;
`over_max_cycles` là diagnostic, không tự latch TIMEBASE. Không giả timestamp.
First-deadline.valid0 và V5 first-deadline phase/offset/count đều0: **không có
immutable first-fault record** để đọc trong phiên này. Counter0 ởA06→1 ởA07 chỉ
khoanh vùng một event trong khoảng hai sparse samples; không cho timestamp chính
xác hoặc hàm/IRQ gây gap. Final snapshot thấy count2, cùng maximum.

Live HOTPLUG reads không halt/reset/write nhưng không atomic và có thể ảnh hưởng
execution. DWT là firmware diagnostic, không phải đo timing điện độc lập; chưa có
control run không SWD hoặc trace IRQ để quy root cause. Không quy riêng RX32,
checkpoint, decode hoặc Work Budget. Không mở software phase.

## D. V4 → V5

| Quan sát | V4 | V5 tại stop sample |
|---|---:|---:|
| REPORT staged / GRANT completed |328 / 472|2349 / 3291|
| Backlog / recovery / HAL errors / overflow |0 / 0 / 0 / 0|0 / 0 / 0 / 0|
| RX high-water |25|29|
| HAL maximum Safety |6ms|5ms|
| TIMEBASE / first-deadline |16 / valid1|0 / valid0|
| Overall Test A |FAIL,6ms TIMEBASE|FAIL,DWT over-max; no TIMEBASE observed|

Cửa sổ/duration khác nhau; không suy tỷ lệ lỗi, WCET hoặc kết luận đã giải quyết
timing trên hardware từ phép so sánh này. V5 giữ RX32; kết quả RX tích cực.
V4 first-deadline ghi safety_delta_cycles91116 (≈5.69475ms); đây là khoảng từ
Safety anchor đến detector, khác V5 maximum actual service-entry interval.

## E–F. Authorization, gesture và STOP

**NOT RUN:** K0 local ACK, ARM_GATE, physical ARM_EDGE, RUN, bốn hướng,
release-to-STOP, dedicated link-loss/reconnect. ACK press/delivered đều0 trong
mọi snapshot. Dừng đúng Test A gate, không reset/ACK để cố vượt lỗi.
Output inhibit quan sát ở các snapshot, không phải continuous electrical trace.
VM OFF là xác nhận operator. Không motor/Motion/M8/PI/startup operation.

## G. Remaining blockers

Safety cycle interval vẫn vượt5ms; exact causative path chưa xác nhận. Full M9
authorization/direction/STOP/reconnect hardware acceptance còn mở. **D2 OPEN**,
không có recovery/BUSY episode trong cửa sổ này để chứng minh defect; không sửa.
**MOTOR-STARTUP-01 OPEN**; không đổi deadline, duty200‰/440ms/Kp4/Ki10.

## H. Evidence và Git

[Session / offline verifier](evidence/M9_V5_HARDWARE/session_20261210_01/README.md),
[summary](evidence/M9_V5_HARDWARE/session_20261210_01/summary.json),
[timeline](evidence/M9_V5_HARDWARE/session_20261210_01/timeline.csv),
[timing assessment](evidence/M9_V5_HARDWARE/session_20261210_01/timing_assessment.json).
Full readback, flash/command records, raw CLI snapshots, serial raw/text/JSONL,
operator confirmation, firmware identities và exact helper scripts lưu riêng.
Serial captures đóng bình thường; không còn command session truy cập board.

205 source inputs/2029 protected artifact/config files/V5 ELF-BIN-map unchanged;
23 historical profile blocks giữ nguyên qua V5 baseline hash. Original2210-file,
V2/V3/prior archive, V4 software227-file/hardware54-file và V5 software244-file
manifests PASS. Không ghi đè historical evidence.

Branch `feature/demo-runtime`, HEAD `9cb448cf9207a9c22be73265051849882dacc8c2`;
index trống. Chỉ thêm hardware evidence/closeout và cập nhật PROJECT_STATUS,
roadmap; giữ các implementation changes đã tồn tại. **Không firmware source edit,
rebuild, V6, stage/commit/push.**

## I. Đúng một bước tiếp theo

Review cycle-versus-millisecond timing evidence V5 trong **một task software-only
riêng** trước khi quyết định correction hoặc diagnostic; task đó chưa bắt đầu.
Hardware task này kết thúc tại đây.
