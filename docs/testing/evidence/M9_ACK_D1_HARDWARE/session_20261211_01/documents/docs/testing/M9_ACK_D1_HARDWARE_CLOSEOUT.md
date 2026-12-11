# M9 ACK diagnostic D1 — hardware closeout

11/12/2026. **Một physical ACK đủ điều kiện và recovery COMMIT PASS đến
WAIT_NEUTRAL; continuation bị chặn bởi M2 RX_BACKLOG sau đó. ARM_GATE chưa xác minh.**
Không có lần nhấn K0 thứ hai,không Hand ARM,không sửa code/build/candidate mới.

## Firmware và preparation

Operator xác nhận một lần VM ngắt vật lý,UART/common GND đúng,cả ba board có
nguồn logic,Hand/K0 nhả,glove Neutral; cho phép flash/test D1. ST-LINK
`37FF71064E57343643E71443`,device0x413/512KiB,3.29V. **Một flash/verify/readback/
boot sequence** đúng ELF D1; readback32368bytes tại0x08000000 byte-identical BIN:

`a3b807106ecc80873383c4e9fa405b696b3d287d391dbb4545adcf28a40da161`.

ELF SHA `9d5f011c3db74e34ed1aed569d43d83a889a032f79d4639bc8d2e4906250bbd7`;
tag `M9_ACK_EDGE_DIAGNOSTIC_VM_OFF_D1`. Upload trước final explicit boot reset
trong cùng command; không readback toàn512KiB hoặc reset/flash thêm sau fault.
Hand/Bridge không flash; MAC/digest prefixes phù hợp retained images:
Hand38:18:2B:2E:E9:D4/927c1c338…, Bridge38:3E:51:CB:11:DC/3fbcb8bbc….
Hai console mở một lần và giữ xuyên suốt; startup transitions được giữ raw.
Không full ESP flash readback. Hand cal1/NEUTRAL,51samples/0restarts,
reference≈−3.9°/−1.4°,Hand button RELEASED/logical_arm0.

Baseline_01→02: REPORT+1566/GRANT completed+1826,neutral_committed+1565,
HAL/recovery/overflow0 không tăng,active faults0,PROBE,epoch`0250ee92f3bcf7f2`,
inhibited/unarmed/setpoints0. Diagnostic version1,physical/rising edges0 và cả5
first snapshots.valid0 trước thao tác. Không lặp một Test A60s như prerequisite.

## Frozen ACK values — xác nhận bằng hai lần đọc độc lập

Operator nhấn–thả K0~0.5s đúng một lần tại Neutral,Hand nhả,trả lời “xong”.

| Mốc firmware | Timestamp ms | Kết quả |
|---|---:|---|
| Debounced physical press |144424|physical_presses1|
| M2 rising edge |144424|eligibility mask0,faults0,FAULT_LATCHED/PROBE|
| Prior committed neutral / ACK basis |144390|**cả hai age34ms**,fresh<80|
| First prepare |144425|mask0,selected1,basis age35ms,staged_count0|
| Recovery commit / terminal |144425|event4/COMMIT,reason0,**WAIT_NEUTRAL**,epoch`0250ee92f3bcf7f3`|

Counters: physical presses1/releases1,input_levels2,rising_edges1,eligible_edges1,
rejected_edges0,candidates1,prepare_selected1,retries0,cancelled0,
recoveries_committed1,api_rejected0. `retry.valid0` và `api_reject.valid0`;
edge/prepare/terminal valid1. Cả5 snapshot objects giống nhau giữa hai reads.
Terminal committed7138 so với edge7137;old neutral/source/ARM đã revoke đúng
recovery contract. Terminal neutral_at0 là kết quả xóa neutral cũ,không phải ACK
stale. Firmware timestamps1ms giữa edge/commit **không là physical contact/STOP
response latency**. Live staged/committed counters/anchors lưu riêng trong
`neutral_pipeline.json`; không gán các last anchors đọc muộn thành staged-at-edge.

**Kết luận ACK:** không reject,không candidate cancellation,không freshness80ms
failure trong attempt D1 này. Không dùng kết quả này để suy lại exact edge của
V5 trước đó (held snapshot176ms khác thời điểm/attempt).

## Điều gì chặn continuation

First frozen `g_m9_rx_diag.m2` capture:

| Field | Value |
|---|---:|
| Capture at_ms |144546|
| M2 blocked_at_ms |144535|
| M2 blocked age tại capture |**11ms**|
| Physical episode backlog_since_ms |144543|
| Physical episode age tại capture |3ms|
| head / tail / parser_used |216192 / 216191 / 27|
| state / reason / active fault mask |FAULT_LATCHED / RX_BACKLOG(11) / 0|
| Cut |bytes_pending1,parser_partial1,ready1;discard/stream_fault/offline/active_fault0|
| UART recoveries |0|

First capture cách recovery commit121ms; đây là **capture time**,không khẳng định
timestamp chính xác của instruction latch. [Source guard](../../firmware/common/control/safety_fsm.c:256)
latch SAFE_RX_BACKLOG khi M2 blocked age≥10ms và state chưa FAULT_LATCHED.
Đây là M2 blocked-backlog guard,khác GL physical-backlog cancellation:
physical capture.valid0 và GL backlog_events0 **không loại trừ M2 fault**.

Final stateFAULT_LATCHED/RX_BACKLOG,PROBE,epoch`0250ee92f3bcf7f4`; latch đã thu
hồi epoch mới sau recovery. Snapshot ACK terminal chứng minh WAIT_NEUTRAL đạt,
nhưng không có phase1/2 trong console1Hz và chưa có bằng chứng ARM_GATE duy trì.
Không loại trừ một transition rất ngắn giữa các snapshots/logs; không báo
ARM_GATE PASS. Không bypass fault hoặc ACK lại để tìm một lần thành công.

Baseline ởFAULT không chịu cùng predicate M2 blocked guard vì source loại state
FAULT_LATCHED; do đó UART khỏe trước ACK không tự chứng minh M2 sẽ đóng batch
trong10ms sau recovery. Capture11ms chứng minh điều kiện latch đã đạt,**chưa
chứng minh vì sao M2 closure chưa retire blocked** (dirty cut,gate retry,budget
hoặc bookkeeping). Physical episode3ms khác timer M2; không kết luận detector sai
hoặc lỗi throughput chỉ từ ring còn1byte/parser27. Không có whole intervening
RC history ở first-fault record.

## Communication, timing và Safety

Baseline_02→last snapshot146226ms: REPORT+5795/GRANT completed+6813,
ΔHAL/recovery/overflow/GL physical backlog events0. Final HAL0,recoveries0,
TX BUSY/failure/recovery_failure0,overflow0,high-water29. TIMEBASE/missed0,
HAL maximum Safety5ms,DWT maximum79285cycles≈4.95531ms ở nominal16MHz,
over-max0. DWT limitation/historical V5 Test A FAIL vẫn OPEN/giữ nguyên.

Boot và4 subsequent snapshots đều inhibited1,unarmed,motor_enabled0,permit0,
setpoints0. VM OFF operator-confirmed. Current fault internalreason11 dù
active_faults0 không có nghĩa latch đã clear. Không physical motor/STOP latency
claim; Hand ARM/RUN/directions/STOP/link-loss tests ngoài scope và NOT RUN.

## Root assessment và correction

**Đã xác nhận cho D1:** K0→eligibility→candidate→atomic recovery commit đúng;
blocker sau đó là M2 blocked≥10ms re-latch. Không cần nới ACK80ms hoặc sửa
eligibility chỉ để attempt này đạt. Không thấy TX cancellation/UART recovery
hoặc D2 repeated-BUSY trong episode này; D2 vẫn OPEN.

**Chưa xác nhận:** nguyên nhân closure/blocked không tiến triển sau epoch rotation;
và exact reject/cancel của attempt V5 cũ. D1 instrumentation/phase có thể ảnh
hưởng timing; không nhận xét hai attempts là cùng một causal trace.

Chưa đủ căn cứ chọn patch cụ thể. Correction nếu cần phải ở lifecycle M2 blocked/
clean-cut/atomic closure sau ACK,giữ đúng contract clear/discard/commit. Không
tăng10ms/80ms hoặc reset deadline theo traffic để che blocked. Không sửa firmware
trong task này; startup framing,DWT,D2,MOTOR-STARTUP-01 vẫn OPEN.

## Evidence, Git và đúng một bước tiếp theo

[Session/manifest](evidence/M9_ACK_D1_HARDWARE/session_20261211_01/README.md),
[ACK analysis](evidence/M9_ACK_D1_HARDWARE/session_20261211_01/ACK_analysis.json),
[summary](evidence/M9_ACK_D1_HARDWARE/session_20261211_01/summary.json).
Raw console/CLI/RAM,actual commands,flash/readback,baseline,first-fault/frozen
double reads,anchors và operator confirmation được lưu; không full wire packet
trace hoặc electrical waveform. Live derived app-tick ages có thể wrap do
non-atomic read skew; chỉ dùng frozen edge ages cho eligibility.

209 source inputs/2035 protected artifacts/configs/23 historical profiles nguyên
trạng; original/V2–V5/UART/retest/D1 software manifests PASS. Captures đóng,không
process truy cập board còn chạy. Branch`feature/demo-runtime`,HEAD
`9cb448cf9207a9c22be73265051849882dacc8c2`,index trống;chỉ docs/evidence mới,
không stage/commit/push. D1 hiện vẫn trên STM32; không tự restore/reflash.

**Đúng một bước tiếp theo:** software-only tái hiện/review M2 blocked và atomic
closure trong đoạn144535–144546ms sau ACK thành công. Không thực hiện bước đó
ở hardware task này; dừng tại closeout.
