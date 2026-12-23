# M11 Hand resume05 — tái dùng83 vùng từ session04

Session04 ABORT ở read-first, chưa erase/write (`written_sectors=[]`,
`write_may_have_occurred=false`).83 receipt từ0x00000..0x52000 có file4096byte đúng
địa chỉ, hash, span856064, MAC và candidate identity; tổng339968byte. Vùng0x53000
chưa hoàn tất. File tổng before_span.bin chỉ là partial, không phải full-readback PASS.
Lỗi `Read more than expected` cho biết SDK nhận quá số byte được yêu cầu; không có
raw packet trace đủ chứng minh nguyên nhân vật lý hoặc packet dư thuộc loại nào.

Giữ nguyên helper session04 SHA761b7775… để không phá provenance. Wrapper mới
`resume_m11_mode_hand.py` kiểm immutable inventory session04, dùng nguyên cache
validator/sector algorithm/SDK parser. Không nạp/reset/readback lại STM32/Bridge;
reuse full byte/SHA PASS của paired session03 sau kiểm receipt/UID/MAC/hash trên đĩa.

- Fresh Hand ClassicReset ROM115200→19200, MAC/ESP32/image compatibility, stub.
- Tái dùng83 chunk, first fresh read0x53000; không đọc lại chúng trong read-first.
- Mỗi chunk mới4KiB vẫn có SDK digest/size check và durable receipt. Không bỏ qua
  lỗi parser/packet dư và không retry chunk lỗi.
- Sau tối đa64 **fresh completed** chunks (256KiB), nếu còn chunk mới thì đóng Hand
  port và thực hiện một fresh ROM/MAC/SPI/stub connection, rồi tiếp vùng chưa đọc.
  Đây là planned read-only boundary, không phải reset để retry lỗi. Tối đa8 boundary
  reconnects; dự kiến4 cho read-first còn lại và full post-write readback.
- Mutable handle giữ caller trên connection mới, bao gồm final hard_reset; không
  dùng lại closed serial descriptor. Mọi group identity/settings/phase được ghi.
- ROM reconnect không erase/write flash. Chỉ bước sector plan riêng mới ghi các
  sector app khác, sau operator Enter. Bootloader/partition/NVS/tail giữ nguyên.
- Sau ghi, pre-write cache không đại diện bytes mới: vẫn đọc full span và so byte,
  app783824byte/SHA2561d1458abf60489c2f10a4ff8af80596956d0e12fca73214b1bedbd402e2b0585,
  và neighbor preservation. Chỉ reset vào app sau full identity PASS.
- Không coi grouping là root-cause fix. Lỗi bất ngờ vẫn ABORT, không autoretry,
  rollback hoặc program lại STM32/Bridge. Budget Hand2400s và runtime deadlines cũ.

## Một lệnh operator

VM rút vật lý/cutoff OFF. Giữ STM32/Bridge có nguồn, đóng apps/console/debugger.
Hand vẫn đúng cổng USB0:4 và chưa được ghi/erase kể từ session04. Không cần nút Hand
BOOT/EN hoặc thao tác USB/reset thủ công.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/resume_m11_mode_hand.py deploy
```

Enter xác nhận VM/no-intervening-write; chờ `REUSED —83 regions/339968 bytes …
first unread=0x53000`. Chỉ Enter thêm khi có sector plan cần ghi. Các reconnect
Hand-only ở successful boundary do tool thực hiện, không thao tác nút/cáp.
Lỗi thì dừng, giữ logs; không chạy lại cùng session hoặc nạp lại ba board.
Evidence mới `evidence/B_LITE/hardware/m11/mode_release_hand_resume_20261223_05/`.
Sau PASS vẫn VM rời; dùng receipt gộp của continuation để kiểm mode, không thử powered.

Offline4focused tests PASS: actual83cache reused,126missing pre-read regions,
4planned reconnects và full post-write byte/SHA/neighbors; wrong MAC at group
boundary aborts before next read/writes; real installed parser rejects oversized
packet; CLI plan prohibits hardware. No firmware build/hardware execution/push.
