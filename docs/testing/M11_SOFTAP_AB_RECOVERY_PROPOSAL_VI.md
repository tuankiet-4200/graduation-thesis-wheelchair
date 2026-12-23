**Approved23December:** [Bridge-only operator command](M11_SOFTAP_AB_OPERATOR_VI.md)
prepared and mocked; actual deployment/outcome stillpending. NoautomaticM11restore.

# M11 SoftAP — một application A/B để khôi phục, chờ phê duyệt

## Kết luận directed scan, không scan thêm

Raw softap_directed_uFB9r1/scan.txt chỉ có BSS20:be:b4:46:11:68 ở5320MHz,
đangassociated. `iw`exit0 chỉ xác nhận command hoàn tất; không chứng minh hiệu quả
khảo sát2437MHz/channel6. `rg` thiếu ở terminaloperator làm filter lỗi; thông báo
fallback “khôngthấy” không phải verdict hợp lệ. Operator grep/cat xác nhận không có
BridgeBSSID/SSID trongoutput, nhưng negative này không định vị RF hoặc firmware.
Giữ nguyên scan/result, không sửa exit0 thành coveragePASS hoặc firmwareFAIL.
Dừng serialcapture, scan chung, EN/USB restart và đo lặp không phân biệt giả thuyết.

## Một chiến lược cụ thể, ít thay đổi nhất

**A = M11 hiện đang deployed và đã có dữ liệu thất bại. Không cần nạp/đo lại A.**
**B = nạp tạm đúng M10 HAND-final application lên riêng Bridge một lần.**
Không rollback STM32, không chạm Hand. Không build. Đây là phép thay application
có kiểm soát, chưa được thực hiện và cần operator phê duyệt riêng trước flash/reset.

| Item | Size | SHA256 |
|---|---:|---|
| A/M11 giữ để restore |818288|72e4c6b770b184b885d8754cb32f4e77af9023395c2ffc12d6b2fabc593e5a9f|
| B/M10 baseline |816880|9885f88142926d362188123d69a996db16786d651da1ef976a00ef0eb688efb7|

File B: evidence/M10_HAND_FINAL/build_20261221_01/bridge/artifacts/wheelchair_bridge_m4_1.bin.
File A: evidence/M11/build_20261222_01/bridge/artifacts/wheelchair_bridge_m4_1.bin.
Cảhai size/hash đã kiểm offline. M10 là artifact baseline trướcM11; practical
voice_normal_YMRL6R từng có7accepted movements/noACTIVEUNCERTAIN. Không suy ra
M10 bảo đảm reliability hay có thể dùng AndroidM11 đầy đủ.

Phạm viflash chỉapp0x10000. Cảhai image dùng cùng app erase-sector span
[0x10000,0xd8000), không chạm bootloader/partition/NVS0x9000–0xefff/PHY0xf000–0xffff.
Khôngeraseall. HandNVS không được truy cập; reference/calibration giữ nguyên.
BridgeSDK có thể cập nhật PHY calibration theo cơ chế boot thường lệ; không gọi
đó là helper eraseNVS, cũng không hứa BridgeNVS bất biến qua mọi firmwareboot.

## Tương thích và giới hạn

STM32 giữ M11:39788/SHA61bf144cb808afb4a57a4a6abdcf109deb4f2fed8c87db9b6019f1d2e5ee39b7.
Hand giữ783168/SHA3e8efccb416ac3da8e8026c6e5e3bb1d74bcc0ec48e949b843bdb2e8b0301ac9.
Review source M10→M11: wire3/legacyUDPv2 và giá trị enum/packet cũ giữ nguyên;
M11 bổ sung QUERY/MODE request và STATUS result, không đổi số operation cũ. OldBridge
không yêu cầu newSTATUS result; central chỉ trả nó khi cóQUERY. Legacy idle/RF/UART
không có yêu cầu rollback STM32 cho phép thử AP-only này. Đây là source-level
compatibility assessment, không tuyên bố mixed-version powered/hardware acceptance.

**Bridge M10 không hỗ trợ QUERY_STATUS/softwareMODE API của AndroidM11.**
Trong B, appAndroid/PCVoice đóng; chỉ dùng Wi-Fi settings để thấySSID và kết nối một
lần, nhậnDHCP192.168.4.x/gateway192.168.4.1. Không lấy Android stale/unsupportedAPI
làmfirmwareFAIL. KhôngMODE/ARM/START/K0, microphone, Handgesture hoặc motorpower.
VM luôn rút/cutoffOFF, Handthả/Neutral, nguồnlogic/wiring giữ nguyên.

## Thao tác dự kiến sau approval — không chạy paired launcher hiện tại

Tái dùng connector đã thành công trongdeploy03: Bridgeby-path0:2, manualBOOT/EN,
knownESP32 ROM115200/magic/MAC38:3e:51:cb:11:dc, chuyển38400 trướcbulk transfer.
Chỉ một appwrite với verification; full application readback byte/SHA256 đúngB
trước appboot. Khôngauto-retry, không tiếpSTM32, khôngautomaticrestore. Bất kỳ
connect/write/readback lỗi đều dừng, giữ ABORT; không bắt đầu chuỗi recovery mới.
Không đổi tiêu chuẩn verification hoặc ghi MD5-only thành SHA-readbackPASS.

Sẽ dùng đúng writer/readback hiện có và roles=('bridge',), manifest/session mới;
không sửa candidate manifest M11 hoặc receipt cũ để láchpin. Không chạy
`deploy_m11_candidate.py deploy` vì đó là paired Bridge+STM32. Chưa phát lệnh flash
mới khi approvalA/B chưa có; chưa tạo automaticdeployment path.

Sau appboot đãverify, không mở serial lần nữa. Chờ network rồi quan sát bằng phone
Wi-Fi settings, một association/DHCP nếuAPhiện, app vẫnđóng. Đây là practical APcheck,
không thêm packetcapture hoặc campaign. Không kết nối laptop đồng thời:APmax1client.

## Quyết định từ đúng một B

- B cóAP +association/DHCP: đã khôi phục baselineAP dùng được; gợi ý khác biệt build/
  runtime/state giữa A/B. Chưa chứng minh dòng M11 nào lỗi vì application reset và
  PHYcalibration là biến nhiễu. Review rồi phê duyệt rõ một lần restoreM11 nếu cần
  để quay lại supported paired M11 và tiếp Android1.2. Không tự flash vòngA/B.
- B vẫnkhôngAP: không tiếp rollbackSTM32, khôngeraseNVS, không thay firmware tiếp.
  Cảhai chia sẻ WiFiinit/SDK/NVS/radio và supply; kết quả không chứng minh hardware
  hỏng hoặc loại trừ shared driver/state. GiữVMoff và chọn nhánhcommonRF/state/power
  sau review; không lặp scan/capture trước đó.
- M11 được restore sau review vàAPtrởlại: xác nhậnactual HAND→VOICE/off/idleSTOP trước
  AndroidASR; không gọi intermittentfeedback hoặc rootcause đãresolved.

Manifest review: evidence/M11/softap_ab_proposal_20261223_01/proposal.json.
Chỉ preparation/hash/source review, không hardwareaccess/reset/flash/rebuild bởiCodex.
Giữ nguyên artifacts/rollback/ABORT/archive/checkpoints. No push.
