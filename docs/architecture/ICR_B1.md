# Integrated Control Runtime — B1, 11/12/2026

Operator chọn Option B: thay Grant per REPORT, Epoch lifecycle/Atomic Closure,
RX Clean Barrier và Work Budget trong execution path mới bằng ICR. Không tiếp
điều tra M2-D1, không flash diagnostic đó. M1–M9 và mọi kết quả cũ là lịch sử;
B1–B5 là giai đoạn nội bộ mới, không đổi định nghĩa milestone.

Mục tiêu: giảm coupling communication/command/runtime, đơn giản hóa authority,
dễ tích hợp và kiểm thử để hoàn thành mô hình đồ án. Demo-first, Optimize-later.

```mermaid
flowchart LR
 IMU[MPU6050 + classifier + GPIO27] --> H[Hand periodic publisher]
 H -->|ESP-NOW v2| B[Bridge bounded forwarding / sticky STOP]
 B -->|UART COBS + CRC| S[STM32 validation / latest command]
 S --> F[Integrated Safety FSM]
 F --> M[Logical motion sink / permanent output inhibit]
 F -->|STATUS / session / time beacon| B
 B --> H
```

B1 chỉ HAND; VOICE bị schema/mode gate từ chối. Không có Grant theo command,
ACK/ARM_GATE hay global RX-clean condition. STATUS không chứa authorization:
Hand chỉ echo timestamp để STM32 chặn tuổi mẫu kể cả khi queue bị giữ lâu.
[Wire schema và timing](../protocols/ICR_B1.md).

| Module | Triển khai / interface |
|---|---|
| Pure C codec/parser/FSM/publisher/forwarding | `firmware/common/icr/icr.[ch]`; không HAL/IDF, một owner cho mỗi context |
| Hand entry | `firmware/esp32_hand/main/app_icr.c`, `sdkconfig.icr_b1`; reuse MPU6050 task, calibration, calibrated gesture mailbox, GPIO21/22, GPIO27 và momentary primitive |
| ESP-NOW | Reuse `espnow_link` callbacks/FIFO/TX ownership; raw46-byte API và capacity chỉ enable ở ICR; peer/channel6 giữ nguyên |
| Bridge entry | `firmware/esp32_bridge/main/app_icr.c`, `sdkconfig.icr_b1`; UART2 GPIO17/16,1152008N1; một owner, TX FIFO không TX ring, sticky STOP |
| STM32 entry | Profile `ICR_Communication`, `ICR/Src/icr_stm32.c`; generated main USER CODE selects independent runtime; USART2 PA2/PA3, clock/HAL/MSP unchanged |
| ISR/main interface |256-entry timestamped byte ring (255 usable), main accesses under short PRIMASK sections; ISR never publishes command/authority; overflow/error fails closed |
| Parser | Existing COBS/CRC primitives; size-specific v2 parser adapts existing UART delimiter/gap/discard algorithm. Legacy v1 parser remains unchanged, not linked into ICR STM32 |
| B2/B4 seam | FSM emits authorized + command + intent into inhibited sink. Future adapter must combine real Motion/Obstacle permissions and revalidate before outputs; no mock CLEAR |

FSM: IDLE (boot/reset/revoke), READY (fresh released Neutral received), RUNNING
(new qualified physical Neutral press, direction, dead-man and fresh current
session), FAULT (timeout, transport corruption/loss, entropy exhaustion). Valid
Neutral held before direction waits; Neutral after movement stops and changes
session. STOP independent of sequence/session, clears pending movement and
release qualification. All old context/intent updates then fail. Session changes
require release followed by a new debounced Neutral press; K0 is not normal start.

Faults retain reason. Communication/transport fault clear needs live disabled
Neutral in current session, repaired transport, and new K0/PE4 press. Clear renews
session and returns IDLE, never RUNNING. Bridge/RF adapter failure latches locally
until board restart; K0 cannot repair a failed Bridge. Exhausted/invalid entropy
is reset-only. No ACK credit retained. Mode API always revokes on a source change;
VOICE implementation is B3 and unsupported in B1.

Timing: Hand20ms, STATUS40ms, press20ms, release immediate STOP request, valid
source sample<=40ms, beacon<=120ms at admission, sample age at admission<=160ms, beacon-based expiry
160ms (sample age<=200ms at expiry), independent communication watchdog200ms, local queue<=20ms, UART partial
frame gap10ms,64 bytes/STM32 loop. Main gap>20ms faults. These are B1 engineering
settings pending real latency/cadence measurement, not hardware acceptance.
No old DWT/Work Budget detector is disabled in its historical profile. ICR uses
its own bounded cooperative loop and timestamp checks. IWDG is not configured in
the confirmed project; B1 introduces no invented watchdog clock/prescaler.

STOP slot cannot be overwritten by direction in Bridge. STM32 processes every
completed frame immediately in main, safety before/after parsing, then publishes
one logical snapshot after the slice. A STOP still represented by unparsed bytes
is recognized when its complete frame is decoded, within the bounded queue/slice
contract; B1 does not claim zero processing latency or physical STOP measurements.
No unsynchronized command mailbox exists between ISR and safety. Multiword runtime debugger
snapshot has even publication counter; inspect matching even reads. ISR counters
are separate atomic32-bit observations, not a coherent snapshot of all fields.

Motor/sensor cores are untouched:20kHz, cap200‰, Kp4/Ki10, startup440ms,
track0.120m, signs/mapping preserved. No Motor/Encoder/PI/Motion/Obstacle adapter
is active, no PWM start, PD2 repeatedly LOW. MOTOR-STARTUP-01 remains OPEN.
No certified safety or ground/powered acceptance is inferred from host tests.

[Software closeout/evidence](../testing/B1_ICR_SOFTWARE_CLOSEOUT.md),
[future hardware runbook](../testing/B1_ICR_HARDWARE_RUNBOOK.md).


Interface đã đọc để chuẩn bị B2/B4 (chưa viết adapter): `motion_inputs_t` nhận
`authorized`, generation và deadline; `motion_request_t.request_id` phân biệt
request với periodic refresh. B2 phải map intent thành request một lần, cấp
Motion generation32-bit riêng có watermark (không truncate session64-bit), gọi
`motion_stop` trước output khi revoke, rồi `motion_step` với feedback thật.
`mm_begin/mm_update/mm_disarm` giữ run generation và restriction-only `inhibit`;
refresh không là begin mới. B4 dùng `om_update`, directional inhibit/stop_required
và `om_ack_stopped` với proof off/stationary của owner; `om_get` không là permit.
Không thay đổi các contract M7/M8 này trong B1, không dùng CLEAR giả.
