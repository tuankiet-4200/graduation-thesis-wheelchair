# M9 V5 — Functional integration retest closeout

11/12/2026 Asia/Bangkok. **FAIL — K0 physical input/API path observed, but
ACK recovery did not reach WAIT_NEUTRAL/ARM_GATE on the single attempt.**
Dừng trước Hand ARM; không retry K0, không sửa firmware.

[Evidence session](evidence/M9_V5_FUNCTIONAL_RETEST/session_20261211_01/README.md),
[summary](evidence/M9_V5_FUNCTIONAL_RETEST/session_20261211_01/summary.json),
[state changes](evidence/M9_V5_FUNCTIONAL_RETEST/session_20261211_01/state_changes.json).

## Preparation và identity

Operator xác nhận một lần VM ngắt vật lý, PA2→Bridge G16/G17→PA3 và GND chung,
cả ba board có nguồn logic, Hand/K0 nhả,glove cố định Neutral. Hai console mở
một lần và giữ xuyên suốt; có startup/boot transitions trước baseline. Không
manual reset/flash hoặc đổi baud/clock. Không lặp Test A như điều kiện timing.

STM32 HOTPLUG readback30996 bytes byte-identical accepted V5 BIN:
`c0a9654444fa925e8bdf9f8fb8fc7efae7d72bbaddd727ccacb36fdfe89be6ea`.
ELF SHA `83adf1bf91f94ff8dcf9ccaa67b3a8b589bc4c577c262e77c51167d1c5cdb2a8`;
tag `M9_RX32_SAFETY_CHECKPOINT_VM_OFF_V5`, M9_Comm_Physical/RX32/checkpoints1.
Hand/Bridge runtime MAC/digest prefixes khớp retained profiles, console115200:
Hand38:18:2B:2E:E9:D4/927c1c338…, Bridge38:3E:51:CB:11:DC/3fbcb8bbc….
Không full ESP flash readback. Hand cal1/Neutral,51samples/0restarts,
reference≈−5.0°/−0.7°,physical RELEASED,logical_arm0.

Baseline_01→02 REPORT+2544/Grant+3597, HAL100/recovery50 không đổi, active faults0,
TIMEBASE/backlog/overflow0,inhibited1/unarmed/outputs0. Đây là hai samples giữa
lúc chuẩn bị host observer, không một yêu cầu operator giữ thêm60s hoặc timing
acceptance. Các startup accumulated counters100/50 được giữ riêng; xét delta
từ baseline_02 tick999519,REPORT20868/Grant46869.

## Functional results

| Chức năng | Kết quả |
|---|---|
| Neutral REPORT/GRANT và stable baseline |PASS trong cửa sổ quan sát|
| K0 physical press/release, main-loop API delivery |PASS: presses1,releases1,delivered2,rejected_context0|
| ACK recovery → WAIT_NEUTRAL → ARM_GATE |**FAIL / không đạt trên attempt này**|
| Physical ARM_EDGE / RUN |NOT RUN|
| FORWARD / BACKWARD / TURN_LEFT / TURN_RIGHT |NOT RUN|
| Physical release-to-STOP / Neutral-to-STOP |NOT RUN|
| Link loss/timeout / reconnect no-auto-resume |NOT RUN|

Chỉ yêu cầu một thao tác K0~0.5s tại Neutral,Hand released; operator trả “xong”.
Không coi delivered2 là hai ACK attempts: đó là hai **levels true/false** qua
`stm32_app_demo_ack_input`/`gl_demo_ack_input`. API return true không có nghĩa
Safety đã chấp nhận hoặc atomic commit được một recovery.

| Observer sample | App tick ms | K0 presses/releases/API levels | State / phase / epoch |
|---|---:|---|---|
|53, trước lần đầu quan sát pressed|1031451|0 / 0 / 0|FAULT_LATCHED/GUARD,PROBE,`7b6a9b8377b291c5`|
|54, HELD|1031963|1 / 0 / 1|không đổi|
|55, RELEASED|1032464|1 / 1 / 2|không đổi|
|Final|1110090|1 / 1 / 2|không đổi|

**203 live samples** đều app/core state5,reason15/GUARD,phase0/PROBE,command0,
unarmed; không quan sát WAIT_NEUTRAL/WAIT_ARM/ARM_GATE. Epoch giữ nguyên cả
observer và final snapshot, không có bằng chứng committed recovery. ACK pending
false ở các samples quanh press/release; candidate ngắn hơn sampling period vẫn
có thể tồn tại rồi bị hủy. Commits/rollbacks tiếp tục tăng khi RX bình thường;
không dùng số rollbacks chung làm một mã lỗi ACK.

## Communication, timing và inhibit

Baseline_02→final110571ms firmware: REPORT+3710,Grant completed+5155,
**ΔHAL0/Δrecovery0/ΔTX failures0/ΔREPORT rejected0**. Final HAL100/recovery50,
RX high-water31,TX BUSY0,recovery failures0. Backlog/overflow/TIMEBASE/missed0,
grant cancellation0 và epoch unchanged. Startup latched counters không được
gọi là recovery mới do K0; không tái hiện framing blocker trong functional window.

Final HAL Safety maximum5ms,DWT maximum80735cycles≈5.04594ms tại nominal16MHz,
over-max7. Không đổi so với baseline_02. DWT limitation vẫn OPEN theo decision A;
không là lý do dừng lần thử ACK và không đổi historical Test A FAIL.
All203 observer samples và final snapshot inhibited1,motor_enabled0,permit0,
setpoints0. VM OFF operator-confirmed. Không continuous electrical safety hoặc
physical STOP latency measurement; không motor/Motion/M8 operation.

## Khoanh vùng ACK — chưa phải root cause

[`sf_ack_input()`](../../firmware/common/control/safety_fsm.c:395) cần edge mới,
không batch-restricted, ACK basis hợp lệ/fresh<80ms và recovery_ready; candidate
phải qua fresh clean-cut/atomic commit. [`gl_demo_ack_input()`](../../firmware/stm32_controller/Core/Src/grant_link.c:582)
chỉ xác nhận đã giao level vào M2, không cung cấp ACK-rejection reason.

Raw sample54 đầu quan sát K0 HELD có neutral_at/ack_basis_at1031787 so với
app tick1031963: age≈176ms, vượt80ms. Sample53 trước đó fresh26/47ms;
sample55 sau release fresh36/57ms. [Basis observations/raw links](evidence/M9_V5_FUNCTIONAL_RETEST/session_20261211_01/ACK_basis_observations.json).
Đây là manh mối eligibility, **không chứng minh basis tại đúng cạnh nhấn**:
observer500ms/live non-atomic, basis có thể thuộc batch sau đó; không có exact
debounced timestamp hoặc rejection/cancellation trace.15 Hand log records quanh
edge bracket không có INVALID, nhưng log định kỳ không loại trừ mọi gap giữa mẫu.

Có thể ACK edge không đủ freshness/batch guards, hoặc candidate bị hủy trước
publish; chưa phân biệt. Không quy lỗi cho D2, WB, RX32 hoặc một hàm cụ thể.
Không có new UART recovery, TIMEBASE hay RX_BACKLOG để giải thích lần này.
SWD observer read-only có thể ảnh hưởng execution; chưa có control run không
observer. Không báo một hypothesis là firmware defect đã xác nhận.

## Preservation và điểm dừng

Raw Hand/Bridge logs,203 raw CLI samples/JSONL,firmware identities,actual commands,
baseline deltas,operator instruction/reply và forensic ACK basis lưu riêng.
Captures/observer đã đóng, không reset/ACK retry.205 source inputs/2029 protected
files/23 historical profiles/V5 artifacts giữ nguyên; original/V2–V5/functional/
UART manifests PASS. Không firmware edit/build/V6/flash,không stage/commit/push.
Branch `feature/demo-runtime`,HEAD `9cb448cf9207a9c22be73265051849882dacc8c2`,index
trống; working tree giữ implementation changes đã có cùng docs/evidence mới.

D2,startup framing limitation,DWT limitation và MOTOR-STARTUP-01 vẫn OPEN.
**Đúng một bước tiếp theo:** software-only review ACK eligibility/clean-cut/commit
bằng evidence mới và existing host cases trước khi quyết định correction. Task
đó chưa bắt đầu; chưa đủ điều kiện chuyển Motion Controller integration.
