# Hand-only recalibration — build PASS, operator deployment/VM-OFF

22/12/2026. Chỉ ESP32 Hand build một lần, jobs1, isolated source snapshot từ dirty
worktree đã software-review; không giả snapshot là commit mới. **BUILT / NOT
DEPLOYED / HARDWARE PENDING.** Bridge/STM32 không sửa/build/flash; Voice application
giữ nguyên. [Software correction và giới hạn](M10_HAND_RECALIBRATION_CORRECTION_VI.md).

## Artifact và rollback

| | App bytes | SHA256 |
|---|---:|---|
|Hand mới|783168|`3e8efccb416ac3da8e8026c6e5e3bb1d74bcc0ec48e949b843bdb2e8b0301ac9`|
|Hand accepted để rollback|780592|`56f487f3eaeb4a6e5269da16d2c342df7d044b6436c6b5736c6bf59751ba7666`|

Image mới: `docs/testing/evidence/M10_HAND_RECAL/build_20261222_01/hand/artifacts/wheelchair_hand_m4_2a.bin`.
[Deployment manifest](evidence/M10_HAND_RECAL/build_20261222_01/deployment_manifest.json),
[usage](evidence/M10_HAND_RECAL/build_20261222_01/usage.json), build verification và
compiled-source hashes giữ riêng. Config values khớp accepted HAND-final; cùng
partition bytes, app0x10000/partition0x100000. Còn265408bytes app partition.
`.dram0.data=16112`, `.dram0.bss=24056`, IRAM vectors+text97250bytes. Static main
frame752/stack3584bytes, MPU task4096; không thay stack và chưa đo high-water/WCET.
Không C compiler errors/warnings; chỉ existing ESP-IDF5.4.1 BT Kconfig visible-if
warning. Không tăng deadline, không thay Backward13°/Neutral12°/gesture timing.

**8 focused operator mock methods PASS**: supported SDK writer với fake ROM/flash,
exact-sector erase packet, neighboring-byte preservation, wrong MAC/transport/
readback failure, no-write case, rollback isolation và assembled Hand RX/RAM observer
closure/new START/cross-phase baseline. [Test receipt](evidence/M10_HAND_RECAL/build_20261222_01/operator_mock_receipt.json).
Đây không phải deployment/hardware PASS;34software runtime tests của correction
trước đó vẫn retained, không lặp firmware regression không cần thiết.

## Vì sao chọn read-first sector method

Các compressed full writes trước fail ở38400/19200; ROM no-compress full write
19200 cũng fail sau81%. Không suy %progress là prefix verified. Lượt Hand sector
recovery đã thành công:155matching giữ nguyên,36sector sửa, full byte/SHA256 PASS.

Adapter `tools/deploy_hand_recalibration.py` dùng lại existing
`recover_hand_rom.Hardware` và esptool4.13 supported writer/read_flash, không sửa
helper/receipts cũ để repin. Helper cũ có one-off history pins không còn phù hợp
candidate mới; không chạy lại nó trực tiếp hoặc đổi pin lịch sử để cho PASS.

- Connect ROM19200/8N1/exclusive; by-path0:4 +actual MAC `38:18:2b:2e:e9:d4` và
  ESP32/image compatibility trước flash access. Không dựa ttyUSB numbering.
- RAM stub chỉ cho đọc đủ span0..0xD1000. So từng4096byte, assemble desired image
  giữ nguyên mọi byte ngoài đúng app. Header/image transformation phải no-op.
- Operator xem số sector khác và Enter cho phép đúng danh sách. Có thể nhiều sector
  khác vì đây là firmware revision mới, không suy từ số dòng code sửa.
- Planned Hand-only stub→ROM reconnect/recheck MAC; không coi đây là retry lỗi.
  ROM ghi mỗi4096byte bằng4block1024, non-compressed, exact-sector erase +ROM MD5.
  Baud19200 giữ tại ROM/stub/write/read; receipt lưu settings từng kết nối/ghi/đọc.
- Final stub full span read phải khớp desired toàn bộ, app byte/SHA256 và prefix/
  bootloader/partition/NVS/PHY/final partial-sector tail/guard đều giữ nguyên. Chỉ
  sau full identity PASS mới reset Hand vào app. Không flash boot/partition image.
- Error: lưu ABORT/actual exit/sector progress, không retry/reset-app/rollback tự
  động. Nếu review cho phép continuation, dùng fresh session, đọc lại actual flash
  và chỉ sửa phần còn khác; không mặc định ghi lại app đã phần lớn verified.

Bootloader logistics budget2400s không phải runtime deadline. Transfer dự kiến có
thể khoảng15–30phút ở19200, tùy số sector và escaping/erase/readback; không rút USB
giữa chừng. Không yêu cầu thiết bị/cáp khác hay tháo mô hình.

## 1. Deployment — VM phải rút/cutoff OFF

Operator tự chạy, không Codex. Đóng Voice/UDP app, mọi Hand serial console/debugger.
Giữ cáp USB Hand cố định, xác định đúng board/by-path. Bridge vẫn cấp STM32 như cũ;
không rút/reset USB Bridge. Giữ Hand thả, không dùng BOOT của board khác.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/deploy_hand_recalibration.py deploy
```

Gõ **`HAND RECAL VM OFF`**, sau read-first xem số sector cần ghi, Enter khi đồng ý.
Chờ **`HAND_RECAL_APPLICATION_IDENTITY_PASS`**; không tiếp bước2 nếu thiếu PASS.
Evidence: `docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_recalibration_20261222_01/`.
Nếu session đã tồn tại/ABORT: dừng review, không đổi tên để thử lại ngay.

## 2. VM-OFF calibration và Triple Click — một terminal

Chỉ sau deployment identity PASS, VM vẫn rút, bánh đứng yên. **PC Voice/UDP phải
đóng TRƯỚC actual mode selection**, không khởi động lại khi calibration. Giữ NVS
hiện có; không erase để lặp no-reference test.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/deploy_hand_recalibration.py observe --seconds 300
```

Enter xác nhận VM rời/cho phép Hand RX+RAM. Tool không gửi UART/mode/ARM/START và
không mở Bridge console. Capture raw Hand/timestamps/settings và central RAM; output-
off/stationary, faults0 và zero **new** START, không đòi cumulative START=0. Không
strict-abort chỉ vì partial startup console line. Quan sát không tự tạo acceptance.

1. Chờ **`OUTPUT-OFF BASELINE PASS`**. Xem `NVS RESTORED`/cal1 và refP/refR cũ trong
   CONTROL_INPUT, ghi lại. Nếu log RESTORED đã nằm trước lúc mở RX thì ref/cal1 có
   thể đọc ở status; không giả một startup line chưa captured là đã có trong log.
2. Hand tại old Neutral/thả. Nếu central đang HAND: Triple Click3short sang VOICE.
   Nếu central đang VOICE sau Hand restart: chuyển sang HAND trước rồi VOICE để
   tạo fresh actual MODE success. Cần matching Hand **`RESULT ... outcome=1 ...
   actual=4 epoch=...`** và central mode VOICE trên observer. QUERY/STATUS, outcome
   REFUSED/UNKNOWN hoặc VOICE cache không cấp replacement admission.
3. Đặt Hand ở orientation khác, ngoài old Neutral nhưng IMU valid/stable; không
   di chuyển trong hold. Hai click ngắn60–400ms/gap60–600ms, press3 giữ hơn3s.
   Cần **`ADMITTED REPLACE_VOICE` → `PREVIEW` → `SUCCESS STORED refP=... refR=...`**.
   Reference mới phải khác đúng ý operator; không sinh mode request trong long hold.
   Nếu REJECT/FAILED: nhả, giữ VM rời, lưu reason/evidence; không blind retry.
4. Thả hoàn toàn, giữ tại Neutral mới để cal1/NEUTRAL. Sau đó3short VOICE→HAND,
   thả và chờ actual1; rồi3short HAND→VOICE, thả và chờ actual4. Cả hai output-off,
   không directional gesture/START. Đây là compatibility check, không chạy motor.
5. Ctrl+C đóng capture trước Hand power-cycle. Exit130/INTENTIONAL_OPERATOR_CLOSURE
   là raw closure, không sửa thành exit0; cần review evidence để ghi functional PASS.

RF không mang live ARM/token/stationary encoder: actual MODE proves stationary+
revocation tại mode admission, fresh epoch continuity về sau; nó không ngăn PC khác
cố ý ARM cùng epoch. Do đó PC đóng +VM rút là điều kiện bắt buộc của workflow,
không tuyên bố đây là universal firmware-enforced calibration lock của mọi producer.

## 3. Hand-only power-cycle và NVS restore

Sau khi RX đã đóng, **rút USB Hand**, chờ5s, đặt ở một góc khác Neutral mới, thả
deadman rồi cắm lại. Không reset/unplug Bridge hay STM32. VM vẫn rút. Chạy lại:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/deploy_hand_recalibration.py observe --seconds 90
```

Enter. Cần NVS RESTORED (nếu captured), cal1, **refP/refR đúng reference mới đã STORED**,
không tự đổi theo orientation lúc boot; về Neutral mới thì NEUTRAL. Tool cũng đối
chiếu central baseline từ phase trước: tick tiến, START counters không tăng,
không new hard/UART/parser/overflow error. Không press/tilt để thử movement khi VM
rời. Ctrl+C kết thúc; gửi deployment path và hai `vmoff_*` evidence paths.

Nếu startup capture không thấy line RESTORED nhưng refP/refR/cal1 ổn định đúng mới,
ghi đúng phạm vi available evidence; không yêu cầu reset thêm chỉ để kiếm log sạch.
Không biến hardware observation hay một build PASS thành xác minh mọi power-loss.

## Abort và rollback

Unexpected START/output/fault/error: giữ/rútVM, thả nút, Ctrl+C khi an toàn, preserve
ABORT. Không automatic retry/rollback; không dùng Voice app để dò state.

Rollback artifact đã giữ cùng format NVS. **Chỉ sau review/approval riêng** khi
rollback thật sự cần thiết (không chạy như bước thường):

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/deploy_hand_recalibration.py rollback
```

Yêu cầu riêng `ROLLBACK HAND VM OFF`, dùng retained780592byte image, cùng read-first
sector/full readback/preservation, session riêng. Không rollback NVS reference, không
đổi Bridge/STM32. Rollback receipt không được dùng để admit new-candidate validation.

Giữ YMRL6R practical VOICE PASS và mọi failure trước; intermittent ACTIVE feedback
silence/startup limits chưa được gọi là resolved. HAND improvement chưa hardware-
closed; obstacle vẫn HOLD. Không powered test mới, commit/push trong task này.
