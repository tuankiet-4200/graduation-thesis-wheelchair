**21December outcome:** actual Bridge recovery full application identity PASS/exit0; do not run recovery again. Continue with [STM32-only + observation](M10_VOICE_DIAG_STM_RESUME_VI.md). Failed original attempt remains ABORT.

# Bridge diagnostic flash lỗi checksum — recovery chờ approval riêng

Đã review offline session `voice_path_diag_once_20261221_01`; **không thực thi
device/flash/reset** trong review/preparation. Không đổi firmware hoặc rebuild.

## Sự kiện và vùng bị ảnh hưởng

- Actual MAC `38:3e:51:cb:11:dc`, USB by-path0:2 → ttyUSB0 trong receipt lần đó;
  không dùng ttyUSB0 như identity cho lần tới. fuser không có owner.
- Actual serial **115200 baud,8N1**, no XON/XOFF/RTSCTS/DSRDTR, timeout3/write10.
  Không có change_baud call trong path này. SPI flash clock40MHz là tham số khác.
- Pinned application816624 bytes được nén518137 bytes; stub16KiB compressed
  packets, `WRITE_FLASH_ATTEMPTS=1`/`WRITE_BLOCK_ATTEMPTS=1`, DIO40m/2MB,
  erase_all=False. Log in3% rồi6%, fail seq1/C100 bad data checksum; chưa MD5
  write verification/full readback, không reset application sau identity PASS.
- **Chỉ application Bridge nhận write request.** Byte image0x10000–0xD75EF;
  sector footprint dự kiến0x10000–0xD7FFF, trong factory partition1MiB.
  Stub xử lý erase/write trong stream, nên log dự kiến không chứng minh toàn
  footprint đã bị xóa. Không suy chính xác bytes đã ghi từ6% hoặc seq1.
  App trước có thể đã bị hỏng, **không được coi là bootable**.
- Bootloader0x1000, partition0x8000, NVS0x9000–0xEFFF và PHY0xF000–0xFFFF
  không nằm trong write/erase footprint. Không có lệnh whole-chip erase.
  Đây là kết luận phạm vi lệnh/source receipts, không phải readback mới các vùng đó.
- STM32 chỉ có USB preflight sysfs/fuser; chưa có CLI program/reset/readback.
  Hand không truy cập/nạp lại. Observation chưa bắt đầu. Root và deployment
  actual_exit1/ABORT vẫn giữ nguyên. Inventory12files được lưu và kiểm SHA.

Earliest proven failure boundary: esptool/stub compressed flash transaction;
không phải VOICE runtime/feedback. Chưa chứng minh nguyên nhân vật lý của checksum
error; không kết luận baud, USB noise, power hoặc flash chip là root cause.

## Recovery nhỏ nhất

Chọn đúng diagnostic app đã duyệt, SHA
`ca8cc976be5391a90c12cce97727f6fbe83d97516ba904e9afbfb7ebc7f6cfe7`;
không cần rollback rồi flash diagnostic lần nữa. Một fresh ROM connection,
MAC trước RAM stub/write; giữ **38400 baud/8N1** suốt ROM/stub/write/readback.
Giữ installed supported compressed-write/read_flash APIs, không custom chunks.

Supported esptool config đặt tool timeout10s: một stub payload16KiB cần~4.27s
ở38400 (worst-case SLIP~8.54s), không giữ mặc định3s không phù hợp với baud này.
serial_write_timeout10s, connect/open/block/write attempts1, tổng budget600s.
**Không thay deadline điều khiển hoặc timing firmware.** Lower baud là mitigation
thận trọng, không có nghĩa nguyên nhân đã được xác định hoặc recovery chắc PASS.

Chỉ ghi application0x10000; không write/erase bootloader, partition, NVS, PHY,
Hand hoặc STM32. Built-in write MD5 phải PASS; sau đó một supported whole-image
readback phải đúng toàn bộ bytes và SHA256. Chỉ lúc đó mới reset Bridge vào app.
Lỗi ở bước nào: giữ ABORT/new evidence, không retry/reconnect/fallback tự động.

## Một lệnh — chỉ chạy SAU khi user duyệt recovery này

VM rời, đóng serial/Voice, giữ USB hiện có; không tháo prototype hoặc thêm thiết
bị đo. Chạy user thường:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/recover_voice_diag_bridge.py
```

Gõ `RECOVER BRIDGE VM OFF` một lần; chờ vài phút, không ngắt giữa write/readback.
Expected `PASS — Bridge identity; STM/observation chưa chạy.` Evidence mới:
`docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_diag_bridge_recover_20261221_01/`.
Không chạy lại combined deployment launcher cũ. Sau recovery cần review receipt,
rồi tiếp tục phần STM32 chưa thực hiện và đúng một observation còn chưa dùng;
không flash Bridge lần nữa chỉ để tạo session sạch.

Nếu recovery lỗi: giữ VM rời, không tự rollback. Chọn bước nhỏ nhất theo lỗi mới;
rollback app cũ đã hash-pin vẫn có sẵn nhưng cũng cần một write/readback và approval
riêng, không giúp tránh lỗi transport nếu transport vẫn lỗi.

## Offline verification

Preparation namespace: `M10_VOICE_PATH_DIAG/bridge_recovery_preparation_20261221_01/`.
8 focused mocks PASS: one write/full identity, wrong MAC, write/read/reset failure,
interruption, no retry before IO,38400/framing checks. Installed esptool4.13.0 config
loader/API check PASS; no devices. Existing failed receipts and candidate/rollback
hashes PASS; no rebuild, push hoặc thay verdict lịch sử.
