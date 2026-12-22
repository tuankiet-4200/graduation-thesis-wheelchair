> **Current:** ROM fullwrite cũng ABORT. Không chạy lại các command cũ.
> [Read-first partial sector recovery](M10_HAND_FINAL_SECTOR_RECOVERY_VI.md)
> đã chuẩn bị, chờ approval; VM vẫn rời, Bridge/STM chưa deploy. Nội dung dưới là lịch sử.

> **Superseded:** recovery19200 compressed cũng đã ABORT, Handapp vẫn INCOMPLETE.
> Không chạy lại command cũ hay Bridge/STM continuation. Dùng
> [ROM không nén recovery mới, chờ duyệt](M10_HAND_FINAL_ROM_RECOVERY_VI.md).
> Giữ nguyên các bước lịch sử dưới đây, chưa phải quyền thực thi lại.

# Hand final: recovery application riêng, chờ duyệt operator

Không hardware execution/build/firmware change bởi Codex. VM rút vật lý xuyên suốt.
Giữ nguyên ABORT `hand_final_deploy_20261221_01`; không chạy lại combined command cũ.

## Evidence đã xác định

- MAC Hand `38:18:2b:2e:e9:d4` đúng, by-path USB `0:4` đúng, port không bị chiếm.
  Receipt thực tế resolve `/dev/ttyUSB1`; không dựa vào numbering này khi recovery.
- ROM connect 13:41:45.609924 UTC; MAC receipt 13:41:46.201244; APP_WRITE_ONCE
  13:41:47.259361; ABORT 13:42:00.469096 ngày21December2026; actual_exit1.
- Phạm vi yêu cầu erase/write chỉ application: erase sector `0x10000–0xCEFFF`,
  image `0x10000–0xCE92F`, 780592bytes. Progress cuối ghi `0x25225 (9%)` là địa chỉ
  progress của compressed transfer, **không** là readback/proof số byte đã đúng.
  Không biết chính xác prefix đã ghi; application hiện INCOMPLETE/không coi bootable.
- Bootloader/partition/NVS ngoài footprint; không có erase-all hoặc write những
  vùng này. Chưa có readback sau lỗi để khẳng định byte identity vật lý của chúng.
- Bridge/STM32 chỉ USB preflight, không write.once, không ROM/SWD/programming.
  Các application cũ của hai board chưa bị task này sửa.
- Baud: constructor serial và ROM là38400; stub dùng nguyên descriptor, không có
  change_baud. Receipt ngay trước write xác nhận38400/8N1/no flowcontrol.
  write_flash/read_flash không đổi baud. Write fail ở nhận SLIP response `0xFF`;
  chưa write MD5 PASS, chưa readback, chưa yêu cầu app reset sau identity PASS.
  Readback chỉ **được cấu hình**38400, chưa xảy ra nên không có đo baud thực tế pha đó.
- Chưa chứng minh noise, nguồn, USB cable, reset hay firmware là nguyên nhân.
  Hạ baud là mitigation truyền tải có kiểm chứng readback, không claim root-cause fix.

## Một command Hand-only, chỉ sau operator approval

VM rời/cutoffOFF; Hand thả/yên. Giữ wiring/nguồn logic hiện tại, đóng Voice/serial/
debugger. Truy USB tới đúng Hand0:4; không đổi sang board khác hoặc cấp thêm nguồn.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/recover_hand_final.py recover-hand
```

Nhập **RECOVER HAND VM OFF**. Fresh ROM connection/reset, MAC trước stub/write.
19200 baud **ROM/stub/write/readback**, 8N1, một connect/write/fullread; không nối
lại stub cũ. Giữ supported esptool4.13 compressed write +built-in MD5 verify và
supported full read_flash; không custom chunking/erase-all/automatic retry.
Bootloader-only timeout25s cho frame16KiB (8.54s trước SLIP, worst≈17.1s), board
budget1200s. Firmware/control safety deadlines không thay. Dự kiến khoảng12–18phút,
không interrupt chỉ vì chạy chậm. Nếu lỗi thì dừng/bảo toàn, không tự chạy lại.

Chỉ PASS sau write verification +full **780592byte** readback byte-for-byte/SHA:
`56f487f3eaeb4a6e5269da16d2c342df7d044b6436c6b5736c6bf59751ba7666`.
Sau đó mới request application reset; chỉ identity PASS, chưa functional PASS.
Evidence riêng: `docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_final_recover_20261221_01/`.
ROM/stub/write/readback settings được ghi riêng để xác nhận baud thực tế.

## Chỉ sau Hand identity PASS: Bridge → STM32, không nạp Hand lại

Giữ VM rời/cutoffOFF, đóng serial/debugger. Helper kiểm nguyên failed evidence,
Hand recovery provenance, full retained readback và hash trước khi IO hai board.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/recover_hand_final.py continue
```

Nhập **CONTINUE BRIDGE STM32 VM OFF**. Bridge giữ38400/8N1, MAC0:2 đã pin,
app816880/full readback; STM32 pin ST-Link+MCU UID, program/verify và full39316readback.
Không IO hay reflash/readback Hand; giữ/copy receipt+readback đã có kèm nguồn gốc,
không bịa Hand execution marker. Mỗi board600s budget cũ. Dừng lỗi đầu tiên.
Cuối cần **THREE_APPLICATION_IDENTITIES_PASS** với Hand nguồn recovery riêng.
Evidence: `docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_final_continue_20261221_01/`.

## VM-OFF sau3identity: dùng session continuation

Quy trình calibration/NVS/TripleClick còn nguyên trong
[runbook](M10_HAND_FINAL_HW_RUNBOOK_VI.md), nhưng dùng đúng session mới:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/deploy_m10_hand_final.py idle --session docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_final_continue_20261221_01
```

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/deploy_m10_hand_final.py listen --session docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_final_continue_20261221_01
```

Không START/ARM/mode command tự động. Powered còn chờ reviewVMOFF+approval riêng.
Rollback cũ giữ nguyên, không tự rollback hay ghi board khác sau lỗi. Không push.
