> **Current:** Handsectorrecovery fullidentity đã PASS. Không nạp/reset/readbackHand
> lại đểtiếptục. Dùng [Bridge/STM continuation +VM-OFF steps](M10_HAND_FINAL_CONTINUATION_VI.md).
> Các cảnhbáo HandINCOMPLETE trướcđó giữlịch sử, đã superseded bởi evidence mới.

# Hand: đọc trước, partial recovery theo sector, chờ approval

Chỉ chuẩn bị/offline PASS. Chưa có readback hardware nên **chưa biết sector nào
thực sự khớp/sai**. Không lấy81% hoặc seq621 làm verified prefix. Không rebuild,
firmware edit, Bridge/STM deployment, automatic retry/rollback hay hardware bởi Codex.

## Receipt lần3 và scope

`hand_final_rom_recover_20261221_01` dùng ROM19200/8N1, chipESP32 magic0xF01D83,
MAC38:18:2b:2e:e9:d4 đúng; seq621 tại0xAB400 thất bại0107/Checksumerror, ABORT
14:19:40.549327UTC, actualexit1. Chưa MD5, chưa application readback, chưa appreset.
ROMflash_begin trước đó yêu cầu erase toàn app-sector range0x10000–0xCEFFF,
nhưng vị trí và phạm vi byte đúng hiện tại chỉ có thể xác lập bằng readback.
Cả3failedsessions/32files có inventory SHA; giữ ABORT/marker/log nguyên trạng.

## Hợp đồng sector và esptool4.13

- Candidateapp0x10000,780592byte, SHA256
  `56f487f3eaeb4a6e5269da16d2c342df7d044b6436c6b5736c6bf59751ba7666`.
- 191sector4KiB, từ0x10000 tới0xCEFFF. Full application byte cuối0xCE92F.
  Sector cuối0xCE000 chứa2352byteapp và1744byte ngoàiimage: giữ **actual1744byte**
  từ initial read, không tự fill0xFF hay viết đè theo giả định.
- Source installedESP32ROM.get_erase_size trả đúngsize, khác ESP8266 workaround;
  SDKflash_begin gửi4096byte/4block1024/đúngoffset cho mỗi file sector. Guard yêu
  cầu chipESP32/ROM/no-stub, erase_size4096, addressaligned và trong app footprint.
- Dùng supported `write_flash --no-stub --no-compress`, từngfile4096B. Không merge
  qua khoảngsector đã khớp, không erase-all;4block1024 không padding ra neighbor.
  Không dùng stubwrite16KiB chofile4KiB vì SDK pad block có thể ghi sangsector khác.
- `_update_image_flash_params` chỉ sửa bootloaderheader tại0x1000 trênESP32;
  mọi payloadở>=0x10000 phải được kiểm byte-for-byte NOP trướcwrite. Không đổi
  flashmode/freq/headerhay bootloader/partition/NVS. ROMMD5 bắt buộc cho mỗisector.
- Official v4 [erase sector behavior](https://docs.espressif.com/projects/esptool/en/release-v4/esp32/esptool/basic-commands.html),
  [header transformation scope](https://docs.espressif.com/projects/esptool/en/release-v4/esp32/esptool/flash-modes.html).

## Một command, sau phê duyệt riêng

VM rút/cutoffOFF, Hand thả/yên, cáp hiện có cố định. Đóng Voice/console/debugger;
không tháo phần cứng hoặc cần cáp mới. Default Handby-path0:4; nếu đã đổi cổngUSB
trực tiếp thì chỉ định đúng `--port <Hand-by-path>`; không đoánttyUSBnumber.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/recover_hand_sectors.py recover
```

1. Nhập **SECTOR HAND VM OFF**. Launcher kiểm by-path/ownership, freshROM/MAC/chip,
   rồi tải stub vàoRAM chỉ để đọc, không sửa flash. ĐọcSDK mộtspan0..0xCFFFF bao
   gồm boot/partition/NVS, application, đuôi cuối và1guardsector0xCF000.
   Partition đãpin: NVS9000..EFFF,PHYF000..FFFF,factory10000..10FFFF.
2. Cần full read đủ0xD0000byte; SDK kiểm digest của transfer. Thiếu/corruptread
   thìdừng trướcghi. Flash erased0xFF đọcđược sẽ được so nhưdata; không bịa bytes
   missing hay mặc định prefix/đuôi đúng. Plan phânsector4096, lưu toàncapture/
   sector_plan và hiện số khớp/sai ngắn gọn. Chưa có matching-count thực tế offline.
3. Nhấn **Enter** để chấp thuận ghi đúngNsector đã so. Inputkhác/EOF/timeout không
   authorize. Nếu cả191sector sai thìdừngreview, không silentfullrewrite. Nếu0sai,
   initialfullread đủidentity, không erase/write hay thêmROMconnection.
4. VớiN>0: đóngdescriptorstub; **một planned ROMconnection mới** đểghi, kiểm lạiMAC/
   chip. Đây là chuyểnphase đọc→ghi, không retry lỗi. Chỉ reset vàoROMdownloader;
   không chủ động reset application trước identity. Dùng19200 suốt, không hạ9600.
   Ghi mỗisector đúngmộtlần, ROMMD5 trướcsector sau; lỗi đầu tiên dừng, giữreceipt.
5. Saughi tảiRAMstub để fullreadspan lầncuối. So **toàn application byte/SHA256**
   và toànbytes khác trongspan với bản trước, gồm mọisector đãkhớp, boot/partition/
   NVS/PHY,1744byteđuôi vàneighborCF000. Bất kỳmismatch nào:ABORT, không appreset.
   Cần cuối **HAND SECTOR APPLICATION IDENTITY PASS** rồi mới reset application.

2fullreads chiếm khoảng15phút ở19200 trước khi cộng thời gian ghiNsector; dự kiến
khoảng16–25phút tùyN, bounded40phút chohostbootloader+operatorgate. Đây không phải
runtime safety deadline. Không interrupt chỉ vì chậm; không di chuyển cáp khi chạy.
Evidence mới: `docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_final_sector_recover_20261221_01/`.
Appreadback được trích đúng780592byte từ SDKspanfile, giữ cảspan gốc và provenance.

Giữ VM rời sauPASS để review trước Bridge/STM continuation. Không chạy lại các
recoveryfullwrite cũ. Không MODE/ARM/START/K0 hoặc poweredverification trong scope.

## Offline proof, không thay hardware identity

10focused testmethods chạy installedSDK write_flash/read_flash trênfakeROM/flash:
noncontiguousdirtyonly, tail1744 khôngpaddingđè, fullneighborpreservation,
shortread/all191dirty/declinedauthorization trướcwrite, checksumfail no nextsector,
finalapp/collateral mismatch no appreset, zerowriteidentity, secondROMMACmismatch,
erase-size overrun rejection và actualROM erasepacket4096/4/1024/offset.
Hardware path chưa thực thi; matching-sector count và physicaltransport reliability
vẫn chưa biết. Không claim partial recovery sửa nguyên nhânchecksum của USB/UART.
