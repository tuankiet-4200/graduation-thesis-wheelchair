# Hand — một continuation ClassicReset/ROM115200 → bulk19200

22/12/2026. Hai sessions `hand_recalibration_20261222_01` và `_02` giữ nguyên16files,
ABORT/exit1; đều dừng ở `READ_FIRST_ROM_MAC`, no erase/write/read/stub. Candidate
783168/SHA `3e8efccb416ac3da8e8026c6e5e3bb1d74bcc0ec48e949b843bdb2e8b0301ac9`
và application/NVS hiện có không thay bởi hai lần đó. Không rebuild hoặc Bridge/STM IO.

## Source finding và mức độ chắc chắn

Installed esptool4.13 Linux `default_reset` tạo sequence UnixTightReset,
UnixTightReset(extra delay), ClassicReset, ClassicReset(extra delay). Với
`attempts=1`, cả hai lần vừa rồi chỉ dùng entry đầu. Không suy đã thử ClassicReset.
Successful Hand sector recovery trước dùng cùng default19200 và đã full readback
PASS; nó chứng minh bulk strategy từng hoạt động, không đảm bảo ROM sync hiện tại.

Byte0x20 tự nó không phân biệt wrong boot/baud, stale app output hay corruption.
Không có boot log readable/USB trace/ownership liên tục trong hai failed datasets.
Không khẳng định cáp hoặc firmware lỗi; không giảm baud tiếp hay retry default cũ.

ESP32ROM có supported `change_baud` riêng: lấy ROM crystal calibration, tính target
UART baud corrected, gửi ESP_CHANGE_BAUDRATE rồi đổi host baud. Chỉ đổi termios host
sẽ không đủ; adapter mới gọi chính hàm này. `[ROM change_baud source]` và reset
source đã lưu cùng SHA trong [preparation](evidence/M10_HAND_RECAL/rom115200_preparation_20261222_03/installed_reset_review.txt).

## Thay đổi duy nhất ở connector

`tools/continue_hand_recalibration.py` thay backend kết nối của **nguyên helper
sector đã reviewed**, không sửa helper/manifest/history cũ. Một descriptor115200,
8N1/exclusive, DTR/RTS tự động, installed ClassicReset.reset **một lần**, rồi một
connect với bounded SDK sync. Không dùng BOOT/EN, không tự lựa strategy thứ hai,
không wrapper auto reopen retry. Không cần power-cycle thêm để thử cùng19200.

1. ROM115200 sync, chip identification; actual MAC phải `38:18:2b:2e:e9:d4`.
2. Supported ESP32 ROM `change_baud(19200)`, verify settings và đọc MAC lại tại19200.
3. Chỉ khi cả hai identity PASS mới return chip cho nguyên sector helper: SPI attach/
   read-only stub, full preservation-span read, operator đồng ý sector list, ROM
   uncompressed4096byte selective write/MD5, full byte/SHA256 readback và NVS/
   boot/partition/tail/guard preservation. Second planned stub→ROM handoff dùng
   cùng connector115200→19200, không phải fallback sau lỗi.

ROM115200_TO19200_IDENTITY_PASS trước transfer là **gate đo trên board**, chưa
được gọi là hardware PASS từ việc source hỗ trợ API. Phương pháp chưa chạy trên
hardware ở preparation này. Hai tham số reset/initial baud đổi cùng lúc để tìm một
connection thực dụng; không giả lượt thành công sẽ cô lập được nguyên nhân cũ.

Trace chỉ phase connect/MAC/baud, tối đa16KiB TX/RX có UTC/monotonic/baud, lưu
`hand/rom_sync_N.jsonl`; `rom_connect_N.json` có source pins, settings, MAC hai rate,
error/status. Bulk transfer không bật trace để tránh overhead/log flood. Boot bytes
read bởi installed loader được giữ trong RX trace; nếu next failure vẫn thiếu
readable boot thì nói rõ limitation, không suy boot mode từ một byte.

## Operator — VM rút, một lệnh

Đóng Voice/UDP và console Hand; giữ cáp/cổng Hand0:4, Hand thả/giữ yên.
Không BOOT/EN, không USB power-cycle thêm, không động tới Bridge/STM32.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/continue_hand_recalibration.py deploy
```

Gõ `HAND RECAL VM OFF`. Cần thấy **`ClassicReset/ROM115200 MAC đúng →19200 MAC đúng`**.
Sau full read-first tool hiện số sector khác; chỉ Enter nếu đồng ý ghi đúng danh
sách đó. Không erase/write trước ROM identity ở cả hai baud. Chờ
`HAND_RECAL_APPLICATION_IDENTITY_PASS`; session mới `_03`. Any failure: giữ VM rời,
dừng, gửi trace/evidence; không tự retry/re-arm/rollback/full rewrite. Firmware/NVS
chỉ được thay trong application sectors sau gate và explicit sector authorization.

Sau PASS, existing VM-OFF observe command trong runbook phải chỉ định
`--session docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_recalibration_20261222_03`;
không dùng default `_01`. Không tự chạy observation trong continuation này.

## Offline checks

4 focused methods: connector với pass/sync failure/wrong MAC/change-baud failure/
post-baud MAC mismatch; exactly one ClassicReset, order MAC115200→command→MAC19200,
close-on-fail, no flash; actual installed ROM baud command packet crystal correction;
plan/history guard before IO; original sector-entrypoint real-backend handoff/receipt.
Sector write/readback algorithm không đổi,8existing operator mocks retained.
Không cần firmware regression/build lại. Raw16files rehashed, actual session03 chưa
được tạo. All software/mock only; no Codex hardware, commit/push.
