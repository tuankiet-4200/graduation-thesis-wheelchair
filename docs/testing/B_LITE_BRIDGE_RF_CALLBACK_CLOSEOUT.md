# Bridge RF callback timeout — targeted correction, 15/12/2026

**Software/122 focused host executions/one Bridge build PASS. Chưa flash hoặc
hardware-validated. Powered HAND vẫn bị chặn.** Không sửa STM32 Option C38092,
Hand771360, common/RF adapter, Voice, logger, protocol hoặc deadline.

## Evidence và cơ chế đã xác nhận

Raw evidence: `hardware/hand_interactive_v2/bridge_trace_stackfix_20261215_01/diagnostic_after_identity_once/`
trong `docs/testing/evidence/B_LITE/`. Đã kiểm checksum FNV của đủ114 words từ
console, đối chiếu JSON export, manifest SHA và file SHA. Đã kiểm1511 file hash,
1508 CLI exit/hash và decode lại502 cặp snapshot88/companion45 từ raw CLI.
Giữ nguyên mọi file/status gốc; tổng hợp tại
[hardware_review.json](evidence/B_LITE/HAND_INTERACTIVE_V2/rf_callback_recovery_20261215_01/hardware_review.json).

- Reason1/detail1 đúng mapping của manifest **đã deploy**: thay đổi RF suspension
  counter, trước khi consume RF events. `submit48329 → return48330 → event48379`:
  API submit thành công trong1ms, callback chưa được consume khi đạt50ms.
- `rf_sends1173/cb_count1172/consumed1172`, không dropped/bad/parser/UART-line
  event; Hand Neutral vừa được admit (`hand_at48375`, flags1, command0, age14).
  Không phải bằng chứng Hand thật sự mất liên lạc tại thời điểm Bridge phát STOP.
- STM32 lưu **Bridge STOP7048697**, rồi proof expiry7048734 =7048574+160,
  sau STOP37ms. RX cuối7048692, chỉ42ms trước expiry. STOP đã retire session;
  RX gần đây không thể hồi sinh proof/session bị retire. Không trừ timestamp
  Bridge với timestamp STM32.
- Toàn capture: soft/resync/STOP mỗi counter+12, session đổi12 lần; START0,
  UART/parse/overflow delta0, không sampled hard fault hoặc output. Max service5ms,
  RX slice5ms/residence3ms. Giữ cải thiện Option C; không có căn cứ chỉnh RX nữa.

Đường gọi chính xác:

1. `app_b_lite.c` chỉ gửi RF **genuine STM32 STATUS** khi idle, chu kỳ40ms;
   gói này chuyển clock/session/beacon sang Hand, không cấp quyền motor.
2. `rl_send_raw()` giữ một ticket/owner/buffer → `esp_now_send()` thành công.
3. `rl_poll()` → `rl_tx_poll()` sau50ms chưa completion: timeout++, suspended.
   `suspensions=timeouts+send_errors`; RX vẫn hoạt động, `rl_idle()` vẫn false.
4. App cũ thấy suspension counter đổi → `safe_stop(BT_RF_SUSPEND,1)` → bỏ pending,
   queue Bridge STOP ưu tiên UART → STM32 retire authority/session. Một callback
   trễ cũng gây STOP dù Hand vẫn có proof ứng dụng hợp lệ.

Đây là cơ chế phần mềm gây ngắt không cần thiết đã xác nhận. **Nguyên nhân vật lý
của callback trễ/mất chưa được xác định**; không kết luận RF interference, reset,
capture hoặc SDK defect. Không yêu cầu thêm first-incident diagnostic.

## Correction nhỏ nhất

Chỉ firmware `firmware/esp32_bridge/main/app_b_lite.c`: hai điểm trước/sau drain
RF events theo dõi **send_errors**, thay vì tổng suspension gồm callback timeout.
API submit error vẫn STOP; lỗi ownership/integrity vẫn LINK_FAULT. Voice-mode
exception, UART/parser recovery và thứ tự STOP giữ nguyên.

Timeout50ms/counters vẫn nguyên. Không clear ticket, gọi lại send, tạo callback,
đổi owner, reset radio hoặc tạo recovery state machine. Callback gốc phải được
consume đúng ticket/owner trước khi TX mới được phép; callback sai/trùng vẫn
hard fault. Thứ tự callback không được suy diễn cho giao dịch mới.

Trong khi STATUS TX treo, vẫn xử lý Hand RX và explicit STOP/release. Chỉ genuine
beacon echoed từ Hand được central kiểm CRC/session/source/seq/sensor age và
admission120ms; accepted proof expiry160ms/RX200ms không đổi. Không refresh proof
từ arrival hoặc arbitrary bytes. Callback mất hẳn sẽ chặn STATUS mới; proof hết
hạn thì STM32 thu hồi quyền. Callback trở lại sau mất quyền không tự re-arm;
phải released Neutral + press mới. Không hứa tự phục hồi radio khi callback không
bao giờ trở lại; không bỏ freshness để giữ chuyển động.

## Focused verification

122 scenario executions, normal + ASan/UBSan (float-cast-overflow ở suite hỗ trợ):

| Nhóm | Số lần | Kết quả |
|---|---:|---|
| Actual Bridge loop + Hand publisher + central core + RF TX owner |20|PASS|
| Actual Bridge/trace loop, có và không Voice |38|PASS|
| Voice native production UART/Monitor/PI path, powered profile |16|PASS|
| Actual RF adapter ownership/callback/error paths |32|PASS|
| Existing Bridge UART recovery/STOP-loss/integrity cases |16|PASS|

Callback trễ80ms và3 lần trễ liên tiếp không tạo Bridge STOP/central soft incident
khi proof vẫn valid. Missing callback: central proof expiry đúng beacon+160,
owner vẫn retained. Source loss, stale session/proof không renew quyền. Release
và explicit STOP vẫn đi qua khi RF suspended. Late callback sau expiry không
START lại; chỉ release/Neutral/press mới tạo START2. API error vẫn Bridge STOP.
Adapter thật kiểm late callback137ms, rollover, duplicate/wrong ticket/owner/peer,
queue loss, MAC failure và API rejection. Voice8 cases normal/sanitized PASS.

[Tests/log hashes](evidence/B_LITE/HAND_INTERACTIVE_V2/rf_callback_recovery_20261215_01/tests.json).
Host fake IO/callback schedules **không phải** đo RF latency, ESP32 WCET, runtime
stack high-water hoặc physical STOP. Không tuyên bố hardware PASS.

## Build, retention và bước operator

Một Bridge ESP-IDF5.4.1 build, jobs1, effective CONFIG giống Stackfix; không C
warning, chỉ warning Bluetooth Kconfig `visible if` cũ. Không build STM32/Hand.

- App **808832 bytes**, SHA256
  `9c2a728344be0b3dd7246548fdec6b24af3685f447f6130573dd67379f3f33df`.
- STM32 **38092**, SHA `1bfef6812cfd4ce18af778609ea82a28e7548d3b69043e16b54783f220e5e647`.
- Hand **771360**, SHA `f1e94cb976588b08188a392d691f50120a624ac1af8d70a4261da920e383b838`.
- [Manifest](evidence/B_LITE/HAND_INTERACTIVE_V2/rf_callback_recovery_20261215_01/final_manifest.json)
  chứa ELF/map/bootloader/partition hashes và exact retained peers; existing
  deployment-validator/provenance checks PASS offline.

Đã kiểm2206 protected source/raw files; chỉ app Bridge thay đổi,34 retained
artifact records khớp SHA. Giữ Bridge806384, failed trace808832, Stackfix808832/ce99,
mọi deployment/recovery FAIL/PASS, Option C, Responsiveness và V1 tag/archive.
Không xóa evidence, không sửa previous manifests, không rollback tự động.

Các file task: app Bridge; test_bridge_app.c/test_bridge_trace.c,
Makefile.bridge_trace và Makefile.rf_callback/test_bridge_rf_freshness.c mới;
evidence namespace mới, closeout/runbook này, PROJECT_STATUS/roadmap/AGENTS.
[Diff firmware chính xác](evidence/B_LITE/HAND_INTERACTIVE_V2/rf_callback_recovery_20261215_01/production_change.diff).

[Operator runbook](B_LITE_BRIDGE_RF_CALLBACK_RETEST_RUNBOOK.md): sau approval riêng,
Bridge-only MAC/flash/full readback VM ngắt vật lý, B actual HAND ACK, A một
released-Neutral120s baseline, C offline gate. Không trace ARM, không first-incident
lần nữa. Chỉ sau baseline PASS/review và approval powered riêng mới một rehearsal
wheels-raised không tải; Neutral/direction recovery/release STOP. Bất kỳ incident
thì dừng/cắt VM/lưu evidence, không mở retry campaign. Voice hardware vẫn deferred
đến khi HAND đủ ổn định; không claim full B2/ground/30s/90° acceptance.
