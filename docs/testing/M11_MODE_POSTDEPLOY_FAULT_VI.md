# M11 — giữ FAULT sau deployment, đọc trước recovery

Operator: APK1.4 vừa mở đã báo actual HAND/FAULT; chưa movement/mode request;
deadman đã thả và Hand có nguồn. Yêu cầu VOICE chỉ gây REJECT sau đó. Vì vậy REJECT
không phải sự kiện tạo FAULT. Chưa có live RAM để định danh fault hay thời điểm phát sinh.

Offline đã kiểm full image/byte/SHA receipts: Hand session11, STM32 PWM30 và Bridge
paired03, đúng manifest mode-release. Session11 exit0, không ABORT, bảo toàn neighbor
và có application reset requested sau identity PASS. APK cài theo operator report.
Giữ nguyên mọi ABORT trước đó. Không nạp lại, reset hoặc build để giải thích UI FAULT.

## Predicate và cách xử lý đúng

- App hiện central FAULT và chặn mode khi `fault || safetyBlocked`: đúng guard.
  `handReleased` thiếu là một bit QUERY riêng; không tự giải thích nguyên nhân FAULT.
- Mất Hand freshness thường qua `comm_interrupt` → revoke/soft-stop, không tự thành
  hard fault. `ICR_TRANSPORT=2` có thể từ LINK_FAULT hoặc các lỗi UART/internal thực;
  `ICR_MOTION=4` cần xem backend/Monitor/first cause. Không quy mọi fault sau flash
  cho việc Hand ở bootloader.
- `first_valid` chỉ ghi **downstream B2/Motion/Monitor**, không ghi mọi ICR transport
  fault. `first_valid=0` không phủ định fault2, cũng không cung cấp timestamp fault2.
- Mode witness: `input_seen`, `input_released`, đúng Bridge/epoch, RX<200ms và beacon
  <120ms; không cần Neutral. **K0 khác:** released/source_released/have_rx cùng proof
  motion/recovery, RX≤40ms, beacon≤120ms, UART khỏe và điều kiện backend. Không dùng
  mode witness để thay thế Neutral/recovery proof.
- Bridge đang FAULT thật không phát challenge bình thường. Central FAULT riêng vẫn
  được Bridge gửi challenge output-off và intent0 để Hand có thể tạo released proof;
  không cấp motion authority. Peer reboot được xử lý qua revoke epoch và proof mới.

## Bước ngắn nhất hiện tại — không làm mất first cause

VM **rút vật lý**, cutoff OFF. Giữ cả Hand/Bridge/STM32 có nguồn. Hand ở Neutral đã
lưu, deadman thả; không calibration/Triple/nhấn nút. Giữ APK ở màn hình trạng thái,
không Listening/mode/STOP, không cần đóng rồi mở lại app. Đóng PC Voice/console/debugger.
ST-Link như cũ, không thêm nguồn target.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/read_m11_mode_fault.py
```

Enter một lần. Tối đa25s: kiểm SN/VID/PID/UID, lấy3 paired snapshot/companion bằng
HOTPLUG reader hiện hữu, lưu first snapshot trước kiểm output và các đọc bổ sung.
Chỉ ghi snapshot-request RAM word; không halt/reset/serial/UDP/MODE/ARM/START/STOP/K0.
Không dùng observer idle cũ vì nó có thể abort sớm khi FAULT, bỏ mất dữ liệu cần đọc.

Capture giữ first-fault/monitor/counters, peer/session IDs, RX/proof ages và tiến triển
accepted/rejected. Một published-runtime RAM block bổ sung cho mode-input witness:
offset/size lấy offline từ **đúng ELF của application40188byte** đã được pin; ghi rõ đây
là dữ liệu **non-atomic**, không dùng làm recovery/motion admission proof. Raw Cube
outputs nằm trong cli.jsonl, snapshot/companion có ACK/version/tick correlation.

Cuối lệnh in `SAVED`, fault số thực và đường dẫn `result.json` trong thư mục mới
`evidence/B_LITE/hardware/m11/mode_postdeploy_fault_*`. DONE chỉ là thu dữ liệu xong,
không phải readiness/recovery PASS. Gửi result trước thao tác thay đổi trạng thái.

## Recovery sau khi số liệu được review

Nếu chỉ là latch runtime recoverable, output-off/stationary, binding và released
proof đã trở lại khỏe: dùng **K0/PE4 hiện hữu một lần** trong HAND, giữ VM rời. Không
nhầm K0 với RESET/NRST. Core/backend kiểm điều kiện tại chính thời điểm press, recovery
thất bại không xóa một phần fault/authority. CONFIG/DRIVER/SEQUENCE hoặc EXHAUSTED không
được vượt bằng quy trình K0 này. Sau K0 cần xác nhận recoveries+1, fault0, epoch mới,
START delta0, output vẫn OFF và proof mới; không tự restart. First downstream record
được giữ qua K0. Không cấp powered approval từ việc clear fault.

Nếu proof thiếu/stale hoặc fault tái diễn, chưa bấm lại K0/reset: dùng capture này
để chọn đúng chặng Hand input/RF → Bridge/UART → central acceptance. Chỉ khi có bằng
chứng regression cụ thể mới sửa firmware. Không chạy lại deployment/readback.
