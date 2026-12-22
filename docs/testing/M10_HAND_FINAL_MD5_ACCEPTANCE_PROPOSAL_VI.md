> **Current:** deviceROMMD5 đã MATCH và revisedacceptance được operator duyệt.
> Hand/Bridge accepted, không truy cập lại ESP. STM32 dừng trước UID do CLI không
> tìm thấy ST-LinkSN. Dùng [STM32-only continuation07](M10_HAND_FINAL_STM32_ONLY_VI.md).
> Trạng thái pending/repeatESP trong phần lịch sử không còn là bước hiện tại.

# Đề xuất acceptance Bridge: independent device MD5 + partial exact readback

**Chưa duyệt phương thức mới, chưa có kết quả MD5 hardware mới.** Không tiếp tục
full-readback campaign. Không erase/write Bridge, truy cập Hand, rebuild hay push.

## Bằng chứng giữ nguyên

- Session03: application816880byte ghi hoàn tất, built-in MD5 verification PASS.
- Session04/05: 393216byte được đọc độc lập và so exact bytes với candidate,
  gồm5vùng64KiB và4vùng16KiB. Những file/receipt/provenance đã kiểm lại offline.
- 423664byte chưa có host readback, địa chỉ kế tiếp0x70000. Giữ ABORT do transport;
  không có actual flash mismatch được xác lập, không nâng các session fail thành PASS.
- Candidate cục bộ: SHA256
  `9885f88142926d362188123d69a996db16786d651da1ef976a00ef0eb688efb7`,
  MD5 **7aa443c4158b568cdeb03ef360ccc419**.

## Verification đề xuất

Một fresh manual BridgeROM boot, actualMAC38:3e:51:cb:11:dc,19200/8N1. AttachSPI
theo pad config như installedCLI, chỉ cấu hình driverRAM, không ghi flash/eFuse.
Gọi **SPI_FLASH_MD5 opcode0x13** đúng address0x10000,size816880,0,0.
Chỉ address/size được gửi; digest expected không gửi xuống device.

Installed esptool4.13 `ESP32ROM.flash_md5sum` hỗ trợ RPC này, ROM trả32hexASCII;
stub cũng hỗ trợ và trả16rawbytes. Chọn **ROM-only**, không uploadstub, không
READ_FLASH/bulkstream nên tránh đường truyền data4096B đã lỗi. Native SDK tests
đã kiểm exactwirefields và cả hai responseformats.
[Protocol chính thức](https://docs.espressif.com/projects/esptool/en/release-v4/esp32/advanced-topics/serial-protocol.html),
[esptool verification](https://docs.espressif.com/projects/esptool/en/release-v4/esp32/esptool/advanced-commands.html).

Đây là **lần tính mới trên thiết bị trong phiên ROM khác** với write verification
đã lưu; cùng thuật toánMD5, không phải thuật toán hoặc cryptographic claim độc lập.
Size không làm tròn sector/padding, không hash bootloader/partition hoặc fileheader
đã biến đổi. Candidate SHA256 chỉ được tính/kiểm từ file cục bộ.

Nếu digest mới khớp và operator duyệt phương thức:
**DEPLOYMENT_ACCEPTED_DEVICE_MD5_PLUS_PARTIAL_READBACK**.
Cơ sở: write verification PASS + independent full-region deviceMD5 MATCH +
retained393216-byte exact readback. **KHÔNG full byte readback PASS, KHÔNG SHA256
readback PASS** cho Bridge. Giữ giới hạn transport và mọi historicalABORT.
Đây chỉ là deployment acceptance, không phải calibration/motion/safety hardware PASS.

## Một command, explicit approval trước STM32

VM rút/cutoffOFF, đóng Voice/console/debugger, Hand giữ nguyên. Không có lần
flash/erase Bridge xen vào từ các receipt đã giữ. Chỉ bấm BOOT/EN khi ACTION.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/continue_bridge_md5.py
```

1. **Enter** ở attestation ban đầu chỉ cho phép xác minh MD5, chưa authorize STM32.
2. Chờ ACTION: giữ **BOOT Bridge**, nhấn/thả **EN Bridge** một lần, chờ1giây rồi
   thảBOOT. Khi cả hai nút đã thả, nhấn Enter. ROM sync dùng no_reset, không auto fallback.
3. Tool kiểm actualMAC rồi tính deviceMD5 đúng toàn vùng. Không đọc lại393216byte
   hoặc423664byte còn thiếu quaUART. Một RPC, timeoutbootloader25s hiện có.
4. Nếu **MD5 MATCH**, tool hiển thị phương thức/giới hạn rồi **dừng chờ duyệt**.
   Chỉ nếu chấp thuận phương thức mới và cho phép nạpSTM32, nhập chính xác:
   **ACCEPT MD5 METHOD AND DEPLOY STM32**.
5. Enter/inputkhác/EOF ở bước duyệt không authorize. Tool giữ kết quảMD5,
   trạng thái **METHOD_APPROVAL_PENDING**, actualexit2, khôngABORT mới và không
   nạpSTM32. Không request appreset Bridge; đây là reviewpause, không runtimefailure.
6. Sau đúngcâu phêduyệt, lưu receiptapproval trước appreset Bridge và chạy existing
   STM32 identity/program/verify/full39316byte readback. Target/artifact/UID/deadlines
   không đổi. Cuối **HAND_RETAINED_BRIDGE_MD5_ACCEPTED_STM32_FULL_READBACK_PASS**.

MD5 mismatch/invalidresponse/MAC mismatch/error: ABORT, không STM32, không retry/
rollback/recoverywrite. Một phương thức không khớp không xác định được vùng byte
sai; giữ digest/actualexit để review, không suy luận offset hoặc ghi chữa.

Evidence mới:
`docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_final_md5_continue_20261221_06/`.
Receipt cũ và các regionfiles không bị sửa. Việc phê duyệt được lưu cụ thể trong
`method_approval.json`; không suy từ Enter hoặc từ task chuẩn bị này.

## Giới hạn tooling và bước sau

Legacy `idle/listen` deployment gate yêu cầu fullbyte readback Bridge nên cố ý
không tự chấp nhận receipt MD5. Không chạy các helper đó trên session06 trước khi
review kết quả/approval và cập nhật admission metadata theo phương thức đã duyệt.
Không đổi runtime protections hoặc tự nới gate. Không powered operation trong scope.

6focused softwaretests PASS: actual retained393216/localhash; ROMMD5 withoutapproval
không STM32; approvedmethod→STM fullreadback; mismatch/MAC/invalidresponse chặn;
nativeROM/stub opcode/range/formats; plan/invalidinitialinput không deviceIO.
Fakehardware only; chưa xác minh MD5 mới trên thiết bị bởi Codex.
