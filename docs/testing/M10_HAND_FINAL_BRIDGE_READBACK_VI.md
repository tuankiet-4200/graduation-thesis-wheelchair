> **Current:** session04 đã giữ được5vùng PASS, sau đó transport ABORT.
> Không đọc lại từ đầu. Dùng [resume16KiB/session05](M10_HAND_FINAL_BRIDGE_RESUME_VI.md).
> Nội dung đọc toàn bộ dưới đây giữ làm lịch sử.

# Bridge chỉ đọc xác minh → STM32 deployment

## Kết quả session03 được giữ nguyên

Manual BOOT/EN, actual MAC38:3e:51:cb:11:dc và stub đã thành công.
Application816880B/9885f881… ghi100%, built-in hash verification PASS trước
readback bắt đầu15:21:52.418222UTC. Readback38400 lỗi15:22:47.633308UTC tại khoảng
204800byte: expected0x1000, received0x10. Không fullreadback file/PASS, STM32 chưa ghi.
Giữ statusINCOMPLETE/ABORT/actualexit1, tách riêng writeverificationPASS.

Đây là malformed/short transfer frame giữa luồng đọc. Không có payload raw16byte
để xác định nguồn/cause; không coi nó là actual flash mismatch hoặc mất writePASS.
Không dùng mốc25% làm dữ liệu cache. SDK chỉ lưu file sau khi read hoàn chỉnh,
nên không có prefix byte đã xác minh để tái sử dụng từ lần fail.

## Quy trình xác minh mới

- Chỉ BridgeROMmanual ở19200/8N1; MAC thật phải đúng trước RAMstub/read.
- Dùng installed esptool4.13 `cmds.read_flash` cho13vùng không chồng lấn:
  12×65536B +30448B cuối. SDK dùng các packet4096B và transferMD5 của từng operation;
  không tự sửa SLIP hoặc giảm packet size bên trong.
- Cửa sổ64KiB giới hạn độ dài stream dưới lần fail cũ;19200 đã có fullread thành
  công trên Hand. Đây là mitigation có giới hạn, không khẳng định rootcause đã sửa.
- Mỗi vùng chỉ đọc một lần; lưu actual file, hash và byte comparison. Không retry
  hoặc lấy bytes cũ. Ghép đủ816880B rồi so toàn bộ bytes/SHA256.
- Không erase/write Bridge: adapter chặn hàmflash; không dùng Bridgewriteworker.
  Chỉ RAMstub/geometry/read, appreset sau completeidentityPASS.
- Nếu bytes thật sai, lưu `bridge/mismatch_regions.json` và actual regionfile,
  báo address/sector; dừng trướcSTM32, không recoverywrite.
- Nếu read lỗi/short thì ABORT ngay, không khẳng định flash sai khi chưa đủ bytes.
- Sau Bridge fullidentityPASS mới chạy existing STM32 appwrite/verify/fullreadback.
  Hand chỉ dùng retained sector receipt và file đã lưu, không HandUSB/reset/readback.

25s/1200s là bootloader transfer/Bridgephase limits, STM32 giữ600s như tool hiện có.
Runtime safety deadlines/firmware/artifacts không đổi. Không build hoặc erase-all.

## Một command, VM vẫn rời

Đóng Voice/serial/debugger, cutoff OFF, giữ Hand nguyên trạng. Chỉ chạm nút Bridge
khi launcher hiện ACTION sau khi mở port. Bridge USB by-path 0:2; không dựa vào ttyUSB numbering.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/continue_bridge_readback.py
```

1. Nhập **READ BRIDGE THEN STM32 VM OFF**.
2. Chờ ACTION. Giữ **BOOT Bridge**, nhấn/thả **EN Bridge** một lần.
3. Đợi khoảng 1 giây sau khi thả EN, thả BOOT, rồi Enter khi cả hai nút đã thả.
4. Không bấm nút nữa khi đọc. Cần 13 region PASS và **Bridge full816880-byte identity PASS**,
   SHA256 `9885f88142926d362188123d69a996db16786d651da1ef976a00ef0eb688efb7`.
5. Chỉ sau đó tool mới tiếp tục STM32: uniqueST-LinkSN37FF71064E57343643E71443/MCU_UID,
   image39316B/SHA98503027… verify/fullreadback. Cuối **THREE_APPLICATION_IDENTITIES_PASS**.

Bridge đọc khoảng 8–10 phút, rồi STM32. Lỗi bất kỳ: dừng, giữ VM rời; không retry,
rollback hoặc write Bridge. Không rút/cắm/reset Hand. Không chạy continuation03 cũ.
Session mới:
`docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_final_readback_continue_20261221_04/`.
Chỉ tạo khi operator thực thi; existingfolder bị chặn trước IO.

## Sau ba identity PASS

Dùng existing VM-OFF calibration/persistence plan trong
[runbook](M10_HAND_FINAL_CONTINUATION_VI.md), với đúng session04 ở trên.
Các command `idle`/`listen` vẫn dùng `tools/deploy_m10_hand_final.py`; thay
`--session` sang `hand_final_readback_continue_20261221_04`.
Không START trong VM-OFF, powered verification cần approval riêng.

## Offline verification

7focused tests PASS: exact13region/fullapp và STMhandoff; readerror/short stop;
actualmismatch regionreport/noSTM; wrongMAC trướcstub/read; readonlyflash forbidden;
existing manual adapter19200/no-reset; plan/invalidattestation trướcIO.
Fakehardware only, chưa có physical identity PASS mới hay hardware execution bởi Codex.
