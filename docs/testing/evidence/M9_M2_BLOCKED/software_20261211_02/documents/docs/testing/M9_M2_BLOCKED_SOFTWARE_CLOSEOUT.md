# M9 — M2 blocked closure, software-only closeout

11/12/2026. **Chưa có functional correction được chứng minh.** Đã tái hiện đúng
signature D1 bằng một lịch atomic-gate RETRY được tiêm rõ ràng trên host; chưa
xác định được vì sao closure thực tế thất bại trên MCU. Candidate **M2 diagnostic
D1** chỉ bổ sung evidence sau ACK, không phải bản sửa RX_BACKLOG. Không hardware
operation, không operator action. Verdict diagnostic: IMPLEMENTED / HOST TESTED /
BUILT; **không hardware PASS và chưa giải quyết blocker**.

## A–C. Lifecycle và root-cause assessment

Nguồn chính: [D1 hardware closeout](M9_ACK_D1_HARDWARE_CLOSEOUT.md), frozen
`after_ACK_01/02.json` và `ACK_analysis.json` trong
`evidence/M9_ACK_D1_HARDWARE/session_20261211_01/`.

| Mốc firmware | Bằng chứng / ý nghĩa |
|---|---|
|144424|Physical ACK eligible, mask0, basis age34ms <80ms.|
|144425|Atomic recovery COMMIT, WAIT_NEUTRAL, epochf2→f3. `sf_commit_publish()` xóa blocked/batch/candidates.|
|144535|M2 episode mới. Cách commit110ms; không phải blocked timestamp trước ACK còn sót.|
|144543|Mốc bắt đầu physical RX episode hiện tại, timer riêng của GL.|
|144546|First capture FAULT/RX_BACKLOG: M2age11ms, physicalage3ms, ring1/parser27; không phải timestamp chính xác instruction latch.|

M2 bắt đầu blocked khi `sf_discard_rx()`/`sf_prepare()` gặp cut không sạch hoặc
`sf_commit_abort()` sau gate thất bại. `blocked()` chỉ ghi mốc lần đầu. Nó tồn
qua byte/frame progress, clean **physical** observations, prepare, rollback và
hủy candidates/đổi epoch. Những việc đó chưa phải publication của transaction.
`sf_commit_publish()` (atomic), legacy successful `sf_commit()`, clean
`sf_discard_rx()` hoặc explicit reset mới retire blocked. Demo bình thường dùng
full atomic closure, không gọi clean discard để xóa candidate.

`sf_tick()` latch khi age≥10ms và live state khác FAULT_LATCHED; không phải >10.
`prepare_budget()` còn đưa deadline này vào atomic validate để không publish
trial qua deadline. Vì vậy baseline UART khỏe ở FAULT không chứng minh closure
sẽ đạt10ms sau ACK. ACK đã thành công trong attempt D1; không sửa ACK80ms.

GL physical episode chỉ theo byte pending/parser partial/discard của **RX hiện
tại**. `observe_clean_before_post()` retire timer physical khi có certified final
cut hoặc fresh clean cut, rồi có thể bắt đầu episode mới do IRQ. Nó không có
quyền commit trial M2. Age11/3 vì thế tương thích với RX đã sạch nhưng transaction
chưa publish; tự nó không chứng minh stale accounting.

Đường Demo thực tế: fresh health/obstruction → bounded UT RX32, tối đa1 closing
candidate → TX/recovery reconciliation → physical clean observation → Safety
checkpoint → fresh health/cut → nếu UT_DONE và cut sạch thì `rc_prepare()` →
`ut_commit_gate()` → publish+finish; nếu thành công mới retire M2. Không có WB.

**Candidate/closure bị chặn trên hardware chưa biết:** frozen record cũ không có
staged candidate, prepare outcome, RC reason hoặc retry history riêng của episode
144535–144546. Cumulative closure_retry3205 và closure_ok12505 ở final read không
cho biết số retry hoặc nguyên nhân của episode này. Không suy staged_count0 của
final context muộn thành staged_count tại fault.

| Giả thuyết | Kết quả khoanh vùng |
|---|---|
|ACK reject/cancel|Loại cho attempt D1: recovery đã commit.|
|Timestamp từ trước ACK|Loại: successful publish clear blocked; mốc mới144535.|
|M2 phải reset khi physical RX sạch|Sai theo contract hiện hữu: clean RX chưa là atomic publication.|
|Throughput RX8 cũ|Không áp dụng RX32 hiện tại. Normal HELLO/REPORT host đóng được batch; chưa chứng minh MCU WCET.|
|Gate RETRY hoặc clean-cut race|Còn khả dĩ. Host CLOCK_RETRY tái hiện signature, **không chứng minh nguyên nhân MCU**.|
|UART/HAL/overflow, D2 repeated-BUSY|Không có bằng chứng cho episode D1: error/recovery/overflow/BUSY0; không sửa D2.|

Guard10ms xuất hiện từ M2 commit `b68241f` (12/11), Safety architecture §3.6;
atomic deadline budget thêm tại `6cfbb78` (13/11). Đây là **mốc thử bounded closure**
đã được chốt trước Work Budget/demo decision, không phải một WB table còn hoạt
động. Source và rationale lịch sử lưu trong software_20261211_01/history.
Chưa có căn cứ đổi guard/closure contract hoặc reset timer theo mỗi clean RX.

## D. Candidate thực tế — diagnostic, không policy fix

Flag mới `STM32_M9_M2_DIAGNOSTICS=1` chỉ M9_Comm_Physical; default0 cho23 profile
lịch sử, compile-time reject nếu thiếu Demo/localACK/ACK diagnostic. Giữ D1 frozen
ACK diagnostic. Tag `M9_M2_CLOSURE_DIAGNOSTIC_VM_OFF_D1` phân biệt image.

`g_m9_m2_diag` chỉ bắt đầu sau committed ACK đầu tiên. Quan sát main-only tại
prefix/RX/post-checkpoint/closure và first M2 fault, gồm:

- Episode start, số retire, last retire time/stage; không viết vào M2 timer.
- RX YIELD, clean final observations, post-cut dirty, closure attempts và RC reason
  histogram; first/last failed closure và successful terminal observation.
- Live state/phase/epoch, blocked/physical anchors, cut flags, parser count,
  staged_count và identity/command/flags của candidate đầu nếu có; committed/
  rollback counters và RC commit-check. Cut/cursor là observation, không permission.
- First fault freezes trace; đọc `frozen==1` hai lần quanh full read. Khi chưa
  frozen, snapshot live có thể thay đổi. `episode.valid==0` sau retire; payload cũ
  chỉ là episode vừa retire, trước khi episode mới thay thế. Chỉ RC_CLOSE record
  mới gán RC reason cho attempt đó; prefix/RX/post giữ last-known reason.

Không thêm callback trong atomic gate, không queue ACK, không continuation,
không scheduling table, không dùng diagnostic để cấp quyền. Counter/copy hữu hạn,
không allocation/loop chờ. Có overhead observation và thêm BSS; **chưa đo trên MCU**.
Nếu candidate tiếp theo fault TIMEBASE/authorization/output/STOP phải dừng đúng
contract. Không tuyên bố instrumentation không ảnh hưởng timing vật lý.

Files firmware sửa trong phase này: `Core/Inc/grant_link.h`, `runtime_profile.h`,
`Core/Src/grant_link.c`, `stm32_runtime.c` (tag), `.cproject` (flag M9). Thêm
`tests/m2_blocked/{Makefile,test_blocked.c}`, `tools/verify_m9_m2_blocked.py`; cập nhật
`tests/demo_runtime/check_profile.py`, status/roadmap và tài liệu này. Phase-only
source diff được lưu, không nhầm các thay đổi M9 tồn tại trước task là mới.

## E–G. Verification / invariants

`tests/m2_blocked` chạy real GL Demo/UT/RC/M2 và codec; không copy detector. Host
port mock và lịch RETRY/arrival là stimulus có chủ đích, không phải timing MCU.
Baseline dùng **source D1 archived** + cùng reproducer; candidate chạy diagOFF/ON.

| Case | D1 baseline | Candidate diagnostic |
|---|---|---|
|Fresh ACK→new epoch→partial Neutral REPORT→valid closure|WAIT_NEUTRAL→WAIT_ARM/ARM_GATE; blocked retire|Giống baseline|
|Forced CLOCK_RETRY tại538–542 rồi partial mới543|535→546: M2age11, physicalage3, ring1/parser27, fault; không physical recovery|Giống baseline; freeze đúng5 RC_CLOCK_RETRY và candidate Neutral chưa commit|
|Retry rồi gate hợp lệ tại543|Commit/retire; episode kế tiếp bắt đầu544|Giống baseline; trace ghi5 rejects+1accept/retire|
|STOP khi Neutral candidate chưa commit|Thu hồi epoch, xóa candidate; clean closure mới retire, không auto ARM|Giống baseline|
|Partial stream liên tục≥10ms|M2 fault và GL physical backlog→recovery vẫn hoạt động|Giống baseline|

Tổng hợp normal/ASan/UBSan và build ghi trong
[evidence software_20261211_02/verification.json](evidence/M9_M2_BLOCKED/software_20261211_02/verification.json).
Các suites liên quan: m2_blocked, ack_diagnostic (core+real Demo/physical),
physical_input, grant_link, rx_commit, control, demo_runtime; candidate ON chạy
thêm30 real Demo regression modes normal+sanitizers. Bao gồm STOP priority,
stale epoch/token, atomic gate races/deadlines, session/fault cancellation,
no-auto-arm, genuine M2/physical backlog và Safety deadline violation.
Không chạy23 historical firmware builds.

Unchanged source hashes: Safety FSM, Grant/Command Manager/protocol, RC, UT,
Demo/main-loop, physical ACK binding và V5 safe-points. Critical ARM object bodies
`sf_commit_validate`, `sf_commit_publish`, `ut_commit_gate`,
`stm32_runtime_commit_clock` byte-identical D1 (relocation-bearing objects, không
so sánh linked addresses). Giữ RX32/one closing candidate/10ms/ACK80ms/Safety4max5,
STOP/revoke và Grant/Epoch; host synthetic cadence không chứng minh MCU deadline.

## G–H. Firmware identities / preservation

Final artifact và hash/build details được ghi ở phần generated bên dưới. Profile
M9_Comm_Physical, GCC14.3.rel1/HAL1.8.5/STM32F407xx,39 C commands `-Os`; Demo/localACK,
RX32/checkpoints/ACKdiag/M2diag ON; UART_PROFILE/DIAGNOSTIC/PREFAULT/RX_BACKLOG_TRACE
OFF. Work Budget engine không link. Không đổi PI/startup/duty cap.

Evidence session chính: `docs/testing/evidence/M9_M2_BLOCKED/software_20261211_02/`.
Investigation baseline/history và preliminary diagnostic build nằm ở
`software_20261211_01/`, được giữ nguyên. Preliminary build được thay bằng final
vì bổ sung accounting successful close trước khi retire **diagnostic** episode;
không sửa semantics M2. Bootstrap missing host fixture log cũng được giữ.
V5/D1 firmware, V2–V5 hardware/software evidence và23 profiles được bảo toàn;
index rỗng, không stage/commit/push. Raw hardware D1 không chỉnh sửa.

## I–J. Hardware retest plan — task riêng, CHƯA THỰC HIỆN

Một bước tiếp theo: operator review rồi cho phép **một hardware diagnostic M2-D1
VM-OFF riêng**, dùng đúng final artifact bên dưới. Không dùng preliminary image.
Không chuyển Motion integration trước khi closure blocker được xác định/giải quyết.

Future task: xác nhận VM tháo vật lý/output inhibit/wiring/GND/power một lần;
verify hash, flash STM32 final một lần, verify/readback; giữ Hand/Bridge. Console
ổn định và calibration/fresh Neutral, REPORT/GRANT tiến triển, delta errors/
recoveries0; không bắt buộc repeat60s. K0 một press/release khi fresh eligible.
Nếu ACK commit, theo dõi WAIT_NEUTRAL và closure đến ARM_GATE hoặc first fault;
đọc frozen ACK/M2 snapshots hai lần, lưu raw commands/logs/deltas/identities. Không
Hand ARM/RUN trong diagnostic này, không K0 retry/reset để vượt fault.

Acceptance **diagnostic**: ACK eligible/commit hoặc lý do từ chối chính xác;
episode record cho biết có candidate gì, RX/post skip hay gate reason nào,
blocked/physical anchors, retire/commit/cancel context. Acceptance **functional**
vẫn cần WAIT_NEUTRAL→ARM_GATE không bất thường, không RX_BACKLOG/TIMEBASE/recovery,
output inhibit; chưa đạt trên hardware. Nếu không tái hiện, báo giới hạn mẫu,
không coi không-fault một attempt là root-cause fix. DWT đơn lẻ giữ decision A;
không tuyên bố physical STOP latency qua dispatch stats.

Các lệnh future flash/readback nằm trong phần generated bên dưới, **không được
chạy trong software task này**. D2 historical defect, startup framing, DWT timing
limitation và MOTOR-STARTUP-01 vẫn OPEN. Kết thúc software phase, không board access.

## Generated final build / future commands

Final build **0 errors / 0 warnings**. text/data/bss33484/16/10712; so với ACK D1,
BIN+1132bytes/BSS+512bytes (layout/alignment); diagnostic struct516bytes.

- `firmware/stm32_controller/build/m9_m2_blocked/software_m2_diag_d1_final/STM32_GPIO_Register_M9_Comm_Physical.elf` — 1391228 bytes; SHA256 `4a8989e1421b84774de2cea662d569abb6a94974545afe31f999ac10f1604dff`.
- `firmware/stm32_controller/build/m9_m2_blocked/software_m2_diag_d1_final/STM32_GPIO_Register_M9_Comm_Physical.bin` — 33500 bytes; SHA256 `4532bde45c2b0a242451efab3b33d2eb244f65864c35ef099d9b01eca8802de8`.
- `firmware/stm32_controller/build/m9_m2_blocked/software_m2_diag_d1_final/STM32_GPIO_Register_M9_Comm_Physical.map` — 398674 bytes; SHA256 `c7536788f80dc730b733c1928565127bdfc5ca9ae9fe573d3a9900a602a0ea4f`.

Critical object-body sizes identical D1: validate188, publish142, gate374,
commit-clock104bytes. 2038 protected artifact hashes và23 old configuration
blocks PASS; tất cả10 old archive verifiers PASS. New reproducer5cases ×
normal/san × (archived D1, candidateOFF, candidateON) =30 executions PASS;
ACK diagnostic144 executions và candidateON Demo30modes ×2=60 PASS.
Atomic RX27tests, Control25tests, Grant Link31tests plus existing POST25×2
trace variants, Demo/physical suites normal+ASan/UBSan PASS (raw summaries/logs).

Future flash/readback command, **CHƯA CHẠY**, chỉ task hardware được operator cho phép:

```sh
m2_cli=/opt/st/stm32cubeide_2.2.0/plugins/com.st.stm32cube.ide.mcu.externaltools.cubeprogrammer.linux64_2.2.500.202603051304/tools/bin/STM32_Programmer_CLI
m2_elf=/home/kietnt/Projects/graduation-thesis-wheelchair/firmware/stm32_controller/build/m9_m2_blocked/software_m2_diag_d1_final/STM32_GPIO_Register_M9_Comm_Physical.elf
m2_bin=/home/kietnt/Projects/graduation-thesis-wheelchair/firmware/stm32_controller/build/m9_m2_blocked/software_m2_diag_d1_final/STM32_GPIO_Register_M9_Comm_Physical.bin
sha256sum "$m2_elf" "$m2_bin"
# Set m2_session to a NEW hardware evidence directory after operator approval.
"$m2_cli" -c port=SWD sn=37FF71064E57343643E71443 mode=NORMAL reset=SWrst freq=4000 -d "$m2_elf" -v -u 0x08000000 33500 "$m2_session/readback.bin" -rst
cmp "$m2_bin" "$m2_session/readback.bin"
```

Re-inventory ST-LINK trước lệnh, không giả định serial cũ vẫn là target đang cắm.
Native symbols final: `g_m9_m2_diag=0x200000ec`,516bytes;
`g_sf_ack_diag=0x200021c0`,552bytes; `g_m9_rx_diag=0x2000002c`.
Dùng final ELF/layouts để decode, **không dùng địa chỉ ACK D1 cũ**.
`frozen` offset8; `episode` offset28; snapshots100bytes mỗi bản, xem layouts.txt.
Chỉ đọc HOTPLUG trong future task, kiểm frozen trước/sau và hai full snapshots
bằng nhau. Current software phase không chạy bất kỳ lệnh board nào.
