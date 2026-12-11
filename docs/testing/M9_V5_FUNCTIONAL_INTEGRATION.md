# M9 V5 — Functional integration VM-OFF

## Decision mới — operator chấp thuận 11/12/2026

Operator chấp thuận recommendation A của V5 Timing Acceptance Review: giữ đúng
firmware V5 để kiểm thử chức năng Hand/Bridge/STM32 với VM ngắt vật lý và backend
output-inhibited. Đây là permission cho functional communication integration,
không phải powered motor integration hoặc physical timing acceptance.

Giữ nguyên [Test A lịch sử FAIL](M9_V5_HARDWARE_CLOSEOUT.md) theo DWT acceptance.
DWT timing limitation OPEN; không sửa/xóa tiêu chí lịch sử, không đổi Safety
nominal4/max5ms hoặc runtime guard. DWT over-max đơn lẻ không tự dừng functional
test này. TIMEBASE/RX_BACKLOG/unexpected recovery/authorization hoặc output-inhibit
violation/STOP failure phải ghi evidence và dừng phần bị ảnh hưởng.

V5 BIN SHA256:
`c0a9654444fa925e8bdf9f8fb8fc7efae7d72bbaddd727ccacb36fdfe89be6ea`.
Giữ Hand/Bridge. Không rebuild, V6, timing optimization hoặc firmware source edit.
Không flash lại nếu identity/state phù hợp; không bypass ACK/ARM/Grant/Epoch.
Không lặp Test A60s làm prerequisite. Chỉ kiểm link/calibrated fresh Neutral và
fault context trước khi dùng local ACK hiện hữu.

## Session hiện tại

**PRECONDITION FAIL / BLOCKED — unexpected UART FE/RX_HW recovery đang tăng;
dừng trước ACK/ARM.** [Session evidence](evidence/M9_V5_FUNCTIONAL/session_20261211_01/README.md).
Operator xác nhận một lần VM OFF, UART/common GND đúng, ba board connected và
cả hai nút nhả. Không yêu cầu thêm thao tác vật lý hoặc ACK/reset retry.

STM32 HOTPLUG upload30996 bytes từ0x08000000 khớp byte-for-byte/SHA256 accepted
V5 BIN; tag `M9_RX32_SAFETY_CHECKPOINT_VM_OFF_V5`. ST-LINK
`37FF71064E57343643E71443`, device0x413/512KiB,3.30V. Chỉ đọc, không flash/reset/halt.
CubeProgrammer in default “Reset mode: Software reset” không phải một lệnh reset;
actual command dùng HOTPLUG và `-u`, không có `-rst`/download.

| Snapshot live, non-atomic | Chuẩn bị | Đối chiếu | Delta |
|---|---:|---:|---:|
| Firmware tick ms |112555|136337|23782|
| HAL error notifications |1900|1950|**+50**|
| Last HAL error |4|4|HAL_UART_ERROR_FE|
| UART recoveries |950|975|**+25**|
| Recovery cause RX_HW |950|975|+25|
| Recovery failures / TX BUSY |0 / 0|0 / 0|0|
| RX HELLO |923|1147|+224|
| GRANT UART TC |4429|5527|+1098|
| REPORT staged |0|0|0|
| RX_BACKLOG / overflow |0 / 0|0 / 0|0|
| HAL Safety maximum |5ms|5ms|—|
| DWT maximum / over-max |78621 / 0|78621 / 0|—|
| TIMEBASE / missed deadlines |0 / 0|0 / 0|0|

Configured16MHz: DWT maximum≈4.91381ms. Không phải DWT gate gây dừng phiên này.
App state5/FAULT_LATCHED, reason15/GUARD, active faults0 tại cả hai samples;
UT latched faults1/RX_HW. Epoch `c8dedd75d304dcaf`→`c8dedd75d304dcc9`, có session
turnover khi recovery. K0 press/delivered0, PE4 HIGH. Inhibited1, unarmed,
motor_enabled0,permit0,setpoints0 ở cả hai samples. Không suy active-fault0 thành
link khỏe khi error/recovery counters vẫn tăng. Counter HAL là số thông báo vào
transport, không khẳng định50 lỗi điện độc lập.

Hand/Bridge không flash/reset. Expected artifacts giữ nguyên, nhưng **live runtime
identity và calibration/fresh Neutral chưa xác minh được**: capture115200 baud
DTR/RTS false có raw146115/106837 bytes tương ứng, không có byte LF hoặc decoded
log line. Toàn bộ raw và residual hex được giữ, không bịa MAC/digest/gesture log
từ dữ liệu undecodable. By-path dùng mapping đã xác minh trước; không claim đã
xác minh lại MAC của ESP bằng bootloader trong phiên này.

**Kết luận:** unexpected recovery là lỗi đang diễn ra, không chỉ counter lịch sử;
không đủ prerequisite cho functional authorization. HAL last error4 được decode
theo installed HAL header; `recovery_causes[0]` là UT_FAULT_RX_HW. Chưa có bằng
chứng xác định wiring, baud, clock, chất lượng tín hiệu hoặc D2 là root cause.
Không UART recovery failure/TX BUSY/TIMEBASE/backlog ở hai samples; không được
coi đó là chứng minh D2 đã giải quyết. Không mở software fix hoặc timing loop.

**NOT RUN / NOT ESTABLISHED:** fresh Neutral REPORT, local ACK, WAIT_NEUTRAL→
ARM_GATE, ARM_EDGE/RUN, FORWARD/BACKWARD/TURN_LEFT/TURN_RIGHT, physical release-
STOP, Neutral-to-STOP và dedicated link-loss/timeout/reconnect/no-auto-resume.
GRANT UART TC không chứng minh Hand nhận RF hoặc REPORT hai chiều thành công.

Serial captures đã đóng; không còn process truy cập board. Bảo toàn original2210
files, RX V2/V3/prior archives, V4 software227/hardware54 và V5 software244/
hardware82-file manifests: tất cả PASS.205 source inputs/2029 protected files/
23 historical profiles/V5 ELF-BIN-map không đổi. Branch `feature/demo-runtime`,
HEAD `9cb448cf9207a9c22be73265051849882dacc8c2`; index trống. Chỉ thêm docs/evidence
và cập nhật status/roadmap; không source edit/build/V6/flash/reset/stage/commit/push.

**Đúng một bước tiếp theo:** task riêng khoanh vùng UART link/baud/clock/tín hiệu
với V5 hiện có trước khi thử lại authorization. Không chuyển Motion integration;
task hiện tại dừng tại closeout này.

Mục tiêu chưa đạt: Neutral/Grant→K0 ACK→WAIT_NEUTRAL→ARM_GATE→fresh physical ARM_EDGE→RUN,
bốn directions, physical release-to-STOP, Neutral-to-STOP, link loss/timeout và
reconnect không auto-arm/resume. Mỗi STOP thực hiện đúng authorization cycle mới.
Quan sát logical command riêng backend setpoints0 do inhibit; không yêu cầu motor
chuyển động. Không suy physical STOP latency từ Safety dispatch interval.

D2, MOTOR-STARTUP-01 và DWT timing limitation vẫn OPEN. Không Motion/M8 integration,
PI/startup change hoặc stage/commit/push trong task này.
