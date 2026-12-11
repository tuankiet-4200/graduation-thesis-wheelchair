# B1 ICR LINK_FAULT — software resolution, 11/12/2026

**IMPLEMENTED / HOST TESTED / BUILT; NOT FLASHED / NOT HARDWARE RETESTED.**
Một bug fault giả được tái hiện và sửa. **Nguyên nhân chính xác của episode hardware
cũ vẫn chưa được xác nhận** vì Bridge không lưu reason/counters trong evidence đó.
Không tuyên bố B1 hardware đã PASS. Software phase dừng tại closeout này.

A. Generation path: Bridge `app_icr.c` gọi `icr_bridge_fault()`, latch fault,
xóa pending command, đặt sticky LINK_FAULT. Khi UART idle, forwarder gửi frame
v2 type5/source BRIDGE2. STM32 `icr_receive()` nhận frame độc lập session/seq,
`icr_fault(ICR_TRANSPORT)` thu hồi authority và đổi session. Đây không là Grant.

| First-fault reason trong bản sửa | Điều kiện nguồn tạo LINK_FAULT |
|---|---|
|1 EVENT_QUEUE|UART event queue depth>=32, có thể mất event|
|2 UART_EVENT|Event khác UART_DATA: FIFO/buffer full, break, parity/frame, unexpected event|
|3 RX_QUERY|`uart_get_buffered_data_len` lỗi|
|4 RX_RESIDENCE|Có data pending, owner service gap>20ms|
|5 RX_READ|`uart_read_bytes` trả âm|
|6 UART_FRAME|COBS/CRC/version/schema/oversize/gap parser reject|
|7 UART_PARTIAL|Partial frame expiry10ms|
|8 RF_SCHEMA|Allowlisted Hand raw packet decode/schema/CRC thất bại|
|9 RF_LINK|`rl_healthy()` false: callback timeout50ms, FIFO/event loss, malformed length latch, unexpected/duplicate callback, wrong owner/ticket, send API error, ticket exhaustion|
|10 UART_TX|Frame encode hoặc whole-frame nonblocking UART push không hoàn tất|

Session mismatch, duplicate/out-of-order hoặc queued Hand message quá20ms chỉ bị
reject, không tự gọi LINK_FAULT. Bridge STATUS silence200ms làm không forwarding
cached movement; không tự tạo Hand sequence hay refresh freshness. STM32 timeout
thật là `ICR_LINK_TIMEOUT=1`, khác `ICR_TRANSPORT=2` khi nhận LINK_FAULT. MAC send
failure callback riêng chỉ tăng counter theo policy có sẵn; không chứng minh
STM32 đã nhận/thực thi, và không được dùng thay freshness của Hand.

B. Root cause và certainty:

| Kết luận | Bằng chứng / mức chắc chắn |
|---|---|
|Có bug ICR false timeout ở RF callback consumption|**CONFIRMED SOFTWARE.** Actual `espnow_link.c` cũ: TX start0, callback49ms đã có trong FIFO và đúng ticket, owner poll50ms; `rl_poll()` gọi `rl_tx_poll()` trước dequeue, latch timeout và Bridge fault. Baseline test exit1 được giữ nguyên|
|Bản sửa không fault trong trường hợp đó|**HOST TESTED.** Same fixture, healthy1/Bridge fault0; ownership chưa idle tới khi queued ticket được consume. Wrap case cũng PASS|
|Timeout thật vẫn hoạt động|**HOST TESTED.** Không callback hoặc callback tới đúng50ms vẫn fault; queue loss, duplicate/wrong ticket vẫn fault; source freshness/timeout không đổi|
|Episode hardware cũ có đúng bug trên không|**UNCONFIRMED.** Latest frame5/source2 chứng minh path Bridge LINK_FAULT đã đi qua; thiếu first-fault site và RF callback/ticket/deadline snapshot nên không chọn được giữa UART/parser/RF branches|

Không lấy test clock synthetic làm measurement của board. Không suy luận
“STM32 UART errors không tăng” thành “Bridge UART/RF không có lỗi”: hai endpoint
khác nhau. RX trên STM32 dừng sau LINK_FAULT phù hợp Bridge đã latch và ngừng
forwarding, không phân biệt được nhánh first cause.

C. K0/session:

- Startup: STM32 ghi35 UART notifications và có TRANSPORT latch; `repair()` thực
  sự có path lỗi RX→safe-off. Physical/electrical cause của các notifications
  không được xác định. Source không tự phát Bridge LINK_FAULT chỉ vì STM32 có
  startup latch.
- K0 recovery hợp lệ clear fault, đổi STM32 session một lần. Bridge STATUS mới
  xóa pending/sequence watermark phiên cũ; Hand reset intent/seq/button
  qualification. Old-session packets bị reject; không tạo LINK_FAULT.
- Trong READY với link fresh, K0 press thứ hai bị điều kiện `!r->fault` chặn trước
  clear/revoke. Normal `icr_tick()` vẫn có thể fault vì timeout độc lập với nút;
  không có K0 credit lưu vô hạn. Host đã kiểm cả core và actual GPIO adapter.
- Hardware correction “K0 hai lần” được giữ nguyên: lần hai vẫn READY, recoveries1,
  cùng session. Sau đó còn command updates đến tick169346, khoảng23.5s sau sample
  lần hai. Không có bằng chứng hai lần bấm gây Bridge fault.
- Pending fault cũ từ startup không phù hợp với23s command forwarding sau recovery:
  Bridge fault latch sẽ chặn forwarding ngay và chỉ có FIFO/bounded buffering.
  Đây là hai episode phần mềm khác nhau; chưa đủ chứng cứ loại trừ/chứng minh
  một nguyên nhân vật lý chung ở UART hoặc transport.

D. Correction thực tế:

1. `firmware/esp32_components/espnow_link/espnow_link.c`: **ICR-only** check callback
   metadata đã publish dưới mutex. Nếu callback đúng current ticket/owner và tới
   trước50ms, dùng callback timestamp để đánh giá TX deadline; vẫn giữ TX slot
   tới `rl_event()` kiểm queued event. Genuine missing/late callback, corruption/
   event loss/duplicate/ticket errors vẫn latch. Không tăng50ms, không refresh
   command, beacon, source sample hoặc session; legacy non-ICR path giữ nguyên.
2. `firmware/esp32_bridge/main/app_icr.c`: giữ first-fault reason/detail/time và RF
   snapshot, không ghi đè bởi lỗi hậu quả. Log `FIRST_FAULT` + existing RF
   diagnostics đúng một lần **sau local LINK_FAULT UART TX complete**; nếu TX hỏng,
   chờ200ms safety bound trước log. `notified` không là STM32 application ACK.
   Logging không cấp quyền, không clear latch, không làm chậm notification đầu.
   Đây là observability trong production correction, không profile diagnostic mới.
3. Tests: K0 recovery/session/READY press, actual STM32 input adapter, actual RF
   callback49/50 boundary và actual Bridge entry. Không sửa Hand policy, protocol
   schema, common Safety/core, STM32 runtime, motor/PI/encoder/sensor modules.

STOP priority, no-auto-start/resume, bounded queues, source/session/sequence và
beacon/sample freshness giữ nguyên. Không Work Budget/Atomic Closure/Grant engine.

E. Host results — normal **và ASan/UBSan PASS**:

| Suite | Phạm vi |
|---|---|
|ICR core|11 groups /5637 checks, có startup fault→K0→session sync→K0 khi READY→new press và genuine Hand timeout|
|Actual STM32 adapter, fake HAL|2441 checks, gồm hai physical-button press cycles ở các context recovery và READY; không tự START|
|Actual RF adapter, fake ESP-IDF|11 distinct cases: callback49/owner50 + wrap, real50ms timeout, dropped callback FIFO event, duplicate/wrong ticket, bounded-copy STOP, stable TX traffic|
|Actual Bridge entry, fake SDK|15 cases: stable/session/stale/duplicate +10 generation groups; reason freeze/one-shot logging/safe notification order; TX-broken timeout fallback|
|Legacy Hand/RF preservation|Policy + actual adapter observation OFF/ON normal/sanitized PASS; original per-profile behavior retained; ICR-OFF preprocessed token stream also byte-identical with observation OFF/ON|

Baseline failure/raw command retained at
[baseline reproduction](evidence/B1_ICR/LINK_FAULT_RESOLUTION/software_20261211_01/baseline_reproduction.json).
No unrelated whole historical regression. Sanitizers use existing `detect_leaks=0`
convention for ptraced sandbox; ASan/UBSan both active. All fixtures synthetic.

F. Builds: Hand and Bridge **PASS**, fresh independent directories; same full
sdkconfig SHA256 as initial B1 (no pin/channel/SDK/timing flag changes). ESP-IDF5.4.1,
ESP32, existing peer/channel6/UART2 GPIO17/16 retained. No compiler errors/warnings;
two existing SDK Kconfig `BTDM_CTRL_CONTROLLER_DEBUG_MODE_1 visible if` warnings
per selected build. No flash/reset/device access.

| Selected image | BIN bytes | BIN SHA256 |
|---|---:|---|
|Hand, `hand_myzjuu6d`|769840|`1d150c37f0ac83abdc1280f27601d4e9ea9ba10e0529e944c5125ff057c5ccdc`|
|Bridge, `bridge_axdcs_sb`|757568|`db3da50514819ab9b4bb4bbf390f2f52f2b7fdbcc1e4a7a3ee63f12df827d326`|
|STM32 initial B1 retained, no rebuild|9824|`2632ab35f2b46e12fdf0cfbb2afacdbeaba07b3b6c0acba1bf3c0f22fad9acba`|

Hand ELF `58025790f99f824ad5250be38805ab93cc74602af38b73a302f79b0adf84a8b2`;
Bridge ELF `7e58ab9f43358891783a0260920508aa3d767047cf0b0e8693ccf7130f9f47a0`.
Shared RF dependency changed, so both ESP images need the fix; STM32 dependency
hashes unchanged, therefore no STM32 rebuild. Initial57 B1 artifact entries,
hardware raw files and all historical artifacts remain preserved.

G. Evidence/Git:
[final manifest](evidence/B1_ICR/LINK_FAULT_RESOLUTION/software_20261211_01/final_manifest.json),
`before/after` source snapshots, actual task delta patch, commands/exit codes/log
hashes, baseline failure and all successful build attempts stored separately.
Initial hardware/software/M9 files are hashed against `preservation_before.json`;
PROJECT_STATUS is an intentional live update with its old byte copy retained.
Branch `develop`, HEAD277d4c2808ea805b6dc410d36273b3fb15e14f79, index empty,
no stage/commit/push. Reproduce:

```sh
python3 tools/verify_icr_link_fault.py --host
python3 tools/verify_icr_link_fault.py --build hand
python3 tools/verify_icr_link_fault.py --build bridge
python3 tools/verify_icr_link_fault.py --check
```

H. Short hardware retest plan — **not executed**:
verify hashes; VM physically OFF; use the two corrected ESP images and unchanged
STM32. Open consoles once, settle/calibrate Neutral/released. If startup latch
requires recovery, one K0 press/release then confirm READY/no START. Keep fresh
Neutral for a proposed180s observation covering the old failure (observation
duration, not a new timing threshold), then follow the
existing grouped four-direction/STOP and timeout/reset/reconnect runbook. If fault
recurs, capture the first `FIRST_FAULT reason/detail` and RF diagnostic line plus
STM32 snapshot, then stop; no candidate chain or code edits during the hardware
run. Frame/STOP/replay cases that lack an available injection interface remain
host evidence only.

I. **Exactly one next step:** operator/ChatGPT review this software correction
before authorizing a separate VM-OFF retest. Stop software phase here. B1 hardware
acceptance remains FAIL pending retest; no B2/B3/B4. MOTOR-STARTUP-01 OPEN and
motor/PI/encoder parameters unchanged.
