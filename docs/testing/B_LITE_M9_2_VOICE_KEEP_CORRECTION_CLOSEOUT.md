# M9.2 KEEP correction — software closeout,14/12/2026

**Subsequent hardware result:** corrected Bridge MAC/flash/full readback PASS;
asynchronous KEEP cadence demonstrated, sustained powered attempts FAILED/OPEN.
KEEP3 reached STM32, source expiry162ms; second attempt READY expired/no START.
No visible motor rotation reported. [Current evidence/proposal](B_LITE_M9_2_VOICE_KEEP_HARDWARE_REVIEW.md).
Do not repeat old powered runbook. NOT FLASHED below is the historical build-time
state; original manifest/evidence and Host PASS scope are retained unchanged.

**Implemented / Host-tested / Bridge-built PASS. New Bridge NOT FLASHED;
Hardware/integration acceptance PENDING.** Correction chỉ sửa hai file Bridge
`voice_b_lite.c/.h` và hai file PC Voice `udp_transport.py`, `__main__.py`, cùng
host tests/tài liệu. STM32/common/ESP32 Hand source/config và artifact giữ nguyên.
Không hardware access, flash, commit/push; không tune motor A.

[Deployment manifest](evidence/B_LITE/M9_2_VOICE/keep_correction_20261214_01/final_manifest.json),
[test receipt](evidence/B_LITE/M9_2_VOICE/keep_correction_20261214_01/tests.json),
[timing comparison](evidence/B_LITE/M9_2_VOICE/keep_correction_20261214_01/timing_comparison.json),
[Bridge build receipt](evidence/B_LITE/M9_2_VOICE/keep_correction_20261214_01/bridge/verification.json),
[one-trial runbook](B_LITE_M9_2_VOICE_KEEP_RETEST_RUNBOOK.md).

## Trigger và thay đổi

Trial power-save-off trước đây: START2039514→source expiry2039717,203ms;
KEEP2 RTT113,045ms chặn KEEP3 thành khoảng113,138ms. B có quay/+67 encoder counts,
A không có progression FORWARD; A startup vẫn là issue riêng OPEN. Không sửa PI,
Monitor hay động cơ để che communication failure.

Bridge mới cho phép ACTIVE KEEP tham chiếu một trong **4 proof đã thực sự phát**,
gắn với peer/PC UUID/connection/central epoch/active ID. Echo đúng session/beacon
được chọn, không restamp từ STATUS, không mint proof local. Tuổi bảo thủ tính từ
UART send sinh RESULT, không từ thời điểm emission muộn. START vẫn exclusive,
exact-token và không replay; chỉ request PC mới tạo frame nguồn mới.

UART vẫn tuần tự: **1 awaiting +1 queued**, queue≤20ms/RESULT wait<120ms; reply
ring4 và proof history4. Hết capacity/timeout → invalidate + priority STOP, không
xếp backlog vô hạn. Terminal RESULT xóa pending/authority replies trước khi phát
terminal ACK thật. STOP/mode/reset hủy toàn pipeline. Đổi central epoch latch
terminal-only: identity chỉ được đọc retained outcome sau restrictive STOP;
CONTINUING muộn không được cấp lại proof. Không bịa REVOKED từ STATUS. Nếu epoch
retirement cắt terminal query/ACK thì fail-safe timeout/uncertainty, không retry.

PC mới dùng một event loop/socket owner, **KEEP50ms không chờ ACK**, tối đa4
outstanding, timeout150ms/request như cũ. Chỉ dùng token đã nhận, age upper bound
≤120ms từ send time của RPC đã sinh nó. ACK correlate session/request/active/epoch;
ACK cũ/trùng không ghi đè proof/last_response mới hơn. Terminal/uncertainty dừng
pipeline; một ACK muộn không đổi lại ACTIVE. Không catch-up burst, auto OPEN/START,
thread tranh socket hay fabricated clock/proof. Thiếu proof đủ mới vẫn phải STOP.

API cũ `Session`, `UDPClient.keep()`, `UDPSink.heartbeat()` giữ tương thích cho
single-flight/terminal-query caller. Luồng active CLI B_LITE_DEVICE dùng
`UDPSink.service()` → `UDPClient.pump_keep()`; không trộn hai cách khi đang pending.
`--pulse-keeps 18` dừng ngay sau18 lần gửi, hủy outstanding trước STOP; không đợi
ACK18. Explicit confirmation10s/STOP input/EOF/Ctrl+C và source arbitration giữ.
`request_trace` bounded256, ghi send/receive/RTT/proof/cancellation vào RAM, chỉ in
ở ending; không thêm print hay disk write trên từng KEEP.

## Software validation

- **17 native C cases/824 checks**, normal và ASan/UBSan: proof issuance/age/history
  cap, peer/session/active binding, one-awaiting/one-queue, capacity4,20/120/160ms
  boundaries, duplicate/late RESULT, STOP supersession, terminal/epoch cancellation.
  Trước target build:16 cases/789 checks đã PASS; case bổ sung sau build chỉ kiểm
  tra fail-closed terminal-query race, không đổi production code/build lại.
- **16 deterministic PC + production C integration tests** qua virtual network:
  measured RTT111,953/30,633/38,602/113,045/23,591ms, reordering/duplicate/malformed
  reply, stale/unissued token, packet loss,150ms timeout, request exhaustion,
  STOP/Hand STOP/central reboot,18 KEEP→STOP. UART immediate ở fixture này; UART
  wait/queue tested riêng bằng native cases. Không fake authority/physical IO.
- Cùng fixture và production core, synchronous control vẫn source-expire; pipeline
  chạy18 KEEP/STOP với một START, không comm_soft/restart. Interval send lớn nhất
  trong exported fixture:50,633ms mới so với113,045ms cũ. Split uplink/downlink
  trong fixture chỉ là một phân bố phù hợp gaps central101/41/58ms đã đo, không
  phải khẳng định nguồn latency vật lý. ACK4 đến sau ACK5 không làm lùi token.
  Uplink113ms làm request reorder hoặc mất hết proof budget → fail-safe STOP,
  không cam kết tiếp tục motion bất chấp mọi113ms latency.
- **6 PC legacy contract tests** PASS; **68 existing PC regressions** PASS
  (core/confirmation, mock UDP, real-C device profile/CLI pulse).
- Existing Voice/Motion/Monitor/PI: **12 cases/4.280 checks**, normal+sanitizer PASS;
  VM-OFF/powered UART/output gates normal+sanitizer PASS (peripherals fake).
  **35 Bridge recovery cases×normal/sanitizer**, và **14 retained valid Hand wire
  frames** byte-identical PASS. Không lặp hardware acceptance.

Các log development FAIL được giữ nguyên. Lần chạy UDP trong sandbox không mở
được socket; chạy lại đúng regression với loopback127.0.0.1 ngoài network sandbox
đã PASS, không có kết nối hardware. Những lỗi initial host fixture/test expectation
đã sửa trước build, không bị ghi đè thành PASS.

## Build/deployment boundary

Một Bridge target configure/build duy nhất bằng builder hiện có, jobs1, ESP32 /
ESP-IDF5.4.1. App BIN **824.432 byte**, SHA-256:
`c3a0fd29d85a745be060b6e80d749c237d65bdcd3ae7996f6e8573e7f424bfc7`.
Config SHA `ae8b76ed…0628b1` đúng candidate M9.2 trước; pins/radio/UART/SDK values
không đổi. Chỉ warning BT Kconfig visible-if đã biết, không có warning C mới.
Manifest lưu app/ELF/map, bootloader/partition/config/flasher hashes và source PC.

Retain exact STM32 powered BIN35.556 byte SHA
`63774c7000fbd1647ccc30438ce0e9b09f74ca044db13538947bc91cf7c1cdd3`, VM-OFF artifact
và Hand V2 BIN770.784 byte SHA
`de743027cc15e32ae51e738a38a8ddfbed1ac6405e46f2664eb2c43f55e62761`.
Không build lại STM32/Hand, không flash/reset. Proof deadlines120/160/200ms,
queue20ms, sample40ms, Monitor440ms/4s request bound đều giữ nguyên.

Candidate mới chưa nằm trên board. Next chỉ sau quyền triển khai/hardware riêng:
Bridge-only VM-OFF MAC/flash/readback rồi một powered trial theo runbook, chuẩn bị
A=capture, B=persistent console/readiness5s, C=updated CLI trước khi đổi Wi-Fi.
VM-OFF scoped PASS cũ giữ nguyên. Powered Voice, startup A, physical/cross-source
STOP, microphone, full B2/ground/MOTOR-STARTUP-01 chưa được chấp nhận.

## Evidence retention

8.313 raw files, mọi capture/interrupted status và mọi byte cũ được giữ. Console
batch_96qv1plz đã có thêm66 byte trước baseline task này (mtime16:14 UTC, baseline
17:51 UTC), prefix6.883 byte khớp inventory trước. Đó là warning UART_RECOVERY
ngoài trial được review; không gán nguyên nhân firmware hay đổi kết quả trial từ
đó. [Retention receipt](evidence/B_LITE/M9_2_VOICE/keep_correction_20261214_01/retention.json).
