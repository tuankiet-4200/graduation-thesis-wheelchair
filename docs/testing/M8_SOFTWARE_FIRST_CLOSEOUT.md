# M8 Software First Closeout

10/12/2026 · **M8 Software-First Checkpoint — CODE WRITTEN / HOST TESTED**.
Operator chấp nhận phạm vi offline; đây không phải M8 hoàn thành, STM32 build
verified, Hardware PASS hoặc Safety/Motion integration PASS.

## Phạm vi đã triển khai

- [Sensor Measurement Core](../../firmware/stm32_controller/SensorMeasurement/Inc/sensor_measurement.h):
  C thuần, validation/freshness, last-good tách lỗi đọc, duplicate/out-of-order,
  uint32 timestamp/sequence wrap và timeout cấu hình bắt buộc; host mock/tests.
- [Obstacle Monitor Core](../../firmware/stm32_controller/ObstacleMonitor/Inc/obstacle_monitor.h)
  theo [Contract Revision 2.2](../design/M8_OBSTACLE_MONITOR_CONTRACT_REVISION_2_2.md):
  hai sensor contexts qua public sm_* API; CLEAR/BLOCKED/UNKNOWN/SENSOR_FAULT,
  hysteresis/count, periodic aging, recovery barriers, service-gap/continuity
  restriction, explicit stream reset, directional inhibition và pivot coverage.
  STOP duy trì qua recovery; ACK gắn lifecycle/STOP/evaluation/time và proof
  off/revoke/stationary, không cấp authorization hoặc tự resume.

Không sửa Safety/Motion, không provider/queue production, HAL/I2C, GPIO/XSHUT,
VL53L0X driver hoặc STM32 adapter. Hai core chưa nằm trong bất kỳ23 profile nào.

## Host verification và evidence

| Suite | Nhóm hoặc case | Checks mỗi mode | Normal | ASan + UBSan |
|---|---:|---:|---|---|
| Sensor Measurement | 14 | 539 | PASS | PASS |
| Obstacle Monitor | 22 | 639 | PASS | PASS |
| Motion Monitor regression | 16 | 2600 | PASS | PASS |
| Control regression | 25 | 22132 | PASS | PASS |

Các command trong evidence Obstacle Monitor exit0; isolation23 profiles và
whitespace PASS, không sanitizer errors. Mọi fixture distance/timing/coverage là
synthetic. No automatic resume chỉ được kiểm ở monitor output contract; chưa
chứng minh end-to-end qua Safety/Motion owner hoặc cơ khí.

- [Sensor Measurement verification gốc](evidence/M8_SENSOR_MEASUREMENT_CORE/verification.json)
  được copy nguyên byte từ `tests/sensor_measurement/build/verification.json`:
  SHA-256 `02715ad5ebad659098cc7a5626f7eedcb606ff84a2b9905f6e6a35a97885bfff`.
  Giữ compiler/command/output/provenance, không tạo lại historical evidence.
- [Obstacle Monitor verification](evidence/M8_OBSTACLE_MONITOR_CORE/verification.json):
  SHA-256 `372606c407f4f418459245e77751b97d6add9b78b445ed46ed2c24bb6f2b5439`.
- [Closeout integrity record](evidence/M8_SOFTWARE_FIRST_CLOSEOUT/verification.json)
  ghi hash đối chiếu hiện tại, preservation và phân loại archive/metadata; đây
  là kiểm tra tài liệu/hash, không phải một lần chạy host tests mới.
- [Sensor tests](../../tests/sensor_measurement/README.md) và
  [Obstacle tests/reproduction commands](../../tests/obstacle_monitor/README.md).

Tại closeout, tất cả source/configuration hashes của hai verification records
vẫn khớp. Không có thay đổi ảnh hưởng verification; không chạy lại test, historical
reproduction scripts hoặc build23 profiles. Evidence ghi HEAD c1a8396 là provenance
của lần test trước commit, không bị sửa thành HEAD closeout.

## Bảo toàn lịch sử và checkpoint

174 legacy M7.3 files được commit riêng tại
`3396483d6f42746c70f1f3d2392c26b479d8166d`
(`Preserve M7.3 historical verification and evidence archives`):

- M7.3B/C:56 file —54 host/Cortex-M4F text logs, preservation manifest và
  scoped whitespace attributes.
- M7.3D:118 file —92 host/build/workspace logs,12 approved pre-D configuration/
  checker/document snapshots,6 historical reproduction scripts,7 JSON records
  và scoped whitespace attributes.
- Cả174 file khớp inventory/hash trước đó;54 BC log manifest entries và136 D
  archive manifest entries khớp. Không tái tạo hoặc bỏ các log thất bại/scanner
  exceptions. Không có binary/cache hoặc file trên2MiB; pattern scan không tìm
  thấy secret theo các mẫu đã kiểm tra.
- Decoded logic/powered records và wire fixtures của M7.3D là **fake-HAL host
  fixtures**, không phải hardware measurements. Hardware evidence M7.3E/F và
  M7.4 giữ nguyên; không nhập archive vào checkpoint M7.4 đã đóng.

IDE `language.settings.xml` chỉ thêm sáu cấu hình scanner provider tự sinh,
không có language entry/path tùy chỉnh; các cấu hình cũ không đổi. Theo quyền
operator, backup nguyên byte trong ignored
`tests/obstacle_monitor/build/closeout_language.settings.xml`, rồi restore đúng
file đó về HEAD. Backup13935 bytes, SHA-256
`3197efdc687714d71dea9ebdc27a49778e54d1fab78b34e3eaa9bb3fee23a0e8`.
Không restore file khác; không xóa/move archive hoặc clean/stash.

M8 local commit dùng message
`M8 software-first checkpoint - sensor measurement and obstacle monitoring cores`.
Source/tests/contract/evidence đã có giữ nguyên byte; cập nhật có chủ đích chỉ
status/roadmap/BOM và thêm closeout/evidence lâu dài. Không push remote.

## Các phần còn lại và ưu tiên tiếp theo

Giữ milestone gốc: **M8.1 hardware/interface/pin audit; M8.2 real distance
acquisition; M8.3 obstacle/freshness/fault monitoring; M8.4 STM32 integration**.
Software-first là chuẩn bị offline cho các mốc này, không đổi tên/đánh số.

Hai Stem A-Z GY-530 VL53L0X đã nhận; chưa có mỏ hàn, header chưa hàn, chưa cấp
nguồn hoặc thử I2C. Khi có dụng cụ và hoàn tất nhánh HAND, quay lại audit rail,
pull-ups/XSHUT/pin loading, single/dual acquisition, timestamp/status thực tế,
timeout/recovery, FoV/ngưỡng/quãng dừng và tích hợp owner theo gate đã review.
Chưa có giá trị vận hành được hardware validation cho threshold/timing/count/
coverage. Token qua owner restart và synchronization provider còn cần chốt khi
tích hợp; monitor không tự xác nhận stationary hoặc điện áp.

Tạm hoãn sensor hardware để ưu tiên **M9 HAND/Bridge/STM32 với VM physically
disconnected**. M9 còn phải xác minh full authorization, STOP/recovery và owner
integration; closeout này không triển khai M9. Không giả lập sensor CLEAR để cấp
quyền motor thật khi chưa có dữ liệu sensor thực.

**MOTOR-STARTUP-01 OPEN:** cap200‰, startup timeout440ms, Kp4/Ki10; không Startup
Boost, không ground/full powered integration. Không flash/reset, ST-LINK access,
sensor power hoặc motor operation trong closeout này.
