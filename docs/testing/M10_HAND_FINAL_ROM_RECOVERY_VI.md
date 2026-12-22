> **Current:** ROM fullwrite cũng ABORT. Không chạy lại các command cũ.
> [Read-first partial sector recovery](M10_HAND_FINAL_SECTOR_RECOVERY_VI.md)
> đã chuẩn bị, chờ approval; VM vẫn rời, Bridge/STM chưa deploy. Nội dung dưới là lịch sử.

# Hand recovery: ROM không nén, chờ operator approval

Chỉ preparation/offline PASS, **chưa chạy hardware**. Dùng cáp hiện có; không mua
thiết bị, không tháo controller, không rebuild hay sửa firmware.

## Kết luận từ hai lần lỗi

| Attempt | Diễn biến | Giới hạn bằng chứng |
|---|---|---|
| hand_final_deploy_20261221_01 |38400, ROM/stub OK; host nhận header SLIP0xFF tại9%|Stream response không hợp lệ; chưa biết nguyên nhân vật lý|
| hand_final_recover_20261221_01 |19200, ROM/stub OK; stub trả C100 sau compressed seq11, progress38%|Có phản hồi checksum lỗi; không phải MD5/readback mismatch, không đủ kết luận decompressor hỏng|

Ảnh nguồn vẫn780592B/SHA25656f487f3…; cả hai statusINCOMPLETE, actual_exit1,
không write-verification/fullreadback PASS. Hand application không coi bootable.
Scope chỉ0x10000–0xCEFFF; bootloader/partition/NVS không được yêu cầu ghi.
Bridge/STM32 chưa được program. Cả22file của hai attempt được inventory/hash;
không sửa ABORT/log/marker nào.

**Transport:** C100 là nhãn `Bad data checksum` trong esptool4.13, khác C700
`Inflate error`. Điểm lỗi đã chứng minh nằm ở trao đổi bootloader khi ghi, chưa
phân biệt đườngUSB-UART/cáp/nguồn với writer/stub. Receipt kiểm ownership fuser=1
và serial exclusive; không có bằng chứng process cạnh tranh tại preflight, nhưng
không phải audit ownership liên tục. Không có kernel USB log/nguồn đo trong capture;
không chứng minh hoặc loại trừ transient disconnect/reset/brownout. C100 là valid
stub response ở thời điểm đó, không phải receipt báo thiết bị biến mất. Ứng dụng
chưa chạy nên không quy lỗi cho logic HAND.

## Vì sao đổi method, không hạ baud tiếp

Installed ESP32 ROM hỗ trợ `--no-stub write_flash --no-compress`: write block mặc
định1024B thay vì stub16384B; `flash_begin/flash_block` và ROM `flash_md5sum`.
Giữ19200/8N1/no flowcontrol, một ROM connection, write/block attempts1; không9600,
không đổi tần số/chế độflash, không force hay bypass security checks.
SPI attach theo đúng eFuse pad configuration như installedCLI; chỉ đọc pad config,
không ghi eFuse/NVS. Actual MAC +ESP32 magic +image/chip revision phải hợp trước ghi.

Supported `cmds.write_flash` xử lý padding/erase/verify, không custom chunk protocol.
763block1KiB, padded end0xCEBFF nằm trong erase sector cuối0xCEFFF; image identity
chỉ780592byte tới0xCE92F. Không mở rộng sang boot/partition/NVS.
Ghi phải nhận đúng MD5, không chấp nhận SDK skip vì NotImplementedInROMError.
Sau đó mới upload RAMstub **chỉ cho full read_flash** cùng connection, không reset
giữa chừng. ROM write routine giữ bootloader; không flash_finish/run trước identity.
Readback byte-for-byte/SHA PASS rồi mới resetapplication. Không retry/reconnect.

Method này loại compressed/stub-write path và giảm payload mỗi packet; không hứa
sẽ sửa lỗi cáp/nguồn nếu đó là nguyên nhân. 25s transfer timeout và1500s board budget
chỉ cho bootloader; runtime/control safety deadlines không thay.

## Thao tác vật lý ngắn, trước lượt đã được duyệt

1. VM rút/cutoff OFF; Hand thả/yên; đóng Voice và mọi serial/debugger.
2. Bạn đã reseat cáp: không bắt buộc lặp lại. Dùng cáp hiện có, giữ đầu cắm chắc,
   tránh chạm/căng cáp trong lúc ghi. Ưu tiên cổng laptop trực tiếp đang dùng.
3. Nếu chủ động chuyển sang cổng laptop trực tiếp khác trước lượt này: xác định lại
   `/dev/serial/by-path/...` của Hand và thêm `--port <by-path-mới>` vào command dưới.
   Không đoán ttyUSB0/1. Không chọn Bridge0:2; launcher kiểm ownership và MAC trước
   SPI/write, không tự dò nhiều thiết bị hay thử lại nhiều cổng.

## Một command, chỉ chạy sau phê duyệt

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/recover_hand_rom.py recover
```

Mặc định Hand by-path0:4/MAC38:18:2b:2e:e9:d4. Nhập **ROM HAND VM OFF**.
Dự kiến15–22phút, bounded25phút; không interrupt chỉ vì chậm. Phải thấy
`Hash of data verified.` và cuối **HAND ROM APPLICATION IDENTITY PASS** sau
full780592B readback SHA256:
`56f487f3eaeb4a6e5269da16d2c342df7d044b6436c6b5736c6bf59751ba7666`.

Evidence mới: `docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_final_rom_recover_20261221_01/`.
Giữ actual exits/log/settings, ROMMD5 receipt, toànreadback. Không phát MODE/ARM/START.
Lỗi đầu tiên: dừng, giữVMrời, không rút/cắm/thửlại tự động, không rollback.
Sau PASS cần review receipt mới để chuẩn bị Bridge/STM32 tiếp; command này **không**
deploy hai board đó. Không dùng continuation mặc định đang trỏ recovery cũ đã ABORT.

## Offline verification

7focused mock tests dùng **chính installed write_flash/read_flash routines** trên
fakeROM/fakeUSB, không chỉ mock hàmwrite. Đúng763block, không compressed/stub-write,
ROMMD5 trước stub-read, fullbytes/SHA trước appreset; test missingMD5, checksum,
wrongMAC/chip/busyport, wrongreadback, consumedfolder và exact no-retry blockloop.
Source/API compatibility là software proof, không thay actual hardware identity.
Tất cả checkpoint/rollback archives giữ nguyên; không commit/push trong task này.
