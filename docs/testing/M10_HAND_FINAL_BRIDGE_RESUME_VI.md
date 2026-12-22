> **Current:** dừng bulk-readback campaign. Đã giữ393216byte exact readback.
> Dùng [đề xuất ROM MD5 +approval gate](M10_HAND_FINAL_MD5_ACCEPTANCE_PROPOSAL_VI.md),
> chưa claim fullbyte/SHA256 readback hoặc approval mới. Nội dung cũ dưới đây là lịch sử.

# Bridge readback có thể tiếp nối — session05

## Kết quả đã xác minh offline

Session04 vẫn ABORT do transport ở vùng6, không phải actual flash mismatch.
Năm vùng tại `0x10000`, `0x20000`, `0x30000`, `0x40000`, `0x50000` đều đủ65536byte,
hash và bytes khớp candidate. Tổng **327680byte**, địa chỉ kế tiếp **0x60000**.
Giữ toàn bộ19file session04 và các ABORT trước. Không nâng verdict session04 thành PASS.

Trước reuse, tool kiểm producer hash, manifest/candidate, actualMAC receipt, manual
ROM19200, read-only scope, địa chỉ liên tục/không overlap, file path trong evidence,
size, SHA256 và từng byte so với candidate. Không tin mốc console hoặc partialaggregate.
Receipt mock không được authorize hardware. Nguồn phải là session đã đóng trước STM32.

## Gói16byte và protocol

Installed esptool4.13 `ESPLoader.read_flash` yêu cầu data packet4096byte khi chưa đủ
requestedlength. Sau đủ dữ liệu, nó mới đọc digestMD5 dài16byte. Vì vậy16byte giữa
data stream bị từ chối là fail-closed đúng theo contract hiện tại. Native SDK test
đã tái hiện cả short16 giữa stream bị reject và terminal16 sau đủdata được accept.

Không có raw16payload hoặc trace phía stub trong các capture cũ; chưa kết luận đó
là digest sớm, frame cũ, data bị mất hay nguyên nhân khác. Không sửa parser, bỏ qua
frame, fakeACK hoặc coi lỗi transport là flash mismatch. Cửa sổ16KiB mới chỉ giảm
độ dài stream mỗi request; không khẳng định đã khắc phục nguyên nhân transport.

## Một command, giữ VM rút

Đóng Voice/console/debugger. Cutoff OFF, giữ Hand nguyên trạng. Xác nhận không có
lần flash/erase Bridge xen vào từ source03 và các vùng đã đọc. Không bấm BOOT/EN
trước khi launcher mở port rồi hiện ACTION.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01 && \
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/continue_bridge_readback.py \
  --resume-from docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_final_readback_continue_20261221_04 \
  --session docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_final_readback_resume_20261221_05
```

1. Nhập **READ BRIDGE THEN STM32 VM OFF**.
2. Chờ ACTION. Giữ **BOOT Bridge**, nhấn/thả **EN Bridge** một lần.
3. Đợi khoảng **1 giây** sau khi thả EN; thả BOOT rồi nhấn Enter khi cả hai nút đã thả.
4. Tool phải kiểm actualMAC `38:3e:51:cb:11:dc`, rồi báo **REUSED — 327680 byte**,
   đọc tiếp từ **0x60000**. Không đọc lại năm vùng cũ trên hardware.
5. Đọc mới30vùng:29×16384B và14064B cuối tại0xD4000; giữ19200 và native read_flash.
   Mỗi PASS được flush/fsync file và journal atomic. Ghi journal trước aggregate,
   nên lỗi transport ở vùng sau không làm mất vùng đã PASS.
6. Ghép đủ816880byte từ cache được kiểm lại và các read mới; so toàn bộ bytes/SHA256
   `9885f88142926d362188123d69a996db16786d651da1ef976a00ef0eb688efb7`.
   Chỉ sau **Bridge full identity PASS** mới reset application và deploy STM32,
   giữ verify/fullreadback. Cuối cần **THREE_APPLICATION_IDENTITIES_PASS**.

Phần đọc còn lại khoảng5–7phút, không gồm thao tác nút và STM32. Không erase/write
Bridge, không HandUSB/reset/readback, không rebuild. Lỗi đầu tiên dừng, giữ VM rút,
không automaticretry/rollback. Mismatch thật được lưu báo cáo và chặn STM32.

## Nếu transport còn ngắt

Giữ nguyên session05/ABORT. Các region đã PASS nằm trong `bridge/result.json` và
`bridge/read_<address>.bin`; prefix copy cũng có liên kết nguồn gốc. `--resume-from`
hỗ trợ kiểm chuỗi provenance và tái dùng tiến độ của session bị ngắt mới, nhưng phải
có review và một session đích khác cho lượt riêng; tool không tự lặp hoặc tạo retry.
Không tin file chưa có receipt PASS. Nguồn có actual mismatch cần review, không
được coi là transport-only resume. Nếu STM32 đã bắt đầu, không dùng flow này để tự nạp lại.

Sau ba identity PASS, dùng [VM-OFF plan](M10_HAND_FINAL_CONTINUATION_VI.md) với
`--session .../hand_final_readback_resume_20261221_05`; không START, powered cần approval riêng.

## Software verification

7focused tests PASS: actualfivefiles validated; exact60000/30newreads/fullimage/STM;
interruption sau2newregions rồi resume đúng68000/28reads; badfile/address/mockproof
reject; nativeSDK short16/terminal16 behavior; wrongMAC/mismatch noSTM; no retry samefolder.
Tất cả IO là fake hardware; chưa có hardware PASS mới.
